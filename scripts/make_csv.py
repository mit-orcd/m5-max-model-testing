#!/usr/bin/env python3
"""Export every benchmark's raw results as CSVs into results/csv/.

The HTML report and the PNG charts both read the JSON in results/; this script
flattens the same JSON into spreadsheets so anyone can build their own charts
in Excel, Numbers, R, pandas, ... without parsing JSON. Re-run after any bench.
"""
import csv
import json
import re
import sys
from pathlib import Path

import argparse

sys.path.insert(0, str(Path(__file__).parent))
import make_report as mr
from make_report import (ARCH, BRUTAL_SUITES, NAMES, SIDELINED, STACK,
                         SUITES, TARGETS, load)

_ap = argparse.ArgumentParser(description=__doc__)
_ap.add_argument("--results", type=Path, default=None)
_ap.add_argument("--machine", default=None)
_args = _ap.parse_args()
mr.configure(_args.results, _args.machine)
RESULTS = mr.RESULTS
OUT = RESULTS / "csv"
OUT.mkdir(exist_ok=True)

ALL_SUITES = [s for s, *_ in SUITES] + [s for s, *_ in BRUTAL_SUITES]


def write(name: str, header: list[str], rows: list[list]) -> None:
    p = OUT / name
    with p.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote csv/{name} ({len(rows)} rows)")


def speed_decode(t: str) -> dict:
    speed = load(f"{t}-speed") or load(f"{t}-decode")
    if not speed:
        return {}
    return next((r for r in speed if r.get("case") == "decode"), {})


# ---- models.csv: one row per model, every headline number -------------------
rows = []
for t in TARGETS:
    suites = {s: (load(f"{t}-{s}") or [None])[0] for s in ALL_SUITES}
    if all(v is None for v in suites.values()):
        continue
    dec = speed_decode(t)
    runs = [r["tok_s"] for r in dec.get("runs", []) if r.get("tok_s")]
    tok_std = (float(__import__("statistics").pstdev(runs)) if len(runs) > 1 else None)
    qual = mr.quality_result(RESULTS, t)
    row = [
        t, NAMES.get(t, t), (ARCH.get(t) or ("",))[0], mr.pinned_runtime(),
        "yes" if t in SIDELINED else "no",
        sum(suites[s]["passed"] for s, *_ in SUITES if suites[s]),
        sum(suites[s]["total"] for s, *_ in SUITES if suites[s]),
    ]
    for s in ALL_SUITES:
        v = suites[s]
        row += [v["passed"], v["total"]] if v else ["", ""]
    row += [
        dec.get("tok_s"), tok_std,
        (dec.get("peak_rss_mb") or 0) / 1024 or None,
        qual["passed"] if qual else "", qual["total"] if qual else "",
        *mr.perplexity_scores(t),
    ]
    rows.append(row)
rows.sort(key=lambda r: -(r[5] / r[6] if r[6] else 0))
write("models.csv",
      ["target", "name", "architecture", "stack", "sidelined",
       "coding_passed", "coding_total"]
      + [f"{s}_{k}" for s in ALL_SUITES for k in ("passed", "total")]
      + ["decode_tok_s", "decode_tok_s_std", "peak_ram_gb",
         "quality_passed", "quality_total", "ppl_wikitext", "ppl_tulu"],
      rows)

def aligned_trial_values(values, statuses):
    """Preserve new aligned arrays; recover legacy compact arrays only if unique.

    Legacy HTTP failures omitted both metrics. Legacy missing/zero token counts
    also omitted token entries, so shorter ambiguous arrays must stay blank.
    """
    if len(values) == len(statuses):
        return values
    successful = sum(status != "http_error" for status in statuses)
    if len(values) == successful:
        remaining = iter(values)
        return [None if status == "http_error" else next(remaining) for status in statuses]
    return [None] * len(statuses)


# ---- trials.csv: every single generation, one row each ----------------------
rows = []
for t in TARGETS:
    for s in ALL_SUITES:
        v = (load(f"{t}-{s}") or [None])[0]
        if not v:
            continue
        all_temp0 = v.get("all_temp0") or (v.get("harness") or {}).get("pinned")
        for task, statuses in v["results"].items():
            times = aligned_trial_values(v.get("time_s", {}).get(task, []), statuses)
            toks = aligned_trial_values(v.get("tokens", {}).get(task, []), statuses)
            note = v.get("notes", {}).get(task, "")
            for trial, status in enumerate(statuses):
                rows.append([
                    t, s, task, trial, 0.0 if all_temp0 or trial == 0 else 0.7, status,
                    times[trial] if trial < len(times) else "",
                    toks[trial] if trial < len(toks) else "", note,
                ])
rows.sort(key=lambda r: (r[0], r[1], r[2], r[3]))
write("trials.csv",
      ["target", "suite", "task", "trial", "temperature", "status",
       "time_s", "completion_tokens", "failure_note"],
      rows)

# ---- speed.csv: per-run decode/prefill measurements -------------------------
rows = []
for t in TARGETS:
    speed = load(f"{t}-speed") or load(f"{t}-decode")
    if not speed:
        continue
    for case in speed:
        for run_i, r in enumerate(case.get("runs", [])):
            rows.append([t, case.get("case"), run_i, r.get("tok_s"),
                         r.get("ttft_ms"), r.get("elapsed_s"),
                         r.get("completion_tokens"), r.get("prompt_tokens"),
                         (r.get("peak_rss_mb") or 0) / 1024 or None])
write("speed.csv",
      ["target", "case", "run", "tok_s", "ttft_ms", "elapsed_s",
       "completion_tokens", "prompt_tokens", "peak_ram_gb"],
      rows)

# ---- concurrency.csv ---------------------------------------------------------
rows = []
for f in sorted(RESULTS.glob("concurrency/*.json")):
    d = json.loads(f.read_text())
    t = d.get("target") or f.name.split("-20")[0]
    for lv in d.get("levels", []):
        rows.append([t, lv["level"], lv.get("requests"), lv.get("wall_s"),
                     lv.get("total_tokens"), lv.get("aggregate_tok_s"),
                     lv.get("per_stream_tok_s"), lv.get("ttft_ms_median"),
                     lv.get("ttft_ms_max"), lv.get("passed"), lv.get("total"),
                     (lv.get("peak_rss_mb") or 0) / 1024 or None])
rows.sort(key=lambda r: (r[0], r[1]))
write("concurrency.csv",
      ["target", "level", "requests", "wall_s", "total_tokens",
       "aggregate_tok_s", "per_stream_tok_s", "ttft_ms_median", "ttft_ms_max",
       "passed", "total", "peak_ram_gb"],
      rows)

# ---- framing.csv -------------------------------------------------------------
rows = []
for f in sorted(RESULTS.glob("framing/*.json")):
    d = json.loads(f.read_text())
    t = d.get("target") or f.name.split("-20")[0]
    for cond, c in d.get("conditions", {}).items():
        rows.append([t, cond, c.get("n"), c.get("fast"), c.get("correct"),
                     c.get("fast_rate"), c.get("ci95"), c.get("best_ms"),
                     c.get("p_vs_bare"), c.get("greedy")])
rows.sort(key=lambda r: (r[0], r[1]))
write("framing.csv",
      ["target", "condition", "trials", "fast", "correct", "fast_rate",
       "ci95", "best_ms", "p_vs_bare", "greedy_baseline"],
      rows)

# ---- repair.csv: one row per task per language ------------------------------
rows = []
for t in TARGETS:
    for lang, suffix in (("c", "repair"), ("python", "repair-python"),
                         ("bash", "repair-bash")):
        r = (load(f"{t}-{suffix}") or [None])[0]
        if not r:
            continue
        for task, pt in r.get("per_task", {}).items():
            rows.append([t, lang, task, pt.get("first_status"),
                         pt.get("last_status"), pt.get("passed_round"),
                         pt.get("rounds_used"), pt.get("tokens"), pt.get("time_s")])
rows.sort(key=lambda r: (r[0], r[1], r[2]))
write("repair.csv",
      ["target", "lang", "task", "first_status", "last_status",
       "passed_round", "rounds_used", "tokens", "time_s"],
      rows)

# ---- perf.csv: how fast the generated code runs ------------------------------
rows = []
for f in sorted(RESULTS.glob("perf/*.json")):
    d = json.loads(f.read_text())
    t = d.get("target") or f.name.split("-20")[0]
    for variant, tasks in d.get("variants", {}).items():
        for task, m in tasks.items():
            rows.append([t, variant, task, m.get("trials"), m.get("correct"),
                         m.get("best_ms"), m.get("median_ms")])
rows.sort(key=lambda r: (r[0], r[1], r[2]))
write("perf.csv",
      ["target", "variant", "task", "trials", "correct", "best_ms", "median_ms"],
      rows)

rows = []
for path in sorted(RESULTS.glob("framing-brutal/*.json")):
    doc = json.loads(path.read_text())
    for condition, cell in doc["conditions"].items():
        for task, statuses in cell["per_task"].items():
            for trial, status in enumerate(statuses, start=1):
                rows.append([doc["target"], path.name, condition, task, trial, status])
if rows:
    write("framing-brutal.csv", ["target", "run", "condition", "task", "trial", "status"], rows)

print("done ->", OUT)

# Include operations-only models without inventing coding scores.
from result_coverage import operations
from operations_core import load_suite, summarize
_, _, operations_keys = load_suite()
operation_rows = []
for path, doc in operations(RESULTS):
    score = summarize(doc['attempts'], operations_keys)
    operation_rows.append([path.stem, NAMES.get(path.stem, path.stem), path.parent.name,
                           doc['complete'], score['mean_score'], score['passed'], score['attempts']])
write('operations.csv', ['target','name','batch','complete','score','passed','attempts'], operation_rows)
