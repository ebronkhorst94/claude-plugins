import shutil
import subprocess
import unittest
from pathlib import Path

from video_edit.errors import VideoError
from video_edit.footage import extract_audio, probe, working_folder
from video_edit.silence import WINDOW, read_levels

from .helpers import TempDirTest


class WorkingFolderTest(unittest.TestCase):
    def test_sits_beside_the_footage(self):
        self.assertEqual(working_folder(Path("/v/my take.MP4")), Path("/v/my take-edit"))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class FootageTest(TempDirTest):
    def footage(self, name, *inputs):
        path = self.dir / name
        command = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=64x64:r=10:d=3", *inputs]
        subprocess.run([*command, "-c:v", "mpeg4", "-c:a", "aac", str(path)], check=True)
        return path

    def test_audio_that_starts_late_keeps_its_place_on_the_timeline(self):
        late = probe(self.footage("late.mov", "-itsoffset", "2", "-f", "lavfi", "-i", "sine=d=2"))
        extract_audio(late, 1, self.dir / "a.wav")
        levels = read_levels(self.dir / "a.wav")
        first_sound = next(number for number, level in enumerate(levels) if level > -40) * WINDOW
        self.assertAlmostEqual(first_sound, 2, delta=0.1)

    def test_footage_without_audio_is_explained(self):
        with self.assertRaisesRegex(VideoError, "no audio"):
            probe(self.footage("mute.mp4"))

    def test_unknown_audio_track_is_explained(self):
        one_track = probe(self.footage("one.mp4", "-f", "lavfi", "-i", "sine=d=3"))
        with self.assertRaisesRegex(VideoError, "no track 2"):
            extract_audio(one_track, 2, self.dir / "a.wav")
