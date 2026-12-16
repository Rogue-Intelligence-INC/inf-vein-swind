#!/usr/bin/env python3
"""Build cross-platform install kits (zip + tar.gz) around the encrypted wheel.

The wheel itself is cp312-none-any (pure Python). Kits add OS installers:
  - install.sh   (Linux / macOS)
  - install.ps1  (Windows PowerShell)
  - install.py   (all platforms)

Output under releases/inf-vein-swind-<version>/packages/
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION_DEFAULT = "0.1.0rc1"

INSTALL_SH = r'''#!/usr/bin/env bash
# Cross-platform (Linux/macOS) installer for inf-vein-swind encrypted wheel.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
VERSION="%VERSION%"
WHEEL="$ROOT/inf_vein_swind-${VERSION}-cp312-none-any.whl"
CAND="$ROOT/candidate.json"
PY="${PYTHON:-python3}"

if [[ ! -f "$WHEEL" ]]; then
  echo "missing wheel: $WHEEL" >&2
  exit 1
fi

EXPECTED="$($PY -c "import json; print(json.load(open('$CAND',encoding='utf-8'))['wheel_sha256'])")"
GOT="$($PY -c "import hashlib; print(hashlib.sha256(open('$WHEEL','rb').read()).hexdigest())")"
if [[ "$EXPECTED" != "$GOT" ]]; then
  echo "sha256 mismatch: $GOT != $EXPECTED" >&2
  exit 1
fi
echo "sha256 OK $GOT"

if [[ -z "${INF_VEIN_SWIND_KEY_FILE:-}" ]]; then
  echo "Set INF_VEIN_SWIND_KEY_FILE to the 32-byte base64 key file (never shipped in the kit)." >&2
  exit 1
fi
if [[ ! -f "$INF_VEIN_SWIND_KEY_FILE" ]]; then
  echo "key file not found: $INF_VEIN_SWIND_KEY_FILE" >&2
  exit 1
fi

$PY -m pip install "cryptography>=42"
$PY -m pip install --no-index --no-deps --force-reinstall "$WHEEL"
$PY -c "from inf_vein_swind import Client, __version__; c=Client(); print('OK', __version__, c.recognize('110 psig steam e-boiler heat pump')['best']['pack_id'])"
echo "install complete"
'''

INSTALL_PS1 = r'''# Cross-platform (Windows PowerShell) installer for inf-vein-swind encrypted wheel.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Version = "%VERSION%"
$Wheel = Join-Path $Root "inf_vein_swind-$Version-cp312-none-any.whl"
$Cand = Join-Path $Root "candidate.json"
$Py = if ($env:PYTHON) { $env:PYTHON } else { "python" }

if (-not (Test-Path $Wheel)) { throw "missing wheel: $Wheel" }
$expected = (Get-Content $Cand -Raw | ConvertFrom-Json).wheel_sha256
$sha = [System.BitConverter]::ToString(
  [System.Security.Cryptography.SHA256]::Create().ComputeHash([System.IO.File]::ReadAllBytes($Wheel))
).Replace("-", "").ToLowerInvariant()
if ($sha -ne $expected) { throw "sha256 mismatch: $sha != $expected" }
Write-Host "sha256 OK $sha"

if (-not $env:INF_VEIN_SWIND_KEY_FILE) {
  throw "Set INF_VEIN_SWIND_KEY_FILE to the 32-byte base64 key file (never shipped in the kit)."
}
if (-not (Test-Path $env:INF_VEIN_SWIND_KEY_FILE)) {
  throw "key file not found: $($env:INF_VEIN_SWIND_KEY_FILE)"
}

& $Py -m pip install "cryptography>=42"
& $Py -m pip install --no-index --no-deps --force-reinstall $Wheel
& $Py -c "from inf_vein_swind import Client, __version__; c=Client(); print('OK', __version__, c.recognize('110 psig steam e-boiler heat pump')['best']['pack_id'])"
Write-Host "install complete"
'''

INSTALL_PY = r'''#!/usr/bin/env python3
"""Cross-platform installer (Windows / macOS / Linux) for the kit beside this file."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
VERSION = "%VERSION%"


def main() -> int:
    cand = json.loads((ROOT / "candidate.json").read_text(encoding="utf-8"))
    wheel = ROOT / cand["wheel"]
    if not wheel.is_file():
        raise SystemExit(f"missing wheel: {wheel}")
    got = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if got != cand["wheel_sha256"]:
        raise SystemExit(f"sha256 mismatch: {got} != {cand['wheel_sha256']}")
    print("sha256 OK", got)

    key = os.environ.get("INF_VEIN_SWIND_KEY_FILE", "").strip()
    if not key or not Path(key).is_file():
        raise SystemExit("Set INF_VEIN_SWIND_KEY_FILE to the license key file (not included in the kit)")

    subprocess.run([sys.executable, "-m", "pip", "install", "cryptography>=42"], check=True)
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--no-index", "--no-deps", "--force-reinstall", str(wheel)],
        check=True,
    )
    probe = subprocess.run(
        [
            sys.executable,
            "-c",
            "from inf_vein_swind import Client, __version__\n"
            "c=Client()\n"
            "print('OK', __version__, c.recognize('110 psig steam e-boiler heat pump')['best']['pack_id'])\n",
        ],
        env={**os.environ, "INF_VEIN_SWIND_KEY_FILE": key},
        check=False,
    )
    return probe.returncode


if __name__ == "__main__":
    raise SystemExit(main())
'''

README_INSTALL = """# inf-vein-swind %VERSION% — cross-platform install kit

Requires **CPython 3.12** on Windows, macOS, or Linux.

License key is **not** in this archive. Set:

```bash
export INF_VEIN_SWIND_KEY_FILE=/path/to/0.1.0rc1.key   # Unix
# PowerShell:
# $env:INF_VEIN_SWIND_KEY_FILE = 'C:\\path\\to\\0.1.0rc1.key'
```

## Install

| Platform | Command |
|---|---|
| Linux / macOS | `chmod +x install.sh && ./install.sh` |
| Windows | `powershell -ExecutionPolicy Bypass -File .\\install.ps1` |
| Any | `python3 install.py` |

Wheel: pure Python `cp312-none-any` (AES-GCM payloads). Native dep: `cryptography` from PyPI.

Optional s-wind binary (platform-specific, separate product):

```bash
export SWIND_BIN=/path/to/swind   # or swind.exe on Windows
```
"""


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_text(path: Path, text: str, *, executable: bool = False) -> None:
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
    if executable:
        mode = path.stat().st_mode
        path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def stage_kit(rel: Path, version: str, staging: Path) -> Path:
    staging.mkdir(parents=True, exist_ok=True)
    wheel_name = f"inf_vein_swind-{version}-cp312-none-any.whl"
    shutil.copy2(rel / wheel_name, staging / wheel_name)
    shutil.copy2(rel / "candidate.json", staging / "candidate.json")
    shutil.copy2(rel / "WHEEL_SHA256", staging / "WHEEL_SHA256")
    write_text(staging / "install.sh", INSTALL_SH.replace("%VERSION%", version), executable=True)
    write_text(staging / "install.ps1", INSTALL_PS1.replace("%VERSION%", version))
    write_text(staging / "install.py", INSTALL_PY.replace("%VERSION%", version), executable=True)
    write_text(staging / "README-INSTALL.md", README_INSTALL.replace("%VERSION%", version))
    return staging


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", default=VERSION_DEFAULT)
    args = ap.parse_args()
    version = args.version
    rel = ROOT / "releases" / f"inf-vein-swind-{version}"
    if not (rel / f"inf_vein_swind-{version}-cp312-none-any.whl").is_file():
        raise SystemExit(f"wheel missing under {rel}")

    packages = rel / "packages"
    if packages.exists():
        shutil.rmtree(packages)
    packages.mkdir(parents=True)

    staging = packages / f"_stage-{version}"
    stage_kit(rel, version, staging)

    base = f"inf-vein-swind-{version}-py312-any"
    zip_path = packages / f"{base}.zip"
    tar_path = packages / f"{base}.tar.gz"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(staging.iterdir()):
            # zip: put files at archive root for easy Windows extract
            zf.write(p, arcname=f"{base}/{p.name}")

    with tarfile.open(tar_path, "w:gz") as tf:
        tf.add(staging, arcname=base)

    shutil.rmtree(staging)

    # Also copy installers next to the wheel for git-checkout installs
    for name in ("install.sh", "install.ps1", "install.py", "README-INSTALL.md"):
        src_text = {
            "install.sh": INSTALL_SH.replace("%VERSION%", version),
            "install.ps1": INSTALL_PS1.replace("%VERSION%", version),
            "install.py": INSTALL_PY.replace("%VERSION%", version),
            "README-INSTALL.md": README_INSTALL.replace("%VERSION%", version),
        }[name]
        write_text(rel / name, src_text, executable=name.endswith(".sh") or name.endswith(".py"))

    manifests = []
    for path in (zip_path, tar_path, rel / f"inf_vein_swind-{version}-cp312-none-any.whl"):
        manifests.append({"file": path.name if path.parent == packages else path.relative_to(rel).as_posix(), "sha256": digest(path), "bytes": path.stat().st_size})

    # Fix wheel path in manifest to be relative to packages listing
    package_manifest = {
        "version": version,
        "python": "3.12",
        "platforms": ["windows", "macos", "linux"],
        "wheel_tag": "cp312-none-any",
        "archives": [
            {"file": zip_path.name, "sha256": digest(zip_path), "bytes": zip_path.stat().st_size, "primary_for": ["windows"]},
            {"file": tar_path.name, "sha256": digest(tar_path), "bytes": tar_path.stat().st_size, "primary_for": ["linux", "macos"]},
        ],
        "wheel": {
            "file": f"../inf_vein_swind-{version}-cp312-none-any.whl",
            "sha256": digest(rel / f"inf_vein_swind-{version}-cp312-none-any.whl"),
        },
        "installers": ["install.sh", "install.ps1", "install.py"],
    }
    (packages / "MANIFEST.json").write_text(json.dumps(package_manifest, indent=2) + "\n", encoding="utf-8")
    lines = [f"{digest(p)}  {p.name}" for p in (zip_path, tar_path)]
    (packages / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Update candidate.json
    cand_path = rel / "candidate.json"
    cand = json.loads(cand_path.read_text(encoding="utf-8"))
    cand["cross_platform"] = {
        "packages_dir": "packages/",
        "zip": zip_path.name,
        "tar_gz": tar_path.name,
        "zip_sha256": digest(zip_path),
        "tar_gz_sha256": digest(tar_path),
        "platforms": ["windows", "macos", "linux"],
        "wheel_tag": "cp312-none-any",
    }
    cand["install"] = {
        "python": "3.12",
        "key_environment": "INF_VEIN_SWIND_KEY_FILE",
        "windows": "powershell -ExecutionPolicy Bypass -File .\\install.ps1",
        "unix": "chmod +x install.sh && ./install.sh",
        "any": "python3 install.py",
        "command": "pip install cryptography>=42 && pip install --no-index --no-deps --force-reinstall inf_vein_swind-%s-cp312-none-any.whl"
        % version,
    }
    cand["note"] = (
        "Encrypted wheel + cross-platform kits (zip/tar.gz) staged under releases/. "
        "License key stays outside the repository."
    )
    cand_path.write_text(json.dumps(cand, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(package_manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
