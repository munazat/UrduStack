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


def test_label_with_too_few_dev_examples_is_not_tuned():
    from scripts.train_multilabel import LABELS, UNTUNED_THRESHOLD, calibrate

    n = len(LABELS)
    logits = [[-6.0] * n, [-5.0] * n]
    ys = [[0.0] * n, [0.0] * n]
    ys[0][0] = 1.0
    temps, ths = calibrate(logits, ys)
    assert (temps[0], ths[0]) == (1.0, UNTUNED_THRESHOLD)
    assert (temps[1], ths[1]) == (1.0, UNTUNED_THRESHOLD)


def test_threshold_keeps_dev_false_alarms_low():
    from scripts.train_multilabel import LABELS, MAX_FALSE_ALARM, calibrate, dev_report

    n = len(LABELS)
    # label 0: 5 positives scoring high, 95 negatives; a few negatives score in the middle
    logits = [[4.0] + [-6.0] * (n - 1) for _ in range(5)]
    logits += [[0.5 if k < 10 else -4.0] + [-6.0] * (n - 1) for k in range(95)]
    ys = [[1.0] + [0.0] * (n - 1) for _ in range(5)] + [[0.0] * n for _ in range(95)]
    temps, ths = calibrate(logits, ys)
    summary, per_label = dev_report(logits, ys, temps, ths)
    assert per_label["S01"]["tp"] == 5
    assert per_label["S01"]["fp"] / 95 <= MAX_FALSE_ALARM
    assert summary["harmless_flagged"] <= 1
    assert per_label["S02"]["status"] == "not_tuned"


def test_stratified_split_gives_every_label_dev_examples(tmp_path):
    from scripts.build_train_set import LABELS
    from scripts.evallib import stratified_group_split

    out = tmp_path / "train.jsonl"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_train_set.py"), "--out", str(out)],
                   check=True, capture_output=True)
    rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()]
    splits = stratified_group_split(rows, keys=SPLIT_KEYS, dev_share=0.15)
    assert leaks(rows, splits, keys=SPLIT_KEYS) == []
    dev = [r for r, s in zip(rows, splits, strict=True) if s == "dev"]
    assert 0.10 <= len(dev) / len(rows) <= 0.25
    assert all(any(lab in r["labels"] for r in dev) for lab in LABELS)
