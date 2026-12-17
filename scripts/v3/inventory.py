"""Build a reproducible manifest without importing or executing archived source."""

import argparse, collections, json, re, sqlite3
from pathlib import Path
from v2.core import ROOT, digest, encode
from .rubric import build


def source_text(record):
    text = record["answers"][0]
    for hit in record["grade"].get("loops", []):
        if hit["request"] == 0 and hit.get("cut"):
            text = text[: hit["cut"]]
    return text


def inventory(db, root, tasks):
    def row(group, machine, target, path, k, trial, old, text):
        if k not in tasks:
            raise ValueError((path, k))
        text = text or ""
        if not text.strip():
            return
        yield (
            (group, machine, target, path, k, trial, old, digest(encode([k, text]))),
            text,
        )

    for run, m, t, k, i, g, answers, grade in db.execute(
        "SELECT a.run,r.machine,r.target,a.task,a.trial,a.passed,a.answers,a.grade FROM v2_attempts a JOIN v2_runs r ON r.id=a.run ORDER BY 1,4,5"
    ):
        if k not in tasks:
            continue
        grading = json.loads(grade)
        if grading.get("reason") in ("truncated", "incomplete"):
            g = None
        yield from row(
            "V2 direct",
            m,
            t,
            run,
            k,
            i,
            g,
            source_text(dict(answers=json.loads(answers), grade=grading)),
        )
    for table in ["budget_replays", "budget_loop_reruns"]:
        for key, m, t, k, i, g, rec, v, s in db.execute(
            f"SELECT b.key,b.machine,p.target,p.task,p.trial,b.passed,b.record,p.version,p.suite FROM {table} b JOIN budget_plan p USING(key) WHERE p.suite!='operations' ORDER BY 1"
        ):
            if v == 1:
                if ":" in k:
                    k = k.replace(":", "-")
                else:
                    k = (
                        {
                            "ceval": "c",
                            "chard": "c",
                            "pyhard": "python",
                            "shhard": "bash",
                        }.get(s, s.removeprefix("brutal-"))
                        + "-"
                        + k
                    )
            yield from row(
                f"V{v} recovery" if table == "budget_replays" else f"V{v} loop retry",
                m,
                t,
                key,
                k,
                i,
                g,
                source_text(json.loads(rec)),
            )
    for m, t, path, raw in db.execute(
        "SELECT r.machine,r.target,a.path,r.payload FROM runs r JOIN artifacts a ON r.artifact=a.id WHERE suite='quality' ORDER BY 1,2,3"
    ):
        d = json.loads(raw)
        texts = d.get("replies", {}).get("code", [])
        grades = d["results"]["code"]
        if isinstance(texts, str):
            texts = [texts]
        if isinstance(grades, bool):
            grades = [grades]
        for i, text in enumerate(texts):
            yield from row(
                "V1 quality", m, t, path, "quality-code", i, int(grades[i]), text
            )
    # Repair logs contain the exact extracted code. The supplemental request
    # captures for those same rounds are duplicate copies.
    for m, t, path, raw in db.execute(
        "SELECT r.machine,r.target,a.path,r.payload FROM runs r JOIN artifacts a ON r.artifact=a.id WHERE suite LIKE 'repair%' ORDER BY 1,2,3"
    ):
        d = json.loads(raw)
        for name, rec in d["per_task"].items():
            for turn in rec.get("rounds", []):
                yield from row(
                    "V1 repair",
                    m,
                    t,
                    path,
                    d["lang"] + "-" + name,
                    turn["round"],
                    int(turn["status"] == "pass"),
                    turn["code"],
                )
    yield from captures(db, root, row)
    perf = collections.defaultdict(list)
    for m, t, k, i, c, status in db.execute(
        "SELECT r.machine,r.target,p.task,x.trial,x.condition,x.status FROM trials x JOIN runs r ON r.id=x.run JOIN problems p ON x.problem=p.id WHERE r.suite='perf'"
    ):
        perf[m, t, k, i, c].append(int(status == "pass"))
    machines = dict(db.execute("SELECT directory,id FROM machines"))
    files = set()

    def sample(f, m, arena=False):
        match = re.fullmatch(
            r"(.+?)-(\w+)(?:-(silent|told))?-t(\d+)\.(c|py|sh)", f.name
        )
        if not match:
            raise ValueError(str(f))
        t, name, cond, i, ext = match.groups()
        i = int(i)
        text = f.read_text()
        if arena and (f.name, text) in files:
            return
        if m == "m5-max":
            files.add((f.name, text))
        if cond:
            matches = perf[m, t, name, i, cond]
            g = matches[0] if len(matches) == 1 else None
            group = "V1 performance" if g is not None else "V1 unlinked performance"
            k = "perf-" + name
        else:
            group = "V1 arena" if arena else "V1 failure archive"
            g = None
            k = {"py": "python", "c": "c", "sh": "bash"}[ext] + "-" + name
        yield from row(group, m, t, f.relative_to(root).as_posix(), k, i, g, text)

    for folder, m in sorted(machines.items()):
        for f in sorted((root / "docs" / folder).glob("**/failures*/*")):
            if f.suffix in (".c", ".py", ".sh"):
                yield from sample(f, m)
    for f in sorted((root / "c-arena/samples").glob("*-t[0-9]*.c")):
        yield from sample(f, "m5-max", True)


def captures(db, root, row):
    import gzip, eval_repair, eval_framing, eval_perf, eval_code, eval_python, eval_bash

    lookup = {
        (m, Path(path).name[:-5]): (t, s, json.loads(raw))
        for m, path, t, s, raw in db.execute(
            "SELECT r.machine,a.path,r.target,r.suite,r.payload FROM runs r JOIN artifacts a ON r.artifact=a.id WHERE a.machine='strix-halo' AND (a.path LIKE 'pinned/%' OR r.suite IN ('perf','framing'))"
        )
    }
    coding = {
        mod.build_prompt(task): (lang, task)
        for lang, mod in [
            ("c", eval_code),
            ("python", eval_python),
            ("bash", eval_bash),
        ]
        for task in mod.TASKS
    }
    perf = {
        eval_perf.build_prompt(task, v): (task, v)
        for task in eval_perf.TASKS
        for v in ["silent", "told"]
    }
    for f in sorted((root / "docs/results-strix/supplemental").rglob("*.jsonl.gz")):
        stem = f.name.removesuffix(".jsonl.gz")
        if "-repair" in stem or stem.endswith("-research"):
            continue
        m = "strix-halo"
        target, suite, doc = lookup[m, stem]
        prompts = collections.defaultdict(list)
        with gzip.open(f) as h:
            for line in h:
                a = json.loads(line)
                prompts[a["request"]["prompt"]].append(a["response"]["text"])
        for prompt, replies in prompts.items():
            if suite == "framing":
                cond, stats = next(
                    (n, s)
                    for n, s in doc["conditions"].items()
                    if s["prompt"] == prompt
                )
                statuses = [stats["greedy"], *stats["outcomes"]]
                key = "perf-range_sums"
                group = "V1 framing"
            elif suite == "perf":
                task, cond = perf[prompt]
                statuses = doc["variants"][cond][task["name"]]["statuses"]
                key = "perf-" + task["name"]
                group = "V1 performance"
            else:
                lang, task = coding[prompt]
                cond = ""
                key = lang + "-" + task["name"]
                statuses = doc["results"][task["name"]]
                group = "V1 direct"
            if len(statuses) != len(replies):
                raise ValueError((f, key, len(replies), len(statuses)))
            for i, text in enumerate(replies):
                if target in eval_code.HARMONY_TARGETS:
                    text = eval_code.strip_harmony(text)
                if target in eval_code.THINKING_TARGETS:
                    text = eval_code.strip_thinking(text)
                if suite == "framing":
                    text = eval_code.extract_code(text, eval_framing.TASK["sig"])
                    if text.strip():
                        text = eval_framing.PREAMBLE + text
                elif suite == "perf":
                    text = eval_perf.extract(task, text)
                    ext = eval_perf.LANG_META[task["lang"]]["ext"]
                    duplicate = (
                        root
                        / "docs/results-strix/failures-perf"
                        / f"{target}-{task['name']}-{cond}-t{i}.{ext}"
                    )
                    if duplicate.exists() and duplicate.read_text() == text:
                        continue
                else:
                    parser = eval_repair.LANGS[lang]
                    text = parser["extract"](text, parser["key"](task))
                status = statuses[i]
                old = (
                    None
                    if status in ("truncated", "http_error")
                    else int(status in ("pass", "fast", "slow"))
                )
                yield from row(
                    group,
                    m,
                    target,
                    f.relative_to(root).as_posix() + "#" + cond,
                    key,
                    i,
                    old,
                    text,
                )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    tasks = build()
    db = sqlite3.connect(ROOT / "results.sqlite")
    jobs = {}
    counts = collections.Counter()
    for item, text in inventory(db, ROOT, tasks):
        jobs[item[-1]] = [item[4], text]
        counts[item[0]] += 1
    print(counts, len(jobs))
    args.destination.write_text(encode(list(jobs.values())))


if __name__ == "__main__":
    main()
