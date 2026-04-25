# dictation

Push-to-talk speech-to-text agent for **macOS, Linux, and Windows**. Hold a key, speak, release — your speech is transcribed locally with Whisper Large V3 Turbo and pasted into the focused app. No cloud, no API. Fully offline after the initial model download.

## Features

- **100% local.** Runs Whisper on-device. Network is never touched after the first run.
- **Optimal backend per OS, picked automatically:**
  - **Apple Silicon** → [`mlx-whisper`](https://github.com/ml-explore/mlx-examples/tree/main/whisper) (GPU via Apple MLX, fastest).
  - **Linux / Windows / Intel Mac** → [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) (CTranslate2; CUDA float16 if available, otherwise CPU int8).
- **Per-language hotkeys** — one key per language, no auto-detect mistakes.
- **Auto-paste** into whichever app had focus (⌘V on macOS, Ctrl+V elsewhere).
- **Swappable models.** Hexagonal architecture; add a new backend without touching the domain.
- **Strict typing** — Pydantic settings, Protocol-based ports, fully type-hinted.

## Requirements

- **Python 3.12+**.
- **[`uv`](https://docs.astral.sh/uv/)** — `brew install uv` / `pip install uv` / `winget install astral-sh.uv`.
- ~2 GB free disk for model weights.
- ~4 GB RAM headroom while transcribing.
- One of:
  - **macOS 14+ on Apple Silicon** (M1/M2/M3/M4) — fastest, recommended.
  - **macOS / Linux / Windows on x86_64** — works via `faster-whisper`. Add a CUDA GPU on Linux/Windows for real-time speed.

## Installation

```bash
git clone <your-repo-url> dictation
cd dictation

make install
```

`make install` runs `uv sync`, copies `.env.example` → `.env`, and (on macOS) clears the UF_HIDDEN flag from `.venv`. Run `make help` to see all targets. The platform-specific wheel is selected automatically by `uv` from environment markers in `pyproject.toml`: `mlx-whisper` only installs on Apple Silicon, `faster-whisper` only on every other platform.

### OS permissions

#### macOS

All three required, granted to **the terminal app you launch `uv run dictation` from** (Terminal, iTerm, WarpTerminal, VS Code's integrated terminal, etc.):

| Setting | Why |
|---|---|
| **Privacy & Security → Microphone** | Capture audio |
| **Privacy & Security → Input Monitoring** | Listen for the global push-to-talk hotkey |
| **Privacy & Security → Accessibility** | Simulate ⌘V to paste |

After granting, **fully quit the terminal (⌘Q)** and reopen. macOS only re-checks permissions at process start, so closing the window is not enough.

#### Linux

- **Microphone:** make sure your user is in the `audio` group (or that PulseAudio/PipeWire is running for your session).
- **Global hotkey listener:** under X11, `pynput` works out of the box. Under Wayland, global keypress capture requires running the launcher in an XWayland-compatible terminal, or switching to a desktop using libinput input grabbing — coverage varies by compositor. Test on your distro and switch trigger keys (e.g. F-keys) if there are conflicts.
- **Clipboard:** install `xclip`, `xsel`, or `wl-clipboard` so `pyperclip` has a backend (`sudo apt install xclip` etc.).

#### Windows

No special permissions; first run may trigger a SmartScreen prompt — allow it.

## Usage

```bash
make run
```

Then in any text field of any app, hold a trigger key, speak, and release. The transcription is pasted at your cursor. Default key bindings:

| Platform | French | English |
|---|---|---|
| macOS | right-Option | right-Cmd |
| Linux / Windows | right-Alt | right-Ctrl |

The first launch downloads the model (~1.5 GB). Subsequent launches start in a few seconds and never touch the network.

`Ctrl+C` to stop the daemon.

## Configuration

All settings are read from environment variables, optionally via a `.env` file.

| Variable | Default | Description |
|---|---|---|
| `DICTATION_TRANSCRIBER` | auto: `mlx-whisper` on Apple Silicon, `faster-whisper` elsewhere | Transcription backend |
| `DICTATION_MODEL_NAME` | unset (each backend's default = Whisper Large V3 Turbo) | HF repo id, model size, or local path |
| `DICTATION_TRIGGERS` | macOS: `{"alt_r": "fr", "cmd_r": "en"}`<br>other: `{"alt_r": "fr", "ctrl_r": "en"}` | JSON map of `pynput.Key` name → ISO language code (`null` = auto-detect) |
| `DICTATION_SAMPLE_RATE` | `16000` | Whisper expects 16 kHz mono |
| `DICTATION_CHANNELS` | `1` | Mono |
| `DICTATION_SINK` | `clipboard-paste` | `clipboard-paste` or `stdout` |
| `DICTATION_LOG_LEVEL` | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR` |

### Choosing a model

Set `DICTATION_MODEL_NAME` in `.env`. Each backend speaks its own naming dialect:

**`mlx-whisper`** expects HuggingFace repo ids from `mlx-community/...`:

| Model | Size | Quality |
|---|---|---|
| `mlx-community/whisper-large-v3-turbo` *(default)* | 1.5 GB | ≈ Large V3 on EN/FR |
| `mlx-community/whisper-large-v3-mlx` | 3 GB | Best |
| `mlx-community/whisper-medium-mlx` | 1.5 GB | Noticeably weaker |

**`faster-whisper`** accepts either size shortcuts or HuggingFace repo ids:

| Model | Size | Notes |
|---|---|---|
| `large-v3-turbo` *(default)* | 1.5 GB | ≈ Large V3 |
| `large-v3` | 3 GB | Best quality |
| `medium` / `small` / `base` / `tiny` | 1.5 / 0.5 / 0.15 / 0.07 GB | Lower latency on CPU, lower quality |

Models coexist in the HuggingFace cache (`~/.cache/huggingface/hub/`); switching is free after each is downloaded once.

### Customizing trigger keys

`DICTATION_TRIGGERS` is a JSON object mapping `pynput.keyboard.Key` member names to ISO language codes (or `null` for auto-detect):

```bash
DICTATION_TRIGGERS={"f5": "en", "f6": "fr", "f7": null}
```

Common key names: `alt_r`, `alt_l`, `cmd_r`, `cmd_l`, `ctrl_r`, `ctrl_l`, `shift_r`, `shift_l`, `f1`…`f12`. Full reference: [pynput docs](https://pynput.readthedocs.io/en/latest/keyboard.html#pynput.keyboard.Key).

## Architecture

Hexagonal — the domain knows nothing about audio devices, models, or keyboards; it only sees ports.

```
src/dictation/
├── domain/                 # Pure: models, DictationPipeline
├── ports/                  # Protocols: AudioSourcePort, TranscriberPort, TriggerPort, OutputSinkPort
├── adapters/
│   ├── audio/              # SoundDeviceAudioSource
│   ├── transcribers/       # MLXWhisperTranscriber, FasterWhisperTranscriber
│   ├── triggers/           # HoldKeyTrigger (pynput-based)
│   └── sinks/              # ClipboardPasteSink (OS-aware), StdoutSink
├── config.py               # Pydantic BaseSettings, OS-aware default factories
├── container.py            # Composition root: match-case on OS / transcriber
└── app.py                  # Entry point
```

### Adding a new transcription backend

1. Implement `TranscriberPort.transcribe(audio, language=None) -> Transcript` in `adapters/transcribers/<name>.py`.
2. Add the name to the `TranscriberName` `Literal` in `config.py`.
3. Add a branch in `container.build_transcriber`.

Domain and other adapters do not change.

## Development

```bash
make sync     # re-sync deps (run after editing pyproject.toml)
make test     # run the test suite
make lint     # ruff check
make format   # ruff format
```

Tests focus on the domain `DictationPipeline` and configuration; adapter integration (audio, MLX, pynput) is verified by manual smoke runs.

## Known issues

### `ModuleNotFoundError: No module named 'dictation'` after `uv sync` (macOS only)

`uv` sets the BSD `UF_HIDDEN` flag on `.venv` so it doesn't show up in Finder. Python 3.12's `site.py` was changed to **silently skip `.pth` files in hidden directories**, so uv's editable install becomes invisible to Python.

The Makefile handles this automatically: `make sync` and `make install` run `chflags -R nohidden .venv` after each `uv sync`. **Always go through the Makefile** rather than `uv sync` directly. If you hit the error after running `uv sync` by hand, just run `make sync` to fix it.

### `This process is not trusted! Input event monitoring will not be possible…`

pynput is reporting that **Accessibility** is not granted to your terminal. Push-to-talk may still work (via Input Monitoring), but auto-paste won't. Grant Accessibility per the [permissions section](#grant-macos-permissions-one-time) and fully relaunch the terminal.

## License

MIT — see [LICENSE](LICENSE).
