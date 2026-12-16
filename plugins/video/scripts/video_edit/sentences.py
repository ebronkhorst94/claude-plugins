"""Regroups words into one sentence per line. Whisper's own lines break anywhere."""

from __future__ import annotations

import re
from itertools import accumulate

from .transcript import Line, Word

LONG_PAUSE = 1.0
LONG_LINE = 15.0
SENTENCE_END = re.compile(r"""[.?!…。？！؟]["'”’)\]]*$""")
TITLES = {"mr.", "mrs.", "ms.", "dr.", "prof.", "st.", "vs."}


def to_sentences(lines: list[Line]) -> list[Line]:
    words = [word for line in lines for word in line.words]
    if not words:
        return []
    # each break is the position of the first word on a new line
    whisper_breaks = list(accumulate(len(line.words) for line in lines))[:-1]
    sentence_breaks = [
        position
        for position in range(1, len(words))
        if _is_break(words[position - 1], words[position], position in whisper_breaks)
    ]

    sentences = []
    for first, last in _spans(0, sentence_breaks, len(words)):
        too_long = words[last - 1].end - words[first].start > LONG_LINE
        inner_breaks = [position for position in whisper_breaks if first < position < last] if too_long else []
        sentences += [Line.from_words(words[start:end]) for start, end in _spans(first, inner_breaks, last)]
    return sentences


def _is_break(word: Word, following: Word, whisper_break: bool) -> bool:
    if following.start - word.end >= LONG_PAUSE:
        return True
    text = word.text.strip()
    if not SENTENCE_END.search(text) or text.lower() in TITLES:
        return False
    return whisper_break or not following.text.strip()[:1].islower()


def _spans(first: int, breaks: list[int], last: int) -> list[tuple[int, int]]:
    edges = [first, *breaks, last]
    return list(zip(edges, edges[1:]))
