"""Fate integration for the inf-vein x s-wind SDK.

Every public Client / CLI result is produced by executing an SDK Fate operation
through the host inf-vein Fate runtime (valhalla_server.fate_runtime.execute),
so the operation's proposal, obligations and task gate all run inside Fate.
If no usable host Fate runtime can be loaded, calls raise
FateUnavailableError instead of returning an un-integrated result.
"""
from __future__ import annotations

import importlib
import logging
import os
import sys
from pathlib import Path
from typing import Any, Callable

from . import recognize
from . import swind_runner

log = logging.getLogger("inf_vein_swind.fate")

OP_PREFIX = "inf_vein_swind."


class FateUnavailableError(RuntimeError):
    """The host Fate runtime could not be loaded or does not expose task execution."""


class FateExecutionError(RuntimeError):
    """The Fate runtime raised while executing an SDK operation."""


_HOST: dict[str, Any] = {}


def _host_candidates() -> list[Path]:
    out: list[Path] = []
    env = os.environ.get("INF_VEIN_HOST_PATH")
    if env:
        out.append(Path(env))
    # Sibling checkout: <rogue-products>/inf-vein-swind/inf_vein_swind -> <rogue-products>/inf-vein
    out.append(Path(__file__).resolve().parents[2] / "inf-vein")
    return out


def _import_runtime():
    errors: list[str] = []
    try:
        return importlib.import_module("valhalla_server.fate_runtime")
    except ImportError as exc:
        errors.append(f"valhalla_server.fate_runtime on sys.path: {exc!r}")
    for root in _host_candidates():
        if not (root / "valhalla_server" / "fate_runtime.py").is_file():
            errors.append(f"{root}: no valhalla_server/fate_runtime.py")
            continue
        if str(root) not in sys.path:
            sys.path.append(str(root))
        try:
            return importlib.import_module("valhalla_server.fate_runtime")
        except Exception as exc:  # host present but broken: report, never continue silently
            errors.append(f"{root}: {type(exc).__name__}: {exc}")
    raise FateUnavailableError(
        "Fate runtime unavailable; inf-vein-swind requires the host inf-vein Fate runtime. "
        "Put the inf-vein checkout on PYTHONPATH or set INF_VEIN_HOST_PATH. Tried: " + " | ".join(errors)
    )


def host():
    """Return (fate_runtime, fate_tasks), loading and registering SDK ops once."""
    if not _HOST:
        runtime = _import_runtime()
        if not callable(getattr(runtime, "execute", None)):
            raise FateUnavailableError("host valhalla_server.fate_runtime has no execute()")
        try:
            tasks = importlib.import_module("valhalla_server.fate_tasks")
        except ImportError as exc:
            raise FateUnavailableError(f"host valhalla_server.fate_tasks unavailable: {exc!r}") from exc
        for attr in ("Operation", "register", "OPERATIONS"):
            if not hasattr(tasks, attr):
                raise FateUnavailableError(f"host Fate tasks registry lacks {attr}")
        _HOST["runtime"] = runtime
        _HOST["tasks"] = tasks
        _HOST["ops"] = _register_sdk_ops(tasks)
    return _HOST["runtime"], _HOST["tasks"]


# ---------------------------------------------------------------- produce ---

def _recognize(brief, tags, standards, top_k, refine, complete):
    hit = recognize.recognize_industry(brief, tags=tags, standards=standards, top_k=top_k)
    if refine:
        if complete is None:
            raise RuntimeError("refine=True requires Client(complete=...)")
        refined = recognize.refine_with_llm(brief, hit, complete)
        hit = dict(hit)
        hit["llm_refine"] = refined
        pick = refined.get("pack_id")
        if hit.get("status") == "matched" and not pick:
            # The model found no industry pack among the supported candidates: abstain.
            hit["status"] = "unmatched"
            hit["best"] = None
            hit["unmatched_reason"] = "llm_refine_no_industry_pack"
        for row in (hit.get("top") or []) if hit.get("status") == "matched" else []:
            if row["pack_id"] == pick:
                from copy import deepcopy

                hit["best"] = deepcopy(row)
                hit["best"]["llm_confidence"] = refined.get("confidence")
                hit["best"]["llm_why"] = refined.get("why")
                break
    return hit


def _analyze(brief, *, use_llm, customer_id, case_id, tags, standards, complete):
    industry = _recognize(brief, tags, standards, 5, use_llm, complete)
    science = recognize.recognize_science(brief, top_k=5)
    if industry.get("best") and industry["best"].get("science"):
        science = dict(science)
        pack_sci = {
            "field_id": "pack_declared",
            "score": industry["best"].get("score") or 1,
            "hits": list(industry["best"]["science"]),
            "subjects": list(industry["best"]["science"]),
        }
        science["top"] = [pack_sci] + list(science.get("top") or [])
        science["best"] = pack_sci
        science["status"] = "matched"
    pack_recognized = bool((industry.get("best") or {}).get("pack_id"))
    llm_block = None
    llm_fields: dict = {}
    if use_llm and pack_recognized:
        if complete is None:
            raise RuntimeError("use_llm=True requires Client(complete=...)")
        llm_block = recognize.analyze_with_llm(brief, industry, science, complete)
        llm_fields = llm_block["llm_fields"]
    request = recognize.draft_request_from_recognition(
        industry, customer_id=customer_id, case_id=case_id, brief=brief, llm_fields=llm_fields
    )
    out = {
        "industry": industry,
        "science": science,
        "request": request,
        "llm": None if llm_block is None else llm_block.get("llm"),
        "pending_still_open": True if llm_block is None else bool(llm_block.get("pending_still_open")),
        "status": "analyzed" if pack_recognized else "unresolved",
    }
    if not pack_recognized:
        out["unresolved_reason"] = "industry_pack_not_recognized"
        out["requires_explicit_pack"] = True
    return out


def _brief_obj(value):
    if isinstance(value, str):
        return {"brief": value}
    if not isinstance(value, dict):
        raise ValueError("swind_sdk_input_requires_brief_or_object")
    return value


def _p_recognize(value, arguments, context):
    v = _brief_obj(value)
    hit = _recognize(
        v.get("brief") or "",
        list(v.get("tags") or []),
        list(v.get("standards") or []),
        int(arguments.get("top_k") or 5),
        arguments.get("refine") is True,
        (context or {}).get("complete"),
    )
    return {"value": hit, "paths": [[]]}


def _p_science(value, arguments, context):
    v = _brief_obj(value)
    return {"value": recognize.recognize_science(v.get("brief") or "", top_k=int(arguments.get("top_k") or 5)), "paths": [[]]}


def _p_analyze(value, arguments, context):
    v = _brief_obj(value)
    out = _analyze(
        v.get("brief") or "",
        use_llm=arguments.get("use_llm") is True,
        customer_id=v.get("customer_id") or arguments.get("customer_id") or "cust-infvein",
        case_id=v.get("case_id") or arguments.get("case_id") or "case-001",
        tags=list(v.get("tags") or []),
        standards=list(v.get("standards") or []),
        complete=(context or {}).get("complete"),
    )
    return {"value": out, "paths": [[]]}


def _p_solve(value, arguments, context):
    v = _brief_obj(value)
    analysis = _analyze(
        v.get("brief") or "",
        use_llm=arguments.get("use_llm") is True,
        customer_id=v.get("customer_id") or arguments.get("customer_id") or "cust-infvein",
        case_id=v.get("case_id") or arguments.get("case_id") or "case-001",
        tags=[],
        standards=[],
        complete=(context or {}).get("complete"),
    )
    out: dict[str, Any] = {"analysis": analysis, "request": analysis["request"], "delivery": None}
    evidence = v.get("evidence")
    if evidence is not None:
        d = arguments.get("dir") or None
        out["delivery"] = swind_runner.assemble(
            analysis["request"], evidence, out_dir=Path(d) if d else None, binary=arguments.get("binary") or None
        )
    return {"value": out, "paths": [[]]}


def _p_route(value, arguments, context):
    if not isinstance(value, dict):
        raise ValueError("route_requires_request_object")
    return {"value": swind_runner.route(value, binary=arguments.get("binary") or None), "paths": [[]]}


def _p_assemble(value, arguments, context):
    if not isinstance(value, dict) or not isinstance(value.get("request"), dict) or not isinstance(value.get("evidence"), dict):
        raise ValueError("request_and_evidence_required")
    d = arguments.get("dir") or None
    return {
        "value": swind_runner.assemble(
            value["request"], value["evidence"], out_dir=Path(d) if d else None, binary=arguments.get("binary") or None
        ),
        "paths": [[]],
    }


def _p_export(value, arguments, context):
    if not isinstance(value, dict) or not isinstance(value.get("evidence"), dict):
        raise ValueError("export_requires_evidence_object")
    d = arguments.get("dir")
    if not d:
        raise ValueError("export_requires_dir")
    return {
        "value": swind_runner.export_from_evidence(
            value.get("pack") or "",
            value["evidence"],
            out_dir=Path(d),
            channels=arguments.get("channels") or None,
            binary=arguments.get("binary") or None,
        ),
        "paths": [[]],
    }


# ------------------------------------------------------------ obligations ---

def _val(proposal):
    return proposal.get("value") if isinstance(proposal, dict) else None


def _o_recognize(value, arguments, proposal, context):
    out = _val(proposal)
    return {
        "result_object": isinstance(out, dict) and out.get("status") in {"matched", "unmatched"},
        "catalog_present": bool(isinstance(out, dict) and (out.get("catalog_size") or 0) > 0),
    }


def _o_science(value, arguments, proposal, context):
    out = _val(proposal)
    return {"result_object": isinstance(out, dict) and out.get("status") in {"matched", "unmatched"}}


def _analysis_checks(out):
    if not isinstance(out, dict):
        return {"result_object": False}
    req = out.get("request") if isinstance(out.get("request"), dict) else {}
    pack = ((out.get("industry") or {}).get("best") or {}).get("pack_id")
    return {
        "result_object": True,
        "has_request": bool(req.get("customer_id")) and bool(req.get("case_id")),
        "pack_binding_consistent": (req.get("recognized_pack_id") or None) == (pack or None),
        "unrecognized_pack_reported_unresolved": bool(pack) or out.get("status") == "unresolved",
    }


def _o_analyze(value, arguments, proposal, context):
    return _analysis_checks(_val(proposal))


def _o_solve(value, arguments, proposal, context):
    out = _val(proposal)
    if not isinstance(out, dict):
        return {"result_object": False}
    checks = _analysis_checks(out.get("analysis"))
    delivery = out.get("delivery")
    if isinstance(delivery, dict) and delivery.get("delivery_dir"):
        checks["pending_md_when_dir"] = bool(delivery.get("pending_md"))
    return checks


def _o_swind(value, arguments, proposal, context):
    return {"result_object": isinstance(_val(proposal), dict)}


_BIN = {"binary": {"type": "string", "default": ""}}
_IDS = {"customer_id": {"type": "string", "default": "cust-infvein"}, "case_id": {"type": "string", "default": "case-001"}}


def _register_sdk_ops(tasks) -> list[str]:
    specs = [
        ("recognize", "SDK industry pack recognition, integrated by Fate.",
         {"top_k": {"type": "integer", "default": 5}, "refine": {"type": "boolean", "default": False}},
         _p_recognize, _o_recognize),
        ("science", "SDK science field signals, integrated by Fate.",
         {"top_k": {"type": "integer", "default": 5}}, _p_science, _o_science),
        ("analyze", "SDK recognize + science + request draft, integrated by Fate.",
         {"use_llm": {"type": "boolean", "default": False}, **_IDS}, _p_analyze, _o_analyze),
        ("solve", "SDK analyze + optional s-wind assemble, integrated by Fate.",
         {"use_llm": {"type": "boolean", "default": False}, "dir": {"type": "string", "default": ""}, **_BIN, **_IDS},
         _p_solve, _o_solve),
        ("route", "SDK s-wind industry route, integrated by Fate.", dict(_BIN), _p_route, _o_swind),
        ("assemble", "SDK s-wind assemble, integrated by Fate.",
         {"dir": {"type": "string", "default": ""}, **_BIN}, _p_assemble, _o_swind),
        ("export", "SDK s-wind export from evidence, integrated by Fate.",
         {"dir": {"type": "string", "default": ""}, "channels": {"type": "string", "default": ""}, **_BIN},
         _p_export, _o_swind),
    ]
    names = []
    for short, desc, params, produce, obligations in specs:
        name = OP_PREFIX + short
        if name not in tasks.OPERATIONS:
            tasks.register(name, tasks.Operation(desc, params, produce, obligations, "industry_compute"))
        names.append(name)
    return names


def run_through_fate(short: str, value: Any, arguments: dict | None = None, *, complete: Callable[..., Any] | None = None) -> dict:
    """Execute one SDK operation inside the host Fate runtime and return Fate's integrated result.

    Fate decides: only a completed task whose gate accepted is released. Otherwise the
    caller receives Fate's unresolved/failed status (an abstention), never the raw proposal.
    """
    runtime, _tasks = host()
    op = OP_PREFIX + short
    try:
        executed = runtime.execute({"operation": op, "input": value, "arguments": dict(arguments or {})}, complete=complete, context={"complete": complete})
    except Exception as exc:
        raise FateExecutionError(f"Fate execution failed for {op}: {type(exc).__name__}: {exc}") from exc
    artifact = executed.get("artifact") or {}
    gate = executed.get("gate") or {}
    record = {
        "operation": op,
        "status": executed.get("status"),
        "gate_accepted": gate.get("accepted") is True,
        "artifact_id": artifact.get("id"),
        "obligations": {k: v for k, v in gate.items() if k not in {"accepted", "state", "input_refs", "input_frame", "producer_certificate"}},
    }
    if executed.get("status") == "completed" and record["gate_accepted"] and isinstance(executed.get("output"), dict):
        out = dict(executed["output"])
        out["fate"] = record
        return out
    log.info("Fate did not release %s: status=%s", op, executed.get("status"))
    return {
        "status": "unresolved",
        "decision": "abstain",
        "reason": "fate_" + str(executed.get("status")),
        "fate": record,
    }


# ------------------------------------------ rc27 extension provider (swind) ---

BRIDGE_PREFIX = "swind."


def _sdk_specs():
    return [
        ("recognize", "S-wind SDK industry pack recognition, integrated by Fate.",
         {"top_k": {"type": "integer", "default": 5}, "refine": {"type": "boolean", "default": False}},
         _p_recognize, _o_recognize, "industry_compute"),
        ("science", "S-wind SDK science field signals, integrated by Fate.",
         {"top_k": {"type": "integer", "default": 5}}, _p_science, _o_science, "science_signal"),
        ("analyze", "S-wind SDK recognize + science + request draft, integrated by Fate.",
         {"use_llm": {"type": "boolean", "default": False}, **_IDS}, _p_analyze, _o_analyze, "industry_compute"),
        ("solve", "S-wind SDK analyze + optional s-wind assemble, integrated by Fate.",
         {"use_llm": {"type": "boolean", "default": False}, "dir": {"type": "string", "default": ""}, **_BIN, **_IDS},
         _p_solve, _o_solve, "industry_compute"),
        ("route", "S-wind SDK s-wind industry route, integrated by Fate.", dict(_BIN), _p_route, _o_swind,
         "industry_compute"),
        ("assemble", "S-wind SDK s-wind assemble, integrated by Fate.",
         {"dir": {"type": "string", "default": ""}, **_BIN}, _p_assemble, _o_swind, "industry_compute"),
        ("export", "S-wind SDK s-wind export from evidence, integrated by Fate.",
         {"dir": {"type": "string", "default": ""}, "channels": {"type": "string", "default": ""}, **_BIN},
         _p_export, _o_swind, "industry_compute"),
    ]


def provide(registrar) -> list[str]:
    """rc27 extension provider for ``valhalla_server.swind_bridge`` / ``fate_extensions``.

    Registers ``swind.<op>`` operations through ``registrar.register`` so each one runs
    through ``fate_runtime.execute`` (proposal -> obligations -> task_gate -> signed
    task_artifact). Authorities are non-reserved; no custom publisher is installed.
    """
    names = []
    for short, desc, params, produce, obligations, authority in _sdk_specs():
        names.append(registrar.register(
            short, registrar.Operation(desc, params, produce, obligations, authority)))
    return names


def run_bridge(short: str, value: Any, arguments: dict | None = None, *,
               complete: Callable[..., Any] | None = None) -> dict:
    """Run ``swind.<short>`` through the host rc27 S-wind bridge (installs the provider if needed)."""
    host()
    try:
        bridge = importlib.import_module("valhalla_server.swind_bridge")
    except ImportError as exc:
        raise FateUnavailableError(
            f"host valhalla_server.swind_bridge unavailable (requires inf-vein rc27+): {exc!r}") from exc
    bridge.install(provide)
    op = BRIDGE_PREFIX + short
    try:
        return bridge.run(op, value, arguments=dict(arguments or {}), complete=complete,
                          context={"complete": complete})
    except Exception as exc:
        raise FateExecutionError(f"Fate execution failed for {op}: {type(exc).__name__}: {exc}") from exc


# ------------------------------------------------- host registration (opt) ---

def _tasks_module():
    errors = []
    for name in (
        "inf_vein_experimental.tasks",
        "inf_vein_standard.tasks",
        "valhalla_server.fate_tasks",
    ):
        try:
            mod = importlib.import_module(name)
        except ImportError as exc:
            errors.append(f"{name}: {exc!r}")
            continue
        if hasattr(mod, "register") and hasattr(mod, "Operation"):
            return mod
        errors.append(f"{name}: missing register/Operation")
    raise FateUnavailableError("No Fate tasks registry (host inf-vein not on PYTHONPATH): " + " | ".join(errors))


def install(*, swind_bin: str | None = None, complete: Callable[..., Any] | None = None) -> list[str]:
    """Register the SDK's host-facing industry.* ops plus all SDK ops. Failures raise."""
    if swind_bin:
        os.environ["SWIND_BIN"] = swind_bin
    runtime, tasks = host()
    registered = list(_HOST.get("ops") or [])
    registry = _tasks_module()

    def recognize_produce(value, arguments, context):
        v = _brief_obj(value)
        return _p_recognize(v, arguments, {**(context or {}), "complete": complete or (context or {}).get("complete")})

    def science_produce(value, arguments, context):
        return _p_science(value, arguments, context)

    specs = [
        ("industry.recognize", tasks.Operation(
            "Recognize industry pack (inf-vein-swind SDK).",
            {"top_k": {"type": "integer", "default": 5}, "refine": {"type": "boolean", "default": False}},
            recognize_produce, _o_recognize, "industry_compute")),
        ("industry.science", tasks.Operation(
            "Science field signals (inf-vein-swind SDK).",
            {"top_k": {"type": "integer", "default": 5}}, science_produce, _o_science, "science_signal")),
        ("industry.swind.assemble", tasks.Operation(
            "Assemble s-wind delivery from request+evidence (inf-vein-swind SDK).",
            {"dir": {"type": "string", "default": ""}, "binary": {"type": "string", "default": ""}},
            lambda value, arguments, context: _p_assemble(
                value, {**arguments, "binary": arguments.get("binary") or swind_bin or ""}, context),
            _o_swind, "industry_compute")),
    ]
    for name, op in specs:
        if name in getattr(registry, "OPERATIONS", {}):
            registered.append(name)
            continue
        registry.register(name, op)
        registered.append(name)
    return registered
