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


def compare_problems(results: Path, names, save):
    tasks = assigned_tasks()
    runs = defaultdict(lambda: defaultdict(dict))
    source = results / "csv/trials.csv"
    if not source.exists():
        return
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

    def valid(attempts):
        return set(attempts) == {0, 1, 2} and all(
            r["status"] and r["status"] != "http_error" for r in attempts.values())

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

    def task_result(t, k):
        attempts = runs[t].get(k, {})
        if not valid(attempts):
            return None, None, None
        outcomes = [attempts[i]["status"] == "pass" for i in range(3)]
        first = outcomes.index(True) + 1 if any(outcomes) else 3
        times = [attempts[i]["time_s"] for i in range(first)]
        timed = all(s and np.isfinite(float(s)) and float(s) > 0 for s in times)
        return sum(outcomes), first, sum(map(float, times)) if timed else None

    data = {(t,k): task_result(t,k) for t in runs for k in tasks}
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
