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
