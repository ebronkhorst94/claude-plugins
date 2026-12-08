"""Settings read from environment variables. Invalid values fall back to defaults."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, TypeVar

T = TypeVar("T")

DEFAULT_LOG_PATH = Path.home() / ".claude" / "jev-router" / "log.jsonl"


@dataclass(frozen=True)
class Config:
    mode: str = "shadow"
    api_key: str | None = None
    base_url: str = "https://api.typesafe.ai"
    jev_model: str = "jev-latest"
    min_confidence: float = 0.6
    respect_explicit: bool = True
    send_prompt: bool = True
    max_prompt_chars: int = 6000
    timeout_s: float = 4.0
    log_path: Path = DEFAULT_LOG_PATH
    disabled: bool = False

    @property
    def enforce(self) -> bool:
        return self.mode == "enforce"

    @classmethod
    def from_env(cls, environ: Mapping[str, str] = os.environ) -> Config:
        def read(name: str, default: T, parse: Callable[[str], T]) -> T:
            raw = environ.get(name, "").strip()
            if not raw:
                return default
            try:
                return parse(raw)
            except ValueError:
                return default

        d = cls()
        return cls(
            mode=read("JEV_ROUTER_MODE", d.mode, str),
            api_key=read("TYPESAFE_API_KEY", d.api_key, str),
            base_url=read("TYPESAFE_BASE_URL", d.base_url, str).rstrip("/"),
            jev_model=read("JEV_MODEL", d.jev_model, str),
            min_confidence=read("JEV_MIN_CONFIDENCE", d.min_confidence, float),
            respect_explicit=read("JEV_RESPECT_EXPLICIT", d.respect_explicit, _flag),
            send_prompt=read("JEV_SEND_PROMPT", d.send_prompt, _flag),
            max_prompt_chars=read("JEV_MAX_PROMPT_CHARS", d.max_prompt_chars, int),
            timeout_s=read("JEV_TIMEOUT_S", d.timeout_s, float),
            log_path=read("JEV_ROUTER_LOG", d.log_path, _path),
            disabled=read("JEV_ROUTER_DISABLE", d.disabled, _flag),
        )


def _flag(raw: str) -> bool:
    return raw == "1"


def _path(raw: str) -> Path:
    return Path(raw).expanduser()
