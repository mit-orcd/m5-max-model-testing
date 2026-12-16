"""Publish model efficiency and individual trial outcomes without mixing profiles."""

import csv, json
from collections import Counter, defaultdict
from html import escape
from .budget import band


def breakdown(usage):
    calls = json.loads(usage) if usage else []

    def total(key):
        if calls and all(type(c.get(key)) is int for c in calls):
            return sum(c[key] for c in calls)

    return (
        total("completion_tokens"),
        total("reasoning_tokens"),
        total("answer_tokens"),
        band(
            max(c["completion_tokens"] for c in calls)
            if total("completion_tokens") is not None
            else None
        ),
    )


def render(db, folder):
    from .pages import page

    rows = []
    for (
        profile,
        machine,
        target,
        run,
        suite,
        task,
        trial,
        passed,
        seconds,
        usage,
        loop,
    ) in db.execute(
        "SELECT * FROM budget_trials ORDER BY profile,machine,target,run,task,trial"
    ):
        rows.append(
            [
                profile,
                machine,
                target,
                suite or "unknown",
                task,
                trial,
                passed,
                seconds,
                *breakdown(usage),
                loop,
                run,
            ]
        )
    for m, t, s, name, i, st, sec, n, rid in db.execute(
        """SELECT r.machine,r.target,r.suite,p.task,t.trial,t.status,t.time_s,t.completion_tokens,r.id FROM trials t JOIN runs r ON t.run=r.id JOIN benchmarks b ON r.suite=b.suite JOIN problems p ON t.problem=p.id WHERE r.selected AND b.category='coding' ORDER BY r.machine,r.target,r.suite,p.task,t.trial"""
    ):
        rows.append(
            [
                "V1 coding",
                m,
                t,
                s,
                name,
                i,
                None
                if st == "truncated" or st.startswith("http_error")
                else int(st == "pass"),
                sec,
                n,
                None,
                None,
                band(n),
                None,
                rid,
            ]
        )
    with (folder / "budget-trials.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "profile machine model suite task trial accepted seconds tokens reasoning_tokens answer_tokens budget_per_request loop_detected run".split()
        )
        w.writerows(rows)
    cur = db.execute(
        "SELECT * FROM budget_history ORDER BY version,target,original_machine,suite,task,condition,trial"
    )
    history = [dict(row) for row in cur]
    with (folder / "recoveries.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow([x[0] for x in cur.description])
        w.writerows(r.values() for r in history)
    loop_rows = []
    for key in sorted({tuple(r[:3]) for r in rows if r[12]}):
        matches = Counter(r[6] for r in rows if tuple(r[:3]) == key and r[12])
        bars = "".join(
            f'<i class="{style}" style="width:{100 * matches[k] / sum(matches.values())}%"></i>'
            for k, style in [(1, "recovered"), (0, "incorrect"), (None, "incomplete")]
        )
        loop_rows.append(
            f'<tr><td>{escape(" · ".join(key))}</td><td><div class="stack">{bars}</div></td><td>{matches[1]}</td><td>{matches[0]}</td><td>{matches[None]}</td></tr>'
        )
    comparisons = []
    for target, task, trial, before, after, result, detected in db.execute("""
        SELECT h.target, h.task, h.trial, b.seconds, h.seconds, h.outcome, h.loop_detected
        FROM budget_history h JOIN budget_replays b USING(key)
        WHERE h.loop_rerun ORDER BY h.target,h.task,h.trial
    """):
        flag = "yes" if detected else "no"
        comparisons.append(
            f"<tr><td>{escape(target)}</td><td>{escape(task)}</td><td>{trial + 1}</td>"
            f"<td>{before:,.1f} s</td><td>{after:,.1f} s</td><td>{flag}</td><td>{result}</td></tr>"
        )
    timings = (
        "<section><table><tr><th>Model</th><th>Problem</th><th>Trial</th>"
        "<th>Previous time</th><th>Retry time</th><th>Repeated again</th><th>Retry outcome</th></tr>"
        + "".join(comparisons)
        + "</table></section>"
        if comparisons
        else ""
    )
    counts = Counter(r["outcome"] for r in history)
    groups = defaultdict(Counter)
    for r in history:
        groups[r["version"], r["target"]][r["outcome"]] += 1
    parts = []
    for (v, target), c in sorted(
        groups.items(), key=lambda p: (-sum(p[1].values()), p[0])
    ):
        bars = "".join(
            f'<i class="{k}" style="width:{100 * c[k] / max(1, sum(c.values()))}%"></i>'
            for k in ("recovered", "incorrect", "incomplete", "pending")
        )
        parts.append(
            f'<tr><td>V{v} · {escape(target)}</td><td><div class="stack">{bars}</div></td><td>{sum(c.values())}</td><td>{c["recovered"]}</td><td>{c["incorrect"]}</td><td>{c["incomplete"]}</td><td>{c["pending"]}</td></tr>'
        )
    err = db.execute("select count(*) from budget_errors").fetchone()[0]
    cards = "".join(
        f"<div class=box><small>{title}</small><span class=big>{n:,}</span></div>"
        for title, n in [
            ("Original limit stops", len(history)),
            ("Recovered passes", counts["recovered"]),
            ("Still incomplete", counts["incomplete"]),
            ("Awaiting result", counts["pending"]),
        ]
    )
    body = (
        """<style>
.stack{display:flex;background:#34465b;height:10px;min-width:100px;border-radius:5px;overflow:hidden}.recovered{background:#53d1be}.incorrect{background:#ee946a}.incomplete{background:#efd16b}.pending{background:#455970}
th,td{font-size:14px;white-space:nowrap;text-align:right}th:first-child,td:first-child{text-align:left}
#points svg{min-width:650px;width:100%}label{font-size:13px;color:#adc1d6}label select{display:block;margin-top:5px}
#points text{fill:#c1d2e7;font-family:system-ui,sans-serif}.pill{color:#5de0c3;font-weight:650}.warn{color:#ffce75}
#records{max-height:520px}thead th{position:sticky;top:0;background:#15212f}
</style><div class=tag>BENCHMARKS · RESPONSE BUDGETS</div>
<h1>What does a correct answer cost?</h1>
<p>A correct answer earns full credit even above 4,096 tokens. We flag requests above 16,384 separately. At the safety limit of 32,768 tokens or the remaining context, unfinished trials stay outside accuracy. Timings and token totals still include them.</p>
<div class=row><a href="#compare">Compare models</a><a href="#loops">Repetition</a><a href="#recovery">Recoveries</a><a href="#details">Individual trials</a><a href="budget-trials.csv">Download trials</a><a href="recoveries.csv">Recovery ledger</a></div>
<h2 id=compare>Accuracy and cost</h2><p>Choose a profile and machine. The upper left combines higher accuracy with lower cost. Lines mark the medians of the displayed models. Compare like workloads and coverage. A partial run can look better if it has only answered easy questions.</p>
<div class=row><label>Profile<select id=profile></select></label><label>Machine<select id=machine></select></label><label>Suite<select id=suite></select></label><label>Cost axis<select id=metric><option value=tokens>Tokens per trial</option><option value=seconds>Seconds per trial</option><option value=cost>Seconds per solved problem</option></select></label></div>
<section class=box id=points></section>
<p id=caption></p><section id=summary></section>
<h2>Accepted answers above budget</h2><p>Each bar shows the share of correct trials with at least one request above 4,096 tokens. Only trials with measured token use enter this percentage.</p><section id=over></section>
<h2>Reasoning and answer tokens</h2><section id=split></section>
<p>We use server counts or tokenize the separately returned reasoning and answer fields. Hidden reasoning is unobservable. Separately tokenized fields exclude template overhead. Missing telemetry stays unknown. We never turn character counts into token counts. Token totals include all calls in a trial. Operations uses two calls. Time per solution includes time spent on failed and incomplete trials divided by distinct solved problems.</p>
<h2 id=loops>Answers before repetition</h2><p>Across all profiles with detection enabled. Teal counts trials where the first complete answer passed the usual grader. Orange means it failed. Yellow means no complete answer could be graded. Tokens and time include the repeats observed before stopping. Older runs retain their original scores.</p>"""
        + f"""<section><table><tr><th>Profile · machine · model</th><th>Loop outcomes</th><th>Accepted before loop</th><th>Incorrect</th><th>Incomplete</th></tr>{"".join(loop_rows) or '<tr><td colspan="5">No loops recorded yet.</td></tr>'}</table></section><p>{sum(bool(r["loop_rerun"]) for r in history)} earlier looping trials rerun. Each retry replaces its predecessor only in the summary. Times include the full captured response on each attempt.</p>{timings}
<h2 id=recovery>What happened on retry?</h2><p>These AMD runs repeat the selected V1 and original V2 trials that hit their limits. V1 used several historical caps. Source machines, original and replay weights, and outcomes are in the ledger. A retry on different hardware, prompts or reasoning settings cannot isolate the effect of budget alone.</p>
<div class=grid>"""
        + cards
        + f"""</div><p>{err} recorded infrastructure errors are unscored. Pending includes retries awaiting a valid result. Teal means recovered, orange incorrect, yellow incomplete and grey pending.</p><section><table><tr><th>Original model</th><th>Retry progress</th><th>Total</th><th>Recovered</th><th>Incorrect</th><th>Incomplete</th><th>Pending</th></tr>{"".join(parts)}</table></section>
<h2 id=details>Individual trials</h2><p>Uses the filters above. Historical limit stops are shown as incomplete here. Their original grades remain in SQLite.</p><div class=row><input id=find type=search placeholder="Find a model or problem" aria-label="Search trials"><select id=scope aria-label="Outcome"><option value=all>All trials</option><option value=over>Over budget</option><option value=accepted>Correct over budget</option><option value=loops>Repetition detected</option><option value=missing>Incomplete</option></select></div><section id=records></section>"""
    )
    # No raw prompts or model output is embedded in the interactive chart.
    data = json.dumps(
        [r[:-1] for r in rows], ensure_ascii=True, separators=(",", ":")
    ).replace("<", "\\u003c")
    js = (
        __import__("pathlib").Path(__file__).with_name("budget_charts.js")
    ).read_text()
    (folder / "budgets.html").write_text(
        page(
            "Response budgets",
            body + "<script>const trials=" + data + ";\n" + js + "</script>",
        )
    )
