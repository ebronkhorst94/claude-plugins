"""Decide which of Jev's picks to apply to a subagent call. Pure, no I/O."""

from __future__ import annotations

from dataclasses import dataclass, field

from .config import Config
from .jev import Pick
from .policy import EFFORT, MODEL, QUESTIONS


@dataclass(frozen=True)
class Decision:
    changes: dict[str, str] = field(default_factory=dict)
    skipped: dict[str, str] = field(default_factory=dict)


def decide(picks: dict[str, Pick], requested: dict[str, str | None], config: Config) -> Decision:
    if not config.enforce:
        return Decision(skipped={q.field: "shadow mode" for q in QUESTIONS})

    changes, skipped = {}, {}
    for question in QUESTIONS:
        reason = _skip_reason(picks.get(question.field), requested.get(question.field), config)
        if reason:
            skipped[question.field] = reason
        else:
            changes[question.field] = picks[question.field].choice

    # Effort is chosen for Jev's model, so it only applies when that model runs.
    model_pick = picks.get(MODEL.field)
    final_model = changes.get(MODEL.field, requested.get(MODEL.field))
    if EFFORT.field in changes and (model_pick is None or final_model != model_pick.choice):
        del changes[EFFORT.field]
        skipped[EFFORT.field] = "model differs from Jev pick"

    return Decision(changes, skipped)


def _skip_reason(pick: Pick | None, requested: str | None, config: Config) -> str | None:
    if pick is None:
        return "no answer"
    if pick.confidence is None or pick.confidence < config.min_confidence:
        return "low confidence"
    if requested and config.respect_explicit:
        return "orchestrator chose explicitly"
    if requested == pick.choice:
        return "already set"
    return None
