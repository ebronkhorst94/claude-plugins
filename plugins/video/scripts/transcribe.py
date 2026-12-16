#!/usr/bin/env python3
"""Transcribe footage locally with Whisper, with a time for every word.

Writes <name>-edit/transcript.json and transcript.txt beside the footage.
All times are seconds in the original footage.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from array import array
from pathlib import Path

SAMPLE_RATE = 16000
WINDOW = 0.05
SILENCE_FLOOR_DB = -50
SILENCE_BELOW_SPEECH_DB = 25
UNSURE_BELOW = 0.5
LONG_PAUSE = 1.0
LONG_LINE = 15.0
SENTENCE_END = re.compile(r"""[.?!…。？！؟]["'”’)\]]*$""")
TITLES = {"mr.", "mrs.", "ms.", "dr.", "prof.", "st.", "vs."}
INSTALL = {
    "ffmpeg": "brew install ffmpeg (Debian/Ubuntu: apt install ffmpeg)",
    "ffprobe": "brew install ffmpeg (Debian/Ubuntu: apt install ffmpeg)",
    "whisper": "brew install openai-whisper (elsewhere: pipx install openai-whisper)",
}


class TranscribeError(Exception):
    pass


def find_tools() -> str:
    missing = [name for name in INSTALL if not shutil.which(name)]
    if missing:
        raise TranscribeError(
            "\n".join(f"{name} is not installed. Install it with: {INSTALL[name]}" for name in missing)
        )
    return shutil.which("whisper")


def needs_download(model: str) -> bool:
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "whisper"
    file = {"turbo": "large-v3-turbo", "large": "large-v3"}.get(model, model)
    return not (cache / f"{file}.pt").exists()


def working_folder(footage: Path) -> Path:
    return footage.with_name(f"{footage.stem}-edit")


def probe(footage: Path) -> tuple[float, int]:
    """Duration in seconds and number of audio tracks."""
    command = ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json"]
    result = subprocess.run([*command, str(footage)], capture_output=True, text=True)
    if result.returncode:
        raise TranscribeError(f"{footage.name} could not be read as video or audio: {result.stderr.strip()}")
    info = json.loads(result.stdout)
    tracks = sum(stream.get("codec_type") == "audio" for stream in info.get("streams", []))
    if not tracks:
        raise TranscribeError(f"{footage.name} has no audio track, so there is nothing to transcribe")
    return float(info["format"].get("duration", 0)), tracks


def extract_audio(footage: Path, track: int, target: Path) -> None:
    # first_pts=0 pads audio that starts after the picture; without it every time is early by that gap
    command = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(footage), "-map", f"0:a:{track}"]
    command += ["-af", "aresample=async=1:first_pts=0", "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le"]
    result = subprocess.run([*command, str(target)], capture_output=True, text=True)
    if result.returncode:
        raise TranscribeError(f"Audio could not be extracted: {result.stderr.strip()}")


def read_levels(audio: Path) -> list[float]:
    """Loudness in dBFS of each WINDOW of the audio."""
    levels = []
    with wave.open(str(audio), "rb") as source:
        while chunk := source.readframes(int(SAMPLE_RATE * WINDOW)):
            samples = array("h", chunk)[::4]
            power = sum(sample * sample for sample in samples) / len(samples)
            levels.append(10 * math.log10(power / 32768**2) if power else -120.0)
    return levels


def split_silent(segments: list[dict], levels: list[float]) -> tuple[list[dict], list[dict]]:
    """Separate real speech from text Whisper invented over silence."""
    speech = sorted(levels)[int(len(levels) * 0.95)] if levels else 0
    threshold = max(speech - SILENCE_BELOW_SPEECH_DB, SILENCE_FLOOR_DB)
    kept, dropped = [], []
    for segment in segments:
        if not segment.get("words"):
            continue
        first = int(segment["start"] / WINDOW)
        window = levels[first : max(first + 1, math.ceil(segment["end"] / WINDOW))]
        (kept if max(window, default=-120.0) > threshold else dropped).append(segment)
    return kept, dropped


def ends_sentence(word: dict, following: dict, new_line: bool) -> bool:
    text, after = word["word"].strip(), following["word"].strip()
    if following["start"] - word["end"] >= LONG_PAUSE:
        return True
    if not SENTENCE_END.search(text) or text.lower() in TITLES:
        return False
    return new_line or not after[:1].islower()


def to_sentences(segments: list[dict]) -> list[dict]:
    """Regroup words into one sentence per line. Whisper's own lines break anywhere."""
    words = [word for segment in segments for word in segment["words"]]
    line_starts = {id(segment["words"][0]) for segment in segments}
    sentences, current = [], []
    for number, word in enumerate(words):
        current.append(word)
        following = words[number + 1] if number + 1 < len(words) else None
        if not following or ends_sentence(word, following, id(following) in line_starts):
            sentences.append(current)
            current = []

    lines = []
    for sentence in sentences:
        too_long = sentence[-1]["end"] - sentence[0]["start"] > LONG_LINE
        for number, word in enumerate(sentence):
            if number == 0 or (too_long and id(word) in line_starts):
                lines.append([])
            lines[-1].append(word)
    return [
        {
            "start": line[0]["start"],
            "end": line[-1]["end"],
            "text": "".join(word["word"] for word in line),
            "words": line,
        }
        for line in lines
    ]


def interpreter_of(launcher: Path) -> str | None:
    with open(launcher, "rb") as file:
        first_line = file.readline().decode(errors="replace").strip()
    python = first_line[2:].strip()
    if first_line.startswith("#!") and Path(python).name.startswith("python") and os.access(python, os.X_OK):
        return python
    return None


def run_whisper(whisper: str, audio: Path, folder: Path, model: str, language: str | None, names: str | None) -> dict:
    arguments = [str(audio), "--model", model, "--output_dir", str(folder), "--output_format", "json"]
    arguments += ["--word_timestamps", "True", "--verbose", "False"]
    # stops one bad guess from feeding the next, which turns a silence into paragraphs of nonsense
    arguments += ["--condition_on_previous_text", "False"]
    if language:
        arguments += ["--language", language]
    if names:
        # whisper copies the prompt's style: no full stop here means none in the transcript
        arguments += ["--initial_prompt", f"{names.rstrip(' .')}.", "--carry_initial_prompt", "True"]

    commands = [[whisper]]
    python = interpreter_of(Path(whisper))
    if python:
        commands.insert(0, [python, "-I", str(Path(__file__).with_name("whisper_gpu.py"))])
    output = folder / f"{audio.stem}.json"
    for number, command in enumerate(commands):
        if number:
            print("The faster run failed. Trying again on the CPU, which is much slower.", file=sys.stderr, flush=True)
        result = subprocess.run([*command, *arguments], capture_output=True, text=True)
        # whisper exits 0 when it skips a file it could not transcribe
        if output.exists():
            return json.loads(output.read_text(encoding="utf-8"))
    raise TranscribeError("Whisper failed:\n" + "\n".join(re.split(r"[\r\n]+", result.stderr.strip())[-6:]))


def build_transcript(
    footage: Path, duration: float, model: str, language: str, segments: list[dict], dropped: list[dict]
) -> dict:
    def times(item: dict) -> dict:
        return {"start": round(item["start"], 3), "end": round(item["end"], 3)}

    return {
        "source": {"path": f"../{footage.name}", "duration": round(duration, 3)},
        "model": model,
        "language": language,
        "segments": [
            {
                "id": number,
                **times(segment),
                "text": segment["text"].strip(),
                "words": [
                    {"word": word["word"].strip(), **times(word), "probability": round(word["probability"], 3)}
                    for word in segment["words"]
                ],
            }
            for number, segment in enumerate(segments)
        ],
        "dropped": [{**times(segment), "text": segment["text"].strip()} for segment in dropped],
    }


def clock(seconds: float) -> str:
    tenths = round(seconds * 10)
    minutes, tenths = divmod(tenths, 600)
    hours, minutes = divmod(minutes, 60)
    rest = f"{tenths // 10:02d}.{tenths % 10}"
    return f"{hours}:{minutes:02d}:{rest}" if hours else f"{minutes}:{rest}"


def unsure_words(transcript: dict) -> list[str]:
    words = [word for segment in transcript["segments"] for word in segment["words"]]
    return [f"{word['word']} ({clock(word['start'])})" for word in words if word["probability"] < UNSURE_BELOW]


def summary(transcript: dict, folder: Path, tracks: int, track: int) -> str:
    words = sum(len(segment["words"]) for segment in transcript["segments"])
    unsure, dropped = unsure_words(transcript), transcript["dropped"]
    lines = [
        f"Transcript: {folder / 'transcript.txt'}",
        f"Word times: {folder / 'transcript.json'}",
        f"{words} words in {clock(transcript['source']['duration'])}, language {transcript['language']}",
    ]
    if tracks > 1:
        lines.append(f"Used audio track {track} of {tracks}")
    if unsure:
        more = f" and {len(unsure) - 20} more" if len(unsure) > 20 else ""
        lines.append(f"Unsure of: {', '.join(unsure[:20])}{more}")
    if dropped:
        lines.append(f"Left out {len(dropped)} lines Whisper made up over silence")
    return "\n".join(lines)


def run(args: argparse.Namespace) -> None:
    footage = args.footage.expanduser().resolve()
    if not footage.is_file():
        raise TranscribeError(f"No file at {footage}")
    whisper = find_tools()
    folder = working_folder(footage)
    target = folder / "transcript.json"
    if target.exists() and not args.force:
        raise TranscribeError(f"{target} already exists. Use it, or pass --force to replace it")

    duration, tracks = probe(footage)
    if not 1 <= args.audio_track <= tracks:
        raise TranscribeError(f"{footage.name} has {tracks} audio track(s), so there is no track {args.audio_track}")
    print(f"Transcribing {clock(duration)} of audio with the {args.model} model", file=sys.stderr, flush=True)
    if needs_download(args.model):
        print(f"First use of {args.model}: downloading the model, which can take a while", file=sys.stderr, flush=True)
    with tempfile.TemporaryDirectory() as temp:
        audio = Path(temp) / "audio.wav"
        extract_audio(footage, args.audio_track - 1, audio)
        raw = run_whisper(whisper, audio, Path(temp), args.model, args.language, args.names)
        segments, dropped = split_silent(raw["segments"], read_levels(audio))
    if not segments:
        raise TranscribeError(f"No speech found in {footage.name}")

    transcript = build_transcript(footage, duration, args.model, raw["language"], to_sentences(segments), dropped)
    folder.mkdir(exist_ok=True)
    target.write_text(json.dumps(transcript, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = [f"[{clock(segment['start'])}] {segment['text']}\n" for segment in transcript["segments"]]
    (folder / "transcript.txt").write_text("".join(lines), encoding="utf-8")
    print(summary(transcript, folder, tracks, args.audio_track))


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
    except TranscribeError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
