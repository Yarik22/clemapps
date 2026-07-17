# Pixelizer

Convert photos to pixel art with adjustable controls.

## Usage

```bash
python -m pixelizer
```

1. Click **[ Open Image ]** to load a photo
2. Adjust controls:
   - **Block Size** (1–100): size of each pixel block
   - **Colors** (None / 2–128): reduce color palette
   - **Dithering**: apply Floyd-Steinberg dithering
   - **Outlines**: draw grid lines between blocks
   - **Brightness / Contrast**: adjust before pixelizing
3. Click **[ Pixelize! ]** to apply
4. Click **[ Save As... ]** to export as PNG

## Build

No bundled data. The icon is generated programmatically. Builds to `pixelizer.exe`.
