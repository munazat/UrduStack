from hypothesis import given, settings
from hypothesis import strategies as st

from app.engine.clean import clean

ALPHABET = st.sampled_from(list("abcdefghijklmnopqrstuvwxyz0134578@$ -._,!?\u200b") + list("آابپتٹثجچحخدڈذرڑزژسشصضطظعغفقکگلمنوہھءیےيكه۰۱۲٠١") + ["😀", "о", "е"])


@given(st.text(alphabet=ALPHABET, max_size=200))
@settings(max_examples=500, deadline=None)
def test_position_map_is_valid(s):
    ct = clean(s)
    assert len(ct.text) == len(ct.src)
    assert all(0 <= i < len(s) for i in ct.src)
    assert list(ct.src) == sorted(ct.src)


def test_examples():
    assert clean("processing\u200b fee").text == "processing fee"
    assert clean("pr\u043ecessing fee").text == "processing fee"
    assert clean("processing-fee").text == "processing fee"
    assert clean("O T P bhejo").text == "otp bhejo"
    assert clean("s3nd pr0c3ssing f33").text == "send processing fee"
    assert clean("50000 per week").text == "50000 per week"
    assert clean("آپ كا بينك").text == "آپ کا بینک"
    assert clean("۵۰۰۰").text == "5000"


def test_span_maps_back_to_user_words():
    original = "Hi O T P bhejo"
    ct = clean(original)
    s = ct.text.index("otp")
    a, b = ct.span_to_original(s, s + 3)
    assert original[a:b] == "O T P"


def test_dotted_words_keep_real_spaces():
    assert clean("a.p.n.a O-T-P b.h.e.j.o").text == "apna otp bhejo"
    assert clean("apna 0TP bhej0").text == "apna otp bhejo"
    assert clean("50000rs").text == "50000rs"
    assert clean("2nd").text == "2nd"


def test_control_characters_are_dropped():
    assert clean("a\x00b-c").text == "ab c"
    assert clean("one\ntwo").text == "one\ntwo"
