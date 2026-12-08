"""Append-only JSONL decision log."""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from pathlib import Path


def append(path: Path, record: dict) -> None:
    """Never raises: a logging failure must not affect the session."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.time(), **record}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def read(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue
