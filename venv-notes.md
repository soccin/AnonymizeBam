# Python venv notes

## How to inspect an existing venv

### 1. Check the Python version and origin
    cat <venv>/pyvenv.cfg

The `home =` line shows the exact Python binary used to create it.
The `version =` line shows the Python version.

### 2. Dump installed packages
    <venv>/bin/python3 -m pip list --format=freeze

This works even when the venv's shebang paths are stale (e.g., after moving dirs).
Save the output as `requirements.txt` for later reproduction.

---

## How to recreate a venv

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt

If you need a specific Python version, make sure the right one is on your PATH first:

    which python3     # confirm version before creating

---

## This venv

- Python: 3.10.14 (Spack: gcc-12.2.0 build)
- Created: 2026-05-26
- Packages: see requirements.txt
