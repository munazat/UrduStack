"""Language engine (Phase 3): it must never destroy the user's words.

Four operations, kept apart:
1. unicode_clean: NFC, Arabic letter forms, zero-width marks. Changes only how letters are stored.
2. spelling_key: a lookup key for Roman spellings ("achha", "achaa" -> "acha"). Never shown to the user.
3. transliterate: Roman Urdu word -> Urdu script, with the source of every change.
4. translate: not offered.

Positions are Unicode code points. `cp_to_utf16` converts one for the browser.
Every changed word says where the change came from: user, dictionary, similar_word or phonetic.
There is no confidence number: a share of changed words is not a probability (audit B4).
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, replace
from functools import lru_cache

from app.config import ROOT

LANG_VERSION = "lang-2026.12.23-1"
DATA = ROOT / "data" / "lang"

# ---------------------------------------------------------------- tokenizer (lossless)
_MARKS = "ً-ٰٟۖ-ۭ"
_L = rf"(?:[^\W\d_]|[{_MARKS}])"
_EMOJI = (r"(?:[\U0001F1E6-\U0001F1FF]{2}"
          r"|[☀-➿⌀-⏿⬀-⯿\U0001F000-\U0001FAFF][️\U0001F3FB-\U0001F3FF]*"
          r"(?:‍[☀-➿\U0001F000-\U0001FAFF][️\U0001F3FB-\U0001F3FF]*)*)")
_TLD = r"com|pk|net|org|top|xyz|info|online|site|link|click|shop|live|biz|co|io|me|ly|gd|cc|help|support|app|page|store"
_PARTS = [
    ("url", rf"(?:https?://|www\.)[^\s<>\"']*[^\s<>\"'.,!?;:)\]]|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:{_TLD})\b(?:/[^\s<>\"']*[^\s<>\"'.,!?;:)\]])?"),
    ("email", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    ("phone", r"(?:\+92|0092|\b0)3\d{2}[- ]?\d{7}\b"),
    ("money", r"(?:\brs\.?|\bpkr|₨)\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?\s?(?:rs|pkr|/-)(?!\w)"),
    ("word", rf"\d*{_L}(?:{_L}|\d|['’‌](?={_L}))*"),
    ("number", r"\d+(?:[.,:/]\d+)*%?"),
    ("hashtag", r"#\w+"),
    ("mention", r"@\w+"),
    ("emoji", _EMOJI),
    ("space", r"\s+"),
    ("punct", r"[^\w\s]"),
    ("other", r"."),
]
_TOK = re.compile("|".join(f"(?P<{k}>{v})" for k, v in _PARTS), re.I | re.S)


@dataclass(frozen=True)
class Tok:
    text: str
    start: int  # code points
    end: int
    kind: str


def tokenize(text: str) -> list[Tok]:
    """Every character belongs to exactly one token; "".join(t.text) == text."""
    return [Tok(m.group(), m.start(), m.end(), m.lastgroup or "other") for m in _TOK.finditer(text)]


def cp_to_utf16(text: str, cp: int) -> int:
    """Code point offset -> UTF-16 code unit offset (what JavaScript strings use)."""
    return len(text[:cp].encode("utf-16-le")) // 2


# ---------------------------------------------------------------- word lists
def _words_file(name: str) -> set[str]:
    out: set[str] = set()
    p = DATA / name
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.startswith("#"):
                out.update(w.lower() for w in line.split())
    return out


@dataclass(frozen=True)
class Lexicon:
    english: frozenset[str]
    ambiguous: frozenset[str]
    names: frozenset[str]
    brands: frozenset[str]
    roman: dict[str, str]  # roman word -> Urdu script
    by_key: dict[str, str]  # spelling key -> Urdu script (only keys with one meaning)


@lru_cache(maxsize=1)
def lexicon() -> Lexicon:
    from app.utils.roman_urdu_map import ROMAN_TO_URDU

    roman: dict[str, str] = {k.lower(): v for k, v in ROMAN_TO_URDU.items()}
    pairs = ROOT / "data" / "processed" / "rag_phrase_pairs.json"
    if pairs.exists():
        for k, v in json.loads(pairs.read_text(encoding="utf-8")).items():
            roman.setdefault(k.lower(), v)
    fixes = DATA / "roman_fixes.json"
    if fixes.exists():  # reviewed corrections win over older lists
        roman.update({k.lower(): v for k, v in json.loads(fixes.read_text(encoding="utf-8")).items() if not k.startswith("_")})
    keys: dict[str, set[str]] = {}
    for k, v in roman.items():
        keys.setdefault(spelling_key(k), set()).add(v)
    by_key = {k: next(iter(v)) for k, v in keys.items() if len(v) == 1}
    brands = _words_file("brands.txt")
    dom = ROOT / "data" / "rules" / "official_domains.json"
    if dom.exists():
        brands.update(json.loads(dom.read_text(encoding="utf-8"))["brands"])
    return Lexicon(frozenset(_words_file("english_common.txt")), frozenset(_words_file("ambiguous.txt")),
                   frozenset(_words_file("names.txt")), frozenset(brands), roman, by_key)


# ---------------------------------------------------------------- operation 1: unicode
_FORMS = {"ي": "ی", "ى": "ی", "ك": "ک", "ه": "ہ", "ة": "ۃ"}
_ZW = {"​", "‍", "⁠", "﻿"}  # ZWNJ (200c) is kept: Urdu uses it inside words


def unicode_clean(s: str) -> str:
    s = unicodedata.normalize("NFC", s)
    return "".join(_FORMS.get(c, c) for c in s if c not in _ZW)


# ---------------------------------------------------------------- operation 2: spelling key
def spelling_key(word: str) -> str:
    """Lookup key for Roman spellings. "Achhaa" -> "acha", "bohat" stays "bohat"."""
    w = word.lower()
    w = re.sub(r"(.)\1+", r"\1", w)  # doubled letters
    w = re.sub(r"ee", "i", w)
    w = re.sub(r"oo", "u", w)
    return w


# ---------------------------------------------------------------- language per word
_EN_SHAPE = re.compile(r"(?:ing|tion|sion|ment|ness|able|ible|ous|ive|ful|less|ity|ally|ize|ise|ised|ized|ed|ly|er|est)$")
_ROMAN_SHAPE = re.compile(r"(?:aa|ee|oo|kh|gh|ph|bh|dh|chh)|(?:ein|ain|oon|aan|iye|iyo|ega|egi|enge|engi|una|ana|ani|ne|ta|ti|te|na|ni)$")


def _first_guess(tok: Tok, sentence_start: bool, lex: Lexicon) -> str:
    t = tok.text
    if re.search(r"[؀-ۿ]", t):
        return "ur"
    if not re.search(r"[a-z]", t, re.I):
        return "other"
    w = t.lower().replace("’", "'")
    if w in lex.brands:
        return "brand"
    in_en, in_ro = w in lex.english, w in lex.roman
    if w in lex.ambiguous:
        return "?"
    if in_en or (t.isupper() and 2 <= len(t) <= 6):  # English words and acronyms (OTP, ATM) stay as written
        return "en"
    if in_ro:
        return "roman" if not _EN_SHAPE.search(w) and len(w) <= 4 else "roman~"  # long loanwords may be English
    if w in lex.names or (t[:1].isupper() and not t.isupper() and not sentence_start):
        return "name"
    if spelling_key(w) in lex.by_key:
        return "roman~"
    if len(w) > 4 and _EN_SHAPE.search(w):
        return "en~"
    if _ROMAN_SHAPE.search(w):
        return "roman~"
    return "?"


def word_languages(toks: list[Tok]) -> list[str | None]:
    """Language per token: ur, roman, en, name, brand, other; None for non-words.

    Ambiguous words (is, to, main, par, do, log...) take the language of their nearest clear neighbours.
    """
    lex = lexicon()
    out: list[str | None] = []
    start = True
    for t in toks:
        if t.kind == "word":
            out.append(_first_guess(t, start, lex))
            start = False
        else:
            out.append(None)
            if t.kind == "punct" and t.text in ".!?؟۔":
                start = True
    words = [i for i, x in enumerate(out) if x is not None]
    val = {"en": 1.0, "en~": 0.5, "roman": -1.0, "roman~": -0.5, "ur": -1.0}
    total = sum(val.get(out[i] or "", 0.0) for i in words)

    def context(pos: int) -> float:
        sc = 0.0
        for dist, j in enumerate(reversed(words[max(0, pos - 3):pos]), 1):
            sc += val.get(out[j] or "", 0.0) / dist
        for dist, j in enumerate(words[pos + 1:pos + 4], 1):
            sc += val.get(out[j] or "", 0.0) / dist
        return sc

    final = list(out)
    for pos, i in enumerate(words):
        g = out[i]
        if g not in ("?", "en~", "roman~"):
            continue
        sc = context(pos) + {"?": 0.0, "en~": 0.75, "roman~": -0.75}[g]
        if sc == 0:
            sc = total
        final[i] = "en" if sc > 0 else "roman"
    out = final
    return out


# ---------------------------------------------------------------- operation 3: transliterate
@dataclass(frozen=True)
class Piece:
    start: int  # original, code points
    end: int
    text: str  # original text
    out: str  # output text
    kind: str  # token kind
    lang: str | None
    source: str  # kept | unicode | user | dictionary | similar_word | phonetic


@dataclass(frozen=True)
class NormResult:
    original: str
    output: str
    pieces: tuple[Piece, ...]
    version: str = LANG_VERSION

    def to_dict(self) -> dict:
        return {"original": self.original, "output": self.output, "version": self.version,
                "pieces": [p.__dict__ for p in self.pieces if p.kind != "space"]}


def _lev1(a: str, b: str) -> bool:
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b, strict=True)) == 1
    if len(a) > len(b):
        a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))


def _similar(word: str, lex: Lexicon) -> str | None:
    """One clear near match only (edit distance 1 on spelling keys, 5+ letters). Never guess between two."""
    k = spelling_key(word)
    if len(k) < 5:
        return None
    hits = {v for kk, v in lex.by_key.items() if len(kk) >= 4 and _lev1(k, kk)}
    return next(iter(hits)) if len(hits) == 1 else None


def roman_word(word: str, glossary: dict[str, str] | None = None) -> tuple[str, str]:
    """(urdu, source) for one Roman Urdu word."""
    lex = lexicon()
    w = word.lower()
    if glossary and w in glossary:
        return glossary[w], "user"
    if w in lex.roman:
        return lex.roman[w], "dictionary"
    k = spelling_key(w)
    if k in lex.by_key:
        return lex.by_key[k], "similar_word"
    sim = _similar(w, lex)
    if sim:
        return sim, "similar_word"
    return phonetic(w), "phonetic"


def normalize(text: str, glossary: dict[str, str] | None = None, target: str = "urdu") -> NormResult:
    """Roman Urdu words -> Urdu script. English, names, brands, numbers, links and spaces stay as they are."""
    if target != "urdu":
        raise ValueError("only target='urdu' is offered")
    gl = {k.lower(): v for k, v in (glossary or {}).items()}
    toks = tokenize(text)
    langs = word_languages(toks)
    pieces: list[Piece] = []
    for t, lang in zip(toks, langs, strict=True):
        if t.kind == "word" and lang == "roman":
            out, src = roman_word(t.text, gl)
        elif t.kind == "word" and t.text.lower() in gl:
            out, src = gl[t.text.lower()], "user"
        elif t.kind == "word" and lang == "ur":
            out = unicode_clean(t.text)
            src = "unicode" if out != t.text else "kept"
        else:
            out, src = t.text, "kept"
        pieces.append(Piece(t.start, t.end, t.text, out, t.kind, lang, src))
    return NormResult(text, "".join(p.out for p in pieces), tuple(pieces))


def out_to_original(res: NormResult, out_start: int, out_end: int) -> tuple[int, int]:
    """Map a span of `res.output` back to the user's original text (whole pieces only)."""
    pos, hits = 0, []
    for p in res.pieces:
        a, b = pos, pos + len(p.out)
        pos = b
        if p.kind != "space" and a < out_end and out_start < b:
            hits.append(p)
    if not hits:
        return (0, 0)
    return (hits[0].start, hits[-1].end)


def fix_word(res: NormResult, word: str, new_out: str) -> NormResult:
    """Batch fix: every copy of `word` gets `new_out`, marked as the user's choice. The old result is unchanged (undo)."""
    w = word.lower()
    pieces = tuple(replace(p, out=new_out, source="user") if p.kind == "word" and p.text.lower() == w else p
                   for p in res.pieces)
    return NormResult(res.original, "".join(p.out for p in pieces), pieces, res.version)


# ---------------------------------------------------------------- phonetic fallback
_DI = {"kh": "خ", "gh": "غ", "sh": "ش", "ch": "چ", "zh": "ژ", "ph": "پھ", "th": "تھ", "bh": "بھ", "dh": "دھ",
       "jh": "جھ", "rh": "ڑھ"}
_CONS = {"b": "ب", "p": "پ", "t": "ت", "d": "د", "r": "ر", "z": "ز", "s": "س", "f": "ف", "q": "ق", "k": "ک",
         "g": "گ", "l": "ل", "m": "م", "n": "ن", "w": "و", "v": "و", "h": "ہ", "y": "ی", "j": "ج", "c": "ک", "x": "کس"}
_VOW = "aeiou"


def phonetic(word: str) -> str:
    """Rule-based Roman -> Urdu spelling for words no list knows.

    Urdu writes long vowels and drops most short ones inside a word: "kal" -> کل, "kaam" -> کام, "hoon" -> ہوں.
    """
    w = re.sub(r"([b-df-hj-np-tv-z])", r"", word.lower())  # double consonants -> one
    w = re.sub(r"[^a-z]", "", w)
    if not w:
        return word
    out: list[str] = []
    i, n = 0, len(w)
    while i < n:
        two, ch = w[i:i + 2], w[i]
        first, rest = i == 0, w[i:]
        if ch in _VOW:
            m = re.match(r"aa|ee|ii|oo|uu|ai|ay|ae|ei|au|ou|a|e|i|o|u", rest)
            v = m.group() if m else ch
            end = i + len(v) == n
            nxt_n_end = w[i + len(v):] == "n"
            if first:
                out.append({"aa": "آ", "a": "ا", "e": "ای", "ee": "ای", "i": "ا", "ii": "ای", "o": "او", "oo": "او",
                            "u": "ا", "uu": "او", "ai": "اے", "ay": "اے", "ae": "اے", "ei": "ای", "au": "او",
                            "ou": "او"}.get(v, "ا"))
            elif w[i + len(v):] == "h" and len(v) == 1:
                out.append("")  # yeh -> یہ, woh -> وہ
            elif end:
                out.append({"a": "ا", "aa": "ا", "e": "ے", "i": "ی", "ee": "ی", "ii": "ی", "o": "و", "oo": "و",
                            "u": "و", "uu": "و", "ai": "ے", "ay": "ے", "ae": "ے", "ei": "ے", "au": "و",
                            "ou": "و"}.get(v, ""))
            else:
                out.append({"a": "", "i": "", "u": "", "aa": "ا", "e": "ی", "ee": "ی", "ii": "ی", "o": "و", "oo": "و",
                            "uu": "و", "ai": "ی", "ay": "ی", "ae": "ائ", "ei": "ی", "au": "و", "ou": "و"}.get(v, ""))
            if nxt_n_end and len(v) == 2 or nxt_n_end and v in ("o", "e"):
                out.append("ں")
                i += len(v) + 1
                continue
            i += len(v)
            continue
        if two in _DI:
            out.append(_DI[two])
            i += 2
            continue
        if ch == "h" and i == n - 1 and i > 0 and w[i - 1] in _VOW:
            out.append("ہ")  # yeh, woh, subah
        else:
            out.append(_CONS.get(ch, ""))
        i += 1
    return "".join(out)


# ---------------------------------------------------------------- operation 4: translate
def translate(text: str, target: str) -> str:
    raise NotImplementedError("translation is not offered (MASTER_PLAN Phase 3)")


__all__ = ["LANG_VERSION", "NormResult", "Piece", "Tok", "cp_to_utf16", "fix_word", "lexicon", "normalize", "out_to_original",
           "phonetic", "roman_word", "spelling_key", "tokenize", "translate", "unicode_clean", "word_languages"]
