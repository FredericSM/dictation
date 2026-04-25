from __future__ import annotations

import structlog

from ..ports.audio_source import AudioSourcePort
from ..ports.sink import OutputSinkPort
from ..ports.transcriber import TranscriberPort

log = structlog.get_logger(__name__)

_MIN_DURATION_SECONDS = 0.2


class DictationPipeline:
    def __init__(
        self,
        audio_source: AudioSourcePort,
        transcriber: TranscriberPort,
        sink: OutputSinkPort,
    ) -> None:
        self._audio_source = audio_source
        self._transcriber = transcriber
        self._sink = sink
        self._recording = False
        self._language: str | None = None

    def on_press(self, language: str | None) -> None:
        if self._recording:
            return
        self._recording = True
        self._language = language
        log.info("recording_started", language=language)
        self._audio_source.start()

    def on_release(self) -> None:
        if not self._recording:
            return
        self._recording = False
        language = self._language
        try:
            audio = self._audio_source.stop()
            log.info("recording_stopped", duration_s=round(audio.duration_seconds, 2))

            if audio.duration_seconds < _MIN_DURATION_SECONDS:
                log.info("audio_too_short_skipped")
                return

            transcript = self._transcriber.transcribe(audio, language=language)
            log.info(
                "transcribed",
                language=transcript.language,
                text=transcript.text,
            )

            if transcript.text:
                self._sink.emit(transcript.text)
        # Long-running daemon: never let one bad utterance kill the listener.
        except Exception as exc:
            log.exception("utterance_failed", error=str(exc))
