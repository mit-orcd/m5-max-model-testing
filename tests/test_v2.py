import json
import sqlite3
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from v2 import runner, storage, audit, pages
from v2.core import ROOT, COUNTS, catalogue, grade, encode, equivalent


class VersionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = catalogue()
        cls.ops = [t for t in cls.tasks.values() if t.suite == "operations"]

    def test_repeatable(self):
        self.assertEqual(Counter(t.suite for t in self.tasks.values()), COUNTS)
        self.assertEqual(runner.revision(self.tasks), runner.revision(catalogue()))
        self.assertEqual(
            Counter(t.checks["variant"] for t in self.ops),
            dict(incident=40, normal=40, unknown=40),
        )
        self.assertEqual(len({t.checks["family"] for t in self.ops}), 40)
        self.assertEqual(
            [pages.band(p) for p in [0.9, 0.7, 0.4, 0.15, 0.05, 0]], list(pages.TIERS)
        )

    def test_evidence(self):
        for t in self.ops:
            self.assertIn("Assess only at 10:00", t.checks["early"])
            self.assertNotRegex(t.checks["early"], r"\n[0-9a-f]{12} (?:11|12):")
            key = json.loads(t.reference)
            for k, v in [
                ("action", "bogus"),
                ("recovery", "bogus"),
                ("early_status", "wrong"),
                ("evidence", []),
                ("value", True),
            ]:
                with self.subTest(task=t.id, field=k):
                    self.assertFalse(grade(t, encode({**key, k: v}))["passed"])
            self.assertFalse(
                runner.measured(t, ['{"status":"unknown"}', t.reference], None)[
                    "passed"
                ]
            )

    def test_replay_contract(self):
        for t in self.ops:
            early = t.checks["early"]
            self.assertNotIn(" -> ", early)
            self.assertNotIn("early_status", early)
            for status in ("normal", "actionable", "unknown"):
                self.assertIn(encode({"status": status}), early)
            self.assertIn("12 hexadecimal characters", t.prompt)
            late = json.loads(t.reference)
            status = late.pop("early_status")
            self.assertTrue(
                runner.measured(t, [encode({"status": status}), encode(late)], None)[
                    "passed"
                ]
            )
            self.assertFalse(
                runner.measured(
                    t,
                    [
                        encode(
                            {"status": status + ", gather_evidence, verify_missing"}
                        ),
                        encode(late),
                    ],
                    None,
                )["passed"]
            )
            late["evidence"][0] += " 09:00 node-44"
            self.assertFalse(
                runner.measured(t, [encode({"status": status}), encode(late)], None)[
                    "passed"
                ]
            )

    def test_budget_and_checkpoint(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(runner.httpx, "Client") as client,
            patch.object(runner, "isolated") as grade_worker,
        ):
            p = Path(tmp) / "test.json"
            tasks = [t.id for t in self.tasks.values() if t.suite == "enterprise"][:2]
            args = SimpleNamespace(
                machine="example",
                target="test",
                model="demo",
                weights="x",
                runtime="y",
                trials=1,
                task=tasks,
                first_task=[tasks[-1]],
                checkpoint_after=1,
                suite=None,
                api_key_env=None,
                timeout=1200,
                max_tokens=4096,
                base_url="http://localhost/v1",
                output=p,
            )
            client.return_value.__enter__.return_value.post.return_value.json.return_value = {
                "usage": {"completion_tokens": 4096},
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {
                            "content": "",
                            "reasoning_content": "private trace",
                        },
                    }
                ],
            }
            runner.run(args)
            self.assertFalse(json.loads(p.read_text())["complete"])
            runner.run(args)
            d = json.loads(p.read_text())
            self.assertTrue(d["complete"])
            self.assertEqual([a["id"] for a in d["attempts"]], tasks[::-1])
            self.assertNotIn("private trace", p.read_text())
            self.assertEqual(d["attempts"][0]["usage"][0]["reasoning_chars"], 13)
            self.assertEqual(d["attempts"][0]["grade"]["reason"], "incomplete")
            grade_worker.assert_not_called()

    def test_strict(self):
        for name, text in [
            ("arith", "1408"),
            ("follow", "infrared"),
            ("json", '{"a":true}'),
            ("json", '{"a":0,"a":1}'),
            ("code", "s[:]"),
            ("primes", "2,3,5,7,11,13"),
        ]:
            self.assertFalse(audit.quality(name, text))
        for s in ("s[::-1]", "''.join(reversed(s))"):
            self.assertTrue(audit.quality("code", s))
        self.assertTrue(equivalent([{"x": 1.0}], [{"x": 1}]))
        self.assertFalse(equivalent([True], [1]))
        sql = next(t for t in self.tasks.values() if t.suite == "sql")
        self.assertFalse(grade(sql, "SELECT 1")["passed"])
        self.assertTrue(grade(sql, sql.reference)["passed"])

    def test_replay_and_publication(self):
        t = self.ops[0]
        late = json.loads(t.reference)
        early = {"status": late.pop("early_status")}
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(runner.httpx, "Client") as client,
        ):
            root = Path(tmp)
            args = SimpleNamespace(
                machine="example",
                target="test",
                model="demo",
                weights="x",
                runtime="y",
                trials=1,
                task=[t.id],
                suite=None,
                api_key_env=None,
                timeout=1200,
                max_tokens=4096,
                base_url="http://localhost/v1",
                output=root / "data/v2-runs/demo.json",
            )
            post = client.return_value.__enter__.return_value.post

            def response(value):
                m = Mock()
                m.json.return_value = {
                    "model": "demo",
                    "choices": [
                        {"message": {"content": encode(value)}, "finish_reason": "stop"}
                    ],
                }
                return m

            post.side_effect = [response(early), response(late)]
            runner.run(args)
            runner.run(args)
            self.assertEqual(
                [
                    c.kwargs["json"]["messages"][0]["content"]
                    for c in post.call_args_list
                ],
                [t.checks["early"], t.prompt],
            )
            args.weights = "different"
            with self.assertRaises(ValueError):
                runner.run(args)
            dbpath = root / "db"
            db = sqlite3.connect(dbpath)
            self.addCleanup(db.close)
            db.executescript((ROOT / "scripts/results_schema.sql").read_text())
            db.execute("INSERT INTO machines VALUES('example','x','{}')")
            storage.ingest(db, root)
            self.assertEqual(
                db.execute(
                    "select attempts,passes,current_revision from v2_history"
                ).fetchone(),
                (1, 1, 1),
            )
            self.assertEqual(
                db.execute("select count(*) from v2_missing").fetchone()[0], 299
            )
            db.commit()
            pages.publish(dbpath, root)
            html = (root / "v2/index.html").read_text()
            self.assertIn("1 solved of 1 attempted", html)
            self.assertEqual(html.count("<details "), 300)
            self.assertIn("Subset", html)
            doc = json.loads(args.output.read_text())
            doc["attempts"][0]["answers"][1] = "{}"
            doc["started_at"] = "2026-01-02T00:00:00Z"
            with self.assertRaisesRegex(ValueError, "incorrect structured score"):
                storage.insert(
                    db, doc, "tampered", "fake", self.tasks, runner.revision(self.tasks)
                )
