# Launcher

App grid launcher that discovers and launches plugin apps from `plugins/` subdirectories.

## Usage

```bash
python -m launcher
```

Launcher scans the `plugins/` folder next to the executable (or next to `launcher/` in source mode) for subdirectories containing a `manifest.json`.

## Plugin manifest

Each plugin directory must have a `manifest.json`:

```json
{
    "name": "MyApp",
    "description": "What it does",
    "executable": "myapp.exe",
    "windowed": true
}
```

- `executable`: relative path from the plugin directory to the exe
- `windowed`: prevents a console window when launching

## Dev mode

During development, configure plugins in `dev_plugins.json` alongside the launcher:

```json
{
    "myapp": {
        "name": "MyApp",
        "description": "Dev mode",
        "module": "myapp",
        "paths": ["../myapp", "../clemui"]
    }
}
```

Dev plugins take priority over built plugins with the same name.

## Build

```bash
python build.py
```

The launcher is built as `dist/launcher/launcher.exe`. Plugin builds go into `dist/launcher/plugins/`.
