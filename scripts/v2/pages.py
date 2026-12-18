"""Static version directory, scored run summaries and searchable prompt catalogue."""

import csv, json, sqlite3
from html import escape as esc
from .core import COUNTS, ROOT, TIERS

LABELS = dict(
    c="C systems programming",
    python="Python",
    bash="Bash and Linux",
    sql="SQL and data processing",
    maintenance="Software maintenance",
    operations="Linux operations and reliability",
    research="Document research",
    enterprise="Business workflows",
)
DESCRIPTION = dict(
    c="Memory, parsing, boundaries and synchronization",
    python="Streams, scheduling, concurrent work and data structures",
    bash="Portable scripts, log handling and rollback",
    sql="Rolling windows, joins, deduplication and reconciliation",
    maintenance="Repair two interacting Python modules",
    operations="40 families with incident, normal and incomplete evidence",
    research="Decisions grounded in approved documents",
    enterprise="Extraction, triage, multilingual requests and tool selection",
)
STYLE = """*{box-sizing:border-box}body{margin:0;background:#ffffff;color:#202839;font:16px/1.55 system-ui,sans-serif}main{width:min(1120px,92%);margin:auto;padding-bottom:5rem}nav{display:flex;flex-wrap:wrap;align-items:center;gap:.6rem 1.5rem;padding:22px 0;border-bottom:1px solid #e1e7f0}a{color:#185eb4;text-underline-offset:4px}nav a{text-decoration:none}h1{font-size:clamp(2rem,4vw,3.5rem);line-height:1.08;letter-spacing:-.04em;margin:18px 0}h2{margin:2.5rem 0 .5rem;letter-spacing:-.025em}p{max-width:85ch;color:#35465f}.tag{font-size:.78rem;letter-spacing:.13em;font-weight:700;color:#116b61;margin-top:3rem}.box{background:#ffffff;border:1px solid #e1e7f0;border-radius:12px;padding:1.2rem;margin-top:1rem}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(245px,1fr));gap:14px}.grid .box{margin:0}.big{font-size:2rem;font-weight:650;display:block}small{color:#53647a}.track{background:#e1e7f0;height:6px;border-radius:3px;margin:14px 0}.track i{display:block;background:#75cfb9;height:100%;border-radius:3px}details{border-bottom:1px solid #e1e7f0}summary{cursor:pointer;padding:12px 3px}summary small{float:right}pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:1rem;font:14px/1.6 ui-monospace,monospace;background:#f4f7fb;max-height:60vh;overflow:auto}input,select{color:inherit;background:#ffffff;padding:12px;font-size:1em;max-width:100%;border:1px solid #e1e7f0;border-radius:6px}section{overflow:auto}table{width:100%;border-collapse:collapse}td,th{padding:10px;text-align:left;border-bottom:1px solid #e1e7f0}th{color:#116b61}code{color:#35465f}.row{display:flex;gap:16px;align-items:center;flex-wrap:wrap}button{cursor:pointer}h3{margin-top:2rem}@media(max-width:650px){summary small{float:none;display:block}.box{padding:.9rem}}"""


def page(title, body):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Local model benchmarks</title><style>{STYLE}{(ROOT / 'scripts/soft-light.css').read_text()}</style><main>
<nav><a href="../">V1 · Machine results</a><a href="../compare.html">V1 comparison</a><a href="../v3/agent.html">V3 coding sessions</a><a href="../v3/">V3 replay</a><a href="../v1/budgets.html">Budget charts</a><a href="../prompt-catalogue.html">V1 prompts</a><a href="../results-data/">SQLite and history</a></nav>{body}</main></html>"""


def band(p):
    return next(
        (
            name
            for cutoff, name in zip((0.9, 0.7, 0.4, 0.15, 0.05, 0), TIERS)
            if p >= cutoff
        )
    )


def calibrate(db, cohort):
    rates = {}
    for item in cohort:
        rows = db.execute(
            """SELECT r.id FROM v2_runs r WHERE current_revision AND complete AND
        machine=? AND target=? AND json_extract(config,'$.trials')=3 AND
        json_array_length(config,'$.tasks')=300 AND json_extract(config,'$.max_tokens')=32768 ORDER BY julianday(finished_at) DESC,id LIMIT 1""",
            (item["machine"], item["target"]),
        ).fetchone()
        if not rows:
            return {}
        for task, n in db.execute(
            "SELECT task,avg(passed) FROM v2_attempts WHERE run=? GROUP BY task HAVING count(passed)>0",
            rows,
        ):
            rates.setdefault(task, []).append(n)
    return {
        t: sum(values) / len(cohort)
        for t, values in rates.items()
        if len(values) == len(cohort)
    }


def publish(database, docs, *, public_only=False):
    db = sqlite3.connect(database)
    db.row_factory = sqlite3.Row
    try:
        folder = docs / ("v1" if public_only else "v2")
        folder.mkdir(exist_ok=True)
        v1 = docs / "v1"
        v1.mkdir(exist_ok=True)
        cohort = json.loads((ROOT / "data/v2-cohort.json").read_text())
        rates = calibrate(db, cohort)

        def export(name, sql):
            cur = db.execute(sql)
            with ((v1 if name == "v1-review.csv" else folder) / name).open("w", newline="") as handle:
                w = csv.writer(handle, lineterminator="\n")
                w.writerow([x[0] for x in cur.description])
                w.writerows(cur)

        from .budget_pages import render

        render(db, folder)
        export(
            "v1-review.csv",
            "SELECT machine,target,suite,task,trial,recorded,reviewed FROM v1_grade_review JOIN runs ON runs.id=run ORDER BY machine,target,suite,task,trial",
        )
        audits = []
        for suite, old, new, n in db.execute(
            "SELECT suite,sum(recorded),sum(reviewed),count(*) FROM v1_grade_review JOIN runs ON runs.id=run GROUP BY suite"
        ):
            audits.append(
                f"<tr><td>{suite.title()}</td><td>{old:,} / {n:,}</td><td>{new:,} / {n:,}</td></tr>"
            )
        audit = f"""<h2 id="audit">Rechecking saved V1 responses</h2>
<p>These are the same recorded answers under two grading rules. The original rankings remain unchanged. This audit does not measure performance on the new problems.</p>
<section><table><tr><th>Suite</th><th>Original passes</th><th>Reviewed passes</th></tr>{"".join(audits)}</table></section>
<p>Operations now requires an accepted action and recovery check. A calculation can cite the source containing all numeric inputs without citing an unrelated event. Quality checks exact outputs, JSON content and supported string-reversal expressions. <a href="v1-review.csv">Download the audit</a>.</p>"""
        (v1 / "index.html").write_text(
            page(
                "Version 1",
                """<div class=tag>VERSION 1 · HISTORICAL BASELINE</div><h1>Original benchmark results</h1><p>The headline covers 41 coding problems and one research question with three attempts each. Six brutal coding problems and 48 operations cases are reported separately. Some Bash questions requested macOS tools on Linux. Treat those scores as platform dependent.</p><div class=row><a href="../">All machines</a><a href="../decision-quadrants/">Decision quadrants</a><a href="../prompt-catalogue.html">V1 prompts</a><a href="../results-data/results.sqlite.gz">Combined database</a></div>"""
                + audit,
            )
        )
        if public_only:
            return
        export("runs.csv", "SELECT * FROM v2_history ORDER BY started_at,id")
        export(
            "trials.csv",
            "SELECT run,task,trial,a.seconds,passed,score,grade,finish,usage,r.target,r.current_revision FROM v2_attempts a JOIN v2_runs r ON r.id=a.run ORDER BY run,task,trial",
        )
        history = list(
            db.execute("SELECT * FROM v2_history ORDER BY started_at DESC,id")
        )
        current = [r for r in history if r["current_revision"]]
        body = [
            '<div class=tag>VERSION 2 · BENCHMARK LIBRARY</div><h1>300 problems across eight suites</h1><p>Explore the tasks, inspect the exact inputs and compare completed runs. Version 1 keeps its original scores and machine charts.</p><div class=row><a href="../v1/">Version 1 archive</a><a href="#results">V2 results</a><a href="#problems">Find a problem</a><a href="#audit">Grading audit</a><a href="../results-data/results.sqlite.gz">Download SQLite</a></div>',
            '<h2 id="results">Model results · V2.2</h2><p>The 10:00 log review now asks for a single status without the noon runbook. The noon prompt specifies separate codes and 12-character evidence IDs. Correct answers earn full credit at any length. The 4,096-token target measures efficiency. Incomplete trials are excluded from accuracy. <a href="budgets.html">Explore budget charts and recoveries</a> · <a href="budgets.html#loops">Answers before repetition</a>.</p>',
        ]
        if not current:
            body.append(
                "<div class=box><strong>Full-suite V2.2 results will appear after the recovery sweep. See the recovery dashboard for individual retries.</strong><br>Reference solutions check the graders. They do not earn a place in the rankings.</div>"
            )

        def failures(run):
            short, invalid, loops, accepted = db.execute(
                """SELECT
                 count(*) FILTER (WHERE json_extract(grade,'$.reason') IN ('truncated','incomplete')),
                 count(*) FILTER (WHERE json_extract(grade,'$.reason')='invalid replay response'),
                 count(*) FILTER (WHERE json_extract(grade,'$.loops') IS NOT NULL),
                 count(*) FILTER (WHERE json_extract(grade,'$.loops') IS NOT NULL AND passed=1)
                 FROM v2_attempts WHERE run=?""",
                (run,),
            ).fetchone()
            return f"{short} incomplete trials · {invalid} invalid replay responses · {loops} loops · {accepted} accepted before repetition"

        for r in current:
            graded = db.execute(
                "SELECT count(passed) FROM v2_attempts WHERE run=?", (r["id"],)
            ).fetchone()[0]
            label = esc(r["machine"] + " / " + r["target"])
            cfg = json.loads(
                db.execute(
                    "SELECT config FROM v2_runs WHERE id=?", (r["id"],)
                ).fetchone()[0]
            )
            state = (
                "Full suite"
                if r["complete"] and len(cfg["tasks"]) == 300
                else "Subset"
                if r["complete"]
                else "Incomplete"
            )
            body.append(
                f"""<div class=box><b>{label}</b> · {state} · {esc(r["started_at"])}<p>{r["attempted"]} / 300 attempted · {r["passes"] or 0} / {graded} graded trial passes · {r["seconds"] or 0:.1f} response seconds</p><p>{failures(r["id"])}</p><small>{esc(r["runtime"])} · {esc(r["weights"])}</small>"""
            )
            for suite, n, solved, seconds, mean in db.execute(
                """SELECT t.suite,count(*),coalesce(sum(ok),0),sum(cost),sum(points)/sum(trials) FROM
             (SELECT task,max(passed) ok,sum(seconds) cost,sum(score) points,count(score) trials FROM v2_attempts WHERE run=? GROUP BY task) q
             JOIN v2_tasks t ON q.task=t.id GROUP BY t.suite""",
                (r["id"],),
            ):
                body.append(
                    f'<p>{LABELS[suite]} · {solved} solved of {n} attempted · {format(mean, ".1f") if mean is not None else "—"}/100 mean completed score · {seconds:.1f} s across all trials</p><div class=track><i style="width:{100 * solved / n}%"></i></div>'
                )
            body.append("</div>")
        earlier = [r for r in history if not r["current_revision"]]
        if earlier:
            body.append(
                '<h3 id="archive">Earlier V2 runs</h3><p>These original attempts remain available for comparison. They are excluded from the current scores and difficulty calibration. V2.0 and V2.1 used a 4,096-token ceiling. The original Flint template generated reasoning despite the requested setting.</p>'
            )
            for r in earlier:
                profile = db.execute(
                    "SELECT profile FROM budget_trials WHERE run=? LIMIT 1", (r["id"],)
                ).fetchone()
                version = profile[0] if profile else "V2"
                body.append(
                    f"<div class=box><b>{version} · {esc(r['machine'])} / {esc(r['target'])}</b> · {'Complete' if r['complete'] else 'Stopped early'} · {esc(r['started_at'])}<p>{r['passes'] or 0} / {r['attempts']} trial passes · {failures(r['id'])}</p></div>"
                )
        body.append(
            '<p>A solution counts once if any trial passes. The mean includes partial credit across completed trials. Only full credit passes. Times include every measured attempt. Compare matching task sets, trial counts and profiles. Earlier revisions remain in the downloads.</p><div class=row><a href="runs.csv">Run history</a><a href="trials.csv">Trial grades</a></div>'
        )
        body.append(
            '<h2>How V2 is scored</h2><p>Code and SQL must pass every fixture. Structured answers earn credit for correct fields and must match every required field to pass. Operations grades cover the initial assessment (10%), final status (20%), host (5%), diagnosis (15%), action (15%), recovery (15%), metric (10%) and evidence (10%). Incomplete responses are reported separately and excluded from accuracy.</p><a href="https://github.com/mit-orcd/m5-max-model-testing/blob/main/archive/benchmark-v2.md">Run V2 and interpret results</a><h2>Problem counts</h2><div class=grid>'
        )
        for suite, n in COUNTS.items():
            body.append(
                f'<div class=box><a href="#{suite}">{LABELS[suite]}</a><span class=big>{n}</span><div class=track><i style="width:{100 * n / 120:.1f}%"></i></div><small>{DESCRIPTION[suite]}</small></div>'
            )
        body.append(
            "</div><h2>How grading works</h2><p>Code runs against executable checks. SQL queries run on three databases. Maintenance uses broken two-file programs. Research requires conclusions and source IDs. Enterprise workflows check the requested fields. Operations uses separate requests at 10:00 and noon. A full pass requires every field, including the recommended action, recovery check, evidence and any calculation.</p>"
        )
        body.append(
            "<p>"
            + (
                "Difficulty averages the graded pass rates of all 18 AMD targets. Problems without a graded trial for every target remain provisional."
                if rates
                else "Difficulty labels are provisional. Calibration waits for complete three-trial runs for all 18 targets in the frozen AMD cohort."
            )
            + " The six pass-rate bands start at 90%, 70%, 40%, 15%, 5% and 0%, from Foundation to Experimental.</p>"
        )
        body.append(
            '<h2 id="problems">Problem catalogue</h2><div class=row><input type=search id=filter placeholder="Find a problem or family" aria-label="Find a problem"><a href="prompts.txt" download>Full text</a><a href="prompts.md" download>Markdown</a></div>'
        )
        markdown = []
        plain = []
        for suite in COUNTS:
            body.append(f'<h3 id="{suite}">{LABELS[suite]}</h3>')
            for t in db.execute(
                "SELECT * FROM v2_tasks WHERE suite=? ORDER BY coalesce(family,name),variant",
                (suite,),
            ):
                name = (
                    (t["family"] + " · " + t["variant"]) if t["family"] else t["name"]
                )
                title = t["id"] + " · " + name if t["family"] else t["id"]
                tier = (
                    band(rates[t["id"]])
                    if t["id"] in rates
                    else t["tier"] + " · provisional"
                )
                prompts = [p for p in (t["early_prompt"], t["prompt"]) if p]
                blocks = "".join(f"<pre>{esc(p)}</pre>" for p in prompts)
                body.append(
                    f'<details id="{t["id"]}"><summary>{esc(title)} <small>{tier}</small></summary>{blocks}</details>'
                )
                markdown.append(
                    "## "
                    + title
                    + "\n\n"
                    + "\n\n".join("~~~~text\n" + p + "\n~~~~" for p in prompts)
                )
                plain.append(title + "\n\n" + "\n\n".join(prompts))
        body.append(
            """<script>const filter=document.getElementById('filter');filter.oninput=()=>document.querySelectorAll('details').forEach(d=>d.hidden=!d.querySelector('summary').textContent.toLowerCase().includes(filter.value.toLowerCase()));function show(){const el=document.getElementById(location.hash.slice(1));if(el&&el.tagName==='DETAILS')el.open=true}show();onhashchange=show</script>"""
        )
        (folder / "index.html").write_text(page("Version 2", "".join(body) + audit))
        (folder / "prompts.txt").write_text("\n\n".join(plain) + "\n")
        (folder / "prompts.md").write_text(
            "# Version 2 benchmark prompts\n\n" + "\n\n".join(markdown) + "\n"
        )
    finally:
        db.close()
