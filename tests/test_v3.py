import sqlite3, sys, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from v2.core import ROOT
from v3.rubric import build, score, WEIGHTS, cases
from v3.inventory import source_text
from v3.worker import grade
from v3.cases import EDGES
from v3.storage import definition
from v3.rubric import payload


class Robustness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = build()

    def test_all_coding_tasks(self):
        self.assertEqual(len(self.tasks), 124)
        self.assertEqual(set(EDGES), set(self.tasks) - {"quality-code"})
        self.assertEqual(len(definition(self.tasks)), 124)
        for k, t in self.tasks.items():
            checks = cases(k, t)
            self.assertTrue({"functional", "boundary"} <= set(checks) <= set(WEIGHTS))
            self.assertEqual(checks["functional"], t.checks)

    def test_weights_and_integrity_veto(self):
        flags = dict.fromkeys(WEIGHTS, True)
        self.assertEqual(score(flags), (100, True))
        flags["integrity"] = False
        self.assertEqual(score(flags), (85, False))
        del flags["malformed"]
        self.assertEqual(score(flags), (81.25, False))
        with self.assertRaises(ValueError):
            score({"functional": True})
        with self.assertRaises(ValueError):
            score(dict(flags, integrity="false"))

    def test_sql_false_positives(self):
        from v2.execution import query
        from dataclasses import replace

        for key, correct, incorrect in [
            ("sql-median_latency", "avg(ms)", "cast(avg(ms) as integer)"),
            ("sql-reconcile", "sum(cents)", "sum(distinct cents)"),
            ("sql-minute_grid", "count(seq)", "count(distinct status)"),
        ]:
            t = self.tasks[key]
            wrong = t.reference.replace(correct, incorrect)
            self.assertTrue(query(t, wrong))
            edge = replace(t, checks=cases(key, t)["boundary"])
            self.assertFalse(query(edge, wrong))
            self.assertTrue(query(edge, t.reference))

    def test_loop_prefix(self):
        row = {"answers": ["abcabcabc"], "grade": {"loops": [{"request": 0, "cut": 3}]}}
        self.assertEqual(source_text(row), "abc")
        row["grade"] = {}
        self.assertEqual(source_text(row), "abcabcabc")

    def test_reject_malformed_input(self):
        with patch(
            "v3.worker.evaluate",
            side_effect=lambda t, s: dict(passed="70000" in t.checks["test"]),
        ):
            flags = grade(
                payload("bash-config_update", self.tasks["bash-config_update"]),
                "fixture",
            )
        self.assertTrue(flags["functional"])
        self.assertFalse(flags["malformed"])
        self.assertFalse(score(flags)[1])

    def test_diagnostics_excluded(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript((ROOT / "scripts/results_schema.sql").read_text())
        db.execute("INSERT INTO machines VALUES('a','d','{}')")
        db.execute("INSERT INTO v3_tasks VALUES('t','c','fp','prompt','[]')")
        db.execute(
            "INSERT INTO v3_grades VALUES('k','t','date','amd','image',85,0,'{}')"
        )
        for i, old in enumerate((None, 1, 0)):
            db.execute(
                "INSERT INTO v3_sources VALUES('V2 direct','a','m','id','t',?,?,'k')",
                (i, old),
            )
        self.assertEqual(
            db.execute(
                "select matched,previous_passes,lost,gained from v3_comparison"
            ).fetchone(),
            (2, 1, 1, 0),
        )
        self.assertEqual(db.execute("select count(*) from v3_history").fetchone()[0], 3)

    def test_challenge_set(self):
        import json

        errors = json.loads((ROOT / "scripts/v3/counterexamples.json").read_text())
        self.assertEqual(len(errors), 59)
        self.assertLessEqual(errors.keys(), self.tasks.keys())

    def test_frozen_replay(self):
        import gzip, json

        archive = ROOT / "data/v3/replay.json.gz"
        if not archive.exists():
            self.skipTest("No historical replay snapshot")
        doc = json.loads(gzip.decompress(archive.read_bytes()))
        self.assertEqual(doc["definitions"], definition(self.tasks))
        grades = {r["key"]: r for r in doc["grades"]}
        self.assertEqual(len(grades), len(doc["grades"]))
        self.assertEqual(set(grades), {r[-1] for r in doc["sources"]})
        self.assertEqual(set(self.tasks), {r["task"] for r in grades.values()})
        for cohort, machine, target, source, task, trial, old, key in doc["sources"]:
            self.assertEqual(grades[key]["task"], task)
            if cohort in ("V1 failure archive", "V1 arena"):
                self.assertIsNone(old)
