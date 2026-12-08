import unittest

from jev_router.report import render

RECORDS = [
    {
        "event": "route",
        "call": "a",
        "pick_model": "haiku",
        "pick_model_confidence": 1.0,
        "pick_effort": "low",
        "pick_effort_confidence": 0.9,
        "latency_ms": 200,
        "applied": True,
        "final_model": "haiku",
        "final_effort": "low",
    },
    {
        "event": "route",
        "call": "b",
        "requested_model": "opus",
        "pick_model": "sonnet",
        "pick_model_confidence": 0.5,
        "pick_effort": "medium",
        "latency_ms": 250,
        "applied": False,
    },
    {"event": "route", "call": "c", "error": "URLError: timed out"},
    {"event": "outcome", "call": "a", "looks_failed": True},
]


class RenderTest(unittest.TestCase):
    def setUp(self):
        self.text = render(RECORDS, min_confidence=0.6)

    def test_overview_counts_answers_and_errors(self):
        self.assertIn("Subagent calls seen:   3", self.text)
        self.assertIn("Jev answered:          2   errors: 1", self.text)
        self.assertIn("URLError: 1", self.text)

    def test_per_field_agreement_and_confidence(self):
        self.assertIn("Agreement where orchestrator chose explicitly: 0/1 (0%)", self.text)
        self.assertIn("below threshold (0.6): 1 (50%)", self.text)

    def test_applied_overrides_joined_with_outcomes(self):
        self.assertIn("Jev picks combined:    haiku/low 1, sonnet/medium 1", self.text)
        self.assertIn("haiku/low        1 runs, 100% look failed", self.text)

    def test_empty_log(self):
        self.assertEqual(render([], 0.6), "Subagent calls seen:   0\nJev answered:          0   errors: 0")


if __name__ == "__main__":
    unittest.main()
