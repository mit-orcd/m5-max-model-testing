"""List, validate or run the version 2 benchmark against a chat-completions endpoint."""

import argparse
from pathlib import Path
from v2.core import COUNTS, catalogue, grade
from v2.runner import run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("validate")
    r = sub.add_parser("run")
    for key in ("machine", "target", "model", "weights", "runtime", "base-url"):
        r.add_argument("--" + key, required=True)
    r.add_argument("--output", type=Path, required=True)
    r.add_argument("--trials", type=int, default=3)
    r.add_argument("--suite", choices=COUNTS, action="append")
    r.add_argument("--task", action="append")
    r.add_argument("--timeout", type=float, default=1200)
    r.add_argument("--max-tokens", type=int, default=32768)
    r.add_argument(
        "--checkpoint-after", type=int, help="Pause after this many new trials"
    )
    r.add_argument(
        "--first-task",
        action="append",
        help="Prioritize a task without narrowing the run",
    )
    r.add_argument(
        "--context-tokens",
        type=int,
        help="llama.cpp slot context. Reserve space for the rendered prompt.",
    )
    r.add_argument("--image", default="m5-v2-grader:2")
    r.add_argument("--api-key-env")
    args = p.parse_args()
    if args.command == "run":
        return run(args)
    tasks = catalogue()
    if args.command == "list":
        for t in tasks.values():
            print(t.id, t.tier)
        return
    for t in tasks.values():
        result = grade(t, t.reference)
        if not result["passed"]:
            raise ValueError((t.id, result))
        if grade(t, "")["passed"]:
            raise ValueError(t.id + " accepted an empty answer")
        if t.suite == "maintenance":
            from v2.core import encode

            if grade(t, encode(t.checks["files"]))["passed"]:
                raise ValueError(t.id + " accepted the broken program")
    print(
        "Verified",
        len(tasks),
        "references, negative controls and all original repair failures.",
    )


if __name__ == "__main__":
    main()
