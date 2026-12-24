"""Simpler-word suggestions for Urdu text (Phase 3.14-3.16).

Suggestions only: the user's text is never changed here. Each suggestion has exact code point positions.
Whole words only (word borders from the language engine tokenizer). Names, numbers, links and English
words are never touched. Every pair is marked `needs_review` until two native speakers approve it (★M4).
"""

from __future__ import annotations

import re

from app.engine.language import normalize, tokenize

# Reviewed status per pair. "held" pairs change the meaning (audit B4) and are never suggested.
COMPLEX_TO_SIMPLE: dict[str, str] = {
    "ضروری": "اہم",
    "معلومات": "خبر",
    "تعلیم": "پڑھائی",
    "صحت": "تندرستی",
    "حکومت": "سرکار",
    "انتظامیہ": "انتظام",
    "ترقی": "بہتری",
    "مناسب": "ٹھیک",
    "محنت": "مشقت",
    "تجارت": "کاروبار",
    "مواصلات": "رابطہ",
    "اقتصادیات": "معاشیات",
    "معاشرہ": "سماج",
    "زراعت": "کھیتی",
    "خوشحالی": "خوشی",
}
HELD: dict[str, str] = {  # changed meaning in the audit; kept here only so a reviewer can see them
    "آزادی": "چھوٹ",  # "happy independence" became "happy discount"
    "ضرورت": "لوڑ",  # Punjabi word, not Urdu
    "صنعت": "کارخانہ",  # industry is not one factory
    "ذمہ داری": "فریضہ",  # duty in a religious sense
}
REVIEW_STATUS = "needs_review"


def _is_urdu_script(text: str) -> bool:
    return bool(re.search(r"[؀-ۿ]", text))


def suggestions(text: str) -> list[dict]:
    """Simpler-word suggestions with positions in `text`. Roman Urdu is read through transliteration."""
    if not text or not text.strip():
        return []
    res = normalize(text)
    out: list[dict] = []
    pieces = [p for p in res.pieces if p.kind == "word"]
    i = 0
    while i < len(pieces):
        p = pieces[i]
        if p.lang in ("name", "brand", "en"):
            i += 1
            continue
        two = None
        if i + 1 < len(pieces):
            two = f"{p.out} {pieces[i + 1].out}"
        if two and two in COMPLEX_TO_SIMPLE:
            out.append({"start": p.start, "end": pieces[i + 1].end, "original": text[p.start:pieces[i + 1].end],
                        "suggestion": COMPLEX_TO_SIMPLE[two], "status": REVIEW_STATUS})
            i += 2
            continue
        if p.out in COMPLEX_TO_SIMPLE:
            out.append({"start": p.start, "end": p.end, "original": p.text, "suggestion": COMPLEX_TO_SIMPLE[p.out],
                        "status": REVIEW_STATUS})
        i += 1
    return out


def simplify(text: str) -> tuple[str, list[dict[str, str]]]:
    """Old interface. Returns the text unchanged and the suggestions (original, simplified, positions)."""
    if not text:
        return text, []
    sugg = suggestions(text)
    return text, [{"original": s["original"], "simplified": s["suggestion"], "start": s["start"], "end": s["end"],
                   "status": s["status"]} for s in sugg]


def get_vocabulary_level(text: str) -> dict[str, int | float]:
    """Share of words that have a simpler suggestion. A rough reading-level hint, not a grade."""
    if not text:
        return {"total_words": 0, "complex_words": 0, "complexity_ratio": 0.0}
    words = [t for t in tokenize(text) if t.kind == "word"]
    if not words:
        return {"total_words": 0, "complex_words": 0, "complexity_ratio": 0.0}
    n = len(suggestions(text))
    return {"total_words": len(words), "complex_words": n, "complexity_ratio": round(n / len(words), 3)}


__all__ = ["COMPLEX_TO_SIMPLE", "HELD", "get_vocabulary_level", "simplify", "suggestions"]
