from __future__ import annotations

from typing import Protocol

from ..domain.models import AudioChunk, Transcript


class TranscriberPort(Protocol):
    def transcribe(self, audio: AudioChunk, language: str | None = None) -> Transcript:
        """language=None means auto-detect; an ISO code (e.g. "fr") pins the language."""
        ...
