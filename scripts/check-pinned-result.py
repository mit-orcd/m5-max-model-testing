#!/usr/bin/env python3
"""Validate pinned results against the requested suite and live run profile.

  check-pinned-result.py capture PORT PROFILE.json
  check-pinned-result.py RESULT TARGET SUITE TRIALS --profile PROFILE.json

A missing/incomplete profile fails closed. Old results remain readable by reports,
but are resumable only when their recorded settings match this server/environment.
"""
import argparse
import importlib
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SUITES = {
    "ceval": ("eval_code", "easy"), "chard": ("eval_code", "hard"),
    "python": ("eval_python", "easy"), "pyhard": ("eval_python", "hard"),
    "bash": ("eval_bash", "easy"), "shhard": ("eval_bash", "hard"),
}
PROFILE_FIELDS = ("pinned", "seed", "c_std", "os", "python", "cc", "bash")
SERVER_FIELDS = ("build", "model_path", "n_ctx_per_slot", "total_slots", "chat_template_sha")


def positive_number(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def valid_profile(profile):
    if not isinstance(profile, dict):
        return False
    if profile.get("pinned") is not True or type(profile.get("seed")) is not int:
        return False
    if profile.get("c_std") != "gnu11":
        return False
    if not all(isinstance(profile.get(k), str) and profile[k] for k in ("os", "python", "cc", "bash")):
        return False
    server = profile.get("server")
    return (isinstance(server, dict)
            and all(isinstance(server.get(k), str) and server[k]
                    for k in ("build", "model_path", "chat_template_sha"))
            and all(type(server.get(k)) is int and server[k] > 0
                    for k in ("n_ctx_per_slot", "total_slots")))


def same_profile(actual, expected):
    return (valid_profile(actual) and valid_profile(expected)
            and all(actual[k] == expected[k] for k in PROFILE_FIELDS)
            and all(actual["server"][k] == expected["server"][k] for k in SERVER_FIELDS))


def expected_tasks(suite):
    if suite == "research":
        return {"rhel10_nfs"}
    if suite not in SUITES:
        return None
    module, which = SUITES[suite]
    return {t["name"] for t in importlib.import_module(module).task_set(which)}


def complete(path: Path, target: str, suite: str, trials: int, profile: dict) -> bool:
    if type(trials) is not int or trials < 1 or not valid_profile(profile):
        return False
    try:
        text = path.read_text()
        start = re.search(r"^\[$", text, re.M)
        rows = json.loads(text[start.start():]) if start else None
    except (OSError, ValueError):
        return False
    if not isinstance(rows, list) or not rows:
        return False
    for row in rows:
        if not isinstance(row, dict) or row.get("target") != target or type(row.get("trials")) is not int or row["trials"] != trials:
            return False
        if not same_profile(row.get("harness"), profile):
            return False

    if suite == "speed":
        if len(rows) != 2 or [row.get("case") for row in rows] != ["decode", "prefill"]:
            return False
        decode, prefill = rows
        if any(row.get("thinking") is True for row in rows):
            return False
        if not positive_number(decode.get("tok_s")):
            return False
        for row in rows:
            runs = row.get("runs")
            # bench.py records an explicitly rejected prefill prompt as no runs.
            if row is prefill and runs == []:
                continue
            if not isinstance(runs, list) or len(runs) != trials:
                return False
            if not all(isinstance(r, dict) and positive_number(r.get("tok_s")) for r in runs):
                return False
        return True

    names = expected_tasks(suite)
    results = rows[0].get("results")
    if names is None or len(rows) != 1 or not isinstance(results, dict) or set(results) != names:
        return False
    if rows[0].get("all_temp0", True) is not True:
        return False
    statuses = ({"pass", "fail"} if suite == "research" else
                {"pass", "no_code", "compile_error", "link_error", "timeout", "wrong_answer", "truncated"}
                if suite in ("ceval", "chard") else {"pass", "no_code", "timeout", "fail", "truncated"})
    # Infrastructure failures are not completed model evaluations. Retry rather
    # than permanently caching http_error as a scored failure.
    if not all(isinstance(outcomes, list) and len(outcomes) == trials
               and all(isinstance(s, str) and s in statuses for s in outcomes)
               for outcomes in results.values()):
        return False
    return (type(rows[0].get("total")) is int and rows[0]["total"] == len(names) * trials
            and type(rows[0].get("passed")) is int
            and rows[0]["passed"] == sum(outcomes.count("pass") for outcomes in results.values()))


def main():
    if sys.argv[1:2] == ["capture"]:
        parser = argparse.ArgumentParser(description="Capture the running pinned server/environment")
        parser.add_argument("port", type=int)
        parser.add_argument("output", type=Path)
        args = parser.parse_args(sys.argv[2:])
        from bench import harness_fingerprint
        profile = harness_fingerprint(args.port)
        if not valid_profile(profile):
            parser.exit(1, "Cannot capture complete pinned profile; check BENCH_PINNED and server /props.\n")
        args.output.write_text(json.dumps(profile, indent=2) + "\n")
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("target")
    parser.add_argument("suite", choices=(*SUITES, "research", "speed"))
    parser.add_argument("trials", type=int)
    parser.add_argument("--profile", required=True, type=Path)
    args = parser.parse_args()
    try:
        profile = json.loads(args.profile.read_text())
    except (OSError, ValueError):
        return 1
    return 0 if complete(args.result, args.target, args.suite, args.trials, profile) else 1


if __name__ == "__main__":
    sys.exit(main())
