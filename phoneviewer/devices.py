import json
import os
import subprocess
from dataclasses import dataclass, asdict
from pathlib import Path


DEVICES_DIR = Path(__file__).resolve().parent / 'data'
DEVICES_FILE = DEVICES_DIR / 'devices.json'

_ADB_PATH = None
_SCRCPY_PATH = None


@dataclass
class Device:
    serial: str
    name: str = ""
    ip: str = ""
    port: int = 5555


def _run(cmd, timeout=10):
    try:
        result = subprocess.run(cmd, capture_output=True, text=False, timeout=timeout,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        stdout = result.stdout.decode('utf-8', errors='replace')
        stderr = result.stderr.decode('utf-8', errors='replace')
        return result.returncode == 0, stdout, stderr
    except FileNotFoundError:
        return False, "", "not found"
    except subprocess.TimeoutExpired:
        return False, "", "timed out"
    except Exception as e:
        return False, "", str(e)


def shutil_which(name):
    try:
        import shutil
        return shutil.which(name)
    except Exception:
        return None


def _find_winget_package(exe_name):
    winget_dir = Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft' / 'WinGet' / 'Packages'
    if not winget_dir.is_dir():
        return None
    for pkg_dir in winget_dir.iterdir():
        if not pkg_dir.is_dir():
            continue
        exe = pkg_dir / exe_name
        if exe.exists():
            return str(exe)
        for sub in pkg_dir.iterdir():
            if sub.is_dir():
                exe = sub / exe_name
                if exe.exists():
                    return str(exe)
    return None


def _where_exe(name):
    try:
        ok, out, _ = _run(['where', name])
        if ok and out.strip():
            return out.splitlines()[0].strip()
    except Exception:
        pass
    return None


def _find_scrcpy():
    return (os.environ.get('SCRCPY')
            or shutil_which('scrcpy')
            or _where_exe('scrcpy.exe')
            or _find_winget_package('scrcpy.exe'))


def _find_adb():
    path = os.environ.get('ANDROID_ADB') or shutil_which('adb')
    if path:
        return path
    path = _where_exe('adb.exe') or _where_exe('adb')
    if path:
        return path
    scrcpy_path = get_scrcpy_path()
    if scrcpy_path:
        near = Path(scrcpy_path).parent / 'adb.exe'
        if near.exists():
            return str(near)
    return None


def get_scrcpy_path():
    global _SCRCPY_PATH
    if _SCRCPY_PATH is None:
        _SCRCPY_PATH = _find_scrcpy()
    return _SCRCPY_PATH


def get_adb_path():
    global _ADB_PATH
    if _ADB_PATH is None:
        _ADB_PATH = _find_adb()
    return _ADB_PATH


def list_available():
    adb = get_adb_path()
    if not adb:
        return [], ""
    ok, out, err = _run([adb, 'devices', '-l'], timeout=8)
    if not ok and not out:
        return [], err.strip() or "adb devices failed"
    devices = []
    for line in out.splitlines():
        parts = line.strip().split()
        if len(parts) < 2:
            continue
        serial = parts[0]
        status = parts[1]
        if serial == '' or serial == 'List':
            continue
        if status != 'device':
            saved = load_devices()
            label = serial
            for d in saved:
                if d.serial == serial:
                    label = f"{d.name} ({serial})" if d.name else serial
                    break
            else:
                label = f"Unknown device ({serial})"
            devices.append(Device(serial=serial, name=label))
            continue
        name = serial
        for p in parts[2:]:
            if p.startswith('model:'):
                name = p.split(':', 1)[1]
                break
        ip = serial.rsplit(':', 1)[0] if ':' in serial else ''
        port = int(serial.rsplit(':', 1)[1]) if ':' in serial and serial.rsplit(':', 1)[1].isdigit() else 5555
        devices.append(Device(serial=serial, name=name, ip=ip, port=port))
    return devices, ""


def connect_wireless(ip, port=5555):
    adb = get_adb_path()
    if not adb:
        return False, "adb not found"
    ok, out, err = _run([adb, 'connect', f'{ip}:{port}'], timeout=8)
    if ok and 'connected' in out.lower():
        return True, ""
    reason = err.strip() or out.strip() or "connection failed"
    return False, reason


def get_tcpip_port(serial):
    adb = get_adb_path()
    if not adb:
        return None
    ok, out, _ = _run([adb, '-s', serial, 'shell', 'getprop', 'service.adb.tcp.port'], timeout=5)
    if ok:
        port = out.strip()
        return port if port else None
    return None


def tcpip_enable(serial):
    adb = get_adb_path()
    if not adb:
        return False, "adb not found"
    ok, out, err = _run([adb, '-s', serial, 'tcpip', '5555'], timeout=8)
    if ok:
        return True, ""
    return False, err.strip() or out.strip() or "tcpip failed"


def get_device_ip(serial):
    adb = get_adb_path()
    if not adb:
        return None
    ok, out, _ = _run([adb, '-s', serial, 'shell', 'ip', '-f', 'inet', 'addr', 'show'], timeout=5)
    if ok:
        for line in out.splitlines():
            if 'inet ' in line:
                parts = line.strip().split()
                for i, p in enumerate(parts):
                    if p == 'inet' and i + 1 < len(parts):
                        ip = parts[i + 1].split('/')[0]
                        if ip != '127.0.0.1':
                            return ip
    ok, out, _ = _run([adb, '-s', serial, 'shell', 'ifconfig'], timeout=5)
    if ok:
        for line in out.splitlines():
            line = line.replace('inet addr:', 'inet ').replace('inet6', '').strip()
            if 'inet ' in line:
                parts = line.strip().split()
                for i, p in enumerate(parts):
                    if p == 'inet' and i + 1 < len(parts):
                        ip = parts[i + 1].split(':')[-1].split('/')[0]
                        if ip != '127.0.0.1':
                            return ip
    return None


def _ensure_dir():
    DEVICES_DIR.mkdir(parents=True, exist_ok=True)


def load_devices():
    try:
        if DEVICES_FILE.exists():
            with open(DEVICES_FILE, 'r') as f:
                return [Device(**d) for d in json.load(f)]
    except Exception:
        pass
    return []


def save_devices(devices):
    _ensure_dir()
    with open(DEVICES_FILE, 'w') as f:
        json.dump([asdict(d) for d in devices], f, indent=2)



