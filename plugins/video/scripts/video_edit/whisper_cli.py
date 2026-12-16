"""Runs the installed Whisper and reads what it heard."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .errors import VideoError
from .transcript import Line, Word

GPU_RUNNER = Path(__file__).with_name("whisper_gpu.py")
MODEL_FILES = {"turbo": "large-v3-turbo", "large": "large-v3"}


@dataclass(frozen=True)
class Options:
    model: str = "turbo"
    language: str | None = None
    names: str | None = None


def needs_download(model: str) -> bool:
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "whisper"
    return not (cache / f"{MODEL_FILES.get(model, model)}.pt").exists()


def transcribe(audio: Path, options: Options) -> tuple[str, list[Line]]:
    """The detected language and Whisper's own lines. Writes its output beside the audio."""
    output = audio.with_suffix(".json")
    for attempt, command in enumerate(_commands()):
        if attempt:
            print("The faster run failed. Trying again on the CPU, which is much slower.", file=sys.stderr, flush=True)
        result = subprocess.run([*command, *_arguments(audio, options)], capture_output=True, text=True)
        # whisper exits 0 when it skips a file it could not transcribe
        if output.exists():
            raw = json.loads(output.read_text(encoding="utf-8"))
            return raw["language"], [_line(segment) for segment in raw["segments"]]
    last_lines = re.split(r"[\r\n]+", result.stderr.strip())[-6:]
    raise VideoError("\n".join(["Whisper failed:", *last_lines]))


def interpreter_of(launcher: Path) -> str | None:
    """The Python that Whisper is installed in, or None if its launcher doesn't name one."""
    with open(launcher, "rb") as file:
        first_line = file.readline().decode(errors="replace").strip()
    python = first_line[2:].strip()
    if first_line.startswith("#!") and Path(python).name.startswith("python") and os.access(python, os.X_OK):
        return python
    return None


def _commands() -> list[list[str]]:
    """Ways to start Whisper, fastest first."""
    whisper = shutil.which("whisper")
    python = interpreter_of(Path(whisper))
    return [[python, "-I", str(GPU_RUNNER)], [whisper]] if python else [[whisper]]


def _arguments(audio: Path, options: Options) -> list[str]:
    arguments = [str(audio), "--model", options.model, "--output_dir", str(audio.parent), "--output_format", "json"]
    arguments += ["--word_timestamps", "True", "--verbose", "False"]
    # stops one bad guess from feeding the next, which turns a silence into paragraphs of nonsense
    arguments += ["--condition_on_previous_text", "False"]
    if options.language:
        arguments += ["--language", options.language]
    if options.names:
        # whisper copies the prompt's style: no full stop here means none in the transcript
        arguments += ["--initial_prompt", f"{options.names.rstrip(' .')}.", "--carry_initial_prompt", "True"]
    return arguments


def _line(segment: dict) -> Line:
    words = [Word(word["word"], word["start"], word["end"], word["probability"]) for word in segment.get("words", [])]
    return Line(segment["text"].strip(), segment["start"], segment["end"], words)
