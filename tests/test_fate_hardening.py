"""Fate hardening tests for the inf-vein x s-wind SDK."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import inf_vein_swind
from inf_vein_swind import Client, FateExecutionError, FateUnavailableError
from inf_vein_swind import fate_adapter, llm_json, recognize

ROOT = Path(__file__).resolve().parents[1]
STEAM = (
    "Ontario food plant replaces natural-gas steam boilers with electric boilers "
    "and heat pumps at 110 psig; ASME CRN required."
)
UNMATCHED = "qqq zzz nothing here"


@pytest.fixture
def spy(monkeypatch):
    runtime, _ = fate_adapter.host()
    calls = []
    original = runtime.execute

    def wrapped(task, **kw):
        calls.append(task["operation"])
        return original(task, **kw)

    monkeypatch.setattr(runtime, "execute", wrapped)
    return calls


def _assert_fate(out, op):
    assert out["fate"]["operation"] == "inf_vein_swind." + op
    assert out["fate"]["status"] == "completed"
    assert out["fate"]["gate_accepted"] is True
    assert out["fate"]["artifact_id"]


def test_recognize_through_fate(spy):
    out = Client().recognize(STEAM)
    assert spy == ["inf_vein_swind.recognize"]
    assert out["best"]["pack_id"] == "steam_electrification"
    _assert_fate(out, "recognize")


def test_science_through_fate(spy):
    out = Client().science("thermodynamics and heat transfer of a boiler")
    assert spy == ["inf_vein_swind.science"]
    _assert_fate(out, "science")


def test_analyze_through_fate(spy):
    out = Client().analyze("Amdahl parallel speedup for n=32 processors", customer_id="cust-t", case_id="cs-1")
    assert spy == ["inf_vein_swind.analyze"]
    assert out["request"]["recognized_pack_id"] == "parallel_speedup"
    _assert_fate(out, "analyze")


def test_solve_through_fate(spy):
    out = Client().solve("Amdahl parallel speedup for n=32 processors")
    assert spy == ["inf_vein_swind.solve"]
    assert out["request"]["recognized_pack_id"] == "parallel_speedup"
    assert out["delivery"] is None
    _assert_fate(out, "solve")


def test_route_assemble_export_through_fate(spy, monkeypatch):
    from inf_vein_swind import swind_runner

    monkeypatch.setattr(swind_runner, "route", lambda request, binary=None: {"stdout": "", "plan": {}})
    monkeypatch.setattr(swind_runner, "assemble", lambda request, evidence, out_dir=None, binary=None: {"stdout": ""})
    monkeypatch.setattr(
        swind_runner, "export_from_evidence",
        lambda pack, evidence, out_dir, channels=None, binary=None: {"delivery_dir": str(out_dir)},
    )
    c = Client()
    _assert_fate(c.route({"customer_id": "a", "case_id": "b"}), "route")
    _assert_fate(c.assemble({"customer_id": "a"}, {"e": 1}), "assemble")
    _assert_fate(c.export("p", {"e": 1}, dir=ROOT / "target" / "unused"), "export")
    assert spy == ["inf_vein_swind.route", "inf_vein_swind.assemble", "inf_vein_swind.export"]


@pytest.mark.parametrize(
    "cmd,op",
    [
        (["recognize", STEAM], "recognize"),
        (["science", STEAM], "science"),
        (["analyze", STEAM], "analyze"),
        (["solve", STEAM], "solve"),
    ],
)
def test_cli_through_fate(cmd, op):
    proc = subprocess.run(
        [sys.executable, "-m", "inf_vein_swind", *cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"
    )
    assert proc.returncode == 0, proc.stderr
    _assert_fate(json.loads(proc.stdout), op)


def _block_host(monkeypatch, tmp_path):
    monkeypatch.setattr(fate_adapter, "_HOST", {})
    monkeypatch.setenv("INF_VEIN_HOST_PATH", str(tmp_path / "no-such-host"))
    monkeypatch.setattr(fate_adapter, "_host_candidates", lambda: [tmp_path / "no-such-host"])
    for name in [m for m in sys.modules if m == "valhalla_server" or m.startswith("valhalla_server.")]:
        monkeypatch.delitem(sys.modules, name)
    real_import = fate_adapter.importlib.import_module

    def no_host(name, *a, **k):
        if name.startswith("valhalla_server"):
            raise ModuleNotFoundError(name)
        return real_import(name, *a, **k)

    monkeypatch.setattr(fate_adapter.importlib, "import_module", no_host)


def test_missing_fate_raises_for_every_client_method(monkeypatch, tmp_path):
    _block_host(monkeypatch, tmp_path)
    c = Client()
    for fn in (
        lambda: c.recognize(STEAM),
        lambda: c.science(STEAM),
        lambda: c.analyze(STEAM),
        lambda: c.solve(STEAM),
        lambda: c.route({"customer_id": "a"}),
        lambda: c.assemble({}, {}),
        lambda: c.export("p", {}, dir=tmp_path),
        lambda: c.install_fate(),
    ):
        with pytest.raises(FateUnavailableError):
            fn()


def test_missing_fate_cli_fails_explicitly(tmp_path):
    env = dict(os.environ, INF_VEIN_HOST_PATH=str(tmp_path / "no-such-host"), PYTHONPATH=str(ROOT))
    code = (
        "import sys, runpy\n"
        "class Block:\n"
        "    def find_spec(self, name, path=None, target=None):\n"
        "        if name == 'valhalla_server' or name.startswith('valhalla_server.'):\n"
        "            raise ModuleNotFoundError(name)\n"
        "        return None\n"
        "sys.meta_path.insert(0, Block())\n"
        "import inf_vein_swind.fate_adapter as fa\n"
        "from pathlib import Path\n"
        "fa._host_candidates = lambda: [Path(r'" + str(tmp_path / "no-such-host") + "')]\n"
        "sys.argv = ['inf_vein_swind', 'recognize', 'steam boiler']\n"
        "from inf_vein_swind.cli import main\n"
        "raise SystemExit(main())\n"
    )
    proc = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 3, (proc.stdout, proc.stderr)
    assert proc.stdout.strip() == ""
    assert "FateUnavailableError" in proc.stderr


def test_fate_gate_rejection_returns_abstention_not_raw(monkeypatch):
    runtime, _ = fate_adapter.host()
    monkeypatch.setattr(
        runtime, "execute",
        lambda task, **kw: {"status": "unresolved", "output": None, "gate": {"accepted": False}, "artifact": None},
    )
    out = Client().recognize(STEAM)
    assert out["decision"] == "abstain"
    assert out["status"] == "unresolved"
    assert "best" not in out


def test_fate_exception_is_raised_not_swallowed(monkeypatch):
    runtime, _ = fate_adapter.host()

    def boom(task, **kw):
        raise ValueError("fate broke")

    monkeypatch.setattr(runtime, "execute", boom)
    with pytest.raises(FateExecutionError):
        Client().recognize(STEAM)


def test_unmatched_analyze_does_not_default_pack():
    out = Client().analyze(UNMATCHED)
    assert out["status"] == "unresolved"
    assert out["unresolved_reason"] == "industry_pack_not_recognized"
    assert out["requires_explicit_pack"] is True
    assert not out["request"]["recognized_pack_id"]
    assert "steam_electrification" not in json.dumps(out)


def test_unmatched_analyze_with_llm_does_not_default_pack_or_call_model():
    calls = []

    def complete(*a, **k):
        calls.append(a)
        raise AssertionError("model must not be called for an unrecognized pack")

    out = Client(complete=complete).analyze(UNMATCHED, use_llm=True)
    assert calls == []
    assert out["status"] == "unresolved"
    assert not out["request"]["recognized_pack_id"]
    assert "steam_electrification" not in json.dumps(out)


def test_analyze_with_llm_helper_has_no_default_pack(monkeypatch):
    seen = {}

    def fake_call(complete, name, system, data, properties, **kw):
        seen["data"] = data
        return {
            "customer_id": "c", "case_id": "k", "title": "t", "prefer_standards": [], "tags": [],
            "steam_psig": "", "objective_name": "", "objective_unit": "", "analysis_notes": "",
            "pending_still_open": True,
        }

    monkeypatch.setattr(llm_json, "call", fake_call)
    block = recognize.analyze_with_llm(UNMATCHED, {"best": None}, {"top": []}, lambda *a, **k: None)
    assert block["llm_fields"]["labels"]["pack_id"] is None


def test_llm_json_uses_host_fate_semantics(monkeypatch):
    import valhalla_server.fate_semantics as fs

    seen = []
    monkeypatch.setattr(fs, "call", lambda *a, **k: seen.append(a[1]) or {"ok": True})
    assert llm_json.call(lambda *a, **k: None, "n", "s", {}, {"ok": {}}) == {"ok": True}
    assert seen == ["n"]


def test_llm_json_fate_failure_does_not_fall_back_to_raw_model(monkeypatch):
    import valhalla_server.fate_semantics as fs

    def fate_fail(*a, **k):
        raise ValueError("semantic_signal_failed")

    raw_calls = []

    def complete(*a, **k):
        raw_calls.append(a)
        return '{"ok": true}'

    monkeypatch.setattr(fs, "call", fate_fail)
    with pytest.raises(ValueError, match="semantic_signal_failed"):
        llm_json.call(complete, "n", "s", {}, {"ok": {}})
    assert raw_calls == []


def test_llm_json_missing_fate_semantics_raises(monkeypatch):
    real_import = llm_json.importlib.import_module

    def no_semantics(name, *a, **k):
        if name == "valhalla_server.fate_semantics":
            raise ModuleNotFoundError(name)
        return real_import(name, *a, **k)

    raw_calls = []
    monkeypatch.setattr(llm_json.importlib, "import_module", no_semantics)
    with pytest.raises(FateUnavailableError):
        llm_json.call(lambda *a, **k: raw_calls.append(a), "n", "s", {}, {"ok": {}})
    assert raw_calls == []


def test_no_silent_exception_swallowing_in_package():
    pkg = Path(inf_vein_swind.__file__).parent
    for path in pkg.glob("*.py"):
        src = path.read_text(encoding="utf-8")
        assert "except Exception:\n        pass" not in src, path.name
        assert "steam_electrification\"" not in src.replace('"id": "steam_electrification"', ""), path.name
