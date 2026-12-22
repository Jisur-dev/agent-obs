"""Pure extractors: map LangChain request objects to tracing fields.

Kept free of side effects so they can be unit-tested without spinning up
an agent or a Tracer.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def _stable_json(obj: Any) -> str:
    """Deterministic JSON serialization (sorted keys, no whitespace noise)."""
    return json.dumps(obj, sort_keys=True, default=str, separators=(",", ":"))




def extract_prompt(request: Any) -> list[dict[str, Any]]:
    """Extract the complete prompt sent to the LLM."""

    extracted = []

    # 1. Extract system message
    system_message = getattr(request, "system_message", None)

    if system_message:
        extracted.append({
            "role": "system",
            "content": getattr(
                system_message, "content", system_message
            ),
        })

    # 2. Extract conversation messages
    messages = getattr(request, "messages", None) or []

    for message in messages:
        extracted.append({
            "role": getattr(
                message, "type",
                getattr(message, "role", "unknown")
            ),
            "content": getattr(message, "content", str(message)),
        })

    return extracted



def extract_prompt_hash(request: Any) -> str:
    """Hash the normalized 'prompt artifact' for an LLM request.

    Includes messages, tool schemas, and model settings — everything that
    influences the output. Stable across runs with identical inputs.
    """
    messages = getattr(request, "messages", None) or []
    tools = getattr(request, "tools", None) or []

    payload = {
        "messages": extract_prompt(request),
        "tools": sorted(
            getattr(t, "name", str(t))
            for t in (getattr(request, "tools", None) or [])
        ),
         "model": _model_name(request),
    }   

    return hashlib.sha256(_stable_json(payload).encode("utf-8")).hexdigest()


def _model_name(request: Any) -> str | None:
    model = getattr(request, "model", None)
    if model is None:
        return None
    if isinstance(model, str):
        return model
    for attr in ("model_name", "model", "name"):
        name = getattr(model, attr, None)
        if isinstance(name, str):
            return name
    return str(model)


def extract_model_config(request: Any) -> dict[str, Any]:
    """Best-effort extraction of model settings that LangChain exposes."""
    model = getattr(request, "model", None)
    cfg: dict[str, Any] = {"model": _model_name(request)}

    for src in (request, model):
        if src is None:
            continue
        for key in ("temperature", "seed"):
            if key not in cfg and hasattr(src, key):
                val = getattr(src, key)
                if val is not None:
                    cfg[key] = val

    # Check for model_kwargs on BOTH the request and the model object
    for src in (request, model):
        if src is None:
            continue
        model_kwargs = getattr(src, "model_kwargs", None)
        if isinstance(model_kwargs, dict):
            for key in ("temperature", "seed"):
                if key not in cfg and key in model_kwargs:
                    cfg[key] = model_kwargs[key]

    return cfg


def extract_tool_data(request: Any) -> dict[str, Any]:
    """Pull tool name and arguments from a tool-call request."""
    tool_call = getattr(request, "tool_call", None) or {}
    return {
        "tool_name": tool_call.get("name"),
        "tool_parameters": tool_call.get("args", {}),
    }


def extract_agent_input(state: Any) -> Any:
    """Extract initial user input from agent state for the AGENT node."""
    messages = getattr(state, "messages", None)
    if messages is None and isinstance(state, dict):
        messages = state.get("messages")
    if not messages:
        return None
    last = messages[-1]
    return {
        "role": getattr(last, "type", getattr(last, "role", None)),
        "content": getattr(last, "content", str(last)),
    }


def extract_agent_output(state: Any) -> Any:
    """Extract final messages from agent state for the AGENT node."""
    messages = getattr(state, "messages", None)
    if messages is None and isinstance(state, dict):
        messages = state.get("messages")
    if not messages:
        return None
    return [
        {
            "role": getattr(m, "type", getattr(m, "role", None)),
            "content": getattr(m, "content", str(m)),
        }
        for m in messages
    ]