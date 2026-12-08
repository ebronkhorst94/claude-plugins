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


# Areas where a shallow or wrong answer is costly. Always opus, at least high effort.
HIGH_STAKES = (
    "security reviews, audits or threat modelling, including infrastructure-as-code "
    "(IAM, bucket and resource policies, network exposure, encryption)",
    "authentication, authorisation, secrets and credential handling",
    "compliance, regulatory or policy work (SOC 2, ISO 27001, GDPR, HIPAA, PCI DSS), "
    "including drafting, reviewing or checking against a policy",
    "payments, ledgers and financial calculations",
    "personal data, data retention or deletion, and data migrations",
    "incident response and changes to production infrastructure",
)

GUARDRAIL = (
    "Guardrail: a task is high-stakes if it involves any of: "
    + "; ".join(HIGH_STAKES)
    + ". This applies even when the task looks like simply reading, listing or reviewing files. "
    "If a task touches one of these areas and you are unsure, treat it as high-stakes. "
    "A task that touches none of them is not high-stakes."
)

MODEL = Question(
    field="model",
    instructions=(
        "This is a task about to be handed to an AI coding subagent. "
        "Pick the cheapest model that will complete it reliably. "
        f"{GUARDRAIL} High-stakes tasks must use opus."
    ),
    criteria={
        "haiku": (
            "Mechanical, well-specified work with no judgement calls: searching or reading files, "
            "listing or summarising code, simple single-file edits, boilerplate, running commands "
            "and reporting the output. Never high-stakes work, reviews or audits."
        ),
        "sonnet": (
            "Ordinary implementation and non-sensitive review: writing or changing code across a "
            "few files, writing tests, refactors with a clear target, debugging with a clear "
            "reproduction, reviewing a focused diff. Never high-stakes work."
        ),
        "opus": (
            "Any high-stakes task, as defined in the guardrail. Also hard or open-ended work: "
            "architecture or design decisions, debugging with no clear cause, large cross-cutting "
            "refactors."
        ),
    },
)

EFFORT = Question(
    field="effort",
    instructions=(
        "Pick the lowest reasoning effort the model chosen in 'model' needs to "
        "complete this task reliably. A cheaper model on a harder task needs more effort. "
        f"{GUARDRAIL} High-stakes tasks need at least high effort."
    ),
    criteria={
        "low": "Straightforward for the chosen model: little planning, one obvious approach. Never high-stakes.",
        "medium": "Routine for the chosen model: a few steps or files, light reasoning. Never high-stakes.",
        "high": (
            "Demanding or high-stakes: multi-step reasoning, unclear cause, several interacting "
            "files, or any high-stakes task with a contained scope."
        ),
        "xhigh": (
            "At the limit of the chosen model: deep investigation, subtle correctness, or "
            "high-stakes work with broad scope or a high cost of a wrong answer."
        ),
    },
)

QUESTIONS = (MODEL, EFFORT)
