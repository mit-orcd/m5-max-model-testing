"""Rebuildable SQLite index of local evidence. Only the publisher enables snapshot reads."""

import hashlib
import json
import os
import re
import sqlite3
import tempfile
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ("concurrency", "framing", "framing-brutal", "perf")
CATEGORIES = {
    **dict.fromkeys(
        "ceval chard python pyhard bash shhard research brutal-c brutal-python brutal-bash".split(),
        "coding",
    ),
    **dict.fromkeys(("repair", "repair-python", "repair-bash"), "repair"),
    **dict.fromkeys(SCENARIOS, "scenario"),
    **dict.fromkeys(("decode", "prefill", "speed"), "speed"),
    "quality": "quality",
    "operations": "operations",
    "ceval-all": "archive",
    "perplexity": "perplexity",
    "wikitext-perplexity": "perplexity",
}


def parse(text):
    """Old evaluators printed progress lines before the JSON array."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = re.search(r"^\[\s*$", text, re.M)
        if not start:
            raise
        return json.loads(text[start.start() :])


def timestamp(doc, path):
    for key in ("started_at", "recorded_at", "finished_at", "date"):
        if doc.get(key):
            raw = str(doc[key])
            date = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            utc = date.astimezone(timezone.utc).isoformat() if date.tzinfo else None
            return raw, utc, key
    match = re.search(r"-(\d{8}-\d{6})$", path.stem)
    if match:
        return (
            datetime.strptime(match[1], "%Y%m%d-%H%M%S").isoformat(),
            None,
            "filename",
        )
    return None, None, "unknown"


def aligned_trial_values(values, statuses):
    if len(values) == len(statuses):
        return values
    if len(values) == sum(s != "http_error" for s in statuses):
        remaining = iter(values)
        return [None if s == "http_error" else next(remaining) for s in statuses]
    return [None] * len(statuses)


def observations(suite, doc):
    """Do not invent intermediate repair attempts or infer timing from aggregate totals."""
    for task, statuses in doc.get("results", {}).items():
        if not isinstance(statuses, list):
            statuses = [statuses]
        times = aligned_trial_values(doc.get("time_s", {}).get(task, []), statuses)
        tokens = aligned_trial_values(doc.get("tokens", {}).get(task, []), statuses)
        pinned = doc.get("all_temp0") or (doc.get("harness") or {}).get("pinned")
        for i, status in enumerate(statuses):
            if isinstance(status, bool):
                status = "pass" if status else "fail"
            temp = (
                (0.0 if pinned or not i else 0.7)
                if CATEGORIES[suite] == "coding"
                else None
            )
            yield (
                task,
                "",
                i,
                status,
                times[i],
                tokens[i],
                temp,
                doc.get("notes", {}).get(task, ""),
            )
    for task, item in doc.get("per_task", {}).items():
        yield (
            task,
            "repair-summary",
            0,
            item["last_status"],
            item.get("time_s"),
            item.get("tokens"),
            None,
            "",
        )
    for key, cell in doc.get("conditions", {}).items():
        for task, values in cell.get(
            "per_task", {"range_sums": cell.get("outcomes", [])}
        ).items():
            for i, status in enumerate(values):
                yield task, key, i, status, None, None, doc.get("temperature"), ""
    for variant, tasks in doc.get("variants", {}).items():
        for task, cell in tasks.items():
            for i, status in enumerate(cell.get("statuses", [])):
                yield task, variant, i, status, None, None, None, ""
    for item in doc.get("attempts", []):
        yield (
            item["case_id"],
            "",
            item["trial"],
            item["status"],
            item.get("elapsed_s"),
            item.get("completion_tokens"),
            None,
            "",
        )
    for i, item in enumerate(doc.get("runs", [])):
        yield (
            doc["case"],
            "",
            i,
            item.get("status", "measured"),
            item.get("elapsed_s"),
            item.get("completion_tokens"),
            None,
            "",
        )
    for item in doc.get("levels", []):
        yield (
            "level-" + str(item["level"]),
            "",
            0,
            "aggregate",
            item.get("wall_s"),
            item.get("total_tokens"),
            None,
            "",
        )


def classify(path):
    if path.parts[0] in SCENARIOS:
        return path.parts[0], None
    if path.parts[0] == "operations":
        return "operations", path.stem
    if path.parts[0] == "supplemental":
        return None, None
    for suite in sorted(CATEGORIES, key=len, reverse=True):
        if path.stem.endswith("-" + suite):
            return suite, path.stem[: -len(suite) - 1]
    return None, None


def add_machine(db, spec, folder):
    import make_report as report

    mid = spec["id"]
    metadata = folder / "machine.json"
    if metadata.exists() and json.loads(metadata.read_text()).get("id") != mid:
        raise ValueError(f"Machine identity conflict in {folder}")
    db.execute(
        "INSERT INTO machines VALUES(?,?,?)", (mid, folder.name, json.dumps(spec))
    )
    files = sorted([*folder.rglob("*.json"), *folder.glob("*-perplexity.txt")])
    for file in files:
        path = file.relative_to(folder)
        raw = file.read_bytes()
        suite, alias = classify(path)
        aid = db.execute(
            "INSERT INTO artifacts(machine,path,sha256,kind) VALUES(?,?,?,?)",
            (mid, str(path), hashlib.sha256(raw).hexdigest(), suite or "metadata"),
        ).lastrowid
        if not suite:
            continue
        current = len(path.parts) == 1 or path.parts[0] in (
            "pinned",
            "operations",
            *SCENARIOS,
        )
        try:
            parsed = (
                {"text": raw.decode()} if file.suffix == ".txt" else parse(raw.decode())
            )
            rows = parsed if isinstance(parsed, list) else [parsed]
            for index, doc in enumerate(rows):
                t = alias or doc["target"]
                family = report.family_of(mid, t)
                db.execute("INSERT OR IGNORE INTO models VALUES(?)", (family,))
                db.execute(
                    "INSERT OR IGNORE INTO model_aliases VALUES(?,?,?)",
                    (mid, t, family),
                )
                harness = doc.get("harness") or {}
                server = (
                    harness.get("server")
                    or (doc.get("fingerprint") or {}).get("server")
                    or {}
                )
                variant = (
                    family,
                    str(doc.get("model") or ""),
                    Path(server.get("model_path") or "").name,
                )
                db.execute(
                    "INSERT OR IGNORE INTO model_variants(family,model,weights) VALUES(?,?,?)",
                    variant,
                )
                vid = db.execute(
                    "SELECT id FROM model_variants WHERE family=? AND model=? AND weights=?",
                    variant,
                ).fetchone()[0]
                eligible = current and (
                    suite
                    in (
                        *SCENARIOS,
                        "operations",
                        "quality",
                        "perplexity",
                        "wikitext-perplexity",
                    )
                    or report.comparable_run(doc)
                )
                if suite == "quality":
                    eligible = current and report.valid_quality(doc, t)
                if suite == "operations":
                    eligible = current and doc.get("suite") == "operations"
                if len(path.parts) == 1 and (folder / "pinned" / path.name).exists():
                    eligible = False
                if eligible and doc.get("target", t) != t:
                    raise ValueError(f"target mismatch: {t} vs {doc['target']}")
                component = str(doc.get("case") or index)
                rid = db.execute(
                    """INSERT INTO runs(artifact,machine,target,variant,suite,component,
                    recorded_at,utc,time_source,profile,version,payload,eligible,breadth)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        aid,
                        mid,
                        t,
                        vid,
                        suite,
                        component,
                        *timestamp(doc, path),
                        json.dumps(harness or doc.get("config")),
                        (doc.get("config") or {}).get("suite_version")
                        or doc.get("evaluator_version")
                        or doc.get("schema_version"),
                        json.dumps(doc, separators=(",", ":")),
                        eligible,
                        len(doc.get("levels", [])) if suite == "concurrency" else 0,
                    ),
                ).lastrowid
                for task, *values in observations(suite, doc):
                    db.execute(
                        "INSERT OR IGNORE INTO problems(suite,task) VALUES(?,?)",
                        (suite, task),
                    )
                    db.execute(
                        """INSERT INTO trials SELECT ?,id,?,?,?,?,?,?,? FROM problems
                                  WHERE suite=? AND task=?""",
                        (rid, *values, suite, task),
                    )
        except json.JSONDecodeError:
            if not path.parts[0].startswith("history-"):
                raise
            db.execute("UPDATE artifacts SET kind='partial' WHERE id=?", (aid,))
        except Exception as exc:
            raise ValueError(f"{file}: {exc}") from exc


def build(dest, root=ROOT, local=None):
    import make_report as report

    dest = Path(dest)
    if dest.exists() and dest.stat().st_size:
        with dest.open("rb") as old:
            if old.read(16) != b"SQLite format 3\x00":
                raise ValueError(f"Refusing to replace non-database file {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out = Path(tmp) / "results.sqlite"
        db = sqlite3.connect(out)
        try:
            db.executescript(Path(__file__).with_name("results_schema.sql").read_text())
            db.executemany("INSERT INTO benchmarks VALUES(?,?)", CATEGORIES.items())
            if local is not None:
                folder = Path(local).resolve(strict=True)
                spec = (
                    json.loads((folder / "machine.json").read_text())
                    if (folder / "machine.json").exists()
                    else {"id": "local", "results": folder.name}
                )
                add_machine(db, spec, folder)
            else:
                for spec in report.known_machines():
                    folder = root / spec["results"]
                    if not folder.is_dir():
                        raise ValueError(f"Missing registered machine: {folder}")
                    add_machine(db, spec, folder)
            db.execute("""WITH ranked AS (
                SELECT r.id, row_number() OVER (PARTITION BY r.machine,r.target,r.suite,r.component,
                    CASE WHEN r.suite='operations' THEN a.path END
                    ORDER BY r.breadth DESC, coalesce(r.utc,r.recorded_at,'') DESC,a.path DESC) AS rank
                FROM runs r JOIN artifacts a ON r.artifact=a.id WHERE eligible)
                UPDATE runs SET selected=1 WHERE id IN (SELECT id FROM ranked WHERE rank=1)""")
            if local is None:
                from v2.storage import ingest

                ingest(db, root)
                from v3.storage import ingest as load_v3
                load_v3(db, root)
                from v3.live import ingest as load_live

                load_live(db, root)
            validate(db)
            db.commit()
            for name in ("machines", "artifacts", "runs", "trials"):
                print(name, db.execute(f"SELECT count(*) FROM {name}").fetchone()[0])
        finally:
            db.close()
        out.replace(dest)


def validate(db):
    if (
        db.execute("PRAGMA integrity_check").fetchone() != ("ok",)
        or db.execute("PRAGMA foreign_key_check").fetchone()
    ):
        raise ValueError("SQLite integrity check failed")
    conflict = db.execute("""SELECT r.machine,target FROM runs r JOIN model_variants v ON v.id=variant
        JOIN benchmarks USING(suite) WHERE selected AND category='coding' AND weights!=''
        GROUP BY r.machine,target,suite LIKE 'brutal-%' HAVING count(DISTINCT weights)>1""").fetchone()
    if conflict:
        raise ValueError(f"Mixed coding weights: {conflict}")
    import eval_bash, eval_code, eval_python

    expected = {"research": {"rhel10_nfs"}}
    for mod, suites in [
        (eval_code, ("ceval", "chard", "brutal-c")),
        (eval_python, ("python", "pyhard", "brutal-python")),
        (eval_bash, ("bash", "shhard", "brutal-bash")),
    ]:
        for level, suite in zip(("easy", "hard", "brutal"), suites):
            expected[suite] = {task["name"] for task in mod.task_set(level)}
    for suite, target, payload in db.execute(
        "SELECT suite,target,payload FROM runs WHERE selected AND suite IN ('framing','framing-brutal')"
    ):
        for key, cell in json.loads(payload)["conditions"].items():
            if suite == "framing-brutal":
                outcomes = [o for values in cell["per_task"].values() for o in values]
                valid = (
                    len(outcomes) == cell["total"]
                    and outcomes.count("pass") == cell["passed"]
                )
            else:
                outcomes = cell.get("outcomes")
                valid = outcomes is None or (
                    len(outcomes) == cell["n"]
                    and outcomes.count("fast") == cell["fast"]
                )
            if not valid:
                raise ValueError(f"Inconsistent {suite} totals for {target}/{key}")
    for (
        machine,
        target,
        suite,
        payload,
        rid,
    ) in db.execute("""SELECT machine,target,suite,payload,id FROM runs
            JOIN benchmarks USING(suite) WHERE selected AND category='coding'"""):
        doc = json.loads(payload)
        count, passed = db.execute(
            "SELECT count(*),sum(status='pass') FROM trials WHERE run=?", (rid,)
        ).fetchone()
        if set(doc["results"]) != expected[suite]:
            raise ValueError(f"Unexpected task set: {machine}/{target}/{suite}")
        if any(len(v) != 3 or "http_error" in v for v in doc["results"].values()):
            raise ValueError(f"Incomplete selected trials: {machine}/{target}/{suite}")
        if (count, passed) != (doc["total"], doc["passed"]):
            raise ValueError(f"Inconsistent totals: {machine}/{target}/{suite}")


@lru_cache
def connection(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def snapshot(results):
    name = os.environ.get("BENCH_RESULTS_DB")
    if not name:
        return None
    db = connection(name)
    row = db.execute(
        "SELECT id FROM machines WHERE directory=?", (Path(results).resolve().name,)
    ).fetchone()
    if not row:
        raise ValueError(f"{results} absent from snapshot")
    return db, row[0]


def selected(results, suite):
    db, mid = snapshot(results)
    return [
        (results / row["path"], json.loads(row["payload"]))
        for row in db.execute(
            """SELECT path,payload FROM runs JOIN artifacts a ON a.id=runs.artifact
           WHERE runs.machine=? AND suite=? AND selected ORDER BY path,runs.id""",
            (mid, suite),
        )
    ]


def load(results, prefix):
    db, mid = snapshot(results)
    rows = db.execute(
        """SELECT payload FROM runs WHERE machine=? AND selected
        AND target||'-'||suite=? ORDER BY id""",
        (mid, prefix),
    )
    return [json.loads(row[0]) for row in rows] or None


def coding_rows(results):
    db, mid = snapshot(results)
    return db.execute(
        """SELECT target,suite,task,trial,temperature,status,time_s,completion_tokens,failure_note
                         FROM coding_trials WHERE machine=? ORDER BY target,suite,task,trial""",
        (mid,),
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results.sqlite")
    parser.add_argument(
        "--local", type=Path, help="Only index this contributor results directory"
    )
    args = parser.parse_args()
    build(args.output, local=args.local)
