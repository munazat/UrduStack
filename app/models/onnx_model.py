"""ONNX Runtime scorer (Phase 4.8): same windows and temperature as RiskModel, no PyTorch needed.

Built by `scripts/export_onnx.py`. Use it only after its quality check passed (see docs/RESULTS.md).
"""

from __future__ import annotations

from pathlib import Path

from app.models.risk_model import MODEL_VERSION, WINDOW_STRIDE, WINDOW_TOKENS, ModelState


class OnnxRiskModel:
    def __init__(self, onnx_path: Path, tokenizer_path: Path, temperature: float = 1.0, *, threads: int = 0):
        self.onnx_path = Path(onnx_path)
        self.tokenizer_path = Path(tokenizer_path)
        self.temperature = temperature
        self.threads = threads
        self.version = f"{MODEL_VERSION}+onnx-{self.onnx_path.stem}"
        self.state = ModelState.UNLOADED
        self.error: str | None = None
        self._sess = None
        self.tokenizer = None

    def load(self) -> ModelState:
        self.state = ModelState.LOADING
        try:
            import onnxruntime as ort
            from transformers import AutoTokenizer

            opts = ort.SessionOptions()
            if self.threads:
                opts.intra_op_num_threads = self.threads
            self._sess = ort.InferenceSession(str(self.onnx_path), opts, providers=["CPUExecutionProvider"])
            self.tokenizer = AutoTokenizer.from_pretrained(self.tokenizer_path)
            self.state = ModelState.READY
        except Exception as exc:  # kept, never hidden (C3)
            self.error = f"{type(exc).__name__}: {exc}"
            self.state = ModelState.FAILED
        return self.state

    @property
    def is_loaded(self) -> bool:
        return self.state == ModelState.READY

    def predict(self, text: str) -> float:
        if not self.is_loaded:
            raise RuntimeError(f"model not ready (state={self.state.value})")
        import numpy as np

        ids = self.tokenizer(text, add_special_tokens=False)["input_ids"]
        body = WINDOW_TOKENS - 2
        starts = list(range(0, max(len(ids) - body, 0) + 1, WINDOW_STRIDE)) or [0]
        if starts[-1] + body < len(ids):
            starts.append(len(ids) - body)
        cls, sep, pad = self.tokenizer.cls_token_id, self.tokenizer.sep_token_id, self.tokenizer.pad_token_id
        seqs = [[cls, *ids[s : s + body], sep] for s in starts]
        width = max(len(s) for s in seqs)
        input_ids = np.array([s + [pad] * (width - len(s)) for s in seqs], dtype=np.int64)
        mask = np.array([[1] * len(s) + [0] * (width - len(s)) for s in seqs], dtype=np.int64)
        logits = self._sess.run(["logits"], {"input_ids": input_ids, "attention_mask": mask})[0] / self.temperature
        z = logits - logits.max(axis=1, keepdims=True)
        p = np.exp(z) / np.exp(z).sum(axis=1, keepdims=True)
        return float(p[:, 1].max())
