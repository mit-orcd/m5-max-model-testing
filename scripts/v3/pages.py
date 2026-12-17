"""Publish only matched comparisons. Keep failure-only archives separate."""

import csv, json, sqlite3
from html import escape
from pathlib import Path
from v2.pages import page
from .rubric import build, payload


def publish(database, docs):
    folder = docs / "v3"
    folder.mkdir(exist_ok=True)
    db = sqlite3.connect(database)
    try:
        for name, sql in [
            (
                "trials",
                "SELECT * FROM v3_history ORDER BY cohort,machine,target,task,source,trial",
            ),
            (
                "comparison",
                "SELECT * FROM v3_comparison ORDER BY cohort,machine,target,suite",
            ),
        ]:
            cur = db.execute(sql)
            with (folder / (name + ".csv")).open("w", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow([c[0] for c in cur.description])
                w.writerows(cur)
        rows = db.execute("""SELECT cohort,machine,target,task,original,ready,score,functional,boundary,malformed,integrity_check,resources
  FROM v3_history ORDER BY 1,2,3,4,source,trial""").fetchall()
        count, latest = db.execute(
            "SELECT count(*),max(graded_at) FROM v3_grades"
        ).fetchone()
        groups = db.execute(
            "SELECT cohort,count(*),count(original),sum(ready) FROM v3_history GROUP BY cohort ORDER BY cohort"
        ).fetchall()
    finally:
        db.close()
    archive = "".join(
        f"<tr><td>{escape(group)}</td><td>{n:,}</td><td>{paired:,}</td><td>{passed:,}</td></tr>"
        for group, n, paired, passed in groups
    )
    matched = [r for r in rows if r[4] is not None]
    data = json.dumps(matched, separators=(",", ":")).replace("<", "\\u003c")
    chart = Path(__file__).with_name("charts.js").read_text()
    cards = []
    for k, t in sorted(build().items()):
        checks = payload(k, t)["cases"]
        body = "".join(
            "<h4>"
            + escape(label.title())
            + "</h4><pre>"
            + escape(check.get("test") or "\n".join(check["fixtures"]))
            + "</pre>"
            for label, check in checks.items()
        )
        cards.append(
            f'<details id="{k}"><summary>{k}</summary><p>Base task</p><pre>{escape(t.prompt)}</pre>{body}</details>'
        )
    body = f"""<style>
 #pairs table,#dimensions table,#tasks table,#coverage table{{width:100%;border-collapse:collapse}}
 th,td{{padding:.55rem;text-align:right;white-space:nowrap;border-bottom:1px solid #2b394e;font-variant-numeric:tabular-nums}}
 td:first-child,th:first-child{{text-align:left}}.scroll{{overflow:auto}}.compare{{display:flex;gap:15px;flex-wrap:wrap;align-items:end;margin:20px 0}}
 select,input{{font:inherit;background:#142035;border:1px solid #52647c;color:#edf5ff;border-radius:6px;padding:9px;max-width:100%}}
 label{{font-size:.9rem}}label select{{display:block;margin-top:4px}}
 .bar{{height:9px;min-width:145px;background:#29394c;border-radius:2px;margin:5px 0}}.bar i{{height:100%;display:block;background:#9aaeee;border-radius:2px}}.bar+.bar i{{background:#53d1be}}
 .prior{{color:#b6c6ff}}.ready{{color:#5de0c3}}.lost{{color:#ffbc88}}
 #definitions pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#141e2c;padding:1em}}summary{{cursor:pointer;padding:12px 0}}
 #tasks{{max-height:450px}}thead th{{position:sticky;top:0;background:#141f30;z-index:1}}
 </style><div class=tag>VERSION 3 · SAVED CODE REPLAY</div><h1>Which answers still pass?</h1>
 <p>AMD regraded saved code from five machines. Each pair compares the original grade and the stricter checks on the same submission. No new model responses were generated for this comparison. The model list reflects available saved answers. V1 repair counts individual rounds, and V1 framing includes repeated variants of the range-sum problem.</p>
 <p><a href="#coverage">Coverage</a> · <a href="#cases">124 task definitions</a> · <a href="comparison.csv">Comparison CSV</a> · <a href="trials.csv">All trials</a> · <a href="../results-data/results.sqlite.gz">SQLite</a></p>
 <div class=compare><label>Original experiment<select id=cohort></select></label><label>Source machine<select id=machine></select></label><label>Suite<select id=suite></select></label><label>Model<select id=model></select></label></div>
 <div id=totals class=grid></div>
 <h2>Same code, two grades</h2><p><b class=prior>Original pass rate</b> above · <b class=ready>V3 all checks passed</b> below. Lost counts former passes that failed one or more V3 checks. Gains can reflect changes in harness or platform. Compare coverage before drawing conclusions about models.</p>
 <section class=scroll id=pairs></section>
 <h2>Where did earlier passes fail?</h2><p>Pass rates by dimension among previously passing answers only. A dash means there were no applicable checks. A single answer can fail several checks.</p><section class=scroll id=dimensions></section>
 <h2>Results by problem</h2><section class=scroll id=tasks></section>
 <h2 id=coverage>Replay coverage</h2><p>{len(rows):,} archived responses · {count:,} unique task and source pairs · {len(matched):,} paired grades. Snapshot through {escape(latest or "pending")}. Identical code for the same task is evaluated once and linked back to each source trial.</p>
 <section class=scroll><table><thead><tr><th>Source</th><th>Saved</th><th>Matched</th><th>V3 full passes</th></tr></thead><tbody>{archive}</tbody></table></section>
 <p>Most V1 coding dumps contain failures only. These and undated arena copies are diagnostics, excluded from comparisons. Empty answers have no code to replay. Incomplete responses with saved text appear only in the archive. Retry populations were selected for earlier budget stops. The source machine is where inference ran. All regrading used AMD. Comparing percentages across different task mixes can be misleading.</p>
 <h2>Scoring and production readiness</h2><p>Functional correctness 35%, boundaries 20%, malformed inputs 20%, error handling and data integrity 15%, resources 10%. We rescale applicable weights to 100. Production readiness requires passing every applicable check. A high partial score cannot compensate for data loss. This flag describes benchmark coverage only. Deployment still requires independent review.</p>
 <p>Each submission runs in an isolated container with a single CPU, 512 MiB of memory and no network. Resource checks use larger workloads for SQL and performance tasks. Other tasks require functional success and completion of the checks in under 12 seconds. V3 adds stricter input expectations. Earlier models were given their original prompts.</p>
 <h2 id=cases>Task definitions and executable checks</h2><p>Inspect the exact input fixtures and expected behavior. The resource cap also applies to tasks without a separate load fixture. SQL uses the reference query against each displayed dataset.</p>
 <input type=search id=find placeholder="Search task IDs" aria-label="Search task IDs"><section id="definitions">{"".join(cards)}</section>
 <script>const rows={data};{chart}</script>"""
    (folder / "index.html").write_text(page("V3 · Robustness", body))
