from __future__ import annotations

from .adapters.audio.sounddevice_source import SoundDeviceAudioSource
from .adapters.sinks.clipboard_paste import ClipboardPasteSink
from .adapters.sinks.stdout import StdoutSink
from .adapters.triggers.pynput_hotkey import HoldKeyTrigger
from .config import Settings
from .ports.audio_source import AudioSourcePort
from .ports.sink import OutputSinkPort
from .ports.transcriber import TranscriberPort
from .ports.trigger import TriggerPort


def build_audio_source(settings: Settings) -> AudioSourcePort:
    return SoundDeviceAudioSource(
        sample_rate=settings.sample_rate, channels=settings.channels
    )


def build_transcriber(settings: Settings) -> TranscriberPort:
    # Lazy imports: the platform-conditional install means only one of these
    # libraries is present on any given machine. Importing eagerly would crash
    # the cross-platform adapter on the wrong OS.
    match settings.transcriber:
        case "mlx-whisper":
            from .adapters.transcribers.mlx_whisper import MLXWhisperTranscriber

            return MLXWhisperTranscriber(model_path=settings.model_name)
        case "faster-whisper":
            from .adapters.transcribers.faster_whisper import FasterWhisperTranscriber

            return FasterWhisperTranscriber(model_path=settings.model_name)
        case other:
            raise ValueError(f"Unknown transcriber: {other}")


def build_trigger(settings: Settings) -> TriggerPort:
    return HoldKeyTrigger(key_to_language=settings.triggers)


def build_sink(settings: Settings) -> OutputSinkPort:
    match settings.sink:
        case "clipboard-paste":
            return ClipboardPasteSink()
        case "stdout":
            return StdoutSink()
        case other:
            raise ValueError(f"Unknown sink: {other}")
