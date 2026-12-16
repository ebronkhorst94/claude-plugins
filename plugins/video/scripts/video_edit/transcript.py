"""The transcript: timed words grouped into lines, and how it is saved."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .footage import Footage

UNSURE_BELOW = 0.5


@dataclass(frozen=True)
class Word:
    text: str  # keeps Whisper's leading space, as some languages have none
    start: float
    end: float
    probability: float

    def to_json(self) -> dict:
        return {"word": self.text.strip(), **_times(self), "probability": round(self.probability, 3)}


@dataclass(frozen=True)
class Line:
    text: str
    start: float
    end: float
    words: list[Word]

    @classmethod
    def from_words(cls, words: list[Word]) -> Line:
        return cls("".join(word.text for word in words).strip(), words[0].start, words[-1].end, words)


@dataclass(frozen=True)
class Transcript:
    footage: Footage
    model: str
    language: str
    lines: list[Line]
    dropped: list[Line]

    @property
    def words(self) -> list[Word]:
        return [word for line in self.lines for word in line.words]

    @property
    def unsure_words(self) -> list[Word]:
        return [word for word in self.words if word.probability < UNSURE_BELOW]

    def to_json(self) -> dict:
        return {
            "source": {"path": f"../{self.footage.path.name}", "duration": round(self.footage.duration, 3)},
            "model": self.model,
            "language": self.language,
            "segments": [
                {"id": number, **_times(line), "text": line.text, "words": [word.to_json() for word in line.words]}
                for number, line in enumerate(self.lines)
            ],
            "dropped": [{**_times(line), "text": line.text} for line in self.dropped],
        }

    def to_text(self) -> str:
        return "".join(f"[{clock(line.start)}] {line.text}\n" for line in self.lines)

    def save(self, folder: Path) -> None:
        folder.mkdir(exist_ok=True)
        content = json.dumps(self.to_json(), ensure_ascii=False, indent=1) + "\n"
        json_path(folder).write_text(content, encoding="utf-8")
        text_path(folder).write_text(self.to_text(), encoding="utf-8")


def json_path(folder: Path) -> Path:
    return folder / "transcript.json"


def text_path(folder: Path) -> Path:
    return folder / "transcript.txt"


def clock(seconds: float) -> str:
    minutes, tenths = divmod(round(seconds * 10), 600)
    hours, minutes = divmod(minutes, 60)
    rest = f"{tenths // 10:02d}.{tenths % 10}"
    return f"{hours}:{minutes:02d}:{rest}" if hours else f"{minutes}:{rest}"


def _times(item: Word | Line) -> dict:
    return {"start": round(item.start, 3), "end": round(item.end, 3)}
