"""Policy v0 (decision 003): exact result per signal mix, not only 'at least'."""

import pytest

from app.engine.check import _decide
from app.engine.signals import SignalHit


def hit(strength, sid="x"):
    return SignalHit(sid, (), strength, ())


@pytest.mark.parametrize("hits,model,words,expected", [
    ([hit("strong")], 0.0, 5, "danger"),
    ([hit("medium", "a")], 0.0, 5, "careful"),
    ([hit("medium", "a")], 0.99, 5, "careful"),
    ([hit("medium", "a"), hit("medium", "b")], 0.0, 5, "danger"),
    ([hit("medium", "a"), hit("medium", "a")], 0.0, 5, "careful"),
    ([hit("weak")], 0.5, 5, "nothing"),
    ([hit("weak")], 0.95, 5, "careful"),
    ([hit("weak")], 0.95, 2, "nothing"),
    ([], 0.99, 10, "nothing"),
    ([], None, 10, "nothing"),
])
def test_decide(hits, model, words, expected):
    assert _decide(hits, model, words)[0] == expected


@pytest.mark.parametrize("text", ["processing fee", "JazzCash se 5000 ghalti se aap ko chale gaye wapis bhej dein"])
def test_single_medium_is_exactly_careful(text):
    from app.engine.check import run_check
    from tests.conftest import FakeModel

    assert run_check(text, FakeModel(0.5)).result == "careful"


def test_ambiguous_single_words_are_not_raised_by_the_model():
    from app.engine.check import run_check
    from tests.conftest import FakeModel

    for text in ("yeh kutta bohat pyara hai", "match mein inaam mila sab ko"):
        assert run_check(text, FakeModel(0.99)).result == "nothing"
