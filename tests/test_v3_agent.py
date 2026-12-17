import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from v3 import agent


def response(text):
    return {"answers": [text], "finish": ["stop"], "seconds": 1}


class AgentTests(unittest.TestCase):
    def test_resume_and_stop_at_first_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "agent.json"
            argv = [
                "agent",
                "--model",
                "demo",
                "--base",
                "http://localhost/v1",
                "--context",
                "65536",
                "--machine",
                "test",
                "--output",
                str(output),
                "--task",
                "quality-code",
            ]
            with (
                patch.object(sys, "argv", argv),
                patch.object(agent.subprocess, "check_output", return_value="image"),
                patch.object(
                    agent,
                    "generate",
                    side_effect=[response("bad"), TimeoutError(), response("s[::-1]")],
                ) as generate,
                patch.object(
                    agent,
                    "run",
                    side_effect=[
                        {"functional": True, "boundary": False, "resources": True},
                        {"functional": True, "boundary": True, "resources": True},
                    ],
                ),
            ):
                with self.assertRaises(TimeoutError):
                    agent.main()
                self.assertEqual(
                    len(json.loads(output.read_text())["sessions"]["quality-code"]), 1
                )
                agent.main()
                agent.main()
                self.assertEqual(generate.call_count, 3)
                prompts = [call.args[3][0] for call in generate.call_args_list]
                self.assertEqual(prompts[1], prompts[2])
                self.assertIn("bad", prompts[1])
                self.assertIn("edge cases", prompts[1])
                self.assertNotIn("s[::-1]", prompts[1])
                self.assertEqual(
                    json.loads(output.read_text())["summary"]["solved_by_round"],
                    [0, 1, 1],
                )

    def test_immediate_pass(self):
        task = agent.build()["quality-code"]
        rounds = []
        result = agent.session(
            task,
            rounds,
            lambda _: response("s[::-1]"),
            lambda _: {"passed": True},
            lambda: None,
        )
        self.assertEqual(result, 1)
        self.assertEqual(len(rounds), 1)

    def test_three_failures_and_fresh_task(self):
        task = agent.build()["quality-code"]
        rounds = []

        def grade(text):
            return {"passed": False, "feedback": "error " + text}

        replies = iter(["one", "two", "three"])
        self.assertIsNone(
            agent.session(
                task, rounds, lambda _: response(next(replies)), grade, lambda: None
            )
        )
        self.assertEqual(len(rounds), 3)
        self.assertIn("error one", rounds[-1]["prompt"])
        self.assertIn("error two", rounds[-1]["prompt"])
        self.assertEqual(agent.prompt_for(task, []), task.prompt)

    def test_diagnostics_do_not_include_fixture(self):
        with patch.object(
            agent,
            "isolated",
            return_value={"reason": "solution.c:10:3: error: secret fixture"},
        ):
            self.assertEqual(
                agent.diagnostic(None, "", ""),
                "C compilation failed at line 10, column 3.",
            )
