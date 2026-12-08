"""Client for Jev's System One endpoint."""

from __future__ import annotations

import json
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Callable

from .config import Config
from .policy import QUESTIONS, Question

Transport = Callable[[str, dict, dict, float], dict]


class JevError(Exception):
    pass


@dataclass(frozen=True)
class Pick:
    choice: str
    confidence: float | None = None
    probabilities: dict | None = None


@dataclass(frozen=True)
class Answer:
    picks: dict[str, Pick]
    usage: dict | None = None


def build_state(tool_input: dict, config: Config) -> dict:
    state = {
        "subagent_type": tool_input.get("subagent_type", "general-purpose"),
        "description": tool_input.get("description", ""),
    }
    if config.send_prompt:
        prompt = tool_input.get("prompt", "")
        if len(prompt) > config.max_prompt_chars:
            prompt = prompt[: config.max_prompt_chars] + "\n[truncated]"
        state["task"] = prompt
    return state


def parse_answer(data: dict, questions: Sequence[Question] = QUESTIONS) -> Answer:
    answers = data.get("answers") or {}
    picks = {}
    for question in questions:
        raw = answers.get(question.field) or {}
        if raw.get("type") != "refusal" and raw.get("choice") in question.options:
            picks[question.field] = Pick(raw["choice"], raw.get("confidence"), raw.get("probabilities"))
    if not picks:
        raise JevError("no usable answer: " + json.dumps(answers)[:300])
    return Answer(picks, data.get("usage"))


def post_json(url: str, body: dict, headers: dict, timeout: float) -> dict:
    request = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


def ask(tool_input: dict, config: Config, transport: Transport = post_json) -> Answer:
    body = {
        "model": config.jev_model,
        "state": build_state(tool_input, config),
        "questions": {q.field: q.to_jev() for q in QUESTIONS},
    }
    headers = {"Authorization": f"Bearer {config.api_key}", "Content-Type": "application/json"}
    return parse_answer(transport(f"{config.base_url}/v1/systemone", body, headers, config.timeout_s))
