from __future__ import annotations

from collections.abc import Callable, Mapping

from pynput import keyboard


class HoldKeyTrigger:
    """Push-to-talk with one key per language.

    Each key in `key_to_language` is a `pynput.keyboard.Key` name (e.g. "alt_r",
    "cmd_r", "f5"). The mapped language is passed to `on_press`. While one key is
    held, presses of other mapped keys are ignored to avoid mid-recording switches.
    """

    def __init__(self, key_to_language: Mapping[str, str | None]) -> None:
        if not key_to_language:
            raise ValueError("HoldKeyTrigger requires at least one key mapping")
        self._mapping: dict[keyboard.Key, str | None] = {}
        for name, language in key_to_language.items():
            try:
                key = getattr(keyboard.Key, name)
            except AttributeError as exc:
                raise ValueError(
                    f"Unknown pynput Key name: {name!r}. "
                    f"See https://pynput.readthedocs.io/en/latest/keyboard.html#pynput.keyboard.Key"
                ) from exc
            self._mapping[key] = language
        self._active: keyboard.Key | None = None

    def run(
        self,
        on_press: Callable[[str | None], None],
        on_release: Callable[[], None],
    ) -> None:
        def _on_press(key: keyboard.Key | keyboard.KeyCode | None) -> None:
            if key in self._mapping and self._active is None:
                self._active = key  # type: ignore[assignment]
                on_press(self._mapping[key])  # type: ignore[index]

        def _on_release(key: keyboard.Key | keyboard.KeyCode | None) -> None:
            if key == self._active:
                self._active = None
                on_release()

        with keyboard.Listener(on_press=_on_press, on_release=_on_release) as listener:
            listener.join()
