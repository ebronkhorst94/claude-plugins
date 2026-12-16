import json
import math
import os
import shutil
import subprocess
import tempfile
import unittest
import wave
from array import array
from pathlib import Path
from unittest import mock

import transcribe

RATE = transcribe.SAMPLE_RATE


def tone(seconds, level_db):
    peak = 32767 * 10 ** (level_db / 20) * math.sqrt(2)
    return array("h", (int(peak * math.sin(2 * math.pi * 220 * n / RATE)) for n in range(int(seconds * RATE))))


def write_wav(path, samples):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(samples.tobytes())


def segment(start, end, text, probability=0.99):
    words = [{"word": f" {text}", "start": start, "end": end, "probability": probability}] if text else []
    return {"start": start, "end": end, "text": f" {text}", "words": words}


class TempDirTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)


class SilenceFilterTest(TempDirTest):
    def levels(self, samples):
        write_wav(self.dir / "a.wav", samples)
        return transcribe.read_levels(self.dir / "a.wav")

    def test_text_invented_over_trailing_silence_is_dropped(self):
        levels = self.levels(tone(2, -20) + tone(2, -80))
        kept, dropped = transcribe.split_silent([segment(0, 1.9, "Hello"), segment(2.5, 3, "You")], levels)
        self.assertEqual([s["text"] for s in kept], [" Hello"])
        self.assertEqual([s["text"] for s in dropped], [" You"])

    def test_text_invented_over_room_tone_only_is_dropped(self):
        kept, dropped = transcribe.split_silent([segment(1.5, 1.8, "Thank you.")], self.levels(tone(4, -54)))
        self.assertEqual((len(kept), len(dropped)), (0, 1))

    def test_quietly_recorded_speech_is_kept(self):
        kept, _ = transcribe.split_silent([segment(0, 1, "Hello")], self.levels(tone(2, -42)))
        self.assertEqual(len(kept), 1)

    def test_aside_quieter_than_the_rest_is_kept(self):
        kept, _ = transcribe.split_silent([segment(2.1, 2.9, "aside")], self.levels(tone(2, -18) + tone(1, -35)))
        self.assertEqual(len(kept), 1)

    def test_segments_without_words_are_dropped(self):
        kept, _ = transcribe.split_silent([segment(1, 1, "")], self.levels(tone(2, -20)))
        self.assertEqual(kept, [])


def spoken(text, start=0.0, each=0.5):
    """A Whisper segment with evenly timed words."""
    words = [
        {"word": f" {word}", "start": start + n * each, "end": start + (n + 1) * each, "probability": 0.9}
        for n, word in enumerate(text.split())
    ]
    return {"start": words[0]["start"], "end": words[-1]["end"], "text": f" {text}", "words": words}


class SentenceTest(unittest.TestCase):
    def lines(self, *segments):
        return [line["text"].strip() for line in transcribe.to_sentences(list(segments))]

    def test_sentence_broken_across_segments_is_joined(self):
        self.assertEqual(
            self.lines(spoken("These squares, every square"), spoken("is a round.", 2)),
            ["These squares, every square is a round."],
        )

    def test_paragraph_is_split_and_timed_from_its_words(self):
        result = transcribe.to_sentences([spoken("It works. Does it? Yes!")])
        self.assertEqual([line["text"].strip() for line in result], ["It works.", "Does it?", "Yes!"])
        self.assertEqual([(line["start"], line["end"]) for line in result], [(0, 1), (1, 2), (2, 2.5)])

    def test_full_stops_inside_a_sentence_do_not_split_it(self):
        for text in (
            "Opus 5.5 reads CLAUDE.md first.",
            "Ask Dr. Smith today.",
            "Use e.g. the toggle.",
            "So... it broke.",
        ):
            self.assertEqual(self.lines(spoken(text)), [text])

    def test_full_stop_ending_a_whisper_line_splits_before_a_small_letter(self):
        self.assertEqual(self.lines(spoken("It is blocked."), spoken("and it", 1.5)), ["It is blocked.", "and it"])

    def test_closing_quote_stays_with_its_sentence(self):
        self.assertEqual(self.lines(spoken('It said "none." Then it broke.')), ['It said "none."', "Then it broke."])

    def test_long_pause_splits_an_unfinished_sentence(self):
        self.assertEqual(self.lines(spoken("So what I"), spoken("so what I mean", 4)), ["So what I", "so what I mean"])

    def test_long_stretch_without_punctuation_falls_back_to_whisper_lines(self):
        first, second = " ".join(["one"] * 20), " ".join(["two"] * 20)
        self.assertEqual(self.lines(spoken(first), spoken(second, 10)), [first, second])

    def test_languages_without_spaces_are_not_given_any(self):
        segment = spoken("a b")
        segment["words"][0]["word"], segment["words"][1]["word"] = "你好。", "谢谢。"
        self.assertEqual(self.lines(segment), ["你好。", "谢谢。"])

    def test_every_word_is_kept_once_and_in_order(self):
        segments = [spoken("One two. Three"), spoken("four five", 2), spoken("six.", 9)]
        before = [word for segment in segments for word in segment["words"]]
        after = [word for line in transcribe.to_sentences(segments) for word in line["words"]]
        self.assertEqual(after, before)


class OutputTest(unittest.TestCase):
    def test_working_folder_sits_beside_the_footage(self):
        self.assertEqual(transcribe.working_folder(Path("/v/my take.MP4")), Path("/v/my take-edit"))

    def test_clock(self):
        self.assertEqual(transcribe.clock(0), "0:00.0")
        self.assertEqual(transcribe.clock(59.96), "1:00.0")
        self.assertEqual(transcribe.clock(754.32), "12:34.3")
        self.assertEqual(transcribe.clock(3661), "1:01:01.0")

    def test_transcript_has_relative_source_and_clean_words(self):
        result = transcribe.build_transcript(
            Path("/v/raw.mov"), 12.5, "turbo", "en", [segment(1.23456, 2, "Hello", 0.31)], []
        )
        self.assertEqual(result["source"], {"path": "../raw.mov", "duration": 12.5})
        self.assertEqual(
            result["segments"],
            [
                {
                    "id": 0,
                    "start": 1.235,
                    "end": 2,
                    "text": "Hello",
                    "words": [{"word": "Hello", "start": 1.235, "end": 2, "probability": 0.31}],
                }
            ],
        )

    def test_unsure_words_are_listed_with_times(self):
        result = transcribe.build_transcript(
            Path("/v/raw.mov"), 9, "turbo", "en", [segment(1, 2, "Emil", 0.3), segment(3, 4, "sure")], []
        )
        self.assertEqual(transcribe.unsure_words(result), ["Emil (0:01.0)"])


class ModelDownloadTest(TempDirTest):
    def test_download_is_announced_only_until_the_model_is_there(self):
        with mock.patch.dict(os.environ, {"XDG_CACHE_HOME": str(self.dir)}):
            self.assertTrue(transcribe.needs_download("turbo"))
            (self.dir / "whisper").mkdir()
            (self.dir / "whisper" / "large-v3-turbo.pt").touch()
            self.assertFalse(transcribe.needs_download("turbo"))
            self.assertTrue(transcribe.needs_download("small"))


class InterpreterTest(TempDirTest):
    def launcher(self, first_line):
        path = self.dir / "whisper"
        path.write_text(f"{first_line}\nimport sys\n")
        return path

    def test_reads_the_python_whisper_was_installed_with(self):
        python = shutil.which("python3")
        self.assertEqual(transcribe.interpreter_of(self.launcher(f"#!{python}")), python)

    def test_unknown_launchers_are_ignored(self):
        self.assertIsNone(transcribe.interpreter_of(self.launcher("#!/bin/sh")))
        self.assertIsNone(transcribe.interpreter_of(self.launcher("MZ")))


class FailureTest(TempDirTest):
    def setUp(self):
        super().setUp()
        self.footage = self.dir / "raw.mp4"
        self.footage.write_bytes(b"x")

    def fail(self, *args):
        with self.assertRaises(transcribe.TranscribeError) as caught:
            transcribe.run(transcribe.parse_args([str(self.footage), *args]))
        return str(caught.exception)

    def test_missing_tool_names_the_install_command(self):
        with mock.patch.object(shutil, "which", lambda name: None if name == "whisper" else name):
            self.assertIn("openai-whisper", self.fail())

    def test_existing_transcript_is_not_overwritten(self):
        folder = self.dir / "raw-edit"
        folder.mkdir()
        (folder / "transcript.json").write_text("edited by hand")
        with mock.patch.object(shutil, "which", lambda name: name):
            self.assertIn("--force", self.fail())
        self.assertEqual((folder / "transcript.json").read_text(), "edited by hand")

    def test_whisper_exiting_zero_without_output_is_a_failure(self):
        fake = self.dir / "whisper"
        fake.write_text("#!/bin/sh\necho 'Skipping raw.wav due to RuntimeError: boom' >&2\nexit 0\n")
        fake.chmod(0o755)
        with self.assertRaises(transcribe.TranscribeError) as caught:
            transcribe.run_whisper(str(fake), self.dir / "audio.wav", self.dir, "turbo", None, None)
        self.assertIn("boom", str(caught.exception))

    def test_names_end_with_a_full_stop_so_whisper_keeps_punctuating(self):
        fake = self.dir / "whisper"
        fake.write_text('#!/bin/sh\necho "$@" >&2\n')
        fake.chmod(0o755)
        with self.assertRaises(transcribe.TranscribeError) as caught:
            transcribe.run_whisper(str(fake), self.dir / "audio.wav", self.dir, "turbo", None, "Emile, YouTube")
        self.assertIn("--initial_prompt Emile, YouTube. --carry", str(caught.exception))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class FootageTest(TempDirTest):
    def ffmpeg(self, *args):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True, cwd=self.dir)

    def test_audio_that_starts_late_keeps_its_place_on_the_timeline(self):
        self.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=64x64:r=10:d=4", "-itsoffset", "2",
                    "-f", "lavfi", "-i", "sine=d=2", "-c:v", "mpeg4", "-c:a", "aac", "late.mov")  # fmt: skip
        transcribe.extract_audio(self.dir / "late.mov", 0, self.dir / "a.wav")
        levels = transcribe.read_levels(self.dir / "a.wav")
        first_sound = next(i for i, level in enumerate(levels) if level > -40) * transcribe.WINDOW
        self.assertAlmostEqual(first_sound, 2, delta=0.1)

    def test_footage_without_audio_is_explained(self):
        self.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=64x64:r=10:d=1", "-c:v", "mpeg4", "mute.mp4")
        with self.assertRaises(transcribe.TranscribeError) as caught:
            transcribe.probe(self.dir / "mute.mp4")
        self.assertIn("no audio", str(caught.exception))

    def test_run_writes_transcript_and_leaves_footage_alone(self):
        self.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=64x64:r=10:d=3", "-f", "lavfi", "-i", "sine=d=3",
                    "-c:v", "mpeg4", "-c:a", "aac", "my take.mp4")  # fmt: skip
        before = (self.dir / "my take.mp4").read_bytes()
        raw = {"language": "en", "segments": [segment(0.5, 1.5, "Hello")]}
        whisper = mock.Mock(return_value=raw)
        tools = mock.Mock(return_value="whisper")
        with mock.patch.multiple(transcribe, run_whisper=whisper, find_tools=tools):
            transcribe.run(transcribe.parse_args([str(self.dir / "my take.mp4")]))
        folder = self.dir / "my take-edit"
        self.assertEqual(sorted(os.listdir(folder)), ["transcript.json", "transcript.txt"])
        self.assertEqual(json.loads((folder / "transcript.json").read_text())["segments"][0]["text"], "Hello")
        self.assertEqual((folder / "transcript.txt").read_text(), "[0:00.5] Hello\n")
        self.assertEqual((self.dir / "my take.mp4").read_bytes(), before)
