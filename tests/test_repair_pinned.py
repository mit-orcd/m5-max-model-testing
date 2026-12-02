import sys
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bench
import eval_repair as repair

class RepairPinnedTests(unittest.TestCase):
    def test_fixed_profile_and_feedback_are_recorded(self):
        task = {"name": "sample", "sig": "int sample(void)", "prompt": "Return 1."}
        spec = dict(repair.LANGS["c"])
        spec["extract"] = lambda text, key: text
        grades = iter([("wrong", "expected 1"), ("pass", "")])
        spec["grade"] = lambda *args: next(grades)
        responses = [{"text": code, "elapsed_s": 1, "completion_tokens": 5}
                     for code in ["int sample(void){return 0;}", "int sample(void){return 1;}"]]
        with patch.object(bench, "PINNED", True), patch.dict(repair.LANGS, {"c": spec}), \
             patch.object(repair, "complete_openai_full", side_effect=responses) as request, \
             patch.object(repair, "harness_fingerprint", return_value={"pinned": True, "seed": 42}):
            result = repair.repair_target("gptoss", 10, 5, [task], "c")
        self.assertEqual([c.kwargs["temperature"] for c in request.call_args_list], [0, 0])
        self.assertEqual(request.call_args.kwargs["model"], "gpt-oss-20b")
        self.assertIn("expected 1", request.call_args.kwargs["prompt"])
        self.assertEqual(result["harness"]["seed"], 42)
        self.assertEqual(result["repaired"], 1)
        self.assertEqual(len(result["per_task"]["sample"]["rounds"]), 2)

    def test_csv_keeps_brutal_out_of_headline_coding_score(self):
        import csv, json, subprocess, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile = {"pinned": True, "seed": 42, "c_std": "gnu11",
                       "server": {"total_slots": 1, "n_ctx_per_slot": 16384}}
            for suite, passed, total in [("ceval", 2, 3), ("brutal-c", 1, 6)]:
                row = {"target": "gptoss", "passed": passed, "total": total,
                       "harness": profile, "results": {}}
                (root / f"gptoss-{suite}.json").write_text(json.dumps([row], indent=2))
            subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "scripts/make_csv.py"),
                            "--results", str(root)], check=True, capture_output=True)
            with (root / "csv/models.csv").open() as stream:
                row = next(csv.DictReader(stream))
            self.assertEqual((row["coding_passed"], row["coding_total"]), ("2", "3"))
            self.assertEqual(row["brutal-c_total"], "6")
