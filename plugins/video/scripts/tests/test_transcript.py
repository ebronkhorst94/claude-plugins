import unittest
from pathlib import Path

from video_edit import report
from video_edit.footage import Footage
from video_edit.transcript import Transcript, clock

from .helpers import line


def transcript(*lines, dropped=(), tracks=1):
    return Transcript(Footage(Path("/v/raw.mov"), 12.5, tracks), "turbo", "en", list(lines), list(dropped))


class TranscriptTest(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(clock(0), "0:00.0")
        self.assertEqual(clock(59.96), "1:00.0")
        self.assertEqual(clock(754.32), "12:34.3")
        self.assertEqual(clock(3661), "1:01:01.0")

    def test_json_has_relative_source_and_clean_words(self):
        self.assertEqual(
            transcript(line(1.23456, 2, "Hello", 0.31), dropped=[line(9, 10, "You")]).to_json(),
            {
                "source": {"path": "../raw.mov", "duration": 12.5},
                "model": "turbo",
                "language": "en",
                "segments": [
                    {
                        "id": 0,
                        "start": 1.235,
                        "end": 2,
                        "text": "Hello",
                        "words": [{"word": "Hello", "start": 1.235, "end": 2, "probability": 0.31}],
                    }
                ],
                "dropped": [{"start": 9, "end": 10, "text": "You"}],
            },
        )


class ReportTest(unittest.TestCase):
    def test_unsure_words_are_listed_with_times(self):
        text = report.render(transcript(line(1, 2, "Emil", 0.3), line(3, 4, "sure")), Path("/v/raw-edit"), 1)
        self.assertIn("2 words in 0:12.5, language en", text)
        self.assertIn("Unsure of: Emil (0:01.0)", text)
        self.assertNotIn("sure (0:03.0)", text)

    def test_track_and_dropped_lines_are_mentioned_only_when_relevant(self):
        plain = report.render(transcript(line(1, 2, "Hi")), Path("/v/raw-edit"), 1)
        self.assertNotIn("track", plain)
        self.assertNotIn("Left out", plain)
        full = report.render(
            transcript(line(1, 2, "Hi"), dropped=[line(3, 4, "You")], tracks=2), Path("/v/raw-edit"), 2
        )
        self.assertIn("Used audio track 2 of 2", full)
        self.assertIn("Left out 1 lines", full)
