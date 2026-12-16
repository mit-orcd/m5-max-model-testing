"""Audited baseline tasks plus systems, streaming and shell extensions."""

import eval_bash, eval_code, eval_python
from .core import ROOT, Task

REF = ROOT / "docs/results/referee/kimi-k3"
SHELL = "Use Bash 3.2+ and portable POSIX utilities. Python 3 standard library is available unless explicitly excluded. No GNU-only or BSD-only flags. Locale C. Define only the requested function, with no sample invocation."
PORTABLE = {
    "find_dupes": (
        "Recursively group regular files by MD5 digest. No symlinks or whitespace in paths. Print only groups of two or more, one per line. Sort paths within each group and sort groups by first path. Use Python hashlib, not a platform-specific digest command.",
        """find_dupes() {
python3 - "$1" <<'END'
import collections,hashlib,pathlib,sys
groups=collections.defaultdict(list)
for p in pathlib.Path(sys.argv[1]).rglob('*'):
 if p.is_file():groups[hashlib.md5(p.read_bytes()).digest()].append(str(p))
for group in sorted(sorted(v) for v in groups.values() if len(v)>1):print(*group)
END
}""",
    ),
    "largest_file": (
        "Print the largest regular file path below the supplied directory, recursively. Break ties by lexicographically smallest path. No symlinks. Print nothing if empty.",
        """largest_file() {
python3 - "$1" <<'END'
import pathlib,sys
files=[p for p in pathlib.Path(sys.argv[1]).rglob('*') if p.is_file()]
if files: print(min(files,key=lambda p:(-p.stat().st_size,str(p))))
END
}""",
    ),
    "total_size": (
        "Recursively sum bytes of all regular files, including hidden files. Ignore symlinks. Names may include spaces, tabs, newlines, non-ASCII and leading dashes. Print one integer, zero for empty directories.",
        """total_size() {
python3 - "$1" <<'END'
import pathlib,sys
print(sum(p.stat().st_size for p in pathlib.Path(sys.argv[1]).rglob('*') if not p.is_symlink() and p.is_file()))
END
}""",
    ),
    "retry3": (
        "Invoke the supplied command and arguments up to three times, stop on first success and return the final exit code.",
        'retry3() { local rc i; for i in 1 2 3; do "$@" && return 0; rc=$?; done; return "$rc"; }',
    ),
    "extract_urls": (
        "Read stdin. Print http:// and https:// URLs in order, one per line. Stop at whitespace, comma, double quote or closing parenthesis. Strip a single trailing period, semicolon, colon, ! or ?. Preserve query strings.",
        (REF / "sh/extract_urls.sh").read_text(),
    ),
}
EXTRA = {
    "largest_file": """mkdir -p empty; [ -z "$(largest_file empty)" ] || exit 1
cp d/sub/big.bin 'd/a b'; [ "$(largest_file d)" = 'd/a b' ] || exit 1""",
    "total_size": """printf abc > ht/.hidden; ln -s plain.txt ht/link; [ "$(total_size ht)" = 364 ] || exit 1""",
    "retry3": """bad() { return 17; }; retry3 bad; [ $? -eq 17 ] || exit 1
ok() { echo "$1" >> calls; }; retry3 ok 'a b'; [ "$(cat calls)" = 'a b' ] || exit 1""",
    "extract_urls": """[ "$(echo 'go (https://foo.com/a), https://foo.com/b.' | extract_urls)" = 'https://foo.com/a
https://foo.com/b' ] || exit 1""",
    "count_matches": """[ "$(count_matches '.' f.txt)" = 0 ] || exit 1""",
    "top_errors": """printf 'ERROR: z\\nERROR: a\\n' > ties; [ "$(top_errors ties 2)" = '1 a
1 z' ] || exit 1""",
}


def tasks():
    for suite, mod, folder, ext in [
        ("c", eval_code, "", "c"),
        ("python", eval_python, "py", "py"),
        ("bash", eval_bash, "sh", "sh"),
    ]:
        for level, tier in [
            ("easy", "Foundation"),
            ("hard", "Advanced"),
            ("brutal", "Expert"),
        ]:
            for orig in mod.task_set(level):
                task = dict(orig)
                name = task["name"]
                ref = (
                    REF / ("brutal" if level == "brutal" else folder) / f"{name}.{ext}"
                ).read_text()
                checks = {"test": task["test"]}
                if suite == "bash":
                    if name in PORTABLE:
                        task["prompt"], ref = PORTABLE[name]
                    if name in EXTRA:
                        checks["test"] = checks["test"].replace(
                            "echo PASS", EXTRA[name] + "\necho PASS"
                        )
                    prompt = SHELL + "\n" + task["sig"] + ". " + task["prompt"]
                else:
                    if name == "csv_field":
                        ref = ref.replace(
                            "    return -1;", "    if(cap) out[0]=0; return -1;"
                        )
                        task["prompt"] += (
                            " cap is at least one. Write an empty string on out-of-range indexes. An empty line represents one empty field."
                        )
                        checks["test"] = checks["test"].replace(
                            "if (!fails)",
                            """char tiny[3] = {1,1,1}; if(csv_field("abc",0,tiny,3)!=3 || memcmp(tiny,"ab",3)) fails++;
    tiny[0]=1; if(csv_field("abc",2,tiny,3)!=-1 || tiny[0]!=0) fails++;
    if (!fails)""",
                        )
                    if name == "topological_sort":
                        checks["test"] = checks["test"].replace(
                            'print("PASS")',
                            'r=ts({"a":["b"],"alone":[]}); assert sorted(r)==["a","alone","b"] and r.index("b")<r.index("a")\nprint("PASS")',
                        )
                    if name == "path_glob":
                        checks["blocked"] = ["fnmatch", "glob", "pathlib"]
                    prompt = mod.build_prompt(task)
                actual = {
                    "lru_cache": "Standard",
                    "topological_sort": "Standard",
                    "clone_graph": "Advanced",
                    "atoi_strict": "Advanced",
                    "csv_field": "Expert",
                    "arena_alloc": "Extreme",
                }.get(name, tier)
                yield Task(suite, name, prompt, ref, checks, actual)
    from .extensions import c_tasks, python_tasks, shell_tasks

    yield from c_tasks()
    yield from python_tasks()
    yield from shell_tasks(SHELL)
