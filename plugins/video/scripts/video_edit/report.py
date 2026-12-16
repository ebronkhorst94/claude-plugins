"""The summary printed after transcribing, which Claude relays to the user."""

from __future__ import annotations

from pathlib import Path

from .transcript import Transcript, clock, json_path, text_path

MOST_UNSURE_WORDS = 20


def render(transcript: Transcript, folder: Path, track: int) -> str:
    footage, unsure, dropped = transcript.footage, transcript.unsure_words, transcript.dropped
    report = [
        f"Transcript: {text_path(folder)}",
        f"Word times: {json_path(folder)}",
        f"{len(transcript.words)} words in {clock(footage.duration)}, language {transcript.language}",
    ]
    if footage.audio_tracks > 1:
        report.append(f"Used audio track {track} of {footage.audio_tracks}")
    if unsure:
        listed = ", ".join(f"{word.text.strip()} ({clock(word.start)})" for word in unsure[:MOST_UNSURE_WORDS])
        more = len(unsure) - MOST_UNSURE_WORDS
        report.append(f"Unsure of: {listed}" + (f" and {more} more" if more > 0 else ""))
    if dropped:
        report.append(f"Left out {len(dropped)} lines Whisper made up over silence")
    return "\n".join(report)
