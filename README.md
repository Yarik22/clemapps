# Clemapps

Monorepo for a collection of desktop apps built with [clemui](https://pypi.org/project/clemui/) — a custom tkinter UI library.

## Apps

| App | Description | Run |
|-----|-------------|-----|
| **Launcher** | App grid launcher that discovers and launches plugins | `python -m launcher` |
| **TTSVoicer** | Text-to-speech using Piper TTS with multilingual voices | `python -m ttsvoicer` |
| **Pixelizer** | Convert photos to pixel art with controls for block size, colors, dithering | `python -m pixelizer` |
| **PhoneViewer** | Stream your Android device screen via scrcpy (USB/WiFi) | `python -m phoneviewer` |

## Quick Start

```bash
# 1. Create venv and install dependencies
python install.py

# 2. Activate venv
.venv\Scripts\activate

# 3. Run the launcher
python -m launcher
```

To run an app directly: `python -m pixelizer`, `python -m phoneviewer`, `python -m ttsvoicer`.

Pass `--theme dark` or `--theme light` to any app.

## Requirements

- **Python 3.10+**
- **scrcpy** (for PhoneViewer) — install via `winget install Genymobile.scrcpy`
- **Voice models** (for TTSVoicer) — download to `ttsvoicer/models/` (Piper binaries are already included in the repo)

Dependencies listed in `requirements.txt` are installed automatically by `install.py`.

## Project Structure

```
├── launcher/          # App grid — discovers plugins/ subfolders
├── phoneviewer/       # Android screen mirroring via scrcpy
├── pixelizer/         # Photo → pixel art converter
├── ttsvoicer/         # Piper TTS frontend
├── build.py           # Build all apps to dist/launcher/ (PyInstaller)
├── install.py         # Create venv + install dependencies
├── requirements.txt   # Shared dependencies
└── icon.ico           # App icon for builds
```

Each app follows the same pattern: `__init__.py`, `__main__.py`, `app.py`, optional `manifest.json` for plugin discovery.

## Development

### Without Building (dev mode)

The launcher reads `launcher/dev_plugins.json` to run apps from source when not frozen. Works automatically when launching via `python -m launcher`.

```json
{
    "pixelizer": {
        "name": "Pixelizer",
        "description": "Convert photos to pixel art",
        "module": "pixelizer",
        "paths": ["../pixelizer", "../clemui"]
    }
}
```

### Adding a New App

1. Create a new directory with `__init__.py`, `__main__.py`, `app.py`
2. Create `manifest.json`:
   ```json
   {
       "name": "MyApp",
       "description": "Does something cool",
       "executable": "myapp.exe",
       "windowed": true
   }
   ```
3. Add a `main()` entry point in `__main__.py`:
   ```python
   from myapp.app import main
   main()
   ```
4. Add the app to `launcher/dev_plugins.json` under `paths`
5. Add a build entry to `build.py` in the `PLUGIN_APPS` list

### Building with PyInstaller

```bash
python build.py          # Full production build
python build.py --dev    # Skip PyInstaller, copy manifests only
```

Output goes to `dist/` with this structure:

```
dist/clemapps/
├── launcher.exe
├── plugins/
│   ├── phoneviewer/
│   │   ├── manifest.json
│   │   └── phoneviewer.exe
│   ├── pixelizer/
│   │   ├── manifest.json
│   │   └── pixelizer.exe
│   └── ttsvoicer/
│       ├── manifest.json
│       ├── ttsvoicer.exe
│       └── models/       ← drop .onnx + .onnx.json files here
```

### Rebuilding clemui

If you have the `clemui/` source directory alongside the other apps, `install.py` installs it in editable mode. If absent, it falls back to the latest PyPI release.

## Extending TTSVoicer with More Voices

See `ttsvoicer/README.md` for detailed instructions on downloading and organizing voice models.

Short version:
1. Download `.onnx` + `.onnx.json` files from [Piper Voices](https://huggingface.co/rhasspy/piper-voices/tree/main)
2. Place them in `plugins/ttsvoicer/models/` (built exe) or `ttsvoicer/models/` (source)
3. Restart TTSVoicer

## License

MIT
