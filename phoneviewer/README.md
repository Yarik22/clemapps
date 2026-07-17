# PhoneViewer

Stream your Android device screen to your PC via scrcpy.

## Requirements

- **scrcpy** — install with `winget install Genymobile.scrcpy`
- **ADB** — included with scrcpy or Android Studio
- **USB debugging enabled** on your Android device

## Usage

```bash
python -m phoneviewer
```

1. Connect your Android device via USB
2. Click **[ Remember USB ]** to enable wireless debugging and save the device
3. Select a device from the list and click **[ Launch ]**

The app auto-scans every 3 seconds for connected devices (USB and WiFi).

## Features

- USB device auto-detection
- Wireless device management (save/forget)
- One-click scrcpy launch with device selection
- Right-click saved devices to forget them
- scrcpy installation helper (`winget`)

## Build

The app has no bundled data — just runs from `phoneviewer.exe` after `python build.py`.
