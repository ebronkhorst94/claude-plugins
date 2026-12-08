import unittest

from jev_router.config import Config
from jev_router.decision import decide
from jev_router.jev import Pick

ENFORCE = Config(mode="enforce")
PICKS = {"model": Pick("sonnet", 0.9), "effort": Pick("high", 0.9)}
UNSET = {"model": None, "effort": None}


class DecideTest(unittest.TestCase):
    def test_shadow_mode_changes_nothing(self):
        decision = decide(PICKS, UNSET, Config())
        self.assertEqual(decision.changes, {})
        self.assertEqual(decision.skipped, {"model": "shadow mode", "effort": "shadow mode"})

    def test_enforce_applies_both_picks(self):
        self.assertEqual(decide(PICKS, UNSET, ENFORCE).changes, {"model": "sonnet", "effort": "high"})

    def test_low_confidence_model_also_drops_effort(self):
        picks = {**PICKS, "model": Pick("sonnet", 0.3)}
        decision = decide(picks, UNSET, ENFORCE)
        self.assertEqual(decision.changes, {})
        self.assertEqual(decision.skipped["model"], "low confidence")
        self.assertEqual(decision.skipped["effort"], "model differs from Jev pick")

    def test_explicit_model_is_respected_and_mismatched_effort_dropped(self):
        decision = decide(PICKS, {"model": "opus", "effort": None}, ENFORCE)
        self.assertEqual(decision.changes, {})
        self.assertEqual(decision.skipped["model"], "orchestrator chose explicitly")

    def test_effort_applies_when_explicit_model_matches_pick(self):
        decision = decide(PICKS, {"model": "sonnet", "effort": None}, ENFORCE)
        self.assertEqual(decision.changes, {"effort": "high"})

    def test_explicit_values_overridden_when_respect_disabled(self):
        config = Config(mode="enforce", respect_explicit=False)
        decision = decide(PICKS, {"model": "opus", "effort": "low"}, config)
        self.assertEqual(decision.changes, {"model": "sonnet", "effort": "high"})

    def test_missing_effort_answer_still_applies_model(self):
        decision = decide({"model": PICKS["model"]}, UNSET, ENFORCE)
        self.assertEqual(decision.changes, {"model": "sonnet"})
        self.assertEqual(decision.skipped, {"effort": "no answer"})


if __name__ == "__main__":
    unittest.main()
