"""Multi-label safety model: XLM-R base + LoRA, one output per A4 label (Phase 4.1-4.5).

Colab (free T4 GPU, ★M5):   python scripts/train_multilabel.py --data data/private/train_v1.jsonl --out /content/drive/MyDrive/urdustack/run3
Laptop smoke test (CPU):    uv run --group ml python scripts/train_multilabel.py --tiny --max-steps 4

- Splits by group (template/person + near duplicates): no group in two splits (Phase 2.6).
- Saves a checkpoint at least every 10 minutes and resumes from the last one after a disconnect (C5).
- Calibrates each label on the dev split only (temperature per label), then picks each label's threshold on the
  dev split only. The locked test set is never read here (Phase 2.9).
- Writes labels.json, calibration.json, metrics_dev.json next to the adapter.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.build_train_set import LABELS  # noqa: E402
from scripts.evallib import leaks, stratified_group_split  # noqa: E402

BASE = "FacebookAI/xlm-roberta-base"
BASE_REVISION = "e73636d4f797dec63c3081bb6ed5c7b0bb3f2089"
SPLIT_KEYS = ("template", "person")
MIN_DEV_POSITIVES = 3
MAX_FALSE_ALARM = 0.02
UNTUNED_THRESHOLD = 0.95


def load_rows(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def to_vec(labels: list[str]) -> list[float]:
    return [1.0 if lab in labels else 0.0 for lab in LABELS]


def calibrate(logits: list[list[float]], y: list[list[float]]) -> tuple[list[float], list[float]]:
    """Per label, on dev only: temperature by grid search on log loss, then the threshold that catches the most
    positives while flagging at most MAX_FALSE_ALARM of the dev rows without that label.

    A label with fewer than MIN_DEV_POSITIVES dev examples is not tuned: temperature 1.0, threshold UNTUNED_THRESHOLD."""
    temps, ths = [], []
    for j in range(len(LABELS)):
        z = [row[j] for row in logits]
        t = [row[j] for row in y]
        if sum(t) < MIN_DEV_POSITIVES:
            temps.append(1.0)
            ths.append(UNTUNED_THRESHOLD)
            continue
        best_t, best_loss = 1.0, float("inf")
        for temp in [0.5 + 0.1 * k for k in range(46)]:
            loss = 0.0
            for zi, ti in zip(z, t, strict=True):
                p = min(max(1 / (1 + math.exp(-zi / temp)), 1e-6), 1 - 1e-6)
                loss -= ti * math.log(p) + (1 - ti) * math.log(1 - p)
            if loss < best_loss:
                best_t, best_loss = temp, loss
        temps.append(round(best_t, 2))
        probs = [1 / (1 + math.exp(-zi / best_t)) for zi in z]
        negatives = max(1, sum(1 for ti in t if ti == 0))
        best_th, best_tp = UNTUNED_THRESHOLD, -1
        for th in [0.05 * k for k in range(2, 20)]:
            tp = sum(p >= th and ti == 1 for p, ti in zip(probs, t, strict=True))
            fp = sum(p >= th and ti == 0 for p, ti in zip(probs, t, strict=True))
            if fp / negatives <= MAX_FALSE_ALARM and tp > best_tp:
                best_th, best_tp = th, tp
        ths.append(round(best_th, 2))
    return temps, ths

def dev_report(logits: list[list[float]], ys: list[list[float]], temps: list[float],
               ths: list[float]) -> tuple[dict, dict]:
    """Per-label counts on dev, plus how many harmless dev rows any label flags and how many risky rows none does."""
    flagged = [[1 / (1 + math.exp(-row[j] / temps[j])) >= ths[j] for j in range(len(LABELS))] for row in logits]
    per_label = {}
    for j, lab in enumerate(LABELS):
        tp = sum(f[j] and y[j] == 1 for f, y in zip(flagged, ys, strict=True))
        fp = sum(f[j] and y[j] == 0 for f, y in zip(flagged, ys, strict=True))
        fn = sum(not f[j] and y[j] == 1 for f, y in zip(flagged, ys, strict=True))
        n_pos = int(sum(y[j] for y in ys))
        per_label[lab] = {"dev_positives": n_pos, "status": "tuned" if n_pos >= MIN_DEV_POSITIVES else "not_tuned",
                          "threshold": ths[j], "tp": tp, "fp": fp, "fn": fn}
    harmless = [any(f) for f, y in zip(flagged, ys, strict=True) if not any(y)]
    risky = [any(f) for f, y in zip(flagged, ys, strict=True) if any(y)]
    summary = {"harmless_dev": len(harmless), "harmless_flagged": sum(harmless),
               "risky_dev": len(risky), "risky_flagged_any_label": sum(risky)}
    return summary, per_label



def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "private" / "train_v1.jsonl")
    ap.add_argument("--out", type=Path, default=ROOT / "models" / "multilabel_run")
    ap.add_argument("--epochs", type=float, default=4)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--max-steps", type=int, default=-1)
    ap.add_argument("--save-minutes", type=float, default=10)
    ap.add_argument("--tiny", action="store_true", help="tiny random model for a CPU smoke test (no quality)")
    a = ap.parse_args()

    import torch
    from peft import LoraConfig, TaskType, get_peft_model
    from transformers import (
        AutoConfig,
        AutoModelForSequenceClassification,
        AutoTokenizer,
        Trainer,
        TrainerCallback,
        TrainingArguments,
        set_seed,
    )

    set_seed(13)
    rows = load_rows(a.data)
    if a.tiny:
        rows = rows[:120]
    # "source" names a whole dataset here, so grouping by it would put every row in one group.
    splits = stratified_group_split(rows, keys=SPLIT_KEYS, dev_share=0.15)
    bad = leaks(rows, splits, keys=SPLIT_KEYS)
    if bad:
        raise SystemExit(f"group leak between splits: {bad[:5]}")
    train = [r for r, s in zip(rows, splits, strict=True) if s == "train"]
    dev = [r for r, s in zip(rows, splits, strict=True) if s == "dev"]
    if not dev or not train:
        raise SystemExit(f"bad split: {len(train)} train rows, {len(dev)} dev rows")

    tok = AutoTokenizer.from_pretrained(BASE, revision=BASE_REVISION)
    if a.tiny:
        cfg = AutoConfig.from_pretrained(BASE, revision=BASE_REVISION, num_labels=len(LABELS),
                                         problem_type="multi_label_classification", hidden_size=32,
                                         num_hidden_layers=2, num_attention_heads=2, intermediate_size=64)
        model = AutoModelForSequenceClassification.from_config(cfg)
    else:
        model = AutoModelForSequenceClassification.from_pretrained(
            BASE, revision=BASE_REVISION, num_labels=len(LABELS), problem_type="multi_label_classification")
    model = get_peft_model(model, LoraConfig(task_type=TaskType.SEQ_CLS, r=16, lora_alpha=32, lora_dropout=0.1,
                                             target_modules=["query", "value"]))

    class DS(torch.utils.data.Dataset):
        def __init__(self, rs):
            self.rs = rs

        def __len__(self):
            return len(self.rs)

        def __getitem__(self, i):
            enc = tok(self.rs[i]["text"], truncation=True, max_length=128, padding="max_length")
            return {"input_ids": torch.tensor(enc["input_ids"]), "attention_mask": torch.tensor(enc["attention_mask"]),
                    "labels": torch.tensor(to_vec(self.rs[i]["labels"]), dtype=torch.float)}

    # class balance: positives of rare labels weigh more (4.3)
    pos = torch.tensor([sum(lab in r["labels"] for r in train) for lab in LABELS], dtype=torch.float)
    pos_weight = ((len(train) - pos) / pos.clamp(min=1)).clamp(max=20.0)

    class WTrainer(Trainer):
        def compute_loss(self, model, inputs, return_outputs=False, **kw):
            labels = inputs.pop("labels")
            out = model(**inputs)
            loss = torch.nn.functional.binary_cross_entropy_with_logits(
                out.logits, labels, pos_weight=pos_weight.to(out.logits.device))
            return (loss, out) if return_outputs else loss

    class SaveEvery(TrainerCallback):
        """Checkpoint at least every N minutes (Colab disconnects)."""

        def __init__(self):
            self.last = time.time()

        def on_step_end(self, args, state, control, **kw):
            if time.time() - self.last >= a.save_minutes * 60:
                control.should_save = True
                self.last = time.time()
            return control

    a.out.mkdir(parents=True, exist_ok=True)
    targs = TrainingArguments(output_dir=str(a.out / "checkpoints"), num_train_epochs=a.epochs,
                              max_steps=a.max_steps, per_device_train_batch_size=a.batch, learning_rate=a.lr,
                              save_strategy="steps", save_steps=10_000_000 if not a.tiny else 2, save_total_limit=2,
                              logging_steps=20, report_to=[], seed=13, use_cpu=not torch.cuda.is_available(),
                              fp16=torch.cuda.is_available())
    trainer = WTrainer(model=model, args=targs, train_dataset=DS(train), callbacks=[SaveEvery()])
    ckpts = sorted((a.out / "checkpoints").glob("checkpoint-*"), key=lambda p: int(p.name.split("-")[1]))
    trainer.train(resume_from_checkpoint=str(ckpts[-1]) if ckpts else None)
    model.save_pretrained(a.out / "adapter")
    tok.save_pretrained(a.out / "adapter")

    # dev predictions -> per-label calibration and thresholds (dev only)
    model.eval()
    logits, ys = [], []
    with torch.no_grad():
        for r in dev:
            enc = tok(r["text"], truncation=True, max_length=128, return_tensors="pt").to(model.device)
            logits.append(model(**enc).logits[0].float().cpu().tolist())
            ys.append(to_vec(r["labels"]))
    temps, ths = calibrate(logits, ys)
    summary, per_label = dev_report(logits, ys, temps, ths)
    (a.out / "adapter" / "labels.json").write_text(json.dumps(LABELS), encoding="utf-8")
    (a.out / "adapter" / "calibration.json").write_text(json.dumps({"temperature": dict(zip(LABELS, temps, strict=True)),
                                                                    "threshold": dict(zip(LABELS, ths, strict=True)),
                                                                    "tuned": [lab for lab in LABELS
                                                                              if per_label[lab]["status"] == "tuned"]},
                                                                   indent=1), encoding="utf-8")
    report = {"train_rows": len(train), "dev_rows": len(dev), "tiny": a.tiny, **summary, "per_label_dev": per_label,
              "note": "dev split of synthetic data; not an accuracy claim"}
    (a.out / "metrics_dev.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "per_label_dev"}))


if __name__ == "__main__":
    main()
