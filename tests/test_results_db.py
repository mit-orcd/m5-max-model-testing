import csv
import gzip
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bench
import make_report as report
import results_db as store
from publish_results import dashboard


def sample(weights="example.gguf"):
    return {
        "target": "demo",
        "model": "demo",
        "trials": 3,
        "results": {"rhel10_nfs": ["fail", "pass", "pass"]},
        "time_s": {"rhel10_nfs": [1, 2, 3]},
        "passed": 2,
        "total": 3,
        "harness": {
            "pinned": True,
            "seed": 42,
            "c_std": "gnu11",
            "server": {
                "total_slots": 1,
                "n_ctx_per_slot": 16384,
                "model_path": weights,
            },
        },
    }


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "results"
        self.root.mkdir()
        self.db = self.root.parent / "index.sqlite"
        self.write("machine.json", {"id": "example", "short": "Example"})

    def write(self, name, doc, prefix=""):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(prefix + json.dumps(doc, indent=2))

    def build(self):
        store.build(self.db, local=self.root)
        db = sqlite3.connect(self.db)
        self.addCleanup(db.close)
        return db

    def test_rebuild_keeps_history_and_one_selected_result(self):
        self.write("demo-research.json", [sample("old.gguf")])
        self.write("pinned/demo-research.json", [sample()], "progress\n")
        self.write("history-abc/demo-research.json", [sample("archived.gguf")])
        db = self.build()
        first = self.db.read_bytes()
        self.build()
        self.assertEqual(first, self.db.read_bytes())
        self.assertEqual(db.execute("select count(*) from runs").fetchone()[0], 3)
        self.assertEqual(
            db.execute("select count(*) from coding_trials").fetchone()[0], 3
        )
        self.assertEqual(
            db.execute(
                "select weights,utc,time_source from run_history where selected"
            ).fetchone(),
            ("example.gguf", None, "unknown"),
        )
        (self.root / "pinned/demo-research.json").unlink()
        with patch.dict(os.environ, BENCH_RESULTS_DB=str(self.db)):
            self.assertEqual(report.load_from(self.root, "demo-research"), [sample()])
            self.assertEqual(len(list(store.coding_rows(self.root))), 3)

    def test_invalid_import_does_not_replace_snapshot(self):
        self.write("demo-research.json", [sample()])
        self.build()
        original = self.db.read_bytes()
        for bad in [
            dict(sample(), passed=1),
            dict(sample(), target="another"),
            dict(sample(), results={"other": ["pass"] * 3}),
            dict(sample(), results={"rhel10_nfs": ["http_error", "pass", "pass"]}),
        ]:
            self.write("demo-research.json", [bad])
            with self.assertRaises(ValueError):
                store.build(self.db, local=self.root)
            self.assertEqual(original, self.db.read_bytes())

    def test_scenarios_use_breadth_then_date_and_preserve_history(self):
        for name, n, day in [("a", 2, 3), ("b", 2, 1), ("c", 1, 4)]:
            self.write(
                f"concurrency/{name}.json",
                {
                    "target": "demo",
                    "date": f"2026-05-0{day} 15:15",
                    "levels": [{"level": i + 1} for i in range(n)],
                },
            )
        db = self.build()
        self.assertEqual(
            db.execute("select path,utc from run_history where selected").fetchone(),
            ("concurrency/a.json", None),
        )
        self.assertEqual(
            db.execute("select count(*) from run_history").fetchone()[0], 3
        )

    def test_dates_keep_precision_and_offset(self):
        self.assertEqual(
            store.timestamp({"date": "2026-01-02 13:14"}, Path("x")),
            ("2026-01-02 13:14", None, "date"),
        )
        self.assertEqual(
            store.timestamp({"started_at": "2026-01-02T10:00:00-05:00"}, Path("x"))[1],
            "2026-01-02T15:00:00+00:00",
        )
        self.assertEqual(
            store.timestamp({}, Path("x-20260102-123456.json"))[1:], (None, "filename")
        )
        self.assertTrue(
            json.loads(bench.result_json([{}]))[0]["finished_at"].endswith("+00:00")
        )

    def test_link_and_wrong_outcomes_are_not_slow_answers(self):
        cell = {"outcomes": ["link_error"] * 20, "n": 20, "fast": 0}
        self.assertTrue(report.framing_all_invalid(cell))
        self.assertEqual(report.framing_fast_denom(cell), (0, 0))
        cell = {
            "outcomes": [
                "link_error",
                "slow",
                "fast",
                "wrong_on_large",
                "wrong",
                "compile_error",
            ],
            "n": 6,
            "fast": 1,
        }
        self.assertEqual(report.framing_fast_denom(cell), (1, 2))

    def test_dashboard_and_compressed_snapshot(self):
        self.write("demo-research.json", [sample()])
        self.build()
        dest = self.root.parent / "downloads"
        dashboard(self.db, dest)
        self.assertEqual(
            gzip.decompress((dest / "results.sqlite.gz").read_bytes()),
            self.db.read_bytes(),
        )
        with (dest / "missing.csv").open() as handle:
            missing = {row["suite"] for row in csv.DictReader(handle)}
        self.assertIn("ceval", missing)
        self.assertNotIn("research", missing)
        self.assertIn("results.sqlite.gz", (dest / "index.html").read_text())

    def test_mixed_core_weights_block_publication(self):
        self.write("demo-research.json", [sample()])
        self.write("demo-ceval.json", [sample("another.gguf")])
        with self.assertRaisesRegex(ValueError, "Mixed coding weights"):
            self.build()

    def test_partial_archive_and_unusable_quality_do_not_count(self):
        self.write("history-abc/demo-research.json", [sample()])
        (self.root / "history-abc/demo-ceval.json").write_text("incomplete")
        self.write(
            "demo-quality.json",
            [{"target": "demo", "case": "quality", "results": {"arith": False}}],
        )
        db = self.build()
        self.assertEqual(
            db.execute(
                "select count(*) from artifacts where kind='partial'"
            ).fetchone()[0],
            1,
        )
        self.assertEqual(db.execute("select count(*) from coverage").fetchone()[0], 0)
