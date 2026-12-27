from __future__ import annotations

import threading

# PortAudio is not thread-safe: recording (keyboard thread) and the tick
# (transcription thread) must not open or close streams concurrently.
PORTAUDIO_LOCK = threading.Lock()
