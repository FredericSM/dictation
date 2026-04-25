from __future__ import annotations

import numpy as np

from dictation.domain.models import AudioChunk, Transcript
from dictation.domain.pipeline import DictationPipeline


class FakeAudioSource:
    def __init__(self, audio: AudioChunk) -> None:
        self._audio = audio
        self.started = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> AudioChunk:
        return self._audio


class FakeTranscriber:
    def __init__(self, transcript: Transcript) -> None:
        self._transcript = transcript
        self.calls: list[tuple[AudioChunk, str | None]] = []

    def transcribe(self, audio: AudioChunk, language: str | None = None) -> Transcript:
        self.calls.append((audio, language))
        return self._transcript


class FakeSink:
    def __init__(self) -> None:
        self.emitted: list[str] = []

    def emit(self, text: str) -> None:
        self.emitted.append(text)


def _audio(seconds: float, sample_rate: int = 16000) -> AudioChunk:
    n = int(seconds * sample_rate)
    return AudioChunk(samples=np.zeros(n, dtype=np.float32), sample_rate=sample_rate)


def test_pipeline_emits_transcript_on_release():
    src = FakeAudioSource(_audio(1.0))
    tx = FakeTranscriber(Transcript(text="hello world", language="en"))
    sink = FakeSink()
    pipeline = DictationPipeline(src, tx, sink)

    pipeline.on_press(language="en")
    pipeline.on_release()

    assert src.started
    assert len(tx.calls) == 1
    assert sink.emitted == ["hello world"]


def test_pipeline_passes_language_hint_to_transcriber():
    src = FakeAudioSource(_audio(1.0))
    tx = FakeTranscriber(Transcript(text="bonjour"))
    sink = FakeSink()
    pipeline = DictationPipeline(src, tx, sink)

    pipeline.on_press(language="fr")
    pipeline.on_release()

    assert tx.calls[0][1] == "fr"


def test_pipeline_passes_none_language_for_auto_detect():
    src = FakeAudioSource(_audio(1.0))
    tx = FakeTranscriber(Transcript(text="x"))
    sink = FakeSink()
    pipeline = DictationPipeline(src, tx, sink)

    pipeline.on_press(language=None)
    pipeline.on_release()

    assert tx.calls[0][1] is None


def test_pipeline_skips_audio_below_min_duration():
    src = FakeAudioSource(_audio(0.05))
    tx = FakeTranscriber(Transcript(text="should not appear"))
    sink = FakeSink()
    pipeline = DictationPipeline(src, tx, sink)

    pipeline.on_press(language="fr")
    pipeline.on_release()

    assert tx.calls == []
    assert sink.emitted == []


def test_pipeline_ignores_release_without_press():
    src = FakeAudioSource(_audio(1.0))
    tx = FakeTranscriber(Transcript(text="x"))
    sink = FakeSink()
    pipeline = DictationPipeline(src, tx, sink)

    pipeline.on_release()

    assert tx.calls == []
    assert sink.emitted == []


def test_pipeline_emits_nothing_for_empty_transcript():
    src = FakeAudioSource(_audio(1.0))
    tx = FakeTranscriber(Transcript(text=""))
    sink = FakeSink()
    pipeline = DictationPipeline(src, tx, sink)

    pipeline.on_press(language="fr")
    pipeline.on_release()

    assert sink.emitted == []
