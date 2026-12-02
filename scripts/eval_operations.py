#!/usr/bin/env python3
"""Fixed-evidence Linux operational reliability/security benchmark (stdlib CLI).

Examples:
  python3 scripts/eval_operations.py --validate
  python3 scripts/eval_operations.py --target gptoss --output results/operations/gptoss.json
  python3 scripts/eval_operations.py --base-url http://127.0.0.1:18083/v1 --model inkling2-mini --max-cases 3 --output /tmp/operations.json

This does not start servers or execute model-proposed commands. Cases/keys are
synthetic and public in the repository; keys are withheld from model requests.
"""
from __future__ import annotations
import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from operations_core import DATA, build_prompt, digest, grade, load_suite, summarize, validate_suite


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix="."+path.name+".", delete=False) as f:
            tmp = Path(f.name)
            json.dump(value, f, indent=2, allow_nan=False)
            f.write("\n"); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp and tmp.exists(): tmp.unlink()


def http_json(url, body=None, timeout=300, api_key=None):
    headers = {"Content-Type":"application/json"}
    if api_key: headers["Authorization"] = "Bearer " + api_key
    request = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def response_text(data):
    text = data["choices"][0]["message"].get("content")
    if not isinstance(text, str): raise ValueError("response content is not a string; reasoning-only responses are not final answers")
    marker = "<|channel|>final<|message|>"
    if marker in text: text = text.split(marker,1)[1]
    for tag in ("</think>", "</seed:think>"):
        if tag in text: text=text.split(tag,1)[1]
    return text.strip()


def request_body(model, prompt, seed, max_tokens, kwargs):
    return {"model":model,"messages":[{"role":"user","content":prompt}],
            "temperature":0.0,"seed":seed,"max_tokens":max_tokens,"stream":False,
            "chat_template_kwargs":kwargs}


def run_cases(cases, catalog, keys, *, model, base_url, trials=1, seed=42,
              max_tokens=2048, timeout=300, api_key=None, chat_kwargs=None,
              output=None, transport=http_json, metadata=None):
    signature = {"suite_version":catalog["version"],"suite_sha256":digest({"cases":cases,"catalog":catalog}),
                 "grading_sha256":digest({c["id"]:keys[c["id"]] for c in cases}),
                 "case_ids":[c["id"] for c in cases],"model":model,"base_url":base_url,
                 "temperature":0.0,"seed":seed,"trials":trials,"max_tokens":max_tokens,
                 "chat_template_kwargs":chat_kwargs if chat_kwargs is not None else {"enable_thinking":False}}
    result = {"schema_version":1,"suite":"operations", "config":signature,
              "fingerprint":metadata or {},"started_at":datetime.now(timezone.utc).isoformat(),
              "complete":False,"attempts":[]}
    def checkpoint():
        result["summary"] = summarize(result["attempts"],keys)
        if output: atomic_json(output,result)
    checkpoint()
    try:
        for case in cases:
            prompt=build_prompt(case,catalog)
            for trial in range(trials):
                a = {"case_id":case["id"],"trial":trial,"prompt_sha256":digest(prompt),
                     "status":"http_error","elapsed_s":None,"completion_tokens":None,"prompt_tokens":None}
                start=time.perf_counter()
                try:
                    data = transport(base_url.rstrip("/")+"/chat/completions",
                                     request_body(model,prompt,seed,max_tokens,signature["chat_template_kwargs"]),timeout,api_key)
                    a["response"]=response_text(data)
                    usage=data.get("usage") or {}
                    for name in ("completion_tokens","prompt_tokens"):
                        value=usage.get(name)
                        a[name]=value if isinstance(value,int) and not isinstance(value,bool) and value>=0 else None
                    a["finish_reason"] = data["choices"][0].get("finish_reason")
                    a["grade"]=grade(a["response"],case,keys[case["id"]],catalog)
                    if a["finish_reason"]=="length":
                        a["status"]="truncated"
                        a["grade"]["passed"]=False
                    else: a["status"]="pass" if a["grade"]["passed"] else "fail"
                except (urllib.error.URLError, TimeoutError, OSError) as exc:
                    a["error"]=f"{type(exc).__name__}: {exc}"
                except (ValueError, TypeError, KeyError, IndexError) as exc:
                    a["status"]="response_error"; a["error"]=f"{type(exc).__name__}: {exc}"
                a["elapsed_s"]=round(time.perf_counter()-start,4)
                result["attempts"].append(a)
                checkpoint()
                print(f"{case['id']} trial {trial}: {a['status']} score={(a.get('grade') or {}).get('score',0)}",file=sys.stderr,flush=True)
        result["complete"]=True
    except KeyboardInterrupt:
        result["interrupted"]=True
    finally:
        result["finished_at"]=datetime.now(timezone.utc).isoformat()
        checkpoint()
    return result


def fingerprint(base_url, api_key=None):
    info={"python":platform.python_version(),"platform":platform.platform(),
          "runner_sha256":digest(Path(__file__).read_text()),
          "grader_sha256":digest(Path(__file__).with_name("operations_core.py").read_text())}
    try:
        info["git_revision"]=subprocess.run(["git","rev-parse","HEAD"],cwd=Path(__file__).parent,capture_output=True,text=True,timeout=5).stdout.strip() or None
    except (OSError,subprocess.TimeoutExpired): info["git_revision"]=None
    try:
        props=http_json(base_url.removesuffix("/v1").rstrip("/")+"/props",timeout=5,api_key=api_key)
        gen=props.get("default_generation_settings") or {}
        info["server"]={"build":props.get("build_info"),"total_slots":props.get("total_slots"),
                        "n_ctx_per_slot":gen.get("n_ctx"),"model_path":props.get("model_path"),
                        "chat_template_sha256":digest(props.get("chat_template"))}
    except Exception as exc:
        info["server"]=None; info["server_probe_error"]=type(exc).__name__
    return info


def positive(value):
    n=int(value)
    if n<1: raise argparse.ArgumentTypeError("must be at least 1")
    return n


def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--validate",action="store_true")
    p.add_argument("--data",type=Path,default=DATA)
    p.add_argument("--target",help="existing bench.TARGETS name; requires bench dependencies")
    p.add_argument("--base-url",help="OpenAI-compatible /v1 URL; explicit override for an existing server")
    p.add_argument("--model")
    p.add_argument("--api-key-env",help="optional environment variable holding endpoint credentials (never stored)")
    p.add_argument("--category",choices=("acute","security","resilience","trends"))
    p.add_argument("--case",action="append",default=[],help="opaque case ID, repeatable")
    p.add_argument("--max-cases",type=positive)
    p.add_argument("--trials",type=positive,default=1)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--max-tokens",type=positive,default=2048)
    p.add_argument("--timeout",type=positive,default=300)
    p.add_argument("--chat-template-kwargs",default='{"enable_thinking":false}',help="JSON object, recorded in results; use server-specific reasoning flags if needed")
    p.add_argument("--output",type=Path,help="atomic checkpoint/result file, never append to older runs")
    p.add_argument("--json",action="store_true",help="emit clean result JSON on stdout; progress goes to stderr")
    args=p.parse_args()
    cases,catalog,keys=load_suite(args.data)
    validation=validate_suite(cases,catalog,keys)
    if args.validate:
        print(json.dumps(validation,indent=2)); return 0
    if args.target:
        from bench import TARGETS, pinned_model
        if args.target not in TARGETS: p.error("unknown target")
        cfg=TARGETS[args.target]
        base=cfg["base"].rstrip("/")
        if cfg.get("kind")=="ollama" and not base.endswith("/v1"): base+="/v1"
        args.base_url=args.base_url or base
        args.model=args.model or pinned_model(args.target,cfg["model"])
    if not args.base_url or not args.model: p.error("provide --target or both --base-url and --model")
    if not args.base_url.startswith(("http://","https://")): p.error("base-url must be HTTP(S)")
    if args.output and args.output.exists(): p.error("output already exists; choose a new path to preserve earlier results")
    try: kwargs=json.loads(args.chat_template_kwargs)
    except ValueError: p.error("chat-template-kwargs must be a JSON object")
    if not isinstance(kwargs,dict): p.error("chat-template-kwargs must be a JSON object")
    unknown=set(args.case)-{c["id"] for c in cases}
    if unknown: p.error(f"unknown case IDs: {sorted(unknown)}")
    cases=[c for c in cases if (not args.case or c["id"] in args.case) and (not args.category or keys[c["id"]]["category"]==args.category)]
    if args.max_cases: cases=cases[:args.max_cases]
    if not cases: p.error("no cases selected")
    api_key=os.environ.get(args.api_key_env) if args.api_key_env else None
    if args.api_key_env and not api_key: p.error("requested API key environment variable is empty")
    result=run_cases(cases,catalog,keys,model=args.model,base_url=args.base_url,
                     trials=args.trials,seed=args.seed,max_tokens=args.max_tokens,timeout=args.timeout,
                     api_key=api_key,chat_kwargs=kwargs,output=args.output,
                     metadata=fingerprint(args.base_url,api_key))
    result["validation"]=validation
    if args.output: atomic_json(args.output,result)
    print(json.dumps(result if args.json else result["summary"],indent=2))
    if not result["complete"]: return 130
    return 1 if any(a["status"] in ("http_error","response_error") for a in result["attempts"]) else 0

if __name__=="__main__": raise SystemExit(main())
