"""Structured JSON completion for the SDK (host-agnostic).

``complete`` may be:
  - ``valhalla_server.model_binding.complete``
  - any callable(messages, response_format=..., temperature=0, max_tokens=..., retries=0)
    returning an object with ``.text`` or a plain string / dict
"""
from __future__ import annotations

import json
import re
from typing import Any


def _extract_json_object(text: str) -> dict:
    text = (text or "").strip()
    if not text:
        raise ValueError("empty_llm_response")
    try:
        value = json.loads(text)
        if isinstance(value, dict):
            return value
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("invalid_semantic_signal")
    value = json.loads(m.group(0))
    if not isinstance(value, dict):
        raise ValueError("invalid_semantic_signal")
    return value


def call(complete, name: str, system: str, data: dict, properties: dict, *, max_tokens: int = 512) -> dict:
    """Prefer host fate_semantics when available; else direct schema-prompt call."""
    try:
        from valhalla_server import fate_semantics

        return fate_semantics.call(complete, name, system, data, properties, max_tokens=max_tokens)
    except Exception:
        pass

    schema = {
        "type": "json_schema",
        "json_schema": {
            "name": name,
            "strict": True,
            "schema": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False,
            },
        },
    }
    messages = [
        {"role": "system", "content": system + "\nReturn ONLY a JSON object with exactly these keys: " + ", ".join(properties)},
        {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
    ]
    reply = complete(messages, response_format=schema, temperature=0, max_tokens=max_tokens, retries=0)
    if isinstance(reply, dict):
        text = reply.get("text") or json.dumps(reply)
    elif hasattr(reply, "text"):
        text = reply.text
    else:
        text = str(reply)
    value = _extract_json_object(text)
    if set(value) != set(properties):
        # tolerate supersets by filtering
        missing = set(properties) - set(value)
        if missing:
            raise ValueError("invalid_semantic_signal:" + ",".join(sorted(missing)))
        value = {k: value[k] for k in properties}
    return value
