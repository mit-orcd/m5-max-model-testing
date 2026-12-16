"""Deterministic chat-completions runner. No credentials are stored in run files."""

import os, subprocess, tempfile, time
from datetime import datetime, timezone
import httpx
from operations_core import strict_json
from .budget import generate, outcome, SOFT, EXTENDED, HARD
from .core import catalogue, grade, digest, encode, ROOT


def now():
    return datetime.now(timezone.utc).isoformat()


def revision(tasks):
    sources = [
        ROOT / "scripts/v2" / name
        for name in (
            "core.py",
            "execution.py",
            "incidents.py",
            "runner.py",
            "budget.py",
            "worker.py",
            "Dockerfile",
        )
    ] + [ROOT / "scripts/operations_core.py"]
    return digest(
        encode([[t.id, t.fingerprint] for t in tasks.values()])
        + "".join(p.read_text() for p in sources)
    )


def combine(task, answers):
    if task.suite != "operations":
        return answers[0]
    early, late = map(strict_json, answers)
    if (
        not isinstance(early, dict)
        or set(early) != {"status"}
        or early["status"] not in ("normal", "actionable", "unknown")
        or not isinstance(late, dict)
        or "early_status" in late
    ):
        raise ValueError("invalid replay response")
    return encode(dict(late, early_status=early["status"]))


def isolated(task, answer, image):
    if task.suite not in ("c", "python", "bash", "maintenance", "sql"):
        return grade(task, answer)
    # The answer never runs on the inference host outside the disposable worker.
    args = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=64",
        "--memory=512m",
        "--cpus=1",
        "--user=65534:65534",
        "--tmpfs=/tmp:rw,exec,nosuid,size=96m,mode=1777",
        image,
    ]
    from dataclasses import asdict

    p = subprocess.run(
        args,
        input=encode([asdict(task), answer]),
        text=True,
        capture_output=True,
        timeout=70,
    )
    if p.returncode:
        raise RuntimeError("Grading worker failed: " + p.stderr[-400:])
    return strict_json(p.stdout)


def measured(task, answers, image):
    try:
        source = combine(task, answers)
    except (ValueError, TypeError, RecursionError):
        return dict(passed=False, score=0, reason="invalid replay response")
    return isolated(task, source, image)


def save(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        f.write(encode(doc) + "\n")
    os.replace(f.name, path)


def run(args):
    tasks = catalogue()
    chosen = [
        t
        for t in tasks.values()
        if (not args.suite or t.suite in args.suite)
        and (not args.task or t.id in args.task)
    ]
    if not chosen or set(args.task or []) - {t.id for t in chosen}:
        raise ValueError("Empty selection or unknown task")
    if args.trials < 1:
        raise ValueError("Trials must be positive")
    first = getattr(args, "first_task", None) or []
    limit = getattr(args, "checkpoint_after", None)
    if set(first) - {t.id for t in chosen} or (limit is not None and limit < 1):
        raise ValueError("Invalid priority task or checkpoint interval")
    chosen.sort(key=lambda t: first.index(t.id) if t.id in first else len(first))
    added = 0
    image = None
    if any(t.suite in ("c", "python", "bash", "maintenance", "sql") for t in chosen):
        image = subprocess.check_output(
            ["docker", "image", "inspect", "--format={{.Id}}", args.image], text=True
        ).strip()
    if not 1 <= args.max_tokens <= HARD:
        raise ValueError("Invalid token limit")
    config = dict(
        soft_tokens=SOFT,
        extended_tokens=EXTENDED,
        context_tokens=getattr(args, "context_tokens", None),
        machine=args.machine,
        target=args.target,
        model=args.model,
        weights=args.weights,
        runtime=args.runtime,
        timeout=args.timeout,
        trials=args.trials,
        tasks=[t.id for t in chosen],
        seed=42,
        temperature=0,
        max_tokens=args.max_tokens,
        grader_image=image,
        revision=revision(tasks),
    )
    path = args.output
    if path.exists():
        doc = strict_json(path.read_text())
        if doc.get("config") != config or doc.get("version") != 2:
            raise ValueError("Different run configuration. Use a new output path.")
    else:
        doc = dict(
            version=2, config=config, started_at=now(), complete=False, attempts=[]
        )
    done = {(a["id"], a["trial"]) for a in doc["attempts"]}
    if doc["complete"] and len(done) == len(chosen) * args.trials:
        return
    headers = {}
    if args.api_key_env:
        headers["Authorization"] = "Bearer " + os.environ[args.api_key_env]
    with httpx.Client(timeout=args.timeout, headers=headers) as client:
        for t in chosen:
            for trial in range(args.trials):
                if (t.id, trial) in done:
                    continue
                prompts = (
                    [t.checks["early"], t.prompt]
                    if t.suite == "operations"
                    else [t.prompt]
                )
                for retry in range(3):
                    started = now()
                    try:
                        record = generate(
                            client,
                            args.base_url,
                            args.model,
                            prompts,
                            args.max_tokens,
                            config["context_tokens"],
                            timeout=args.timeout,
                        )
                        result = outcome(
                            record, lambda answers: measured(t, answers, image)
                        )
                        break
                    except (
                        httpx.HTTPError,
                        RuntimeError,
                        subprocess.SubprocessError,
                        KeyError,
                        ValueError,
                        IndexError,
                    ) as exc:
                        doc.setdefault("errors", []).append(
                            dict(
                                id=t.id,
                                trial=trial,
                                started_at=started,
                                error=type(exc).__name__,
                            )
                        )
                        save(path, doc)
                        if retry == 2:
                            raise
                        time.sleep(2**retry)
                doc["attempts"].append(
                    dict(
                        id=t.id,
                        fingerprint=t.fingerprint,
                        trial=trial,
                        started_at=started,
                        grade=result,
                        **record,
                    )
                )
                save(path, doc)
                print(t.id, trial, result["score"], flush=True)
                added += 1
                if added == limit and len(doc["attempts"]) < len(chosen) * args.trials:
                    return
    doc.update(complete=True, finished_at=now())
    save(path, doc)
