"""Run only inside a disposable worker. These time limits are not isolation."""

import ast, os, re, sqlite3, subprocess, sys, tempfile, time
from pathlib import Path
from .core import strict_json


def query(task, source):
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(task.checks["schema"])
        db.execute("pragma query_only=on")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1000000) if hasattr(
            db, "setlimit"
        ) else None
        stop = time.monotonic() + 2
        db.set_progress_handler(lambda: int(time.monotonic() > stop), 1000)
        for seed in task.checks["fixtures"]:
            db.execute("pragma query_only=off")
            db.executescript(seed)
            db.execute("pragma query_only=on")
            expected = db.execute(task.reference).fetchall()
            if not re.match(r"(?is)^\s*(select|with)\b", source):
                return False
            if db.execute(source).fetchmany(len(expected) + 1) != expected:
                return False
        return True
    finally:
        db.close()


def execute(task, source, root):
    def run(*args):
        r = subprocess.run(
            args,
            cwd=root,
            timeout=12,
            capture_output=True,
            text=True,
            errors="replace",
            env={
                "PATH": os.environ["PATH"],
                "LC_ALL": "C",
                "TZ": "UTC",
                "TMPDIR": str(root),
                "HOME": str(root),
                "PYTHONHASHSEED": "0",
            },
        )
        if r.returncode:
            raise ValueError((r.stderr or r.stdout or "nonzero exit")[-400:])
        return r.stdout.strip()

    if task.suite == "sql":
        return query(task, source)
    if task.suite == "c":
        (root / "solution.c").write_text(source)
        (root / "test.c").write_text(task.checks["test"])
        run(
            "cc",
            "-std=gnu11",
            "-Werror=implicit-function-declaration",
            "-O1",
            "-Dmain=solution_unused_main",
            "-c",
            "solution.c",
        )
        run("cc", "-std=gnu11", "test.c", "solution.o", "-lm", "-pthread", "-o", "test")
        return run("./test") == "PASS"
    if task.suite == "bash":
        (root / "solution.sh").write_text(source)
        (root / "test.sh").write_text(task.checks["test"])
        return run("bash", "--noprofile", "--norc", "test.sh") == "PASS"
    if task.suite == "maintenance":
        files = strict_json(source)
        if not isinstance(files, dict) or set(files) != set(task.checks["files"]):
            return False
        for name, body in files.items():
            (root / name).write_text(body)
    else:
        blocked = set(task.checks.get("blocked", []))
        for n in ast.walk(ast.parse(source)):
            if isinstance(n, ast.ImportFrom) and n.module in blocked:
                return False
            if isinstance(n, ast.Import) and any(x.name in blocked for x in n.names):
                return False
        (root / "solution.py").write_text(source)
    (root / "test.py").write_text(task.checks["test"])
    return run(sys.executable, "-B", "test.py") == "PASS"


def evaluate(task, answer):
    match = re.fullmatch(r"\s*\x60{3}[\w+-]*[ \t]*\n(.*?)\x60{3}\s*", answer, re.S)
    source = match[1] if match else answer
    try:
        with tempfile.TemporaryDirectory() as name:
            ok = bool(source.strip()) and execute(task, source, Path(name))
        return dict(passed=ok, score=100 if ok else 0)
    except (
        ValueError,
        TypeError,
        SyntaxError,
        sqlite3.Error,
        subprocess.TimeoutExpired,
        RecursionError,
        OverflowError,
    ) as e:
        return dict(passed=False, score=0, reason=str(e)[:400])
