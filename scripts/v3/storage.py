"""Freeze a replay cohort. Indexing never executes model answers."""

import argparse, gzip, json, sqlite3
from pathlib import Path
from v2.core import ROOT, digest, encode
from v2.storage import timestamp
from .inventory import inventory
from .rubric import build, payload, score, WEIGHTS


def definition(tasks):
    worker = Path(__file__).with_name("worker.py").read_text()
    return {
        k: digest(encode([payload(k, t), worker, WEIGHTS])) for k, t in tasks.items()
    }


def pack(db, files, dest, host):
    tasks = build()
    rows = [list(x) for x, _ in inventory(db, ROOT, tasks)]
    expected = {r[-1]: r[4] for r in rows}
    graded = {}
    revisions = definition(tasks)
    for file in files:
        for line in file.read_text().splitlines():
            r = json.loads(line)
            k = r["task"]
            if expected.get(r["key"]) != k:
                raise ValueError("Unknown task or source")
            if set(r["flags"]) != set(payload(k, tasks[k])["cases"]) | {"resources"}:
                continue
            if r.get("revision", revisions[k]) != revisions[k]:
                raise ValueError("Wrong grader revision")
            score(r["flags"])
            if r["key"] in graded:
                raise ValueError("Duplicate result")
            graded[r["key"]] = r
    if set(expected) != set(graded):
        raise ValueError(f"Missing {len(set(expected) - set(graded))} results")
    doc = dict(
        version=3,
        host=host,
        definitions=revisions,
        sources=sorted(rows),
        grades=[graded[k] for k in sorted(graded)],
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(gzip.compress(encode(doc).encode(), mtime=0))
    print(len(rows), "saved answers,", len(graded), "distinct task/source pairs")


def ingest(db, root):
    path = root / "data/v3/replay.json.gz"
    if not path.exists():
        return
    d = json.loads(gzip.decompress(path.read_bytes()))
    tasks = build()
    definitions = definition(tasks)
    if d["version"] != 3 or d["definitions"] != definitions:
        raise ValueError(
            "V3 grader changed. Archive this cohort before changing the rubric."
        )
    dims = {}
    for k, t in tasks.items():
        dims[k] = set(payload(k, t)["cases"]) | {"resources"}
        db.execute(
            "INSERT INTO v3_tasks VALUES(?,?,?,?,?)",
            (k, k.split("-", 1)[0], definitions[k], t.prompt, encode(sorted(dims[k]))),
        )
    for r in d["grades"]:
        k = r["task"]
        if set(r["flags"]) != dims[k] or not r["image"].startswith("sha256:"):
            raise ValueError("Invalid replay metadata")
        points, ready = score(r["flags"])
        db.execute(
            "INSERT INTO v3_grades VALUES(?,?,?,?,?,?,?,?)",
            (
                r["key"],
                k,
                timestamp(r["at"]),
                d["host"],
                r["image"],
                points,
                ready,
                encode(r["flags"]),
            ),
        )
    if {r[-1] for r in d["sources"]} != {r["key"] for r in d["grades"]}:
        raise ValueError("Incomplete source set")
    actual = {tuple(item) for item, _ in inventory(db, root, tasks)}
    if any(tuple(row) not in actual for row in d["sources"]):
        raise ValueError("Saved source or historical grade changed")
    db.executemany("INSERT INTO v3_sources VALUES(?,?,?,?,?,?,?,?)", d["sources"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--host", required=True)
    p.add_argument("--output", type=Path, default=ROOT / "data/v3/replay.json.gz")
    args = p.parse_args()
    pack(sqlite3.connect(ROOT / "results.sqlite"), args.files, args.output, args.host)
