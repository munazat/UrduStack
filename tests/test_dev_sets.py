"""Regression floors on the development sets (all synthetic, all used for tuning).

These are not accuracy claims. They stop a rule change from silently undoing earlier work.
Floors are set a little below the last measured value with a neutral model (0.5).
"""

import json
from pathlib import Path

import pytest

from app.engine.check import run_check
from scripts.evallib import FLAGGED, correct
from tests.conftest import FakeModel

DATA = Path(__file__).parent / "data"
# set name: (min correct, max false alarms)
FLOORS = {"guide_examples": (295, 0), "harmless_twins": (50, 0), "dev_all": (125, 0), "fresh_v2": (0, 0)}


@pytest.mark.parametrize("name", sorted(FLOORS))
def test_dev_set_floor(name):
    rows = [json.loads(x) for x in (DATA / f"{name}.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if r["expected"] in ("danger", "careful", "nothing", "cannot")]
    model = FakeModel(0.5)
    got = [run_check(r["text"], model).result for r in rows]
    ok = sum(correct(r["expected"], g) for r, g in zip(rows, got, strict=True))
    fa = sum(r["expected"] == "nothing" and g in FLAGGED for r, g in zip(rows, got, strict=True))
    min_ok, max_fa = FLOORS[name]
    assert fa <= max_fa, f"{name}: {fa} false alarms"
    assert ok >= min_ok, f"{name}: {ok}/{len(rows)} correct"
