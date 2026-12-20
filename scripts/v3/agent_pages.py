"""Render the AMD campaign from validated agent sessions."""

import csv
import json
import sqlite3
from html import escape
from pathlib import Path

from v2.pages import page

NAMES = {
    "qwen27": "Qwen 3.8 27B",
    "flint11": "Flint 1.1",
    "inkling2-mini": "Inkling 2 Mini",
}
SUITES = {
    "c": "C",
    "python": "Python",
    "bash": "Bash",
    "sql": "SQL",
    "maintenance": "Maintenance",
    "perf": "Performance",
    "quality": "Code quality",
}


def chart(rows):
    peak = max((r["seconds_per_solution"] or 0 for r in rows), default=0) or 1
    cards, times = [], []
    for r in rows:
        n, solved = r["finished"], r["solved"]
        counts = [r["first"], r["second"], r["third"], n - solved]
        labels = ["First pass", "Round 2", "Round 3", "Unsolved"]
        stops, key = [], []
        start = 0
        for color, label, count in zip(
            ("mint", "blue", "lilac", "track"), labels, counts
        ):
            stops.append(
                f"var(--{color}) {100 * start / n:.5f}% {100 * (start + count) / n:.5f}%"
            )
            key.append(
                f'<div><span><i style="background:var(--{color})"></i>{label}</span><b>{count}</b></div>'
            )
            start += count
        name = escape(NAMES.get(r["model"], r["model"]))
        model = escape(r["model"])
        cards.append(f"""<article class="solution">
        <div class="split"><a href="#{model}">{name}</a><small>{solved} of {n} solved</small></div>
        <div class="breakdown"><div class="ring" style="background:conic-gradient({",".join(stops)})">
        <div><strong>{100 * solved / n:.1f}%</strong><small>solved</small></div></div>
        <div class="keys">{"".join(key)}</div></div>
        <footer><b>+{solved - counts[0]}</b> solved after feedback</footer></article>""")
        cost = r["seconds_per_solution"]
        duration = f"{cost:,.1f} s" if cost is not None else "No solves"
        times.append(
            f'<div><div class="split"><b>{name}</b><strong>{duration}</strong></div><div class="meter"><i style="width:{100 * (cost or 0) / peak:.4f}%"></i></div></div>'
        )
    return f"""<div class="solutions">{"".join(cards)}</div>
    <article class="timing"><h3>Time per solution</h3><small>Includes generation and grading for failed attempts. Shorter is faster.</small>
    <div class="solutions">{"".join(times)}</div></article>"""


def comparisons(db, complete):
    if not complete:
        return "<p>Completed models will appear here after all problems finish.</p>"
    options = ['<option value="all">All problems</option>']
    panels = [f'<div data-suite="all">{chart(complete)}</div>']
    for suite, name in SUITES.items():
        rows = db.execute(
            """SELECT model,count(*) AS finished,
        sum(solved_at IS 1) AS first,sum(solved_at IS 2) AS second,
        sum(solved_at IS 3) AS third,count(solved_at) AS solved,
        sum(agent_sessions.seconds)/nullif(count(solved_at),0) AS seconds_per_solution
        FROM agent_sessions JOIN agent_progress USING(model)
        WHERE suite=? AND closed AND finished=(SELECT count(*) FROM v3_tasks)
        GROUP BY model ORDER BY count(solved_at) DESC,sum(agent_sessions.seconds),model""",
            (suite,),
        ).fetchall()
        if rows:
            options.append(f'<option value="{suite}">{name}</option>')
            panels.append(f'<div data-suite="{suite}" hidden>{chart(rows)}</div>')
    return f"""<div class="split"><h2>Completed suites</h2>
    <select id="suite" aria-label="Problem suite">{"".join(options)}</select></div>
    <div aria-live="polite">{"".join(panels)}</div>
    <script>
    const suite=document.getElementById('suite');
    function showSuite() {{
      document.querySelectorAll('[data-suite]').forEach(panel=>panel.hidden=panel.dataset.suite!==suite.value);
    }}
    suite.addEventListener('change',showSuite);
    showSuite();
    </script>"""


def publish(database, docs):
    db = sqlite3.connect(database)
    db.row_factory = sqlite3.Row
    try:
        folder = docs / "v3"
        rows = db.execute(
            "SELECT * FROM agent_progress ORDER BY solved DESC,seconds,model"
        ).fetchall()
        models = db.execute("SELECT * FROM agent_models ORDER BY model").fetchall()
        total = db.execute("SELECT count(*) FROM v3_tasks").fetchone()[0]
        cur = db.execute("SELECT * FROM agent_sessions ORDER BY model,task")
        with (folder / "agent-sessions.csv").open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow([x[0] for x in cur.description])
            writer.writerows(cur)
        latest = db.execute("SELECT max(finished) FROM agent_rounds").fetchone()[0]
        complete = [r for r in rows if r["finished"] == total]
        partial = [r for r in rows if r["finished"] < total]
        finished = sum(r["finished"] for r in rows)
        active = (
            ", ".join(escape(m["model"]) for m in models if m["state"] == "running")
            or "None"
        )
        status = f"Running at last update · <b>{active}</b>"
        if active == "None" and any(m["state"] == "paused" for m in models):
            status = (
                "<b>Campaign paused</b> · "
                '<a href="https://github.com/mit-orcd/m5-max-model-testing/blob/main/docs/v3/december-2026.md">December checkpoint</a>'
            )
        style = Path(__file__).with_name("agent.css").read_text()
        body = f"""<style>{style}</style>
        <div class="tag">AMD Radeon 8060S · V3</div><h1>Coding sessions</h1>
        <div class="facts"><span><b>{len(complete)} / {len(models)}</b> models complete</span>
        <span><b>{finished:,} / {total * len(models):,}</b> problems finished</span>
        <span>{status}</span></div>
        <small>Latest graded round · {escape(str(latest or "Pending"))}</small>
        <p><a href="#queue">Model queue and details</a> · <a href="agent-sessions.csv">Session CSV</a> · <a href="./#cases">Tasks and checks</a> · <a href="../results-data/">SQLite</a> · <a href="./">Historical replay</a></p>
        <p>Each problem starts fresh. After a failure the model sees its code and feedback, with up to two chances to revise it. A pass ends the session.</p>"""
        body += comparisons(db, complete)
        if partial:
            body += (
                "<h2>Partial suites</h2><p>All suites combined. Only finished problems count. Time bars use a separate scale for partial runs.</p>"
                + chart(partial)
            )
        body += '<h2 id="queue">Model queue and details</h2><p>Expand a model to inspect its weights and results by suite. Status reflects the last published checkpoint.</p>'
        for m in models:
            model = escape(m["model"])
            body += f'<details id="{model}"><summary><small>{escape(m["state"])}</small>{model}</summary>'
            if m["metadata"]:
                meta = json.loads(m["metadata"])
                body += f'<p>{escape(meta["files"][0]["name"])} · llama.cpp {escape(meta["runtime"])} · <a href="https://github.com/mit-orcd/m5-max-model-testing/blob/main/data/v3/amd/{model}.json">Raw rounds</a></p>'
                for s in db.execute(
                    "SELECT suite,count(solved_at),count(*),sum(seconds) FROM agent_sessions WHERE closed AND model=? GROUP BY suite ORDER BY suite",
                    (model,),
                ):
                    body += f"<p>{escape(s[0])} · {s[1]} of {s[2]} solved · {s[3]:.1f} seconds</p>"
            else:
                body += "<p>No rounds recorded yet.</p>"
            body += "</details>"
        (folder / "agent.html").write_text(page("V3 coding sessions", body))
    finally:
        db.close()
