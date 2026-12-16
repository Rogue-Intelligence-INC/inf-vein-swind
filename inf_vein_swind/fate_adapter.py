"""Optional Fate Operation registration into a *host* inf-vein process.

Does not patch or rewrite the base inf-vein repository — runtime register only.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from . import recognize
from . import swind_runner


def _tasks_module():
    for name in (
        "inf_vein_experimental.tasks",
        "inf_vein_standard.tasks",
        "valhalla_server.fate_tasks",
    ):
        try:
            mod = __import__(name, fromlist=["register", "Operation", "OPERATIONS"])
            if hasattr(mod, "register") and hasattr(mod, "Operation"):
                return mod
        except Exception:
            continue
    raise ImportError("No Fate tasks registry (host inf-vein not on PYTHONPATH)")


def install(*, swind_bin: str | None = None, complete: Callable[..., Any] | None = None) -> list[str]:
    import os

    if swind_bin:
        os.environ["SWIND_BIN"] = swind_bin
    tasks = _tasks_module()

    def recognize_produce(value, arguments, context):
        if isinstance(value, str):
            brief, tags, standards = value, [], []
        else:
            brief = (value or {}).get("brief") or (value or {}).get("text") or ""
            tags = list((value or {}).get("tags") or [])
            standards = list((value or {}).get("prefer_standards") or [])
        hit = recognize.recognize_industry(brief, tags=tags, standards=standards, top_k=int(arguments.get("top_k") or 5))
        if arguments.get("refine") is True:
            fn = complete or (context or {}).get("complete")
            if fn is None:
                from valhalla_server import model_binding

                fn = model_binding.complete
            refined = recognize.refine_with_llm(brief, hit, fn)
            hit = dict(hit)
            hit["llm_refine"] = refined
        return {"value": hit, "paths": [[]]}

    def recognize_obligations(value, arguments, proposal, context):
        out = proposal.get("value") if isinstance(proposal, dict) else None
        return {
            "result_object": isinstance(out, dict) and out.get("status") in {"matched", "unmatched"},
            "catalog_present": bool(isinstance(out, dict) and (out.get("catalog_size") or 0) > 0),
        }

    def science_produce(value, arguments, context):
        brief = value if isinstance(value, str) else ((value or {}).get("brief") or "")
        return {"value": recognize.recognize_science(brief, top_k=int(arguments.get("top_k") or 5)), "paths": [[]]}

    def science_obligations(value, arguments, proposal, context):
        out = proposal.get("value") if isinstance(proposal, dict) else None
        return {"result_object": isinstance(out, dict) and out.get("status") in {"matched", "unmatched"}}

    def assemble_produce(value, arguments, context):
        if not isinstance(value, dict):
            raise ValueError("assemble_requires_object")
        request, evidence = value.get("request"), value.get("evidence")
        if not isinstance(request, dict) or not isinstance(evidence, dict):
            raise ValueError("request_and_evidence_required")
        out = arguments.get("dir") or None
        if out == "":
            out = None
        result = swind_runner.assemble(
            request, evidence, out_dir=Path(out) if out else None, binary=arguments.get("binary") or swind_bin
        )
        return {"value": result, "paths": [[]]}

    def assemble_obligations(value, arguments, proposal, context):
        out = proposal.get("value") if isinstance(proposal, dict) else None
        ok = isinstance(out, dict)
        pending_ok = True
        if ok and out.get("delivery_dir"):
            pending_ok = bool(out.get("pending_md"))
        return {"json_object": ok, "pending_page_present_when_dir": pending_ok}

    specs = [
        (
            "industry.recognize",
            tasks.Operation(
                "Recognize industry pack (inf-vein-swind SDK).",
                {"top_k": {"type": "integer", "default": 5}, "refine": {"type": "boolean", "default": False}},
                recognize_produce,
                recognize_obligations,
                "industry_compute",
            ),
        ),
        (
            "industry.science",
            tasks.Operation(
                "Science field signals (inf-vein-swind SDK).",
                {"top_k": {"type": "integer", "default": 5}},
                science_produce,
                science_obligations,
                "science_signal",
            ),
        ),
        (
            "industry.swind.assemble",
            tasks.Operation(
                "Assemble s-wind delivery from request+evidence (inf-vein-swind SDK).",
                {"dir": {"type": "string", "default": ""}, "binary": {"type": "string", "default": ""}},
                assemble_produce,
                assemble_obligations,
                "industry_compute",
            ),
        ),
    ]
    registered = []
    for name, op in specs:
        if name in getattr(tasks, "OPERATIONS", {}):
            registered.append(name)
            continue
        try:
            tasks.register(name, op)
        except TypeError:
            tasks.register(
                name,
                tasks.Operation(op.description, op.parameters, op.produce, op.obligations, getattr(op, "authority", "industry_compute")),
            )
        registered.append(name)
    return registered
