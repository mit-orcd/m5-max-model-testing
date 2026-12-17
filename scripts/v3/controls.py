"""Positive controls for V3 only. No changes to historical references."""

OVERRIDES = {
    "python-parse_json_safely": """import json
def invalid(x):raise ValueError
def parse_json_safely(s):
 try:return json.loads(s,parse_constant=invalid)
 except ValueError:return None""",
    "python-is_valid_ipv4": """def is_valid_ipv4(s):
 parts=s.split('.')
 return len(parts)==4 and all(0<len(x)<=3 and x.isascii() and x.isdigit() and str(int(x))==x and int(x)<=255 for x in parts)""",
    "python-json_lines": r"""import json
def invalid(x):raise ValueError
def solve(chunks):
 out=[]
 for i,line in enumerate(b''.join(chunks).split(b'\n'),1):
  try:out.append((i,json.loads(line.decode(),parse_constant=invalid)))
  except ValueError:pass
 return out""",
    "bash-count_matches": 'count_matches(){ grep -Fc -e "$1" -- "$2" || [ $? = 1 ]; }',
    "bash-csv_col": """csv_col(){ python3 -c 'import csv,sys
rows=csv.reader(sys.stdin)
header=next(rows)
if sys.argv[1] not in header:sys.exit(1)
i=header.index(sys.argv[1])
for row in rows:print(row[i])' "$1"; }""",
    "bash-rotated_errors": """errors(){ python3 -c 'import gzip,sys
total=0
for path in sys.argv[1:]:
 with (gzip.open if path.endswith(".gz") else open)(path,"rb") as f:
  total+=sum(x.startswith(b"ERROR") for x in f)
print(total)' "$@"; }""",
    "bash-latency": """p95(){ python3 -c 'import sys
x=sorted(int(i) for i in sys.stdin)
print(x[(95*len(x)+99)//100-1] if x else "NA")'; }""",
    "bash-backup_rotate": """backup_rotate(){ python3 -c 'import pathlib,sys
n=int(sys.argv[2])
if n<0:sys.exit(1)
files=sorted(x for x in pathlib.Path(sys.argv[1]).glob("backup-*.tar.gz") if x.is_file())
for x in files[:max(0,len(files)-n)]:x.unlink();print(x.name)' "$1" "$2"; }""",
}


def control(k, t):
    if k.startswith("maintenance-"):
        import json

        files = json.loads(t.reference)
        files["transform.py"] += """
_original=convert
def convert(x):
    try:
        if TASK=='durations' and not x.endswith('s'):raise ValueError
        if TASK=='units' and not x.endswith(('KiB','MiB')):raise ValueError
        if TASK=='timezone' and datetime.fromisoformat(x).tzinfo is None:raise ValueError
        if TASK=='batches' and x[1]<=0:raise ValueError
        return _original(x)
    except (AttributeError,IndexError,KeyError,ZeroDivisionError) as exc:
        raise ValueError from exc
""".replace("TASK", repr(t.name))
        return json.dumps(files)
    if k == "bash-sum_stdin":
        return """sum_stdin(){ awk 'NF && $0!~/^[+-]?[0-9]+$/{bad=1} {n+=$1} END{if(bad)exit 1;print n+0}'; }"""
    if k == "bash-rotate":
        return t.reference.replace("rotate() {", 'rotate() { [ -f "$1" ] || return 1;')
    if k == "bash-active_requests":
        return t.reference.replace(
            "{s[$2]=$3}", 'NF==3&&($3=="BEGIN"||$3=="END"){s[$2]=$3}'
        )
    if k == "bash-summarize_status":
        return t.reference.replace("{v[$1]+=", "NF==2&&$2~/^[0-9][0-9][0-9]$/{v[$1]+=")
    if k == "bash-csv_to_tsv":
        return t.reference.replace("if (inq || field", "if (inq) exit 1; if (field")
    if k == "c-arena_alloc":
        return t.reference.replace(
            "void *arena_alloc(size_t n) {",
            "void *arena_alloc(size_t n) { if(n>(size_t)-1/2)return NULL;",
        )
    if k == "python-clone_graph":
        return (
            t.reference[: t.reference.index("            # tuples")]
            + """            items = tuple(cp(x) for x in o)
            return memo.setdefault(oid, items)
        return o
    return cp(obj)"""
        )
    return OVERRIDES.get(k, t.reference)
