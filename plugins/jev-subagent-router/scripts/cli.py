#!/usr/bin/env python3
"""Entry point for the plugin's hooks and report.

cli.py route              PreToolUse hook, reads the hook payload on stdin
cli.py outcome            PostToolUse hook, reads the hook payload on stdin
cli.py report [LOG_PATH]  print the decision summary
"""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

from jev_router import hooks, log, report
from jev_router.config import Config

HOOKS = {"route": hooks.route, "outcome": hooks.outcome}


def run_hook(name: str, config: Config) -> int:
    """Always exits 0: a broken router must never block a subagent."""
    if config.disabled:
        return 0
    try:
        call = hooks.SubagentCall.parse(sys.stdin.read())
        output = HOOKS[name](call, config) if call else None
        if output:
            print(json.dumps(output))
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    return 0


def run_report(config: Config, path: Path | None) -> int:
    path = path or config.log_path
    if not path.exists():
        print(f"No log at {path}")
        return 1
    print(report.render(log.read(path), config.min_confidence))
    return 0


def main(argv: list[str]) -> int:
    config = Config.from_env()
    command, args = (argv[0], argv[1:]) if argv else ("", [])
    if command in HOOKS:
        return run_hook(command, config)
    if command == "report":
        return run_report(config, Path(args[0]) if args else None)
    print(__doc__, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
