"""The Check pipeline: L0 intake → L1 clean → L2/L4 signals → L3 model → L5 policy → L6 explain.

Four results only (A4): danger, careful, nothing, cannot. An error is never a good result.
The message text is not stored anywhere by this module.
"""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Protocol

from app.config import get_settings
from app.engine.clean import clean
from app.engine.signals import SignalHit, find_signals, load_rules

POLICY_VERSION = "policy-v0-2026.12.23"
MODEL_ASSIST_THRESHOLD = 0.90
MIN_LETTERS = 3
MIN_WORDS_FOR_MODEL_ASSIST = 4  # one or two words cannot carry a scam on their own
RESULTS = ("danger", "careful", "nothing", "cannot")
LANGS = ("en", "roman", "ur")

_SCAM = {f"S{i:02d}" for i in range(1, 15)}
_THREAT = {"A03", "A05"}
_ABUSE = {"A01", "A02", "A04", "A06", "A07"}
_SEVERITY = {"S02": 4, "S12": 4, "A03": 4, "A05": 4, "S01": 3, "S03": 3, "S04": 3, "S06": 3, "S08": 3,
             "S05": 2, "A01": 2, "A02": 2}


class Scorer(Protocol):
    state: Any
    version: str

    @property
    def is_loaded(self) -> bool: ...

    def predict(self, text: str) -> float: ...


@dataclass
class CheckResult:
    result: str
    reason: str | None = None  # only for "cannot"
    labels: list[dict] = field(default_factory=list)
    signals: list[dict] = field(default_factory=list)
    decided_by: str = ""
    model_state: str = ""
    model_score: float | None = None  # internal only, never sent to the public
    versions: dict = field(default_factory=dict)


@lru_cache(maxsize=2)
def texts() -> dict:
    return json.loads((get_settings().rules_dir / "explanations.json").read_text(encoding="utf-8"))


def _letters(text: str) -> tuple[int, int, int]:
    latin = arabic = other = 0
    for ch in text:
        if not ch.isalpha():
            continue
        name = unicodedata.name(ch, "")
        if name.startswith("LATIN"):
            latin += 1
        elif name.startswith("ARABIC"):
            arabic += 1
        else:
            other += 1
    return latin, arabic, other


def intake(text: str) -> str | None:
    """L0. Returns a 'cannot' reason, or None when the text can be checked."""
    if text is None or not text.strip():
        return "empty"
    if len(text) > get_settings().max_check_chars:
        return "too_long"
    latin, arabic, other = _letters(text)
    if latin + arabic + other < MIN_LETTERS:
        return "too_short"
    if other > latin + arabic:
        return "unsupported_language"
    return None


def _decide(hits: list[SignalHit], model_score: float | None, n_words: int) -> tuple[str, str]:
    strong = [h for h in hits if h.strength == "strong"]
    medium = {h.id for h in hits if h.strength == "medium"}
    weak = [h for h in hits if h.strength == "weak" and h.model_assist]
    if strong:
        return "danger", f"strong_signal:{strong[0].id}"
    if len(medium) >= 2:
        return "danger", "two_medium_signals"
    if medium:
        return "careful", f"medium_signal:{sorted(medium)[0]}"
    if weak and n_words >= MIN_WORDS_FOR_MODEL_ASSIST and model_score is not None and model_score >= MODEL_ASSIST_THRESHOLD:
        return "careful", f"weak_signal_plus_model:{weak[0].id}"
    return "nothing", "no_signal"


def run_check(text: str, model: Scorer | None) -> CheckResult:
    rules = load_rules()
    versions = {"policy": POLICY_VERSION, "rules": rules.version, "texts": texts()["version"],
                "model": getattr(model, "version", None)}
    model_state = getattr(getattr(model, "state", None), "value", "disabled") if model else "disabled"

    reason = intake(text)
    if reason:
        return CheckResult("cannot", reason, decided_by=f"intake:{reason}", model_state=model_state, versions=versions)

    try:
        hits = find_signals(clean(text, rules.vocab), rules)
    except Exception:  # an error must never look like a good result
        return CheckResult("cannot", "error", decided_by="error:signals", model_state=model_state, versions=versions)

    model_score: float | None = None
    if model is not None and model.is_loaded:
        try:
            model_score = model.predict(text)
        except Exception:
            model_score = None
            model_state = "failed"

    result, decided_by = _decide(hits, model_score, len(text.split()))
    # Without the model we cannot say "nothing found": that would be a false all-clear.
    if result == "nothing" and model_score is None:
        return CheckResult("cannot", "model_unavailable", decided_by="no_signal_and_no_model",
                           model_state=model_state, versions=versions)

    shown = [h for h in hits if h.strength != "weak" or result != "nothing"]
    labels: dict[str, int] = {}
    for h in shown:
        if h.strength == "weak" and result == "nothing":
            continue
        for lab in h.labels:
            labels[lab] = max(labels.get(lab, 0), _SEVERITY.get(lab, 1))
    return CheckResult(
        result=result,
        labels=[{"code": k, "severity": v} for k, v in sorted(labels.items(), key=lambda kv: (-kv[1], kv[0]))],
        signals=[{"id": h.id, "strength": h.strength, "labels": list(h.labels), "spans": [list(s) for s in h.spans]}
                 for h in shown if result != "nothing"],
        decided_by=decided_by, model_state=model_state, model_score=model_score, versions=versions,
    )


def present(res: CheckResult, lang: str = "en") -> dict:
    """Public response. No scores, no debug values (audit X12)."""
    lang = lang if lang in LANGS else "en"
    t = texts()
    codes = {lab["code"] for lab in res.labels}
    if res.result == "cannot":
        steps = t["what_to_do"]["cannot"]
    elif "A08" in codes:
        steps = t["what_to_do"]["self_harm"]
    elif codes & _THREAT:
        steps = t["what_to_do"]["threat"]
    elif codes & _SCAM:
        steps = t["what_to_do"]["scam"] if res.result == "danger" else t["what_to_do"]["careful"] + t["what_to_do"]["scam"][:1]
    elif codes & _ABUSE:
        steps = t["what_to_do"]["abuse"]
    elif res.result == "careful":
        steps = t["what_to_do"]["careful"]
    else:
        steps = t["what_to_do"]["nothing"]
    out: dict[str, Any] = {
        "result": res.result,
        "title": t["results"][res.result][lang],
        "labels": res.labels,
        "why": [{"signal": s["id"], "text": t["signals"].get(s["id"], {}).get(lang, ""), "spans": s["spans"]}
                for s in res.signals],
        "what_to_do": [s[lang] for s in steps[:3]],
        "language": lang,
        "texts_status": t["review_status"],
        "versions": {k: v for k, v in res.versions.items() if v},
    }
    if res.result == "nothing":
        out["note"] = t["nothing_note"][lang]
        out["self_checks"] = [c[lang] for c in t["self_checks"]]
    if res.result == "cannot":
        out["reason"] = res.reason
        out["note"] = t["cannot_reasons"].get(res.reason or "error", t["cannot_reasons"]["error"])[lang]
    if codes & _SCAM:
        out["already_paid"] = [s[lang] for s in t["already_paid"]]
    return out
