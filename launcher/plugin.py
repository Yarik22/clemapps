import json
import os
import subprocess
import sys
from pathlib import Path

from clemui.theme import theme


def _search_up(filename):
    exe = Path(sys.argv[0]).resolve()
    base = exe.parent
    for _ in range(10):
        target = base / filename
        if target.exists():
            return target
        if base.parent == base:
            break
        base = base.parent
    return None


def find_plugins_dir():
    plugins_dir = _search_up('plugins')
    return plugins_dir if plugins_dir and plugins_dir.is_dir() else None


def find_dev_config():
    return _search_up('dev_plugins.json')


def discover_plugins():
    plugins = []
    seen_names = set()

    if not getattr(sys, 'frozen', False):
        dev_config = find_dev_config()
        if dev_config:
            try:
                cfg_dir = dev_config.parent.resolve()
                dev_apps = json.loads(dev_config.read_text('utf-8'))
                for key, entry in dev_apps.items():
                    name = entry.get('name', key)
                    seen_names.add(name.lower())
                    paths = [(cfg_dir / p).resolve() for p in entry.get('paths', [])]
                    entry['_dir'] = str(cfg_dir)
                    entry['_is_dev'] = True
                    entry['_module'] = entry.get('module', key)
                    entry['_paths'] = [str(p) for p in paths]
                    entry.setdefault('name', key)
                    plugins.append(entry)
            except Exception:
                pass

    plugins_dir = find_plugins_dir()
    if plugins_dir:
        for entry in sorted(plugins_dir.iterdir()):
            if entry.is_dir():
                manifest_file = entry / 'manifest.json'
                if manifest_file.exists():
                    try:
                        data = json.loads(manifest_file.read_text('utf-8'))
                        if data.get('name', '').lower() in seen_names:
                            continue
                        data['_dir'] = str(entry)
                        plugins.append(data)
                    except Exception:
                        pass

    return plugins


def launch_plugin(plugin):
    if plugin.get('_is_dev'):
        return _launch_dev(plugin)

    exe = Path(plugin['_dir']) / plugin['executable']
    if not exe.exists():
        return False, f"not found: {exe}"
    try:
        subprocess.Popen(
            [str(exe), '--theme', theme.mode],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return True, ""
    except Exception as e:
        return False, str(e)


def _launch_dev(plugin):
    env = os.environ.copy()
    pythonpath = env.get('PYTHONPATH', '')
    parts = [p for p in plugin['_paths']] + ([pythonpath] if pythonpath else [])
    env['PYTHONPATH'] = os.pathsep.join(parts)

    try:
        subprocess.Popen(
            [sys.executable, '-m', plugin['_module'], '--theme', theme.mode],
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return True, ""
    except Exception as e:
        return False, str(e)
