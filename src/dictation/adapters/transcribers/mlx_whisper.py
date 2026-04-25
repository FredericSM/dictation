from __future__ import annotations

from pathlib import Path
from typing import Any

import mlx_whisper
import structlog
from huggingface_hub import snapshot_download
from huggingface_hub.errors import LocalEntryNotFoundError

from ...domain.models import AudioChunk, Transcript

log = structlog.get_logger(__name__)

_DEFAULT_MODEL = "mlx-community/whisper-large-v3-turbo"


class MLXWhisperTranscriber:
    """Whisper transcription via Apple MLX. Default model: Large V3 Turbo (mlx-community).

    On init, the model is resolved to a local snapshot directory once. Subsequent
    transcription calls pass that local path to mlx_whisper, so no further network
    round-trips happen — runs fully offline after the initial download.
    """

    def __init__(self, model_path: str | None = None) -> None:
        self._local_path = self._resolve_local(model_path or _DEFAULT_MODEL)
        log.info("model_loaded", path=self._local_path)

    @staticmethod
    def _resolve_local(model_path: str) -> str:
        if Path(model_path).is_dir():
            return model_path
        # Cache-first: try without network. Fall back to downloading only if missing.
        try:
            return snapshot_download(repo_id=model_path, local_files_only=True)
        except LocalEntryNotFoundError:
            log.info("model_downloading", repo=model_path)
            return snapshot_download(repo_id=model_path)

    def transcribe(self, audio: AudioChunk, language: str | None = None) -> Transcript:
        result: dict[str, Any] = mlx_whisper.transcribe(
            audio.samples,
            path_or_hf_repo=self._local_path,
            language=language,
            fp16=True,
        )
        return Transcript(
            text=str(result.get("text", "")).strip(),
            language=result.get("language"),
        )
