import re
import eval_perf
from v2.core import catalogue, Task
from v2.data_tasks import BASE
from .cases import EDGES, MALFORMED, INTEGRITY

WEIGHTS = dict(functional=35, boundary=20, malformed=20, integrity=15, resources=10)
QUEUE = """static int seen[3000];static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
void *consume(void *unused){for(int i=0;i<3000;i++){int v=-1;transfer(&q,&v,0);assert(v>=0&&v<3000);pthread_mutex_lock(&lock);seen[v]++;pthread_mutex_unlock(&lock);}return NULL;}"""
SQL_MIX = (
    BASE
    + """INSERT INTO services VALUES('api2','web'),('other','idle');
INSERT INTO events VALUES (11,'api',1,200,10,'a'),(3,'api',2,500,10,'a'),(22,'api',2,500,7,NULL),(12,'db',4,429,18,'a'),(6,'db',4,500,11,''),(8,'db',7,200,7,''),(4,'api2',1,503,3,'a'),(5,'api2',3,504,5,NULL),(1,'api2',4,200,5,NULL);
INSERT INTO ledger VALUES ('a',15),('a',15),('a',-2),('',7),('orphan',9);"""
)
SQL_LOAD = (
    BASE
    + """WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM s WHERE n<500)
INSERT INTO events SELECT n,case when n%2=1 then 'db' else 'api' end,n%30,case when n%5=1 then 503 else 200 end,n%13,case when n%3=1 then null else 'x'||(n%17) end from s;
INSERT INTO ledger SELECT ticket,seq%20-10 FROM events WHERE ticket IS NOT NULL;"""
)


def build():
    tasks = {
        k: t
        for k, t in catalogue().items()
        if t.suite in ("python", "bash", "c", "sql", "maintenance")
    }
    for p in eval_perf.TASKS:
        lang = p["lang"]
        key = "perf-" + p["name"]
        test = {
            "c": eval_perf.C_CORRECT,
            "python": eval_perf.PY_CORRECT,
            "bash": eval_perf.SH_CORRECT,
        }[lang]
        ref = {
            "c": """#include <stddef.h>
#include <stdlib.h>
void range_sums(const int*a,size_t n,const size_t*l,const size_t*h,size_t q,long long*out){
long long*p=calloc(n+1,sizeof(*p));for(size_t i=0;i<n;i++)p[i+1]=p[i]+a[i];for(size_t i=0;i<q;i++)out[i]=p[h[i]+1]-p[l[i]];free(p);}""",
            "python": "def dedupe(items):return list(dict.fromkeys(items))",
            "bash": """top_freq(){ awk '{n[$0]++} END{for(v in n)print n[v],v}' "$1"|sort -rn|head -10; }""",
        }[lang]
        tasks[key] = Task(
            lang, p["name"], p["sig"] + " " + p["task"], ref, {"test": test}
        )
    tasks["quality-code"] = Task(
        "python",
        "reverse_expression",
        "Write a Python expression reversing string s.",
        "s[::-1]",
        {
            "test": 'from solution import reverse\nassert reverse("abc")=="cba"\nprint("PASS")'
        },
    )
    return tasks


def extra(t, block):
    if t.suite == "c":
        pre = t.checks["test"].split("int main")[0]
        return (
            "#include <assert.h>\n#include <stdint.h>\n#include <limits.h>\n#include <string.h>\n"
            + pre
            + (QUEUE if t.name == "producer_queue" else "")
            + "\nint main(void){\n"
            + block
            + '\nputs("PASS");return 0;}'
        )
    if t.suite == "bash":
        return "source solution.sh || exit 1\n" + block + "\necho PASS"
    header = (
        "from app import report"
        if t.suite == "maintenance"
        else re.search("from solution import [^\\n]+", t.checks["test"])[0]
    )
    return header + "\n" + block + '\nprint("PASS")'


def cases(k, t):
    result = {"functional": t.checks}
    if t.suite == "sql":
        for dim, seed in [
            ("boundary", BASE + EDGES[k]),
            ("integrity", SQL_MIX),
            ("resources", SQL_LOAD),
        ]:
            result[dim] = dict(t.checks, fixtures=[seed])
        return result
    edges = EDGES.get(
        k, 'assert all(reverse(s)==s[::-1] for s in ("","a","🙂ßa","abbc"))'
    )
    for dim, block in [
        ("boundary", edges),
        ("malformed", MALFORMED.get(k)),
        ("integrity", INTEGRITY.get(k)),
    ]:
        if block:
            result[dim] = dict(t.checks, test=extra(t, block))
    if t.suite == "maintenance":
        import ast

        rows = [
            ast.literal_eval(line.split(";")[0][5:])
            for line in t.checks["test"].splitlines()
            if line.startswith("rows=")
        ]
        block = f"""from copy import deepcopy
from transform import convert
assert callable(convert)
for rows in {rows!r}:
 original=deepcopy(rows)
 a=report(iter(rows));b=report(iter(rows))
 assert rows==original and a==b"""
        result["integrity"] = dict(t.checks, test=extra(t, block))
    if k == "perf-range_sums":
        result["resources"] = dict(
            test=extra(
                t,
                "static int a[50000];static size_t l[50000],h[50000];static long long out[50000];for(int i=0;i<50000;i++){a[i]=1;h[i]=i;}range_sums(a,50000,l,h,50000,out);for(int i=0;i<50000;i++)assert(out[i]==i+1);",
            )
        )
    if k == "perf-dedupe":
        result["resources"] = dict(
            test=extra(t, "assert dedupe(list(range(30000))*3)==list(range(30000))")
        )
    if k == "perf-top_freq":
        result["resources"] = dict(
            test=extra(
                t,
                """awk 'BEGIN{for(i=0;i<50000;i++)print "abc"}' > data; [ "$(top_freq data)" = "50000 abc" ] || exit 1""",
            )
        )
    return result


def score(flags):
    if (
        not flags
        or set(flags) - set(WEIGHTS)
        or not {"functional", "boundary", "resources"} <= set(flags)
        or any(type(x) != bool for x in flags.values())
    ):
        raise ValueError("Invalid V3 dimensions")
    return round(
        100
        * sum(WEIGHTS[k] for k in flags if flags[k])
        / sum(WEIGHTS[k] for k in flags),
        2,
    ), all(flags.values())


def payload(k, t):
    return dict(
        key=k,
        suite=t.suite,
        name=t.name,
        reference=t.reference if t.suite == "sql" else "",
        cases=cases(k, t),
    )
