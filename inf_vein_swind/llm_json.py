"""Structured JSON completion for the SDK, always via the host Fate semantic call.

complete may be:
  - valhalla_server.model_binding.complete
  - any callable(messages, response_format=..., temperature=0, max_tokens=..., retries=0)
    returning an object with .text or a plain string / dict

The call goes through valhalla_server.fate_semantics.call. If that host module
is unavailable, or the Fate call fails, the error is raised; there is no direct
model call outside the host Fate semantic path.
"""
from __future__ import annotations

import importlib

from .fate_adapter import FateUnavailableError, host


def call(complete, name: str, system: str, data: dict, properties: dict, *, max_tokens: int = 512) -> dict:
    """Run a structured semantic call through the host Fate semantic layer."""
    host()  # raises FateUnavailableError when no host Fate runtime can be loaded
    try:
        fate_semantics = importlib.import_module("valhalla_server.fate_semantics")
    except ImportError as exc:
        raise FateUnavailableError(
            f"host valhalla_server.fate_semantics unavailable for {name!r}: {exc!r}"
        ) from exc
    fn = getattr(fate_semantics, "call", None)
    if not callable(fn):
        raise FateUnavailableError(f"host valhalla_server.fate_semantics has no call() for {name!r}")
    return fn(complete, name, system, data, properties, max_tokens=max_tokens)
