"""Run on AMD. Never execute a submission on the orchestrator."""

import argparse, subprocess as sp, json, concurrent.futures as futures
from pathlib import Path
from v2.core import digest, encode
from v2.runner import now
from .rubric import build, payload, score

WORKER = Path(__file__).resolve().with_name("worker.py")


def run(job, answer, image, debug=False):
    cmd = [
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
        "-v",
        str(WORKER) + ":/grader/check.py:ro",
        "--entrypoint",
        "python",
        image,
        "check.py",
    ]
    if debug:
        cmd += ["debug"]
    r = sp.run(
        cmd, input=encode([job, answer]), text=True, capture_output=True, timeout=90
    )
    if r.returncode == 137 and not debug:
        return {k: False for k in {*job["cases"], "resources"}}
    if r.returncode:
        raise RuntimeError((r.returncode, r.stderr[-240:]))
    flags = json.loads(r.stdout)
    if set(flags) != set(job["cases"]) | {"resources"}:
        raise ValueError("Missing measurements")
    if debug and not all(flags.values()):
        print(job["key"], r.stderr[:800], flush=True)
    return flags


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--validate", action="store_true")
    p.add_argument("--jobs", type=int, default=6)
    p.add_argument("--input", type=Path, default=Path("jobs.json"))
    p.add_argument("--output", type=Path, default=Path("grades.jsonl"))
    args = p.parse_args()
    image = sp.check_output(
        ["docker", "image", "inspect", "--format={{.Id}}", "m5-v2-grader:2"], text=True
    ).strip()
    tasks = build()
    jobs = {k: payload(k, t) for k, t in tasks.items()}
    with futures.ThreadPoolExecutor(args.jobs) as pool:
        if args.validate:
            from .controls import control

            probes = json.loads(WORKER.with_name("counterexamples.json").read_text())

            def validate(k):
                flags = run(jobs[k], control(k, tasks[k]), image, True)
                bad = run(
                    jobs[k],
                    "SELECT 0" if tasks[k].suite == "sql" else "invalid !",
                    image,
                )
                if k in probes and all(run(jobs[k], probes[k], image).values()):
                    print(k, "incorrectly accepted regression probe", flush=True)
                    return False
                return all(flags.values()) and not bad["functional"]

            done = list(pool.map(validate, jobs))
            print(sum(done), "/", len(done), "controls")
            if not all(done):
                raise SystemExit(1)
            return
        rows = json.loads(args.input.read_text())
        from .storage import definition

        revisions = definition(tasks)
        prior = set()
        if args.output.exists():
            for line in args.output.read_text().splitlines():
                record = json.loads(line)
                if (
                    record["image"] != image
                    or record.get("revision") != revisions[record["task"]]
                ):
                    raise ValueError("Resume needs the same grader revision and image")
                prior.add(record["key"])
        rows = list(dict.fromkeys((k, text) for k, text in rows))

        def replay(row):
            k, source = row
            key = digest(encode([k, source]))
            if key in prior:
                return
            flags = run(jobs[k], source, image)
            score(flags)
            return dict(
                key=key,
                task=k,
                flags=flags,
                at=now(),
                image=image,
                revision=revisions[k],
            )

        with args.output.open("a") as f:
            pending = {pool.submit(replay, row) for row in rows}
            errors = 0
            for i, fut in enumerate(futures.as_completed(pending)):
                try:
                    r = fut.result()
                except Exception as exc:
                    errors += 1
                    print(type(exc).__name__, str(exc)[:200], flush=True)
                    continue
                if r:
                    print(encode(r), file=f, flush=True)
                if i % 100 == 0:
                    print(i, len(rows), errors, flush=True)
            print("complete", len(rows), errors, flush=True)
            if errors:
                raise SystemExit(1)


if __name__ == "__main__":
    main()
