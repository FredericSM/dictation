from __future__ import annotations

import faulthandler
import logging
import os
import signal
import sys

import structlog

from .config import Settings
from .container import build_audio_source, build_sink, build_transcriber, build_trigger
from .domain.pipeline import DictationPipeline


def _configure_logging(level: str) -> None:
    logging.basicConfig(level=level.upper(), format="%(message)s")
    for noisy in ("httpx", "huggingface_hub", "urllib3", "filelock"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.dev.ConsoleRenderer(),
        ]
    )


def _enable_freeze_diagnostics() -> None:
    """Make Ctrl+\\ print every thread's stack, then quit, even if Python is stuck."""
    faulthandler.enable()
    if sys.platform != "win32":
        faulthandler.register(signal.SIGQUIT, all_threads=True, chain=True)


def main() -> None:
    _enable_freeze_diagnostics()
    settings = Settings()
    _configure_logging(settings.log_level)
    log = structlog.get_logger("dictation")

    audio_source = build_audio_source(settings)
    transcriber = build_transcriber(settings)
    sink = build_sink(settings)
    trigger = build_trigger(settings)

    pipeline = DictationPipeline(audio_source, transcriber, sink)

    log.info(
        "dictation_ready",
        triggers=settings.triggers,
        transcriber=settings.transcriber,
        sink=settings.sink,
    )
    try:
        trigger.run(on_press=pipeline.on_press, on_release=pipeline.on_release)
    except KeyboardInterrupt:
        log.info("dictation_stopped")
        sys.stdout.flush()
        sys.stderr.flush()
        # Skip atexit hooks: PortAudio's can block forever if a stream is stuck.
        os._exit(130)


if __name__ == "__main__":
    main()
