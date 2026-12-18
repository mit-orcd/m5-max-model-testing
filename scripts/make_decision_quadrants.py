"""Build the common-workload machine and pooled decision charts from published trials."""
import csv
from collections import defaultdict
from html import escape
from math import fsum
from pathlib import Path
from statistics import mean, median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import make_report as report
from problem_comparison import assigned_tasks, decision_quadrant, read_attempts, task_result


def build():
    docs = report.DOCS
    dest = docs / "decision-quadrants"
    dest.mkdir(exist_ok=True)
    tasks = [k for k, (_, level) in assigned_tasks().items() if level != "brutal"]
    pooled = defaultdict(dict)
    tables = {}
    excluded = []
    csv_rows = []
    summaries = []
    for spec in report.known_machines():
        machine = spec['short']
        targets = read_attempts(report.ROOT / spec['results'], tasks)
        candidates = defaultdict(list)
        rows = []
        for t, run in targets.items():
            results = [task_result(run.get(k, {})) for k in tasks]
            if any(seconds is None for _, _, seconds in results):
                excluded.append(f"{machine} / {t}")
                continue
            cells = [(int(passes > 0), seconds) for passes, _, seconds in results]
            family = report.family_of(spec['id'], t)
            candidates[family].append(dict(machine=spec, target=t, stack=report.stack_label(spec,t), cells=cells))
            name = family if t == "laguna" else report.NAMES.get(t,t)
            rows.append((name, cells, machine))
            for (suite, task), (solved, seconds) in zip(tasks, cells):
                csv_rows.append((spec['id'], family, t, suite, task, solved, seconds, machine))
        for family, runs in candidates.items():
            primary = report._primary_run(runs, spec['id'])
            pooled[family][machine] = primary['cells']
        tables[spec['id']] = (machine, rows)

    combined = []
    for family, machines in pooled.items():
        cells = [(mean(x[0] for x in sample), median(x[1] for x in sample))
                 for sample in zip(*machines.values())]
        contributors = ", ".join(machines)
        combined.append((family, cells, contributors))
        for (suite, task), (credit, seconds) in zip(tasks, cells):
            csv_rows.append(('combined', family, '', suite, task, credit, seconds, contributors))
    tables = {"combined": ("Across machines", combined), **tables}

    def write_csv(name, headings, rows):
        with (dest/name).open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(headings)
            writer.writerows(rows)

    sections = []
    with plt.style.context({'text.color':'#202839','axes.labelcolor':'#35465f','axes.edgecolor':'#e1e7f0','grid.color':'#d9e2ee'}):
        for key, (title, rows) in tables.items():
            points = []
            body = []
            for model, cells, machines in rows:
                solved = fsum(c[0] for c in cells)
                seconds = fsum(c[1] for c in cells)
                if solved.is_integer():
                    solved = int(solved)
                rate = 3600 * solved / seconds
                point_label = f"{model} ({len(pooled[model])})" if key == "combined" else model
                points.append((point_label, solved, rate))
                body.append((solved, rate, model, machines))
            for solved, rate, model, machines in sorted(body, key=lambda r:(-r[0],-r[1],r[2])):
                summaries.append((key, model, solved, len(tasks), rate, machines))
            def save(fig, _):
                fig.savefig(dest/f"{key}.png", dpi=130, bbox_inches="tight", facecolor=fig.get_facecolor())
                plt.close(fig)
            if len(points) < 2:
                continue
            decision_quadrant(points, len(tasks), save, f"Coding models · {title}", weighted=key=='combined')
            table = ''.join(f"<tr><td>{escape(m)}</td><td>{s:g}/{n}</td><td>{v:.1f}</td><td>{escape(h)}</td></tr>"
                            for group,m,s,n,v,h in summaries if group==key)
            sections.append(f"<section id='{key}'><h2>{escape(title)}</h2><a href='{key}.png'><img src='{key}.png' alt='{escape(title)} model comparison'></a>"
                            "<table><tr><th>Model</th><th>Problems solved</th><th>Solutions per response-hour</th><th>Contributing machines</th></tr>"
                            +table+"</table></section>")
    write_csv('problems.csv', ['view','model_family','target','suite','task','solved_credit','response_seconds','machines'], csv_rows)
    write_csv('models.csv', ['view','model','solved_credit','assigned','solutions_per_response_hour','machines'], summaries)
    nav = ' · '.join(f"<a href='#{k}'>{escape(v[0])}</a>" for k,v in tables.items() if len(v[1])>=2)
    (dest/'index.html').write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Coding model decision quadrants</title><style>{report.CSS}section img{{width:100%;height:auto}}section{{margin-top:3rem}}td,th{{text-align:left}}</style>
<nav><a href="../index.html">Machines</a> · <a href="../compare.html">Compare</a> · <a href="../results-strix/charts.html#coding-decision-quadrant">AMD full 47-problem quadrant</a></nav><h1>Coding model decision quadrants</h1><p>{nav}</p>
<p>All views use the same {len(tasks)} C, Python and Bash problems with three recorded attempts each. A machine earns one point for a problem solved on any attempt. Response time includes attempts through the first pass, or all three if unsolved.</p>
<p>Across machines, each problem earns the fraction of contributing machines that solved it. We sum those credits and divide by the sum of the per-problem median response times, in hours. Each machine contributes once per model family using the comparison report’s primary runtime. Hardware and quantization affect the rates. Check the contributing machines when comparing points, particularly models tested on only one machine.</p>
<p>Higher is broader coverage. Farther right is faster delivery. Dashed lines mark the medians within each view. Entries require a complete matched workload with usable timings. {escape(', '.join(excluded)) if excluded else ''}</p>
<p>Download <a href="models.csv">model summaries</a> or <a href="problems.csv">per-problem measurements and medians</a>.</p>{''.join(sections)}</html>""")


if __name__ == '__main__':
    build()
