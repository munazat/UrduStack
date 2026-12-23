"""L3 — fine-tuned XLM-RoBERTa + LoRA risk model.

Changes from the hackathon version (audit C4, C5, H10, X10):
- explicit state: unloaded → loading → ready | failed, with the error kept (never swallowed)
- absolute paths from app.config, base model pinned to an exact revision
- `predict()` reads long text in overlapping windows and returns the highest window score
The old `score()` (max of model and rules, word ablation) is kept only so the Phase 0 baseline
can be reproduced. The product path uses app.engine.check.
"""

from __future__ import annotations

import logging
import threading
from enum import StrEnum
from pathlib import Path

from app.config import BASE_MODEL_ID, BASE_MODEL_REVISION, get_settings
from app.utils.risk import compute_risk_score as heuristic_score

log = logging.getLogger(__name__)

WINDOW_TOKENS = 128
WINDOW_STRIDE = 96
MODEL_VERSION = "risk_lora-hackathon-2026-09"


class ModelState(StrEnum):
    UNLOADED = "unloaded"
    LOADING = "loading"
    READY = "ready"
    FAILED = "failed"
    DISABLED = "disabled"


class RiskModel:
    def __init__(self, model_path: Path | str | None = None, *, lazy: bool = False):
        settings = get_settings()
        self.model_path = Path(model_path) if model_path else settings.model_path
        self.temperature_path = settings.temperature_path
        self.tokenizer = None
        self.model = None
        self.temperature = 1.0
        self.device = "cpu"
        self.state = ModelState.UNLOADED
        self.error: str | None = None
        self.version = MODEL_VERSION
        self._lock = threading.Lock()
        if not lazy:
            self.load()

    # ------------------------------------------------------------------ loading
    def load(self) -> ModelState:
        with self._lock:
            if self.state in (ModelState.READY, ModelState.LOADING):
                return self.state
            self.state = ModelState.LOADING
        try:
            if not (self.model_path / "adapter_model.safetensors").exists():
                raise FileNotFoundError(f"adapter not found in {self.model_path.name}/")
            import torch
            from peft import PeftModel
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            if torch.cuda.is_available():
                self.device = "cuda"
            base = AutoModelForSequenceClassification.from_pretrained(
                BASE_MODEL_ID, revision=BASE_MODEL_REVISION
            )
            model = PeftModel.from_pretrained(base, self.model_path)
            self.model = model
            self._reload_classifier_weights()
            self.model = self.model.to(self.device).eval()
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_path)
            if self.temperature_path.exists():
                self.temperature = float(self.temperature_path.read_text().strip())
            self.state = ModelState.READY
            self.error = None
        except Exception as exc:  # keep the reason; never pretend it worked
            self.model = None
            self.tokenizer = None
            self.state = ModelState.FAILED
            self.error = f"{type(exc).__name__}: {exc}"
            log.error("risk model failed to load: %s", self.error)
        return self.state

    @property
    def is_loaded(self) -> bool:
        return self.state == ModelState.READY

    def _reload_classifier_weights(self) -> None:
        """Make sure the trained classifier head is the one in use.

        PEFT keeps it under `classifier.modules_to_save.default.*`; the file stores `classifier.*`.
        We compare each tensor and copy it in if it differs. If no classifier tensor is found at all,
        loading fails: a random head would give random answers (audit C4)."""
        import torch
        from safetensors import safe_open

        path = self.model_path / "adapter_model.safetensors"
        state_dict = self.model.state_dict()
        matched = patched = 0
        with safe_open(str(path), framework="pt") as f:
            for key in f.keys():  # noqa: SIM118 (safe_open is not a dict)
                if ".classifier." not in key:
                    continue
                suffix = key.split(".classifier.", 1)[1]
                target = next((k for k in state_dict if k.endswith("classifier.modules_to_save.default." + suffix)), None)
                if target is None:
                    continue
                matched += 1
                tensor = f.get_tensor(key)
                if not torch.equal(state_dict[target].cpu(), tensor):
                    state_dict[target] = tensor
                    patched += 1
        if matched == 0:
            raise RuntimeError("trained classifier weights not found or not mapped")
        if patched:
            self.model.load_state_dict(state_dict)

    # ------------------------------------------------------------------ inference
    def predict(self, text: str) -> float:
        """Risk probability for the whole text: the highest of overlapping 128-token windows."""
        if not self.is_loaded:
            raise RuntimeError(f"model not ready (state={self.state.value})")
        import torch

        ids = self.tokenizer(text, add_special_tokens=False)["input_ids"]
        body = WINDOW_TOKENS - 2
        starts = list(range(0, max(len(ids) - body, 0) + 1, WINDOW_STRIDE)) or [0]
        if starts[-1] + body < len(ids):
            starts.append(len(ids) - body)
        windows = [ids[s : s + body] for s in starts]
        cls, sep, pad = self.tokenizer.cls_token_id, self.tokenizer.sep_token_id, self.tokenizer.pad_token_id
        seqs = [[cls, *w, sep] for w in windows]
        width = max(len(s) for s in seqs)
        input_ids = torch.tensor([s + [pad] * (width - len(s)) for s in seqs], device=self.device)
        mask = torch.tensor([[1] * len(s) + [0] * (width - len(s)) for s in seqs], device=self.device)
        with torch.no_grad():
            logits = self.model(input_ids=input_ids, attention_mask=mask).logits / self.temperature
            probs = torch.softmax(logits, dim=-1)[:, 1]
        return float(probs.max().item())

    # ------------------------------------------------------------------ legacy (baseline only)
    def score(self, text: str):
        """Old behaviour: max(model first 128 tokens, rules) + word ablation. Baseline use only."""
        h_score, h_conf, h_level, h_flagged, h_expl = heuristic_score(text)
        if not self.is_loaded:
            return h_score, h_conf, h_level, h_flagged, h_expl, {
                "lora_score": None, "heuristic_score": h_score, "ensemble_method": "heuristic_only"}
        lora = round(self._raw_risk(text), 2)
        score = max(lora, h_score)
        level = "high" if score >= 0.7 else "medium" if score >= 0.4 else "low"
        method = "lora" if lora >= h_score else "heuristic"
        conf = round(max(lora, 1 - lora), 2)
        merged, seen = [], set()
        for item in h_flagged + self._contribution_scores(text):
            if item["phrase"] not in seen:
                seen.add(item["phrase"])
                merged.append(item)
        return score, conf, level, merged, f"{level.capitalize()} risk: model confidence {conf:.2f}.", {
            "lora_score": lora, "heuristic_score": h_score, "ensemble_method": f"max_ensemble ({method})"}

    def _contribution_scores(self, text: str) -> list[dict]:
        words = text.split()
        if len(words) <= 1:
            return []
        base = self._raw_risk(text)
        out = []
        for i, word in enumerate(words):
            delta = max(0.0, base - self._raw_risk(" ".join(w for j, w in enumerate(words) if j != i)))
            if delta > 0.01:
                out.append({"phrase": word, "contribution": round(delta, 3)})
        out.sort(key=lambda x: x["contribution"], reverse=True)
        return out[:5]

    def _raw_risk(self, text: str) -> float:
        import torch

        inputs = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=WINDOW_TOKENS)
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        with torch.no_grad():
            logits = self.model(**inputs).logits / self.temperature
            return float(torch.softmax(logits, dim=-1)[0, 1].item())
