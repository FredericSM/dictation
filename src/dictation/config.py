from __future__ import annotations

import platform
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

TranscriberName = Literal["mlx-whisper", "faster-whisper"]
SinkName = Literal["clipboard-paste", "stdout"]


def _default_transcriber() -> TranscriberName:
    """MLX is GPU-accelerated on Apple Silicon; faster-whisper handles everything else."""
    match (platform.system(), platform.machine()):
        case ("Darwin", "arm64"):
            return "mlx-whisper"
        case _:
            return "faster-whisper"


def _default_triggers() -> dict[str, str | None]:
    """`cmd_r` only exists on macOS; use `ctrl_r` as the second trigger elsewhere."""
    match platform.system():
        case "Darwin":
            return {"alt_r": "fr", "cmd_r": "en"}
        case _:
            return {"alt_r": "fr", "ctrl_r": "en"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DICTATION_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    transcriber: TranscriberName = Field(default_factory=_default_transcriber)
    # None = let the chosen adapter pick its own default (turbo on both backends).
    model_name: str | None = None

    triggers: dict[str, str | None] = Field(default_factory=_default_triggers)

    sample_rate: int = 16000
    channels: int = 1

    sink: SinkName = "clipboard-paste"

    log_level: str = "INFO"
