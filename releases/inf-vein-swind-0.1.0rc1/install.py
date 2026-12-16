#!/usr/bin/env python3
"""Cross-platform installer (Windows / macOS / Linux) for the kit beside this file."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
VERSION = "0.1.0rc1"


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
