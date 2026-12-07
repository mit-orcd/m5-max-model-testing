#!/usr/bin/env python3
"""Render a standalone operations report; does not mix these scores with coding."""
from __future__ import annotations
import argparse
import html
import json
import shlex
import re
import statistics
from pathlib import Path
from operations_core import load_suite, summarize, digest, build_prompt


def case_details(result, keys, cases=None, catalog=None, prefix="case"):
    """Show only evidence verified against the saved run's manifests."""
    if cases is None or catalog is None:
        cases, catalog, _ = load_suite()
    by_id = {c["id"]: c for c in cases}
    selected = [by_id[cid] for cid in result["config"]["case_ids"]]
    if digest({"cases": selected, "catalog": catalog}) != result["config"]["suite_sha256"]:
        raise ValueError("suite manifest differs from result; use the matching suite revision")
    if digest({c["id"]: keys[c["id"]] for c in selected}) != result["config"]["grading_sha256"]:
        raise ValueError("grading manifest differs from result; use the matching suite revision")
    def esc(x): return html.escape(str(x))
    def block(value):
        text = esc(value if isinstance(value,str) else json.dumps(value,indent=2))
        text = re.sub(r" +(?=\n)", lambda m: "&#32;" * len(m.group()), text)
        return "<pre style='white-space:pre-wrap;overflow-wrap:anywhere'>" + text + "</pre>"
    out=[]
    offload_note=result.get("fingerprint", {}).get("offload_note")
    if offload_note:
        out.append("<p class='note'><b>Execution profile:</b> " + esc(offload_note)
                   + ". Latency is not directly comparable with fully GPU-offloaded runs.</p>")
    for category in sorted({keys[a["case_id"]]["category"] for a in result["attempts"]}):
        out.append(f"<h3 id='{esc(prefix)}-{esc(category)}'>{esc(category.title())}</h3>")
        for i,a in enumerate(result["attempts"]):
            k=keys[a["case_id"]]
            if k["category"] != category: continue
            c=by_id[a["case_id"]]; prompt=build_prompt(c,catalog)
            if digest(prompt) != a["prompt_sha256"]:
                raise ValueError("prompt hash differs from saved attempt")
            g=a.get("grade") or {}
            verdict="PASS" if g.get("passed") else "FAIL"
            out.append(f"<details id='{esc(prefix)}-{i}'><summary>{esc(k['family'].replace('_',' '))} — {esc(k['variant'])} — {verdict} — {g.get('score',0):.2f}/100</summary>"
                f"<p>Case {esc(a['case_id'])} · trial {esc(a['trial'])} · {esc(a['status'])} · {esc(a.get('elapsed_s'))} seconds · prompt/completion tokens {esc(a.get('prompt_tokens'))}/{esc(a.get('completion_tokens'))} · finish {esc(a.get('finish_reason'))}</p>"
                "<details><summary>Input logs, configuration and observation window</summary>"+block(c)+"</details>"
                "<details class='prompt'><summary>Exact prompt sent to the model</summary>"+block(prompt)+"</details>"
                "<details><summary>Expected answer and scoring criteria (withheld from model)</summary>"+block(k)+"</details>"
                "<h4>Model response</h4>"+block(a.get("response"))+"<h4>Score breakdown and errors</h4>"+block({"grade":g,"error":a.get("error")})+"</details>")
    return "".join(out)


def integrated(results, names):
    """Build a dated archive with per-model details; never blend run directories."""
    _,_,keys=load_suite()
    groups={}
    for path in sorted((results/"operations").glob("*/*.json"),reverse=True):
        result=json.loads(path.read_text())
        if result.get("suite") == "operations":
            groups.setdefault(path.parent.name,[]).append((path,result))
    if not groups: return "", ""
    intro="""<h1>Operations — reliability, resilience and security</h1>
<p>48 synthetic fixed-evidence cases: 16 families, each with incident, normal-control and incomplete-evidence variants. Expand every case to inspect the logs, exact prompt, reference criteria, response and score.</p>
<p>Scores measure structured assessments; free-text explanations are retained but not semantically graded. Keys are public in the repository but withheld from prompts. Fixtures await independent expert review. These scores are separate from coding scores.</p>
<p>Pass: at least 80/100, correct status and diagnosis, required citations and metrics, and no critical errors. Weights: detection 25, evidence 20, reasoning 15, scope 10, response 20, quantitative 10; applicable dimensions are normalized.</p>"""
    intro += "<p><a href='https://github.com/mit-orcd/m5-max-model-testing/blob/main/docs/operations-benchmark.md'>Method, fixtures and scoring documentation</a></p>"
    if (results / 'charts/operations.png').exists():
        intro += "<figure><img style='max-width:100%' src='charts/operations.png' alt='Operations scores for all saved runs'></figure>"
    overview=[]; details=[]
    for date,runs in groups.items():
        overview.append(f"<h2>{html.escape(date)}</h2><table><tr><th>Model</th><th>Complete</th><th>Score / 100</th><th>Passes</th><th>Truncated</th><th>Schema errors</th><th>Median seconds</th><th>Raw data</th></tr>")
        for path,r in runs:
            ident=date+"-"+path.stem; name=names.get(path.stem,path.stem)
            body=case_details(r,keys,prefix=ident)
            summary=summarize(r['attempts'],keys)
            href=path.relative_to(results).as_posix()
            overview.append(f"<tr><td><a href='#{ident}'>{html.escape(name)}</a></td><td>{'Complete' if r['complete'] else 'Incomplete'}</td><td>{summary['mean_score']:.2f}</td><td>{summary['passed']}/{summary['attempts']}</td><td>{sum(a.get('finish_reason') == 'length' for a in r['attempts'])}</td><td>{sum(bool((a.get('grade') or {}).get('schema_errors')) for a in r['attempts'])}</td><td>{statistics.median([a['elapsed_s'] for a in r['attempts'] if isinstance(a.get('elapsed_s'), (int,float))]) if any(isinstance(a.get('elapsed_s'), (int,float)) for a in r['attempts']) else 'n/a'}</td><td><a href='{href}'>JSON</a></td></tr>")
            cfg=r['config']
            command = shlex.join(["python3", "scripts/eval_operations.py", "--base-url", cfg['base_url'], "--model", cfg['model'], "--trials", str(cfg['trials']), "--seed", str(cfg['seed']), "--max-tokens", str(cfg['max_tokens']), "--chat-template-kwargs", json.dumps(cfg['chat_template_kwargs']), "--output", "/tmp/operations-new-run.json", "--json"] + [arg for cid in cfg['case_ids'] for arg in ('--case', cid)])
            body = "<details><summary>Reproduce this run</summary><p>Start the same model/server build and context from the fingerprint first. Use a fresh output path; the endpoint must be reachable.</p><pre>" + html.escape(command) + "</pre></details>" + body
            details.append(f"<h2 id='{ident}'>{html.escape(name)} — {html.escape(date)} <a class='top' href='#top'>↑ top</a></h2><details><summary>Run configuration, fingerprints and detection metrics</summary><pre>{html.escape(json.dumps({'config':r['config'],'fingerprint':r['fingerprint'],'summary':summary},indent=2))}</pre></details>"+body)
        overview.append("</table>")
        csv_path=results/"operations"/date/"comparison.csv"
        if csv_path.exists():
            overview.append(f"<p><a href='{csv_path.relative_to(results).as_posix()}'>Comparison CSV</a></p>")
        for category in ('acute','resilience','security','trends'):
            anchor=category if date == next(iter(groups)) else date+'-'+category
            overview.append(f"<h3 id='{anchor}'>{category.title()}</h3><table><tr><th>Model</th><th>Score / 100</th><th>Passes / attempts</th></tr>")
            for path,r in runs:
                cat=summarize(r['attempts'],keys)['categories'].get(category)
                if cat:
                    overview.append(f"<tr><td><a href='#{date}-{path.stem}-{category}'>{html.escape(names.get(path.stem,path.stem))} — case details</a></td><td>{cat['mean_score']:.2f}</td><td>{cat['passed']}/{cat['attempts']}</td></tr>")
            overview.append('</table>')
    card="<h2>Operations, resilience and security</h2><p>Log analysis, vulnerability assessment, recovery readiness and trends. <a href='models-operations.html'>All results, prompts and model responses</a> · <a href='models-operations.html#resilience'>Resilience results</a></p>"+''.join(overview).replace("href='#","href='models-operations.html#")
    return card,intro+''.join(overview)+''.join(details)


def render(result, keys, cases=None, catalog=None):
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
{case_details(result, keys, cases, catalog)}<h2>Per-case result index</h2><table><tr><th>Family</th><th>Variant</th><th>Trial</th><th>Status</th><th>Score</th><th>Seconds</th><th>Details</th></tr>{''.join(attempts)}</table>
<h2>Reproducibility</h2><pre>{config}</pre></html>'''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("result",type=Path);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--data",type=Path)
    a=p.parse_args()
    cases,catalog,keys=load_suite(a.data) if a.data else load_suite()
    text=render(json.loads(a.result.read_text()),keys,cases,catalog)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text)
    print(a.output)

if __name__=="__main__":main()
