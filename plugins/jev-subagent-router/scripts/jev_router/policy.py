"""The routing policy: what Jev is asked and what each answer means. Tune here."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    field: str
    instructions: str
    criteria: dict[str, str]

    @property
    def options(self) -> tuple[str, ...]:
        return tuple(self.criteria)

    def to_jev(self) -> dict:
        return {"type": "choice", "instructions": self.instructions, "criteria": self.criteria}


MODEL = Question(
    field="model",
    instructions=(
        "This is a task about to be handed to an AI coding subagent. "
        "Pick the cheapest model that will complete it reliably."
    ),
    criteria={
        "haiku": (
            "Mechanical, well-specified work: searching or reading files, listing or "
            "summarising code, simple single-file edits, boilerplate, running commands "
            "and reporting the output."
        ),
        "sonnet": (
            "Ordinary implementation: writing or changing code across a few files, "
            "writing tests, refactors with a clear target, debugging with a clear "
            "reproduction, reviewing a focused diff."
        ),
        "opus": (
            "Hard or open-ended work: architecture or design decisions, debugging with "
            "no clear cause, large cross-cutting refactors, or correctness-critical code "
            "such as payments, ledgers, auth, security or data migrations."
        ),
    },
)

EFFORT = Question(
    field="effort",
    instructions=(
        "Pick the lowest reasoning effort the model chosen in 'model' needs to "
        "complete this task reliably. A cheaper model on a harder task needs more effort."
    ),
    criteria={
        "low": "Straightforward for the chosen model: little planning, one obvious approach.",
        "medium": "Routine for the chosen model: a few steps or files, light reasoning.",
        "high": "Demanding for the chosen model: multi-step reasoning, unclear cause, or several interacting files.",
        "xhigh": (
            "At the limit of the chosen model: deep investigation, subtle correctness, or high cost of a wrong answer."
        ),
    },
)

QUESTIONS = (MODEL, EFFORT)
