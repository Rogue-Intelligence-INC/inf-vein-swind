# inf-vein-swind 0.1.0rc1 — cross-platform install kit

Requires **CPython 3.12** on Windows, macOS, or Linux.

License key is **not** in this archive. Set:

```bash
export INF_VEIN_SWIND_KEY_FILE=/path/to/0.1.0rc1.key   # Unix
# PowerShell:
# $env:INF_VEIN_SWIND_KEY_FILE = 'C:\path\to\0.1.0rc1.key'
```

## Install

| Platform | Command |
|---|---|
| Linux / macOS | `chmod +x install.sh && ./install.sh` |
| Windows | `powershell -ExecutionPolicy Bypass -File .\install.ps1` |
| Any | `python3 install.py` |

Wheel: pure Python `cp312-none-any` (AES-GCM payloads). Native dep: `cryptography` from PyPI.

Optional s-wind binary (platform-specific, separate product):

```bash
export SWIND_BIN=/path/to/swind   # or swind.exe on Windows
```
