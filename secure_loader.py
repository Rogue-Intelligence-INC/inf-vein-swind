"""Public bootstrap; authenticated core payloads never write decrypted files."""
import base64
import importlib.abc
import importlib.util
import json
import marshal
import os
from pathlib import Path
import sys


class ProtectedModules(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def __init__(self, package):
        self.package = package
        self.directory = Path(sys.modules[package].__file__).parent
        self.manifest = json.loads((self.directory / "_secure_manifest.json").read_text(encoding="utf-8"))

    def find_spec(self, fullname, path=None, target=None):
        row = self.manifest["modules"].get(fullname)
        if row is None:
            return None
        return importlib.util.spec_from_loader(fullname, self, is_package=row["package"])

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        if list(sys.version_info[:2]) != self.manifest["python"]:
            raise ImportError("Protected payload requires the matching CPython minor version")
        env = self.manifest["key_environment"]
        keyfile = os.environ.get(env + "_FILE")
        if keyfile:
            try:
                encoded = Path(keyfile).read_text(encoding="ascii").strip()
            except OSError as exc:
                raise ImportError("License key required: cannot read " + env + "_FILE") from exc
        else:
            encoded = os.environ.get(env)
        if not encoded:
            raise ImportError("License key required: set " + env + "_FILE")
        try:
            key = base64.b64decode(encoded, validate=True)
            if len(key) != 32:
                raise ValueError("invalid key size")
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM

            row = self.manifest["modules"][module.__name__]
            path = (self.directory / row["payload"]).resolve()
            if not path.is_relative_to(self.directory.resolve()):
                raise ValueError("foreign payload")
            raw = path.read_bytes()
            aad = (self.package + ":" + self.manifest["version"] + ":" + module.__name__).encode()
            code = marshal.loads(AESGCM(key).decrypt(raw[:12], raw[12:], aad))
        except Exception:
            raise ImportError("License invalid or protected payload modified") from None
        relative = module.__name__.split(".")
        root = self.directory.parent
        module.__file__ = str(
            root.joinpath(*relative, "__init__.pye")
            if row["package"]
            else root.joinpath(*relative).with_suffix(".pye")
        )
        if row["package"]:
            module.__path__ = [str(root.joinpath(*relative))]
        exec(code, module.__dict__)


def install(package):
    if not any(isinstance(f, ProtectedModules) and f.package == package for f in sys.meta_path):
        sys.meta_path.insert(0, ProtectedModules(package))
