"""Load V2 evidence separately, including partial runs and older revisions."""

from datetime import datetime
import hashlib, math
from operations_core import strict_json
from .audit import audit
from .core import catalogue, encode
from .runner import revision, measured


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


def insert(db, d, path, sha, tasks, version):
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
        if (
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
            if "length" in a["finish"]:
                if g["score"] != 0:
                    raise ValueError("scored truncated response")
            elif t.suite in ("research", "enterprise", "operations"):
                if measured(t, a["answers"], None) != g:
                    raise ValueError("incorrect structured score")
            elif not c.get("grader_image"):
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
