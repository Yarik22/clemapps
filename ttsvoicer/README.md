# TTSVoicer

Text-to-speech app using Piper TTS with multilingual voice support.

## Requirements

- **Piper TTS binaries** (`piper.exe`, DLLs, `espeak-ng-data/`) — already in `ttsvoicer/piper/` (tracked by git)
- **Voice model files** (`.onnx` + `.onnx.json`) — download to `ttsvoicer/models/` (not tracked by git, see below)
- **ffmpeg** (optional) — for MP3 output instead of WAV

## Quick Start

```bash
python -m ttsvoicer
```

If piper or voice files are missing, the app shows a notice with download links.

## Usage

1. Select a voice from the dropdown
2. Click **[ Open File ]** to load a `.txt` file
3. Choose segmentation mode:
   - **Sentence**: one segment per sentence
   - **Smart**: groups sentences (adjustable count)
   - **Paragraph**: one segment per paragraph
4. Set **Gap (ms)** — silence between segments
5. Click **[ Generate ]** to produce audio + timestamped transcript
6. Use **[ Play ]**, **[ Save Audio ]**, **[ Save Transcript ]** to export

## Adding Voice Models

### Directory Structure

Models follow the Piper voice hierarchy:

```
ttsvoicer/models/
├── en/
│   ├── en_US/
│   │   ├── ljspeech/
│   │   │   ├── ljspeech.onnx
│   │   │   ├── ljspeech.onnx.json
│   │   │   └── ... (medium/, low/ subdirs if multiple qualities)
│   │   └── ...
│   └── en_GB/
│       └── ...
├── ru/
│   └── ru_RU/
│       └── ...
└── ...
```

### Where to Get Models

Download from [Piper Voices on Hugging Face](https://huggingface.co/rhasspy/piper-voices/tree/main).

Each voice consists of two required files:
- `{name}.onnx` — the voice model
- `{name}.onnx.json` — model metadata/config

### Steps to Add a New Voice

1. Download the `.onnx` and `.onnx.json` files for your desired voice
2. Place them in the correct directory under `ttsvoicer/models/`:
   ```
   ttsvoicer/models/{lang}/{locale}/{voice_name}/{quality}/
   ```
   Example for `en_US/lessac/medium/`:
   ```
   ttsvoicer/models/en/en_US/lessac/medium/lessac.onnx
   ttsvoicer/models/en/en_US/lessac/medium/lessac.onnx.json
   ```
3. Restart TTSVoicer — the voice appears in the dropdown automatically

### Model Selection

TTSVoicer scans `models/` recursively for all `*.onnx` files that have a matching `*.onnx.json`. The quality subdirectory name is shown in the UI (e.g., "en / ljspeech (high)").

### Notes

- **Piper binaries** (`ttsvoicer/piper/`) **are** tracked by git — clone and you're ready.
- **Voice model files** are large (10–200 MB each). They are **not** tracked — download separately.
- For the built exe, place models in `plugins/ttsvoicer/models/` alongside the exe.
- Use `build.py` to copy models automatically during build (configured via `copy_dirs` in `PLUGIN_APPS`).
- When running from source, models are loaded from `ttsvoicer/models/`.

## Segmentation Modes

| Mode | Behavior |
|------|----------|
| **Sentence** | One sentence per segment (no grouping) |
| **Smart** | Groups N sentences per segment (default 2) |
| **Paragraph** | Splits on blank lines |

Gap (ms) inserts silence between segments to produce natural pauses.

## Output

- **WAV** (default) or **MP3** (if ffmpeg is available)
- **Transcript file** — timestamped segments, auto-saved alongside the audio

## Build

Models are **not bundled** into the exe (too large). Instead, `build.py` copies the `models/` directory alongside the exe:

```
dist/launcher/plugins/ttsvoicer/
├── manifest.json
├── ttsvoicer.exe
└── models/       # copied alongside
```

The piper binaries (`piper.exe`, DLLs, `espeak-ng-data/`) **are** bundled inside the exe via `--add-data`.
