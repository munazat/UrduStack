"""Public API v1.

Rules: errors have one shape {code, message, request_id, field}; message text is never logged
or stored unless the user ticks a separate consent box (E2.3).
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.config import get_settings
from app.engine.check import present, run_check
from app.engine.signals import load_rules
from app.models.model_manager import get_model_manager

router = APIRouter()


def error(status: int, code: str, message: str, request: Request | None = None, field: str | None = None) -> JSONResponse:
    rid = getattr(getattr(request, "state", None), "request_id", None) or uuid.uuid4().hex
    return JSONResponse(status_code=status, content={"code": code, "message": message, "request_id": rid, "field": field})


# ---------------------------------------------------------------- health
@router.get("/health/live")
def live() -> dict:
    return {"status": "live"}


@router.get("/health/ready")
def ready() -> JSONResponse:
    mm = get_model_manager()
    body = {"status": "ready" if mm.ready() else "not_ready", "models": {"risk": mm.risk_state()},
            "rules": load_rules().version}
    return JSONResponse(status_code=200 if mm.ready() else 503, content=body)


@router.get("/health", include_in_schema=False)
def health_alias() -> JSONResponse:
    return ready()


# ---------------------------------------------------------------- check
class CheckRequest(BaseModel):
    text: str = Field(..., description="The message to check. Up to 5,000 characters.")
    lang: Literal["en", "roman", "ur"] = "en"


@router.post("/v1/check")
def check(payload: CheckRequest, request: Request) -> JSONResponse:
    limit = get_settings().max_check_chars
    if len(payload.text) > limit:
        return error(413, "text_too_long", f"Text is longer than {limit} characters. Send up to {limit}.", request, "text")
    res = run_check(payload.text, get_model_manager().risk)
    body = present(res, payload.lang)
    body["check_id"] = uuid.uuid4().hex
    request.state.decided_by = res.decided_by  # for metrics only, no text
    return JSONResponse(content=body)


# ---------------------------------------------------------------- feedback (quarantine only, X4/X5/X7)
class FeedbackRequest(BaseModel):
    check_id: str = Field(..., max_length=64, pattern=r"^[a-f0-9]{8,64}$")
    shown_result: Literal["danger", "careful", "nothing", "cannot"]
    verdict: Literal["looks_wrong", "helpful"]
    consent_to_store_text: bool = False
    text: str | None = Field(None, max_length=5000)


_DIGITS = re.compile(r"\d[\d\s-]{3,}\d")


def _redact(text: str) -> str:
    """Hide CNIC, phone, account, card and OTP numbers before saving (E2.3.3)."""
    return _DIGITS.sub("[number]", text)


def _no_formula(text: str) -> str:
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@router.post("/v1/feedback")
def feedback(payload: FeedbackRequest, request: Request) -> JSONResponse:
    if payload.text and not payload.consent_to_store_text:
        return error(400, "consent_required", "Text is saved only if you agree. Tick the box or send no text.", request, "consent_to_store_text")
    now = datetime.now(UTC)
    row = {
        "status": "quarantine",
        "received_utc": now.isoformat(timespec="seconds"),
        "delete_after_utc": (now + timedelta(days=90)).isoformat(timespec="seconds"),
        "check_id": payload.check_id,
        "shown_result": payload.shown_result,
        "verdict": payload.verdict,
        "text": _no_formula(_redact(payload.text)) if (payload.text and payload.consent_to_store_text) else None,
    }
    d = get_settings().private_dir
    d.mkdir(parents=True, exist_ok=True)
    with (d / "feedback_quarantine.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return JSONResponse(content={"status": "received"})


# ---------------------------------------------------------------- language tools (beta, Studio later)
class TextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)


class NormalizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    glossary: dict[str, str] = Field(default_factory=dict, max_length=200, description="user's own word fixes")


@router.post("/v1/normalize", tags=["beta"])
def normalize(payload: NormalizeRequest) -> dict:
    """Roman Urdu -> Urdu script. Positions are code points. Every changed word names its source; no confidence."""
    from app.engine.language import normalize as run

    gl = {k[:50]: v[:50] for k, v in payload.glossary.items()}
    out = run(payload.text, glossary=gl).to_dict()
    out["status"] = "beta: suggestions only, check before use"
    return out


# ---------------------------------------------------------------- audio (X3)
_AUDIO_MAGIC = (
    (b"RIFF", 0, "wav"), (b"OggS", 0, "ogg"), (b"ID3", 0, "mp3"), (b"\xff\xfb", 0, "mp3"), (b"\xff\xf3", 0, "mp3"),
    (b"\xff\xf2", 0, "mp3"), (b"ftyp", 4, "m4a"), (b"fLaC", 0, "flac"),
)


def sniff_audio(head: bytes) -> str | None:
    for magic, offset, kind in _AUDIO_MAGIC:
        if head[offset : offset + len(magic)] == magic:
            if kind == "wav" and head[8:12] != b"WAVE":
                return None
            return kind
    return None


@router.post("/v1/transcribe", tags=["beta"])
async def transcribe(request: Request, audio: UploadFile = File(...)) -> JSONResponse:
    limit = get_settings().max_audio_bytes
    data = await audio.read(limit + 1)
    if not data:
        return error(400, "empty_file", "The file is empty.", request, "audio")
    if len(data) > limit:
        return error(413, "file_too_large", f"Audio is larger than {limit // 2**20} MB.", request, "audio")
    if sniff_audio(data[:16]) is None:
        return error(415, "not_audio", "This file is not a supported audio file (WAV, MP3, M4A, OGG, OPUS, FLAC).", request, "audio")
    try:
        import whisper  # noqa: F401
    except ImportError:
        return error(503, "speech_unavailable", "Voice notes cannot be checked right now. This is not a result.", request)
    from app.utils.transcription import transcribe_bytes

    text = transcribe_bytes(data, sniff_audio(data[:16]) or "wav")
    return JSONResponse(content={"text": text, "status": "beta"})
