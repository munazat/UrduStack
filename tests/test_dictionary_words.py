"""Audit C7: no everyday word may be flagged on its own (Phase 1 'done when')."""

from app.engine.check import run_check
from app.engine.signals import load_rules
from app.utils.roman_urdu_map import ROMAN_TO_URDU
from tests.conftest import FakeModel

EXTRA = ["karna", "kaisa", "mahina", "kamana", "kamai", "thori", "ganga", "chup", "kamzor", "transfer", "deposit",
         "salary", "fee", "bank", "otp", "job", "paise", "inaam", "code", "pin", "advance", "parcel"]


def test_no_dictionary_word_flagged_alone():
    insults = {t[0] for t in load_rules().concepts["INSULT"] + load_rules().concepts["PROFANITY"] if len(t) == 1}
    model = FakeModel(0.99)  # worst case: the model says "risky" to everything
    flagged = []
    for word in sorted(set(ROMAN_TO_URDU) | set(EXTRA)):
        if word in insults:
            continue
        res = run_check(word, model)
        if res.result not in ("nothing", "cannot"):
            flagged.append((word, res.result, res.decided_by))
    assert flagged == []
    assert len(ROMAN_TO_URDU) >= 450
