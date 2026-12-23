"""L1 — clean copy for matching.

The original text is never changed. `clean()` returns a second string for matching plus a map
from every character of that string back to its position in the original, so we can highlight
the user's own words.

Steps, in order (each keeps the map):
1. Unicode NFKC per character, lower case
2. drop zero-width and format characters, Arabic diacritics
3. unify Arabic/Urdu letter forms (ي→ی, ك→ک, ه→ہ) and digits (۰-۹, ٠-٩ → 0-9)
4. emoji and symbols between letters are dropped (O😀TP → otp)
5. look-alike letters (Cyrillic/Greek → Latin) only inside words that also have Latin letters
6. '-', '_', '.' between two letters become a word border or a join mark
7. runs of 3+ same letter become 2 (feeeee → fee)
8. spaced or dotted single characters are joined (O T P → otp), long runs split into known words
9. leetspeak inside words that mix letters and digits (pr0c3ss → process)
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

_ZERO_WIDTH = {"​", "‌", "‍", "⁠", "﻿", "­", "‎", "‏", "؜"}
_ARABIC_DIACRITICS = re.compile(r"[ً-ٰٟۖ-ۭ]")
_LETTER_FORMS = {"ي": "ی", "ى": "ی", "ك": "ک", "ه": "ہ", "ۀ": "ہ", "ة": "ہ"}
_DIGITS = {chr(0x06F0 + i): str(i) for i in range(10)} | {chr(0x0660 + i): str(i) for i in range(10)}
_HOMOGLYPHS = {
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ј": "j", "ѕ": "s",
    "ԁ": "d", "ɡ": "g", "к": "k", "м": "m", "т": "t", "в": "b", "н": "h",
    "α": "a", "ο": "o", "ε": "e", "ρ": "p", "ι": "i", "κ": "k", "ν": "v", "τ": "t",
}
_LEET = {"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a", "$": "s"}
_LATIN = re.compile(r"[a-z]")


@dataclass(frozen=True)
class CleanText:
    original: str
    text: str
    src: tuple[int, ...]  # src[i] = index in original of text[i]

    def span_to_original(self, start: int, end: int) -> tuple[int, int]:
        """Map a [start, end) span of the clean text to the original text (code points)."""
        if start >= end or not self.src:
            return (0, 0)
        return (self.src[start], self.src[end - 1] + 1)


def _is_word_char(ch: str) -> bool:
    return ch.isalnum()


def _words(chars: list[tuple[str, int]]) -> list[tuple[int, int]]:
    """Index ranges [s, e) of runs of word characters (plus leet symbols)."""
    out, s = [], None
    for i, (c, _) in enumerate(chars):
        w = _is_word_char(c) or c in "@$"
        if w and s is None:
            s = i
        elif not w and s is not None:
            out.append((s, i))
            s = None
    if s is not None:
        out.append((s, len(chars)))
    return out


_JOIN = "\u0000"  # internal marker for "-_." between letters; never left in the output


def _is_symbol(c: str) -> bool:
    return (unicodedata.category(c) in ("So", "Sk", "Mn") and not _ARABIC_DIACRITICS.match(c)) or c in ("\ufe0f", "\u20e3")


def _segment(s: str, vocab: frozenset[str]) -> list[int]:
    """Cut positions that split `s` into the fewest known words (each 2+ letters), or [] if none."""
    n = len(s)
    best: list[tuple[int, int] | None] = [None] * (n + 1)  # (words, previous cut)
    best[0] = (0, -1)
    for i in range(1, n + 1):
        for j in range(max(0, i - 20), i - 1):
            if best[j] is not None and s[j:i] in vocab:
                cand = (best[j][0] + 1, j)
                if best[i] is None or cand[0] < best[i][0]:
                    best[i] = cand
    if best[n] is None or best[n][0] < 2:
        return []
    cuts, i = [], n
    while i > 0:
        j = best[i][1]
        if j > 0:
            cuts.append(j)
        i = j
    return sorted(cuts)


def clean(original: str, vocab: frozenset[str] | None = None) -> CleanText:
    chars: list[tuple[str, int]] = []
    # 1-3: per-character normalisation
    for i, ch in enumerate(original):
        cat = unicodedata.category(ch)
        if ch in _ZERO_WIDTH or cat == "Cf" or (cat == "Cc" and ch not in "\n\r\t"):
            continue
        for c in unicodedata.normalize("NFKC", ch).lower():
            if _ARABIC_DIACRITICS.match(c):
                continue
            c = _LETTER_FORMS.get(c, c)
            c = _DIGITS.get(c, c)
            chars.append((c, i))

    # 4: emoji and symbols inside a word are dropped (O😀TP -> otp)
    keep: list[tuple[str, int]] = []
    k = 0
    while k < len(chars):
        c, i = chars[k]
        if _is_symbol(c) and keep and keep[-1][0].isalpha():
            j = k
            while j < len(chars) and _is_symbol(chars[j][0]):
                j += 1
            if j < len(chars) and chars[j][0].isalpha():
                k = j
                continue
        keep.append((c, i))
        k += 1
    chars = keep

    # 5: look-alike letters, only in words that also have Latin letters
    for s, e in _words(chars):
        word = "".join(c for c, _ in chars[s:e])
        if _LATIN.search(word) and any(c in _HOMOGLYPHS for c in word):
            for k in range(s, e):
                c, i = chars[k]
                chars[k] = (_HOMOGLYPHS.get(c, c), i)

    # 6: joiners between letters (or a letter and a digit) become a join mark; ". ." between letters is a border
    out: list[tuple[str, int]] = []
    k = 0
    while k < len(chars):
        c, i = chars[k]
        if (c == "." and k + 2 < len(chars) and chars[k + 1][0] == " " and chars[k + 2][0] == "."
                and out and out[-1][0].isalnum() and k + 3 < len(chars) and chars[k + 3][0].isalnum()):
            out.append((" ", chars[k + 1][1]))
            k += 3
            continue
        out.append((c, i))
        k += 1
    chars = out
    for k in range(1, len(chars) - 1):
        a, b = chars[k - 1][0], chars[k + 1][0]
        if chars[k][0] in "-_." and a.isalnum() and b.isalnum() and (a.isalpha() or b.isalpha()):
            chars[k] = (_JOIN, chars[k][1])

    # 7: 3+ repeats of the same letter -> 2
    out = []
    for c, i in chars:
        if c.isalpha() and len(out) >= 2 and out[-1][0] == c and out[-2][0] == c:
            continue
        out.append((c, i))
    chars = out

    # 8: join spaced or dotted single characters: "o t p" -> "otp", "a.p.n.a o-t-p" -> "apna otp".
    # A run that uses join marks keeps its real spaces as word borders. A space-only run that forms
    # one long string is split into known words when a word list is given ("otpbhejo" -> "otp bhejo").
    text = "".join(c for c, _ in chars)
    out = []
    last = 0
    for m in re.finditer(rf"(?<![a-z0-9])[a-z0-9](?:[ {_JOIN}][a-z0-9])+(?![a-z0-9])", text):
        seg = chars[m.start():m.end()]
        has_join = any(c == _JOIN for c, _ in seg)
        n_items = sum(1 for c, _ in seg if c not in (" ", _JOIN))
        if not any(c.isalpha() for c, _ in seg) or (not has_join and n_items < 3):
            continue
        out.extend(chars[last:m.start()])
        groups: list[list[tuple[str, int]]] = [[]]
        for c, i in seg:
            if c == " " and has_join:
                groups.append([])
            elif c not in (" ", _JOIN):
                groups[-1].append((c, i))
        for gi, g in enumerate(x for x in groups if x):
            if gi:
                out.append((" ", g[0][1]))
            cuts = _segment("".join(c for c, _ in g), vocab) if (vocab and not has_join and len(g) >= 5) else []
            for ci, (c, i) in enumerate(g):
                if ci in cuts:
                    out.append((" ", i))
                out.append((c, i))
        last = m.end()
    out.extend(chars[last:])
    chars = [(" " if c == _JOIN else c, i) for c, i in out]

    # 9: leetspeak inside words that mix letters and digits (pr0c3ss -> process, j0b -> job)
    for s, e in _words(chars):
        word = "".join(c for c, _ in chars[s:e])
        if _LATIN.search(word) and any(c.isdigit() or c in "@$" for c in word) and not word.isdigit():
            if not re.fullmatch(r"\d{2,}[a-z]{1,3}|\d+(?:rs|k|pkr|gb|mb|kg|am|pm|st|nd|rd|th)", word):
                for k in range(s, e):
                    c, i = chars[k]
                    chars[k] = (_LEET.get(c, c), i)

    return CleanText(original, "".join(c for c, _ in chars), tuple(i for _, i in chars))


_TOKEN = re.compile(r"\w+", re.UNICODE)


@dataclass(frozen=True)
class Token:
    text: str
    start: int  # in clean text
    end: int


def tokens(ct: CleanText) -> list[Token]:
    return [Token(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(ct.text)]
