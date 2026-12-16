import math
import tempfile
import unittest
import wave
from array import array
from pathlib import Path

from video_edit.footage import SAMPLE_RATE
from video_edit.transcript import Line, Word


class TempDirTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)


def line(start, end, text, probability=0.99):
    """A line holding one word."""
    return Line(text, start, end, [Word(f" {text}", start, end, probability)] if text else [])


def spoken(text, start=0.0, each=0.5):
    """A line with evenly timed words."""
    words = [
        Word(f" {word}", start + number * each, start + (number + 1) * each, 0.9)
        for number, word in enumerate(text.split())
    ]
    return Line.from_words(words)


def tone(seconds, level_db):
    peak = 32767 * 10 ** (level_db / 20) * math.sqrt(2)
    count = int(seconds * SAMPLE_RATE)
    return array("h", (int(peak * math.sin(2 * math.pi * 220 * n / SAMPLE_RATE)) for n in range(count)))


def write_wav(path, samples):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SAMPLE_RATE)
        out.writeframes(samples.tobytes())
