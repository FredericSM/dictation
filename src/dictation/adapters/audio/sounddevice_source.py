from __future__ import annotations

import threading
from typing import Any

import numpy as np
import sounddevice as sd

from ...domain.models import AudioChunk
from .portaudio import PORTAUDIO_LOCK


class SoundDeviceAudioSource:
    """Captures mono float32 audio from the default input device."""

    def __init__(self, sample_rate: int = 16000, channels: int = 1) -> None:
        self._sample_rate = sample_rate
        self._channels = channels
        self._frames: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None
        self._lock = threading.Lock()

    def _callback(
        self, indata: np.ndarray, frames: int, time_info: Any, status: sd.CallbackFlags
    ) -> None:
        if status:
            # Status flags from PortAudio (overflow, underflow). Non-fatal — we just keep recording.
            pass
        with self._lock:
            self._frames.append(indata.copy())

    def start(self) -> None:
        if self._stream is not None:
            return
        with self._lock:
            self._frames = []
        with PORTAUDIO_LOCK:
            stream = sd.InputStream(
                samplerate=self._sample_rate,
                channels=self._channels,
                dtype="float32",
                callback=self._callback,
            )
            try:
                stream.start()
            except sd.PortAudioError:
                stream.close()
                raise
        self._stream = stream

    def stop(self) -> AudioChunk:
        if self._stream is None:
            return AudioChunk(
                samples=np.zeros(0, dtype=np.float32), sample_rate=self._sample_rate
            )
        # Cleared first so a failing stop doesn't block every later recording.
        stream, self._stream = self._stream, None
        with PORTAUDIO_LOCK:
            try:
                stream.stop()
            finally:
                stream.close()

        with self._lock:
            frames = self._frames
            self._frames = []

        if not frames:
            return AudioChunk(
                samples=np.zeros(0, dtype=np.float32), sample_rate=self._sample_rate
            )

        samples = np.concatenate(frames, axis=0).flatten().astype(np.float32, copy=False)
        return AudioChunk(samples=samples, sample_rate=self._sample_rate)
