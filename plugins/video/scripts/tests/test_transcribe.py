import json
import os
import shutil
import subprocess
import unittest
from unittest import mock

import transcribe
from video_edit import whisper_cli
from video_edit.errors import VideoError

from .helpers import TempDirTest, line


class BeforeStartingTest(TempDirTest):
    def setUp(self):
        super().setUp()
        self.footage = self.dir / "raw.mp4"
        self.footage.write_bytes(b"x")

    def failure(self, which):
        with mock.patch.object(shutil, "which", which), self.assertRaises(VideoError) as caught:
            transcribe.run(transcribe.parse_args([str(self.footage)]))
        return str(caught.exception)

    def test_missing_tool_names_the_install_command(self):
        self.assertIn("openai-whisper", self.failure(lambda name: None if name == "whisper" else name))

    def test_existing_transcript_is_not_overwritten(self):
        folder = self.dir / "raw-edit"
        folder.mkdir()
        (folder / "transcript.json").write_text("edited by hand")
        self.assertIn("--force", self.failure(lambda name: name))
        self.assertEqual((folder / "transcript.json").read_text(), "edited by hand")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class RunTest(TempDirTest):
    def test_writes_transcript_and_leaves_footage_alone(self):
        footage = self.dir / "my take.mp4"
        command = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=64x64:r=10:d=3"]
        command += ["-f", "lavfi", "-i", "sine=d=3", "-c:v", "mpeg4", "-c:a", "aac", str(footage)]
        subprocess.run(command, check=True)
        before = footage.read_bytes()

        heard = ("en", [line(0.5, 1.5, "Hello")])
        whisper = mock.patch.object(whisper_cli, "transcribe", return_value=heard)
        with whisper, mock.patch.object(transcribe, "require_tools"):
            transcribe.run(transcribe.parse_args([str(footage)]))

        folder = self.dir / "my take-edit"
        self.assertEqual(sorted(os.listdir(folder)), ["transcript.json", "transcript.txt"])
        self.assertEqual(json.loads((folder / "transcript.json").read_text())["segments"][0]["text"], "Hello")
        self.assertEqual((folder / "transcript.txt").read_text(), "[0:00.5] Hello\n")
        self.assertEqual(footage.read_bytes(), before)
