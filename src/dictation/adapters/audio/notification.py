from __future__ import annotations

import numpy as np
import sounddevice as sd
import structlog

from .portaudio import PORTAUDIO_LOCK

log = structlog.get_logger(__name__)

_SAMPLE_RATE = 22050
_DURATION_S = 0.05  # 50 ms — short enough to feel like a tick, not a beep
_FREQUENCY_HZ = 1200.0
_AMPLITUDE = 0.25


def play_tick() -> None:
    """Play a brief, non-blocking tick on the default audio output.

    Failures (no output device, busy device, etc.) are swallowed so the
    notification never breaks the dictation pipeline.
    """
    try:
        n = int(_DURATION_S * _SAMPLE_RATE)
        t = np.linspace(0, _DURATION_S, n, endpoint=False, dtype=np.float32)
        tone = _AMPLITUDE * np.sin(2 * np.pi * _FREQUENCY_HZ * t)
        # 2 ms attack / 10 ms release envelope to avoid clicks at the boundaries.
        fade_in = np.minimum(t / 0.002, 1.0)
        fade_out = np.minimum((_DURATION_S - t) / 0.010, 1.0)
        envelope = (fade_in * fade_out).astype(np.float32)
        with PORTAUDIO_LOCK:
            sd.play(tone * envelope, samplerate=_SAMPLE_RATE, blocking=False)
    except Exception as exc:
        log.debug("tick_failed", error=str(exc))
