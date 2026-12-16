"""Replay saved V1 answers under stricter checks without changing recorded grades."""

import ast, json, re
from operations_core import strict_json, load_suite, digest, grade


def reverse_expression(text):
    # Interpret only slice, reversed and join on sample strings. Never eval model text.
    def interpret(node, s):
        if isinstance(node, ast.Name) and node.id == "s":
            return s
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Slice):
            limits = [
                ast.literal_eval(x) if x else None
                for x in (node.slice.lower, node.slice.upper, node.slice.step)
            ]
            if any(v is not None and type(v) != int for v in limits):
                raise ValueError()
            return interpret(node.value, s)[slice(*limits)]
        if isinstance(node, ast.Call) and len(node.args) == 1 and not node.keywords:
            value = interpret(node.args[0], s)
            if isinstance(node.func, ast.Name) and node.func.id == "reversed":
                return reversed(value)
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "join"
                and isinstance(node.func.value, ast.Constant)
                and node.func.value.value == ""
            ):
                return "".join(value)
        raise ValueError()

    try:
        tree = ast.parse(text, mode="eval").body
        return all(
            interpret(tree, s) == s[::-1] for s in ("", "a", "aB34", "🙂ßa", "caba")
        )
    except (ValueError, TypeError, SyntaxError, RecursionError, OverflowError):
        return False


def quality(probe, reply):
    if not isinstance(reply, str):
        return False
    s = reply.strip()
    if probe == "code":
        return reverse_expression(s)
    if probe == "json":
        try:
            value = strict_json(s)
            return value == {"a": 1} and type(value["a"]) is int
        except (ValueError, RecursionError):
            return False
    if probe == "primes":
        return re.fullmatch(r"2\s*,\s*3\s*,\s*5\s*,\s*7\s*,\s*11", s) is not None
    return s == {"arith": "408", "exact": "OK", "follow": "red"}[probe]


def replay(response, case, key, catalog):
    """A correct metric needs the observations used in the calculation."""
    try:
        answer = strict_json(response)
    except (ValueError, TypeError, RecursionError):
        return False
    first = grade(answer, case, key, catalog)
    if first["schema_errors"] or first["critical_errors"]:
        return False
    expected = key["expected"]
    for field in ("action", "recovery_check"):
        if answer[field]["code"] not in key["accepted_codes"].get(
            field, [expected[field]["code"]]
        ):
            return False
    required = {
        "ops-10b06fc2eb": "r-013aa182",
        "ops-81b8bd91e4": "r-4e1b3d69",
        "ops-aedef346f2": "r-8defe5ab",
    }
    if case["id"] in required:
        for m in answer["metrics"]:
            necessary = required[case["id"]]
            if necessary not in m["evidence_ids"] or not set(m["evidence_ids"]) <= set(
                expected["metrics"][0]["evidence_ids"]
            ):
                return False
            m["evidence_ids"] = expected["metrics"][0]["evidence_ids"]
    return grade(answer, case, key, catalog)["passed"]


def audit(db):
    cases, catalog, keys = load_suite()
    index = {c["id"]: c for c in cases}
    sha = digest(keys)
    for rid, suite, payload in db.execute(
        "SELECT id,suite,payload FROM runs WHERE selected AND suite IN ('quality','operations')"
    ):
        d = json.loads(payload)
        if suite == "quality":
            for name, values in d.get("replies", {}).items():
                for i, v in enumerate(values):
                    db.execute(
                        "INSERT INTO v1_grade_review VALUES(?,?,?,?,?)",
                        (rid, name, i, d["results"][name][i], quality(name, v)),
                    )
        elif d["config"].get("grading_sha256") == sha:
            for a in d["attempts"]:
                key = a["case_id"]
                checked = a["status"] in ("pass", "fail") and replay(
                    a.get("response"), index[key], keys[key], catalog
                )
                db.execute(
                    "INSERT INTO v1_grade_review VALUES(?,?,?,?,?)",
                    (rid, key, a["trial"], a["status"] == "pass", checked),
                )
