"""Ingest live coding sessions without executing submitted programs."""

import json
import math
import re

from v2.core import digest, encode
from v2.storage import timestamp

from .agent import prompt_for
from .rubric import build, score


def check_rounds(task, rounds, dimensions):
    if not 1 <= len(rounds) <= 3:
        raise ValueError("Invalid round count")
    solved = False
    for i, row in enumerate(rounds):
        grade = row["grade"]
        if (
            solved
            or row["round"] != i + 1
            or row["prompt"] != prompt_for(task, rounds[:i])
        ):
            raise ValueError("Broken feedback history")
        if not math.isfinite(row["elapsed_s"]) or row["elapsed_s"] < 0:
            raise ValueError("Invalid elapsed time")
        if grade["passed"] is None:
            if grade.get("reason") != "incomplete" or grade["score"] is not None:
                raise ValueError("Invalid incomplete answer")
        elif set(grade["flags"]) != dimensions or score(grade["flags"]) != (
            grade["score"],
            grade["passed"],
        ):
            raise ValueError("Inconsistent agent score")
        solved = grade["passed"]
        cut = next((x["cut"] for x in grade.get("loops", []) if x.get("cut")), None)
        if row["submission"] != row["response"]["answers"][0][:cut]:
            raise ValueError("Mismatched submission")


def ingest(db, root):
    folder = root / "data/v3/amd"
    if not (folder / "status.json").exists():
        return
    tasks = build()
    revisions = {k: r for k, r in db.execute("SELECT task,fingerprint FROM v3_tasks")}
    dims = {
        k: set(json.loads(d))
        for k, d in db.execute("SELECT task,dimensions FROM v3_tasks")
    }
    for model, state in json.loads((folder / "status.json").read_text()).items():
        if not re.fullmatch("[a-z0-9.-]+", model):
            raise ValueError("Invalid target")
        path = folder / (model + ".json")
        if not path.exists():
            if state == "complete":
                raise ValueError("Missing completed model")
            db.execute(
                "INSERT INTO agent_models VALUES(?,?,?,NULL,NULL,NULL)",
                (model, "strix-halo", state),
            )
            continue
        doc = json.loads(path.read_text())
        meta = json.loads((folder / (model + ".meta.json")).read_text())
        cfg = doc["config"]
        if (
            cfg["profile"] != "v3-agent"
            or cfg["machine"] != "strix-halo"
            or cfg["model"] != model
            or meta["target"] != model
            or not meta["files"]
            or cfg["definitions"] != revisions
            or cfg["temperature"] != 0
            or cfg["seed"] != 42
            or cfg["rounds"] != 3
            or cfg["context"] != 32768
            or cfg["prompts"] != {k: digest(t.prompt) for k, t in tasks.items()}
        ):
            raise ValueError("Wrong model or benchmark settings")
        db.execute(
            "INSERT INTO agent_models VALUES(?,?,?,?,?,?)",
            (
                model,
                cfg["machine"],
                state,
                encode(cfg),
                encode(meta),
                timestamp(doc["started"]),
            ),
        )
        for key, rounds in doc["sessions"].items():
            check_rounds(tasks[key], rounds, dims[key])
            for row in rounds:
                db.execute(
                    "INSERT INTO agent_rounds VALUES(?,?,?,?,?,?,?,?)",
                    (
                        model,
                        key,
                        row["round"],
                        timestamp(row["finished"]),
                        row["grade"]["passed"],
                        row["elapsed_s"],
                        row["response"]["usage"][0]["completion_tokens"],
                        encode(row),
                    ),
                )
        if state == "complete" or "summary" in doc:
            result = db.execute(
                "SELECT finished,first,first+second,solved FROM agent_progress WHERE model=?",
                (model,),
            ).fetchone()
            if not result or tuple(result) != (
                len(tasks),
                *doc["summary"]["solved_by_round"],
            ):
                raise ValueError("Invalid completed summary")
