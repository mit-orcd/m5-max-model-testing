"""Load V2 evidence separately, including partial runs and older revisions."""

from datetime import datetime
import hashlib, math
from operations_core import strict_json
from .audit import audit
from .core import catalogue, encode
from .budget import outcome, loop_evidence
from .runner import revision, measured


def validate_loop(a, current):
    grade = a["grade"]
    if current or "loops" in grade or "repetition" in a["finish"]:
        evidence = loop_evidence(a)
        if grade.get("loops", []) != evidence or any(
            f == "repetition" and not any(hit["request"] == i for hit in evidence)
            for i, f in enumerate(a["finish"])
        ):
            raise ValueError("Inconsistent repetition evidence")
        expected = outcome(a, lambda _: {"graded": True})
        if not expected.get("graded") and expected != grade:
            raise ValueError("Scored incomplete response")
        return not expected.get("graded")
    return "length" in a["finish"]


def timestamp(s):
    v = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if v.tzinfo is None:
        raise ValueError("V2 timestamps require offsets")
    return s


def ingest(db, root):
    tasks = catalogue()
    version = revision(tasks)
    for t in tasks.values():
        db.execute(
            "INSERT INTO v2_tasks VALUES(?,?,?,?,?,?,?,?,?)",
            (
                t.id,
                t.suite,
                t.name,
                t.tier,
                t.fingerprint,
                t.prompt,
                t.checks.get("early"),
                t.checks.get("family"),
                t.checks.get("variant"),
            ),
        )
    audit(db)
    for path in sorted((root / "data/v2-runs").glob("**/*.json")):
        raw = path.read_bytes()
        d = strict_json(raw.decode())
        try:
            insert(
                db,
                d,
                path.relative_to(root).as_posix(),
                hashlib.sha256(raw).hexdigest(),
                tasks,
                version,
            )
        except Exception as exc:
            raise ValueError(f"{path}: {exc}") from exc

    load_budget(db, root)


def insert(db, d, path, sha, tasks, version):
    store_errors(db, d, path)
    c = d["config"]
    current = c["revision"] == version
    total = c["trials"]
    if (
        d["version"] != 2
        or type(total) != int
        or total <= 0
        or not c["tasks"]
        or len(set(c["tasks"])) != len(c["tasks"])
    ):
        raise ValueError("invalid configuration")
    if current and set(c["tasks"]) - set(tasks):
        raise ValueError("unknown problem")
    if type(d["complete"]) != bool or (
        d["complete"] and len(d["attempts"]) != total * len(c["tasks"])
    ):
        raise ValueError("inconsistent completion flag")
    if not all(
        isinstance(c[k], str) and c[k].strip()
        for k in ["target", "machine", "weights", "runtime", "model", "revision"]
    ):
        raise ValueError("incomplete identity")
    if c["temperature"] != 0 or c["seed"] != 42:
        raise ValueError("incorrect profile")
    rid = hashlib.sha256(encode([c, d["started_at"]]).encode()).hexdigest()
    db.execute(
        "INSERT INTO v2_runs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            rid,
            c["machine"],
            c["target"],
            c["model"],
            c["weights"],
            c["runtime"],
            timestamp(d["started_at"]),
            timestamp(d["finished_at"]) if d["complete"] else None,
            encode(c),
            d["complete"],
            current,
            path,
            sha,
        ),
    )
    for a in d["attempts"]:
        name = a["id"]
        g = a["grade"]
        if (
            name not in c["tasks"]
            or type(a["trial"]) != int
            or not 0 <= a["trial"] < total
            or not math.isfinite(a["seconds"])
            or a["seconds"] < 0
        ):
            raise ValueError("bad trial")
        incomplete = validate_loop(a, current) and {
            k: v for k, v in g.items() if k != "loops"
        } == {
            "passed": None,
            "score": None,
            "reason": "incomplete",
        }
        if not incomplete and (
            type(g["passed"]) != bool
            or not math.isfinite(g["score"])
            or g["passed"] != (g["score"] == 100)
        ):
            raise ValueError("bad grade")
        if current:
            t = tasks[name]
            if a["fingerprint"] != t.fingerprint:
                raise ValueError("task fingerprint mismatch")
            if len(a["answers"]) != (2 if t.suite == "operations" else 1) or len(
                a["answers"]
            ) != len(a["finish"]):
                raise ValueError("missing response")
            if t.suite in ("research", "enterprise", "operations"):
                if outcome(a, lambda answers: measured(t, answers, None)) != g:
                    raise ValueError("incorrect structured score")
            elif not incomplete and not c.get("grader_image"):
                raise ValueError("missing grading environment")
        db.execute(
            "INSERT INTO v2_attempts VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                rid,
                name,
                a["trial"],
                a["fingerprint"],
                timestamp(a["started_at"]),
                a["seconds"],
                g["passed"],
                g["score"],
                encode(g),
                encode(a["answers"]),
                encode(a["finish"]),
                encode(a["usage"]) if "usage" in a else None,
            ),
        )


def load_budget(db, root):
    from .core import digest

    folder = root / "data/budget"
    if not (folder / "plan.json").is_file():
        return
    items = {}
    for spec in strict_json((folder / "plan.json").read_text()):
        key = spec.pop("key")
        if digest(encode(spec)) != key:
            raise ValueError("Recovery plan mismatch")
        items[key] = spec
        if spec["version"] == 1:
            source = db.execute(
                """SELECT 1 FROM artifacts a JOIN runs r ON r.artifact=a.id JOIN trials t ON t.run=r.id JOIN problems p ON p.id=t.problem
             WHERE a.sha256=? AND r.machine=? AND r.target=? AND r.suite=? AND p.task=? AND t.trial=? AND t.condition=? AND t.status='truncated'""",
                tuple(
                    spec[k]
                    for k in (
                        "source",
                        "machine",
                        "target",
                        "suite",
                        "task",
                        "trial",
                        "condition",
                    )
                ),
            ).fetchone()
        else:
            source = db.execute(
                """SELECT 1 FROM v2_attempts a JOIN v2_runs r ON r.id=a.run WHERE a.run=? AND r.machine=? AND r.target=? AND a.task=? AND a.trial=? AND a.fingerprint=? AND json_extract(a.grade,'$.reason')='truncated'""",
                tuple(
                    spec[k]
                    for k in (
                        "source",
                        "machine",
                        "target",
                        "task",
                        "trial",
                        "fingerprint",
                    )
                ),
            ).fetchone()
        if not source:
            raise ValueError("Missing original trial " + key)
        db.execute(
            "INSERT INTO budget_plan VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                key,
                *(
                    spec[k]
                    for k in (
                        "version",
                        "machine",
                        "target",
                        "suite",
                        "task",
                        "trial",
                        "condition",
                        "source",
                    )
                ),
                encode(spec),
            ),
        )
    for path in sorted((folder / "results").glob("*.json")):
        d = strict_json(path.read_text())
        cfg = d["config"]
        if (
            cfg["machine"] != "strix-halo"
            or cfg["limit"] != 32768
            or not cfg["grader_image"]
            or not cfg["weights"]
        ):
            raise ValueError("Bad replay identity")
        reruns = d.get("loop_reruns", {})
        for table, records in (
            ("budget_replays", d["records"]),
            ("budget_loop_reruns", reruns),
        ):
            for key, a in records.items():
                if records is reruns:
                    prior = d["records"].get(key)
                    if (
                        not prior
                        or not loop_evidence(prior)
                        or prior["prompt_hash"] != a["prompt_hash"]
                    ):
                        raise ValueError("Loop retry lacks matching original")
                i = items[key]
                if i["target"] != cfg["target"] or not math.isfinite(a["seconds"]):
                    raise ValueError("Bad replay target or duration")
                n = 2 if i["suite"] == "operations" and i["version"] == 2 else 1
                if any(len(a[k]) != n for k in ("answers", "usage", "finish")):
                    raise ValueError("Incomplete recovery evidence")
                g = a["grade"]
                if validate_loop(a, records is reruns):
                    if {k: v for k, v in g.items() if k != "loops"} != {
                        "passed": None,
                        "score": None,
                        "reason": "incomplete",
                    }:
                        raise ValueError("Bad incomplete grade")
                elif type(g["passed"]) != bool or not 0 <= g["score"] <= 100:
                    raise ValueError("Bad grade")
                db.execute(
                    f"INSERT INTO {table} VALUES(?,?,?,?,?,?,?,?)",
                    (
                        key,
                        cfg["machine"],
                        timestamp(a["started_at"]),
                        a["seconds"],
                        g["passed"],
                        g["score"],
                        encode(cfg),
                        encode(a),
                    ),
                )
        store_errors(db, d, path.relative_to(root).as_posix())


def store_errors(db, d, path):
    for idx, error in enumerate(d.get("errors", [])):
        db.execute(
            "INSERT INTO budget_errors VALUES(?,?,?)", (path, idx, encode(error))
        )
