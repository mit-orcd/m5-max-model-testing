import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import make_report as report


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
