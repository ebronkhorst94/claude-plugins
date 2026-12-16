from video_edit.silence import read_levels, split_silent

from .helpers import TempDirTest, line, tone, write_wav


class SplitSilentTest(TempDirTest):
    def split(self, lines, samples):
        write_wav(self.dir / "a.wav", samples)
        spoken, silent = split_silent(lines, read_levels(self.dir / "a.wav"))
        return [item.text for item in spoken], [item.text for item in silent]

    def test_text_invented_over_trailing_silence_is_dropped(self):
        result = self.split([line(0, 1.9, "Hello"), line(2.5, 3, "You")], tone(2, -20) + tone(2, -80))
        self.assertEqual(result, (["Hello"], ["You"]))

    def test_text_invented_over_room_tone_only_is_dropped(self):
        self.assertEqual(self.split([line(1.5, 1.8, "Thank you.")], tone(4, -54)), ([], ["Thank you."]))

    def test_quietly_recorded_speech_is_kept(self):
        self.assertEqual(self.split([line(0, 1, "Hello")], tone(2, -42)), (["Hello"], []))

    def test_aside_quieter_than_the_rest_is_kept(self):
        self.assertEqual(self.split([line(2.1, 2.9, "aside")], tone(2, -18) + tone(1, -35)), (["aside"], []))

    def test_lines_without_words_are_ignored(self):
        self.assertEqual(self.split([line(1, 1, "")], tone(2, -20)), ([], []))
