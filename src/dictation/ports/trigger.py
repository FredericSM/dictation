from __future__ import annotations

from collections.abc import Callable
from typing import Protocol


class TriggerPort(Protocol):
    """Blocks the calling thread, invoking callbacks on press/release of a trigger key.

    The language hint passed to on_press identifies which key was pressed (one key
    per language). None means "auto-detect".
    """

    def run(
        self,
        on_press: Callable[[str | None], None],
        on_release: Callable[[], None],
    ) -> None: ...
