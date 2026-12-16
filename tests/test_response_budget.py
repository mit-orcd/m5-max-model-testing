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

    def test_first_answer_only(self):
        for unit in (
            '{"ok":true}',
            "```python\ndef f(): return 1\n```",
            "def f():\n    return 1",
        ):
            raw = (unit + "\n") * 3
            record = dict(answers=[raw], finish=["length"])
            g = outcome(record, lambda a: dict(passed=a[0].strip() == unit))
            self.assertTrue(g["passed"])
            self.assertEqual(g["loops"][0]["request"], 0)
            self.assertEqual(record["answers"], [raw])
        record = dict(answers=['{"wrong":1}\n' + '{"ok":true}\n' * 3], finish=["stop"])
        self.assertFalse(outcome(record, lambda a: dict(passed="ok" in a[0]))["passed"])
        record["answers"].append("partial")
        record["finish"].append("length")
        self.assertIsNone(outcome(record, None)["passed"])

    def test_loop_without_answer(self):
        for raw in ("0" * 1200, "still thinking " * 100):
            g = outcome(dict(answers=[raw], finish=["repetition"]), None)
            self.assertIsNone(g["passed"])
            self.assertIsNone(g["loops"][0]["cut"])
        for raw in (
            '{"a":[1,1,1,1]}',
            "def f():\n" + "    print(1)\n" * 5,
            "{}{}",
            "junk {}{}{}",
        ):
            self.assertEqual(
                outcome(dict(answers=[raw], finish=["stop"]), lambda a: dict(raw=a[0])),
                dict(raw=raw),
            )

    def test_inconsistent_loop_claim(self):
        from v2.storage import validate_loop

        record = dict(answers=["{}{}{}"], finish=["repetition"])
        record["grade"] = outcome(record, lambda a: dict(passed=True, score=100))
        record["grade"]["loops"][0]["cut"] += 1
        with self.assertRaises(ValueError):
            validate_loop(record, True)

    def test_stop_stream_on_loop(self):
        unit = json.dumps({"answer": "a" * 55})

        def reply(req):
            if req.url.path == "/apply-template":
                return httpx.Response(200, json={"prompt": "q"})
            if req.url.path == "/tokenize":
                return httpx.Response(200, json={"tokens": [1, 2]})
            line = (
                "data: "
                + json.dumps({"choices": [{"delta": {"content": unit}}]})
                + "\n\n"
            )
            return httpx.Response(200, text=line * 10 + "data: invalid\n\n")

        with httpx.Client(transport=httpx.MockTransport(reply)) as client:
            record = generate(client, "http://example/v1", "m", ["q"], context=32768)
        self.assertEqual(record["finish"], ["repetition"])
        self.assertLess(len(record["answers"][0]), 10 * len(unit))
        self.assertTrue(outcome(record, lambda a: dict(passed=a == [unit]))["passed"])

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
            attempt.update(
                answers=['{"x":1}' * 3], finish=["repetition"], prompt_hash="abc"
            )
            attempt["grade"] = outcome(
                attempt, lambda answers: dict(score=100, passed=True)
            )
            prior = dict(
                attempt,
                finish=["length"],
                grade=dict(passed=None, score=None, reason="incomplete"),
            )
            (folder / "results/example.json").write_text(
                encode(
                    dict(config=cfg, records={key: prior}, loop_reruns={key: attempt})
                )
            )
            load_budget(db, root)
            self.assertEqual(
                db.execute("select passed from budget_replays").fetchone(), (None,)
            )
            self.assertEqual(
                db.execute(
                    "select loop_rerun,loop_detected from budget_history"
                ).fetchone(),
                (1, 1),
            )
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
