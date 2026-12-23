"""The training split must hold back a real dev share (regression: one shared `source` put every row in train)."""

import json
import subprocess
import sys
from pathlib import Path

from scripts.evallib import group_split, leaks
from scripts.train_multilabel import SPLIT_KEYS

ROOT = Path(__file__).resolve().parent.parent


def test_training_set_splits_into_train_and_dev(tmp_path):
    out = tmp_path / "train.jsonl"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_train_set.py"), "--out", str(out)],
                   check=True, capture_output=True)
    rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()]
    splits = group_split(rows, keys=SPLIT_KEYS, ratios=(0.85, 0.15, 0.0))
    dev_share = splits.count("dev") / len(rows)
    assert 0.07 <= dev_share <= 0.30, dev_share
    assert leaks(rows, splits, keys=SPLIT_KEYS) == []
    dev_labels = {lab for r, s in zip(rows, splits, strict=True) if s == "dev" for lab in r["labels"]}
    assert len(dev_labels) >= 10, sorted(dev_labels)


def test_label_without_dev_examples_keeps_neutral_calibration():
    from scripts.train_multilabel import LABELS, calibrate

    n = len(LABELS)
    logits = [[-6.0] * n, [-5.0] * n]
    ys = [[0.0] * n, [0.0] * n]
    ys[0][0] = 1.0
    temps, ths = calibrate(logits, ys)
    assert (temps[1], ths[1]) == (1.0, 0.5)
