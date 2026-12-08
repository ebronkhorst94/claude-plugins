"""Summarise the decision log: picks, agreement, confidence, latency and outcomes."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable

from .policy import QUESTIONS

INHERIT = "inherit"


def render(records: Iterable[dict], min_confidence: float) -> str:
    routes, outcomes = [], {}
    for record in records:
        if record.get("event") == "route":
            routes.append(record)
        elif record.get("event") == "outcome":
            outcomes[record["call"]] = record

    answered = [r for r in routes if any(f"pick_{q.field}" in r for q in QUESTIONS)]
    lines = _overview(routes, answered)
    if answered:
        for question in QUESTIONS:
            lines += _field_section(answered, question.field, min_confidence)
        lines += _combinations(answered)
        lines += _applied(answered, outcomes)
    return "\n".join(lines)


def _overview(routes: list[dict], answered: list[dict]) -> list[str]:
    errors = Counter(r["error"].split(":")[0] for r in routes if "error" in r)
    lines = [
        f"Subagent calls seen:   {len(routes)}",
        f"Jev answered:          {len(answered)}   errors: {sum(errors.values())}",
    ]
    lines += [f"  {message}: {count}" for message, count in errors.most_common(3)]
    return lines


def _field_section(answered: list[dict], field: str, min_confidence: float) -> list[str]:
    rows = [r for r in answered if f"pick_{field}" in r]
    if not rows:
        return []
    pick, requested = f"pick_{field}", f"requested_{field}"
    explicit = [r for r in rows if r.get(requested)]
    agreed = sum(r[pick] == r[requested] for r in explicit)
    lines = [
        "",
        f"== {field} ==",
        "Jev picks:             " + _counts(Counter(r[pick] for r in rows), len(rows)),
        "Actually asked:        " + _counts(Counter(r.get(requested) or INHERIT for r in rows)),
        f"Agreement where orchestrator chose explicitly: {agreed}/{len(explicit)} ({_pct(agreed, len(explicit))})",
    ]
    confidence = [r[f"{pick}_confidence"] for r in rows if r.get(f"{pick}_confidence") is not None]
    if confidence:
        low = sum(c < min_confidence for c in confidence)
        lines.append(
            f"Confidence p50 {_quantile(confidence, 0.5):.2f}  p10 {_quantile(confidence, 0.1):.2f}  "
            f"below threshold ({min_confidence}): {low} ({_pct(low, len(confidence))})"
        )
    return lines


def _combinations(answered: list[dict]) -> list[str]:
    lines = ["", "Jev picks combined:    " + _counts(Counter(_combo(r, "pick", "?") for r in answered))]
    latency = [r["latency_ms"] for r in answered if r.get("latency_ms") is not None]
    if latency:
        lines.append(f"Latency ms p50 {_quantile(latency, 0.5)}  p95 {_quantile(latency, 0.95)}")
    return lines


def _applied(answered: list[dict], outcomes: dict[str, dict]) -> list[str]:
    applied = [r for r in answered if r.get("applied")]
    if not applied:
        return []
    by_combo = defaultdict(list)
    for record in applied:
        by_combo[_combo(record, "final", INHERIT)].append(record)
    lines = ["", f"Overrides applied: {len(applied)}   outcomes that look failed: {_failed(applied, outcomes)}"]
    lines += [
        f"  {combo:<16} {len(rows)} runs, {_pct(_failed(rows, outcomes), len(rows))} look failed"
        for combo, rows in sorted(by_combo.items())
    ]
    return lines


def _failed(rows: list[dict], outcomes: dict[str, dict]) -> int:
    return sum(outcomes.get(r["call"], {}).get("looks_failed", False) for r in rows)


def _combo(record: dict, prefix: str, missing: str) -> str:
    return "/".join(record.get(f"{prefix}_{q.field}") or missing for q in QUESTIONS)


def _counts(counter: Counter, total: int | None = None) -> str:
    return ", ".join(f"{key} {n} ({_pct(n, total)})" if total else f"{key} {n}" for key, n in counter.most_common())


def _pct(n: int, d: int) -> str:
    return f"{100 * n / d:.0f}%" if d else "-"


def _quantile(values: list, q: float):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))]
