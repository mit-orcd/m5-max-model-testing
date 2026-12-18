"""Build all GitHub Pages benchmark reports from one validated SQLite snapshot."""

import csv
import gzip
import html
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile

import make_report
from results_db import ROOT, build


def export(db, folder, name, query):
    cur = db.execute(query)
    with (folder / name).open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow([d[0] for d in cur.description])
        writer.writerows(cur)


def dashboard(database, folder):
    folder.mkdir(exist_ok=True)
    db = sqlite3.connect(database)
    try:
        export(
            db,
            folder,
            "history.csv",
            """SELECT machine,family,target,weights,suite,component,recorded_at,
            utc,time_source,version,selected,observations,passes,seconds,path,sha256 FROM run_history
            ORDER BY machine,target,suite,recorded_at,path,component""",
        )
        export(
            db,
            folder,
            "missing.csv",
            "SELECT * FROM missing_tests ORDER BY machine,target,suite",
        )
        export(
            db,
            folder,
            "coding-history.csv",
            """SELECT machine,target,suite,weights,recorded_at,utc,
            selected,passes,observations,pass_percent,seconds,path FROM coding_history
            ORDER BY machine,target,suite,recorded_at,path""",
        )
        rows = []
        for mid, directory, spec in db.execute(
            "SELECT id,directory,json_extract(spec,'$.short') FROM machines ORDER BY id"
        ):
            counts = db.execute(
                """SELECT count(*),count(recorded_at),count(utc),
                count(DISTINCT CASE WHEN selected AND suite='ceval' THEN target END)
                FROM runs WHERE machine=?""",
                (mid,),
            ).fetchone()
            trials = db.execute(
                "SELECT count(*) FROM coding_trials WHERE machine=?", (mid,)
            ).fetchone()[0]
            rows.append(
                f"<tr><th><a href='../{html.escape(directory)}/coverage.html'>{html.escape(spec)}</a></th>"
                + "".join(f"<td>{n:,}</td>" for n in (*counts, trials))
                + "</tr>"
            )
        warnings = "".join(
            f"<li>{html.escape(mid)} / {html.escape(t)} — {html.escape(packages)}</li>"
            for mid, t, packages in db.execute("SELECT * FROM package_changes")
        )
        gaps = []
        for (
            mid,
            t,
            missing,
        ) in db.execute("""SELECT machine,target,group_concat(suite, ', ') FROM
                (SELECT m.* FROM missing_tests m JOIN coverage c USING(machine,target)
                WHERE c.suite='ceval' ORDER BY machine,target,m.suite)
                GROUP BY machine,target ORDER BY machine,target"""):
            gaps.append(
                "<tr>"
                + "".join("<td>" + html.escape(x) + "</td>" for x in (mid, t, missing))
                + "</tr>"
            )
        trends = []
        for (
            mid,
            target,
            condition,
            series,
        ) in db.execute("""SELECT machine,target,condition,group_concat(point,' → ')
            FROM (SELECT machine,target,condition,substr(recorded_at,1,10)||' ('||sum(status='fast')||'/'||
                sum(status IN ('fast','slow'))||')' AS point
                FROM runs r JOIN trials t ON t.run=r.id
                WHERE suite='framing' AND condition='bare' AND recorded_at IS NOT NULL
                AND eligible AND target!='kimi-k3'
                GROUP BY r.id,condition HAVING count(*)=20 AND sum(status IN ('fast','slow'))>0
                ORDER BY recorded_at,r.id)
            GROUP BY machine,target,condition HAVING count(*)>1 ORDER BY machine,target"""):
            trends.append(
                "<tr>"
                + "".join(f"<td>{html.escape(x)}</td>" for x in (mid, target, series))
                + "</tr>"
            )
    finally:
        db.close()
    with (folder / "results.sqlite.gz").open("wb") as out:
        with gzip.GzipFile(
            filename="", mode="wb", fileobj=out, mtime=0, compresslevel=6
        ) as gz:
            with database.open("rb") as src:
                shutil.copyfileobj(src, gz)
    (
        folder / "index.html"
    ).write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Benchmark results database</title>
<style>body{{font:16px/1.6 system-ui;background:#ffffff;color:#202839;margin:3% auto;padding:0 4%;max-width:1100px}}
a{{color:#185eb4}} h2{{margin-top:2em}}table{{width:100%;border-collapse:collapse}}th,td{{text-align:left;padding:8px;border-bottom:1px solid #e1e7f0}}section{{overflow:auto}}li{{overflow-wrap:anywhere}}nav{{display:flex;gap:1rem;flex-wrap:wrap}}small{{color:#53647a}}{(ROOT / "scripts/soft-light.css").read_text()}</style>
<nav><a href="../">Machines</a><a href="../v1/">Version 1</a><a href="../compare.html">Compare</a><a href="../decision-quadrants/">Decision quadrants</a></nav>
<h1>Benchmark results database</h1>
<p>The download includes <a href="../v3/agent.html">live V3 coding sessions</a>, V1 results and <a href="../v3/">V3 robustness checks on saved V1 answers</a>. The coverage tables and history below cover V1.</p>
<p>Each row in the history represents a suite run or component, such as decode or prefill. The selected flag identifies the inputs to the reports.</p>
<nav><a download href="results.sqlite.gz">SQLite database (gzip)</a><a download href="history.csv">Run history (CSV)</a>
<a download href="coding-history.csv">Coding history (CSV)</a><a download href="missing.csv">Missing tests (CSV)</a></nav>
<h2>Coverage and timestamps</h2>
<section><table><tr><th>Machine</th><th>Run records</th><th>Dated</th><th>Known UTC</th><th>Core C targets</th><th>Selected coding and research trials</th></tr>{"".join(rows)}</table></section>
<p>Dates without offsets retain the recorded local time. Unknown timestamps remain blank. Use each machine link for the raw results. Compare settings, weights and suite versions before interpreting changes.</p>
<h2 id="packages">Weight packages to review</h2><p>These targets used different filenames between core and brutal runs. Shard counts can change without a quantization change. The filenames alone cannot establish equivalent weights.</p><ul>{warnings or "<li>None detected.</li>"}</ul>
<h2>Repeated prompt-framing tests</h2><p>The original prompt was sampled 20 times per run. Each entry shows the recorded date and fast answers among correct answers. These are observations over time. Other test settings may differ.</p>
<section><table><tr><th>Machine</th><th>Target</th><th>Earlier → later</th></tr>{"".join(trends)}</table></section>
<h2>Missing or ineligible results</h2><p>Targets with a selected core C result are shown below. Some tests are optional. Historical runs that fail the comparison rules remain in the download. The full CSV includes other targets.</p>
<section><table><tr><th>Machine</th><th>Target</th><th>Suites without eligible results</th></tr>{"".join(gaps)}</table></section>
<p><small>After decompressing, query the views <code>run_history</code>, <code>coding_trials</code>, <code>coding_history</code> and <code>missing_tests</code> in SQLite.</small></p></html>""")


def verify_exports(database, results, mid):
    """Refuse a report whose published trial rows or headline counts drifted."""
    db = sqlite3.connect(database)
    try:
        expected = db.execute(
            """SELECT target,suite,task,trial,temperature,status,time_s,
            completion_tokens,failure_note FROM coding_trials WHERE machine=?
            ORDER BY target,suite,task,trial""",
            (mid,),
        )
        with (results / "csv/trials.csv").open(newline="") as stream:
            reader = csv.reader(stream)
            next(reader)
            if list(reader) != [
                ["" if v is None else str(v) for v in row] for row in expected
            ]:
                raise ValueError(f"Trial CSV mismatch for {mid}")
        scores = {
            target: (passed, total)
            for target, passed, total in db.execute(
                """
            SELECT target,sum(status='pass'),count(*) FROM coding_trials WHERE machine=?
            AND suite NOT LIKE 'brutal-%' GROUP BY target""",
                (mid,),
            )
        }
        with (results / "csv/models.csv").open(newline="") as stream:
            published = {
                r["target"]: (int(r["coding_passed"]), int(r["coding_total"]))
                for r in csv.DictReader(stream)
                if int(r["coding_total"])
            }
        if published != scores:
            raise ValueError(f"Published score mismatch for {mid}")
        for suite, chart in [
            ("framing", "framing-delta"),
            ("framing-brutal", "framing-brutal"),
            ("concurrency", "concurrency"),
            ("operations", "operations"),
        ]:
            present = db.execute(
                "SELECT 1 FROM runs WHERE machine=? AND suite=? AND selected LIMIT 1",
                (mid, suite),
            ).fetchone()
            if present and not (results / "charts" / f"{chart}.png").is_file():
                raise ValueError(f"Missing {chart} for {mid}")
    finally:
        db.close()


def pages_snapshot(database, destination):
    """Keep the complete local history and publish only V1 and its V3 replays."""
    shutil.copyfile(database, destination)
    db = sqlite3.connect(destination)
    try:
        db.executescript("""
            PRAGMA foreign_keys = ON;
            BEGIN;
            DELETE FROM v3_sources WHERE cohort LIKE 'V2 %';
            DELETE FROM v3_grades WHERE key NOT IN
                (SELECT key FROM v3_sources WHERE key IS NOT NULL);
            DELETE FROM budget_loop_reruns WHERE key IN
                (SELECT key FROM budget_plan WHERE version=2);
            DELETE FROM budget_replays WHERE key IN
                (SELECT key FROM budget_plan WHERE version=2);
            DELETE FROM budget_plan WHERE version=2;
            DELETE FROM budget_errors WHERE NOT EXISTS
                (SELECT 1 FROM budget_plan WHERE key=json_extract(error,'$.key'));
            DELETE FROM v2_attempts;
            DELETE FROM v2_runs;
            DELETE FROM v2_tasks;
            COMMIT;
            VACUUM;
        """)
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Broken references in Pages snapshot")
    finally:
        db.close()


def style_evidence_indexes(docs):
    # Standalone archive indexes have no report template. Preserve their links.
    marker = '<style id="evidence-theme">'
    for path in docs.glob("results*/supplemental/**/index.html"):
        content = path.read_text()
        if marker in content:
            before, rest = content.split(marker, 1)
            content = before + rest.split("</style>", 1)[1]
        if 'name="viewport"' not in content:
            content = content.replace("<title>", '<meta name="viewport" content="width=device-width,initial-scale=1"><title>', 1)
        path.write_text(content.replace("</title>", "</title>" + marker + make_report.CSS +
            "body{max-width:1050px;overflow-wrap:anywhere}li{margin:.5rem 0}</style>", 1))


def publish():
    # A failed importer, plot or validation must not replace a working gallery.
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp).resolve()
        for name in ("data", "scripts", "docs"):
            shutil.copytree(
                ROOT / name, stage / name, ignore=shutil.ignore_patterns("__pycache__")
            )
        if (ROOT / "c-arena/samples").exists():
            shutil.copytree(ROOT / "c-arena/samples", stage / "c-arena/samples")
        # Only copy files actually regenerated by this build. Never copy source
        # evidence or unrelated files back from a stale staging directory.
        generated = set()
        before = {
            p: p.stat().st_mtime_ns for p in (stage / "docs").rglob("*") if p.is_file()
        }
        database = stage / "results.sqlite"
        build(database, stage)
        env = dict(os.environ, BENCH_RESULTS_DB=str(database))

        def run(script, *args):
            subprocess.run(
                [sys.executable, str(stage / "scripts" / script), *args],
                cwd=stage,
                env=env,
                check=True,
            )

        for spec in make_report.known_machines():
            results = stage / spec["results"]
            for name in ("charts", "csv"):
                for path in (results / name).glob(
                    "*.png" if name == "charts" else "*.csv"
                ):
                    generated.add(path)
                    path.unlink()
            for script in ("make_csv.py", "make_charts.py", "make_report.py"):
                run(script, "--results", spec["results"])
            verify_exports(database, results, spec["id"])
            gallery = (results / "charts.html").read_text()
            for chart in (results / "charts").glob("*.png"):
                if f"charts/{chart.name}" not in gallery:
                    raise ValueError(f"Unlinked chart: {chart}")
        run("make_report.py", "--hub-only")
        run("make_decision_quadrants.py")
        public = stage / "public.sqlite"
        pages_snapshot(database, public)
        dashboard(public, stage / "docs/results-data")
        from v2.pages import publish as publish_versions

        publish_versions(public, stage / "docs", public_only=True)
        from v3.pages import publish as publish_replays

        publish_replays(public, stage / "docs")
        from v3.agent_pages import publish as publish_sessions

        publish_sessions(public, stage / "docs")
        style_evidence_indexes(stage / "docs")
        changes = []
        for source in (stage / "docs").rglob("*"):
            if not source.is_file() or source.suffix not in (
                ".png",
                ".csv",
                ".html",
                ".md",
                ".txt",
                ".gz",
            ):
                continue
            if source.stat().st_mtime_ns == before.get(source):
                continue
            if (
                source.suffix in (".html", ".md", ".txt")
                and str(stage) in source.read_text()
            ):
                raise ValueError(f"Build directory leaked into {source}")
            dest = ROOT / source.relative_to(stage)
            if not dest.exists() or source.read_bytes() != dest.read_bytes():
                changes.append((source, dest))
        for source, dest in changes:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
        for source in generated:
            if not source.exists():
                (ROOT / source.relative_to(stage)).unlink(missing_ok=True)
        shutil.copyfile(database, ROOT / "results.sqlite")


if __name__ == "__main__":
    publish()
