"""Replay recorded token-limit stops on AMD. Never overwrite the source runs."""

import argparse, json, subprocess, time, gzip
import httpx
import operations_core as ops
import eval_framing_brutal as framing
from v2.runner import save, now, isolated, measured
from v2.budget import generate, outcome, HARD, loop_evidence
from v2.core import ROOT, Task, catalogue, encode, digest

BASE = ROOT / "data/budget"


def plan(db):
    items = []
    for row in db.execute("""SELECT a.sha256,r.machine,r.target,r.suite,p.task,t.condition,t.trial,t.temperature,t.completion_tokens,v.weights
          FROM trials t JOIN runs r ON t.run=r.id JOIN artifacts a ON r.artifact=a.id
          JOIN problems p ON p.id=t.problem JOIN model_variants v ON r.variant=v.id
          WHERE r.selected AND t.status='truncated' ORDER BY r.target,r.machine,r.suite,p.task,t.condition,t.trial"""):
        sha, machine, target, suite, task, cond, trial, temp, tokens, weights = row
        framing_run = suite == "framing-brutal"
        items.append(
            dict(
                version=1,
                source=sha,
                machine=machine,
                target=target,
                suite=suite,
                task=task,
                condition=cond,
                trial=trial,
                temperature=0.7 if framing_run else temp or 0,
                seed=42 + trial if framing_run else 42,
                original_tokens=tokens,
                original_weights=weights,
            )
        )
    for row in db.execute("""SELECT r.id,r.machine,r.target,a.task,a.trial,r.weights,a.fingerprint
       FROM v2_runs r JOIN v2_attempts a ON r.id=a.run
       WHERE json_extract(a.grade,'$.reason')='truncated' ORDER BY r.target,a.task,a.trial"""):
        rid, machine, target, task, trial, weights, fp = row
        items.append(
            dict(
                version=2,
                source=rid,
                machine=machine,
                target=target,
                suite=task.split("-")[0],
                task=task,
                condition="",
                trial=trial,
                temperature=0,
                seed=42,
                original_tokens=4096,
                original_weights=weights,
                fingerprint=fp,
            )
        )
    for i in items:
        i["key"] = digest(encode(i))
    if len({i["key"] for i in items}) != len(items):
        raise ValueError("Duplicate replay")
    return items


def prepare(i, tasks, old, cases):
    name = i["task"]
    s = i["suite"]
    if i["version"] == 2:
        t = tasks[name]
        if s == "operations":
            import copy

            t = copy.deepcopy(t)
            t.checks["early"], t.prompt = old[name]
        if t.fingerprint != i["fingerprint"]:
            raise ValueError("Changed benchmark task " + name)
        return (
            [t.checks["early"], t.prompt] if s == "operations" else [t.prompt]
        ), lambda a, image: measured(t, a, image)
    if s == "operations":
        cs, catalog, keys = cases
        case = next(c for c in cs if c["id"] == name)

        def check(a, image):
            try:
                result = ops.grade(ops.strict_json(a[0]), case, keys[name], catalog)
                return dict(passed=result["passed"], score=result["score"])
            except (ValueError, TypeError, KeyError, RecursionError):
                return dict(passed=False, score=0, reason="invalid response")

        return [ops.build_prompt(case, catalog)], check
    if s == "framing-brutal":
        lang, name = name.split(":")
    else:
        lang = {"ceval": "c", "chard": "c", "pyhard": "python", "shhard": "bash"}.get(
            s, s.removeprefix("brutal-")
        )
    mod = framing.LANGS[lang]["mod"]
    task = next(x for x in mod.TASKS if x["name"] == name)
    prompt = (
        framing.build_prompt(
            lang,
            task,
            next(x for x in framing.CONDITIONS if x["name"] == i["condition"]),
        )
        if s == "framing-brutal"
        else mod.build_prompt(task)
    )

    def check(a, image):
        src = a[0]
        if lang == "c":
            src = mod.extract_code(src, task["sig"])
        elif lang == "bash":
            src = mod.extract_bash(src, name)
        else:
            src = mod.extract_python(
                src, task["sig"].split("(")[0].split()[-1].rstrip(":")
            )
        return isolated(
            Task(lang, name, prompt, "", {"test": task["test"]}), src, image
        )

    return [prompt], check


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--target")
    p.add_argument("--weights")
    p.add_argument("--runtime")
    p.add_argument("--base-url", default="http://127.0.0.1:18162/v1")
    p.add_argument("--validate", action="store_true")
    args = p.parse_args()
    tasks = catalogue()
    cases = ops.load_suite()
    old = json.loads(gzip.decompress((BASE / "original-prompts.json.gz").read_bytes()))
    items = json.loads((BASE / "plan.json").read_text())
    if args.validate:
        for i in items:
            prepare(i, tasks, old, cases)
        print("Verified", len(items), "replay prompts")
        return
    if not all([args.target, args.weights, args.runtime]):
        p.error("Missing run identity")
    image = subprocess.check_output(
        ["docker", "image", "inspect", "--format={{.Id}}", "m5-v2-grader:2"], text=True
    ).strip()
    path = BASE / "results" / (args.target + ".json")
    config = dict(
        machine="strix-halo",
        target=args.target,
        weights=args.weights,
        runtime=args.runtime,
        grader_image=image,
        limit=HARD,
    )
    d = (
        json.loads(path.read_text())
        if path.exists()
        else dict(config=config, records={}, errors=[])
    )
    if d["config"] != config:
        raise ValueError("Changed recovery profile")
    with httpx.Client(timeout=1200) as client:
        for i in items:
            if i["target"] != args.target:
                continue
            dest = d["records"]
            if i["key"] in dest:
                original = dest[i["key"]]
                if "loops" in original["grade"] or not loop_evidence(original):
                    continue
                dest = d.setdefault("loop_reruns", {})
                if i["key"] in dest:
                    continue
            prompts, check = prepare(i, tasks, old, cases)
            for retry in range(3):
                try:
                    start = now()
                    rec = generate(
                        client,
                        args.base_url,
                        args.target,
                        prompts,
                        HARD,
                        32768,
                        i["temperature"],
                        i["seed"],
                    )
                    rec.update(
                        grade=outcome(rec, lambda a: check(a, image)),
                        started_at=start,
                        prompt_hash=digest(encode(prompts)),
                    )
                    dest[i["key"]] = rec
                    save(path, d)
                    print(i["task"], i["trial"], rec["grade"]["passed"], flush=True)
                    break
                except (
                    httpx.HTTPError,
                    subprocess.SubprocessError,
                    RuntimeError,
                    ValueError,
                    KeyError,
                    IndexError,
                ) as exc:
                    d["errors"].append(
                        dict(key=i["key"], time=now(), error=type(exc).__name__)
                    )
                    save(path, d)
                    if retry == 2:
                        raise
                    time.sleep(2**retry)


if __name__ == "__main__":
    main()
