"""Render the AMD campaign from validated agent sessions."""

import csv
import json
import sqlite3
from html import escape

from v2.pages import page


def chart(rows, total):
    peak = max((r["seconds_per_solution"] or 0 for r in rows), default=0) or 1
    parts = []
    for r in rows:
        n = r["finished"]
        counts = [r["first"], r["second"], r["third"], n - r["solved"]]
        bars = "".join(
            f'<span class="c{i}" style="width:{100 * v / n:.4f}%" title="{v}"></span>'
            for i, v in enumerate(counts)
        )
        cost = r["seconds_per_solution"]
        label = f"{cost:.1f} s" if cost else "—"
        model = escape(r["model"])
        parts.append(f"""<tr><td><a href="#{model}">{model}</a><br><small>{n}/{total} tested</small></td>
        <td><div class="stack">{bars}</div><small>{" / ".join(map(str, counts))}</small></td>
        <td>{r["solved"]}/{n}<br><small>{100 * r["solved"] / n:.1f}%</small></td>
        <td><div class="stack"><span class="time" style="width:{100 * (cost or 0) / peak:.4f}%"></span></div>{label}</td></tr>""")
    return (
        "<section><table><thead><tr><th>Model</th><th>Outcome by round</th><th>Solved</th><th>Time per solve</th></tr></thead><tbody>"
        + "".join(parts)
        + "</tbody></table></section>"
    )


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
        body = f"""<style>
        .stack{{display:flex;background:#28384b;height:13px;min-width:148px;border-radius:3px;overflow:hidden;margin:6px 0}}
        .c0{{background:#58d9bd}}.c1{{background:#77aeff}}.c2{{background:#c796ff}}.c3{{background:#65758b}}.time{{background:#efbc6b}}
        .key span{{display:inline-block;width:12px;height:12px;margin-right:6px;border-radius:2px}}
        .key{{display:flex;flex-wrap:wrap;gap:16px;margin:18px 0}}td{{vertical-align:middle}}section{{overflow:auto}}th:nth-child(2){{width:36%}}
        </style><div class=tag>V3 · AMD RADEON 8060S · LIVE CODING</div>
        <h1>How often does feedback fix the code?</h1>
        <p>Each problem starts fresh. If the first solution fails, the model gets its code and grader feedback for up to two revisions. Passing ends the session.</p>
        <div class=grid><div class=box>Full suites<span class=big>{len(complete)} / {len(models)}</span></div>
        <div class=box>Finished problems<span class=big>{finished:,} / {total * len(models):,}</span></div>
        <div class=box>Running at last update<span class=big>{active}</span></div></div>
        <p>Latest graded round · {escape(str(latest or "Pending"))}<br>
        <a href="#queue">Model queue and details</a> · <a href="agent-sessions.csv">Session CSV</a> · <a href="./#cases">Tasks and checks</a> · <a href="../results-data/">SQLite</a> · <a href="./">Historical replay</a></p>
        <div class=key><b><span class=c0></span>First pass</b><b><span class=c1></span>Fixed in round 2</b><b><span class=c2></span>Fixed in round 3</b><b><span class=c3></span>Unsolved</b></div>
        <p>Counts follow the legend order. Time per solve divides total generation and grading time, including failed attempts, by problems solved. Shorter gold bars mean less time. Each table has its own time scale.</p>
        <h2>Completed suites</h2>"""
        body += (
            chart(complete, total)
            if complete
            else "<p>Results enter this comparison after all 124 problems finish.</p>"
        )
        if partial:
            body += (
                "<h2>In progress</h2><p>Only closed sessions count. Task mixes differ until the suite finishes.</p>"
                + chart(partial, total)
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
