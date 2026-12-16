#!/usr/bin/env python3
"""Build encrypted inf-vein-swind wheel, verify import, write candidate.json (local artifact)."""
from __future__ import annotations

import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "inf_vein_swind"
KEY_ENV = "INF_VEIN_SWIND_KEY_FILE"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--new-test-key", action="store_true")
    parser.add_argument("--encrypt-binary", type=Path, default=None, help="Optional swind.exe to VALENC1")
    args = parser.parse_args()
    key, out = args.key_file.resolve(), args.out.resolve()
    if key.is_relative_to(ROOT) or (out.exists() and key.is_relative_to(out)):
        parser.error("Use an external key outside source and artifacts")
    if args.new_test_key:
        key.parent.mkdir(parents=True, exist_ok=True)
        with open(key, "xb") as f:
            f.write(base64.b64encode(os.urandom(32)))
        try:
            os.chmod(key, 0o600)
        except OSError:
            pass
    if not key.is_file():
        parser.error("External build key required")
    out.mkdir(parents=True, exist_ok=False)
    os.environ[KEY_ENV] = str(key)
    sys.path.insert(0, str(ROOT))
    import edition_build_backend as builder

    version = builder.configuration()["version"]
    wheel_name = builder.build_wheel(out)
    wheel = out / wheel_name
    # Isolated import check
    installed = out / "installed"
    installed.mkdir()
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--no-index", "--no-deps", "--target", str(installed), str(wheel)],
        check=True,
        cwd=out,
    )
    env = {
        **os.environ,
        "PYTHONPATH": str(installed),
        KEY_ENV: str(key),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    check = subprocess.run(
        [
            sys.executable,
            "-c",
            "import inf_vein_swind; from inf_vein_swind import Client; print(inf_vein_swind.__version__)",
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    (out / "install.log").write_text(check.stdout + check.stderr, encoding="utf-8")
    if check.returncode != 0 or version not in check.stdout:
        raise SystemExit(f"isolated import failed: {check.stderr}")

    binary_enc = None
    if args.encrypt_binary:
        # VALENC1 companion for native binary (separate raw 32-byte key derived from same b64)
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        import struct

        MAGIC = b"VALENC1\x00"
        CHUNK = 1 << 20
        raw_key = base64.b64decode(key.read_text(encoding="ascii").strip(), validate=True)
        aes = AESGCM(raw_key)
        src = args.encrypt_binary
        dst = out / (src.name + ".enc")
        with open(src, "rb") as fin, open(dst, "wb") as fout:
            fout.write(MAGIC)
            fout.write(struct.pack("<I", CHUNK))
            while True:
                plain = fin.read(CHUNK)
                if not plain:
                    break
                nonce = os.urandom(12)
                cipher = aes.encrypt(nonce, plain, MAGIC)
                fout.write(struct.pack("<I", len(cipher)))
                fout.write(nonce)
                fout.write(cipher)
        binary_enc = {"path": dst.name, "sha256": digest(dst), "source": str(src)}

    with ZipFile(wheel) as z:
        manifest = json.loads(z.read(PACKAGE + "/_secure_manifest.json"))

    candidate = {
        "distribution": "inf-vein-swind",
        "version": version,
        "wheel": wheel_name,
        "wheel_sha256": digest(wheel),
        "modules": len(manifest["modules"]),
        "published": False,
        "checks": {"wheel_build": True, "isolated_import": True},
        "binary_enc": binary_enc,
        "note": "Wheel stays local; git push ships source + this candidate freeze only.",
    }
    (out / "candidate.json").write_text(json.dumps(candidate, indent=2) + "\n", encoding="utf-8")
    # Freeze copy under sdk/releases for the branch commit (no key, no wheel bytes if huge — store meta)
    freeze = ROOT / "releases" / f"inf-vein-swind-{version}"
    freeze.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out / "candidate.json", freeze / "candidate.json")
    (freeze / "WHEEL_SHA256").write_text(candidate["wheel_sha256"] + "\n", encoding="utf-8")
    print(json.dumps(candidate, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
