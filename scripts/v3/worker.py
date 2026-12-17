"""Entry point for a single isolated submission. Only boolean results leave Docker."""

import sys, json, time, ast
from v2.core import Task
from v2.execution import evaluate


def grade(job, source):
    if job["key"] == "quality-code":
        try:
            ast.parse(source.strip(), mode="eval")
        except (ValueError, SyntaxError):
            source = ""
        source = "def reverse(s):return (" + source.strip() + ")" if source else ""
    flags = {}
    start = time.monotonic()
    for name, checks in job["cases"].items():
        t = Task(job["suite"], job["name"], "", job["reference"], checks)
        try:
            r = evaluate(t, source)
        except (Exception, SystemExit) as exc:
            if isinstance(exc, (OSError, UnicodeError, MemoryError)):
                r = {"passed": False, "reason": str(exc)}
            else:
                raise
        flags[name] = r["passed"]
        if len(sys.argv) > 1:
            print(name, str(r)[:400], file=sys.stderr)
        if "timed out" in r.get("reason", ""):
            flags["resources"] = False
    if "resources" not in flags:
        flags["resources"] = flags["functional"] and time.monotonic() - start < 12
    return flags


if __name__ == "__main__":
    print(json.dumps(grade(*json.load(sys.stdin))))
