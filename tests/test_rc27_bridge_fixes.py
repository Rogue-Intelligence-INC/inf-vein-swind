
"""rc27 bridge wiring, caller-id preservation and weak-evidence routing (CPU only, mocked LLM)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from inf_vein_swind import Client, fate_adapter, llm_json, recognize

ROOT = Path(__file__).resolve().parents[1]
RC27 = Path(os.environ.get("INF_VEIN_HOST_PATH") or (ROOT.parent / "inf-vein"))
PHYSICS = "A steel ball of mass 2 kg is dropped from 20 m. Use Newton mechanics and energy conservation to find its impact speed."
COPPER = "A copper sphere is launched vertically; use momentum and energy to compute the maximum height."
PUMP = (
    "Size a centrifugal pump and piping for a cooling-water loop: 120 m3/h, 35 m head, "
    "minimize life-cycle cost of pump plus pipe friction losses."
)
PV = "Size a rooftop photovoltaic array with battery energy storage (PV BESS) for a warehouse with 400 kWh daily load."
STEAM = (
    "Ontario food plant replaces natural-gas steam boilers with electric boilers "
    "and heat pumps at 110 psig; ASME CRN required."
)

rc27_bridge = pytest.mark.skipif(
    not (RC27 / "valhalla_server" / "swind_bridge.py").is_file(),
    reason="host inf-vein rc27 swind_bridge not available",
)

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


@pytest.fixture
def fake_llm(monkeypatch):
    """Replace the host Fate semantic call with a scripted responder."""
    state = {"responses": {}, "calls": []}

    def fake_call(complete, name, system, data, properties, **kw):
        state["calls"].append({"name": name, "system": system, "data": data, "properties": properties})
        resp = state["responses"].get(name)
        if callable(resp):
            return resp(data, properties)
        if resp is None:
            raise AssertionError("unexpected llm call " + name)
        return dict(resp)

    monkeypatch.setattr(llm_json, "call", fake_call)
    return state


# ------------------------------------------------ 1. rc27 swind_bridge wiring ---

@rc27_bridge
def test_provide_registers_swind_ops_through_bridge(spy):
    from valhalla_server import fate_extensions, fate_tasks, swind_bridge

    fate_extensions.uninstall("swind")
    try:
        names = swind_bridge.install(fate_adapter.provide)
        assert names == [
            "swind.recognize", "swind.science", "swind.analyze", "swind.solve",
            "swind.route", "swind.assemble", "swind.export",
        ]
        for n in names:
            op = fate_tasks.OPERATIONS[n]
            assert op.authority != "evidence_proved"
            assert op.publish is None
            assert callable(op.obligations)
        assert swind_bridge.install(fate_adapter.provide) == names  # idempotent

        spy.clear()
        out = swind_bridge.run("swind.recognize", {"brief": PUMP})
        assert out["status"] == "completed"
        assert out["gate"]["accepted"] is True
        assert out["artifact"]["id"]
        assert out["output"]["best"]["pack_id"] == "pump_piping_lcc"
        out = swind_bridge.run("swind.science", {"brief": PHYSICS})
        assert out["status"] == "completed" and out["output"]["best"]["field_id"] == "physics"
        out = swind_bridge.run(
            "swind.analyze", {"brief": PV, "customer_id": "cust-bridge", "case_id": "case-bridge"})
        assert out["status"] == "completed"
        assert out["output"]["request"]["customer_id"] == "cust-bridge"
        assert out["output"]["request"]["recognized_pack_id"] == "pv_bess_sizing"
        out = swind_bridge.run("swind.solve", {"brief": PUMP})
        assert out["status"] == "completed" and out["artifact"]["id"]
        assert out["output"]["analysis"]["status"] == "analyzed"
        assert spy == ["swind.recognize", "swind.science", "swind.analyze", "swind.solve"]
        with pytest.raises(swind_bridge.ExtensionError):
            swind_bridge.run("swind.not_registered", {"brief": "x"})
    finally:
        fate_extensions.uninstall("swind")


@rc27_bridge
def test_bridge_obligations_are_real_gate_checks():
    from valhalla_server import fate_extensions, swind_bridge

    fate_adapter.host()
    fate_extensions.uninstall("swind")
    try:
        swind_bridge.install(fate_adapter.provide)
        out = swind_bridge.run("swind.analyze", {"brief": PUMP, "customer_id": "c", "case_id": "k"})
        assert out["status"] == "completed"
        assert set(out["gate"]["required"]) == {
            "result_object", "has_request", "pack_binding_consistent", "unrecognized_pack_reported_unresolved"}
        bad = swind_bridge.run("swind.route", "not-an-object")
        assert bad["status"] != "completed"
        assert not (bad.get("artifact") or {}).get("id")
    finally:
        fate_extensions.uninstall("swind")


@rc27_bridge
def test_run_bridge_helper_and_client_still_use_fate(spy):
    from valhalla_server import fate_extensions

    fate_extensions.uninstall("swind")
    try:
        spy.clear()
        out = fate_adapter.run_bridge("recognize", {"brief": STEAM})
        assert out["status"] == "completed" and out["artifact"]["id"]
        assert spy == ["swind.recognize"]
    finally:
        fate_extensions.uninstall("swind")
    spy.clear()
    c = Client()
    assert c.recognize(STEAM)["fate"]["operation"] == "inf_vein_swind.recognize"
    assert "industry.recognize" in c.install_fate()
    assert spy == ["inf_vein_swind.recognize"]


@rc27_bridge
def test_entry_point_metadata_discovered_by_swind_bridge(tmp_path):
    """Simulate installed dist metadata declaring the entry point from pyproject."""
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '[project.entry-points."inf_vein.fate_extensions"]' in pyproject
    assert 'swind = "inf_vein_swind.fate_adapter:provide"' in pyproject
    dist = tmp_path / "inf_vein_swind-0.1.0rc1.dist-info"
    dist.mkdir()
    (dist / "METADATA").write_text("Metadata-Version: 2.4\nName: inf-vein-swind\nVersion: 0.1.0rc1\n", encoding="utf-8")
    (dist / "entry_points.txt").write_text(
        "[console_scripts]\ninf-vein-swind = inf_vein_swind.cli:main\n\n"
        "[inf_vein.fate_extensions]\nswind = inf_vein_swind.fate_adapter:provide\n",
        encoding="utf-8",
    )
    code = (
        "import json, sys\n"
        "sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2]); sys.path.insert(0, sys.argv[3])\n"
        "from valhalla_server import swind_bridge, fate_extensions\n"
        "r = {'available': swind_bridge.available()}\n"
        "r['installed'] = swind_bridge.install()\n"
        "out = swind_bridge.run('swind.recognize', {'brief': sys.argv[4]})\n"
        "r['status'] = out['status']; r['artifact'] = bool((out.get('artifact') or {}).get('id'))\n"
        "r['pack'] = out['output']['best']['pack_id']\n"
        "print(json.dumps(r))\n"
    )
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path), str(RC27), str(ROOT), PUMP],
        capture_output=True, text=True, encoding="utf-8", env=env,
    )
    assert proc.returncode == 0, proc.stderr
    r = json.loads(proc.stdout)
    assert r == {
        "available": True,
        "installed": ["swind.recognize", "swind.science", "swind.analyze", "swind.solve",
                      "swind.route", "swind.assemble", "swind.export"],
        "status": "completed",
        "artifact": True,
        "pack": "pump_piping_lcc",
    }


def test_wheel_backend_declares_extension_entry_point():
    src = (ROOT / "edition_build_backend.py").read_text(encoding="utf-8")
    assert "[inf_vein.fate_extensions]" in src
    assert "swind = inf_vein_swind.fate_adapter:provide" in src


# -------------------------------------- 2. caller customer_id / case_id kept ---

LLM_OVERRIDE = {
    "customer_id": "warehouse", "case_id": "pv-bess-sizing", "title": "t", "prefer_standards": [], "tags": [],
    "steam_psig": "", "objective_name": "", "objective_unit": "", "analysis_notes": "", "pending_still_open": True,
}


@pytest.mark.parametrize("method", ["analyze", "solve"])
def test_caller_ids_not_overwritten_by_llm(fake_llm, method):
    fake_llm["responses"]["industry_pack_refine"] = {"pack_id": "pv_bess_sizing", "confidence": 1.0, "why": "ok"}
    fake_llm["responses"]["industry_request_analyze"] = LLM_OVERRIDE
    out = getattr(Client(complete=lambda *a, **k: None), method)(
        PV, use_llm=True, customer_id="cust-caller", case_id="case-caller")
    assert any(c["name"] == "industry_request_analyze" for c in fake_llm["calls"])
    assert out["request"]["customer_id"] == "cust-caller"
    assert out["request"]["case_id"] == "case-caller"
    if method == "solve":
        assert out["analysis"]["request"]["customer_id"] == "cust-caller"


def test_default_ids_not_overwritten_by_llm(fake_llm):
    fake_llm["responses"]["industry_pack_refine"] = {"pack_id": "pv_bess_sizing", "confidence": 1.0, "why": "ok"}
    fake_llm["responses"]["industry_request_analyze"] = LLM_OVERRIDE
    out = Client(complete=lambda *a, **k: None).analyze(PV, use_llm=True)
    assert out["request"]["customer_id"] == "cust-infvein"
    assert out["request"]["case_id"] == "case-001"


def test_blank_caller_ids_may_use_llm_suggestion():
    rec = recognize.recognize_industry(PV)
    req = recognize.draft_request_from_recognition(
        rec, customer_id="", case_id="", brief=PV, llm_fields={"customer_id": "from-llm", "case_id": "llm-case"})
    assert (req["customer_id"], req["case_id"]) == ("from-llm", "llm-case")
    req = recognize.draft_request_from_recognition(
        rec, customer_id="keep-me", case_id="keep-case", brief=PV,
        llm_fields={"customer_id": "from-llm", "case_id": "llm-case"})
    assert (req["customer_id"], req["case_id"]) == ("keep-me", "keep-case")


@rc27_bridge
def test_bridge_analyze_preserves_caller_ids_with_llm(fake_llm):
    from valhalla_server import fate_extensions, swind_bridge

    fake_llm["responses"]["industry_pack_refine"] = {"pack_id": "pv_bess_sizing", "confidence": 1.0, "why": "ok"}
    fake_llm["responses"]["industry_request_analyze"] = LLM_OVERRIDE
    fate_extensions.uninstall("swind")
    try:
        swind_bridge.install(fate_adapter.provide)
        out = swind_bridge.run(
            "swind.analyze", {"brief": PV, "customer_id": "cust-b", "case_id": "case-b"},
            arguments={"use_llm": True}, context={"complete": lambda *a, **k: None})
        assert out["status"] == "completed"
        assert out["output"]["request"]["customer_id"] == "cust-b"
        assert out["output"]["request"]["case_id"] == "case-b"
    finally:
        fate_extensions.uninstall("swind")


# ------------------------------------ 3. weak single-term industry evidence ---

@pytest.mark.parametrize("brief", [PHYSICS, COPPER])
def test_science_brief_with_single_material_word_is_not_industry_matched(brief):
    hit = recognize.recognize_industry(brief)
    assert hit["status"] == "unmatched"
    assert hit["best"] is None
    out = Client().recognize(brief)
    assert out["status"] == "unmatched" and out["best"] is None
    a = Client().analyze(brief)
    assert a["status"] == "unresolved"
    assert not a["request"]["recognized_pack_id"]


def test_science_brief_refine_does_not_force_industry(fake_llm):
    def refine(data, properties):
        # even if a model would pick something, no supported candidate exists -> not called
        return {"pack_id": "factory_cutting", "confidence": 0.75, "why": "material word"}

    fake_llm["responses"]["industry_pack_refine"] = refine
    out = Client(complete=lambda *a, **k: None).recognize(PHYSICS, refine=True)
    assert out["status"] == "unmatched" and out["best"] is None
    assert fake_llm["calls"] == []


def test_refine_empty_pick_abstains(fake_llm):
    fake_llm["responses"]["industry_pack_refine"] = {"pack_id": "", "confidence": 0.2, "why": "not an industry task"}
    out = Client(complete=lambda *a, **k: None).recognize(PUMP, refine=True)
    props = fake_llm["calls"][0]["properties"]
    assert "" in props["pack_id"]["enum"]
    assert set(props["pack_id"]["enum"]) <= {"pump_piping_lcc", ""}
    assert out["status"] == "unmatched" and out["best"] is None


def test_refine_cannot_pick_outside_supported_candidates(fake_llm):
    fake_llm["responses"]["industry_pack_refine"] = {"pack_id": "factory_cutting", "confidence": 0.9, "why": "x"}
    out = Client(complete=lambda *a, **k: None).recognize(PUMP, refine=True)
    assert out["best"]["pack_id"] == "pump_piping_lcc"


def test_single_weak_term_without_science_context_still_matches():
    assert recognize.recognize_industry("steel")["best"]["pack_id"] == "factory_cutting"


def test_caller_declared_tag_is_sufficient_even_with_science_context():
    hit = recognize.recognize_industry(PHYSICS, tags=["steel"])
    assert hit["status"] == "matched"
    assert hit["best"]["pack_id"] == "factory_cutting"


@pytest.mark.parametrize(
    "brief,pack",
    [
        (STEAM, "steam_electrification"),
        (PUMP, "pump_piping_lcc"),
        (PV, "pv_bess_sizing"),
        ("Amdahl parallel speedup for n=32 processors", "parallel_speedup"),
        ("factory steel cutting of bars with kerf", "factory_cutting"),
    ],
)
def test_real_industry_briefs_still_match(brief, pack):
    hit = recognize.recognize_industry(brief)
    assert hit["status"] == "matched"
    assert hit["best"]["pack_id"] == pack
