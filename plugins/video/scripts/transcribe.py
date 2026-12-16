#!/usr/bin/env python3
"""Transcribe footage locally with Whisper, with a time for every word.

Writes <name>-edit/transcript.json and transcript.txt beside the footage.
All times are seconds in the original footage.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from video_edit import report, whisper_cli
from video_edit.errors import VideoError
from video_edit.footage import Footage, extract_audio, probe, working_folder
from video_edit.sentences import to_sentences
from video_edit.silence import read_levels, split_silent
from video_edit.tools import require_tools
from video_edit.transcript import Transcript, clock, json_path


def run(args: argparse.Namespace) -> None:
    path = args.footage.expanduser().resolve()
    folder = working_folder(path)
    check_ready(path, json_path(folder), args.force)

    footage = probe(path)
    options = whisper_cli.Options(args.model, args.language, args.names)
    announce(footage, options)
    transcript = transcribe(footage, args.audio_track, options)
    transcript.save(folder)
    print(report.render(transcript, folder, args.audio_track))


def check_ready(path: Path, target: Path, force: bool) -> None:
    if not path.is_file():
        raise VideoError(f"No file at {path}")
    require_tools()
    if target.exists() and not force:
        raise VideoError(f"{target} already exists. Use it, or pass --force to replace it")


def announce(footage: Footage, options: whisper_cli.Options) -> None:
    model = options.model
    print(f"Transcribing {clock(footage.duration)} of audio with the {model} model", file=sys.stderr, flush=True)
    if whisper_cli.needs_download(model):
        print(f"First use of {model}: downloading the model, which can take a while", file=sys.stderr, flush=True)


def transcribe(footage: Footage, track: int, options: whisper_cli.Options) -> Transcript:
    with tempfile.TemporaryDirectory() as temp:
        audio = Path(temp) / "audio.wav"
        extract_audio(footage, track, audio)
        language, lines = whisper_cli.transcribe(audio, options)
        spoken, invented = split_silent(lines, read_levels(audio))
    if not spoken:
        raise VideoError(f"No speech found in {footage.path.name}")
    return Transcript(footage, options.model, language, to_sentences(spoken), invented)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("footage", type=Path)
    parser.add_argument("--model", default="turbo", help="any Whisper model name (default: turbo)")
    parser.add_argument("--language", help="language code such as en; detected when left out")
    parser.add_argument("--names", help="names and jargon to spell correctly, separated by commas")
    parser.add_argument("--audio-track", type=int, default=1, help="which audio track to use, counting from 1")
    parser.add_argument("--force", action="store_true", help="replace an existing transcript")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    try:
        run(parse_args(argv))
    except VideoError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
