"""Resume the two remaining AMD framing runs under the original sweep lock."""
import datetime
import hashlib
import json
import os
import re
import sys
import traceback
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root)
source = (root / "sweep.py").read_text().split("\nfor m in models:", 1)[0]
memory = (root / "memory_recovery.py").read_text().split("\nexec(compile", 1)[0]
# Apply the original mapped server changes without running the full sweep.
namespace = {"__file__": str(root / "memory_recovery.py")}
exec(compile(memory, str(root / "memory_recovery.py"), "exec"), namespace)
mapped_source = namespace["source"].split("\nfor m in models:", 1)[0]
scope = {"__file__": str(root / "sweep.py")}
exec(compile(mapped_source, str(root / "sweep.py"), "exec"), scope)
transfer = scope["transfer"]
models = {model["target"]: model for model in scope["models"]}
out = scope["out"]
source = mapped_source
server_source = source[source.index("@contextlib.contextmanager"):source.index("def quality(")]
framing_source = source[source.index("def framing("):source.index("def perplexity(")]
keys = [
    "|".join((lang, task["name"], cond["name"]))
    for cond in transfer.CONDITIONS
    for lang in transfer.LANGS
    for task in transfer.tasks_for(lang)
]
assert len(keys) == 24 and len(set(keys)) == 24
stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
targets = [("qwen38flash", "recovery", 39), ("qwen27", "lean", 24)]
if len(sys.argv) == 2:
    targets = [row for row in targets if row[0] == sys.argv[1]]
assert targets
failures = []
for target, prefix, original_count in targets:
    try:
        complete = out / f"{target}-complete"
        if complete.exists():
            assert (out / f"{target}-framing-brutal.json").is_file()
            print(f"Already complete: {target}", flush=True)
            continue
        model = models[target]
        checkpoint = root / f"{prefix}-checkpoint-{target}.json"
        data = checkpoint.read_bytes()
        saved = json.loads(data)
        assert not set(saved) - set(keys)
        assert all(isinstance(v, list) and len(v) <= 4 for v in saved.values())
        count = sum(map(len, saved.values()))
        assert original_count <= count <= 96
        for i, key in enumerate(keys):
            statuses = saved.get(key, [])
            assert len(statuses) == max(0, min(4, count - 4*i)), key
            assert all(re.fullmatch(r"[a-z][a-z0-9_]*", s) and s != "http_error"
                       for s in statuses), key
        snapshot = checkpoint.with_name(f"{checkpoint.stem}.before-dec10-{stamp}.json")
        with snapshot.open("xb") as handle:
            handle.write(data)
        already_scored = out / f"{target}-framing-brutal.json"
        assert not already_scored.exists(), already_scored
        assert (out / f"{target}-quality.json").is_file()
        print(f"Preparing {target}: {count}/96 saved; profile={prefix}; checkpoint SHA-256="
              f"{hashlib.sha256(data).hexdigest()}", flush=True)
        if prefix == "lean":
            selected = server_source.replace(
                "'--load-mode','mmap'", "'--load-mode','mmap','--no-repack','--cache-ram','0'"
            )
        else:
            selected = server_source
        exec(selected, scope)
        exec(framing_source.replace("'recovery-checkpoint-'", repr(f"{prefix}-checkpoint-")), scope)
        weight, _ = scope["weight"](model)
        with scope["server"](model, weight, 1) as profile:
            print(f"Running {target}: serving on port {scope['port']}; "
                  f"{96-count} missing trials", flush=True)
            profile["resume"] = {
                "checkpoint": checkpoint.name,
                "checkpoint_sha256_before": hashlib.sha256(data).hexdigest(),
                "saved_trials_before": count,
                "timeout_seconds": 1200,
            }
            scope["framing"](model, profile)
        assert already_scored.is_file()
        complete.touch()
        print(f"Completed {target}", flush=True)
    except Exception:
        failures.append(target)
        traceback.print_exc()
raise SystemExit(bool(failures))
