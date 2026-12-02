#!/usr/bin/env python3
"""Render a standalone operations report; does not mix these scores with coding."""
from __future__ import annotations
import argparse
import html
import json
from pathlib import Path
from operations_core import load_suite, summarize, digest


def render(result, keys):
    expected_hash = digest({cid:keys[cid] for cid in result["config"]["case_ids"]})
    if result["config"]["grading_sha256"] != expected_hash:
        raise ValueError("grading manifest differs from result; use the matching suite revision")
    summary=summarize(result["attempts"],keys)
    def esc(x): return html.escape(str(x))
    rows=[]
    for name, cat in sorted(summary["categories"].items()):
        rows.append(f"<tr><td>{esc(name)}</td><td>{cat['mean_score']:.1f}/100</td><td>{cat['passed']}/{cat['attempts']}</td></tr>")
    attempts=[]
    for a in result["attempts"]:
        k=keys[a["case_id"]]; g=a.get("grade") or {}
        detail={"grade":g,"error":a.get("error"),"response":a.get("response")}
        attempts.append(f"<tr><td>{esc(k['family'])}</td><td>{esc(k['variant'])}</td><td>{a['trial']}</td><td>{esc(a['status'])}</td><td>{g.get('score',0)}</td><td>{esc(a.get('elapsed_s'))}</td><td><details><summary>Evidence assessment</summary><pre>{esc(json.dumps(detail,indent=2))}</pre></details></td></tr>")
    config=esc(json.dumps({"config":result["config"],"fingerprint":result["fingerprint"]},indent=2))
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Operational Reliability &amp; Security</title>
<style>body{{font:16px system-ui;max-width:1200px;margin:3rem auto;padding:0 1rem;color:#172536}}table{{border-collapse:collapse;width:100%;margin:1rem 0}}td,th{{text-align:left;padding:.6rem;border-bottom:1px solid #ccd5df}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}.note{{background:#fff2cf;padding:1rem}}</style>
<h1>Operational Reliability &amp; Security</h1><p>Model: {esc(result['config']['model'])}. Run complete: {esc(result['complete'])}. Mean score: {summary['mean_score']}/100.</p>
<p class="note">Synthetic fixed-evidence decision cases. Keys are withheld from prompts but public in the repository. This measures structured assessments, not independent production incident discovery or semantic correctness of free-text explanations. Scores are provisional until fixtures receive independent expert review. Incomplete runs must not be ranked as complete sweeps.</p>
<table><tr><th>Capability</th><th>Mean score</th><th>Passes / attempts</th></tr>{''.join(rows)}</table>
<h2>Detection and coverage</h2><pre>{esc(json.dumps(summary,indent=2))}</pre>
<h2>Per-case results</h2><table><tr><th>Family</th><th>Variant</th><th>Trial</th><th>Status</th><th>Score</th><th>Seconds</th><th>Details</th></tr>{''.join(attempts)}</table>
<h2>Reproducibility</h2><pre>{config}</pre></html>'''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("result",type=Path);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--data",type=Path)
    a=p.parse_args()
    _,_,keys=load_suite(a.data) if a.data else load_suite()
    text=render(json.loads(a.result.read_text()),keys)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text)
    print(a.output)

if __name__=="__main__":main()
