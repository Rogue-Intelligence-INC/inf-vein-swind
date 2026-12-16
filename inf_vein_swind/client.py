"""Public SDK API: recognize -> science -> LLM analyze -> s-wind solve.

Every public method runs its work as an SDK Fate operation inside the host
inf-vein Fate runtime and returns Fate's integrated result (with a fate
record). If the Fate runtime is unavailable, FateUnavailableError is raised.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .fate_adapter import FateExecutionError, FateUnavailableError, run_through_fate


class Client:
    """inf-vein x s-wind product SDK. All results are integrated by Fate."""

    def __init__(
        self,
        *,
        swind_bin: str | None = None,
        complete: Callable[..., Any] | None = None,
    ):
        self.swind_bin = swind_bin
        self.complete = complete

    def _bin(self) -> str:
        return self.swind_bin or ""

    def recognize(
        self,
        brief: str,
        *,
        tags: list[str] | None = None,
        standards: list[str] | None = None,
        top_k: int = 5,
        refine: bool = False,
    ) -> dict:
        return run_through_fate(
            "recognize",
            {"brief": brief, "tags": list(tags or []), "standards": list(standards or [])},
            {"top_k": int(top_k), "refine": bool(refine)},
            complete=self.complete,
        )

    def science(self, brief: str, *, top_k: int = 5) -> dict:
        return run_through_fate("science", {"brief": brief}, {"top_k": int(top_k)})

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
        return run_through_fate(
            "analyze",
            {
                "brief": brief,
                "customer_id": customer_id,
                "case_id": case_id,
                "tags": list(tags or []),
                "standards": list(standards or []),
            },
            {"use_llm": bool(use_llm), "customer_id": customer_id, "case_id": case_id},
            complete=self.complete,
        )

    def route(self, request: dict) -> dict:
        return run_through_fate("route", request, {"binary": self._bin()})

    def assemble(self, request: dict, evidence: dict, *, dir: str | Path | None = None) -> dict:
        return run_through_fate(
            "assemble", {"request": request, "evidence": evidence}, {"dir": str(dir) if dir else "", "binary": self._bin()}
        )

    def export(self, pack: str, evidence: dict, *, dir: str | Path, channels: str | None = None) -> dict:
        return run_through_fate(
            "export",
            {"pack": pack, "evidence": evidence},
            {"dir": str(dir), "channels": channels or "", "binary": self._bin()},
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
        value: dict[str, Any] = {"brief": brief, "customer_id": customer_id, "case_id": case_id}
        if evidence is not None:
            value["evidence"] = evidence
        return run_through_fate(
            "solve",
            value,
            {
                "use_llm": bool(use_llm),
                "dir": str(dir) if dir else "",
                "binary": self._bin(),
                "customer_id": customer_id,
                "case_id": case_id,
            },
            complete=self.complete,
        )

    def install_fate(self) -> list[str]:
        """Register SDK Fate ops into a host inf-vein process (does not modify its source tree)."""
        from .fate_adapter import install

        return install(swind_bin=self.swind_bin, complete=self.complete)


__all__ = ["Client", "FateUnavailableError", "FateExecutionError"]
