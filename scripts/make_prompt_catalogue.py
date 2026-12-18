#!/usr/bin/env python3
"""Generate the shared prompt catalogue without contacting any model server."""
from __future__ import annotations
import argparse
import hashlib
import html
import inspect
import json
import re
from collections import Counter
from pathlib import Path
import bench
import bench_concurrent
import eval_bash
import eval_code
import eval_framing
import eval_framing_brutal
import eval_perf
import eval_python
import eval_repair
import eval_research
from operations_core import build_prompt, load_suite

ROOT = Path(__file__).resolve().parents[1]
GITHUB = 'https://github.com/mit-orcd/m5-max-model-testing/blob/main/'
INTRO = ('One shared catalogue for every machine. These are the current benchmark inputs, generated directly '
         'from the prompt builders. Full evidence bundles and repeated prefill text are included, not abbreviated. '
         'Historical runs can use older versions: their saved prompts and request audits remain the authority. '
         'Entries labelled templates contain runtime placeholders; recorded examples are explicitly identified. '
         'The text shown is the user-message content, before model-specific chat-template formatting. '
         'Sampling, token limits and server settings are recorded separately in each run.')
NOTES = ('Perplexity has no instruction prompt: it measures likelihood over a corpus. '
         'See scripts/perplexity.sh for the WikiText-2 / configured corpus and macOS dataset options. '
         'Local graders, compile arenas and referee timing run test code or score outputs; they do not send new model prompts. '
         'Hidden tests and operations answer keys are linked as scoring sources, but are never appended to the prompts below. '
         'Self-repair sends a fresh user message each round with the previous code (up to 4,000 characters) '
         'and diagnostics (up to 1,200 characters), rather than the entire conversation. '
         'The number of rounds is configurable; the standard sweep allows five attempts. '
         'Compatibility probes are unscored and listed separately.')

def source(obj):
    path = Path(inspect.getsourcefile(obj)).resolve().relative_to(ROOT)
    return f'{path.as_posix()}#L{inspect.getsourcelines(obj)[1]}'

def catalogue():
    entries = []
    def add(group, ident, title, prompt, origin, scoring, kind='Exact prompt', note=''):
        entries.append(dict(group=group, id=ident, title=title, prompt=prompt, source=origin,
                            scoring=scoring, kind=kind, note=note,
                            sha256=hashlib.sha256(prompt.encode()).hexdigest()))
    modules = [('c',eval_code),('python',eval_python),('bash',eval_bash)]
    for lang, mod in modules:
        for level in ['easy','hard','brutal']:
            for task in mod.task_set(level):
                add('Coding',f'{lang}-{level}-{task["name"]}',f'{lang.title()} / {level} / {task["name"]}',
                    mod.build_prompt(task),source(mod.build_prompt),source(mod.grade))
    for name, spec in bench.CASES.items():
        add('Speed and basic quality','speed-'+name,name.title(),spec['prompt'],'scripts/bench.py',source(bench.run_target))
    for name, prompt in bench.QUALITY_PROMPTS.items():
        add('Speed and basic quality','quality-'+name,'Quality / '+name,prompt,'scripts/bench.py',source(bench.run_quality))
    for task in bench_concurrent.build_prompts():
        add('Concurrency','concurrency-'+task['name'],task['name'],bench_concurrent.prompt_for(task),
            source(bench_concurrent.prompt_for),source(bench_concurrent.run_level),note='The same workload is repeated at each concurrency level.')
    for task in eval_perf.TASKS:
        for variant in ['silent','told']:
            add('Generated-code performance',f'performance-{task["name"]}-{variant}',f'{task["name"]} / {variant}',
                eval_perf.build_prompt(task,variant),source(eval_perf.build_prompt),source(eval_perf.measure))
    for cond in eval_framing.CONDITIONS:
        add('Prompt framing','framing-'+cond['name'],cond['name'],eval_framing.build_prompt(cond),
            source(eval_framing.build_prompt),source(eval_framing.classify),note=cond['what'])
    for lang, mod in modules:
        for task in eval_framing_brutal.tasks_for(lang):
            for cond in eval_framing_brutal.CONDITIONS:
                add('Framing on brutal tasks',f'framing-brutal-{lang}-{task["name"]}-{cond["name"]}',
                    f'{lang.title()} / {task["name"]} / {cond["name"]}',eval_framing_brutal.build_prompt(lang,task,cond),
                    source(eval_framing_brutal.build_prompt),source(mod.grade))
    add('Research','research-nfs','NFS documentation extraction',eval_research.PROMPT.format(doc=eval_research.DATA.read_text()),
        source(eval_research.eval_target),source(eval_research.score),note='Includes the complete documentation excerpt supplied by the benchmark.')
    for lang, mod in modules:
        spec=eval_repair.LANGS[lang]
        for task in spec['tasks']('all'):
            add('Self-repair',f'repair-initial-{lang}-{task["name"]}',f'{lang.title()} / first attempt / {task["name"]}',
                spec['prompt'].format(sig=task['sig'],prompt=task['prompt']),source(eval_repair.repair_target),source(mod.grade))
        add('Self-repair',f'repair-template-{lang}',f'{lang.title()} / feedback template',spec['repair'],
            source(eval_repair.repair_target),source(mod.grade),kind='Dynamic template',
            note='{sig} and {prompt} come from the task; {code}, {status} and {note} come from the previous attempt. No single fixed follow-up exists.')
        # One actual follow-up per language illustrates substitution without inventing evidence.
        suffix='repair' if lang=='c' else 'repair-'+lang
        found=False
        for path in sorted((ROOT/'docs').glob(f'results*/pinned/*-{suffix}.json')):
            for run in json.loads(path.read_text()):
                for name, task in run.get('per_task',{}).items():
                    for rnd in task.get('rounds',[]):
                        if rnd.get('round',0)>1 and rnd.get('prompt'):
                            add('Self-repair',f'repair-example-{lang}',f'{lang.title()} / recorded follow-up / {name}',rnd['prompt'],
                                path.relative_to(ROOT).as_posix(),source(mod.grade),kind='Recorded example',
                                note=f"Model {run.get('target')}, round {rnd['round']}. Other exact follow-ups are in each machine’s repair details and raw JSON.")
                            found=True;break
                    if found:break
                if found:break
            if found:break
    cases,catalog,keys = load_suite()
    for case in cases:
        add('Operations, resilience and security','operations-'+case['id'],keys[case['id']]['family'].replace('_',' ').title()+' / '+keys[case['id']]['variant'].replace('_',' '),build_prompt(case,catalog),
            source(build_prompt),'scripts/operations_core.py',note=case['task'])
    # Read literals from their source files so these cannot drift silently.
    probes=[('warmup','scripts/bench.py',r'run_once\(name, "([^"]+)", 8', 'Decode warmup'),
            ('ready','scripts/run_supplemental.py',r"prompt='([^']+)'", 'Compatibility probe'),
            ('completion','scripts/run-pinned.sh',r'"prompt":"([^"]+)"', 'Raw-completion warmup'),
            ('chat','scripts/run-pinned.sh',r'content\\":\\"([^\\]+)', 'Chat compatibility probe')]
    for ident,path,pattern,title in probes:
        match=re.search(pattern,(ROOT/path).read_text())
        if not match:raise ValueError(f'Probe extraction failed: {path} {ident}')
        add('Unscored probes','probe-'+ident,title,match[1],path,path,kind='Unscored probe')
    # Standalone diagnostic script uses the same reverse_string request.
    add('Unscored probes','probe-seed-budget','Seed-OSS token-budget diagnostic',
        eval_code.build_prompt(eval_code.task_set('easy')[0]),'scripts/test-seed-oss-budget.sh','scripts/test-seed-oss-budget.sh',kind='Unscored diagnostic')
    assert len({e['id'] for e in entries})==len(entries)
    return entries

def escape_prompt(text):
    return re.sub(r"[ \t]+(?=\n|$)", lambda m: "".join("&#32;" if c == " " else "&#9;" for c in m[0]), html.escape(text))

def fence(text):
    n=max([len(m[0]) for m in re.finditer(r'`+',text)]+[2])+1
    return '`'*n

def write_catalogue(destination=None):
    dest=Path(destination) if destination else ROOT/'docs';dest.mkdir(parents=True,exist_ok=True)
    entries=catalogue();counts=Counter(e['group'] for e in entries)
    md=['# Full prompt catalogue',INTRO,NOTES,'## Contents']
    txt=['FULL PROMPT CATALOGUE',INTRO,NOTES,'CONTENTS']
    for group,count in counts.items():
        md.append(f'- {group}: {count} entries');txt.append(f'{group}: {count} entries')
    sections=[];current=None
    for e in entries:
        if current!=e['group']:
            current=e['group'];md.append('## '+current);txt.append('\n'+current.upper())
        f=fence(e['prompt'])
        md.extend([f"### {e['title']}",f"ID: `{e['id']}` · {e['kind']}",e['note'],
                   f"[Prompt source]({GITHUB+e['source']}) · [Checks / scoring]({GITHUB+e['scoring']})",
                   f"SHA-256: `{e['sha256']}`",f+'text\n'+e['prompt']+'\n'+f])
        txt.extend([e['title'],f"ID: {e['id']} | {e['kind']}",e['note'],
                    'Source: '+GITHUB+e['source'],'Checks / scoring: '+GITHUB+e['scoring'],
                    'SHA-256: '+e['sha256'],'--- BEGIN PROMPT ---\n'+e['prompt']+'\n--- END PROMPT ---'])
        esc=html.escape
        sections.append(f"<article data-group='{esc(e['group'],quote=True)}'><details id='{e['id']}'>"
                        f"<summary>{esc(e['title'])} <span>{esc(e['kind'])}</span></summary>"
                        f"<p>{esc(e['note'])}</p><p><a href='{GITHUB+e['source']}'>Prompt source</a> · "
                        f"<a href='{GITHUB+e['scoring']}'>Checks / scoring</a> · <a href='#{e['id']}'>Direct link</a></p>"
                        f"<button class='copy' type='button'>Copy prompt</button><pre>{escape_prompt(e['prompt'])}</pre>"
                        f"<small>SHA-256: {e['sha256']}</small></details></article>")
    css='''body{font:16px system-ui;line-height:1.55;background:#ffffff;color:#202839;max-width:1100px;margin:auto;padding:24px}a{color:#185eb4}nav{display:flex;gap:18px;flex-wrap:wrap}h1{font-size:2.2rem}input,select,button{font:inherit;padding:8px;border:1px solid #e1e7f0;border-radius:6px;background:#ffffff;color:#202839}input{width:min(100%,400px)}.controls{display:flex;gap:10px;flex-wrap:wrap;margin:24px 0}article{border-top:1px solid #e1e7f0;padding:16px;margin:12px 0}summary{cursor:pointer;font-weight:600}summary span{font-size:.8rem;color:#53647a;margin-left:12px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f4f7fb;padding:16px;border-radius:8px;font-size:14px}small{overflow-wrap:anywhere;color:#53647a}[hidden]{display:none!important}button{cursor:pointer}.note{border-left:3px solid #185eb4;padding-left:16px}'''
    js='''const items=[...document.querySelectorAll('article')], search=document.querySelector('#search'),group=document.querySelector('#group');function filter(){const q=search.value.toLowerCase();let n=0;items.forEach(a=>{a.hidden=!!((group.value&&a.dataset.group!==group.value)||!a.textContent.toLowerCase().includes(q));if(!a.hidden)n++});document.querySelector('#count').textContent=n+' of '+items.length+' entries shown'}search.addEventListener('input',filter);group.addEventListener('change',filter);document.querySelector('#expand').onclick=()=>items.filter(a=>!a.hidden).forEach(a=>a.querySelector('details').open=true);document.querySelector('#collapse').onclick=()=>items.forEach(a=>a.querySelector('details').open=false);document.querySelectorAll('.copy').forEach(b=>b.onclick=async()=>{try{await navigator.clipboard.writeText(b.nextElementSibling.textContent);b.textContent='Copied'}catch{b.textContent='Select and copy the text below'}});function reveal(){const e=document.getElementById(location.hash.slice(1));if(e&&e.tagName==='DETAILS'){search.value='';group.value='';filter();e.open=true;e.scrollIntoView()}}window.addEventListener('hashchange',reveal);filter();reveal();'''
    options=''.join(f"<option>{html.escape(g)}</option>" for g in counts)
    page=(f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Full prompt catalogue</title><style>{css}{Path(__file__).with_name('soft-light.css').read_text()}</style></head><body>"
          "<nav><a href='index.html'>machines</a><a href='compare.html'>compare</a><a href='how-testing-works.html'>how testing works</a><b>Version 1 prompts</b><a href='v3/#cases'>V3 checks</a></nav>"
          f"<h1>Full prompt catalogue</h1><p>{html.escape(INTRO)}</p><p><a download href='prompt-catalogue.txt'>Download plain text</a> · <a download href='prompt-catalogue.md'>Download Markdown</a></p>"
          f"<p class='note'>{html.escape(NOTES)} <a href='{GITHUB}scripts/perplexity.sh'>Perplexity source</a>.</p>"
          f"<p>{len(entries)} entries across {len(counts)} groups. Search includes the full prompt text.</p>"
          "<div class='controls'><label>Search <input id='search' type='search' placeholder='Task, wording or evidence…'></label>"
          f"<label>Test <select id='group'><option value=''>All tests</option>{options}</select></label>"
          "<button id='expand'>Expand shown</button><button id='collapse'>Collapse all</button></div><p id='count' role='status'></p>"
          +''.join(sections)+f'<script>{js}</script></body></html>')
    for name,text in [('prompt-catalogue.html',page),('prompt-catalogue.md','\n\n'.join(md)+'\n'),('prompt-catalogue.txt','\n\n'.join(txt)+'\n')]:
        (dest/name).write_text(text)
    return entries

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path)
    args=parser.parse_args();entries=write_catalogue(args.output)
    print(f'Wrote HTML, Markdown and text: {len(entries)} entries')
