import unittest

from jev_router.policy import HIGH_STAKES, QUESTIONS


class PolicyTest(unittest.TestCase):
    def test_every_question_carries_the_full_guardrail(self):
        for question in QUESTIONS:
            for area in HIGH_STAKES:
                self.assertIn(area, question.instructions, question.field)

    def test_jev_payload_shape(self):
        for question in QUESTIONS:
            payload = question.to_jev()
            self.assertEqual(payload["type"], "choice")
            self.assertEqual(tuple(payload["criteria"]), question.options)


if __name__ == "__main__":
    unittest.main()
