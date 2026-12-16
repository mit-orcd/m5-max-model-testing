"""Version 2 tasks. Only prompt strings cross the model boundary."""

import hashlib, json
from dataclasses import dataclass, field
from pathlib import Path
from operations_core import strict_json

ROOT = Path(__file__).resolve().parents[2]
COUNTS = dict(
    c=30,
    python=30,
    bash=25,
    sql=15,
    maintenance=20,
    operations=120,
    research=20,
    enterprise=40,
)
TIERS = ("Foundation", "Standard", "Advanced", "Expert", "Extreme", "Experimental")


def encode(obj):
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


@dataclass
class Task:
    suite: str
    name: str
    prompt: str
    reference: str
    checks: dict = field(default_factory=dict)
    tier: str = "Advanced"

    @property
    def id(self):
        return self.suite + "-" + self.name

    @property
    def fingerprint(self):
        return digest(encode([self.id, self.prompt, self.reference, self.checks]))


def catalogue():
    from . import coding, data_tasks, incidents, business

    tasks = [
        *coding.tasks(),
        *data_tasks.tasks(),
        *incidents.tasks(),
        *business.tasks(),
    ]
    from collections import Counter

    if (
        Counter(t.suite for t in tasks) != COUNTS
        or len(set(t.id for t in tasks)) != len(tasks)
        or len(set(t.prompt for t in tasks)) != len(tasks)
    ):
        raise ValueError("Incomplete or duplicate V2 catalogue")
    return {t.id: t for t in tasks}


def equivalent(actual, expected):
    if type(expected) in (float, int):
        return type(actual) in (float, int) and actual == expected
    if type(actual) != type(expected):
        return False
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            equivalent(a, b) for a, b in zip(actual, expected)
        )
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            equivalent(actual[k], v) for k, v in expected.items()
        )
    return actual == expected


def grade(task, answer):
    if task.suite in ("c", "python", "bash", "maintenance", "sql"):
        from .execution import evaluate

        return evaluate(task, answer)
    try:
        obj = strict_json(answer)
        key = json.loads(task.reference)
        if not isinstance(obj, dict) or set(obj) != set(key):
            raise ValueError("fields")
        if task.suite == "operations":
            from .incidents import assess

            return assess(obj, key, task.checks)
        fields = {k: equivalent(obj[k], v) for k, v in key.items()}
        return dict(
            passed=all(fields.values()),
            score=round(100 * sum(fields.values()) / len(fields), 2),
            fields=fields,
        )
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return dict(passed=False, score=0, reason="invalid response schema")
