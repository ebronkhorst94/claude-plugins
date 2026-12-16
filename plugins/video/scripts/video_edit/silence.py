"""Measures loudness and spots text that Whisper invented over silence."""

from __future__ import annotations

import math
import wave
from array import array
from pathlib import Path

from .transcript import Line

WINDOW = 0.05
NO_SOUND_DB = -120.0
SILENCE_FLOOR_DB = -50
SILENCE_BELOW_SPEECH_DB = 25


def read_levels(audio: Path) -> list[float]:
    """Loudness in dBFS of each WINDOW seconds of a mono 16-bit WAV."""
    with wave.open(str(audio), "rb") as source:
        window = int(source.getframerate() * WINDOW)
        chunks = iter(lambda: source.readframes(window), b"")
        return [_loudness(array("h", chunk)) for chunk in chunks]


def split_silent(lines: list[Line], levels: list[float]) -> tuple[list[Line], list[Line]]:
    """Lines that were really spoken, and lines where the footage is silent throughout."""
    threshold = _silence_threshold(levels)
    spoken, silent = [], []
    for line in lines:
        if line.words:
            (spoken if _peak(line, levels) > threshold else silent).append(line)
    return spoken, silent


def _loudness(samples: array) -> float:
    sampled = samples[::4]
    power = sum(sample * sample for sample in sampled) / len(sampled)
    return 10 * math.log10(power / 32768**2) if power else NO_SOUND_DB


def _silence_threshold(levels: list[float]) -> float:
    speech = sorted(levels)[int(len(levels) * 0.95)] if levels else 0
    return max(speech - SILENCE_BELOW_SPEECH_DB, SILENCE_FLOOR_DB)


def _peak(line: Line, levels: list[float]) -> float:
    first = int(line.start / WINDOW)
    last = max(first + 1, math.ceil(line.end / WINDOW))
    return max(levels[first:last], default=NO_SOUND_DB)
