"""Live V3 coding sessions. Keep these separate from archived answer replays."""

import argparse
import json
import re
import subprocess
import time
from pathlib import Path

import httpx
from v2.budget import generate, outcome
from v2.core import digest, encode
from v2.runner import isolated, now, save

from .replay import run
from .rubric import build, payload, score
from .storage import definition

LIMIT = 3
HINTS = {
    "functional": "Basic execution or expected output failed.",
    "boundary": "Check edge cases and input limits.",
    "malformed": "Check handling of malformed input.",
    "integrity": "Check data integrity and unintended side effects.",
    "resources": "Check termination and resource use.",
}


def diagnostic(task, code, image):
    # Only return a compiler location or error class, never hidden test output.
    reason = isolated(task, code, image).get("reason", "")
    match = re.search(r"solution\.c:(\d+):(\d+): (?:fatal )?error:", reason)
    if match:
        return f"C compilation failed at line {match[1]}, column {match[2]}."
    match = re.search(
        r"\b(SyntaxError|NameError|TypeError|ValueError|IndexError|"
        r"KeyError|ZeroDivisionError|OverflowError|AttributeError)\b",
        reason,
    )
    if match:
        return match[1]
    if "invalid syntax" in reason:
        return "Syntax error."
    if "timed out" in reason:
        return "Execution timed out."
    return ""


def evaluate(key, task, answer, image):
    flags = run(payload(key, task), answer, image)
    points, passed = score(flags)
    failed = [k for k in HINTS if k in flags and not flags[k]]
    if not flags["functional"]:
        # A failed functional check also forces the ordinary resource flag false.
        failed = ["functional"]
    notes = [HINTS[k] for k in failed]
    if not flags["functional"] and key != "quality-code":
        notes.append(diagnostic(task, answer, image))
    return {
        "passed": passed,
        "score": points,
        "flags": flags,
        "feedback": " ".join(notes).strip(),
    }


def prompt_for(task, rounds):
    prompt = task.prompt
    if not rounds:
        return prompt
    last = rounds[-1]
    feedback = [
        r["grade"].get("feedback") or "Answer incomplete. Finish the solution."
        for r in rounds
    ]
    return (
        prompt
        + "\n\nPrior grader feedback in order:\n"
        + "\n".join(feedback)
        + "\nYour last submission:\n"
        + last["submission"]
        + "\n\nFix the errors. Return a complete replacement in the original format."
    )


def session(task, rounds, request, grade, checkpoint):
    while len(rounds) < LIMIT and not (rounds and rounds[-1]["grade"]["passed"]):
        prompt = prompt_for(task, rounds)
        start = time.monotonic()
        record = request(prompt)
        result = outcome(record, lambda answers: grade(answers[0]))
        cut = next((x["cut"] for x in result.get("loops", []) if x.get("cut")), None)
        rounds.append(
            {
                "round": len(rounds) + 1,
                "prompt": prompt,
                "grade": result,
                "submission": record["answers"][0][:cut],
                "response": record,
                "elapsed_s": round(time.monotonic() - start, 6),
                "finished": now(),
            }
        )
        checkpoint()
    return len(rounds) if rounds[-1]["grade"]["passed"] else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base", required=True, help="OpenAI-compatible URL including /v1"
    )
    parser.add_argument("--model", required=True)
    parser.add_argument("--machine", required=True)
    parser.add_argument("--context", type=int, required=True)
    parser.add_argument("--timeout", type=float, default=1200)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--task", action="append")
    args = parser.parse_args()
    tasks = build()
    if args.task:
        if set(args.task) - tasks.keys():
            parser.error("Unknown task")
        tasks = {k: tasks[k] for k in args.task}
    if args.context <= 0 or args.timeout <= 0:
        parser.error("Context and timeout must be positive")
    image = subprocess.check_output(
        ["docker", "image", "inspect", "--format={{.Id}}", "m5-v2-grader:2"], text=True
    ).strip()
    config = {
        "profile": "v3-agent",
        "machine": args.machine,
        "model": args.model,
        "image": image,
        "context": args.context,
        "timeout": args.timeout,
        "temperature": 0,
        "seed": 42,
        "rounds": LIMIT,
        "definitions": definition(tasks),
        "prompts": {k: digest(t.prompt) for k, t in tasks.items()},
        "runner": digest(Path(__file__).read_text()),
    }
    doc = {"config": config, "started": now(), "sessions": {}}
    if args.output.exists():
        doc = json.loads(args.output.read_text())
        if doc["config"] != config:
            parser.error("Use a new output for changed settings or graders")

    def checkpoint():
        save(args.output, doc)

    with httpx.Client(timeout=args.timeout) as client:

        def request(prompt):
            return generate(
                client,
                args.base,
                args.model,
                [prompt],
                context=args.context,
                timeout=args.timeout,
                temperature=0,
                seed=42,
            )

        for key, task in tasks.items():
            rounds = doc["sessions"].setdefault(key, [])
            passed = session(
                task,
                rounds,
                request,
                lambda code, key=key, task=task: evaluate(key, task, code, image),
                checkpoint,
            )
            print(key, passed or "unsolved", flush=True)
    rows = list(doc["sessions"].values())
    doc["summary"] = {
        "tasks": len(rows),
        "solved_by_round": [
            sum(any(r["grade"]["passed"] for r in row[:n]) for row in rows)
            for n in range(1, LIMIT + 1)
        ],
        "elapsed_s": round(sum(r["elapsed_s"] for row in rows for r in row), 6),
    }
    checkpoint()
    print(encode(doc["summary"]))


if __name__ == "__main__":
    main()
