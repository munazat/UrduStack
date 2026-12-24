"""Phase 3 language engine: lossless, positions right, English kept, sources instead of fake confidence."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.engine.language import (
    cp_to_utf16,
    fix_word,
    normalize,
    spelling_key,
    tokenize,
    translate,
    unicode_clean,
    word_languages,
)

_ALPHABET = st.sampled_from(
    list("abcdefghijklmnopqrstuvwxyzABCOTP0123456789 \t\n.,!?:;'\"-_/@#%*()[]")
    + list("آابپتٹثجچحخدڈذرڑزژسشصضطظعغفقکگلمنںوہھءیےۓ۔،؟")
    + ["ً", "ٰ", "‌", "‍", "️", "😀", "👍🏽", "🇵🇰", "👨‍👩‍👧", "₨", "٣", "۵"]
)


@settings(max_examples=10_000, deadline=None)
@given(st.lists(_ALPHABET, max_size=60).map("".join))
def test_tokenizer_is_lossless(text):
    toks = tokenize(text)
    assert "".join(t.text for t in toks) == text
    pos = 0
    for t in toks:
        assert t.start == pos and t.end == pos + len(t.text)
        pos = t.end


@settings(max_examples=500, deadline=None)
@given(st.lists(_ALPHABET, max_size=40).map("".join))
def test_normalize_pieces_cover_input(text):
    res = normalize(text)
    assert "".join(p.text for p in res.pieces) == text
    assert res.output == "".join(p.out for p in res.pieces)


def test_spaces_are_kept():
    assert normalize("hello   world").output == "hello   world"
    assert normalize("main  kal\nghar").output == "میں  کل\nگھر"


def test_english_sentence_is_kept():
    s = "I am going to the university tomorrow"
    assert normalize(s).output == s


@pytest.mark.parametrize("roman,urdu", [
    ("woh kaha gaya", "کہا"),
    ("main aa raha hoon", "رہا"),
    ("bhej dein", "دیں"),
])
def test_audit_word_errors_fixed(roman, urdu):
    assert urdu in normalize(roman).output.split()


def test_names_and_brands_kept():
    out = normalize("Ali ne HBL aur JazzCash ka bataya").output
    assert out.startswith("Ali ") and "HBL" in out and "JazzCash" in out


def test_ambiguous_word_uses_neighbours():
    assert normalize("main ghar ja raha hoon").output.startswith("میں")
    assert normalize("the main road is closed").output == "the main road is closed"


def test_special_tokens_kept():
    s = "rs 5,000 bhejo 03001234567 pe ya https://hbl.com/x dekho 😀 #fraud @ali 50%"
    res = normalize(s)
    for kind, text in [("money", "rs 5,000"), ("phone", "03001234567"), ("url", "https://hbl.com/x"),
                       ("emoji", "😀"), ("hashtag", "#fraud"), ("mention", "@ali"), ("number", "50%")]:
        p = next(p for p in res.pieces if p.kind == kind)
        assert p.text == text and p.out == text, kind


def test_online_is_one_word_and_positions_hold():
    s = "online job ka form, Ali"
    toks = tokenize(s)
    words = [t for t in toks if t.kind == "word"]
    assert [w.text for w in words] == ["online", "job", "ka", "form", "Ali"]
    for w in words:
        assert s[w.start:w.end] == w.text


def test_every_change_has_a_source_and_no_confidence():
    res = normalize("apna paisa wapas bhejo yaar")
    d = res.to_dict()
    assert "confidence" not in d
    for p in d["pieces"]:
        assert p["source"] in {"kept", "unicode", "user", "dictionary", "similar_word", "phonetic"}
        if p["out"] != p["text"]:
            assert p["source"] != "kept"


def test_glossary_and_batch_fix_with_undo():
    res = normalize("kal kal kal", glossary={"kal": "کل!"})
    assert res.output == "کل! کل! کل!" and all(p.source == "user" for p in res.pieces if p.kind == "word")
    base = normalize("yaar yaar")
    fixed = fix_word(base, "Yaar", "یارا")
    assert fixed.output == "یارا یارا" and all(p.source == "user" for p in fixed.pieces if p.kind == "word")
    assert base.output == "یار یار"  # old result unchanged: undo is keeping it


def test_utf16_offsets_with_emoji():
    s = "😀 otp"
    i = s.index("otp")
    assert i == 2 and cp_to_utf16(s, i) == 3
    assert cp_to_utf16("👨‍👩‍👧x", 5) == 8


def test_four_operations_are_separate():
    assert unicode_clean("كيا") == "کیا"
    assert spelling_key("Achhaa") == "acha"
    with pytest.raises(NotImplementedError):
        translate("hello", "ur")
    with pytest.raises(ValueError):
        normalize("x", target="english")


def test_word_languages_mixed():
    toks = tokenize("Mera account block ho gaya, please help")
    langs = [lang for t, lang in zip(toks, word_languages(toks), strict=True) if t.kind == "word"]
    assert langs[0] == "roman" and langs[-1] == "en" and langs[-2] == "en"


def test_rag_index_and_query_share_weights():
    pytest.importorskip("faiss")
    from app.utils import rag_normalize as rag

    rag.build_index()
    assert rag.INDEX_VERSION and rag.INDEX_VERSION.startswith(rag.INDEX_FORMAT)
    word = rag._index_phrases[0]
    hits = rag.search_similar(word, top_k=1, min_similarity=0.0)
    assert hits and hits[0][0] == word and hits[0][2] > 0.999
    v1 = rag.INDEX_VERSION
    rag.build_index()
    assert rag.INDEX_VERSION == v1


def test_simplifier_suggests_only_and_keeps_borders():
    from app.utils.simplify import simplify, suggestions

    text = "آزادی مبارک! حکومت نے ضروری اعلان کیا، Ali 5000"
    out, changes = simplify(text)
    assert out == text  # never rewritten
    sug = suggestions(text)
    assert all(text[s["start"]:s["end"]] == s["original"] for s in sug)
    assert "آزادی" not in [s["original"] for s in sug]  # held: changed meaning
    assert {s["original"] for s in sug} == {"حکومت", "ضروری"}
    assert suggestions("ضروریات") == []  # whole words only
