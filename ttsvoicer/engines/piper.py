import os
import subprocess
import wave
from pathlib import Path

from ttsvoicer.engines import TTSBackend


def _parse_voice_path(onnx_path: Path) -> dict:
    parts = onnx_path.resolve().parent.parts
    stem = onnx_path.stem
    try:
        lang_code = parts[-4]
        locale = parts[-3]
        voice_name = parts[-2]
        quality = parts[-1]
    except IndexError:
        lang_code = ''
        locale = ''
        voice_name = stem
        quality = ''
    display = stem
    if voice_name and quality:
        display = f"{lang_code} / {voice_name} ({quality})"
    return {
        'name': stem,
        'display_name': display,
        'engine': 'piper',
        'model_file': str(onnx_path),
        'config_file': str(onnx_path.with_name(onnx_path.stem + '.onnx.json')),
        'language': lang_code,
        'locale': locale,
        'voice_name': voice_name,
        'quality': quality,
    }


class PiperBackend(TTSBackend):
    @staticmethod
    def discover(models_dir: str) -> list[dict]:
        results = []
        models_path = Path(models_dir)
        if not models_path.is_dir():
            return results
        for f in sorted(models_path.rglob('*.onnx')):
            json_file = f.with_name(f.stem + '.onnx.json')
            if not json_file.exists():
                continue
            results.append(_parse_voice_path(f))
        return results

    def __init__(self, model_info: dict):
        super().__init__(model_info)
        self._piper_path = model_info.get('_piper_path')

    @staticmethod
    def _espeak_data_dir(piper_path: str) -> str | None:
        candidates = [
            Path(piper_path).parent / 'espeak-ng-data',
            Path(piper_path).parent.parent / 'espeak-ng-data',
        ]
        for c in candidates:
            if c.is_dir():
                return str(c.resolve())
        return None

    def speak(self, text: str, output_path: str) -> float:
        if not self._piper_path:
            raise RuntimeError("Piper binary not found")
        if not os.path.isfile(self._piper_path):
            raise RuntimeError(f"Piper not found at: {self._piper_path}")

        cmd = [self._piper_path, '--model', self.model_info['model_file'],
               '--output_file', output_path]
        espeak_data = self._espeak_data_dir(self._piper_path)
        if espeak_data:
            cmd.extend(['--espeak_data', espeak_data])

        try:
            proc = subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            _, stderr = proc.communicate(input=text.encode('utf-8'), timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise RuntimeError("Piper timed out")
        except FileNotFoundError:
            raise RuntimeError(f"Piper executable not found: {self._piper_path}")

        if proc.returncode != 0:
            err = stderr.decode('utf-8', errors='replace')[:300]
            raise RuntimeError(f"Piper failed: {err}")

        with wave.open(output_path, 'r') as w:
            frames = w.getnframes()
            rate = w.getframerate()
            return frames / float(rate) if rate else 0.0

    def close(self):
        pass
