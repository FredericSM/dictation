from __future__ import annotations

import platform

import pytest

from dictation.config import Settings, _default_transcriber, _default_triggers


def test_default_transcriber_picks_mlx_on_apple_silicon() -> None:
    if platform.system() == "Darwin" and platform.machine() == "arm64":
        assert _default_transcriber() == "mlx-whisper"
    else:
        assert _default_transcriber() == "faster-whisper"


def test_default_triggers_use_cmd_r_on_macos_only() -> None:
    triggers = _default_triggers()
    if platform.system() == "Darwin":
        assert triggers == {"alt_r": "fr", "cmd_r": "en"}
    else:
        assert triggers == {"alt_r": "fr", "ctrl_r": "en"}


def test_settings_use_platform_defaults_when_unset() -> None:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.transcriber == _default_transcriber()
    assert settings.triggers == _default_triggers()
    assert settings.model_name is None


def test_triggers_parsed_from_env_json(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DICTATION_TRIGGERS", '{"f5": "en", "f6": null}')
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.triggers == {"f5": "en", "f6": None}


def test_transcriber_can_be_overridden_via_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DICTATION_TRANSCRIBER", "faster-whisper")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.transcriber == "faster-whisper"
