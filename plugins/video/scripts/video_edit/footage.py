"""Reads footage with ffmpeg. Never writes to it."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .errors import VideoError

SAMPLE_RATE = 16000


@dataclass(frozen=True)
class Footage:
    path: Path
    duration: float
    audio_tracks: int


def working_folder(path: Path) -> Path:
    return path.with_name(f"{path.stem}-edit")


def probe(path: Path) -> Footage:
    command = ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json"]
    result = subprocess.run([*command, str(path)], capture_output=True, text=True)
    if result.returncode:
        raise VideoError(f"{path.name} could not be read as video or audio: {result.stderr.strip()}")
    info = json.loads(result.stdout)
    tracks = sum(stream.get("codec_type") == "audio" for stream in info.get("streams", []))
    if not tracks:
        raise VideoError(f"{path.name} has no audio track, so there is nothing to transcribe")
    return Footage(path, float(info["format"].get("duration", 0)), tracks)


def extract_audio(footage: Footage, track: int, target: Path) -> None:
    """Save one audio track, counting from 1, as the mono WAV that Whisper expects."""
    if not 1 <= track <= footage.audio_tracks:
        raise VideoError(f"{footage.path.name} has {footage.audio_tracks} audio track(s), so there is no track {track}")
    command = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(footage.path), "-map", f"0:a:{track - 1}"]
    # first_pts=0 pads audio that starts after the picture; without it every time is early by that gap
    command += ["-af", "aresample=async=1:first_pts=0", "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le"]
    result = subprocess.run([*command, str(target)], capture_output=True, text=True)
    if result.returncode:
        raise VideoError(f"Audio could not be extracted: {result.stderr.strip()}")
