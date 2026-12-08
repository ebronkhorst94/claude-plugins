import json
import tempfile
import unittest
from pathlib import Path

from jev_router import hooks, log
from jev_router.config import Config
from jev_router.jev import Answer, JevError, Pick

TOOL_INPUT = {"subagent_type": "Explore", "description": "find", "prompt": "list files"}


def payload(**overrides):
    return json.dumps(
        {
            "tool_name": "Agent",
            "tool_use_id": "t1",
            "session_id": "s1",
            "tool_input": TOOL_INPUT,
            **overrides,
        }
    )


def answering(model, effort):
    return lambda tool_input, config: Answer({"model": Pick(model, 1.0), "effort": Pick(effort, 1.0)})


def failing(tool_input, config):
    raise JevError("boom")


class HookTestCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.log_path = Path(directory.name) / "log.jsonl"

    def config(self, **overrides):
        return Config(**{"api_key": "k", "log_path": self.log_path, **overrides})

    def records(self):
        return list(log.read(self.log_path))


class ParseTest(unittest.TestCase):
    def test_ignores_other_tools_and_bad_json(self):
        self.assertIsNone(hooks.SubagentCall.parse(payload(tool_name="Bash")))
        self.assertIsNone(hooks.SubagentCall.parse("not json"))

    def test_falls_back_to_stable_hash_without_tool_use_id(self):
        first = hooks.SubagentCall.parse(payload(tool_use_id=None))
        second = hooks.SubagentCall.parse(payload(tool_use_id=None))
        self.assertTrue(first.id.startswith("h_"))
        self.assertEqual(first.id, second.id)


class RouteTest(HookTestCase):
    def test_enforce_rewrites_input_and_keeps_other_fields(self):
        call = hooks.SubagentCall.parse(payload())
        output = hooks.route(call, self.config(mode="enforce"), answering("haiku", "low"))

        updated = output["hookSpecificOutput"]["updatedInput"]
        self.assertEqual(updated, {**TOOL_INPUT, "model": "haiku", "effort": "low"})
        [record] = self.records()
        self.assertEqual((record["final_model"], record["final_effort"]), ("haiku", "low"))
        self.assertTrue(record["applied"])

    def test_shadow_logs_picks_without_output(self):
        call = hooks.SubagentCall.parse(payload())
        self.assertIsNone(hooks.route(call, self.config(), answering("opus", "xhigh")))
        [record] = self.records()
        self.assertEqual((record["pick_model"], record["pick_effort"]), ("opus", "xhigh"))
        self.assertFalse(record["applied"])

    def test_failures_are_logged_and_leave_call_untouched(self):
        call = hooks.SubagentCall.parse(payload())
        self.assertIsNone(hooks.route(call, self.config(mode="enforce"), failing))
        self.assertIsNone(hooks.route(call, self.config(api_key=None), answering("haiku", "low")))
        self.assertEqual([r["error"] for r in self.records()], ["JevError: boom", "TYPESAFE_API_KEY not set"])


class OutcomeTest(HookTestCase):
    def test_logs_result_size_and_failure_heuristic(self):
        hooks.outcome(hooks.SubagentCall.parse(payload(tool_response="Error: file not found")), self.config())
        [record] = self.records()
        self.assertEqual(record["call"], "t1")
        self.assertTrue(record["looks_failed"])


if __name__ == "__main__":
    unittest.main()
