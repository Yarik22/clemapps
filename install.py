"""
Install all packages in editable mode for development.

Usage:
    python install.py          # create venv + install dev requirements
    python install.py --user   # install system-wide (no venv)
"""

import os
import subprocess
import sys
import venv
from pathlib import Path


def run(cmd, cwd=None):
    print(f"  $ {' '.join(cmd)}")
    subprocess.run(cmd, cwd=cwd, check=True)


def main():
    root = Path(__file__).resolve().parent
    os.chdir(root)

    use_venv = '--user' not in sys.argv

    if use_venv:
        venv_dir = root / '.venv'
        if not venv_dir.exists():
            print(f"Creating virtual environment at {venv_dir}...")
            venv.create(venv_dir, with_pip=True)
            print("Virtual environment created.\n")

        pip = str(venv_dir / 'Scripts' / 'pip')
        python = str(venv_dir / 'Scripts' / 'python')
    else:
        pip = 'pip'
        python = sys.executable

    clemui_dir = root / 'clemui'
    if clemui_dir.is_dir():
        print("Installing clemui (editable)...")
        run([python, '-m', 'pip', 'install', '-e', 'clemui'])
    else:
        print("clemui source not found — installing from PyPI...")
        run([python, '-m', 'pip', 'install', 'clemui>=0.1.0'])

    print("\nInstalling dev requirements...")
    run([pip, 'install', '-r', 'requirements-dev.txt'])

    print("\n── All done ──")
    if use_venv:
        print(f"  Activate:  {venv_dir}\\Scripts\\activate")
        print(f"  Run:       python -m launcher")
    else:
        print(f"  Run:       python -m launcher")


if __name__ == '__main__':
    main()
