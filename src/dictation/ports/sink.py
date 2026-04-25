from __future__ import annotations

from typing import Protocol


class OutputSinkPort(Protocol):
    def emit(self, text: str) -> None: ...
