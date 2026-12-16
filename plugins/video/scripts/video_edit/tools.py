"""Finds the command line tools the plugin needs."""

from __future__ import annotations

import shutil

from .errors import VideoError

INSTALL = {
    "ffmpeg": "brew install ffmpeg (Debian/Ubuntu: apt install ffmpeg)",
    "ffprobe": "brew install ffmpeg (Debian/Ubuntu: apt install ffmpeg)",
    "whisper": "brew install openai-whisper (elsewhere: pipx install openai-whisper)",
}


def require_tools() -> None:
    missing = [name for name in INSTALL if not shutil.which(name)]
    if missing:
        raise VideoError("\n".join(f"{name} is not installed. Install it with: {INSTALL[name]}" for name in missing))
