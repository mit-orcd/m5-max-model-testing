import json, sys, unittest
from pathlib import Path
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from v2.budget import band, generate, outcome, request_limit
from v2.budget_pages import breakdown
from v2.core import ROOT, encode, digest


class BudgetTests(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(
            [band(n) for n in (None, 4096, 4097, 16384, 16385)],
            ["unknown", "within 4K", "over 4K", "over 4K", "above 16K"],
        )
        self.assertEqual(
            breakdown('[{"completion_tokens":3000},{"completion_tokens":3500}]'),
            (6500, None, None, "within 4K"),
        )
        self.assertEqual(breakdown(None), (None, None, None, "unknown"))

    def test_valid_expensive(self):
        for count in (4096, 4097, 16384, 18000):

            def reply(req):
                self.assertEqual(json.loads(req.content)["max_tokens"], 32768)
                return httpx.Response(
                    200,
                    json={
                        "model": "m",
                        "choices": [
                            {"message": {"content": "OK"}, "finish_reason": "stop"}
                        ],
                        "usage": {
                            "completion_tokens": count,
                            "completion_tokens_details": {
                                "reasoning_tokens": count - 1
                            },
                        },
                    },
                )

            with httpx.Client(transport=httpx.MockTransport(reply)) as c:
                r = generate(c, "http://example/v1", "m", ["hello"])
            self.assertTrue(outcome(r, lambda a: a == ["OK"]))
            self.assertEqual(r["usage"][0]["answer_tokens"], 1)
            self.assertEqual(r["usage"][0]["band"], band(count))
            self.assertFalse(outcome(r, lambda a: a == ["wrong"]))

    def test_stream(self):
        def reply(req):
            payload = json.loads(req.content)
            if req.url.path == "/apply-template":
                return httpx.Response(200, json={"prompt": "rendered"})
            if req.url.path == "/tokenize":
                return httpx.Response(200, json={"tokens": [1, 2, 3]})
            self.assertEqual(payload["max_tokens"], 32757)
            chunks = [
                {"choices": [{"delta": {"reasoning_content": "private"}}]},
                {"choices": [{"delta": {"content": "final"}, "finish_reason": "stop"}]},
                {"choices": [], "usage": {"completion_tokens": 12}},
            ]
            return httpx.Response(
                200,
                text="".join("data: " + json.dumps(d) + "\n\n" for d in chunks)
                + "data: [DONE]\n\n",
            )

        with httpx.Client(transport=httpx.MockTransport(reply)) as c:
            r = generate(c, "http://example/v1", "m", ["q"], context=32768)
            self.assertEqual(r["answers"], ["final"])
            self.assertNotIn("private", encode(r))
            self.assertEqual(r["usage"][0]["reasoning_tokens"], 3)
            self.assertEqual(r["usage"][0]["completion_tokens"], 12)
            with self.assertRaises(ValueError):
                request_limit(c, "http://example/v1", [], 32768, 9)
            short = generate(
                c, "http://example/v1", "m", ["q"], context=32768, timeout=0
            )
            self.assertTrue(short["usage"][0]["deadline"])
            self.assertIsNone(outcome(short, None)["passed"])

    def test_plan(self):
        entries = json.loads((ROOT / "data/budget/plan.json").read_text())
        self.assertEqual(len({r["key"] for r in entries}), 704)
        self.assertEqual(sum(i["version"] == 1 for i in entries), 422)
        for entry in entries:
            key = entry.pop("key")
            self.assertEqual(digest(encode(entry)), key)

    def test_recovery_retains_source(self):
        import tempfile, sqlite3
        from v2.storage import load_budget

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "data/budget"
            (folder / "results").mkdir(parents=True)
            db = sqlite3.connect(":memory:")
            self.addCleanup(db.close)
            db.executescript((ROOT / "scripts/results_schema.sql").read_text())
            db.execute("INSERT INTO machines VALUES('strix-halo','amd','{}')")
            db.execute(
                "INSERT INTO v2_runs (id,machine,target,config) VALUES ('original','strix-halo','example','{}')"
            )
            db.execute(
                """INSERT INTO v2_attempts (run,task,trial,fingerprint,grade,passed) VALUES ('original','c-test',0,'fp','{"reason":"truncated"}',0)"""
            )
            spec = dict(
                source="original",
                version=2,
                machine="strix-halo",
                target="example",
                suite="c",
                task="c-test",
                trial=0,
                condition="",
                fingerprint="fp",
            )
            key = digest(encode(spec))
            (folder / "plan.json").write_text(encode([dict(spec, key=key)]))
            cfg = dict(
                machine="strix-halo",
                target="example",
                limit=32768,
                grader_image="sha256:demo",
                weights="example.gguf",
            )
            attempt = dict(
                grade=dict(score=100, passed=True),
                started_at="2026-12-16T12:00:00Z",
                finish=["stop"],
                seconds=24,
                answers=["answer"],
                usage=[{"completion_tokens": 9000}],
            )
            (folder / "results/example.json").write_text(
                encode(dict(config=cfg, records={key: attempt}))
            )
            load_budget(db, root)
            self.assertEqual(
                db.execute("select outcome from budget_history").fetchone(),
                ("recovered",),
            )
            self.assertEqual(
                db.execute("select passed from v2_attempts").fetchone(), (0,)
            )
            self.assertEqual(
                db.execute(
                    "select count(accepted),sum(accepted) from budget_trials"
                ).fetchone(),
                (1, 1),
            )

    def test_incomplete_does_not_disqualify_model(self):
        import sqlite3
        from v2.pages import calibrate

        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript((ROOT / "scripts/results_schema.sql").read_text())
        db.execute("INSERT INTO machines VALUES ('amd','amd','{}')")
        cohort = [dict(target=t, machine="amd") for t in ("a", "b")]
        for target, grades in [("a", [1, None, None]), ("b", [0, 0, 0])]:
            cfg = encode(dict(tasks=list(range(300)), trials=3, max_tokens=32768))
            db.execute(
                "INSERT INTO v2_runs(id,machine,target,current_revision,complete,config) VALUES (?,'amd',?,1,1,?)",
                (target, target, cfg),
            )
            for i, grade in enumerate(grades):
                db.execute(
                    "INSERT INTO v2_attempts(run,task,trial,passed) VALUES (?,'example',?,?)",
                    (target, i, grade),
                )
        db.execute(
            "INSERT INTO v2_attempts(run,task,trial,passed) VALUES ('a','unfinished',0,NULL)"
        )
        self.assertEqual(calibrate(db, cohort), {"example": 0.5})
