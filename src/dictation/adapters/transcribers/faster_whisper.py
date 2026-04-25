from __future__ import annotations

from pathlib import Path

import numpy as np
import structlog
from faster_whisper import WhisperModel
from faster_whisper.utils import download_model

from ...domain.models import AudioChunk, Transcript

log = structlog.get_logger(__name__)

_DEFAULT_MODEL = "large-v3-turbo"


class FasterWhisperTranscriber:
    """Whisper transcription via faster-whisper (CTranslate2).

    Cross-platform fallback used wherever MLX is not available (Intel Mac, Linux,
    Windows). Picks GPU/compute type automatically: CUDA + float16 if available,
    otherwise CPU + int8.
    """

    def __init__(self, model_path: str | None = None) -> None:
        size_or_path = model_path or _DEFAULT_MODEL
        local_path = self._resolve_local(size_or_path)
        log.info("model_loaded", path=local_path)
        self._model = WhisperModel(local_path, device="auto", compute_type="auto")

    @staticmethod
    def _resolve_local(size_or_path: str) -> str:
        if Path(size_or_path).is_dir():
            return size_or_path
        try:
            return download_model(size_or_path, local_files_only=True)
        except (OSError, FileNotFoundError, ValueError):
            log.info("model_downloading", model=size_or_path)
            return download_model(size_or_path)

    def transcribe(self, audio: AudioChunk, language: str | None = None) -> Transcript:
        segments, info = self._model.transcribe(
            audio.samples.astype(np.float32, copy=False),
            language=language,
            beam_size=5,
        )
        text = "".join(segment.text for segment in segments).strip()
        return Transcript(text=text, language=info.language)
