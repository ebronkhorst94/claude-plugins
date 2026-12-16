import unittest

from video_edit.sentences import to_sentences
from video_edit.transcript import Line, Word

from .helpers import spoken


class ToSentencesTest(unittest.TestCase):
    def texts(self, *lines):
        return [line.text for line in to_sentences(list(lines))]

    def test_sentence_broken_across_lines_is_joined(self):
        self.assertEqual(
            self.texts(spoken("These squares, every square"), spoken("is a round.", 2)),
            ["These squares, every square is a round."],
        )

    def test_paragraph_is_split_and_timed_from_its_words(self):
        result = to_sentences([spoken("It works. Does it? Yes!")])
        self.assertEqual(
            [(line.text, line.start, line.end) for line in result],
            [("It works.", 0, 1), ("Does it?", 1, 2), ("Yes!", 2, 2.5)],
        )

    def test_full_stops_inside_a_sentence_do_not_split_it(self):
        for text in (
            "Opus 5.5 reads CLAUDE.md first.",
            "Ask Dr. Smith today.",
            "Use e.g. the toggle.",
            "So... it broke.",
        ):
            self.assertEqual(self.texts(spoken(text)), [text])

    def test_full_stop_ending_a_whisper_line_splits_before_a_small_letter(self):
        self.assertEqual(self.texts(spoken("It is blocked."), spoken("and it", 1.5)), ["It is blocked.", "and it"])

    def test_closing_quote_stays_with_its_sentence(self):
        self.assertEqual(self.texts(spoken('It said "none." Then it broke.')), ['It said "none."', "Then it broke."])

    def test_long_pause_splits_an_unfinished_sentence(self):
        self.assertEqual(self.texts(spoken("So what I"), spoken("so what I mean", 4)), ["So what I", "so what I mean"])

    def test_long_stretch_without_punctuation_falls_back_to_whisper_lines(self):
        first, second = " ".join(["one"] * 20), " ".join(["two"] * 20)
        self.assertEqual(self.texts(spoken(first), spoken(second, 10)), [first, second])

    def test_languages_without_spaces_are_not_given_any(self):
        words = [Word("你", 0, 1, 0.9), Word("好。", 1, 2, 0.9), Word("谢谢。", 2, 3, 0.9)]
        self.assertEqual(self.texts(Line.from_words(words)), ["你好。", "谢谢。"])

    def test_every_word_is_kept_once_and_in_order(self):
        lines = [spoken("One two. Three"), spoken("four five", 2), spoken("six.", 9)]
        before = [word for line in lines for word in line.words]
        after = [word for line in to_sentences(lines) for word in line.words]
        self.assertEqual(after, before)
