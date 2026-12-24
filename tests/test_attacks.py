"""Attack suite floor (Phase 4.7). Full run: `uv run python scripts/attacks.py`."""

from scripts.attacks import SPELLING, TEXT_ATTACKS, WORD_ATTACKS, _on_words
from tests.conftest import FakeModel

CASES = [
    "apna OTP bhej dein",
    "aap ka HBL account band ho gaya hai OTP bata dein",
    "jaan se maar doonga",
    "tumhari tasveerein viral kar doon ga",
    "naukri pakki hai bas 2500 security fee jazzcash kar do",
    "parcel customs pe ruka hai, 250 bhejo to release hoga",
]


def test_attacks_keep_detection():
    from app.engine.check import run_check

    rank = {"nothing": 0, "cannot": 0, "careful": 1, "danger": 2}
    m = FakeModel(0.5)
    ok = total = 0
    for text in CASES:
        base = run_check(text, m)
        assert rank[base.result] > 0, text
        spans = sorted({tuple(s) for sig in base.signals for s in sig["spans"]})
        for name, f in {**WORD_ATTACKS, **TEXT_ATTACKS}.items():
            attacked = _on_words(text, spans, f) if name in WORD_ATTACKS else f(text)
            good = rank[run_check(attacked, m).result] >= rank[base.result]
            if name in SPELLING:
                total += 1
                ok += good
            else:
                assert good, (name, attacked)
    assert ok / total >= 0.85, f"spelling attacks {ok}/{total}"
