#!/usr/bin/env python3
"""Install the staged encrypted wheel from releases/ and smoke-test Client.recognize."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_VERSION = "0.1.0rc1"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", default=DEFAULT_VERSION)
    ap.add_argument("--key-file", type=Path, default=None, help="INF_VEIN_SWIND_KEY_FILE (required to import)")
    ap.add_argument("--target", type=Path, default=None, help="pip --target dir (default: temp)")
    args = ap.parse_args()

    rel = ROOT / "releases" / f"inf-vein-swind-{args.version}"
    cand = json.loads((rel / "candidate.json").read_text(encoding="utf-8"))
    wheel = rel / cand["wheel"]
    if not wheel.is_file():
        raise SystemExit(f"missing wheel: {wheel}")
    got = digest(wheel)
    if got != cand["wheel_sha256"]:
        raise SystemExit(f"sha256 mismatch: {got} != {cand['wheel_sha256']}")
    print("sha256 OK", got)

    key = args.key_file or Path(os.environ.get("INF_VEIN_SWIND_KEY_FILE") or "")
    if not key or not Path(key).is_file():
        # Try default local key path used at freeze time
        fallback = Path.home() / ".inf-vein-swind" / "keys" / f"{args.version}.key"
        if fallback.is_file():
            key = fallback
        else:
            raise SystemExit("Set --key-file or INF_VEIN_SWIND_KEY_FILE (key is never in git)")
    key = Path(key).resolve()
    os.environ["INF_VEIN_SWIND_KEY_FILE"] = str(key)

    target = args.target or Path(tempfile.mkdtemp(prefix="inf-vein-swind-install-"))
    target.mkdir(parents=True, exist_ok=True)
    # Wheel is self-contained bytecode; cryptography must already be on the interpreter
    # (not bundled in the private index). --no-deps avoids failing offline installs.
    try:
        import cryptography  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "cryptography>=42"], check=True)
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--no-index",
            "--no-deps",
            "--force-reinstall",
            "--target",
            str(target),
            str(wheel),
        ],
        check=True,
    )
    env = {**os.environ, "PYTHONPATH": str(target), "INF_VEIN_SWIND_KEY_FILE": str(key), "PYTHONDONTWRITEBYTECODE": "1"}
    probe = subprocess.run(
        [
            sys.executable,
            "-c",
            "from inf_vein_swind import Client, __version__\n"
            "c=Client()\n"
            "hit=c.recognize('110 psig steam electrification e-boiler heat pump ASME')\n"
            "assert hit['best']['pack_id']=='steam_electrification'\n"
            "out=c.analyze('Amdahl parallel speedup n=32', use_llm=False)\n"
            "assert out['request']['recognized_pack_id']=='parallel_speedup'\n"
            "print('OK', __version__, hit['best']['pack_id'], out['request']['recognized_pack_id'])\n",
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    print(probe.stdout)
    if probe.returncode != 0:
        print(probe.stderr, file=sys.stderr)
        return probe.returncode
    print("install+import smoke PASS target=", target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
