"""Trusted subprocess wrapper around the `swind` binary."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any


class SwindError(RuntimeError):
    pass


def resolve_binary(explicit: str | None = None) -> str:
    for candidate in (explicit, os.environ.get("SWIND_BIN"), shutil.which("swind")):
        if candidate and Path(candidate).is_file():
            return str(Path(candidate).resolve())
    # Sibling s-wind checkout
    root = Path(__file__).resolve().parents[2].parent / "s-wind"
    for name in ("swind.exe", "swind"):
        for sub in ("target/release", "target/debug"):
            p = root / sub / name
            if p.is_file():
                return str(p)
    raise SwindError("swind binary not found; set SWIND_BIN")


def run_swind(args: list[str], *, binary: str | None = None) -> subprocess.CompletedProcess[str]:
    bin_path = resolve_binary(binary)
    proc = subprocess.run(
        [bin_path, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise SwindError(f"swind {' '.join(args)} failed ({proc.returncode}): {proc.stderr[-2000:]}")
    return proc


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def route(request: dict, *, binary: str | None = None) -> dict:
    with tempfile.TemporaryDirectory(prefix="ivs-route-") as tmp:
        req = Path(tmp) / "req.json"
        write_json(req, request)
        proc = run_swind(["industry", "route", str(req)], binary=binary)
        text = proc.stdout.strip()
        plan = None
        for line in reversed(text.splitlines()):
            line = line.strip()
            if line.startswith("{") or line.startswith("["):
                try:
                    plan = json.loads(line)
                    break
                except json.JSONDecodeError:
                    continue
        return {"stdout": text, "plan": plan}


def assemble(request: dict, evidence: dict, *, out_dir: Path | None = None, binary: str | None = None) -> dict:
    with tempfile.TemporaryDirectory(prefix="ivs-assemble-") as tmp:
        t = Path(tmp)
        req, ev = t / "req.json", t / "evidence.json"
        write_json(req, request)
        write_json(ev, evidence)
        args = ["industry", "assemble", str(req), str(ev)]
        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            args += ["--dir", str(out_dir)]
        run_json = t / "run.json"
        args += ["--out", str(run_json)]
        proc = run_swind(args, binary=binary)
        payload: dict[str, Any] = {"stdout": proc.stdout}
        if run_json.is_file():
            payload["run"] = json.loads(run_json.read_text(encoding="utf-8"))
        if out_dir is not None:
            payload["delivery_dir"] = str(out_dir.resolve())
            payload["artifacts"] = sorted(p.name for p in out_dir.iterdir())
            payload["pending_md"] = (out_dir / "PENDING.md").is_file()
            payload["disclaimer_md"] = (out_dir / "DISCLAIMER.md").is_file()
        return payload


def export_from_evidence(
    pack: str, evidence: dict, *, out_dir: Path, channels: str | None = None, binary: str | None = None
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ivs-export-") as tmp:
        ev = Path(tmp) / "evidence.json"
        write_json(ev, evidence)
        args = ["export", "from-evidence", "--pack", pack, "--evidence", str(ev), "--dir", str(out_dir)]
        if channels:
            args += ["--channels", channels]
        proc = run_swind(args, binary=binary)
        return {
            "stdout": proc.stdout,
            "delivery_dir": str(out_dir.resolve()),
            "artifacts": sorted(p.name for p in out_dir.iterdir()),
            "pending_md": (out_dir / "PENDING.md").is_file(),
            "disclaimer_md": (out_dir / "DISCLAIMER.md").is_file(),
        }
