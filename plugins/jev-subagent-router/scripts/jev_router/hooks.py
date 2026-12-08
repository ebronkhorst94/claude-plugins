"""PreToolUse and PostToolUse handlers for subagent launches."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from typing import Any, Callable

from . import jev, log
from .config import Config
from .decision import decide
from .policy import QUESTIONS

SUBAGENT_TOOLS = frozenset({"Agent", "Task"})
FAILURE_MARKERS = ("error:", "failed to", "unable to", "i could not")

Ask = Callable[[dict, Config], jev.Answer]


@dataclass(frozen=True)
class SubagentCall:
    id: str
    session_id: str | None
    tool_input: dict
    tool_response: Any = None

    @classmethod
    def parse(cls, raw: str) -> SubagentCall | None:
        """None for anything that is not a subagent launch."""
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if not isinstance(payload, dict) or payload.get("tool_name") not in SUBAGENT_TOOLS:
            return None
        tool_input = payload.get("tool_input") or {}
        return cls(
            id=payload.get("tool_use_id") or _fallback_id(payload.get("session_id"), tool_input),
            session_id=payload.get("session_id"),
            tool_input=tool_input,
            tool_response=payload.get("tool_response"),
        )


def route(call: SubagentCall, config: Config, ask: Ask = jev.ask) -> dict | None:
    """Returns the hook output that rewrites the call, or None to leave it untouched."""
    requested = {q.field: call.tool_input.get(q.field) for q in QUESTIONS}
    record = {
        "event": "route",
        "call": call.id,
        "session": call.session_id,
        "mode": config.mode,
        "subagent_type": call.tool_input.get("subagent_type"),
        "description": call.tool_input.get("description"),
        "prompt_chars": len(call.tool_input.get("prompt", "")),
        **{f"requested_{f}": value for f, value in requested.items()},
    }

    if not config.api_key:
        log.append(config.log_path, {**record, "error": "TYPESAFE_API_KEY not set"})
        return None

    started = time.monotonic()
    try:
        answer = ask(call.tool_input, config)
    except Exception as e:  # noqa: BLE001 - any Jev failure leaves the call untouched
        log.append(config.log_path, {**record, "error": f"{type(e).__name__}: {e}", "latency_ms": _ms_since(started)})
        return None

    decision = decide(answer.picks, requested, config)
    final = {**requested, **decision.changes}
    log.append(
        config.log_path,
        {
            **record,
            "latency_ms": _ms_since(started),
            "usage": answer.usage,
            **_pick_fields(answer.picks),
            "applied": bool(decision.changes),
            **{f"final_{f}": value for f, value in final.items()},
            "skipped": decision.skipped,
        },
    )
    if not decision.changes:
        return None
    # updatedInput replaces the whole input, so every original field is carried over.
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "updatedInput": {**call.tool_input, **decision.changes},
        }
    }


def outcome(call: SubagentCall, config: Config) -> None:
    response = call.tool_response
    text = response if isinstance(response, str) else json.dumps(response or "")
    log.append(
        config.log_path,
        {
            "event": "outcome",
            "call": call.id,
            "session": call.session_id,
            "result_chars": len(text),
            "looks_failed": any(marker in text[:2000].lower() for marker in FAILURE_MARKERS),
        },
    )


def _pick_fields(picks: dict[str, jev.Pick]) -> dict:
    fields = {}
    for name, pick in picks.items():
        fields[f"pick_{name}"] = pick.choice
        fields[f"pick_{name}_confidence"] = pick.confidence
        fields[f"pick_{name}_probabilities"] = pick.probabilities
    return fields


def _fallback_id(session_id: str | None, tool_input: dict) -> str:
    raw = json.dumps([session_id, tool_input.get("description"), tool_input.get("prompt")])
    return "h_" + hashlib.sha256(raw.encode()).hexdigest()[:16]


def _ms_since(started: float) -> int:
    return int((time.monotonic() - started) * 1000)
