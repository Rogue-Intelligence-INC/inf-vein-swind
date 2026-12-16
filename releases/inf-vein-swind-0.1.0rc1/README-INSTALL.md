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

## Host inf-vein Fate runtime (required)

Every `Client` method and CLI command runs through the host inf-vein `valhalla_server.fate_runtime.execute`. Make the host importable (`PYTHONPATH`, `INF_VEIN_HOST_PATH`, or a sibling `inf-vein` checkout). Without it, calls raise `FateUnavailableError` and the CLI exits with code 3; there is no fallback.

When hosted with inf-vein **rc27**:

- the host environment also needs rc27's dependencies, including `jsonschema>=4.23`;
- this wheel declares the entry point `swind = inf_vein_swind.fate_adapter:provide` (group `inf_vein.fate_extensions`), so `swind_bridge.available()` is `True` and `swind_bridge.install()` discovers and registers all 7 `swind.*` operations, each executed through Fate.

Optional s-wind binary (platform-specific, separate product):

```bash
export SWIND_BIN=/path/to/swind   # or swind.exe on Windows
```
