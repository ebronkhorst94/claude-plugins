import os
import shutil
from unittest import mock

from video_edit import whisper_cli
from video_edit.errors import VideoError
from video_edit.whisper_cli import Options

from .helpers import TempDirTest


class NeedsDownloadTest(TempDirTest):
    def test_true_only_until_the_model_is_there(self):
        with mock.patch.dict(os.environ, {"XDG_CACHE_HOME": str(self.dir)}):
            self.assertTrue(whisper_cli.needs_download("turbo"))
            (self.dir / "whisper").mkdir()
            (self.dir / "whisper" / "large-v3-turbo.pt").touch()
            self.assertFalse(whisper_cli.needs_download("turbo"))
            self.assertTrue(whisper_cli.needs_download("small"))


class InterpreterTest(TempDirTest):
    def launcher(self, first_line):
        path = self.dir / "whisper"
        path.write_text(f"{first_line}\nimport sys\n")
        return path

    def test_reads_the_python_whisper_was_installed_with(self):
        python = shutil.which("python3")
        self.assertEqual(whisper_cli.interpreter_of(self.launcher(f"#!{python}")), python)

    def test_unknown_launchers_are_ignored(self):
        self.assertIsNone(whisper_cli.interpreter_of(self.launcher("#!/bin/sh")))
        self.assertIsNone(whisper_cli.interpreter_of(self.launcher("MZ")))


class TranscribeTest(TempDirTest):
    def failure(self, script, options):
        """The error from running a stand-in for Whisper that produces no transcript."""
        fake = self.dir / "whisper"
        fake.write_text(f"#!/bin/sh\n{script}\n")
        fake.chmod(0o755)
        with mock.patch.object(shutil, "which", return_value=str(fake)), self.assertRaises(VideoError) as caught:
            whisper_cli.transcribe(self.dir / "audio.wav", options)
        return str(caught.exception)

    def test_exiting_zero_without_output_is_a_failure(self):
        self.assertIn("boom", self.failure("echo 'Skipping raw.wav due to RuntimeError: boom' >&2; exit 0", Options()))

    def test_names_end_with_a_full_stop_so_whisper_keeps_punctuating(self):
        error = self.failure('echo "$@" >&2', Options(names="Emile, YouTube"))
        self.assertIn("--initial_prompt Emile, YouTube. --carry", error)
