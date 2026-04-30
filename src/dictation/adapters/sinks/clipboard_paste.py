from __future__ import annotations

import platform
import time

import pyperclip
from pynput.keyboard import Controller, Key

from ..audio.notification import play_tick


class ClipboardPasteSink:
    """Copies text to the clipboard, then simulates the OS paste shortcut.

    macOS: Cmd+V. Linux/Windows: Ctrl+V.
    """

    def __init__(self, paste_delay_seconds: float = 0.05) -> None:
        self._kb = Controller()
        self._paste_delay = paste_delay_seconds
        self._modifier = self._modifier_for_os()

    @staticmethod
    def _modifier_for_os() -> Key:
        match platform.system():
            case "Darwin":
                return Key.cmd
            case "Linux" | "Windows":
                return Key.ctrl
            case other:
                raise RuntimeError(f"Unsupported OS for clipboard paste: {other}")

    def emit(self, text: str) -> None:
        if not text:
            return
        pyperclip.copy(text)
        play_tick()
        time.sleep(self._paste_delay)
        with self._kb.pressed(self._modifier):
            self._kb.press("v")
            self._kb.release("v")
