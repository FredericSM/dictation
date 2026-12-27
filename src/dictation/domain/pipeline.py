from __future__ import annotations

import queue
import threading

import structlog

from ..ports.audio_source import AudioSourcePort
from ..ports.sink import OutputSinkPort
from ..ports.transcriber import TranscriberPort
from .models import AudioChunk

log = structlog.get_logger(__name__)

_MIN_DURATION_SECONDS = 0.2


class DictationPipeline:
    """Records on the caller's thread; transcribes and emits on a single worker.

    `on_press` / `on_release` run inside the OS keyboard hook, which must return
    quickly or the OS may disable it.
    """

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
        self._not_recording = threading.Event()
        self._not_recording.set()
        self._utterances: queue.Queue[tuple[AudioChunk, str | None]] = queue.Queue()
        # Daemon: a stuck transcription must not prevent the process from exiting.
        threading.Thread(target=self._work, name="transcription", daemon=True).start()

    def on_press(self, language: str | None) -> None:
        if self._recording:
            return
        self._recording = True
        self._not_recording.clear()
        self._language = language
        log.info("recording_started", language=language)
        # An exception escaping into the keyboard hook would stop the listener.
        try:
            self._audio_source.start()
        except Exception as exc:
            self._recording = False
            self._not_recording.set()
            log.exception("recording_failed", error=str(exc))

    def on_release(self) -> None:
        if not self._recording:
            return
        self._recording = False
        try:
            audio = self._audio_source.stop()
        except Exception as exc:
            log.exception("recording_failed", error=str(exc))
            return
        finally:
            self._not_recording.set()

        log.info("recording_stopped", duration_s=round(audio.duration_seconds, 2))
        if audio.duration_seconds < _MIN_DURATION_SECONDS:
            log.info("audio_too_short_skipped")
            return
        self._utterances.put((audio, self._language))

    def wait_idle(self) -> None:
        """Block until every queued utterance has been processed."""
        self._utterances.join()

    def _work(self) -> None:
        while True:
            audio, language = self._utterances.get()
            try:
                self._process(audio, language)
            # Long-running daemon: never let one bad utterance kill the worker.
            except Exception as exc:
                log.exception("utterance_failed", error=str(exc))
            finally:
                self._utterances.task_done()

    def _process(self, audio: AudioChunk, language: str | None) -> None:
        transcript = self._transcriber.transcribe(audio, language=language)
        log.info("transcribed", language=transcript.language, text=transcript.text)
        if transcript.text:
            # The push-to-talk key is a modifier: pasting while it is held for the
            # next utterance would send e.g. Option+Cmd+V.
            self._not_recording.wait()
            self._sink.emit(transcript.text)
