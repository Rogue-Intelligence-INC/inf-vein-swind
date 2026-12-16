"""Public SDK API: recognize → science → LLM analyze → s-wind solve."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any, Callable

from . import recognize
from . import swind_runner


class Client:
    """inf-vein × s-wind product SDK (standalone freeze; does not modify base inf-vein)."""

    def __init__(
        self,
        *,
        swind_bin: str | None = None,
        complete: Callable[..., Any] | None = None,
    ):
        self.swind_bin = swind_bin
        self.complete = complete

    def recognize(
        self,
        brief: str,
        *,
        tags: list[str] | None = None,
        standards: list[str] | None = None,
        top_k: int = 5,
        refine: bool = False,
    ) -> dict:
        hit = recognize.recognize_industry(brief, tags=tags, standards=standards, top_k=top_k)
        if refine:
            if self.complete is None:
                raise RuntimeError("refine=True requires Client(complete=...)")
            refined = recognize.refine_with_llm(brief, hit, self.complete)
            hit = deepcopy(hit)
            hit["llm_refine"] = refined
            pick = refined.get("pack_id")
            for row in hit.get("top") or []:
                if row["pack_id"] == pick:
                    hit["best"] = deepcopy(row)
                    hit["best"]["llm_confidence"] = refined.get("confidence")
                    hit["best"]["llm_why"] = refined.get("why")
                    break
        return hit

    def science(self, brief: str, *, top_k: int = 5) -> dict:
        return recognize.recognize_science(brief, top_k=top_k)

    def analyze(
        self,
        brief: str,
        *,
        use_llm: bool = False,
        customer_id: str = "cust-infvein",
        case_id: str = "case-001",
        tags: list[str] | None = None,
        standards: list[str] | None = None,
    ) -> dict:
        industry = self.recognize(brief, tags=tags, standards=standards, refine=use_llm)
        science = self.science(brief)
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
        llm_block = None
        llm_fields: dict = {}
        if use_llm:
            if self.complete is None:
                raise RuntimeError("use_llm=True requires Client(complete=...)")
            llm_block = recognize.analyze_with_llm(brief, industry, science, self.complete)
            llm_fields = llm_block["llm_fields"]
        request = recognize.draft_request_from_recognition(
            industry, customer_id=customer_id, case_id=case_id, brief=brief, llm_fields=llm_fields
        )
        return {
            "industry": industry,
            "science": science,
            "request": request,
            "llm": None if llm_block is None else llm_block.get("llm"),
            "pending_still_open": True if llm_block is None else bool(llm_block.get("pending_still_open")),
        }

    def route(self, request: dict) -> dict:
        return swind_runner.route(request, binary=self.swind_bin)

    def assemble(self, request: dict, evidence: dict, *, dir: str | Path | None = None) -> dict:
        out = Path(dir) if dir else None
        return swind_runner.assemble(request, evidence, out_dir=out, binary=self.swind_bin)

    def export(self, pack: str, evidence: dict, *, dir: str | Path, channels: str | None = None) -> dict:
        return swind_runner.export_from_evidence(
            pack, evidence, out_dir=Path(dir), channels=channels, binary=self.swind_bin
        )

    def solve(
        self,
        brief: str,
        *,
        evidence: dict | None = None,
        dir: str | Path | None = None,
        use_llm: bool = False,
        customer_id: str = "cust-infvein",
        case_id: str = "case-001",
    ) -> dict:
        analysis = self.analyze(brief, use_llm=use_llm, customer_id=customer_id, case_id=case_id)
        out: dict[str, Any] = {"analysis": analysis, "request": analysis["request"], "delivery": None}
        if evidence is not None:
            out["delivery"] = self.assemble(analysis["request"], evidence, dir=dir)
        return out

    def install_fate(self) -> list[str]:
        """Optionally register Fate ops into a host inf-vein process (does not modify its source tree)."""
        from .fate_adapter import install

        return install(swind_bin=self.swind_bin, complete=self.complete)
