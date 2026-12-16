"""Private PEP 517 wheel-only build for swind-sdk. No plaintext core or sdist."""
from __future__ import annotations

import base64
import hashlib
import json
import marshal
import os
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
EXPORTS = {"Client": "client"}


def configuration():
    return json.loads((ROOT / "edition.json").read_text(encoding="utf-8"))


def get_requires_for_build_wheel(config_settings=None):
    return ["cryptography>=42"]


def build_sdist(*args, **kwargs):
    raise RuntimeError("Proprietary release: source distributions are disabled")


def metadata(config):
    return "\n".join(
        [
            "Metadata-Version: 2.4",
            "Name: " + config["distribution"],
            "Version: " + config["version"],
            "Summary: Frozen inf-vein × s-wind SDK (" + config["edition"] + ")",
            "Requires-Python: >=3.12,<3.13",
            "License-Expression: LicenseRef-Proprietary",
            "License-File: LICENSE",
            "Description-Content-Type: text/markdown",
            "Requires-Dist: cryptography>=42",
            "Project-URL: Repository, https://github.com/Rogue-Intelligence-INC/inf-vein-swind",
            "",
            (ROOT / "PACKAGE_README.md").read_text(encoding="utf-8"),
            "",
        ]
    )


def prepare_metadata_for_build_wheel(metadata_directory, config_settings=None):
    config = configuration()
    folder = config["distribution"].replace("-", "_") + "-" + config["version"] + ".dist-info"
    target = Path(metadata_directory) / folder
    target.mkdir(parents=True, exist_ok=True)
    (target / "METADATA").write_text(metadata(config), encoding="utf-8")
    return folder


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 12):
        raise RuntimeError("Build using CPython 3.12")
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    config = configuration()
    package = config["package"]
    keyenv = config["key_environment"]
    keyfile = os.environ.get(keyenv + "_FILE")
    if not keyfile:
        raise RuntimeError("Build license key file required; keys must remain outside the source repository")
    path = Path(keyfile).resolve()
    if path.is_relative_to(ROOT):
        raise RuntimeError("Refusing a license key inside the source repository")
    key = base64.b64decode(path.read_text(encoding="ascii").strip(), validate=True)
    if len(key) != 32:
        raise ValueError("Invalid build key size")
    aes = AESGCM(key)
    files = {}
    modules = {}
    nonces = set()
    folder = ROOT / package
    for source in sorted(folder.rglob("*")):
        if not source.is_file() or "__pycache__" in source.parts:
            continue
        if source.suffix != ".py":
            continue
        if source == folder / "__init__.py" or source == folder / "cli.py":
            continue
        parts = source.relative_to(ROOT).with_suffix("").parts
        is_package = parts[-1] == "__init__"
        fullname = ".".join(parts[:-1] if is_package else parts)
        code = compile(
            source.read_text(encoding="utf-8-sig"),
            "<protected:" + fullname + ">",
            "exec",
            dont_inherit=True,
            optimize=0,
        )
        nonce = os.urandom(12)
        while nonce in nonces:
            nonce = os.urandom(12)
        nonces.add(nonce)
        name = "_payload/" + hashlib.sha256(fullname.encode()).hexdigest() + ".bin"
        aad = (package + ":" + config["version"] + ":" + fullname).encode()
        files[package + "/" + name] = nonce + aes.encrypt(nonce, marshal.dumps(code), aad)
        modules[fullname] = {
            "package": is_package,
            "payload": name,
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        }
    bootstrap = (
        "__version__ = %r\n"
        "from ._loader import install\n"
        "install(__name__)\n"
        "_EXPORTS = %r\n"
        "__all__ = [*_EXPORTS, '__version__']\n"
        "def __getattr__(name):\n"
        "    module = _EXPORTS.get(name)\n"
        "    if module is None:\n"
        "        raise AttributeError(name)\n"
        "    from importlib import import_module\n"
        "    return getattr(import_module('.' + module, __name__), name)\n"
    ) % (config["version"], EXPORTS)
    files[package + "/__init__.py"] = bootstrap.encode()
    files[package + "/_loader.py"] = (ROOT / "secure_loader.py").read_bytes()
    files[package + "/cli.py"] = (folder / "cli.py").read_bytes()
    manifest = {
        "version": config["version"],
        "python": [3, 12],
        "key_environment": keyenv,
        "compile_optimization": 0,
        "modules": modules,
    }
    files[package + "/_secure_manifest.json"] = json.dumps(manifest, indent=2).encode()
    dist = config["distribution"].replace("-", "_") + "-" + config["version"]
    info = dist + ".dist-info"
    files[info + "/METADATA"] = metadata(config).encode()
    files[info + "/WHEEL"] = (
        b"Wheel-Version: 1.0\nGenerator: inf-vein-swind-protected-build\nRoot-Is-Purelib: true\nTag: cp312-none-any\n"
    )
    files[info + "/entry_points.txt"] = (
        b"[console_scripts]\ninf-vein-swind = inf_vein_swind.cli:main\n"
        b"\n[inf_vein.fate_extensions]\nswind = inf_vein_swind.fate_adapter:provide\n"
    )
    records = []
    wheel_path = Path(wheel_directory) / (dist + "-cp312-none-any.whl")
    with zipfile.ZipFile(wheel_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, blob in sorted(files.items()):
            zf.writestr(name, blob)
            digest = hashlib.sha256(blob).hexdigest()
            records.append(f"{name},sha256={digest},{len(blob)}")
        record_body = "\n".join(records + [info + "/RECORD,,"]) + "\n"
        zf.writestr(info + "/RECORD", record_body)
    return wheel_path.name
