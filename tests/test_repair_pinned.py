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

    def test_repair_evidence_report_renders_and_escapes(self):
        import json, shutil, subprocess, tempfile
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ['scripts', 'data']:
                shutil.copytree(source / folder, root / folder)
            results = root / 'docs/results-strix'
            (results / 'pinned').mkdir(parents=True)
            row = {'target': 'gptoss', 'tasks': 1, 'one_shot': 1, 'repaired': 0,
                   'never': 0, 'harness': {'pinned': True, 'seed': 42, 'c_std': 'gnu11',
                       'server': {'total_slots': 1, 'n_ctx_per_slot': 16384}},
                   'per_task': {'sample': {'passed_round': 1, 'rounds': [
                       {'round': 1, 'status': 'pass', 'prompt': '<script>unsafe</script>',
                        'response': 'return 1;', 'code': 'return 1;', 'note': ''}]}}}
            (results / 'pinned/gptoss-repair.json').write_text(json.dumps([row], indent=2))
            proc = subprocess.run([sys.executable, str(root / 'scripts/make_report.py'),
                                   '--results', str(results)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            page = (results / 'repair.html').read_text()
            self.assertIn('&lt;script&gt;unsafe&lt;/script&gt;', page)
            self.assertIn('pinned/gptoss-repair.json', page)
            self.assertIn('repair.html#gptoss-c', (results / 'analysis.html').read_text())

    def test_html_evidence_preserves_trailing_whitespace(self):
        import html
        from make_report import escape_evidence
        original = "<tag>  \n\t\nend "
        rendered = escape_evidence(original)
        self.assertEqual(html.unescape(rendered), original)
        self.assertNotIn("  \n", rendered)
        self.assertNotIn("<tag>", rendered)
