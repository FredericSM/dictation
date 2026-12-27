from __future__ import annotations

import sys
import threading
import time
from collections.abc import Callable
from typing import Any

import structlog
from pynput import keyboard

log = structlog.get_logger(__name__)

_CHECK_INTERVAL_SECONDS = 1.0


def build_listener(
    on_press: Callable[..., None],
    on_release: Callable[..., None],
    on_recovered: Callable[[], None],
) -> keyboard.Listener:
    """Build a keyboard listener that, on macOS, survives being disabled by the OS."""
    if sys.platform != "darwin":
        return keyboard.Listener(on_press=on_press, on_release=on_release)

    import Quartz

    class ResilientListener(keyboard.Listener):
        """Re-enables the event tap, which macOS disables when a callback is slow.

        pynput enables it once at startup and never checks it again, so the process
        would stay alive but deaf. Relies on pynput's private `_create_event_tap`.
        """

        def _create_event_tap(self) -> Any:  # opaque CFMachPort
            tap = super()._create_event_tap()
            if tap is not None:
                threading.Thread(
                    target=self._watch, args=(tap,), name="tap-watchdog", daemon=True
                ).start()
            return tap

        def _watch(self, tap: Any) -> None:  # opaque CFMachPort
            while self.running:
                time.sleep(_CHECK_INTERVAL_SECONDS)
                if not Quartz.CGEventTapIsEnabled(tap):
                    Quartz.CGEventTapEnable(tap, True)
                    log.warning("keyboard_listener_reenabled")
                    on_recovered()

    return ResilientListener(on_press=on_press, on_release=on_release)
