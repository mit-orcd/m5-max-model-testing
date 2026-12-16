"""Compare matched coding tasks using recorded model request times and grader outcomes."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from eval_code import task_set as c_tasks
from eval_python import task_set as python_tasks
from eval_bash import task_set as bash_tasks


def assigned_tasks():
    tasks = {}
    for language, get_tasks, suites in [
        ("C", c_tasks, ("ceval", "chard", "brutal-c")),
        ("Python", python_tasks, ("python", "pyhard", "brutal-python")),
        ("Bash", bash_tasks, ("bash", "shhard", "brutal-bash")),
    ]:
        for level, suite in zip(("easy", "hard", "brutal"), suites):
            for task in get_tasks(level):
                tasks[suite, task["name"]] = (language, level)
    return tasks


def decision_quadrant(points, total, save, title="Choosing a coding model on AMD", weighted=False):
    """Plot only models with complete timing and outcomes on the same workload."""
    if len(points) < 2:
        return
    points = sorted(points, key=lambda p: (-p[1], -p[2], p[0]))
    mid_y = float(np.median([p[1] for p in points]))
    mid_x = float(np.median([p[2] for p in points]))
    fig, (ax, key) = plt.subplots(1, 2, figsize=(14, max(7.4, .33 * len(points) + 2)),
                                  gridspec_kw={"width_ratios": [1.65, 1]})
    fig.subplots_adjust(left=.07, right=.98, bottom=.17, top=.84, wspace=.12)
    fig.suptitle(title, fontsize=22, x=.07, ha="left")
    fig.text(.07, .90, f"{len(points)} models  ·  {total} identical problems  ·  up to three attempts per problem",
             fontsize=12, color="#b8c2ce")
    xmax = max(p[2] for p in points) * 1.10
    bottom = max(0, min(p[1] for p in points) - 2)
    top = max(p[1] for p in points) + 2
    ax.set(xlim=(0, xmax), ylim=(bottom, top), xlabel="Solved problems per hour of model response time",
           ylabel=f"{'Machine-weighted' if weighted else 'Distinct'} problems solved out of {total}")
    ax.fill_between([mid_x, xmax], mid_y, top, color="#174739", alpha=.75)
    ax.axhline(mid_y, ls="--", lw=1, color="#a4afb8")
    ax.axvline(mid_x, ls="--", lw=1, color="#a4afb8")
    for x, y, label, align in [
        (.02,.97,"Broader coverage","left"), (.98,.97,"Speed and coverage","right"),
        (.02,.03,"Lower on both","left"), (.98,.03,"Higher speed","right")]:
        ax.text(x, y, label, transform=ax.transAxes, ha=align, va="center",
                fontsize=10, color="#e2e9ed")
    key.set_axis_off()
    for x, label, align in [(0,"Model (machine count)" if weighted else "Model","left"),(.83,"Solved","right"),(1,"Per hour","right")]:
        key.text(x,1,label,transform=key.transAxes,ha=align,weight="bold")
    for number, (name, solved, rate) in enumerate(points, start=1):
        color = "#6de3c1" if solved >= mid_y and rate >= mid_x else "#b4c9ed"
        neighbors = [p for p in points if p[1] == solved and abs(p[2] - rate) < .035*xmax]
        offset = 0
        if len(neighbors) > 1:
            offset = 11 if rate == max(p[2] for p in neighbors) else -11
        ax.scatter(rate, solved, s=20 if offset else 200, color=color, edgecolors="#101820", zorder=3)
        ax.annotate(str(number), (rate, solved), xytext=(0, offset), textcoords="offset points",
                    color="#10202e", ha="center", va="center", fontsize=8, weight="bold",
                    bbox=dict(boxstyle="circle,pad=.22", fc=color, ec="none"), zorder=4)
        y = 1 - number / (len(points) + 1)
        for x, value, align in [(0,f"{number:2}   {name}","left"),(.83,f"{solved:.2f}".rstrip("0").rstrip(".") if weighted else str(solved),"right"),(1,f"{rate:.0f}","right")]:
            key.text(x,y,value,transform=key.transAxes,ha=align,va="center",fontsize=9)
    fig.text(.07,.055,f"Dashed lines mark cohort medians: {mid_y:g} problems solved and {mid_x:.1f} solved per response-hour. "
             "The rate includes time spent on failed attempts.",fontsize=10)
    save(fig, "coding-decision-quadrant.png")


def read_attempts(results, tasks):
    runs = defaultdict(lambda: defaultdict(dict))
    import results_db as store
    if store.snapshot(results):
        for row in store.coding_rows(results):
            key = row["suite"], row["task"]
            if key in tasks:
                runs[row["target"]][key][row["trial"]] = row
        return runs
    source = results / "csv/trials.csv"
    if not source.exists():
        return runs
    with source.open() as stream:
        for row in csv.DictReader(stream):
            key = row["suite"], row["task"]
            if key not in tasks:
                continue
            attempts = runs[row["target"]][key]
            trial = int(row["trial"])
            if trial in attempts:
                raise ValueError(f"Duplicate trial: {row['target']} {key} {trial}")
            attempts[trial] = row

    return runs


def valid(attempts):
    return set(attempts) == {0, 1, 2} and all(
        r["status"] and r["status"] != "http_error" for r in attempts.values())


def task_result(attempts):
    if not valid(attempts):
        return None, None, None
    outcomes = [attempts[i]["status"] == "pass" for i in range(3)]
    first = outcomes.index(True) + 1 if any(outcomes) else 3
    times = [attempts[i]["time_s"] for i in range(first)]
    timed = all(s and np.isfinite(float(s)) and float(s) > 0 for s in times)
    return sum(outcomes), first, sum(map(float, times)) if timed else None


def compare_problems(results: Path, names, save):
    tasks = assigned_tasks()
    runs = read_attempts(results, tasks)
    full = [t for t, run in runs.items() if all(valid(run.get(k, {})) for k in tasks)]
    if not full:
        return
    failure = {k: mean(r["status"] != "pass" for t in full for r in runs[t][k].values())
               for k in tasks}
    maximum = max(failure.values())
    difficulty = {k: 100 * v / maximum if maximum else 0 for k, v in failure.items()}
    ordered = sorted(tasks, key=lambda k: (-difficulty[k], tasks[k][0], k))
    core = [k for k in tasks if tasks[k][1] != "brutal"]
    labels = {t: names.get(t, t) for t in runs}

    data = {(t,k): task_result(runs[t].get(k, {})) for t in runs for k in tasks}
    with (results / "csv/problem-comparison.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["target","suite","task","difficulty_0_to_100","reference_models",
                         "reference_failed_trials","reference_trials","passes_out_of_3",
                         "attempts_to_first_pass_or_exhaustion","request_seconds_to_first_pass_or_exhaustion"])
        for t in sorted(runs):
            for k in ordered:
                writer.writerow([t,*k,round(difficulty[k],2),len(full),
                                 round(failure[k]*3*len(full)),3*len(full),*data[t,k]])

    def coverage(t, basket):
        return sum(bool(data[t,k][0]) for k in basket)

    def cost(t, basket):
        times = [data[t,k][2] for k in basket]
        solved = coverage(t, basket)
        return sum(times)/solved if solved and None not in times else np.nan

    for basket, slug, title in [(core,"core","Core coding problems"),
                                (list(tasks),"full","Full coding set, including brutal tasks")]:
        cohort = [t for t in runs if all(data[t,k][0] is not None for k in basket)]
        cohort.sort(key=lambda t: (-coverage(t,basket),cost(t,basket),t))
        fig, (a,b) = plt.subplots(1,2,sharey=True,figsize=(12,2.3+0.30*len(cohort)))
        y = np.arange(len(cohort))
        for ax, values, color, caption in [
            (a,[coverage(t,basket) for t in cohort],"#51bcab",f"Problems solved out of {len(basket)}"),
            (b,[cost(t,basket) for t in cohort],"#e7aa60","Request seconds per solved problem"),
        ]:
            bars=ax.barh(y,values,color=color,height=.62)
            ax.bar_label(bars,labels=[f"{v:.0f}" if np.isfinite(v) else "n/a" for v in values],padding=4,fontsize=8)
            ax.set_xlabel(caption); ax.margins(x=.14); ax.grid(axis="x",alpha=.17)
        a.set_yticks(y,[labels[t] for t in cohort]); a.invert_yaxis()
        fig.suptitle(title,fontsize=17)
        fig.text(.5,.015,"Solved = passed at least once in three trials. Time includes failed attempts up to the first pass, or all three if unsolved.",ha="center",fontsize=9)
        fig.tight_layout(rect=(0,.045,1,.96))
        save(fig,f"problem-comparison-{slug}.png")

    points = []
    for t in full:
        seconds = cost(t, tasks)
        if np.isfinite(seconds) and seconds > 0:
            points.append((labels[t], coverage(t, tasks), 3600 / seconds))
    decision_quadrant(points, len(tasks), save)

    cohort = sorted(runs,key=lambda t:(-coverage(t,core),labels[t]))
    values = [[-1 if data[t,k][0] is None else data[t,k][0] for k in ordered] for t in cohort]
    fig,ax = plt.subplots(figsize=(18,3.7+.30*len(cohort)))
    colors = ["#5a6070","#893e45","#d29650","#8bc3ae","#177a72"]
    ax.imshow(values,aspect="auto",cmap=ListedColormap(colors),vmin=-1.5,vmax=3.5,interpolation="nearest")
    ax.set_xticks(range(len(ordered)),[f"{tasks[k][0]} · {k[1]} ({difficulty[k]:.0f})" for k in ordered],rotation=65,ha="right",fontsize=8)
    ax.set_yticks(range(len(cohort)),[labels[t] for t in cohort],fontsize=9)
    ax.set_title("Which problems did each model solve?",fontsize=18,pad=36)
    ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(colors,["No complete run","0/3 passes","1/3","2/3","3/3"])],
              loc="lower center",bbox_to_anchor=(.5,1),ncol=5,frameon=False)
    ax.set_xlabel(f"Hardest at left. Difficulty in parentheses = failure rate relative to the highest observed, using {len(full)} models with complete runs.")
    fig.tight_layout()
    save(fig,"problem-comparison-difficulty.png")
