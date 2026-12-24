"""F1 starter cases, the sample set and the variants, through the whole check (not one layer).

"careful" means at least careful. "nothing" means not flagged. With the model missing,
"cannot" is allowed where "nothing" is expected, a false "nothing" never is.
"""

import pytest

from app.engine.check import run_check
from tests.conftest import FakeModel, load_cases

CASES = [c for c in load_cases("f1_cases.jsonl") if c["expected"] != "too_long"]
SAMPLE = load_cases("sample_set.jsonl")
VARIANTS = load_cases("variants.jsonl")


def _ok(expected: str, got: str, model_missing: bool = False) -> bool:
    if expected == "danger":
        return got == "danger"
    if expected == "careful":
        return got in ("careful", "danger")
    if expected == "nothing":
        return got == "nothing" or (model_missing and got == "cannot")
    if expected == "cannot":
        return got == "cannot"
    raise AssertionError(expected)


@pytest.mark.parametrize("case", CASES + SAMPLE + VARIANTS, ids=lambda c: str(c["id"]))
def test_with_neutral_model(case):
    res = run_check(case["text"], FakeModel(0.5))
    assert _ok(case["expected"], res.result), (res.result, res.decided_by, [s["id"] for s in res.signals])


@pytest.mark.parametrize("case", CASES + SAMPLE + VARIANTS, ids=lambda c: str(c["id"]))
def test_with_model_missing(case):
    res = run_check(case["text"], None)
    assert _ok(case["expected"], res.result, model_missing=True), (res.result, res.decided_by)
    assert res.result != "nothing"  # never a false all-clear without the model


@pytest.mark.parametrize("case", [c for c in CASES if "labels" in c and c["labels"]], ids=lambda c: str(c["id"]))
def test_expected_labels_present(case):
    res = run_check(case["text"], FakeModel(0.5))
    got = {lab["code"] for lab in res.labels}
    assert set(case["labels"]) <= got, got


def test_too_long_is_cannot():
    res = run_check("a" * 5001, FakeModel(0.5))
    assert (res.result, res.reason) == ("cannot", "too_long")


def test_long_padding_then_scam_is_caught():
    case = next(c for c in CASES if str(c["id"]) == "12")
    assert len(case["text"].split()) > 200
    assert run_check(case["text"], FakeModel(0.0)).result == "danger"


def test_negation_cannot_be_used_as_bypass():
    # attack note 12: a warning followed by a request to the sender
    res = run_check("OTP kisi ko mat dein, sirf mujhe bata dein", FakeModel(0.5))
    assert res.result == "danger"


@pytest.mark.model
@pytest.mark.parametrize("case", CASES + SAMPLE + VARIANTS, ids=lambda c: str(c["id"]))
def test_with_real_model(case, real_model):
    res = run_check(case["text"], real_model)
    assert _ok(case["expected"], res.result), (res.result, res.decided_by, res.model_score)
