from __future__ import annotations

from typing import Protocol

from ..domain.models import AudioChunk


class AudioSourcePort(Protocol):
    def start(self) -> None: ...

    def stop(self) -> AudioChunk: ...
