import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from publish_results import pages_snapshot


class PagesScopeTests(unittest.TestCase):
    def test_public_copy_keeps_shared_grades_without_v2_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "local.sqlite"
            public = Path(tmp) / "public.sqlite"
            db = sqlite3.connect(source)
            db.executescript((SCRIPTS / "results_schema.sql").read_text())
            db.executescript("""
                INSERT INTO v2_runs(id,config) VALUES ('old','{}');
                INSERT INTO budget_plan(key,version) VALUES ('a',1),('b',2);
                INSERT INTO budget_replays(key) VALUES ('a'),('b');
                INSERT INTO budget_loop_reruns(key) VALUES ('b');
                INSERT INTO v3_tasks(task) VALUES ('code');
                INSERT INTO v3_grades(key,task) VALUES ('shared','code'),('old','code');
                INSERT INTO v3_sources(cohort,key,task) VALUES
                    ('V1 direct','shared','code'),('V2 direct','shared','code'),
                    ('V2 recovery','old','code');
            """)
            db.close()
            original = source.read_bytes()
            pages_snapshot(source, public)
            self.assertEqual(source.read_bytes(), original)
            db = sqlite3.connect(public)
            try:
                for table, column, expected in [
                    ("v2_runs", "id", []),
                    ("budget_replays", "key", [("a",)]),
                    ("budget_loop_reruns", "key", []),
                    ("v3_sources", "cohort", [("V1 direct",)]),
                    ("v3_grades", "key", [("shared",)]),
                ]:
                    self.assertEqual(
                        db.execute(f"SELECT {column} FROM {table}").fetchall(), expected
                    )
            finally:
                db.close()
