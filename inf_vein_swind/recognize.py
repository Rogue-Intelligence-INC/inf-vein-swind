"""Deterministic industry-topic recognition (inf-vein native, no swind binary).

Scores briefs against the built-in catalog using lexicon / tags / standards.
LLM refinement is optional via ``refine_with_llm`` (fate_semantics.call).
"""
from __future__ import annotations

import re
from copy import deepcopy

from .catalog import INDUSTRY_PACKS, SCIENCE_FIELDS, pack_by_id, pack_ids


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def _contains_phrase(hay: str, needle: str) -> bool:
    n = _norm(needle)
    if not n:
        return False
    if " " in n or any(c in n for c in ".-/"):
        return n in hay
    return re.search(rf"(?<![a-z0-9]){re.escape(n)}(?![a-z0-9])", hay) is not None


def score_pack(brief: str, pack: dict, *, tags: list[str] | None = None, standards: list[str] | None = None) -> dict:
    hay = _norm(brief)
    tags_l = [_norm(t) for t in (tags or [])]
    std_l = [s.upper().replace("-", "_") for s in (standards or [])]
    score = 0
    reasons: list[str] = []

    for std in pack.get("standards") or []:
        key = std.upper().replace("-", "_")
        if any(p == key or key in p or p in key for p in std_l):
            score += 100
            reasons.append(f"explicit standard {std}")
        token = std.split("_")[0].lower()
        if len(token) >= 3 and _contains_phrase(hay, token):
            score += 40
            reasons.append(f"brief standard token {token}")

    for tag in pack.get("tags") or []:
        t = _norm(tag)
        if t in tags_l:
            score += 50
            reasons.append(f"tag {t}")
        elif _contains_phrase(hay, t) or _contains_phrase(hay, t.replace("_", " ")):
            score += 25
            reasons.append(f"brief tag {t}")

    for phrase in pack.get("lexicon") or []:
        if _contains_phrase(hay, phrase):
            score += 18
            reasons.append(f"lexicon '{phrase}'")

    for sci in pack.get("science") or []:
        if _contains_phrase(hay, sci.replace("_", " ")):
            score += 12
            reasons.append(f"science hint {sci}")

    if _contains_phrase(hay, pack["id"].replace("_", " ")) or pack["id"] in hay:
        score += 15
        reasons.append(f"pack id {pack['id']}")

    return {
        "pack_id": pack["id"],
        "title": pack["title"],
        "sector": pack.get("sector"),
        "maturity": pack.get("maturity"),
        "score": score,
        "reasons": reasons[:12],
        "standards": list(pack.get("standards") or []),
        "tags": list(pack.get("tags") or []),
        "science": list(pack.get("science") or []),
        "pending_scope": list(pack.get("pending_scope") or []),
        "optimizer_example": pack.get("optimizer_example") or "",
    }


def recognize_industry(
    brief: str,
    *,
    tags: list[str] | None = None,
    standards: list[str] | None = None,
    top_k: int = 5,
) -> dict:
    """Return ranked industry packs for a natural-language brief."""
    if not (brief or "").strip():
        raise ValueError("empty_brief")
    scored = [score_pack(brief, p, tags=tags, standards=standards) for p in INDUSTRY_PACKS]
    scored = [s for s in scored if s["score"] > 0]
    scored.sort(key=lambda s: (-s["score"], s["pack_id"]))
    if not scored:
        return {
            "status": "unmatched",
            "brief": brief,
            "top": [],
            "best": None,
            "catalog_size": len(INDUSTRY_PACKS),
        }
    top = scored[: max(1, top_k)]
    return {
        "status": "matched",
        "brief": brief,
        "top": top,
        "best": deepcopy(top[0]),
        "catalog_size": len(INDUSTRY_PACKS),
    }


def recognize_science(brief: str, *, top_k: int = 5) -> dict:
    """Score science/mathematics fields mentioned in the brief."""
    hay = _norm(brief)
    rows = []
    for field in SCIENCE_FIELDS:
        score = 0
        hits = []
        for phrase in field.get("lexicon") or []:
            if _contains_phrase(hay, phrase):
                score += 20
                hits.append(phrase)
        for sub in field.get("subjects") or []:
            if _contains_phrase(hay, sub.replace("_", " ")):
                score += 15
                hits.append(sub)
        if score > 0:
            rows.append(
                {
                    "field_id": field["id"],
                    "score": score,
                    "hits": hits[:10],
                    "subjects": list(field.get("subjects") or []),
                }
            )
    rows.sort(key=lambda r: (-r["score"], r["field_id"]))
    top = rows[: max(1, top_k)] if rows else []
    return {
        "status": "matched" if top else "unmatched",
        "top": top,
        "best": deepcopy(top[0]) if top else None,
    }


def draft_request_from_recognition(
    recognition: dict,
    *,
    customer_id: str = "cust-infvein",
    case_id: str = "case-001",
    brief: str | None = None,
    llm_fields: dict | None = None,
) -> dict:
    """Build an S-wind IndustryRequest skeleton from recognition (+ optional LLM fields)."""
    best = recognition.get("best") or {}
    pack_id = best.get("pack_id")
    pack = pack_by_id(pack_id) if pack_id else None
    llm_fields = llm_fields or {}
    text = brief or recognition.get("brief") or ""
    # Extract simple numeric steam_psig if present
    m = re.search(r"(\d+)\s*psig", text, re.I)
    params = []
    if m:
        params.append(
            {
                "name": "steam_psig",
                "value": m.group(1),
                "unit": "psig",
                "status": "published specification or quote",
                "source": "brief_extract",
            }
        )
    for name, value, unit in llm_fields.get("extra_params") or []:
        params.append(
            {
                "name": name,
                "value": str(value),
                "unit": unit or "",
                "status": "to be validated",
                "source": "llm_analyze",
            }
        )
    return {
        "customer_id": llm_fields.get("customer_id") or customer_id,
        "case_id": llm_fields.get("case_id") or case_id,
        "title": llm_fields.get("title") or (best.get("title") or "Industry screening"),
        "brief": text,
        "prefer_standards": llm_fields.get("prefer_standards") or list((pack or {}).get("standards") or best.get("standards") or []),
        "tags": llm_fields.get("tags") or list((pack or {}).get("tags") or best.get("tags") or []),
        "labels": {
            "recognized_pack": pack_id or "",
            "recognition_score": str(best.get("score") or 0),
            "source": "inf_vein_industry_recognize",
            **(llm_fields.get("labels") or {}),
        },
        "params": params,
        "objective": llm_fields.get("objective")
        or {"name": "annualised_cost", "sense": "minimize", "unit": "CAD/a"},
        "alternatives": int(llm_fields.get("alternatives") or 0),
        "recognized_pack_id": pack_id,
        "pending_scope": list(best.get("pending_scope") or []),
        "science": list(best.get("science") or []),
    }


def refine_with_llm(brief: str, recognition: dict, complete) -> dict:
    """Ask the bound LLM to confirm pack_id among top candidates (strict JSON schema)."""
    from .llm_json import call as llm_call

    top = recognition.get("top") or []
    if not top:
        return {"pack_id": None, "confidence": 0.0, "why": "no_deterministic_candidates"}
    enum_ids = sorted(set(r["pack_id"] for r in top) | set(pack_ids()))
    catalog = [
        {
            "id": r["pack_id"],
            "title": r["title"],
            "score": r["score"],
            "reasons": r["reasons"][:5],
            "standards": r["standards"][:6],
        }
        for r in top
    ]
    return llm_call(
        complete,
        "industry_pack_refine",
        (
            "Confirm the single best industry pack_id for the brief. "
            "Prefer the deterministic top candidate unless clearly wrong. "
            "Do not invent pack ids outside the enum."
        ),
        {"brief": brief, "deterministic_top": catalog},
        {
            "pack_id": {"type": "string", "enum": enum_ids},
            "confidence": {"type": "number"},
            "why": {"type": "string"},
        },
        max_tokens=256,
    )


def analyze_with_llm(brief: str, recognition: dict, science: dict, complete) -> dict:
    """LLM organizes fields for an IndustryRequest after recognition."""
    from .llm_json import call as llm_call

    best = recognition.get("best") or {}
    # No recognized pack: stay unresolved; never substitute a default pack.
    pack_id = best.get("pack_id") or None
    out = llm_call(
        complete,
        "industry_request_analyze",
        (
            "Organize the brief into structured industry-request fields for S-wind. "
            "customer_id and case_id: lowercase slug tokens with hyphens. "
            "prefer_standards and tags must come from the recognized pack. "
            "Extract steam_psig as a string integer when present. "
            "Do not claim PENDING scopes are cleared."
        ),
        {
            "brief": brief,
            "recognized_pack": best,
            "science": science.get("top") or [],
        },
        {
            "customer_id": {"type": "string"},
            "case_id": {"type": "string"},
            "title": {"type": "string"},
            "prefer_standards": {"type": "array", "items": {"type": "string"}},
            "tags": {"type": "array", "items": {"type": "string"}},
            "steam_psig": {"type": "string"},
            "objective_name": {"type": "string"},
            "objective_unit": {"type": "string"},
            "analysis_notes": {"type": "string"},
            "pending_still_open": {"type": "boolean"},
        },
        max_tokens=512,
    )
    # Normalize into llm_fields for draft_request_from_recognition
    slug = lambda s, fb: re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-") or fb
    extra = []
    if out.get("steam_psig") and str(out["steam_psig"]).isdigit():
        extra.append(("steam_psig", out["steam_psig"], "psig"))
    return {
        "llm": out,
        "llm_fields": {
            "customer_id": slug(out.get("customer_id"), "cust-infvein"),
            "case_id": slug(out.get("case_id"), "case-001"),
            "title": out.get("title") or best.get("title"),
            "prefer_standards": out.get("prefer_standards") or best.get("standards"),
            "tags": out.get("tags") or best.get("tags"),
            "objective": {
                "name": "annualised_cost",
                "sense": "minimize",
                "unit": out.get("objective_unit")
                if out.get("objective_unit") in ("CAD/a", "USD/a")
                else "CAD/a",
            },
            "labels": {"llm_notes": (out.get("analysis_notes") or "")[:240], "pack_id": pack_id},
            "extra_params": extra,
            "alternatives": 0,
        },
        "pending_still_open": out.get("pending_still_open") is not False,
    }
