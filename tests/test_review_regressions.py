"""Run with python -m unittest discover -s tests."""
import csv
import json
import os
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import gateway
import make_report
import eval_code

PROFILE = {
    "pinned": True, "seed": 42, "c_std": "gnu11", "os": "test-os",
    "python": "3.12", "cc": "test-cc", "bash": "test-bash",
    "server": {"build": "test-build", "model_path": "/models/test.gguf",
               "n_ctx_per_slot": 16384, "total_slots": 1, "chat_template_sha": "abc123"},
}


class GatewayTests(unittest.TestCase):
    def events(self, events, terminator="\n\n"):
        wire = "".join(
            "data: " + (json.dumps(event, ensure_ascii=False) if event != "[DONE]" else event)
            + terminator for event in events
        ).encode()
        for size in range(1, len(wire) + 1):
            filt = gateway.HarmonySseFilter()
            output = b"".join(filt.feed(wire[i:i + size]) for i in range(0, len(wire), size))
            output = (output + filt.flush()).decode().replace("\r\n", "\n")
            frames = [frame.strip() for frame in output.split("\n\n") if frame.strip()]
            yield [
                "[DONE]" if frame == "data: [DONE]" else json.loads(frame.removeprefix("data: "))
                for frame in frames
            ]

    @staticmethod
    def delta(**fields):
        return {"choices": [{"index": 0, "delta": fields}]}

    def test_short_unicode_answer_precedes_finish(self):
        role = self.delta(role="assistant")
        tool = self.delta(tool_calls=[{"index": 0, "id": "call_1"}])
        finish = {"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]}
        usage = {"choices": [], "usage": {"completion_tokens": 2}}
        events = [role, self.delta(content="hé🙂"), tool, finish, usage, "[DONE]"]
        expected = [role, tool, self.delta(content="hé🙂"), finish, usage, "[DONE]"]
        for result in self.events(events, "\r\n\r\n"):
            self.assertEqual(result, expected)
        for result in self.events([self.delta(content="hé🙂"), "[DONE]"]):
            self.assertEqual(result, [self.delta(content="hé🙂"), "[DONE]"])

    def test_harmony_markers_split_across_deltas(self):
        parts = ["<|chan", "nel|>analysis<|message|>private", "<|channel|>final<|mes", "sage|>café"]
        for result in self.events([*(self.delta(content=part) for part in parts), "[DONE]"]):
            self.assertEqual(result, [self.delta(content="café"), "[DONE]"])

    def test_flush_without_done_or_trailing_newline(self):
        filt = gateway.HarmonySseFilter()
        self.assertEqual(filt.feed(b'data: {"choices":[{"delta":{"content":"hi"}}]}'), b"")
        self.assertEqual(json.loads(filt.flush().decode().removeprefix("data: ")), self.delta(content="hi"))


class CsvTests(unittest.TestCase):
    def test_trial_temperatures_from_run_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            results = Path(directory)
            (results / "pinned").mkdir()

            def write(name, **metadata):
                row = {"results": {"sample": ["pass"] * 3}, "passed": 3, "total": 3, **metadata}
                (results / name).write_text(json.dumps([row], indent=2))

            write("gptoss-ceval.json")
            write("pinned/gptoss-ceval.json", harness={"pinned": True})
            write("gptoss-chard.json", all_temp0=True)
            write("gptoss-python.json")
            # The report's comparability filter normally hides legacy runs.
            with patch.object(make_report, "comparable_run", return_value=True), patch.object(
                sys, "argv", ["make_csv.py", "--results", directory]
            ):
                runpy.run_path(str(SCRIPTS / "make_csv.py"), run_name="__main__")
            with (results / "csv" / "trials.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            for suite, temperatures in (
                ("ceval", ["0.0"] * 3), ("chard", ["0.0"] * 3), ("python", ["0.0", "0.7", "0.7"])
            ):
                self.assertEqual([row["temperature"] for row in rows if row["suite"] == suite], temperatures)


class ServeTests(unittest.TestCase):
    def serve(self, *args, env=None):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "serve.py"), *args], capture_output=True, text=True, env=env
        )

    def test_list_field_and_invalid_usage(self):
        listed = self.serve("list")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertIn("gptoss", listed.stdout.splitlines())
        self.assertEqual(self.serve("field", "gptoss", "port").stdout.strip(), "8083")
        for args in [(), ("list", "gptoss"), ("exec",), ("print", "unknown"), ("field", "gptoss")]:
            self.assertEqual(self.serve(*args).returncode, 2)

    def test_quick_start_uses_benchmark_port(self):
        command = ".venv/bin/python scripts/serve.py exec gptoss &"
        self.assertEqual((ROOT / "README.md").read_text().count(command), 2)
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "gpt-oss-20b-MXFP4.gguf").touch()
            env = {**os.environ, "MODELS_DIR": directory, "LLAMA_SERVER_BIN": "llama-server"}
            env.pop("PORT", None)
            result = self.serve("print", "gptoss", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        argv = shlex.split(result.stdout)
        self.assertEqual(argv[argv.index("--port") + 1], "8083")


class PinnedTests(unittest.TestCase):
    def test_speed_requires_both_case_rows_and_accepts_skipped_prefill(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "speed.json"
            profile = Path(directory) / "profile.json"
            profile.write_text(json.dumps(PROFILE))
            base = {"target": "gptoss", "trials": 3, "harness": PROFILE}
            decode = dict(base, case="decode", runs=[{"tok_s": 12}] * 3, tok_s=12)
            prefill = dict(base, case="prefill", runs=[], tok_s=None)
            for rows, expected in [([decode], 1), ([decode, prefill], 0)]:
                path.write_text("progress\n" + json.dumps(rows, indent=2))
                check = subprocess.run(
                    [sys.executable, str(SCRIPTS / "check-pinned-result.py"),
                     str(path), "gptoss", "speed", "3", "--profile", str(profile)]
                )
                self.assertEqual(check.returncode, expected)

    def test_resume_failed_and_successful_publication(self):
        runner = (SCRIPTS / "run-pinned.sh").read_text()
        run = runner[runner.index("run() ("):runner.index('\nif [[ "${BENCH_SPEED_ONLY')]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir()
            (scripts / "check-pinned-result.py").symlink_to(SCRIPTS / "check-pinned-result.py")
            evaluator = scripts / "fake.py"
            result = root / "gptoss-ceval.json"
            result.write_text("gptoss reverse_string: [✓]\n")
            (root / "profile.json").write_text(json.dumps(PROFILE))
            results = {t["name"]: ["pass"] * 3 for t in eval_code.task_set("easy")}
            row = {"target": "gptoss", "trials": 3, "harness": PROFILE,
                   "results": results, "passed": 3 * len(results), "total": 3 * len(results)}
            valid = "progress\n" + json.dumps([row], indent=2) + "\n"
            command = [
                "bash", "-uo", "pipefail", "-c",
                'ROOT="$1"; OUT="$ROOT"; PY="$2"; t=gptoss; profile="$ROOT/profile.json"\n' + run + "\nrun ceval fake",
                "test", directory, sys.executable,
            ]
            for output, status, expected in [
                (valid, 7, 7), ("progress\n", 0, 1), (valid, 0, 0),
            ]:
                evaluator.write_text(f"print({output!r}, end='')\nraise SystemExit({status})")
                original = result.read_text()
                completed = subprocess.run(command, capture_output=True, text=True)
                self.assertEqual(completed.returncode, expected, completed.stderr)
                self.assertEqual(result.read_text(), original if expected else valid)
                self.assertFalse(list(root.glob("*.tmp.*")))
            evaluator.unlink()
            resumed = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(resumed.returncode, 0, resumed.stderr)
            self.assertIn("already done", resumed.stdout)
            changed_profile = dict(PROFILE, seed=999)
            (root / "profile.json").write_text(json.dumps(changed_profile))
            stale = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(stale.returncode, 0)
            self.assertNotIn("already done", stale.stdout)
            self.assertEqual(result.read_text(), valid)


if __name__ == "__main__":
    unittest.main()
