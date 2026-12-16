"""Single-request container entry point."""

import json, sys
from .core import Task, grade

if __name__ == "__main__":
    task, answer = json.load(sys.stdin)
    print(json.dumps(grade(Task(**task), answer)))
