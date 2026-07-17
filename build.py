"""
Build all apps and the launcher into dist/launcher/

Usage:
    python build.py                    # full production build (PyInstaller)
    python build.py --dev              # skip PyInstaller, just copy manifests
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAUNCHER_DIR = ROOT / 'launcher'
DIST_DIR = ROOT / 'dist' / 'launcher'
PLUGINS_DIR = DIST_DIR / 'plugins'

COMMON_PATHS = [str(ROOT)]
if (ROOT / 'clemui').is_dir():
    COMMON_PATHS.append(str(ROOT / 'clemui'))

ICON_PATH = str(ROOT / 'icon.ico')

PLUGIN_APPS = [
    {
        'name': 'phoneviewer',
        'root': ROOT / 'phoneviewer',
        'main': '__main__.py',
        'data': [],
    },
    {
        'name': 'pixelizer',
        'root': ROOT / 'pixelizer',
        'main': '__main__.py',
        'data': [],
    },
    {
        'name': 'ttsvoicer',
        'root': ROOT / 'ttsvoicer',
        'main': '__main__.py',
        'data': [
            (str(ROOT / 'ttsvoicer' / 'piper'), 'ttsvoicer/piper'),
        ],
        'copy_dirs': [
            ROOT / 'ttsvoicer' / 'models',
        ],
    },
]


def build_plugin(app, dev_mode):
    name = app['name']
    print(f"== Building {name} ==")

    plugin_dir = PLUGINS_DIR / name
    plugin_dir.mkdir(parents=True, exist_ok=True)

    manifest_src = app['root'] / 'manifest.json'
    if manifest_src.exists():
        shutil.copy2(manifest_src, plugin_dir / 'manifest.json')
        print(f"  OK manifest.json copied")

    if dev_mode:
        print(f"  [dev] skipping PyInstaller")
        return

    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--onefile', '--windowed',
        '--icon', ICON_PATH,
        '--name', name,
        '--distpath', str(plugin_dir),
        '--workpath', str(ROOT / 'build' / name),
        '--specpath', str(ROOT / 'build'),
    ]
    for p in COMMON_PATHS:
        cmd.extend(['--paths', p])
    hidden = ['clemui', 'clemui.widgets', 'PIL']
    if name == 'ttsvoicer':
        hidden += ['ttsvoicer.engines.piper', 'pysbd']
    for h in hidden:
        cmd.extend(['--hidden-import', h])
    for src, dst in app.get('data', []):
        cmd.extend(['--add-data', f'{src}{os.pathsep}{dst}'])
    cmd.append(str(app['root'] / app['main']))

    print(f"  Running PyInstaller...")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"  FAIL PyInstaller failed:\n{result.stderr}")
        return

    exe_src = plugin_dir / f"{name}.exe"
    if exe_src.exists():
        print(f"  OK {name}.exe built ({exe_src.stat().st_size / 1024 / 1024:.1f} MB)")

    for src_dir in app.get('copy_dirs', []):
        dst_dir = plugin_dir / src_dir.name
        if src_dir.is_dir():
            print(f"  Copying {src_dir.name}/...")
            if dst_dir.exists():
                shutil.rmtree(dst_dir)
            shutil.copytree(src_dir, dst_dir)

    shutil.rmtree(ROOT / 'build' / name, ignore_errors=True)


def build_launcher(dev_mode):
    print(f"== Building launcher ==")

    if dev_mode:
        print(f"  [dev] skipping PyInstaller")
        return

    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--onefile', '--windowed',
        '--icon', ICON_PATH,
        '--name', 'launcher',
        '--distpath', str(DIST_DIR),
        '--workpath', str(ROOT / 'build' / 'launcher'),
        '--specpath', str(ROOT / 'build'),
    ]
    for p in COMMON_PATHS:
        cmd.extend(['--paths', p])
    for h in ['clemui', 'clemui.widgets', 'launcher.plugin', 'PIL']:
        cmd.extend(['--hidden-import', h])
    cmd.append(str(LAUNCHER_DIR / '__main__.py'))

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"  FAIL PyInstaller failed:\n{result.stderr}")
        return

    exe = DIST_DIR / 'launcher.exe'
    print(f"  OK launcher.exe built ({exe.stat().st_size / 1024 / 1024:.1f} MB)")
    shutil.rmtree(ROOT / 'build' / 'launcher', ignore_errors=True)


def main():
    dev_mode = '--dev' in sys.argv

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)

    PLUGINS_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / 'build').mkdir(exist_ok=True)

    for app in PLUGIN_APPS:
        build_plugin(app, dev_mode)

    build_launcher(dev_mode)

    shutil.rmtree(ROOT / 'build', ignore_errors=True)
    for spec in ROOT.glob('*.spec'):
        spec.unlink(missing_ok=True)

    print(f"\n== All done ==")
    print(f"  Output: {DIST_DIR}")
    print(f"  Structure:")
    for p in sorted(DIST_DIR.rglob('*')):
        if p.is_file():
            print(f"    {p.relative_to(DIST_DIR)}")


if __name__ == '__main__':
    main()
