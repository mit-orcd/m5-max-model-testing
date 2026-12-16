import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import make_report as report


class ModelFamilyTests(unittest.TestCase):
    def test_laguna_gguf_is_one_family_across_machines(self):
        for spec in report.known_machines():
            self.assertEqual(report.family_of(spec["id"], "laguna"), "laguna-xs-2.1")
        self.assertNotEqual(report.family_of("m5-max", "laguna-mlx"), "laguna-xs-2.1")


class FramingRunsTests(unittest.TestCase):
    def test_sampling_runs_do_not_require_pinned_coding_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "framing"
            folder.mkdir()
            for date, fast in [("20260917", 2), ("20260918", 7)]:
                doc = {"target": "gptoss", "temperature": 0.7,
                       "conditions": {"bare": {"n": 20, "fast": fast}}}
                (folder / f"gptoss-{date}.json").write_text(json.dumps(doc))
            (folder / "broken.json").write_text("{")
            runs = report.framing_runs(root)
            self.assertFalse(report.comparable_run(runs["gptoss"]))
            self.assertEqual(runs["gptoss"]["conditions"]["bare"]["fast"], 7)

    def test_missing_directory_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(report.framing_runs(Path(tmp)), {})

    def test_concurrency_prefers_broadest_then_newest_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "concurrency"
            folder.mkdir()
            for name, levels in [("a", [1, 2]), ("b", [1, 2]), ("c", [1])]:
                doc = {"target": "gptoss", "levels": levels, "name": name}
                (folder / f"{name}.json").write_text(json.dumps(doc))
            self.assertEqual(report.analysis_runs(root, "concurrency")["gptoss"]["name"], "b")

    def test_perf_does_not_require_coding_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "perf").mkdir()
            doc = {"target": "gptoss", "tasks": {}}
            (root / "perf" / "run.json").write_text(json.dumps(doc))
            self.assertEqual(report.analysis_runs(root, "perf"), {"gptoss": doc})
