"""Whisper speech-to-text (beta; Studio work starts in Phase 11).

The API checks size and real file type before calling this (audit X3). No made-up confidence
is returned (audit H13): Whisper's no_speech_prob is per segment, and it is not calibrated.
"""

from __future__ import annotations

import os
import tempfile

_SUFFIX = {"wav": ".wav", "ogg": ".ogg", "mp3": ".mp3", "m4a": ".m4a", "flac": ".flac"}


class TranscriptionModel:
    def __init__(self, model_name: str = "base"):
        self.model_name = model_name
        self.model = None
        self.error: str | None = None

    def _load(self) -> None:
        if self.model is not None:
            return
        import torch
        import whisper

        device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = whisper.load_model(self.model_name, device=device)

    def transcribe_path(self, path: str) -> str:
        self._load()
        result = self.model.transcribe(path, language="ur")
        return str(result.get("text", "")).strip()


_model: TranscriptionModel | None = None


def transcribe_bytes(data: bytes, kind: str) -> str:
    global _model
    if _model is None:
        _model = TranscriptionModel()
    fd, path = tempfile.mkstemp(suffix=_SUFFIX.get(kind, ".bin"))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        return _model.transcribe_path(path)
    finally:
        os.unlink(path)
