"""L2 signals and L4 link checks.

Concepts are small word lists (Urdu script, Roman Urdu, English) in `data/rules/signals.json`.
A signal fires when all its concepts appear (optionally within a token window) and the
"negatable" concept is not preceded by a negation ("OTP kisi ko mat dein").
Links are only read as text. They are never opened (SSRF).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from app.config import ROOT, get_settings
from app.engine.clean import CleanText, Token, tokens

_URL = re.compile(r"(?:https?://|www\.)[^\s<>\"']+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|pk|net|org|top|xyz|info|online|site|link|click|shop|live|biz|co|io|me|ly|gd|at|cc|help|support|services|icu|buzz|cyou|vip|club|website|space|fun|store|app|page)(?:/[^\s<>\"']*)?", re.I)
NEG_WINDOW = 3


@dataclass(frozen=True)
class Occurrence:
    concept: str
    first: int  # token index
    last: int  # token index, inclusive


@dataclass(frozen=True)
class SignalHit:
    id: str
    labels: tuple[str, ...]
    strength: str  # strong | medium | weak
    spans: tuple[tuple[int, int], ...]  # original-text code point spans
    model_assist: bool = True  # may the model raise this weak signal to 'careful'?


@dataclass(frozen=True)
class Rules:
    version: str
    concepts: dict[str, list[tuple[str, ...]]]
    signals: list[dict]
    patterns: dict[str, list[re.Pattern[str]]]
    brands: dict[str, list[str]]
    shorteners: frozenset[str]
    common_words: frozenset[str]
    vocab: frozenset[str]  # known single words, used to split joined spaced letters


def _squeeze(w: str) -> str:
    """Repeated letters count once when matching: "otttp" and "otp" are the same word."""
    return re.sub(r"(.)\1+", r"\1", w)


def _same(ws: list[str], term: tuple[str, ...]) -> bool:
    """Word-by-word match. A stretched word ("ottp", "accoount") matches the listed word; a shorter one does not
    ("cv" is not "cvv")."""
    for w, t in zip(ws, term, strict=True):
        if w != t and not (len(w) > len(t) and w.isalpha() and _squeeze(w) == _squeeze(t)):
            return False
    return True


def _split(term: str) -> tuple[str, ...]:
    return tuple(re.findall(r"\w+", term.lower()))


@lru_cache(maxsize=4)
def load_rules(rules_dir: Path | None = None) -> Rules:
    d = rules_dir or get_settings().rules_dir
    raw = json.loads((d / "signals.json").read_text(encoding="utf-8"))
    dom = json.loads((d / "official_domains.json").read_text(encoding="utf-8"))
    common = set()
    for line in (d / "common_words.txt").read_text(encoding="utf-8").splitlines():
        if not line.startswith("#"):
            common.update(line.split())
    try:
        from app.utils.roman_urdu_map import ROMAN_TO_URDU

        common.update(k.lower() for k in ROMAN_TO_URDU)
    except ImportError:  # pragma: no cover
        pass
    concepts = {k: sorted({_split(t) for t in v if _split(t)}, key=len, reverse=True) for k, v in raw["concepts"].items()}
    vocab = {w for terms in concepts.values() for t in terms for w in t if len(w) >= 2 and w.isascii()}
    vocab |= {w for w in common if len(w) >= 2}
    patterns = {k: [re.compile(x, re.I) for x in v] for k, v in raw.get("patterns", {}).items()}
    return Rules(raw["version"], concepts, raw["signals"], patterns, dom["brands"], frozenset(dom["shorteners"]), frozenset(common),
                 frozenset(vocab))


def _levenshtein1(a: str, b: str) -> bool:
    """True when edit distance is exactly 1."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b, strict=True)) == 1
    if len(a) > len(b):
        a, b = b, a
    for i in range(len(b)):
        if b[:i] + b[i + 1 :] == a:
            return True
    return False


def _find(concept: str, terms: list[tuple[str, ...]], words: list[str], rules: Rules,
          at: dict[str, list[int]] | None = None) -> list[Occurrence]:
    """`at` maps a squeezed word to its positions, so only likely starts are compared."""
    if at is None:
        at = {}
        for k, w in enumerate(words):
            at.setdefault(_squeeze(w), []).append(k)
    out: list[Occurrence] = []
    taken: set[int] = set()
    for term in terms:  # longest first
        n = len(term)
        for i in at.get(_squeeze(term[0]), ()):
            if i + n > len(words):
                continue
            if _same(words[i : i + n], term) and not taken.intersection(range(i, i + n)):
                out.append(Occurrence(concept, i, i + n - 1))
                taken.update(range(i, i + n))
    if concept in ("INSULT", "PROFANITY"):
        singles = [t[0] for t in terms if len(t) == 1 and len(t[0]) >= 6 and t[0].isascii()]
        for i, w in enumerate(words):
            if i in taken or len(w) < 6 or w in rules.common_words or not w.isascii():
                continue
            if any(_levenshtein1(w, s) for s in singles):
                out.append(Occurrence(concept, i, i))
    return out


def _url_occurrences(ct: CleanText, toks: list[Token], rules: Rules) -> tuple[list[Occurrence], list[Occurrence]]:
    urls, lookalikes = [], []
    for m in _URL.finditer(ct.text):
        idx = [k for k, t in enumerate(toks) if t.start >= m.start() and t.end <= m.end()]
        if not idx:
            continue
        occ = Occurrence("URL", idx[0], idx[-1])
        urls.append(occ)
        raw = m.group()
        host = (urlsplit(raw if "://" in raw else "http://" + raw).hostname or "").lower()
        host_words = set(re.findall(r"[a-z0-9]+", host))
        for brand, domains in rules.brands.items():
            official = any(host == d or host.endswith("." + d) for d in domains)
            if brand in host_words and not official:
                lookalikes.append(Occurrence("LOOKALIKE_LINK", idx[0], idx[-1]))
                break
        if host in rules.shorteners:
            lookalikes.append(Occurrence("LOOKALIKE_LINK", idx[0], idx[-1]))
    return urls, lookalikes


def _pattern_occurrences(ct: CleanText, toks: list[Token], pats: list[re.Pattern[str]], concept: str) -> list[Occurrence]:
    """Regex concepts (masked swear words, money amounts) mapped back to token indexes."""
    out = []
    for pat in pats:
        for m in pat.finditer(ct.text):
            idx = [k for k, t in enumerate(toks) if t.end > m.start() and t.start < m.end()]
            if idx:
                out.append(Occurrence(concept, idx[0], idx[-1]))
    return out


def _negated(occ: Occurrence, negs: list[Occurrence]) -> bool:
    return any(0 <= occ.first - n.last - 1 < NEG_WINDOW for n in negs)


def find_signals(ct: CleanText, rules: Rules | None = None) -> list[SignalHit]:
    rules = rules or load_rules()
    toks = tokens(ct)
    words = [t.text for t in toks]
    at: dict[str, list[int]] = {}
    for k, w in enumerate(words):
        at.setdefault(_squeeze(w), []).append(k)
    occ: dict[str, list[Occurrence]] = {c: _find(c, terms, words, rules, at) for c, terms in rules.concepts.items() if terms}
    urls, look = _url_occurrences(ct, toks, rules)
    occ["URL"], occ["LOOKALIKE_LINK"] = urls, look
    for c, pats in rules.patterns.items():
        occ[c] = occ.get(c, []) + _pattern_occurrences(ct, toks, pats, c)
    # Remove words that are part of a harmless phrase: X_NOT cancels X
    # ("location pin" is not a PIN, "block karwana" is the user's own action).
    for name in [c for c in occ if c.endswith("_NOT")]:
        base, nots = name[: -len("_NOT")], occ[name]
        occ[base] = [o for o in occ.get(base, []) if not any(n.first <= o.first and o.last <= n.last for n in nots)]
    negs = occ.get("NEG", [])

    hits: list[SignalHit] = []
    for sig in rules.signals:
        groups = [g.split("|") for g in sig["all"]]
        choices: list[list[Occurrence]] = []
        for g in groups:
            cands = [o for c in g for o in occ.get(c, [])]
            if sig.get("negatable") and sig["negatable"] in g:
                cands = [o for o in cands if o.concept != sig["negatable"] or not _negated(o, negs)]
            choices.append(cands)
        if any(not c for c in choices):
            continue
        # "unless": a news report or a joke marker cancels the signal, but only when the message
        # does not also ask the reader to send or pay (so adding "haha" to a scam does not hide it).
        if sig.get("unless") and any(occ.get(c) for c in sig["unless"].split("|")):
            asks = [o for c in ("SHARE", "PAY", "TO_ME") for o in occ.get(c, []) if not _negated(o, negs)]
            if not asks:
                continue
        if len(choices[0]) < sig.get("min_count", 1):
            continue
        used = _pick(choices, sig.get("window"))
        if used is None:
            continue
        spans = []
        for o in used:
            s, e = toks[o.first].start, toks[o.last].end
            spans.append(ct.span_to_original(s, e))
        hits.append(SignalHit(sig["id"], tuple(sig["labels"]), sig["strength"], tuple(sorted(set(spans))),
                              sig.get("model_assist", True)))
    return hits


def _pick(choices: list[list[Occurrence]], window: int | None) -> list[Occurrence] | None:
    """Pick one occurrence per group, all different tokens, all within `window` tokens."""
    best: list[Occurrence] | None = None

    def rec(k: int, picked: list[Occurrence]) -> None:
        nonlocal best
        if best is not None:
            return
        if k == len(choices):
            best = list(picked)
            return
        for o in choices[k]:
            if any(not (o.last < p.first or p.last < o.first) for p in picked):
                continue
            span = [x for p in picked + [o] for x in (p.first, p.last)]
            if window is not None and max(span) - min(span) > window:
                continue
            rec(k + 1, picked + [o])

    rec(0, [])
    return best


__all__ = ["SignalHit", "find_signals", "load_rules", "ROOT"]
