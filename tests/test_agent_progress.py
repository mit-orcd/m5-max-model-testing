import sqlite3
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from v3.live import check_rounds


class AgentProgress(unittest.TestCase):
    def test_time_includes_failures_and_excludes_open_tasks(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript((SCRIPTS / "results_schema.sql").read_text())
        db.execute(
            "INSERT INTO agent_models VALUES('demo','strix-halo','running',NULL,NULL,NULL)"
        )
        for task, outcomes in enumerate(
            [[1], [0, 1], [None, 0, 1], [0, 0, None], [0, None]]
        ):
            db.execute("INSERT INTO v3_tasks(task) VALUES(?)", (str(task),))
            for n, result in enumerate(outcomes, 1):
                db.execute(
                    "INSERT INTO agent_rounds VALUES('demo',?,?,NULL,?,2,NULL,'{}')",
                    (str(task), n, result),
                )
        self.assertEqual(
            db.execute("SELECT * FROM agent_progress").fetchone(),
            ("demo", 4, 1, 1, 1, 3, 18, 6),
        )

    def test_invalid_grade_or_extra_attempt_is_rejected(self):
        flags = {"functional": True, "boundary": True, "resources": True}
        task = SimpleNamespace(prompt="task")
        row = {
            "round": 1,
            "prompt": "task",
            "elapsed_s": 1,
            "submission": "code",
            "response": {"answers": ["code"]},
            "grade": {"flags": flags, "passed": True, "score": 100},
        }
        check_rounds(task, [row], set(flags))
        with self.assertRaises(ValueError):
            check_rounds(task, [row, row], set(flags))
        row["grade"]["passed"] = False
        with self.assertRaises(ValueError):
            check_rounds(task, [row], set(flags))

    def test_dashboard_filters_complete_models_and_preserves_zero_solves(self):
        from v3.agent_pages import comparisons

        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.executescript((SCRIPTS / "results_schema.sql").read_text())
        db.executescript("""
            INSERT INTO agent_models(model,machine,state)
                VALUES ('alpha','strix-halo','complete'),('beta','strix-halo','running');
            INSERT INTO v3_tasks(task,suite) VALUES ('a','c'),('b','python');
            INSERT INTO agent_rounds VALUES
                ('alpha','a',1,NULL,0,2,NULL,'{}'),
                ('alpha','a',2,NULL,1,3,NULL,'{}'),
                ('alpha','b',1,NULL,0,2,NULL,'{}'),
                ('alpha','b',2,NULL,0,2,NULL,'{}'),
                ('alpha','b',3,NULL,0,2,NULL,'{}'),
                ('beta','a',1,NULL,1,1,NULL,'{}');
        """)
        html = comparisons(
            db, db.execute("SELECT * FROM agent_progress WHERE finished=2").fetchall()
        )
        self.assertNotIn("beta", html)
        self.assertIn("50.0%", html)
        self.assertIn("11.0 s", html)
        self.assertIn('data-suite="python" hidden', html)
        self.assertIn("No solves", html)
        self.assertIn("5.0 s", html)
        self.assertIn("100.0%", html)

    def test_pause_replaces_running_status(self):
        import tempfile
        from v3.agent_pages import publish

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "v3").mkdir()
            path = folder / "results.sqlite"
            db = sqlite3.connect(path)
            db.executescript((SCRIPTS / "results_schema.sql").read_text())
            db.execute(
                "INSERT INTO agent_models(model,machine,state) VALUES('sample','strix-halo','paused')"
            )
            db.commit()
            db.close()
            publish(path, folder)
            html = (folder / "v3/agent.html").read_text()
            self.assertIn("Campaign paused", html)
            self.assertNotIn("Running at last update", html)
            self.assertIn("december-2026.md", html)
