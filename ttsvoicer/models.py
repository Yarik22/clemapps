import os
import shutil
import sys
from pathlib import Path

from ttsvoicer.engines.piper import PiperBackend


def _app_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def _bundled_dir() -> Path | None:
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS)
    return None


def _models_dir() -> Path:
    return _app_dir() / 'models'


PIPER_SEARCH_DIRS = [
    _app_dir(),
    _app_dir() / 'bin',
    _app_dir() / 'piper',
    _app_dir() / 'models',
]

FFMPEG_SEARCH_DIRS = [
    _app_dir(),
    _app_dir() / 'bin',
]


def _add_bundled_dirs(dirs: list[Path]) -> list[Path]:
    bundled = _bundled_dir()
    if bundled is None:
        return dirs
    return [
        bundled / 'ttsvoicer',
        bundled / 'ttsvoicer' / 'piper',
        bundled / 'ttsvoicer' / 'models',
    ] + dirs


def find_piper() -> str | None:
    for d in _add_bundled_dirs(PIPER_SEARCH_DIRS):
        if not d.is_dir():
            continue
        for name in ['piper.exe', 'piper']:
            p = d / name
            if p.is_file():
                return str(p.resolve())
    return shutil.which('piper') or shutil.which('piper.exe')


def find_ffmpeg() -> str | None:
    for d in FFMPEG_SEARCH_DIRS:
        if not d.is_dir():
            continue
        for name in ['ffmpeg.exe', 'ffmpeg']:
            p = d / name
            if p.is_file():
                return str(p.resolve())
    return shutil.which('ffmpeg') or shutil.which('ffmpeg.exe')


def _discover_voices(search_dirs: list[Path]) -> list[dict]:
    for d in search_dirs:
        if not d.is_dir():
            continue
        voices = PiperBackend.discover(str(d))
        if voices:
            return voices
    return []


def scan_voices() -> list[dict]:
    voices = _discover_voices([_models_dir()] + _add_bundled_dirs([]))
    piper_path = find_piper()
    for v in voices:
        v['_piper_path'] = piper_path
    return voices
