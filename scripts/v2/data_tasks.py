"""SQL result-set comparison and repair tickets with executable regressions."""

from .core import Task, encode

SCHEMA = """CREATE TABLE services(id TEXT PRIMARY KEY, team TEXT);
CREATE TABLE events(seq INTEGER PRIMARY KEY, service TEXT, minute INT, status INT, ms INT, ticket TEXT);
CREATE TABLE ledger(ticket TEXT, cents INT);"""
SQL = [
    (
        "availability",
        "For each service with requests, return service and percentage of requests below 500 rounded to two decimals. Sort by service.",
        "select service,round(avg(status<500)*100,2) from events group by service order by 1",
    ),
    (
        "idle",
        "Service IDs without any requests in the inclusive minute range 2..5 in ascending order.",
        "select id from services where not exists(select 1 from events where service=id and minute between 2 and 5) order by id",
    ),
    (
        "team_cost",
        "For every team return team and total ledger cents across distinct tickets observed by the team. Sum all postings for a ticket once per team. Include zero. Order by team.",
        "with p as(select distinct team,ticket from services join events on service=id) select team,coalesce(sum(cents),0) from (select distinct team from services) left join p using(team) left join ledger using(ticket) group by team order by team",
    ),
    (
        "rolling_slo",
        "Return seq and number of failures (status >=500) for this service over minutes [minute-2,minute], including all same-minute peers. Sort by seq.",
        "select seq,sum(status>=500) over(partition by service order by minute range between 2 preceding and current row) from events order by seq",
    ),
    (
        "slowest",
        "Return service and seq of the slowest event per service, ties earliest minute then smallest seq. Order by service.",
        "select service,seq from (select *,row_number() over(partition by service order by ms desc,minute,seq) n from events) where n=1 order by service",
    ),
    (
        "retry_chains",
        "Return non-null ticket and attempt count for tickets with more than one event, descending count then ticket ascending.",
        "select ticket,count(*) from events where ticket is not null group by ticket having count(*)>1 order by 2 desc,1",
    ),
    (
        "orphan_charges",
        "List ledger ticket and summed cents for tickets with no event, ordered by ticket. Ledger ticket IDs are non-null.",
        "select ticket,sum(cents) from ledger l where not exists(select 1 from events e where e.ticket=l.ticket) group by ticket order by ticket",
    ),
    (
        "status_flips",
        "Return seq where service changes between success (<500) and failure. Order events by minute then seq within service. Output sorted by seq.",
        "select seq from (select *,lag(status>=500) over(partition by service order by minute,seq) prev from events) where prev!=(status>=500) order by seq",
    ),
    (
        "first_recovery",
        "For each failed event (>=500), return its seq and minutes until the next successful event for that service or NULL. Compare (minute,seq). Sort by seq.",
        "select a.seq,(select min(b.minute)-a.minute from events b where b.service=a.service and (b.minute,b.seq)>(a.minute,a.seq) and b.status<500) from events a where a.status>=500 order by 1",
    ),
    (
        "deduplicate",
        "For every non-null ticket keep only the last event by minute then seq. Keep every unticketed event. Output seq sorted ascending.",
        "select seq from (select *,row_number() over(partition by ticket order by minute desc,seq desc) n from events) where ticket is null or n=1 order by seq",
    ),
    (
        "median_latency",
        "Return service and median ms, averaging the middle pair for even counts. Exclude idle services. Order by service.",
        "with q as(select *,row_number() over(partition by service order by ms) i,count(*) over(partition by service) n from events) select service,avg(ms) from q where i in ((n+1)/2,(n+2)/2) group by service order by service",
    ),
    (
        "minute_grid",
        "Return every service and each minute 0 through 5 inclusive with its event count, including zeros. Sort by service then minute.",
        "with recursive m(x) as(values(0) union all select x+1 from m where x<5) select id,x,count(seq) from services cross join m left join events on service=id and minute=x group by 1,2 order by 1,2",
    ),
    (
        "failure_islands",
        "Return service, first minute, last minute of maximal consecutive runs of distinct minutes with at least one 5xx. Order by service and first minute.",
        "with f as(select distinct service,minute from events where status between 500 and 599), g as(select *,minute-row_number() over(partition by service order by minute) grp from f) select service,min(minute),max(minute) from g group by service,grp order by 1,2",
    ),
    (
        "latency_delta",
        "For each service with samples on both sides of minute 4, return service and change in mean ms (minute >=4 minus earlier), rounded to 2 decimals. Sort by service.",
        "select service,round(avg(case when minute>=4 then ms end)-avg(case when minute<4 then ms end),2) d from events group by service having d is not null order by 1",
    ),
    (
        "reconcile",
        "Return every non-null event or ledger ticket, its request count, and net posted cents. Fill missing totals with zero. Sort by ticket.",
        "with t as(select ticket from events where ticket is not null union select ticket from ledger) select ticket,(select count(*) from events e where e.ticket=t.ticket),coalesce((select sum(cents) from ledger l where l.ticket=t.ticket),0) from t order by ticket",
    ),
]
BASE = """DELETE FROM services; DELETE FROM events; DELETE FROM ledger;
INSERT INTO services VALUES('api','web'),('db','data'),('ui','web'),('idle','infra');"""
FIXTURES = [
    BASE,
    BASE
    + """INSERT INTO events VALUES(1,'api',0,500,10,'a'),(2,'api',1,503,55,'a'),(3,'api',1,200,55,'a'),(4,'db',2,404,3,NULL),(5,'api',5,200,25,NULL),(6,'db',4,501,55,'b'),(7,'ui',3,200,60,'a'),(8,'api',6,503,9,'c');
INSERT INTO ledger VALUES('a',90),('a',-30),('b',50),('orphan',20);""",
    BASE
    + """INSERT INTO events VALUES(9,'ui',4,200,5,'d'),(8,'ui',4,503,7,'e'),(7,'ui',2,500,7,'d'),(6,'db',3,500,5,'e'),(5,'db',6,204,9,NULL),(4,'db',4,500,8,NULL),(3,'ui',1,200,9,'e'),(2,'api',8,501,3,'z');
INSERT INTO ledger VALUES('d',0),('e',-5),('f',8),('f',7);""",
]

# Each ticket provides two interacting modules and a stable public API.
REPAIRS = [
    (
        "currency",
        "Convert decimal strings to integer cents, rounding half up per row. Sum the cents.",
        "int(float(x)*100)",
        "int((Decimal(x)*100).quantize(Decimal(1),rounding=ROUND_HALF_UP))",
        "sum",
        [(["1.005", "-0.015"], 99), (["0.29"], 29)],
    ),
    (
        "durations",
        "Convert strings ending in ms or s (whole numbers) to milliseconds. Return their sum.",
        "int(x.rstrip('ms'))",
        "int(x[:-2]) if x.endswith('ms') else 1000*int(x[:-1])",
        "sum",
        [(["2s", "15ms"], 2015), (["0s", "1s"], 1000)],
    ),
    (
        "headers",
        "Return a dict of lowercase trimmed header names to stripped values, splitting only at the first colon. Last value wins.",
        "tuple(x.split(':'))",
        "(x.split(':',1)[0].strip().lower(),x.split(':',1)[1].strip())",
        "dict",
        [
            (["Host: a:b", " Host : q"], {"host": "q"}),
            (["Time: 11:00"], {"time": "11:00"}),
        ],
    ),
    (
        "labels",
        "Return unique stripped case-folded labels, sorted ascending, preserving empty label.",
        "x.lower()",
        "x.strip().casefold()",
        "unique",
        [([" A", "a", "B"], ["a", "b"]), (["ß", "SS", ""], ["", "ss"])],
    ),
    (
        "timezone",
        "Return a sorted list of UTC hour numbers from offset-aware ISO timestamps.",
        "datetime.fromisoformat(x).hour",
        "datetime.fromisoformat(x).astimezone(timezone.utc).hour",
        "sorted",
        [
            (["2026-01-01T00:00:00+02:00", "2026-01-02T01:00:00+00:00"], [1, 22]),
            (["2026-01-01T20:00:00-05:00"], [1]),
        ],
    ),
    (
        "latency",
        "Return the maximum integer ms from [end,start] pairs, clamping negative differences to zero. Empty result is zero.",
        "x[1]-x[0]",
        "max(0,x[0]-x[1])",
        "peak",
        [([[9, 2], [2, 6]], 7), ([[2, 7]], 0)],
    ),
    (
        "quote_csv",
        "Return the second column of each single-line CSV record. Handle quoted commas and doubled quotes.",
        "x.split(',')[1]",
        "next(csv.reader([x]))[1]",
        "list",
        [(['x,"a,b"', '"x,y",z'], ["a,b", "z"]), (['a,"b""c"'], ['b"c'])],
    ),
    (
        "status_groups",
        "Count each HTTP status class as strings like 2xx, 5xx. Inputs are integers.",
        "str(x)",
        "str(x//100)+'xx'",
        "counts",
        [([200, 201, 503], {"2xx": 2, "5xx": 1}), ([404, 429], {"4xx": 2})],
    ),
    (
        "null_filter",
        "Remove only None. Preserve order, duplicates and falsy values.",
        "x or None",
        "x",
        "present",
        [([0, None, "", 2], [0, "", 2]), ([False, False], [False, False])],
    ),
    (
        "paths",
        "Return sorted unique POSIX paths after lexical normalization. Never access the filesystem.",
        "x.rstrip('/')",
        "posixpath.normpath(x)",
        "unique",
        [(["/a//b", "/a/./b", "/"], ["/", "/a/b"]), (["a/../c"], ["c"])],
    ),
    (
        "versions",
        "Return lists of numeric components sorted as versions. Keep duplicates. Versions are dot-separated integers.",
        "x.split('.')",
        "list(map(int,x.split('.')))",
        "sorted",
        [(["1.10", "1.2"], [[1, 2], [1, 10]]), (["2", "2.0"], [[2], [2, 0]])],
    ),
    (
        "batches",
        "Sum the number of full or partial pages for independent [row count, positive capacity] batches.",
        "x[0]//x[1]",
        "(x[0]+x[1]-1)//x[1]",
        "sum",
        [([[3, 2], [4, 2]], 4), ([[0, 3], [1, 3]], 1)],
    ),
    (
        "retries",
        "Return the count of retries per ID. Keep IDs with zero retries. Each row is an ID.",
        "x.lower()",
        "x",
        "retry",
        [(["A", "a", "A"], {"A": 1, "a": 0}), (["z"], {"z": 0})],
    ),
    (
        "overrides",
        "Return final key=value bindings. Split once and preserve empty values. Last assignment wins.",
        "tuple(x.split('='))",
        "tuple(x.split('=',1))",
        "dict",
        [(["x=a=b", "y="], {"x": "a=b", "y": ""}), (["x=1", "x=0"], {"x": "0"})],
    ),
    (
        "units",
        "Sum sizes expressed as integer KiB or MiB, in bytes.",
        "int(x[:-3])*1000",
        "int(x[:-3])*(1024 if x.endswith('KiB') else 1048576)",
        "sum",
        [(["2KiB", "1MiB"], 1050624), (["0MiB", "3KiB"], 3072)],
    ),
    (
        "floor_minute",
        "Return counts by floor minute for signed epoch seconds. Use integer keys.",
        "int(x/60)",
        "x//60",
        "counts",
        [([-1, 0, 59], {-1: 1, 0: 2}), ([-61, 60], {-2: 1, 1: 1})],
    ),
    (
        "nested_defaults",
        "Return nested setting cfg.limit for each row, defaulting to 7 only when absent or cfg is null. Preserve zero.",
        "x.get('cfg',{}).get('limit') or 7",
        "(x.get('cfg') or {}).get('limit',7)",
        "list",
        [([{"cfg": None}, {"cfg": {"limit": 0}}], [7, 0]), ([{}], [7])],
    ),
    (
        "deletion",
        "Return dict of last key/value pairs excluding keys whose final value is None. Do not resurrect deleted keys.",
        "tuple(x)",
        "tuple(x)",
        "delete",
        [([["x", 1], ["x", None]], {}), ([["x", None], ["x", 0]], {"x": 0})],
    ),
    (
        "escape",
        "Encode individual text path segments using URL percent encoding, including slash and spaces. Preserve order.",
        "quote(x)",
        "quote(x,safe='')",
        "list",
        [(["a/b", "x y"], ["a%2Fb", "x%20y"]), (["é"], ["%C3%A9"])],
    ),
    (
        "endpoint",
        "Return counts of request paths without query strings or fragments, default / for an empty path. Inputs may be absolute URLs.",
        "x.split('?')[0]",
        "urlsplit(x).path or '/'",
        "counts",
        [(["https://host/a?a=1", "/a#x"], {"/a": 2}), (["https://host"], {"/": 1})],
    ),
]
REDUCE = {
    "sum": "sum(v)",
    "dict": "dict(v)",
    "unique": "sorted(set(v))",
    "sorted": "sorted(v)",
    "peak": "max(v,default=0)",
    "list": "v",
    "counts": "dict(Counter(v))",
    "present": "[x for x in v if x is not None]",
    "retry": "{k:n-1 for k,n in Counter(v).items()}",
    "delete": "{k:x for k,x in dict(v).items() if x is not None}",
}
IMPORTS = """from decimal import Decimal,ROUND_HALF_UP
from datetime import datetime,timezone
from urllib.parse import quote,urlsplit
import posixpath,csv
def convert(x): return """


def tasks():
    for name, spec, ref in SQL:
        yield Task(
            "sql",
            name,
            "Return just one read-only SQLite SELECT or WITH query. Return only the specified columns in order. Data are non-null except events.ticket. "
            + spec
            + "\n"
            + SCHEMA,
            ref,
            {"schema": SCHEMA, "fixtures": FIXTURES},
            "Expert" if "over(" in ref else "Advanced",
        )
    for name, spec, bug, fix, op, cases in REPAIRS:
        if op == "sum":
            cases = [*cases, (cases[0][0] * 2, cases[0][1] * 2)]
        app = "from transform import convert\nfrom collections import Counter\ndef report(rows):\n    v=[convert(x) for x in rows]\n    return "
        start = {
            "transform.py": IMPORTS + bug,
            "app.py": app
            + (
                "dict(v)"
                if op == "delete"
                else REDUCE[op]
                .replace("dict(v)", "dict(reversed(v))")
                .replace("sum(v)", "sum(set(v))")
            ),
        }
        target = {"transform.py": IMPORTS + fix, "app.py": app + REDUCE[op]}
        prompt = (
            "Repair the Python 3 modules below using the standard library. Keep app.report(rows) and transform.convert(x). Do not mutate inputs. Support one-shot iterators and empty input. Return a JSON object with both filenames and their complete source strings, no markdown.\n"
            + spec
            + "\n"
            + encode(start)
        )
        test = "from app import report\nfrom copy import deepcopy\n"
        for rows, expected in [
            *cases,
            (
                [],
                0
                if op in ("sum", "peak")
                else {}
                if op in ("counts", "retry", "delete", "dict")
                else [],
            ),
        ]:
            test += f"rows={rows!r}; old=deepcopy(rows); assert report(iter(rows))=={expected!r} and rows==old\n"
        yield Task(
            "maintenance",
            name,
            prompt,
            encode(target),
            {"files": start, "test": test + 'print("PASS")'},
            "Advanced",
        )
