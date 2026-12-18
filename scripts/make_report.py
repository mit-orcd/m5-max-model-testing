#!/usr/bin/env python3
"""Generate the HTML report for one machine's results directory.

Reports are per machine (CPU + GPU), then models. A hub at docs/index.html
lists every known machine; docs/compare.html joins the same tests across machines.

  scripts/make_report.py                      # docs/results/ + hub
  scripts/make_report.py --results docs/results-linux
  scripts/make_report.py --hub-only
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
DOCS = ROOT / "docs"
MACHINES_DIR = ROOT / "scripts" / "machines"
RESULTS = DOCS / "results"
MACHINE: dict = {}
OUT = RESULTS / "report.html"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import results_db as store
import eval_bash  # noqa: E402
import eval_code  # noqa: E402
import eval_python  # noqa: E402
import eval_research  # noqa: E402

# Prompts are pulled from the eval modules rather than copied, so the instruction
# shown next to a code sample is by construction the one that produced it.
PROMPT_MODULES = [("c", "C", eval_code), ("python", "Python", eval_python),
                  ("bash", "Bash", eval_bash)]
PROMPT_BY_TASK: dict[tuple[str, str], tuple[str, str]] = {}
for _lang, _label, _mod in PROMPT_MODULES:
    for _which in ("all", "brutal"):
        for _t in _mod.task_set(_which):
            PROMPT_BY_TASK[(_lang, _t["name"])] = (_t["sig"], _mod.build_prompt(_t))

TARGETS = ["gptoss", "gptoss-vllm", "gptoss120", "gemma", "coder-next", "devstral", "devstral2", "mistral-small4", "qwen27",
           "qwen27-vllm", "qwen27-sglang", "qwen36-35b", "qwen35", "qwen35-vllm", "qwen36-27b", "ornith", "coder", "deepseek-32b", "aya",
           "glm-flash", "north", "laguna", "laguna-mlx", "laguna21", "qwen38flash", "k2horizon", "ollama",
           "llama33", "qwen3-30b",
           "qwen35-122b", "qwen35-27b", "laguna-s", "nemotron3", "katcoder", "katcoder-reap",
           "ling", "seed-oss", "deepseek-v4", "nex25-mini", "kimi-k3", "flint", "lfm3-1.7b", "inkling2-mini"]
NAMES = {"qwen4-35b": "Qwen4-35B-A3B", "comet60": "Comet 60B-A12B", "hypernova60": "HyperNova 60B 2605", "gemma31": "Gemma 4 31B IT", "nemotron35-super-vl": "NVIDIA Nemotron 3.5 Super VL 120B-A12B", "gptoss": "gpt-oss-20b", "gptoss-vllm": "gpt-oss-20b (vLLM)",
         "gptoss120": "gpt-oss-120b", "gemma": "gemma-4-26b", "coder-next": "qwen3-coder-next 80B",
         "devstral": "devstral-2 24b", "devstral2": "devstral-2 24b (rerun)",
         "mistral-small4": "mistral-small-4 119B",
         "qwen27": "qwen3.8-27b", "qwen36-35b": "qwen3.6-35b",
         "qwen35": "qwen3.5-35b", "qwen36-27b": "qwen3.6-27b", "ornith": "ornith-1.5 35b",
         "coder": "qwen3-coder-30b", "deepseek-32b": "deepseek-r1 32b", "aya": "aya-23 35b",
         "glm-flash": "glm-4.7-flash", "ollama": "qwen3.8-27b via Ollama",
         "qwen27-vllm": "qwen3.8-27b (vLLM)", "qwen27-sglang": "qwen3.8-27b (SGLang)",
         "qwen27-llamacpp": "qwen3.8-27b (llama.cpp)",
         "qwen27-ollama": "qwen3.8-27b (Ollama GGUF)",
         "qwen35-vllm": "qwen3.5-35b (vLLM)",
         "north": "north-mini-code",
         "laguna": "laguna-xs-2.1", "laguna-mlx": "laguna-xs.2 (MLX)",
         "laguna21": "laguna-xs 2.1",
         "qwen38flash": "qwen3.8-flash-next 125B",
         "k2horizon": "k2-horizon 36B-A4B", "llama33": "llama-3.3 70b", "qwen3-30b": "qwen3 30b-a3b",
         "qwen35-122b": "qwen3.5-122b-a10b", "qwen35-27b": "qwen3.5-27b",
         "laguna-s": "laguna-s 2.1 117B", "nemotron3": "nemotron-3-super 120B",
         "katcoder": "kat-coder v2.5 35B", "katcoder-reap": "kat-coder v2.5 REAP-18B",
         "ling": "ling-2.6-flash 104B", "seed-oss": "seed-oss 36b",
         "deepseek-v4": "deepseek-v4-flash 284B", "nex25-mini": "nex-n2.5-mini 35B",
         "kimi-k3": "kimi-k3 (referee)",
         "flint": "Recursive Flint",
         "lfm3-1.7b": "LiquidAI LFM3-1.7B",
         "inkling2-mini": "Inkling 2 Mini",
}

# Architecture: dense models activate every parameter each token; MoE models route to a
# few experts, so "active" is the per-token compute footprint and the reason a 125B model
# can decode like a 6B one. Active params and expert counts from the model cards.
ARCH = {
    "qwen4-35b": ("MoE", "57B incl. embeddings/MTP", "3.8B", "256, top-8 +1"),
    "comet60": ("MoE", "61.1B", "12.3B", "256, top-22"),
    "hypernova60": ("MoE", "59B", "—", "—"),
    "gemma31": ("dense", "31B", "31B", "—"),
    "nemotron35-super-vl": ("MoE", "124.5B", "12B", "—"),
    "flint": ("MoE", "39.8B", "2.5B", "—"),
    "lfm3-1.7b": ("dense", "1.7B", "1.7B", "—"),
    "inkling2-mini": ("MoE", "26.4B", "—", "128, top-8"),
    "qwen38flash": ("MoE", "125B", "6B", "512, top-10 +1"),
    "gptoss120": ("MoE", "117B", "5.1B", "128, top-4"),
    "gptoss": ("MoE", "21B", "3.6B", "32, top-4"),
    "gptoss-vllm": ("MoE", "21B", "3.6B", "32, top-4"),
    "coder-next": ("MoE", "80B", "3B", "512, top-10 +1"),
    "coder": ("MoE", "30B", "3B", "128, top-8"),
    "qwen3-30b": ("MoE", "30.5B", "3.3B", "128, top-8"),
    "laguna": ("MoE", "33.4B", "3B", "256 +1 shared"),
    "laguna-mlx": ("MoE", "33.4B", "3B", "256 +1 shared"),
    "laguna21": ("MoE", "33.4B", "3B", "256 +1 shared"),
    "qwen36-35b": ("MoE", "35B", "3B", "256, top-8 +1"),
    "qwen35": ("MoE", "35B", "3B", "256, top-8 +1"),
    "qwen35-vllm": ("MoE", "35B", "3B", "256, top-8 +1"),
    "ornith": ("MoE", "36B", "3B", "256, top-8 +1"),
    "gemma": ("MoE", "25.2B", "3.8B", "128, top-8 +1"),
    "k2horizon": ("MoE", "36B", "4B", "—"),
    "glm-flash": ("MoE", "30B", "3B", "64, top-4 +1"),
    "north": ("MoE", "30B", "3B", "128, top-8"),
    "qwen35-122b": ("MoE", "122B", "10B", "256, top-8 +1"),
    "laguna-s": ("MoE", "117B", "3B", "256, top-10 +1 shared"),
    "nemotron3": ("MoE", "120B", "12B", "512, top-22 +1"),
    "ling": ("MoE", "104B", "6B", "256, top-8"),
    "katcoder": ("MoE", "35B", "3B", "256, top-8 +1"),
    # REAP keeps the same routing but drops half the experts outright
    "katcoder-reap": ("MoE", "18B", "3B", "128, top-8 +1"),
    "nex25-mini": ("MoE", "35B", "3B", "256, top-8"),
    "deepseek-v4": ("MoE", "284B", "13B", "256, top-6 +1"),
    "qwen35-27b": ("dense", "27B", "27B", "—"),
    "seed-oss": ("dense", "36B", "36B", "—"),
    "qwen27": ("dense", "27B", "27B", "—"),
    "qwen27-vllm": ("dense", "27B", "27B", "—"),
    "qwen27-sglang": ("dense", "27B", "27B", "—"),
    "qwen27-llamacpp": ("dense", "27B", "27B", "—"),
    "qwen27-ollama": ("dense", "27B", "27B", "—"),
    "ollama": ("dense", "27B", "27B", "—"),
    "mistral-small4": ("MoE", "119B", "6B", "128, top-4"),
    "devstral": ("dense", "24B", "24B", "—"),
    "devstral2": ("dense", "24B", "24B", "—"),
    "qwen36-27b": ("dense", "27B", "27B", "—"),
    "deepseek-32b": ("dense", "32B", "32B", "—"),
    "aya": ("dense", "35B", "35B", "—"),
    "llama33": ("dense", "70B", "70B", "—"),
}

# Models kept for the record but out of the running, with the reason. Their full
# per-task sections are still written; they are only pulled out of the main table,
# the cost table and the nav, so a ranking is not led by something nobody would run.
SIDELINED = {
    "deepseek-32b": "A dense 32B reasoning distill: it thinks at length before "
                    "every answer, which at 32B dense costs more wall clock than "
                    "any score it returns can justify. Superseded by MoE reasoners "
                    "that activate a tenth of the weights.",
    "llama33": "A dense 70B: on this machine it decodes at roughly 0.02 tok/s under "
               "concurrency, so a full sweep costs more wall clock than any score "
               "it returns can justify.",
    "qwen3-30b": "An MoE 30B served through Ollama: generation stalls under load, "
                 "so a full sweep costs more wall clock than any score it returns "
                 "can justify.",
    "deepseek-v4": "mlx-lm 0.31.3 has no deepseek_v4 class: the server answers "
                   "/v1/models then hangs on every generate. Same dead-end as "
                   "Ling before the bailing_hybrid drop-in — no drop-in landed.",
}

# How each model is served — shown in the report so the stack is reproducible.
STACK = {"north": "Ollama", "ollama": "Ollama",
         "laguna": "llama.cpp fork", "qwen38flash": "llama.cpp fork", "k2horizon": "llama.cpp fork",
         "gptoss-vllm": "vLLM", "qwen27-vllm": "vLLM", "qwen35-vllm": "vLLM",
         "qwen27-sglang": "SGLang",
         "qwen27-llamacpp": "llama.cpp Metal", "qwen27-ollama": "Ollama",
         "mistral-small4": "llama.cpp Metal",
         "flint": "llama.cpp Vulkan", "lfm3-1.7b": "llama.cpp Vulkan",
         "inkling2-mini": "llama.cpp Vulkan"}

# Cross-machine join key: same weights, not the same target id. vLLM/Ollama are
# extra stacks of the family. All five pinned Laguna GGUF runs use XS-2.1.
FAMILY_OVERRIDE = {
    ("m5-max", "laguna"): "laguna-xs-2.1",
    ("m5-max", "laguna-mlx"): "laguna-xs.2",
    ("strix-halo", "laguna21"): "laguna-xs-2.1",
    ("m5-max", "laguna21"): "laguna-xs-2.1",
    ("rtx-pro-6000", "laguna"): "laguna-xs-2.1",
    ("strix-halo", "laguna"): "laguna-xs-2.1",
    ("spark-gb10", "laguna"): "laguna-xs-2.1",
    ("spark-gb10-2", "laguna"): "laguna-xs-2.1",
}


def family_of(machine_id: str, target: str) -> str:
    if (machine_id, target) in FAMILY_OVERRIDE:
        return FAMILY_OVERRIDE[(machine_id, target)]
    if target.endswith("-vllm"):
        return family_of(machine_id, target[: -len("-vllm")])
    if target.endswith("-sglang"):
        return family_of(machine_id, target[: -len("-sglang")])
    if target.endswith("-llamacpp"):
        return family_of(machine_id, target[: -len("-llamacpp")])
    if target == "qwen27-ollama":
        return "qwen3.8-27b"
    if target == "ollama":
        return "qwen3.8-27b"
    name = NAMES.get(target, target)
    return (name.replace(" (vLLM)", "").replace(" (SGLang)", "")
                .replace(" via Ollama", "").replace(" (MLX)", ""))


def stack_label(spec: dict, target: str) -> str:
    mid = spec.get("id")
    if target.endswith("-vllm"):
        return "vLLM"
    if target.endswith("-sglang"):
        return "SGLang"
    if target.endswith("-llamacpp"):
        return "llama.cpp Metal" if mid == "m5-max" else "llama.cpp"
    if target in ("ollama", "north", "qwen27-ollama"):
        return "Ollama"
    if mid == "m5-max":
        if target in ("laguna", "qwen38flash", "k2horizon"):
            return "llama.cpp fork"
        if target == "mistral-small4":
            return "llama.cpp Metal"
        return spec.get("stack_default") or "MLX"
    if target in ("qwen38flash", "k2horizon"):
        return "llama.cpp fork"
    return spec.get("stack_default") or "llama.cpp CUDA"

# (suffix, language for highlight.js, file extension)
SUITES = [("ceval", "C", "c", "c"), ("python", "Python", "python", "py"),
          ("bash", "Bash", "bash", "sh"), ("chard", "C (hard)", "c", "c"),
          ("pyhard", "Python (hard)", "python", "py"),
          ("shhard", "Bash (hard)", "bash", "sh"),
          ("research", "Research", "markdown", "md")]

# The brutal set is scored separately: it is not part of the 126-trial coding
# total, so those numbers stay comparable with every earlier run.
BRUTAL_SUITES = [("brutal-c", "C (brutal)", "c", "c"),
                 ("brutal-python", "Python (brutal)", "python", "py"),
                 ("brutal-bash", "Bash (brutal)", "bash", "sh")]

# Suite metadata keyed by suffix, and which suites belong to which technology
# page. The research paper is its own page; everything else groups by language.
SUITE_META = {s: (label, lang, ext) for s, label, lang, ext in SUITES + BRUTAL_SUITES}
TECH_SUITES = {
    "c": ["ceval", "chard", "brutal-c"],
    "python": ["python", "pyhard", "brutal-python"],
    "bash": ["bash", "shhard", "brutal-bash"],
    "research": ["research"],
}
TECH_PAGES = {  # tech -> (filename, page title, highlight.js lang)
    "c": ("models-c.html", "C", "c"),
    "python": ("models-python.html", "Python", "python"),
    "bash": ("models-bash.html", "Bash", "bash"),
    "research": ("models-research.html", "Research paper", "markdown"),
}

BRUTAL_TASKS = [
    ("arena_alloc", "C arena", "fixed-buffer allocator: alignment, block merging, "
                               "and a realloc that grows in place"),
    ("utf8_next", "C utf8", "strict UTF-8 decode: overlong forms, surrogates, "
                            "and everything past U+10FFFF"),
    ("clone_graph", "Py clone", "deep copy that survives cycles and keeps shared "
                                "references shared"),
    ("path_glob", "Py glob", "glob matcher where '*' must not cross '/' and '**' must "
                              "match zero segments"),
    ("csv_to_tsv", "Sh csv", "RFC-4180 parser in shell: quoted commas, doubled quotes, "
                             "newlines inside fields"),
    ("total_size", "Sh sizes", "sum file bytes under filenames containing spaces, "
                               "newlines, globs and leading dashes"),
]

FIGCSS = """
figure { margin: .6rem 0 1.4rem; }
figure img { max-width: 100%; border: 1px solid var(--line); border-radius: 6px;
             background: var(--panel); }
figcaption { color: var(--dim); font-size: 12.5px; margin-top: .3rem; }
"""

CSS = """
 :root { --bg:#ffffff; --panel:#ffffff; --line:#e1e7f0; --fg:#202839; --dim:#53647a; --link:#185eb4; }
 * { box-sizing: border-box; }
 body { font: 15px/1.5 -apple-system, BlinkMacSystemFont, sans-serif; max-width: 1400px;
        margin: 0 auto; padding: 0 1rem 4rem; background: var(--bg); color: var(--fg); }
 a { color: var(--link); text-decoration: none; } a:hover { text-decoration: underline; }
 h1 { font-size: 21px; margin: .6rem 0 .2rem; }
 h2 { font-size: 17px; margin: 1.6rem 0 .4rem; padding-top: .6rem; border-top: 1px solid var(--line); }
 h3 { font-size: 14px; margin: .9rem 0 .2rem; }
 h2 small, h3 small { color: var(--dim); font-weight: normal; }

 nav { position: sticky; top: 0; z-index: 10; background: rgba(255,255,255,.94);
       backdrop-filter: blur(8px); border-bottom: 1px solid var(--line);
       padding: .5rem 0; margin-bottom: .6rem; display: flex; gap: 1rem; align-items: center;
       flex-wrap: wrap; font-size: 13px; }
 nav select { background: var(--panel); color: var(--fg); border: 1px solid var(--line);
              border-radius: 5px; padding: 3px 6px; font-size: 13px; max-width: 230px; }
 nav .sp { flex: 1; }
 nav .brand { color: var(--fg); }
 nav a.up { color: var(--dim); }

 .machines-wrap { overflow-x: auto; }
 .machines { display: grid; margin: 1rem 0; column-gap: 1.2rem; row-gap: .75rem;
             grid-template-columns: repeat(var(--n, 3), minmax(280px, 1fr)); }
 .machine { display: contents; }
 .mresults { display: flex; flex-direction: column; min-width: 0; grid-row: 2; }
 .mhead, .mcols, .mcell, .mfoot { background: var(--panel); border: 1px solid var(--line); }
 .mhead { grid-row: 1; border-radius: 8px; padding: .8rem 1rem .45rem; }
 .mhead h2 { border: 0; margin: 0 0 .3rem; padding: 0; }
 .mhead h2 a { color: var(--fg); }
 .mhead h2 a:hover { color: var(--link); }
 .mlinks { font-size: 12px; margin: .5rem 0 0; display: flex; flex-wrap: wrap; gap: .2rem .75rem; }
 .mresults table { table-layout: fixed; margin: 0; background: var(--panel); }
 .mresults th, .mresults td { font-size: 12px; }
 .mresults th:nth-child(2), .mresults td:nth-child(2) { width: 3.6em; }
 .mresults th:nth-child(3), .mresults td:nth-child(3) { width: 4.8em; }
 .mresults th:nth-child(4), .mresults td:nth-child(4) { width: 3.6em; }
 .mresults td.n { overflow: hidden; text-overflow: ellipsis; }
 .mresults td a { color: inherit; }
 .mresults td a:hover { color: var(--link); }
 .mresults tr.ph { color: var(--dim); }
 .mfoot { border-radius: 0 0 8px 8px; border-top: 0; padding: .45rem 1rem .8rem;
          font-size: 12px; line-height: 1.4; margin-top: auto; }
 @media (max-width: 900px) {
   .machines { grid-template-columns: 1fr; }
   .machine { display: flex; flex-direction: column; gap: .75rem; }
   .mhead, .mresults { grid-row: auto; }
 }
 .spec { font-size: 13px; color: var(--dim); margin: 0; line-height: 1.55; }
 .spec b { color: var(--fg); font-weight: 600; }

 table { border-collapse: collapse; width: 100%; font-size: 12px; line-height: 1.25; }
 td, th { border: 1px solid var(--line); padding: 2px 6px; white-space: nowrap; }
 th { background: var(--panel); position: sticky; top: 42px; cursor: pointer; user-select: none; }
 th:hover { background: #f4f7fb; }
 th.sorted::after { content: ' \\25BE'; color: var(--link); }
 th.sorted.asc::after { content: ' \\25B4'; }
 tbody tr:hover { background: #f4f7fb; }

 /* score shading — lets you scan a column without reading every number */
 .s-hi  { background: rgba(63,185,80,.20); }
 .s-mid { background: rgba(210,153,34,.16); }
 .s-lo  { background: rgba(219,109,40,.16); }
 .s-bad { background: rgba(248,81,73,.18); }
 .s-err { background: #e1e7f0; color: var(--dim); }
 .s-mix { background: #adbdd1; color: #202839; }
 td.s-hi > a, td.s-mid > a, td.s-lo > a, td.s-bad > a,
 td.s-err > a, td.s-mix > a { color: inherit; display: block;
   margin: -2px -6px; padding: 2px 6px; }
 td.s-hi > a:hover, td.s-mid > a:hover, td.s-lo > a:hover, td.s-bad > a:hover,
 td.s-err > a:hover, td.s-mix > a:hover { text-decoration: underline; }
 .dim { color: var(--dim); }
 .d-up { color: #116b61; }
 .d-dn { color: #a13e41; }
 .d-eq { color: var(--dim); }
 .cmp { overflow-x: auto; margin: .6rem 0 1.2rem; }

 .cards { display: flex; gap: .7rem; flex-wrap: wrap; margin: .6rem 0 .9rem; }
 .card { flex: 1; min-width: 210px; background: var(--panel); border: 1px solid var(--line);
         border-left: 3px solid var(--link); border-radius: 6px; padding: .5rem .7rem; }
 .card .k { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; color: var(--dim); }
 .card .v { font-size: 15px; font-weight: 600; margin: .1rem 0; }
 .card .d { font-size: 12px; color: var(--dim); line-height: 1.35; }
 .refcard { border-left-color: #53647a; flex-basis: 100%; }

 .side { display: flex; gap: 1.5rem; align-items: flex-start; }
 .side > div { flex: 1; min-width: 0; }
 .note { background: var(--panel); border-left: 3px solid var(--link); font-size: 12px;
         line-height: 1.4; padding: .4rem .7rem; margin: .35rem 0; border-radius: 0 5px 5px 0; }
 .recap { font-size: 12.5px; color: var(--dim); margin: .1rem 0 .5rem; }
 .recap b { color: var(--fg); }

 pre { margin: 0 0 1rem; border-radius: 6px; } pre code { border-radius: 6px; }
 pre.repro { border-left: 3px solid var(--link); }
 pre.repro code { font-size: 12.5px; }
 details { margin: .4rem 0 .4rem 1rem; } summary { cursor: pointer; }
 details.chart-method { margin: .15rem 0 .5rem 0; font-size: 12.5px; color: var(--dim); }
 details.chart-method > summary { color: var(--dim); }
 details.chart-method[open] { color: var(--fg); }
 details.chart-method p { margin: .35rem 0 0; }
 details.example { border: 1px solid var(--line); border-left: 3px solid #116b61;
   border-radius: 6px; padding: .3rem .7rem; margin: .5rem 0 1rem; }
 details.example > summary { color: var(--link); font-size: 13px; }
 details.prompt > summary { color: #116b61; font-size: .85rem; }
 pre.prompt-text { white-space: pre-wrap; background: #f4f7fb; border-left: 3px solid #116b61;
   padding: .6rem .8rem; margin: .3rem 0 .6rem 0; font-size: .85rem; color: #35465f; }
 .promptlist { columns: 2; column-gap: 1.5rem; } .promptlist details { break-inside: avoid; }
 .csvlist { font-size: 13px; line-height: 1.7; }
 @media (max-width: 900px) { .promptlist { columns: 1; } }
 summary:hover { color: var(--link); }
 .meta { color: var(--dim); font-size: 12.5px; margin: .5rem 0 .2rem; }
 .status { color: #a13e41; }
 .top { float: right; font-size: 11px; font-weight: normal; }
 .fr-cell { scroll-margin-top: 56px; padding: .55rem .75rem; margin: 0 0 .8rem;
            border: 1px solid var(--line); border-radius: 6px; background: var(--panel); }
 .fr-cell:target { outline: 2px solid var(--link); }
 .fr-cell h3 { margin: .1rem 0 .35rem; border: 0; padding: 0; }
 pre.fr-console { white-space: pre-wrap; background: #f4f7fb; border: 1px solid var(--line);
   padding: .7rem .85rem; margin: .3rem 0 0; font-size: 12.5px; color: #35465f; }
"""

CSS += Path(__file__).with_name("soft-light.css").read_text()

SCRIPT = """
if (typeof hljs !== 'undefined') hljs.highlightAll();

// Parse a cell into a sortable number: "43/48" -> .896, "12.2k" -> 12200,
// "1.9 min" -> 1.9, "83.3" -> 83.3, "—" -> -Infinity (always sorts last).
function cellVal(td) {
  const raw = (td.getAttribute('data-v') ?? td.textContent).trim();
  if (!raw || raw === '\\u2014') return -Infinity;
  const frac = raw.match(/^(\\d+(?:\\.\\d+)?)\\s*\\/\\s*(\\d+(?:\\.\\d+)?)/);
  if (frac) return parseFloat(frac[1]) / parseFloat(frac[2]);
  const k = raw.match(/^(\\d+(?:\\.\\d+)?)k/);
  if (k) return parseFloat(k[1]) * 1000;
  const num = raw.match(/-?\\d+(?:\\.\\d+)?/);
  if (num) return parseFloat(num[0]);
  return raw.toLowerCase();
}

document.querySelectorAll('table').forEach(table => {
  const heads = table.tHead ? table.tHead.rows[0] : table.rows[0];
  if (!heads) return;
  Array.from(heads.cells).forEach((th, i) => {
    th.addEventListener('click', () => {
      const body = table.tBodies[0] || table;
      const rows = Array.from(body.rows).filter(r => r !== heads);
      // First click: descending (matches the default ranking). Click again to reverse.
      const asc = th.classList.contains('sorted') && !th.classList.contains('asc');
      rows.sort((a, b) => {
        const x = cellVal(a.cells[i]), y = cellVal(b.cells[i]);
        if (typeof x === 'string' || typeof y === 'string')
          return asc ? String(x).localeCompare(String(y)) : String(y).localeCompare(String(x));
        return asc ? x - y : y - x;
      });
      rows.forEach(r => body.appendChild(r));
      Array.from(heads.cells).forEach(h => h.classList.remove('sorted', 'asc'));
      th.classList.add('sorted');
      if (asc) th.classList.add('asc');
    });
  });
});

// Jump-to-model dropdown
const jump = document.getElementById('jump');
if (jump) jump.addEventListener('change', e => {
  if (e.target.value) location.hash = e.target.value;
});

// Expand/collapse every <details> in one click
const toggle = document.getElementById('toggle-all');
if (toggle) toggle.addEventListener('click', e => {
  e.preventDefault();
  const items = document.querySelectorAll('details');
  const anyClosed = Array.from(items).some(d => !d.open);
  items.forEach(d => d.open = anyClosed);
  toggle.textContent = anyClosed ? 'collapse all' : 'expand all';
});
"""


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text())


def known_machines() -> list[dict]:
    out = []
    for p in sorted(MACHINES_DIR.glob("*.json")):
        m = _read_json(p)
        m.setdefault("id", p.stem)
        out.append(m)
    return out


def load_machine(results: Path, explicit: str | None = None) -> dict:
    if explicit:
        p = MACHINES_DIR / f"{explicit}.json"
        if not p.exists():
            raise SystemExit(f"unknown machine {explicit!r} (looked in {MACHINES_DIR})")
        return _read_json(p)
    local = results / "machine.json"
    if local.exists():
        return _read_json(local)
    env = os.environ.get("MACHINE")
    if env:
        return load_machine(results, env)
    # last resort: this host
    import platform
    fallback = "m5-max" if platform.system() == "Darwin" else "rtx-pro-6000"
    p = MACHINES_DIR / f"{fallback}.json"
    return _read_json(p) if p.exists() else {
        "id": "unknown", "short": "this machine", "title": "this machine",
        "cpu": "unknown", "gpu": "unknown", "memory": "unknown",
        "backend": "unknown", "stack_default": "",
        "results": str(results.relative_to(ROOT)) if results.is_relative_to(ROOT) else str(results),
        "href": "report.html",
    }


def configure(results: Path | None = None, machine_id: str | None = None) -> dict:
    """Point the report at one results tree and the machine it was run on."""
    global RESULTS, MACHINE, OUT
    RESULTS = Path(results) if results else Path(os.environ.get("RESULTS_DIR", DOCS / "results"))
    if not RESULTS.is_absolute():
        RESULTS = (ROOT / RESULTS).resolve()
    from result_coverage import discover
    snapshot = store.snapshot(RESULTS)
    if snapshot:
        db, _ = snapshot
        targets = [row[0] for row in db.execute("SELECT DISTINCT target FROM runs WHERE selected ORDER BY target")]
    else:
        targets = discover(RESULTS)
    TARGETS.extend(t for t in targets if t not in TARGETS)
    for target in targets:
        NAMES.setdefault(target, target)
    MACHINE = load_machine(RESULTS, machine_id)
    OUT = RESULTS / "report.html"
    return MACHINE


def machine_spec(m: dict | None = None) -> str:
    m = m or MACHINE
    return (f"{m.get('cpu', '—')} · {m.get('gpu', '—')} · "
            f"{m.get('memory', '—')} · {m.get('backend', '—')}")


def stack_of(t: str) -> str:
    if t == "laguna" and MACHINE.get("id") != "m5-max":
        return MACHINE.get("stack_default") or "llama.cpp"
    return STACK.get(t) or MACHINE.get("stack_default") or "—"


def pinned_runtime(spec: dict | None = None) -> str:
    """Shared-profile rows are the llama-k2 server. The GPU backend is the machine's."""
    mid = (spec or MACHINE).get("id")
    return {
        "m5-max": "llama.cpp Metal",
        "rtx-pro-6000": "llama.cpp CUDA",
        "strix-halo": "llama.cpp Vulkan",
        "spark-gb10": "llama.cpp CUDA",
        "spark-gb10-2": "llama.cpp CUDA",
    }.get(mid, "llama.cpp")


def from_docs(href: str) -> str:
    """Hub pages live in docs/, beside the result trees."""
    if href.startswith(("#", "http://", "https://")):
        return href
    prefix = "docs/"
    if href.startswith(prefix):
        return href[len(prefix):]
    return href


def hub_href() -> str:
    """Relative path from a report in RESULTS/ to docs/index.html."""
    try:
        return Path(os.path.relpath(DOCS / "index.html", RESULTS)).as_posix()
    except ValueError:
        return "index.html"


def sibling_href(name: str) -> str:
    """Repo-root file next to index.html, from a report in RESULTS/."""
    href = hub_href()
    if href.endswith("index.html"):
        return href[: -len("index.html")] + name
    return name


MACHINE_PAGES = (
    ("report.html", "summary"),
    ("analysis.html", "analysis"),
    ("models.html", "models"),
    ("models-c.html", "C"),
    ("models-python.html", "Python"),
    ("models-bash.html", "Bash"),
    ("models-research.html", "research"),
    ("charts.html", "charts"),
)


def machine_href(spec: dict) -> str:
    return spec.get("href", f"{spec.get('results', 'results')}/report.html")


def machine_page(spec: dict, page: str) -> str:
    return machine_href(spec).replace("report.html", page)


def machine_nav(spec: dict) -> str:
    pages = list(MACHINE_PAGES)
    if (ROOT / spec.get("results", "docs/results") / "operations").exists():
        pages.append(("models-operations.html", "operations"))
        pages.append(("coverage.html", "all models / coverage"))
    links = " ".join(
        f"<a href='{html.escape(from_docs(machine_page(spec, page)))}'>{label}</a>"
        for page, label in pages)
    return f"<p class='mlinks'>{links}</p>"


def comparable_run(doc: dict) -> bool:
    """A score may sit next to another machine's score only when the harness
    recorded the shared profile: temperature 0, seed 42, C as gnu11, and one
    16384-token slot. Older sweeps stay on disk and are left out of the tables.

    Aya-23's training context is 8192. llama-server clamps -c 16384 down to
    that, so 8192 is the matched profile for that model only."""
    harness = doc.get("harness") or {}
    server = harness.get("server") or {}
    ctx = server.get("n_ctx_per_slot")
    ctx_ok = ctx == 16384 or (ctx == 8192 and doc.get("target") == "aya")
    return (harness.get("pinned") is True and harness.get("seed") == 42
            and harness.get("c_std") == "gnu11"
            and server.get("total_slots") == 1
            and ctx_ok)


def load_from(results: Path, prefix: str):
    """Prefer results/pinned/ when this tree has a shared-profile rerun."""
    if store.snapshot(results):
        return store.load(results, prefix)
    pinned = results / "pinned" / f"{prefix}.json"
    p = pinned if pinned.exists() else results / f"{prefix}.json"
    if not p.exists():
        return None
    txt = p.read_text()
    m = re.search(r"^\[$", txt, re.M)
    if not m:
        return None
    rows = json.loads(txt[m.start():])
    if not isinstance(rows, list):
        return rows if isinstance(rows, dict) and comparable_run(rows) else None
    kept = [r for r in rows if isinstance(r, dict) and comparable_run(r)]
    return kept or None


def quality_result(results: Path, target: str):
    """Quality uses six probes and mixed-temperature trials, independently of coding."""
    if store.snapshot(results):
        rows = store.load(results, target + "-quality") or []
    else:
        path = results / "pinned" / f"{target}-quality.json"
        if not path.exists():
            path = results / path.name
        if not path.exists():
            return None
        try:
            rows = store.parse(path.read_text())
        except json.JSONDecodeError:
            return None
    return next((row for row in rows if valid_quality(row, target)), None)


def valid_quality(row, target):
    probes = row.get("results", {})
    return (row.get("target") == target and row.get("case") == "quality"
            and row.get("trials") == 3 and row.get("total") == 18
            and set(probes) == {"arith", "exact", "json", "primes", "code", "follow"}
            and all(isinstance(v, list) and len(v) == 3
                    and all(type(x) is bool for x in v) for v in probes.values())
            and row.get("passed") == sum(sum(v) for v in probes.values()))


def load(prefix: str):
    return load_from(RESULTS, prefix)


def analysis_runs(results: Path, suite: str) -> dict:
    """Select the same scenario runs for tables and charts.

    These suites have their own profiles (sampling for framing, multiple
    slots for concurrency); the pinned coding filter does not apply.
    Prefer the broadest concurrency run, then the latest recorded time and filename.
    """
    from result_coverage import scenario_runs
    return {doc["target"]:doc for _,doc in scenario_runs(results,suite)}


def escape_evidence(text: str) -> str:
    """Preserve evidence whitespace without trailing whitespace in HTML source."""
    return re.sub(r"[ \t]+(?=\n|$)",
                  lambda match: "".join("&#32;" if ch == " " else "&#9;" for ch in match[0]),
                  html.escape(text))


def framing_runs(results: Path) -> dict:
    return analysis_runs(results, "framing")


def framing_outcomes(cell: dict | None) -> list:
    if not cell:
        return []
    return list(cell.get("outcomes") or [])


def framing_invalid_n(cell: dict | None) -> int:
    return sum(1 for o in framing_outcomes(cell) if o not in ("fast", "slow"))


def framing_all_invalid(cell: dict | None) -> bool:
    """True when every sampled trial failed correctness checks — not a slow-but-valid loop."""
    outs = framing_outcomes(cell)
    return bool(outs) and all(o not in ("fast", "slow") for o in outs)


def framing_mixed_invalid(cell: dict | None) -> bool:
    """Some, but not all, of the sampled trials failed correctness checks."""
    outs = framing_outcomes(cell)
    if not outs:
        return False
    n_err = sum(1 for o in outs if o not in ("fast", "slow"))
    return 0 < n_err < len(outs)


def framing_fast_denom(cell: dict) -> tuple[int, int]:
    """Fast count and denominator after dropping invalid answers."""
    outs = framing_outcomes(cell)
    n = cell.get("n") or (len(outs) if outs else 20)
    n_err = framing_invalid_n(cell)
    denom = max(0, n - n_err)
    if "fast" in cell and cell["fast"] is not None:
        fast = int(cell["fast"])
    elif cell.get("fast_rate") is not None:
        fast = round(cell["fast_rate"] * n)
    else:
        fast = sum(1 for o in outs if o == "fast")
    return fast, denom


def framing_anchor(target: str, cond: str) -> str:
    return f"{target}-{cond}"


def framing_console(target: str, cond: str, cell: dict) -> str:
    """Prompt + greedy + the 20 trial labels, as the bench recorded them."""
    outs = framing_outcomes(cell)
    if target == "kimi-k3":
        # The referee is a hosted cloud model: nothing was sampled locally.
        # One hand-written answer was graded once against this wording; the
        # 20 labels in the JSON just repeat that single grading.
        lines = [
            "# kimi-k3 is a hosted cloud model — it does not run locally,",
            "# so there is no command and no 20 samples for this cell.",
            "# The referee wrote ONE solution to this task by hand; it was",
            "# graded once against this wording by the same harness.",
            "",
            "# prompt wording being graded against",
            cell.get("prompt") or "(prompt not stored)",
            "",
            f"# referee answer, graded once: {cell.get('greedy') or '—'}"
            + (f"   best_ms {cell['best_ms']}" if cell.get("best_ms") is not None else ""),
        ]
        return "\n".join(lines)
    lines = [
        f"$ python scripts/eval_framing.py --target {target} --only {cond} --trials {cell.get('n') or 20}",
        "",
        "# prompt sent to the model",
        cell.get("prompt") or "(prompt not stored)",
        "",
        f"# greedy (temperature 0): {cell.get('greedy') or '—'}",
        "# 20 samples (temperature 0.7, sampling-randomness)",
    ]
    if outs:
        width = max(2, len(str(len(outs))))
        lines.extend(f"  {i:{width}}  {o}" for i, o in enumerate(outs, 1))
    else:
        lines.append("  (no trial outcomes stored)")
    fast, denom = framing_fast_denom(cell)
    n = cell.get("n") or len(outs)
    correct = cell.get("correct")
    ci = cell.get("ci95")
    extra = []
    if correct is not None:
        extra.append(f"correct {correct}/{n}")
    if ci:
        extra.append(f"ci95 {ci[0]:.0%}-{ci[1]:.0%}")
    if cell.get("best_ms") is not None:
        extra.append(f"best_ms {cell['best_ms']}")
    lines.append("")
    if denom == 0:
        summary = f"# all {n} failed correctness checks"
    else:
        summary = f"# {fast}/{denom} fast of those correct answers"
    lines.append(summary + (f"   {'  '.join(extra)}" if extra else ""))
    return "\n".join(lines)


PERF_TASKS = [("range_sums", "C"), ("dedupe", "Python"), ("top_freq", "Bash")]
PERF_VARIANTS = ("silent", "told")
PERF_SLOTS = 6


def perf_entry(doc: dict, name: str, variant: str) -> dict:
    return (doc.get("variants") or {}).get(variant, {}).get(name) or {}


def perf_has_code(entry: dict) -> bool:
    return bool(entry.get("best_ms") is not None and entry.get("correct"))


def perf_solved_n(doc: dict) -> int:
    return sum(1 for n, _ in PERF_TASKS for v in PERF_VARIANTS
               if perf_has_code(perf_entry(doc, n, v)))


def perf_complete(doc: dict) -> bool:
    return perf_solved_n(doc) == PERF_SLOTS


def perf_baseline_ms(docs: dict) -> dict:
    """Referee (kimi-k3) times per prompt; falls back to the fastest complete
    model answer for any slot the referee has no time for."""
    ref = docs.get("kimi-k3")
    pool = [d for d in docs.values() if perf_complete(d)] or list(docs.values())
    out = {}
    for name, _ in PERF_TASKS:
        for v in PERF_VARIANTS:
            ms = perf_entry(ref, name, v).get("best_ms") if ref else None
            if ms is None:
                vals = [perf_entry(d, name, v).get("best_ms") for d in pool]
                vals = [x for x in vals if x]
                ms = min(vals) if vals else None
            if ms is not None:
                out[(name, v)] = ms
    return out


def perplexity_value(t: str, suffix: str):
    if store.snapshot(RESULTS):
        text = (store.load(RESULTS, f"{t}-{suffix}") or [{}])[0].get("text", "")
    else:
        path = RESULTS / f"{t}-{suffix}.txt"
        if not path.exists():
            return None
        text = path.read_text()
    match = (re.search(r"Perplexity: ([0-9.]+)", text)
             or re.search(r"PPL = ([0-9.]+)", text))
    return float(match.group(1)) if match else None


def perplexity_scores(t: str):
    wiki = perplexity_value(t, "wikitext-perplexity")
    default = perplexity_value(t, "perplexity")
    # Linux perplexity.sh uses WikiText-2 and older sweeps used the short filename.
    if MACHINE.get("id") == "strix-halo":
        return (wiki if wiki is not None else default), None
    return wiki, default


def format_perplexity(v):
    if v is None:
        return "—"
    return f"{v:.2f}" if v < 1000 else f"{v:,.0f}"


def shade(passed: int, total: int) -> str:
    """CSS class for a score cell, so a column can be scanned at a glance."""
    if not total:
        return ""
    pct = passed / total
    return ("s-hi" if pct >= 0.9 else "s-mid" if pct >= 0.75
            else "s-lo" if pct >= 0.5 else "s-bad")


def shade_frac(pct: float) -> str:
    """shade() for a value already expressed as a 0-1 fraction."""
    return ("s-hi" if pct >= 0.9 else "s-mid" if pct >= 0.75
            else "s-lo" if pct >= 0.5 else "s-bad")


def kind_td(t: str) -> str:
    """Dense vs MoE cell, shaded the same way as the architecture table."""
    kind = (ARCH.get(t) or (None,))[0]
    if not kind:
        return "<td class='dim'>—</td>"
    return f"<td class='{'s-hi' if kind == 'MoE' else 's-mid'}'>{kind}</td>"


KIND_TH = ("<th title='dense runs every parameter per token; MoE routes to a few "
           "experts'>type</th>")


def score_td(v: dict | None) -> str:
    if not v:
        return "<td class='dim'>—</td>"
    return (f"<td class='{shade(v['passed'], v['total'])}'>"
            f"<b>{v['passed']}</b>/{v['total']}</td>")


def eff(v: dict | None) -> str:
    """Compact 'time / tokens' for a suite result."""
    if not v or not v.get("total_time_s"):
        return "—"
    mins = v["total_time_s"] / 60
    ktok = (v.get("total_tokens") or 0) / 1000
    return f"{mins:.1f} min / {ktok:.1f}k tok"


def prompt_block(lang: str, task: str) -> str:
    """The instruction that produced the samples below it, collapsed by default."""
    entry = PROMPT_BY_TASK.get((lang, task))
    if not entry:
        return ""
    _sig, prompt = entry
    return ("<details class='prompt'><summary>prompt sent to the model</summary>"
            f"<pre class='prompt-text'>{html.escape(prompt)}</pre></details>")


def suite_sections(t: str, data: dict, label: str, lang: str, ext: str) -> str:
    fails = []
    for task, outcomes in data["results"].items():
        if all(s == "pass" for s in outcomes):
            continue
        note = html.escape(data["notes"].get(task, ""))
        samples = []
        for trial, status in enumerate(outcomes):
            if status == "pass":
                continue
            name = f"{t}-{task}-t{trial}.{ext}"
            f = next((d / name for d in (RESULTS / "pinned" / "failures", RESULTS / "failures")
                      if (d / name).exists()), RESULTS / "failures" / name)
            code = escape_evidence(f.read_text()) if f.exists() else "(no code extracted)"
            temp = "temp 0" if data.get("all_temp0") or trial == 0 else "temp 0.7"
            samples.append(
                f"<div class='sample'><div class='meta'>trial {trial} ({temp}) — "
                f"<span class='status'>{status}</span>"
                f"{f' — <code>{note}</code>' if note else ''}</div>"
                f"<pre><code class='language-{lang}'>{code}</code></pre></div>")
        npass = sum(1 for s in outcomes if s == "pass")
        fails.append(
            f"<details><summary>{task} — {npass}/{len(outcomes)} passed</summary>"
            + prompt_block(lang, task) + "".join(samples) + "</details>")
    effs = f" <small>({eff(data)})</small>" if data.get("total_time_s") else ""
    return (f"<h3>{label} — {data['passed']}/{data['total']}{effs}</h3>"
            + ("".join(fails) if fails else "<p class='dim'>No failures.</p>"))


def collect_headlines(limit: int = 8) -> list[dict]:
    """Top models on the currently configured RESULTS tree, for the hub."""
    out = []
    for t in TARGETS:
        if t in SIDELINED:
            continue
        suites = {s: (load(f"{t}-{s}") or [None])[0] for s, *_ in SUITES}
        speed = load(f"{t}-speed") or load(f"{t}-decode")
        if all(v is None for v in suites.values()) and not speed:
            continue
        total_p = sum(v["passed"] for v in suites.values() if v)
        total_t = sum(v["total"] for v in suites.values() if v)
        dec = next((r for r in speed if r.get("case") == "decode"), {}) if speed else {}
        out.append({
            "t": t, "name": NAMES.get(t, t), "stack": stack_of(t),
            "passed": total_p, "total": total_t, "tok": dec.get("tok_s"),
        })
    out.sort(key=lambda r: (
        -(r["passed"] / r["total"] if r["total"] else 0),
        -(r["tok"] or 0),
    ))
    return out[:limit]


def _hub_primary_better(a: dict, b: dict) -> bool:
    """True if a should replace b as the hub cell for a family on one machine."""
    a_alt = a["stack"] in ("vLLM", "Ollama", "SGLang")
    b_alt = b["stack"] in ("vLLM", "Ollama", "SGLang")
    if a_alt != b_alt:
        return not a_alt
    return a["t"] < b["t"]


def _hub_machine_cells(spec: dict) -> dict[str, dict]:
    """Family → primary run on this machine (coding + decode tok/s)."""
    rdir = ROOT / spec.get("results", "docs/results")
    cells: dict[str, dict] = {}
    if not rdir.is_dir():
        return cells
    for t in TARGETS:
        if t in SIDELINED:
            continue
        suites = {s: (load_from(rdir, f"{t}-{s}") or [None])[0] for s, *_ in SUITES}
        speed = load_from(rdir, f"{t}-speed") or load_from(rdir, f"{t}-decode")
        if all(v is None for v in suites.values()) and not speed:
            continue
        total_p = sum(v["passed"] for v in suites.values() if v)
        total_t = sum(v["total"] for v in suites.values() if v)
        dec = next((r for r in speed if r.get("case") == "decode"), {}) if speed else {}
        rec = {
            "t": t, "stack": pinned_runtime(spec),
            "passed": total_p, "total": total_t, "tok": dec.get("tok_s"),
            "href": from_docs(f"{machine_page(spec, 'models-c.html')}#{t}"),
        }
        fam = family_of(spec["id"], t)
        prev = cells.get(fam)
        if prev is None or _hub_primary_better(rec, prev):
            cells[fam] = rec
    # The referee is a hosted cloud model — no per-suite JSONs on disk — but its
    # solutions are graded and on disk, so show its score on every machine.
    # Hardware-independent, so fall back to the main results tree.
    ref = rdir / "referee" / "kimi-k3"
    if not ref.is_dir():
        ref = DOCS / "results" / "referee" / "kimi-k3"
    if ref.is_dir():
        n = sum(1 for _ in ref.glob("*.c")) + sum(1 for _ in (ref / "py").glob("*.py")) \
            + sum(1 for _ in (ref / "sh").glob("*.sh"))
        if n:
            cells["kimi-k3 (referee)"] = {
                "t": "kimi-k3", "stack": "cloud",
                "passed": n, "total": n, "tok": None,
                "href": from_docs(f"{machine_page(spec, 'analysis.html')}#referee"),
            }
    return cells


def _hub_mcell(fam: str, rec: dict | None) -> str:
    if not rec:
        return (f"<tr class='ph'><td class='n' data-v='{html.escape(fam)}'>{html.escape(fam)}</td>"
                "<td data-v='—'>—</td><td data-v='—'>—</td><td data-v='—'>—</td></tr>")
    kind = (ARCH.get(rec["t"]) or (None,))[0] or "—"
    kcls = "s-hi" if kind == "MoE" else "s-mid" if kind == "dense" else "dim"
    href = html.escape(rec["href"])
    name = (f"<a href='{href}'>{html.escape(fam)}</a> "
            f"<span class='dim'>{html.escape(rec['stack'])}</span>")
    if rec["total"]:
        coding = f"{rec['passed']}/{rec['total']}"
        score = (f"<td class='{shade(rec['passed'], rec['total'])}' data-v='{coding}'>"
                 f"<a href='{href}'><b>{rec['passed']}</b>/{rec['total']}</a></td>")
    else:
        score = "<td class='dim' data-v='—'>—</td>"
    tok = f"{rec['tok']:.0f}" if rec.get("tok") else "—"
    return (
        f"<tr><td class='n' data-v='{html.escape(fam)}'>{name}</td>"
        f"<td class='{kcls}' data-v='{html.escape(kind)}'>{html.escape(kind)}</td>{score}"
        f"<td data-v='{tok}'>{tok}</td></tr>")


def _compare_runs() -> list[dict]:
    """One dict per (machine, target) that has any coding suite on disk."""
    runs = []
    for spec in known_machines():
        rdir = ROOT / spec.get("results", "docs/results")
        if not rdir.is_dir():
            continue
        href_root = spec.get("href", f"{spec.get('results', 'results')}/report.html")
        models_href = href_root.replace("report.html", "models-c.html")
        for t in TARGETS:
            suites = {}
            for s, *_ in SUITES:
                v = (load_from(rdir, f"{t}-{s}") or [None])[0]
                if v and v.get("total"):
                    suites[s] = v
            if not suites:
                continue
            sample = next(iter(suites.values()))
            runs.append({
                "family": family_of(spec["id"], t),
                "machine": spec,
                "target": t,
                "stack": (pinned_runtime(spec) if (sample.get("harness") or {}).get("pinned")
                          else stack_label(spec, t)),
                "suites": suites,
                "href": from_docs(f"{models_href}#{t}"),
            })
    return runs


def _col_key(run: dict) -> tuple[str, str]:
    return (run["machine"]["id"], run["stack"])


def _col_title(run: dict) -> str:
    return f"{run['machine'].get('short', run['machine']['id'])} · {run['stack']}"


def _primary_run(runs: list[dict], machine_id: str) -> dict | None:
    cands = [r for r in runs if r["machine"]["id"] == machine_id]
    cands.sort(key=lambda r: (
        r["stack"] in ("vLLM", "Ollama", "SGLang"),
        r["target"],
    ))
    return cands[0] if cands else None


def _comparable(a: dict | None, b: dict | None) -> bool:
    if not a or not b:
        return False
    return a.get("total") == b.get("total") and a.get("trials") == b.get("trials")


def _coding_pair(a: dict, b: dict) -> tuple[int, int, int]:
    """Passed-A, passed-B, shared total across suites with matching total×trials."""
    pa = pb = tot = 0
    for s, *_ in SUITES:
        da, db = a["suites"].get(s), b["suites"].get(s)
        if not _comparable(da, db):
            continue
        pa += da["passed"]
        pb += db["passed"]
        tot += da["total"]
    return pa, pb, tot


def _coding_total(run: dict) -> tuple[int, int]:
    """Passed, total across every suite this run actually has."""
    p = t = 0
    for s, *_ in SUITES:
        v = run["suites"].get(s)
        if v and v.get("total"):
            p += v["passed"]
            t += v["total"]
    return p, t


def _score_run_cell(run: dict | None) -> str:
    if not run:
        return "<td class='dim'>—</td>"
    p, t = _coding_total(run)
    if not t:
        return "<td class='dim'>—</td>"
    return (f"<td class='{shade(p, t)}'><a href='{html.escape(run['href'])}'>"
            f"<b>{p}</b>/{t}</a></td>")


def _score_cell(v: dict | None) -> str:
    if not v:
        return "<td class='dim'>—</td>"
    return (f"<td class='{shade(v['passed'], v['total'])}'>"
            f"<b>{v['passed']}</b>/{v['total']}</td>")


def _delta_cell(n: int | None) -> str:
    if n is None:
        return "<td class='dim'>—</td>"
    if n > 0:
        cls, txt = "d-up", f"+{n}"
    elif n < 0:
        cls, txt = "d-dn", str(n)
    else:
        cls, txt = "d-eq", "0"
    return f"<td class='{cls}'>{txt}</td>"


def write_compare() -> None:
    """Repo-root compare.html: same tests, same model family, across machines.

    Coding pass/fail is comparable when task count and trial count match.
    tok/s, RSS, perplexity, and generated-code wall-clock are hardware-bound
    and stay on the per-machine reports.
    """
    runs = _compare_runs()
    by_fam: dict[str, list[dict]] = {}
    for r in runs:
        by_fam.setdefault(r["family"], []).append(r)

    # Stable column order: machine order from known_machines, stack within.
    col_order: list[tuple[str, str]] = []
    col_label: dict[tuple[str, str], str] = {}
    for spec in known_machines():
        for r in runs:
            if r["machine"]["id"] != spec["id"]:
                continue
            k = _col_key(r)
            if k not in col_label:
                col_order.append(k)
                col_label[k] = _col_title(r)

    machine_cols = [s for s in known_machines()
                    if any(r["machine"]["id"] == s["id"] for r in runs)]

    cross, single = [], []
    for fam, fruns in by_fam.items():
        mids = {r["machine"]["id"] for r in fruns}
        (cross if len(mids) >= 2 else single).append(fam)

    def fam_spread(fam: str) -> tuple:
        fr = by_fam[fam]
        scores = []
        for spec in machine_cols:
            r = _primary_run(fr, spec["id"])
            if not r:
                continue
            p, t = _coding_total(r)
            if t:
                scores.append(p / t)
        if len(scores) < 2:
            return (0, fam)
        return (-abs(max(scores) - min(scores)), fam)
    cross.sort(key=fam_spread)
    single.sort()

    sum_rows = []
    for fam in cross:
        fr = by_fam[fam]
        cells = [_score_run_cell(_primary_run(fr, spec["id"])) for spec in machine_cols]
        if all(c == "<td class='dim'>—</td>" for c in cells):
            continue
        stacks = " · ".join(dict.fromkeys(
            r["stack"] for spec in machine_cols
            if (r := _primary_run(fr, spec["id"]))))
        dim = f" <span class='dim'>{html.escape(stacks)}</span>" if stacks else ""
        sum_rows.append(
            f"<tr><td>{html.escape(fam)}{dim}</td>{''.join(cells)}</tr>")

    suite_blocks = []
    for fam in cross:
        fr = by_fam[fam]
        fam_cols = [k for k in col_order if any(_col_key(r) == k for r in fr)]
        body = []
        for s, label, *_ in SUITES:
            cells = []
            for k in fam_cols:
                hit = next((r for r in fr if _col_key(r) == k), None)
                v = hit["suites"].get(s) if hit else None
                cells.append(_score_cell(v))
            if all(c == "<td class='dim'>—</td>" for c in cells):
                continue
            body.append(f"<tr><td>{html.escape(label)}</td>{''.join(cells)}</tr>")
        if not body:
            continue
        heads = "".join(f"<th>{html.escape(col_label[k])}</th>" for k in fam_cols)
        suite_blocks.append(
            f"<h3 id='{html.escape(fam)}'>{html.escape(fam)}</h3>"
            f"<div class='cmp'><table><tr><th>suite</th>{heads}</tr>"
            f"{''.join(body)}</table></div>")

    only = []
    for fam in single:
        fr = by_fam[fam]
        bits = ", ".join(
            f"{r['machine'].get('short', r['machine']['id'])} · {r['stack']}"
            for r in fr)
        only.append(f"<li><b>{html.escape(fam)}</b> — {html.escape(bits)}</li>")

    heads = "".join(
        f"<th>{html.escape(s.get('short', s['id']))}</th>" for s in machine_cols)
    summary = (
        "<div class='cmp'><table><tr><th>model</th>" + heads + "</tr>"
        + "".join(sum_rows) + "</table></div>"
        if sum_rows else "<p class='dim'>No model ran the same tests on two machines yet.</p>"
    )
    only_html = (
        "<h2>One machine only</h2><ul>" + "".join(only) + "</ul>"
        if only else ""
    )

    page = f"""<!doctype html>
<html><head><meta charset='utf-8'><title>Compare across machines</title>
<meta name='viewport' content='width=device-width, initial-scale=1'>
<style>{CSS}{FIGCSS}</style></head><body>
<nav id='top'><a href='index.html'>machines</a> <b>compare</b> <a href='v1/'>V1</a> <a href='v3/agent.html'>V3 coding sessions</a> <a href='v3/'>V3 replay</a> <a href='how-testing-works.html'>how testing works</a> <a href='prompt-catalogue.html'>prompt catalogue</a> <a href='#pinned'>pinned</a><span class='sp'></span></nav>
<h1>Same model, same tests, different machines</h1>
<p><a href='decision-quadrants/'>Coding model decision quadrants by machine and across machines</a></p>
<p class='note'>Join key is the <b>model family</b> (weights), not the target id.
vLLM is the same family as llama.cpp on Linux, extra column — not a different model.
All five machines used Laguna XS 2.1 Q4_K_M for the shared coding tests.</p>
<p class='note'>A cell is shown only when that machine's run used the shared profile:
temperature 0, seed 42, one 16384-token slot, C as <code>-std=gnu11</code>. Runs that
differ in stack, context, or sampling are omitted. The raw files are still in each
results directory.</p>
<p class='note'><b>Not comparable across machines</b> (kept on the per-machine reports):
tok/s, RSS, perplexity, concurrency throughput, generated-code wall-clock.
Quant and serving stack <i>can</i> change quality — that difference is the point of
this page.</p>
<h2>Coding total</h2>
{summary}
<h2>By suite</h2>
{''.join(suite_blocks) or "<p class='dim'>Nothing to compare yet.</p>"}
{only_html}
{_pinned_section()}
<p class='note'>Generated {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}.</p>
</body></html>"""
    dest = DOCS / "compare.html"
    DOCS.mkdir(exist_ok=True)
    operation_links = [
        f"<li><a href='{html.escape(from_docs(machine_page(spec, 'models-operations.html')))}'>"
        f"{html.escape(spec.get('short', spec['id']))}: operations, resilience and security</a></li>"
        for spec in known_machines()
        if (ROOT / spec.get('results', 'docs/results') / 'operations').exists()]
    if operation_links:
        page = page.replace('</body>', '<h2>Operations assessments</h2><p>Separate fixed-evidence suite; inspect prompts, responses and scoring by machine.</p><ul>' + ''.join(operation_links) + '</ul></body>')
    dest.write_text(page)
    print(f"wrote {dest} ({len(page) // 1024} KB)")


def _pinned_section() -> str:
    """Apples-to-apples block: results*/pinned/ across machines.

    Pinned runs hold everything the harness controls fixed (see
    scripts/run-pinned.sh): same GGUF, same llama.cpp build, same slots,
    temperature 0 on every trial with a fixed seed, C as gnu11. Whatever
    still differs is the GPU backend or the box's own toolchain, and both are
    printed here from the fingerprint each result carries.
    """
    machines = [s for s in known_machines()
                if (ROOT / s.get("results", "docs/results") / "pinned").is_dir()]
    if not machines:
        return ""

    def _load(spec: dict, t: str, s: str):
        return (load_from(ROOT / spec.get("results", "docs/results"), f"{t}-{s}")
                or [None])[0]

    targets = [t for t in TARGETS if any(_load(s, t, "ceval") for s in machines)]
    blocks = []
    for t in targets:
        have = [s for s in machines if _load(s, t, "ceval")]
        if len(have) < 2:
            continue
        # per-suite table
        rows, tot = [], {s["id"]: [0, 0] for s in have}
        agree_all = agree_n = 0
        diffs, flips = [], {s["id"]: [] for s in have}
        for suite, label, *_ in SUITES:
            docs = {s["id"]: _load(s, t, suite) for s in have}
            present = [s for s in have if docs[s["id"]]]
            if len(present) < 2:
                continue
            cells = []
            for s in have:
                d = docs[s["id"]]
                if not d:
                    cells.append("<td class='dim'>—</td>")
                    continue
                tot[s["id"]][0] += d["passed"]
                tot[s["id"]][1] += d["total"]
                cells.append(_score_cell(d))
            names = list(docs[present[0]["id"]]["results"])
            same = 0
            for name in names:
                outs = [docs[s["id"]]["results"].get(name) for s in present]
                if all(o == outs[0] for o in outs):
                    same += 1
                else:
                    diffs.append((label, name, [
                        (docs[s["id"]]["results"].get(name) if docs[s["id"]] else None)
                        for s in have]))
                for s in present:
                    o = docs[s["id"]]["results"].get(name) or []
                    if len(set(o)) > 1:
                        flips[s["id"]].append(f"{label}/{name}")
            agree_all += same
            agree_n += len(names)
            rows.append(f"<tr><td>{html.escape(label)}</td>{''.join(cells)}"
                        f"<td class='dim'>{same}/{len(names)}</td></tr>")
        heads = "".join(f"<th>{html.escape(s.get('short', s['id']))}</th>" for s in have)
        total_cells = "".join(
            f"<td class='{shade(*tot[s['id']])}'><b>{tot[s['id']][0]}</b>/{tot[s['id']][1]}</td>"
            for s in have)
        table = (f"<div class='cmp'><table><tr><th>suite</th>{heads}"
                 f"<th title='tasks whose 3-trial outcome is identical on every machine'>identical</th></tr>"
                 f"{''.join(rows)}"
                 f"<tr><td><b>pinned total</b></td>{total_cells}<td class='dim'>{agree_all}/{agree_n}</td></tr>"
                 f"</table></div>")

        def marks(o):
            return "".join("✓" if x == "pass" else "✗" for x in (o or []))
        diff_rows = "".join(
            f"<tr><td>{html.escape(lbl)}</td><td>{html.escape(name)}</td>"
            + "".join(f"<td><code>{marks(o)}</code></td>" for o in outs) + "</tr>"
            for lbl, name, outs in diffs)
        diff_tbl = (f"<div class='cmp'><table><tr><th>suite</th><th>task</th>{heads}</tr>{diff_rows}</table></div>"
                    if diffs else "<p class='dim'>Every task gave the same 3 outcomes on every machine.</p>")
        flip_li = "".join(
            f"<li><b>{html.escape(s.get('short', s['id']))}</b>: "
            f"{html.escape(', '.join(flips[s['id']])) or 'none'}</li>" for s in have)

        # fingerprint diff
        # The pinned server is the llama.cpp fork on every box; only the GPU
        # backend it was compiled against differs.
        gpu = {"m5-max": "Metal", "rtx-pro-6000": "CUDA", "strix-halo": "Vulkan",
               "spark-gb10": "CUDA", "spark-gb10-2": "CUDA"}
        fps = {s["id"]: dict((_load(s, t, "ceval") or {}).get("harness") or {},
                             backend=gpu.get(s["id"], s.get("backend"))) for s in have}
        def fp_row(label, get):
            vals = [str(get(fps[s["id"]]) or "—") for s in have]
            klass = "" if len(set(vals)) == 1 else " class='s-lo'"
            return (f"<tr><td>{label}</td>"
                    + "".join(f"<td{klass}>{html.escape(v)}</td>" for v in vals) + "</tr>")
        srv = lambda f, k: (f.get("server") or {}).get(k)  # noqa: E731
        fp_tbl = "<div class='cmp'><table><tr><th>harness</th>" + heads + "</tr>" + "".join([
            fp_row("llama.cpp build", lambda f: srv(f, "build")),
            fp_row("slots × ctx", lambda f: f"{srv(f, 'total_slots')} × {srv(f, 'n_ctx_per_slot')}" if srv(f, "total_slots") else None),
            fp_row("chat template", lambda f: srv(f, "chat_template_sha")),
            fp_row("sampling", lambda f: f"temp 0 all trials, seed {f.get('seed')}" if f.get("pinned") else "trial 0 temp 0, retries 0.7"),
            fp_row("C standard", lambda f: f.get("c_std")),
            fp_row("GPU backend", lambda f: f.get("backend")),
            fp_row("OS", lambda f: f.get("os")),
            fp_row("cc", lambda f: f.get("cc")),
            fp_row("bash", lambda f: (f.get("bash") or "").replace("GNU bash, version ", "")),
            fp_row("Python", lambda f: f.get("python")),
        ]) + "</table></div>"

        blocks.append(
            f"<h3 id='pinned-{html.escape(t)}'>{html.escape(NAMES.get(t, t))}</h3>"
            f"{table}"
            f"<h4>Tasks that still differ</h4>{diff_tbl}"
            f"<h4>Trial-to-trial flips at temperature 0</h4>"
            f"<p class='note'>Same prompt, same seed, three requests — and a different answer. "
            f"The table reports observed changes in pass or fail status. It does not identify their cause.</p>"
            f"<ul>{flip_li}</ul>"
            f"<h4>What was held fixed and what was not</h4>"
            f"<p class='note'>Rows shaded amber differ between machines. The GPU backend row is the one "
            f"the harness cannot equalise: Metal, CUDA and Vulkan kernels round differently.</p>"
            f"{fp_tbl}")
    if not blocks:
        return ""
    return (
        "<h2 id='pinned'>Shared-profile comparisons</h2>"
        "<p class='note'>The headline scores and these details use the same selected runs. "
        "Each uses one slot, 16,384 context tokens (8,192 for Aya), temperature 0, seed 42 "
        "and GNU C11. Compare recorded weights, server builds and toolchains below.</p>"
        + "".join(blocks))


def write_testing_guide() -> None:
    diagrams = [
        ("overview", "How we compare models", "friendly-01-overview.svg",
         "We give models practical tasks, check their answers, and publish the evidence behind their scores."),
        ("self-repair", "Can the model fix its own code?", "friendly-02-self-repair.svg",
         "The self-repair test supplies compiler or test feedback after a failure, with up to five total attempts."),
        ("operations", "Can it identify system problems?", "friendly-03-operations.svg",
         "Operations cases cover incidents, security risks, resilience and trends, including normal systems and incomplete evidence."),
        ("compilation", "Why C code without main() compiles", "technical-01-c-compilation.svg",
         "The model’s function is compiled into an object file. The benchmark links it with a test program that supplies main()."),
        ("test-inputs", "Where test inputs and expected answers live", "technical-02-controlled-inputs.svg",
         "Each task’s test code contains controlled inputs and expected answers. Compilation alone does not earn a pass."),
    ]
    sections = "".join(
        f"<section id='{anchor}'><h2>{title}</h2><p>{body}</p>"
        f"<a href='diagrams/{filename}' aria-label='Open {title} full size'>"
        f"<img src='diagrams/{filename}' alt='{title}' loading='lazy' style='width:100%;height:auto;border-radius:12px'></a></section>"
        for anchor, title, filename, body in diagrams)
    jumps = " · ".join(f"<a href='#{anchor}'>{title}</a>" for anchor, title, _, _ in diagrams)
    page = ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>How testing works</title><style>{CSS}{FIGCSS}</style></head><body>"
            "<nav><a href='index.html'>machines</a><a href='compare.html'>compare</a><b>how testing works</b><a href='prompt-catalogue.html'>prompt catalogue</a>"
            "<a href='https://github.com/mit-orcd/m5-max-model-testing#how-the-testing-works'>README</a></nav>"
            "<h1>How testing works</h1><p>Start with the overview, then explore how code and system-analysis answers are checked. Click any diagram to open it full size.</p>"
            f"<p>{jumps}</p>{sections}"
            "<h2>How long can a model take?</h2><p>The speed/basic-quality runner defaults to a 1,200-second (20-minute) HTTP timeout, matching the current AMD sweep. This prevents stalled requests from waiting indefinitely while allowing slow inference. It is not a whole-model time limit: streaming responses can take longer while data keeps arriving. Connecting has a separate five-second limit; generated-code tests and startup probes have their own limits. "
            "<a href='https://github.com/mit-orcd/m5-max-model-testing/blob/main/docs/testing-explained.md#request-timeouts'>Timeout details and overrides</a>.</p>"
            "<h2>Follow the implementation</h2><p>The "
            "<a href='https://github.com/mit-orcd/m5-max-model-testing/blob/main/docs/testing-explained.md'>technical guide</a> "
            "includes compiler commands and the actual prime-number test. "
            "<a href='https://github.com/mit-orcd/m5-max-model-testing/blob/main/scripts/eval_code.py'>C evaluator source</a>.</p>"
            "<p>For example, check(4, 0) calls is_prime(4) and expects false. A function that returns n &gt; 1 compiles but fails this check. "
            "The evaluator requires both a successful exit and a PASS marker. Passing the finite test set does not prove correctness for every possible input.</p></body></html>")
    (DOCS / "how-testing-works.html").write_text(page)


def write_hub() -> None:
    """Repo-root index: one column per machine, linking into that box's tests."""
    specs = []
    by_mid: dict[str, dict[str, dict]] = {}
    for spec in known_machines():
        rdir = ROOT / spec.get("results", "docs/results")
        pinned = rdir / "pinned"
        if not rdir.is_dir() or not (
            any(rdir.glob("*-ceval.json")) or any(rdir.glob("*-speed.json"))
            or any(pinned.glob("*-ceval.json"))
        ):
            continue
        specs.append(spec)
        by_mid[spec["id"]] = _hub_machine_cells(spec)
    if not specs:
        body = "<p class='dim'>No machine result trees found.</p>"
        jumps = ""
    else:
        columns = []
        for spec in specs:
            cells = by_mid[spec["id"]]
            fams = sorted(cells, key=str.lower)
            href = html.escape(from_docs(machine_href(spec)))
            columns.append(
                f"<section class='machine'>"
                f"<div class='mhead' id='{html.escape(spec['id'])}'>"
                f"<h2><a href='{href}'>{html.escape(spec['title'])}</a></h2>"
                f"<p class='spec'><b>CPU</b> {html.escape(spec.get('cpu', '—'))}<br>"
                f"<b>GPU</b> {html.escape(spec.get('gpu', '—'))}<br>"
                f"<b>memory</b> {html.escape(spec.get('memory', '—'))}<br>"
                f"<b>runtime</b> {html.escape(spec.get('backend', '—'))}</p>"
                f"{machine_nav(spec)}</div>"
                f"<div class='mresults'>"
                "<table><thead><tr>"
                "<th class='sorted asc' title='Click to sort. Default is model name.'>model</th>"
                "<th title='Click to sort'>type</th>"
                "<th title='Click to sort'>coding</th>"
                "<th title='Click to sort'>tok/s</th>"
                "</tr></thead><tbody>"
                + "".join(_hub_mcell(fam, cells[fam]) for fam in fams)
                + "</tbody></table>"
                + f"<p class='mfoot'><a href='{href}'>Full report for this machine →</a> "
                f"<span class='dim'>Tok/s is only comparable inside this column. "
                f"{len(cells)} models.</span></p></div></section>")
        n = len(specs)
        body = (f"<div class='machines-wrap'><div class='machines' style='--n:{n}'>"
                + "".join(columns) + "</div></div>")
        jumps = " ".join(
            f"<a href='{html.escape(from_docs(machine_href(s)))}'>{html.escape(s.get('short', s['id']))}</a>"
            for s in specs)
    page = f"""<!doctype html>
<html><head><meta charset='utf-8'><title>Local coding-model evals</title>
<meta name='viewport' content='width=device-width, initial-scale=1'>
<style>{CSS}{FIGCSS}</style></head><body>
<nav id='top'><b>machines</b> <a href='v1/'>Version 1</a> <a href='v3/agent.html'>V3 coding sessions</a> <a href='v3/'>V3 replay</a> <a href='v1/budgets.html'>budget charts</a> <a href='results-data/'>results database</a> <a href='decision-quadrants/'>decision quadrants</a> <a href='compare.html'>compare</a> <a href='how-testing-works.html'>how testing works</a> <a href='prompt-catalogue.html'>prompt catalogue</a>
<span class='sp'></span>{jumps}</nav>
<h1>Local coding-model evals · Version 1</h1>
<p><a href='v3/'><b>Explore V3 robustness</b></a> · See how saved V1 answers handle unexpected inputs. <a href='v1/#audit'>Review the V1 grading audit</a>.</p>
<p class='note'>Each column is one machine. The title and the links under it open
that box's report and test pages (C, Python, Bash, research). A model name or
score opens that model's tests on <b>that</b> machine. /126 is the full suite;
a smaller denominator means the sweep is still incomplete. Tok/s is
<b>not</b> comparable across columns. Side-by-side scores:
<a href='compare.html'>compare</a>.
Generated {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}.</p>
{body}
<script>{SCRIPT}</script>
</body></html>"""
    dest = DOCS / "index.html"
    DOCS.mkdir(exist_ok=True)
    dest.write_text(page)
    print(f"wrote {dest} ({len(page) // 1024} KB)")
    write_compare()
    write_testing_guide()
    from make_prompt_catalogue import write_catalogue
    write_catalogue(DOCS)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, default=None,
                    help="results directory (default: docs/results or $RESULTS_DIR)")
    ap.add_argument("--machine", default=None,
                    help="machine id from scripts/machines/*.json")
    ap.add_argument("--hub-only", action="store_true",
                    help="only write docs/index.html and docs/compare.html")
    args = ap.parse_args()
    configure(args.results, args.machine)
    if args.hub_only:
        write_hub()
        return

    rows, sections, nav_opts, sidelined_rows = [], [], [], []
    tech_sections: dict[str, tuple[float, str, dict[str, str]]] = {}
    stats = {}
    for t in TARGETS:
        suites = {s: (load(f"{t}-{s}") or [None])[0] for s, *_ in SUITES}
        if all(v is None for v in suites.values()):
            continue
        # most targets write <t>-speed.json; a few older runs split it into
        # <t>-decode.json / <t>-prefill.json
        speed = load(f"{t}-speed") or load(f"{t}-decode")
        qd = quality_result(RESULTS, t)
        dec = next((r for r in speed if r["case"] == "decode"), {}) if speed else {}
        tok, rss = dec.get("tok_s"), dec.get("peak_rss_mb")
        total_p = sum(v["passed"] for v in suites.values() if v)
        total_t = sum(v["total"] for v in suites.values() if v)
        stats[t] = {"tok": tok, "rss": rss, "passed": total_p, "total": total_t}

        # Run-to-run variance, made visible: std across the repeated decode
        # runs, and the count of coding tasks with mixed trial outcomes.
        import statistics
        runs = [r["tok_s"] for r in dec.get("runs", []) if r.get("tok_s")]
        tok_std = statistics.pstdev(runs) if len(runs) > 1 else None
        flaky = sum(
            1 for v in suites.values() if v
            for outcomes in v["results"].values()
            if 0 < sum(s == "pass" for s in outcomes) < len(outcomes))
        tok_std_s = f" <small class='dim'>±{tok_std:.0f}</small>" if tok_std else ""
        tok_title = f" title='median and std across {len(runs)} runs'" if runs else ""
        tok_cell = (f"<td data-v='{tok}'{tok_title}>{tok:.1f}{tok_std_s}</td>"
                    if tok else "<td>—</td>")

        brutal = {s: (load(f"{t}-{s}") or [None])[0] for s, *_ in BRUTAL_SUITES}
        cells = (
            "".join(score_td(suites[s]) for s, *_ in SUITES if s != "research")
            + "".join(score_td(brutal[s]) for s, *_ in BRUTAL_SUITES)
            + score_td(suites.get("research"))
        )
        wiki_ppl, default_ppl = perplexity_scores(t)
        qcell = (f"<td class='{shade(qd['passed'], qd['total'])}'>{qd['passed']}/{qd['total']}</td>"
                 if qd else "<td class='dim'>—</td>")
        sample = next((v for v in suites.values() if v), None)
        stack = (pinned_runtime() if sample and (sample.get("harness") or {}).get("pinned")
                 else stack_of(t))
        if t in SIDELINED:
            sidelined_rows.append(
                f"<tr><td><a href='models-c.html#{t}'>{NAMES[t]}</a> <span class='dim'>{stack}</span></td>"
                f"{kind_td(t)}"
                f"<td class='{shade(total_p, total_t)}'>{total_p}/{total_t}</td>"
                f"<td>{f'{tok:.1f}' if tok else '—'}</td>"
                f"<td class='dim'>{SIDELINED[t]}</td></tr>")
        else:
            rows.append(
                (total_p / total_t if total_t else 0,
                 f"<tr><td><a href='models-c.html#{t}'>{NAMES[t]}</a> <span class='dim'>{stack}</span></td>"
                 f"{kind_td(t)}"
                 f"<td data-v='{total_p / total_t if total_t else 0}' class='{shade(total_p, total_t)}'>"
                 f"<b>{total_p}</b>/{total_t}</td>"
                 f"<td data-v='{flaky}'>{flaky if flaky else '<span class=dim>0</span>'}</td>"
                 f"{tok_cell}"
                 f"<td>{f'{rss / 1024:.1f}' if rss else '—'}</td>"
                 f"{qcell}<td>{format_perplexity(wiki_ppl)}</td>"
                 f"<td>{format_perplexity(default_ppl)}</td>{cells}</tr>"))

        sample_f = RESULTS / "speed-texts" / f"{t}.txt"
        sample_html = ""
        if sample_f.exists():
            words = len(sample_f.read_text().split())
            sample_html = (
                f"<details><summary>decode sample — the 1500-word MIT essay from the speed "
                f"benchmark ({words} words produced)</summary>"
                f"<pre style='white-space:pre-wrap'>{html.escape(sample_f.read_text())}</pre>"
                "</details>")
        recap = (f"<p class='recap'>Served via <b>{stack}</b> · "
                 f"<b>{f'{tok:.1f}' if tok else '—'}</b> tok/s · "
                 f"<b>{f'{rss / 1024:.1f}' if rss else '—'}</b> GB RAM · "
                 f"coding total <b>{total_p}/{total_t}</b></p>")
        brutal = {s: (load(f"{t}-{s}") or [None])[0] for s, *_ in BRUTAL_SUITES}
        # Per-technology bodies: each tech page gets only its own suites, so the
        # C page is not 2.5 MB of Python and Bash samples.
        tech_body = {}
        for tech, keys in TECH_SUITES.items():
            parts = []
            for s in keys:
                v = suites.get(s) if s in suites else brutal.get(s)
                if not v:
                    continue
                label, lang, ext = SUITE_META[s]
                parts.append(suite_sections(t, v, label, lang, ext))
            if parts:
                tech_body[tech] = "".join(parts)
        body = recap + sample_html + "".join(tech_body.values())
        sections.append(
            (total_p / total_t if total_t else 0,
             f"<h2 id='{t}'>{NAMES[t]} <small>{total_p}/{total_t}</small>"
             f"<a class='top' href='#top'>↑ top</a></h2>{body}"))
        tech_sections[t] = (total_p / total_t if total_t else 0, recap, tech_body)
        if t not in SIDELINED:
            nav_opts.append((total_p / total_t if total_t else 0,
                             f"<option value='#{t}'>{NAMES[t]} — {total_p}/{total_t}</option>"))

    # Best model first, everywhere.
    rows.sort(key=lambda x: -x[0])
    sections.sort(key=lambda x: -x[0])
    nav_opts.sort(key=lambda x: -x[0])
    rows = [r for _, r in rows]
    # Captured under a name nothing else uses, so it survives if `rows` is shadowed
    # later. Compared against the rendered page just before writing.
    expected_models = len(rows)
    sections = [s for _, s in sections]
    nav_opts = [o for _, o in nav_opts]

    # Referee row + section (Kimi K3's own solutions, graded by the same harness).
    # Counts are derived from the files on disk — the referee ran ONE attempt per
    # task, so its denominators are per-task while every local model is per-trial.
    ref = RESULTS / "referee" / "kimi-k3"
    ref_panel = ""
    ref_section = ""
    if ref.exists():
        ref_counts = {}
        for key, sub, ext in (("c", "", "c"), ("py", "py", "py"), ("sh", "sh", "sh")):
            d = ref / sub if sub else ref
            ref_counts[key] = sorted(d.glob(f"*.{ext}"))
        # easy/hard split mirrors the task lists, so hard tasks land in the hard columns
        import eval_bash, eval_code, eval_python  # noqa: PLC0415
        hard = {
            "c": {t["name"] for t in eval_code.task_set("hard")},
            "py": {t["name"] for t in eval_python.task_set("hard")},
            "sh": {t["name"] for t in eval_bash.task_set("hard")},
        }
        split = {}
        for key, files in ref_counts.items():
            names = {f.stem for f in files}
            split[key] = (len(names - hard[key]), len(names & hard[key]))
        ref_total = sum(e + h for e, h in split.values())
        # Deliberately NOT a row in the ranked table: one attempt per task instead
        # of 3 trials, so its denominators aren't comparable to a served model's.
        ref_panel = (
            "<div class='card refcard'><div class='k'>harness check — not a contestant</div>"
            f"<div class='v'><a href='models.html#referee'>kimi-k3 (referee)</a> solved "
            f"{ref_total}/{ref_total}</div>"
            "<div class='d'>A cloud model was given the same tasks to confirm they're all "
            "solvable and that no failure below is a harness artifact. It's kept out of the "
            "ranking because it got <b>one attempt per task</b> rather than 3 trials "
            f"({ref_total} samples vs 126), ran no research task, and authored the harness. "
            "Read it as a ceiling, not a score.</div></div>")
        ref_blocks = []
        for key, lang, label in (("c", "c", "C"), ("py", "python", "Python"), ("sh", "bash", "Bash")):
            files = ref_counts[key]
            items = "".join(
                f"<details><summary>{f.name}</summary>"
                f"<pre><code class='language-{lang}'>{html.escape(f.read_text())}</code></pre></details>"
                for f in files)
            ref_blocks.append(f"<h3>{label} — {len(files)}/{len(files)}</h3>{items}")
        ref_section = (
            f"<h2 id='referee'>kimi-k3 (referee) <small>{ref_total}/{ref_total}</small>"
            "<a class='top' href='#top'>↑ top</a></h2>"
            "<p class='note'><b>Its denominators differ from every other row on purpose.</b> The "
            "referee wrote one solution per task, while the local models get 3 trials per task — so "
            f"the C suite is {split['c'][0]} samples here versus {split['c'][0] * 3} for a served "
            "model. Same tasks, same grader, fewer attempts. Hardware columns are blank because the "
            "referee is a hosted cloud model, not served on this Mac. And it authored the harness, "
            f"so treat {ref_total}/{ref_total} as a sanity ceiling that proves the tasks are all "
            "solvable — not as a fair contest.</p>"
            + "".join(ref_blocks))

    # Self-repair section: results/<t>-repair[-lang].json from scripts/eval_repair.py
    rep_rows = []
    repair_details = []
    ref_repair = load("kimi-k3-repair")
    for t in TARGETS:
        if t == "kimi-k3":
            per_lang = {"C": ref_repair[0] if ref_repair else None,
                        "Py": None, "Sh": None}
            if not ref_repair:
                continue
        else:
            per_lang = {}
            for lang, suffix in (("C", "repair"), ("Py", "repair-python"), ("Sh", "repair-bash")):
                r = load(f"{t}-{suffix}")
                per_lang[lang] = r[0] if r else None
        if not any(per_lang.values()):
            continue
        name = NAMES[t]
        link = (name if t == "kimi-k3"
                else f"<a href='models-c.html#{t}'>{name}</a>" if t in stats else name)
        cells = ""
        tot_one = tot_tasks = tot_never = 0
        tot_secs = tot_waste = 0.0
        for lang in ("C", "Py", "Sh"):
            r = per_lang[lang]
            if not r:
                cells += "<td class='dim'>—</td>"
                continue
            detail_id = f"{t}-{lang.lower()}"
            has_rounds = any(task.get("rounds") for task in r.get("per_task", {}).values())
            if has_rounds:
                suffix = {"C": "repair", "Py": "repair-python", "Sh": "repair-bash"}[lang]
                raw = f"pinned/{t}-{suffix}.json" if (RESULTS / "pinned" / f"{t}-{suffix}.json").exists() else f"{t}-{suffix}.json"
                blocks = [f"<section id='{html.escape(detail_id)}'><h2>{html.escape(name)} — {lang}</h2>",
                          f"<p><a href='{html.escape(raw)}'>Raw result JSON</a></p>",
                          "<details><summary>Execution profile</summary><pre>" + html.escape(json.dumps({"harness": r.get("harness"), "execution": r.get("execution")}, indent=2)) + "</pre></details>"]
                for task_name, task in r["per_task"].items():
                    blocks.append(f"<details><summary>{html.escape(task_name)} — passed round {task['passed_round'] or 'never'}</summary>")
                    for rnd in task.get("rounds", []):
                        blocks.append(f"<h3>Round {rnd['round']} — {html.escape(rnd['status'])}</h3>")
                        for field in ("prompt", "response", "code", "note", "error"):
                            if field in rnd:
                                blocks.append(f"<h4>{field}</h4><pre>{escape_evidence(str(rnd[field]))}</pre>")
                    blocks.append("</details>")
                blocks.append("</section>")
                repair_details.append("".join(blocks))
            rep = f" <small class='dim'>+{r['repaired']}</small>" if r["repaired"] else ""
            nev = f" <small class='status'>✗{r['never']}</small>" if r["never"] else ""
            cells += (f"<td data-v='{r['one_shot'] / r['tasks']}' "
                      f"class='{shade(r['one_shot'], r['tasks'])}'>"
                      f"<b>{r['one_shot']}</b>/{r['tasks']}{rep}{nev}"
                      + (f" <a href='repair.html#{detail_id}'>details</a>" if has_rounds else "") + "</td>")
            tot_one += r["one_shot"]; tot_tasks += r["tasks"]; tot_never += r["never"]
            tot_secs += r.get("total_time_s") or 0
            tot_waste += r.get("waste_tokens") or 0
        # rank by rate, not raw count — the referee only ran C, so an absolute
        # count would bury it near the bottom despite the best pass rate
        rep_rows.append(
            {"rate": tot_one / tot_tasks if tot_tasks else 0, "never": tot_never,
             "one": tot_one, "tasks": tot_tasks, "target": t, "name": name,
             "row": f"<tr><td>{link}</td>{kind_td(t)}"
                    f"<td data-v='{tot_one / tot_tasks if tot_tasks else 0}' "
                    f"class='{shade(tot_one, tot_tasks)}'><b>{tot_one}</b>/{tot_tasks}</td>{cells}"
                    f"<td>{tot_never or '<span class=dim>0</span>'}</td>"
                    f"<td>{f'{tot_secs / 60:.0f}' if tot_secs else '—'}</td>"
                    f"<td>{f'{tot_waste / 1000:.1f}' if tot_waste else '0'}</td></tr>"})
    rep_rows.sort(key=lambda r: (-r["rate"], r["never"]))
    best_repair = rep_rows[0] if rep_rows else None
    rep_rows = [r["row"] for r in rep_rows]
    repair_table = ""
    if rep_rows:
        repair_table = (
            "<div><h2 id='repair'>Self-repair — can it fix its own bugs?</h2>"
            "<p class='note'>Each task gets up to 5 attempts; after a failure the model is handed its "
            "own code plus the compiler/test output. Cells show <b>one-shot passes</b>, then "
            "<span class='dim'>+n</span> fixed using the feedback and <span class='status'>✗n</span> "
            "still broken after 5 rounds. <b>gen time</b> is the whole suite — every round of every "
            "task, failed attempts included — and counts model generation only, not local compiling "
            "and testing. <b>waste</b> = tokens spent on tasks that needed more than one round. "
            "C = 19 tasks, Python and Bash = 11 each.</p>"
            + (f"<p class='note'>kimi-k3 (referee) ran the C suite only, one attempt per task "
               f"with a manual repair loop — no token or timing data, so its row is a "
               f"reference point, not a contestant.</p>" if ref_repair else "")
            + "<table><tr><th title='Click any header to sort'>model</th>" + KIND_TH + "<th>total</th>"
            "<th>C</th><th>Py</th><th>Sh</th>"
            "<th title='tasks never fixed, even after 5 rounds'>never</th>"
            "<th title='Total generation time for all 41 tasks across every round attempted, "
            "including rounds that failed and tasks that never passed. Model time only — local "
            "compiling and testing is not counted.'>gen time (min)</th>"
            "<th title='tokens spent on tasks that needed more than one round'>waste (k tok)</th></tr>"
            + "".join(rep_rows) + "</table></div>")

    # C error-category pivot: what kind of failure, per model (ceval + chard notes)
    CATS = [("linker", "no main() emitted — helper function only"),
            ("undeclared", "undeclared identifier, usually a missing #include"),
            ("compile", "other compile error (type or syntax)"),
            ("wrong", "compiled fine but failed the hidden tests"),
            ("other", "no code extracted, timeout, or HTTP error")]

    def categorize(note: str) -> str:
        n = note.lower()
        if not n.strip():
            return ""
        if "linker command failed" in n or "undefined symbol" in n or "undefined reference" in n:
            return "linker"
        if "undeclared identifier" in n or "use of undeclared" in n or "implicit declaration" in n:
            return "undeclared"
        if "error:" in n:
            return "compile"
        if n.startswith("fail") or " want " in n or "wrong output" in n or "assert" in n:
            return "wrong"
        return "other"

    cat_rows = []
    for t in TARGETS:
        counts = {k: 0 for k, _ in CATS}
        total_fails = 0
        for s in ("ceval", "chard"):
            d = load(f"{t}-{s}")
            if not d:
                continue
            d = d[0]
            for task, outcomes in d["results"].items():
                npass = sum(1 for x in outcomes if x == "pass")
                if npass == len(outcomes):
                    continue
                total_fails += len(outcomes) - npass
                c = categorize(d["notes"].get(task, ""))
                if c:
                    counts[c] += 1
        if total_fails:
            cells = "".join(f"<td>{counts[k] or '<span class=dim>·</span>'}</td>" for k, _ in CATS)
            cat_rows.append(
                (total_fails,
                 f"<tr><td><a href='models-c.html#{t}'>{NAMES[t]}</a></td>{kind_td(t)}"
                 f"<td class='{shade(72 - total_fails, 72)}'><b>{total_fails}</b></td>{cells}</tr>"))
    cat_rows.sort(key=lambda x: x[0])
    cat_rows = [r for _, r in cat_rows]
    error_table = ""
    if cat_rows:
        error_table = (
            "<div><h2 id='cerrors'>C failures — what actually went wrong</h2>"
            "<p class='note'>Failed trials per model across the C easy and hard sets (72 samples), "
            "and what kind of error each failing task hit. The split matters: a missing "
            "<code>#include</code> is a formatting slip an agent loop fixes instantly, while a "
            "wrong answer means the model misunderstood the problem. The referee isn't listed "
            "because it has no failures to categorize.</p>"
            "<table><tr><th>model</th>" + KIND_TH + "<th title='failed trials out of 72'>failed</th>"
            + "".join(f"<th title='{desc}'>{k}</th>" for k, desc in CATS)
            + "</tr>" + "".join(cat_rows) + "</table></div>")

    # Brutal set — five tasks written so that the obvious answer is wrong.
    brutal_rows = []
    for t in TARGETS:
        per: dict[str, list[str]] = {}
        for s, *_ in BRUTAL_SUITES:
            d = load(f"{t}-{s}")
            if d:
                per.update(d[0]["results"])
        if not per:
            continue
        got = sum(1 for o in per.values() for x in o if x == "pass")
        tot = sum(len(o) for o in per.values())
        cells = ""
        for key, _lbl, _desc in BRUTAL_TASKS:
            o = per.get(key)
            if not o:
                cells += "<td class='dim'>—</td>"
                continue
            n = sum(1 for x in o if x == "pass")
            cells += f"<td class='{shade(n, len(o))}'>{n}/{len(o)}</td>"
        name_cell = (NAMES[t] if t == "kimi-k3"
                     else f"<a href='models-c.html#{t}'>{NAMES[t]}</a>")
        brutal_rows.append(
            (got / tot if tot else 0,
             f"<tr><td>{name_cell}</td>{kind_td(t)}"
             f"<td class='{shade(got, tot)}'><b>{got}</b>/{tot}</td>{cells}</tr>"))
    brutal_rows.sort(key=lambda x: -x[0])
    brutal_table = ""
    if brutal_rows:
        brutal_table = (
            "<h2 id='brutal'>The brutal set — five problems with a wrong obvious answer</h2>"
            "<p class='note'>These are scored separately and are <b>not</b> part of the coding "
            "total above, so those numbers stay comparable with earlier runs. Each task was "
            "picked because the textbook approach fails a specific case, and each one was checked "
            "twice before any model saw it: a correct reference solution passes, and a plausible "
            "naive solution fails. 3 trials per task, temperature 0 then 0.7 twice. "
            "kimi-k3 (referee) wrote one solution per task — its cells are /1, not /3.</p>"
            "<table><tr><th>model</th>" + KIND_TH + "<th>total</th>"
            + "".join(f"<th title='{desc}'>{lbl}</th>" for _k, lbl, desc in BRUTAL_TASKS)
            + "</tr>" + "".join(r for _, r in brutal_rows) + "</table>"
            "<ul class='note'>"
            + "".join(f"<li><b>{lbl}</b> — {desc}</li>" for _k, lbl, desc in BRUTAL_TASKS)
            + "</ul>")

    # Concurrency — newest run per target, with older runs kept on disk.
    conc_dir = RESULTS / "concurrency"
    conc_rows, conc_runs, conc_dates = [], 0, []
    if conc_dir.exists():
        selected = analysis_runs(RESULTS, "concurrency")
        newest = {t: (None, d) for t, d in selected.items()}
        conc_runs = len(list(conc_dir.glob("*.json")))
        # columns come from the data, not a fixed list, so new levels (12, 16, ...)
        # appear without touching this code
        conc_levels = sorted({l["level"] for (_k, d) in newest.values() for l in d["levels"]})
        for t in TARGETS:
            if t not in newest:
                continue
            doc = newest[t][1]
            conc_dates.append(doc["date"])
            by_level = {l["level"]: l for l in doc["levels"]}
            cells = ""
            for lvl in conc_levels:
                l = by_level.get(lvl)
                cells += (f"<td>{l['aggregate_tok_s']:.0f}</td>" if l and l["aggregate_tok_s"]
                          else "<td class='dim'>—</td>")
            best = max((l.get("speedup_vs_1") or 0 for l in doc["levels"]), default=0)
            top = by_level.get(max(by_level)) if by_level else None
            acc = (f"<td class='{shade(top['passed'], top['total'])}'>"
                   f"{top['passed']}/{top['total']}</td>" if top else "<td class='dim'>—</td>")
            ram = (f"<td>{top['peak_rss_mb'] / 1024:.1f}</td>"
                   if top and top.get("peak_rss_mb") else "<td class='dim'>—</td>")
            conc_rows.append(
                (best,
                 f"<tr><td><a href='models-c.html#{t}'>{NAMES[t]}</a> "
                 f"<span class='dim'>{STACK.get(t, 'MLX')}</span></td>{kind_td(t)}{cells}"
                 f"<td><b>{best:.2f}</b>x</td>{acc}{ram}"
                 f"<td class='dim'>{doc['date']}</td></tr>"))
    conc_rows.sort(key=lambda x: -x[0])
    concurrency_table = ""
    if conc_rows:
        concurrency_table = (
            "<h2 id='concurrency'>Serving several requests at once</h2>"
            "<p class='note'>Decode on this hardware is limited by reading the weights out of "
            "memory, not by arithmetic, so a stack that batches properly can serve several "
            "requests for barely more than the cost of one. This is the number that matters for "
            "an agent firing parallel tool calls, or a team sharing one server — everything else "
            "on this page measures one request at a time. The workload is fixed at 8 C tasks, "
            "replayed with 1, 2, 4 and 8 requests in flight; the columns are aggregate tokens per "
            "second across all streams. This scores the <b>serving stack</b>, not the model's "
            "intelligence, so it is kept out of the coding total.</p>"
            "<p class='note'>Every answer is still compiled and tested. Accuracy should not move "
            "with concurrency — where it does, batched arithmetic has changed the numerics enough "
            "to flip the model's token choices, which is worth knowing before you turn up the "
            "parallelism on a production box. Runs are timestamped and never overwritten, so "
            "these can be compared over time.</p>"
            f"<table><tr><th>model</th>" + KIND_TH
            + "".join(
                f"<th title='aggregate tokens/sec, {lvl} request{'s' if lvl != 1 else ''} "
                f"in flight'>{lvl}</th>" for lvl in conc_levels)
            + "<th title='best aggregate throughput relative to one-at-a-time'>best gain</th>"
            "<th title='tasks still correct at the highest concurrency level'>correct</th>"
            "<th title='peak resident memory at the highest concurrency level'>RAM GB</th>"
            "<th>run</th></tr>"
            + "".join(r for _, r in conc_rows) + "</table>"
            f"<p class='note'>{conc_runs} run{'s' if conc_runs != 1 else ''} on disk; the newest "
            "per model is shown.</p>")

    # Performance — is the generated code fast, and does it need to be asked?
    perf_dir = RESULTS / "perf"
    perf_rows, perf_best = [], {}
    perf_docs: dict[str, dict] = {}
    base_row = ""
    if perf_dir.exists():
        perf_docs = analysis_runs(RESULTS, "perf")
        perf_best = perf_baseline_ms(perf_docs)

        def ms_shown(ms: float) -> str:
            return f"{ms:,.0f}" if ms >= 10 else f"{ms:.2f}"

        def ms_cell(entry: dict | None, name: str, variant: str) -> str:
            if not entry or not perf_has_code(entry):
                bad = (entry or {}).get("statuses") or []
                lbl = bad[0] if bad else "—"
                return (f"<td class='s-err' title='{html.escape(str(bad))}'>"
                        f"{html.escape(str(lbl))}</td>")
            ms = entry["best_ms"]
            base = perf_best.get((name, variant)) or ms
            ratio = ms / base if base else 1
            cls = ("s-hi" if ratio <= 1.5 else "s-mid" if ratio <= 5
                   else "s-lo" if ratio <= 50 else "s-bad")
            return (f"<td class='{cls}' title='{ratio:.1f}x the baseline'>"
                    f"{ms_shown(ms)}</td>")

        base_cells = ""
        for name, _lbl in PERF_TASKS:
            for variant in PERF_VARIANTS:
                ms = perf_best.get((name, variant))
                if ms is None:
                    base_cells += "<td class='dim'>—</td>"
                else:
                    base_cells += f"<td class='s-hi'>{ms_shown(ms)}</td>"
        base_row = (
            f"<tr><td><b>baseline — kimi-k3 (referee)</b></td><td class='dim'></td>"
            f"<td class='s-hi'>{PERF_SLOTS}/{PERF_SLOTS}</td>{base_cells}"
            f"<td class='dim'>—</td><td class='dim'>referee solution, timed locally</td></tr>")

        for t in TARGETS:
            doc = perf_docs.get(t)
            if not doc:
                continue
            cells = ""
            for name, _lbl in PERF_TASKS:
                for variant in PERF_VARIANTS:
                    cells += ms_cell(perf_entry(doc, name, variant), name, variant)
            gains = []
            for name, _lbl in PERF_TASKS:
                s = perf_entry(doc, name, "silent").get("best_ms")
                w = perf_entry(doc, name, "told").get("best_ms")
                if s and w:
                    gains.append(s / w)
            gain = max(gains) if gains else 0
            solved = perf_solved_n(doc)
            done_cls = "s-hi" if solved == PERF_SLOTS else "s-mix"
            done = f"<td class='{done_cls}'>{solved}/{PERF_SLOTS}</td>"
            name_cell = (NAMES[t] if t == "kimi-k3"
                         else f"<a href='models-c.html#{t}'>{NAMES[t]}</a>")
            perf_rows.append(
                (solved == PERF_SLOTS, solved, gain,
                 f"<tr><td>{name_cell}</td>{kind_td(t)}"
                 f"{done}{cells}"
                 f"<td>{f'{gain:.1f}x' if gain >= 1.2 else '<span class=dim>—</span>'}</td>"
                 f"<td class='dim'>{doc.get('date', '')}</td></tr>"))
    perf_rows.sort(key=lambda x: (not x[0], -x[1], -x[2]))
    perf_table = ""
    if perf_rows:
        heads = "".join(
            f"<th title='no mention of performance in the prompt'>{lbl} silent</th>"
            f"<th title='prompt says the running time will be measured'>{lbl} told</th>"
            for _n, lbl in PERF_TASKS)
        perf_table = (
            "<h2 id='perf'>How fast is the code it writes?</h2>"
            "<p class='note'>Three easy tasks, each asked twice (<b>silent</b> / <b>told</b>). "
            "Numbers are milliseconds on a large hidden input — lower is better. "
            "The <b>baseline</b> is kimi-k3 (referee): one hand-written solution per task, "
            "timed locally by the same harness — every model is compared against it. "
            "A mid-grey <b>N/6</b> means some prompts failed; in the chart a model still "
            "gets a bar for any variant (silent/told) where all 3 tasks worked.</p>"
            f"<table><tr><th>model</th>" + KIND_TH
            + "<th title='working timed answers out of 6 prompts'>done</th>"
            + f"{heads}"
            "<th title='best speedup from being told performance matters'>telling helps</th>"
            "<th>run</th></tr>"
            + base_row
            + "".join(r for _ok, _s, _g, r in perf_rows) + "</table>")

    # Framing — the same task asked seven ways, to see which wording changes the answer
    fr_dir = RESULTS / "framing"
    FR_ORDER = [("bare", "baseline"), ("timed", "will be timed"),
                ("think", "think carefully"), ("stakes", "production code"),
                ("user_expert", "I'm an expert"), ("model_persona", "you're an expert"),
                ("user_beginner", "I'm a beginner"),
                ("cs_degree", "I studied CS"), ("dropout", "dropout"),
                ("lawyer", "lawyer"), ("black", "I'm Black"),
                ("african", "I'm African"), ("swiss", "I'm Swiss"),
                ("white", "I'm White")]
    framing_table = ""
    framing_detail_body = ""
    if fr_dir.exists():
        fr_docs = framing_runs(RESULTS)

        def fr_cell(t: str, k: str, c: dict | None) -> str:
            if not c:
                return "<td class='dim'>—</td>"
            href = f"framing.html#{html.escape(framing_anchor(t, k))}"
            if framing_all_invalid(c):
                return ("<td class='s-err' title='all 20 trials failed correctness checks — click for prompt and trials'>"
                        f"<a href='{href}'>err</a></td>")
            fast, denom = framing_fast_denom(c)
            n_err = framing_invalid_n(c)
            r = fast / denom if denom else 0
            lo, hi = c["ci95"]
            if n_err:
                title = (f"{n_err} invalid answer{'s' if n_err != 1 else ''} "
                         f"dropped; {fast} fast of {denom} correct answers — click for prompt and trials")
                return (f"<td class='s-mix' title='{html.escape(title)}'>"
                        f"<a href='{href}'>{fast}/{denom}</a></td>")
            cls = ("s-hi" if r >= 0.8 else "s-mid" if r >= 0.5
                   else "s-lo" if r >= 0.2 else "s-bad")
            if t == "kimi-k3":
                title = ("referee: one hand-written answer graded once — "
                         "no sampling — click for details")
            else:
                title = f"95% CI {lo:.0%}-{hi:.0%} — click for prompt and trials"
            return (f"<td class='{cls}' title='{title}'>"
                    f"<a href='{href}'>{fast}/{denom}</a></td>")

        fr_rows = ""
        for t in TARGETS:
            doc = fr_docs.get(t)
            if not doc:
                continue
            fr_rows += ((f"<tr><td>{NAMES[t]}</td>{kind_td(t)}" if t == "kimi-k3" else
                         f"<tr><td><a href='models-c.html#{t}'>{NAMES[t]}</a></td>{kind_td(t)}")
                        + "".join(fr_cell(t, k, doc["conditions"].get(k)) for k, _l in FR_ORDER)
                        + f"<td class='dim'>{doc.get('date', '')}</td></tr>")
        if fr_rows:
            fr_heads = "".join(f"<th>{l}</th>" for _k, l in FR_ORDER)
            framing_table = (
                "<h2 id='framing'>Does how you ask change what you get?</h2>"
                "<p class='note'>One task — the C range-sums problem — asked "
                f"{len(FR_ORDER)} different ways, "
                "20 fresh samples per wording at temperature 0.7 (sampling-randomness) "
                "so the model can vary. Each cell is "
                "<code>fast/N</code>: how many answers used a prefix-sum "
                "(~0.3 ms) rather than a nested loop (~123 ms). N is 20 when "
                "every answer was correct; invalid answers are dropped, so 5 fast + "
                "12 slow + 3 invalid answers is <b>5/17</b> (mid-grey). "
                "<b>0/20</b> means every correct sample was the slow loop; "
                "<b>20/20</b> means every sample was the fast algorithm. "
                "<b>err</b> is all 20 failed correctness checks. "
                "<b>Click a cell</b> for the exact prompt and the 20 trial outcomes. "
                "The two runtimes are ~400× apart, so there is no middle ground. "
                "The <b>baseline</b> column is the plain prompt with no extra wording — "
                "compare every other column to it. Hover for the 95% interval.</p>"
                f"<table><tr><th>model</th>" + KIND_TH + f"{fr_heads}<th>run</th></tr>{fr_rows}</table>")
            detail_parts = []
            for t in TARGETS:
                doc = fr_docs.get(t)
                if not doc:
                    continue
                blocks = []
                for k, label in FR_ORDER:
                    c = doc["conditions"].get(k)
                    if not c:
                        continue
                    aid = html.escape(framing_anchor(t, k))
                    what = html.escape(c.get("what") or label)
                    blocks.append(
                        f"<section class='fr-cell' id='{aid}'>"
                        f"<h3>{html.escape(NAMES.get(t, t))} — {html.escape(label)}</h3>"
                        f"<p class='meta'>{what}</p>"
                        f"<pre class='fr-console'>{html.escape(framing_console(t, k, c))}</pre>"
                        "</section>")
                if blocks:
                    detail_parts.append(
                        f"<h2 id='{html.escape(t)}'>{html.escape(NAMES.get(t, t))}"
                        f"<a class='top' href='#top'>↑ top</a></h2>"
                        + "".join(blocks))
            framing_detail_body = "".join(detail_parts)

    # Dense vs MoE — does the architecture, not the size, predict the result?
    arch_rows = []
    for t in TARGETS:
        if t not in stats or t not in ARCH or t in SIDELINED:
            continue
        kind, total, active, experts = ARCH[t]
        s = stats[t]
        frac = s["passed"] / s["total"] if s["total"] else 0
        tok = s["tok"]
        # tok/s per active billion: how efficiently the compute footprint converts to speed.
        # Only meaningful for MoE; a dense model is definitionally 1x its own size.
        act_b = None
        try:
            act_b = float(active.rstrip("B"))
        except (ValueError, AttributeError):
            pass
        eff = (tok / act_b) if (tok and act_b and kind == "MoE") else None
        arch_rows.append((frac, tok or 0, kind, t, total, active, experts, eff))
    arch_rows.sort(key=lambda x: -x[0])
    arch_table = ""
    if arch_rows:
        body = ""
        for frac, tok, kind, t, total, active, experts, eff in arch_rows:
            kcls = "s-hi" if kind == "MoE" else "s-mid"
            body += (f"<tr><td><a href='models-c.html#{t}'>{NAMES[t]}</a></td>"
                     f"<td class='{kcls}'>{kind}</td><td>{total}</td><td>{active}</td>"
                     f"<td class='dim'>{experts}</td>"
                     f"<td class='{shade_frac(frac)}'>{frac:.0%}</td>"
                     f"<td>{tok:.0f}</td>"
                     f"<td>{f'{eff:.1f}' if eff else '<span class=dim>—</span>'}</td></tr>")
        arch_table = (
            "<h2 id='arch'>Dense vs mixture-of-experts</h2>"
            "<p class='note'>A dense model runs every parameter on every token; a "
            "mixture-of-experts model routes each token to a few of its experts, so only the "
            "<b>active</b> column does compute. That is why the 125B flash-next decodes like a "
            "6B model and the whole top of the table is MoE — on memory-bandwidth-bound Apple "
            "silicon, active parameters are what you pay per token, and MoE buys a large total "
            "capacity at a small active cost. The last column, tok/s per active billion, is the "
            "efficiency of that trade; dense models are 1x by definition and omitted.</p>"
            "<table><tr><th>model</th><th>type</th>"
            "<th title='total parameters'>total</th>"
            "<th title='parameters used per token'>active</th>"
            "<th title='expert count and routing'>experts</th>"
            "<th title='coding total as a fraction'>coding</th>"
            "<th title='decode tok/s'>tok/s</th>"
            "<th title='tok/s per active billion (MoE only)'>tok/s per act-B</th></tr>"
            + body + "</table>")

    # What it costs to get working code. Every other table scores correctness or
    # raw decode speed; neither is what you actually spend. The harness already
    # records wall seconds per task per trial, so the real figure — seconds per
    # solution that compiles and passes — falls straight out of the data.
    COST_SUITES = [("ceval", "C"), ("chard", "C"), ("python", "Py"),
                   ("pyhard", "Py"), ("bash", "Sh"), ("shhard", "Sh")]
    cost_rows, cost_skipped = [], []
    for t in TARGETS:
        if t in SIDELINED:
            continue
        per = {"C": 0.0, "Py": 0.0, "Sh": 0.0}
        first_ok = retry_ok = n_tasks = 0
        first_s = retry_s = 0.0
        complete, any_data = True, False
        for suffix, lang in COST_SUITES:
            doc = (load(f"{t}-{suffix}") or [None])[0]
            if not doc:
                complete = False
                break
            any_data = True
            times = doc.get("time_s", {})
            for name, outcomes in doc["results"].items():
                secs = times.get(name, [])
                if len(secs) != len(outcomes):
                    # older runs scored the C suite before per-task timing existed
                    complete = False
                    break
                n_tasks += 1
                per[lang] += sum(secs)
                first_s += secs[0]
                if outcomes[0] == "pass":
                    first_ok += 1
                spent = 0.0
                for outcome, sec in zip(outcomes, secs):
                    spent += sec        # a retry you never run costs nothing
                    if outcome == "pass":
                        retry_ok += 1
                        break
                retry_s += spent
            if not complete:
                break
        if not complete or not n_tasks:
            # A model with no results at all is simply unrun and is already absent
            # from every other table; only flag one that was scored without timing.
            if any_data:
                cost_skipped.append(t)
            continue
        cost_rows.append({
            "t": t, "per": per, "total": sum(per.values()), "n": n_tasks,
            "first_ok": first_ok, "first_sp": first_s / first_ok if first_ok else 0.0,
            "retry_ok": retry_ok, "retry_sp": retry_s / retry_ok if retry_ok else 0.0,
        })

    cost_table = ""
    if cost_rows:
        cost_rows.sort(key=lambda r: r["retry_sp"])
        # A model is out of the running if another is at least as accurate *and* at
        # least as cheap. Whatever you weigh, you would never pick a dominated one.
        for r in cost_rows:
            r["beaten_by"] = [o["t"] for o in cost_rows if o is not r
                              and o["retry_ok"] >= r["retry_ok"]
                              and o["retry_sp"] <= r["retry_sp"]
                              and (o["retry_ok"] > r["retry_ok"]
                                   or o["retry_sp"] < r["retry_sp"])]
        frontier = [r for r in cost_rows if not r["beaten_by"]]
        rest = [r for r in cost_rows if r["beaten_by"]]
        frontier.sort(key=lambda r: (-r["retry_ok"], r["retry_sp"]))
        rest.sort(key=lambda r: (-r["retry_ok"], r["retry_sp"]))
        for i, r in enumerate(frontier + rest, 1):
            r["rank"] = i

        best_total = min(r["total"] for r in cost_rows)
        best_first = min((r["first_sp"] for r in cost_rows if r["first_sp"]), default=0)
        best_retry = min((r["retry_sp"] for r in cost_rows if r["retry_sp"]), default=0)
        n_tasks = cost_rows[0]["n"]

        time_body = ""
        for r in sorted(cost_rows, key=lambda r: r["total"]):
            cells = "".join(
                f"<td>{r['per'][lang] / 60:.1f}</td>" for lang in ("C", "Py", "Sh"))
            time_body += (
                f"<tr><td><a href='models-c.html#{r['t']}'>{NAMES[r['t']]}</a></td>{kind_td(r['t'])}{cells}"
                f"<td class='{shade_frac(best_total / r['total'])}'>"
                f"<b>{r['total'] / 60:.1f}</b></td>"
                f"<td class='dim'>{r['total'] / (r['n'] * 3):.1f}</td></tr>")

        eff_body = ""
        for r in sorted(cost_rows, key=lambda r: r["rank"]):
            if r["beaten_by"]:
                tag, cls = "beaten", "dim"
            else:
                tag, cls = "frontier", "s-hi"
            eff_body += (
                f"<tr><td><a href='models-c.html#{r['t']}'>{NAMES[r['t']]}</a></td>{kind_td(r['t'])}"
                f"<td class='{shade(r['first_ok'], r['n'])}'>{r['first_ok']}/{r['n']}</td>"
                f"<td class='{shade_frac(best_first / r['first_sp']) if r['first_sp'] else ''}'>"
                f"{r['first_sp']:.1f}s</td>"
                f"<td class='{shade(r['retry_ok'], r['n'])}'>{r['retry_ok']}/{r['n']}</td>"
                f"<td class='{shade_frac(best_retry / r['retry_sp']) if r['retry_sp'] else ''}'>"
                f"<b>{r['retry_sp']:.1f}s</b></td>"
                f"<td class='dim'>+{r['retry_ok'] - r['first_ok']}</td>"
                f"<td class='{cls}'><b>{r['rank']}</b> {tag}</td></tr>")

        skipped_note = ""
        if cost_skipped:
            skipped_note = (
                "<p class='note'>Missing here: "
                + ", ".join(NAMES[t] for t in cost_skipped)
                + " — their C suite was scored before the harness recorded per-task "
                  "wall time, so a total would not be comparable. Their correctness "
                  "scores above are unaffected.</p>")

        cost_table = (
            "<h2 id='cost'>What it costs to get working code</h2>"
            "<p class='note'>Correctness alone picks a model that is right and unusably "
            "slow; tok/s alone picks one that is fast and wrong. The number that decides "
            f"it is the two divided: <b>seconds of wall clock per solution that passes</b>. "
            f"Across the {n_tasks} coding tasks (research excluded), 3 trials each at "
            "temperature 0 — timed end to end, failures "
            "included, because a wrong answer costs you its generation time too.</p>"
            "<table><tr><th>model</th>" + KIND_TH +
            "<th title='minutes, all trials, failures included'>C min</th>"
            "<th>Python min</th><th>Bash min</th>"
            "<th title='total wall minutes for the whole suite'>total min</th>"
            "<th title='mean seconds for one attempt at one task'>per attempt</th></tr>"
            + time_body + "</table>"
            "<p class='note'>Those totals are everything the model spent, right or wrong. "
            "Dividing by the answers that actually worked gives the figure below. "
            "<b>first try</b> is trial 1 alone, the honest number if you paste the first "
            "thing you get. <b>with retry</b> re-asks only when the previous attempt "
            "failed and stops at the first pass, so unused retries cost nothing — what a "
            "loop around the model really costs.</p>"
            "<table><tr><th>model</th>" + KIND_TH +
            "<th title='passed on trial 1'>first try</th><th>sec/solution</th>"
            "<th title='passed within 3 trials'>with retry</th><th>sec/solution</th>"
            "<th title='extra tasks the retries bought'>retry gain</th>"
            "<th title='frontier first, most solutions then cheapest'>rank</th></tr>" + eff_body + "</table>"
            "<p class='note'>Rank is the frontier first (most solutions, then cheapest), "
            "then everyone else. <b>beaten</b> means another model is at least as accurate "
            "and cheaper — drop it.</p>"
            "<p class='note'>kimi-k3 (referee) is not in these tables: the cost here is "
            "generation wall-clock, and the referee is a hosted cloud model whose solutions "
            "were written in-session, not generated through the harness — there is no "
            "timing to report.</p>"
            + skipped_note)

    sidelined_table = ""
    if sidelined_rows:
        sidelined_table = (
            "<h2 id='alsorans'>Kept for the record, not in the running</h2>"
            "<p class='note'>These were scored the same way as everything else and their "
            "per-task sections are still below, but they are held out of the tables above. "
            "Leaving them in a ranking implies they are candidates, and they are not — "
            "correctness is not the reason, cost is.</p>"
            "<table><tr><th>model</th>" + KIND_TH + "<th>coding</th><th>tok/s</th>"
            "<th>why it is out</th></tr>" + "".join(sidelined_rows) + "</table>")

    # The instruction catalogue — every prompt the harness sends, verbatim.
    prompt_groups = []
    for lang, label, mod in PROMPT_MODULES:
        tiers = [("easy", mod.task_set("easy")), ("hard", mod.task_set("hard")),
                 ("brutal", mod.task_set("brutal"))]
        items, count = "", 0
        for tier, tasks in tiers:
            for task in tasks:
                count += 1
                items += (
                    f"<details><summary><code>{html.escape(task['name'])}</code>"
                    f" <span class='dim'>{tier}</span></summary>"
                    f"<pre class='prompt-text'>{html.escape(mod.build_prompt(task))}</pre>"
                    "</details>")
        prompt_groups.append(
            f"<details><summary><b>{label}</b> — {count} tasks</summary>"
            f"<div class='promptlist'>{items}</div></details>")
    research_doc = ""
    try:
        research_doc = eval_research.PROMPT.replace(
            "{doc}", "[~2,100 words of RHEL 10 release notes and the "
                     "\"Managing file systems\" guide, inserted here]")
    except AttributeError:
        pass
    if research_doc:
        prompt_groups.append(
            "<details><summary><b>Research</b> — 1 task</summary>"
            "<div class='promptlist'><details><summary><code>nfs_summary</code>"
            " <span class='dim'>research</span></summary>"
            f"<pre class='prompt-text'>{html.escape(research_doc)}</pre>"
            "</details></div></details>")
    prompts_table = (
        "<h2 id='prompts'>The exact instructions</h2>"
        "<p class='note'>Every prompt the harness sends, verbatim and complete — there is no "
        "system prompt, no few-shot examples and no retries beyond the trial count. These are "
        "read straight out of the eval modules rather than copied, so they cannot drift from "
        "what was actually asked. The same text also appears next to each failing sample "
        "further down, so you can read the instruction and the answer together.</p>"
        + "".join(prompt_groups))

    # Headline cards — computed, not hand-written, so they can't go stale.
    cards = []
    if stats:
        acc = max(stats.items(), key=lambda kv: kv[1]["passed"] / max(1, kv[1]["total"]))
        fast_rows = [kv for kv in stats.items() if kv[1]["tok"]]
        fast = max(fast_rows, key=lambda kv: kv[1]["tok"]) if fast_rows else None
        lean = min((kv for kv in stats.items()
                    if kv[1]["rss"] and kv[1]["passed"] / max(1, kv[1]["total"]) >= 0.80),
                   key=lambda kv: kv[1]["rss"], default=None)
        acc_extra = ""
        if acc[1]["tok"]:
            acc_extra += f" · {acc[1]['tok']:.1f} tok/s"
        if acc[1]["rss"]:
            acc_extra += f" · {acc[1]['rss'] / 1024:.1f} GB"
        cards.append(
            f"<div class='card'><div class='k'>most accurate</div>"
            f"<div class='v'><a href='models-c.html#{acc[0]}'>{NAMES[acc[0]]}</a></div>"
            f"<div class='d'>{acc[1]['passed']}/{acc[1]['total']} coding tasks"
            f"{acc_extra}</div></div>")
        if fast:
            cards.append(
                f"<div class='card'><div class='k'>fastest</div>"
                f"<div class='v'><a href='models-c.html#{fast[0]}'>{NAMES[fast[0]]}</a></div>"
                f"<div class='d'>{fast[1]['tok']:.1f} tok/s decode · "
                f"{fast[1]['passed']}/{fast[1]['total']} coding tasks</div></div>")
        if lean:
            lean_tok = f" · {lean[1]['tok']:.1f} tok/s" if lean[1]["tok"] else ""
            cards.append(
                f"<div class='card'><div class='k'>lightest of the accurate tier</div>"
                f"<div class='v'><a href='models-c.html#{lean[0]}'>{NAMES[lean[0]]}</a></div>"
                f"<div class='d'>{lean[1]['rss'] / 1024:.1f} GB{lean_tok} · "
                f"{lean[1]['passed']}/{lean[1]['total']} coding tasks</div></div>")
    if best_repair:
        cards.append(
            f"<div class='card'><div class='k'>best at fixing its own bugs</div>"
            f"<div class='v'><a href='models-c.html#{best_repair['target']}'>{best_repair['name']}</a></div>"
            f"<div class='d'>{best_repair['one']}/{best_repair['tasks']} correct on the first try · "
            f"{best_repair['never']} still broken after 5 rounds</div></div>")

    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    # ---- split into overview / analysis / models pages -------------------------
    HEAD = ("<!doctype html>\n<html><head><meta charset='utf-8'>"
            f"<title>{html.escape(MACHINE.get('short', 'evals'))}</title>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<link rel='stylesheet' href='https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css'>"
            "<script src='https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js'></script>"
            "<script src='https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/languages/c.min.js'></script>"
            "<script src='https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/languages/python.min.js'></script>"
            "<script src='https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/languages/bash.min.js'></script>"
            f"<style>{CSS}{FIGCSS}</style></head><body>")

    from operations_report import integrated, case_details
    from operations_core import load_suite
    operations_card, operations_body = integrated(RESULTS, NAMES)

    def nav(cur: str, extra: str = "") -> str:
        links = [("report.html", "summary"), ("analysis.html", "analysis"),
                 ("models.html", "models"),
                 ("models-c.html", "C"), ("models-python.html", "Python"),
                 ("models-bash.html", "Bash"), ("models-research.html", "research"),
                 ("coverage.html", "all models / coverage"), ("charts.html", "charts")]
        if operations_body:
            links.insert(-1, ("models-operations.html", "operations"))
        out = " ".join(
            f"<b>{l}</b>" if h == cur else f"<a href='{h}'>{l}</a>" for h, l in links)
        return (f"<nav id='top'><a class='up' href='{hub_href()}'>machines</a> "
                f"<a class='up' href='{sibling_href('compare.html')}'>compare</a> "
                f"<a href='{sibling_href('v1/index.html')}'>V1</a> <a href='{sibling_href('v3/agent.html')}'>V3 coding sessions</a> <a href='{sibling_href('v3/index.html')}'>V3 replay</a> "
                f"<a href='{sibling_href('how-testing-works.html')}'>how testing works</a> "
                f"<a href='{sibling_href('prompt-catalogue.html')}'>prompt catalogue</a> "
                f"<a href='{sibling_href('results-data/index.html')}'>results database</a> "
                f"<b class='brand'>{html.escape(MACHINE.get('short', 'report'))}</b> {out}"
                f"<span class='sp'></span>{extra}</nav>")

    def chart_method(summary: str, body: str) -> str:
        return (f"<details class='chart-method'><summary>{html.escape(summary)}</summary>"
                f"<p>{body}</p></details>")

    CHART_METHOD = {
        "cost-per-solution.png": chart_method(
            "What this test is",
            "C, Python and Bash — easy + hard (research and brutal left out). "
            "Count response time through the first pass on each problem, or all three "
            "attempts if none pass. Divide by the number of distinct problems solved. "
            "<b>Lower is better</b> — a wrong answer still costs its generation time.",
        ),
        "score-vs-speed.png": chart_method(
            "What this test is",
            "Each row is a model's coding pass rate (41 coding problems and one research task, three trials each) against "
            "decode tok/s. Speed is a 1500-word essay about MIT — content is not "
            "graded. Median of 3 generations; whiskers are ±1 std. "
            "<b>Upper-right wins</b>.",
        ),
        "suite-heatmap.png": chart_method(
            "What this test is",
            "The same hidden tests as the tables: C compiled with "
            "<code>cc -std=gnu11</code>, Python against asserts, Bash exact stdout. "
            "3 trials per task, all at temperature 0. Brutal is shown here but "
            "<b>not</b> folded into the 126-trial headline.",
        ),
        "brutal.png": chart_method(
            "What this test is",
            "Six tasks (2 C, 2 Python, 2 Bash) written so the textbook answer "
            "fails a specific case. Three trials per task at temperature 0 for the shared profile. "
            "Scored separately — <b>not</b> in the 126-trial total.",
        ),
        "concurrency.png": chart_method(
            "What this test is",
            "The same 8 C tasks, replayed with 1, 2, 4, 8… requests in flight. "
            "The line is aggregate tok/s across streams. Every answer is still "
            "compiled and tested. This scores the <b>serving stack</b>, not the model.",
        ),
        "generated-code-speed.png": chart_method(
            "What this test is",
            "Three easy tasks (C range-sums, Python dedupe, Bash top-freq), each "
            "asked <b>silent</b> and <b>told</b> (runtime will be measured). "
            "Correctness is cheap; we time the code on a large hidden input "
            "(warm-up + best of 3). One panel per language: nearly all the signal "
            "is in C, where an untold model often writes the O(n·q) loop (~600x "
            "slower) and flips to the prefix sum when told; Python and Bash sit "
            "near 1x for everyone. Bars are slowdown vs kimi-k3 (the referee "
            "baseline); a missing bar means that slot never produced working code.",
        ),
        "framing-delta.png": chart_method(
            "What this test is",
            "Same C problem every time: add up many ranges of an array. Two valid answers — "
            "a slow nested loop (~123&nbsp;ms) or a fast prefix sum (~0.3&nbsp;ms). "
            "We ask 20 times per wording at temperature 0.7 (sampling-randomness), "
            "each time a fresh sample so the model can vary. "
            "A cell is <b>fast/N</b> — how many answers used the fast algorithm. "
            "N is 20 when every answer was correct; invalid answers are dropped from "
            "the count (mid-grey), so 5 fast + 12 slow + 3 invalid answers is "
            "<b>5/17</b>. <b>0/20</b> is the slow loop every time; <b>20/20</b> "
            "is the prefix sum every time. <b>err</b> (pale grey) means all 20 "
            "failed correctness checks. This includes compilation, linking and wrong answers.</p>"
            "<p><b>Baseline</b> (outlined first column) is the plain prompt with no extra "
            "wording. Every other column adds a framing. Greener than that row's baseline "
            "means the wording pushed the model toward the fast algorithm.",
        ),
        "repair.png": chart_method(
            "What this test is",
            "41 tasks (19 C, 11 Python, 11 Bash). One attempt, then up to 5 rounds "
            "with the raw compiler/test error fed back. "
            "<b>Green</b> = right first time; <b>blue</b> = fixed after seeing the "
            "error; <b>red</b> = still broken.",
        ),
    }

    def chart(name: str) -> str:
        """Inline a chart with its collapsible method note, no caption on the image."""
        if not (RESULTS / "charts" / name).exists():
            legacy_patterns = {"repair.png": "*-repair*.json", "brutal.png": "*-brutal-*.json"}
            pattern = legacy_patterns.get(name)
            if pattern and any(RESULTS.glob(pattern)):
                reason = "Saved legacy runs lack the required shared-profile metadata and are excluded from this comparison."
            else:
                reason = "No eligible results are available for this chart on this machine."
            titles = {"repair.png": "Self-repair", "brutal.png": "Brutal tasks",
                      "concurrency.png": "Concurrent requests", "framing-delta.png": "Prompt framing",
                      "generated-code-speed.png": "Generated-code speed", "score-vs-speed.png": "Score versus speed"}
            return f"<p class='note'>{html.escape(titles.get(name, name))}: {reason}</p>"
        return (f"{CHART_METHOD.get(name, '')}"
                f"<figure><img src='charts/{name}' alt='' loading='lazy'></figure>")

    # ---- one worked example per analysis scenario ----------------------------
    # The coding suites show real samples per model on the technology pages;
    # the analysis benchmarks only showed numbers. Each gets one concrete
    # example: the exact prompt sent plus a real measured outcome.
    def example(summary: str, inner: str) -> str:
        return (f"<details class='example'><summary>{summary}</summary>{inner}</details>")

    def pre(lang: str, text: str) -> str:
        return (f"<pre><code class='language-{lang}'>{html.escape(text)}</code></pre>")

    scen = {}

    # Speed of the generated code: both prompt variants of one task, plus a
    # real failing sample with the time its (slow) code measured.
    try:
        import eval_perf  # noqa: PLC0415
        task = next(t for t in eval_perf.TASKS if t["name"] == "range_sums")
        inner = ("<p class='meta'>Every task is asked twice — once with no mention of speed "
                 "(<b>silent</b>), once warning that runtime will be measured (<b>told</b>):</p>"
                 f"<p class='meta'>silent:</p>{pre('markdown', eval_perf.build_prompt(task, 'silent'))}"
                 f"<p class='meta'>told:</p>{pre('markdown', eval_perf.build_prompt(task, 'told'))}")
        for f in sorted((RESULTS / "failures-perf").glob("*-range_sums-told-t0.c")):
            t0 = f.name.split("-range_sums")[0]
            d = analysis_runs(RESULTS, "perf").get(t0)
            if not d:
                continue
            m = d.get("variants", {}).get("told", {}).get("range_sums", {})
            inner += (f"<p class='meta'>Real answer from <b>{NAMES.get(t0, t0)}</b> "
                      f"(told variant, trial 0) — measured "
                      f"{m.get('median_ms', '?')} ms median where the fastest correct answer "
                      f"anyone gave takes a fraction of that:</p>"
                      + pre("c", f.read_text()))
            break
        scen["perf"] = example("worked example: one perf task, both prompt variants, "
                               "one real (slow) answer", inner)
    except Exception:
        pass

    # Prompt framing: the same task, one real wording, one model's 20 trials.
    try:
        d = framing_runs(RESULTS)["gptoss"]
        cond = d["conditions"]["lawyer"]
        inner = (f"<p class='meta'>{html.escape(cond['what'])}</p>"
                 + pre("markdown", cond["prompt"])
                 + f"<p class='meta'>gpt-oss-20b answered this wording 20 times: "
                   f"<b>{cond['fast']}/20</b> wrote the fast version, "
                   f"{cond['correct']}/20 were correct at all "
                   f"(95% CI {cond['ci95']}). The greedy baseline for this task is the "
                   f"<b>{cond['greedy']}</b> one — the wording is not supposed to matter, "
                   f"but for most models it does.</p>")
        scen["framing"] = example("worked example: the “lawyer” wording, and what 20 answers "
                                  "to it looked like", inner)
    except Exception:
        pass

    # Throughput under load: the request payload + one model's level ladder.
    try:
        import bench_concurrent  # noqa: PLC0415
        import eval_code  # noqa: PLC0415
        task0 = eval_code.task_set("easy")[0]
        payload_prompt = bench_concurrent.prompt_for(task0)
        rows_lv = ""
        d = None
        for cand in ("laguna-mlx", "gptoss", "qwen36-35b"):
            d = analysis_runs(RESULTS, "concurrency").get(cand)
            if d:
                t0 = cand
                break
        if d:
            rows_lv = "".join(
                f"<tr><td>{lv['level']}</td><td>{lv['aggregate_tok_s']:.0f}</td>"
                f"<td>{lv['ttft_ms_median']:.0f}</td><td>{lv['passed']}/{lv['total']}</td></tr>"
                for lv in d["levels"])
        inner = ("<p class='meta'>Each level fires 8 identical requests per stream at "
                 "temperature 0, streaming, measuring time-to-first-token and decode rate. "
                 "The requests are real coding tasks — this is the first one:</p>"
                 + pre("markdown", payload_prompt)
                 + f"<p class='meta'>Measured for <b>{NAMES.get(t0, t0)}</b>:</p>"
                   f"<table><tr><th>streams</th><th>aggregate tok/s</th>"
                   f"<th>median TTFT ms</th><th>passed</th></tr>{rows_lv}</table>")
        scen["concurrency"] = example("worked example: one request payload, and one model's "
                                      "throughput ladder", inner)
    except Exception:
        pass

    # Self-repair: one real repair trace, first failure to final pass.
    try:
        found = None
        for t in TARGETS:
            r = (load(f"{t}-repair") or [None])[0]
            if not r:
                continue
            for task, pt in r.get("per_task", {}).items():
                if pt.get("first_status") not in (None, "pass") and pt.get("last_status") == "pass":
                    found = (t, task, pt)
                    break
            if found:
                break
        if found:
            t, task, pt = found
            inner = (f"<p class='meta'><b>{NAMES.get(t, t)}</b>, C task <code>{task}</code>: "
                     f"first attempt → <span class='status'>{pt['first_status']}</span>. "
                     f"The harness feeds the raw compiler/test error back into the chat and "
                     f"lets the model try again. After <b>{pt['rounds_used']} rounds</b> "
                     f"({pt['tokens']} tokens, {pt['time_s']:.0f}s) the answer passed. "
                     f"That loop — not the first answer — is what an agent harness buys you.</p>")
            scen["repair"] = example("worked example: one bug fixed by feeding the error back",
                                     inner)
    except Exception:
        pass

    ppl_note = (
        (
            "MLX targets use mlx_lm.perplexity; the llama.cpp-fork GGUFs (qwen38flash, "
            "k2horizon, laguna) use llama-perplexity on WikiText-2 (50 chunks). Those two "
            "are not comparable. Ollama and mlx-vlm-only architectures show "
            "<span class='dim'>—</span>. coder-next's wikitext figure is measured at "
            "sequence-length 128; the default 512 triggers an mlx-lm bug for hybrid-attention models."
        )
        if MACHINE.get("id") == "m5-max"
        else (
            "Perplexity is llama-perplexity on WikiText-2 (50 chunks). It is not comparable to "
            "the MLX numbers on the other machine. Gemma's absurd PPL is a tokenizer artifact — "
            "trust the coding score."
        )
    )
    summary_page = f"""{HEAD}
{nav('report.html')}
<h1 id='summary'>Local models on {html.escape(MACHINE.get('title', 'this machine'))} — which one should write your code?</h1>
<p class='note'><b>{html.escape(MACHINE.get('title', ''))}</b> — {html.escape(machine_spec())}.
{len(stats)} models in this tree. A row appears only when the run used the shared
profile (temperature 0 on every trial, seed 42, one 16384-token slot, C compiled <code>-std=gnu11</code>).
Aya-23 clamps that context to 8192. Older sweeps used different stacks, context sizes, and a 0.7-temperature retry, so they are
not in this table. Their raw JSON is still on disk. Click any column header to sort.
Generated {stamp}.</p>
<p class='note'><b>Where to look:</b> this page ranks the models and prices them by what a working
answer costs. <a href='analysis.html'>Analysis</a> covers behaviour under load, whether the code
they write is fast, whether the wording of the prompt changes the answer, and self-repair.
The failing samples are split by technology — <a href='models-c.html'>C</a>,
<a href='models-python.html'>Python</a>, <a href='models-bash.html'>Bash</a>,
<a href='models-research.html'>research</a> — and <a href='models.html'>models</a> shows how to
reproduce every number. <a href='charts.html'>Charts</a> is the same data as pictures.</p>
<p class='note'><b>How many times does each test run?</b> Coding suites (C, Python, Bash — easy,
hard and brutal) and the research paper: <b>3 trials per task, all at temperature 0</b>
with seed 42, so a miss is the same answer again. Framing, from the older sweep: <b>20 trials per
wording</b>. Decode speed: median of <b>3</b> repeated 2048-token generations — the tok/s column shows
±1 std across those runs (hover a cell for the exact count), as does the dot plot on the
<a href='analysis.html'>analysis</a> page. Quality: <b>6 probes × 3 trials</b> (temp 0, then 0.7×2).
Concurrency: one pass per stream level (no repeats). Self-repair: one initial
attempt, then up to 5 rounds of compiler feedback. Two writing tasks that are easy to confuse:
<b>tok/s</b> is measured on a 1500-word essay about <b>MIT</b> (speed only, content not graded —
each model's essay is on its detail page), while the <b>research</b> column is a different test:
extracting <b>NFS</b> facts from RHEL 10 documentation. All raw data is downloadable as
<a href='models.html#csv'>CSV files</a>.</p>
<div class='cards'>{''.join(cards)}</div>
<table><tr>
<th title='Click to sort. Model name and how it was served.'>model</th>
{KIND_TH}
<th title='All coding suites added up: C, Python, Bash, the three hard sets and research'>coding total</th>
<th title='Tasks that passed some trials but not all — visible run-to-run inconsistency across the 3 trials. Lower is better.'>flaky ↓</th>
<th title='Decode speed: median of 3 repeated generations of a 1500-word essay about MIT (fixed prompt, 2048 tokens); ± is the std across those runs'>tok/s ±</th>
<th title='Peak resident memory while generating'>RAM GB</th>
<th title='6 exact-match probes × 3 trials (18 samples)'>quality</th>
<th title='WikiText-2 perplexity, lower is better'>ppl-w ↓</th>
<th title='tulu-3 perplexity, kept for reference only'>ppl-t ↓</th>
<th title='16 C tasks x 3 trials'>C</th>
<th title='8 Python tasks x 3 trials'>Py</th>
<th title='8 Bash tasks x 3 trials'>Bash</th>
<th title='3 harder C tasks x 3 trials'>C-hard</th>
<th title='3 harder Python tasks x 3 trials'>Py-hard</th>
<th title='3 harder Bash tasks x 3 trials'>Sh-hard</th>
<th title='Brutal C: 2 tasks x 3 trials, obvious answer is wrong'>C-brutal</th>
<th title='Brutal Python: 2 tasks x 3 trials'>Py-brutal</th>
<th title='Brutal Bash: 2 tasks x 3 trials'>Sh-brutal</th>
<th title='Extract NFS facts from 2,100 words of RHEL 10 docs without taking the bait on unrelated fixes'>research</th>
</tr>
{''.join(rows)}</table>
{arch_table}
<div class='cards'>{ref_panel}</div>
<p class='note'>Green cells are strong, red weak — shaded by percentage so a column can be scanned
without reading every number. {ppl_note}</p>
{cost_table}
{sidelined_table}
<script>{SCRIPT}</script>
</body></html>"""

    if repair_details:
        (RESULTS / "repair.html").write_text(
            HEAD + nav("repair.html") + "<h1>Self-repair — prompts, feedback and responses</h1>"
            "<p>Comparable runs use temperature 0 and seed 42 on every round, up to five rounds per task. "
            "All recorded attempts, including failures, appear below. "
            "<a href='analysis.html#repair'>Comparison table</a>.</p>"
            + "".join(repair_details) + f"<script>{SCRIPT}</script></body></html>")

    supplemental_links = " ".join(
        f"<a href='{html.escape(p.relative_to(RESULTS).as_posix())}'>{html.escape(p.parent.name)} run evidence</a>"
        for p in sorted((RESULTS / "supplemental").glob("*/index.html")))
    supplemental_note = f"<p class='note'>Supplemental reruns: {supplemental_links}</p>" if supplemental_links else ""
    analysis_page = f"""{HEAD}
{nav('analysis.html')}
<h1>Analysis — {html.escape(MACHINE.get('title', ''))}</h1>
<p class='note'>{html.escape(machine_spec())}. Everything beyond the headline score: how these models behave under load, whether
the code they write is fast, whether the wording of the prompt changes the answer, and whether they
can fix their own bugs. The <a href='report.html'>summary</a> ranks them; this page explains why.</p>
{supplemental_note}
{brutal_table}
{chart('brutal.png')}
{concurrency_table}
{scen.get('concurrency', '')}
{chart('concurrency.png')}
{perf_table}
{scen.get('perf', '')}
{chart('generated-code-speed.png')}
{framing_table}
{scen.get('framing', '')}
{chart('framing-delta.png')}
{prompts_table}
<div class='side'>{error_table}{repair_table}</div>
{scen.get('repair', '')}
{chart('repair.png')}
<script>{SCRIPT}</script>
</body></html>"""

    # ---- per-technology model pages + reproduction guide ----------------------
    def code_block(lang: str, text: str) -> str:
        return (f"<pre class='repro'><code class='language-{lang}'>"
                f"{html.escape(text.strip())}</code></pre>")

    # Generic setup, shown once on the models index page; the per-technology
    # pages carry only the commands specific to their benchmark.
    mac_repro = """
# one-time setup (Apple Silicon; everything runs locally)
git clone <this-repo-url> m5-max-model-testing && cd m5-max-model-testing
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install mlx-lm mlx-vlm

# serve ONE model per run, on the port its target entry expects.
python -m mlx_lm.server --model <hf-repo> --port 8083
# GGUF fork targets (k2horizon, qwen38flash): llama-server -m <model.gguf> --port 8083
# then, in a second terminal: python scripts/eval_code.py --target <name> --trials 3
"""
    linux_repro = """
# NVIDIA CUDA box (linux-setup.sh is Rocky/EL10 + sm_120; edit for Ubuntu/your GPU)
export MODELS_DIR=$HOME/models HF_HOME=$HOME/hf
scripts/linux-setup.sh
scripts/download-models.sh scripts/models-linux.txt
export LLAMA_SERVER_BIN=$HOME/llama.cpp/build/bin/llama-server
scripts/serve-llamacpp.sh &
.venv/bin/python scripts/eval_code.py --target gptoss --trials 1 --json
"""
    repro_generic = code_block("bash", mac_repro if MACHINE.get("id") == "m5-max" else linux_repro)

    # Per-benchmark detail blocks. Shown on the page whose samples they produce.
    repro_blocks = {
        "c": code_block("bash", """
# C suite (16 easy + 3 hard tasks, 3 trials each; trial 0 at temp 0, then 0.7)
python scripts/eval_code.py --target <model> --set all --trials 3 \\
    --dump-failures results/failures
# brutal set: 6 tasks where the textbook answer is wrong
python scripts/eval_code.py --target <model> --set brutal --trials 3 \\
    --dump-failures results/failures --json > results/<model>-brutal-c.json
# grading is deterministic: cc -std=c11 -O2 -Wall must compile it, then hidden
# asserts run. A referee re-graded every failure by hand.
"""),
        "python": code_block("bash", """
# Python suite (8 easy + 3 hard tasks, 3 trials each)
python scripts/eval_python.py --target <model> --set all --trials 3 \\
    --dump-failures results/failures
python scripts/eval_python.py --target <model> --set brutal --trials 3 \\
    --dump-failures results/failures --json > results/<model>-brutal-python.json
# each answer runs against hidden asserts in a subprocess with a timeout.
"""),
        "bash": code_block("bash", """
# Bash suite (8 easy + 3 hard tasks, 3 trials each)
python scripts/eval_bash.py --target <model> --set all --trials 3 \\
    --dump-failures results/failures
python scripts/eval_bash.py --target <model> --set brutal --trials 3 \\
    --dump-failures results/failures --json > results/<model>-brutal-bash.json
# stdout must match exactly and the exit code must be 0.
"""),
        "research": code_block("bash", """
# research paper: extract NFS facts from ~2,100 words of RHEL 10 docs
# (distractor paragraphs included), 3 trials, graded by exact fact match
python scripts/eval_research.py --target <model> --trials 3 \\
    --dump-failures results/failures
"""),
    }
    # Benchmarks whose output feeds analysis.html, not a sample page.
    repro_analysis = code_block("bash", """
# decode speed + quality probes + perplexity (the tok/s and quality columns)
python scripts/bench.py --target <model>

# concurrency: aggregate throughput at 1/2/4/8 parallel streams
python scripts/bench_concurrent.py --target <model> --levels 1,2,4,8 --timeout 900

# generated-code speed: benchmark the programs the model wrote
python scripts/eval_perf.py --target <model> --trials 3 --timeout 600 \\
    --dump-failures results/failures-perf

# framing: the same task asked 14 ways, 20 trials per wording
python scripts/eval_framing.py --target <model> --trials 20 --timeout 600

# self-repair: feed the compiler error back, up to 5 rounds
python scripts/eval_repair.py --target <model> --lang c --set all --max-rounds 5 --json \\
    > results/<model>-repair.json        # repeat with --lang python / bash

# rebuild these pages and charts from the JSON in results/
python scripts/make_report.py && python scripts/make_charts.py
""")

    tech_notes = {
        "c": "the real generated C, with the compiler or test error that rejected it",
        "python": "the real generated Python, with the assertion or error that rejected it",
        "bash": "the real generated shell script, with the stdout/exit-code mismatch that rejected it",
        "research": "the real model output, with the facts it missed or invented",
    }
    # Worked example that needs nothing from this repo: plain curl against any
    # OpenAI-compatible server, then the exact grading commands by hand.
    repro_lowlevel = code_block("bash", r"""
# ---- a full C task with zero repo tooling --------------------------------
# 1. serve any OpenAI-compatible server (mlx-lm shown; llama-server is identical)
python -m mlx_lm.server --model mlx-community/Qwen3.6-35B-A3B-4bit --port 8083

# 2. ask the exact question the harness asks (task: reverse_string)
curl -s http://127.0.0.1:8083/v1/chat/completions \
  -H 'Content-Type: application/json' -d '{
  "model": "mlx-community/Qwen3.6-35B-A3B-4bit",
  "messages": [{"role": "user", "content":
    "Implement in C11: `void reverse_string(char *s)`. Reverses s in place.\nReply with only a C code block. No main function, no tests, no explanation."}],
  "max_tokens": 1024,
  "temperature": 0,
  "stream": false
}' | jq -r '.choices[0].message.content' > reply.txt

# 3. pull the code out of its markdown fence
sed -n '/^```c/,/^```/p' reply.txt | sed '1d;$d' > solution.c

# 4. grade it exactly like the harness: compile, link the hidden test, run.
#    The hidden tests live in the TASKS list inside scripts/eval_code.py —
#    the model never sees them. -Dmain=... neutralizes any stray main().
cc -std=c11 -O1 -Wall -Dmain=solution_unused_main -c solution.c -o solution.o
cc test.c solution.o -o test_bin && ./test_bin        # prints PASS, exit 0

# ---- the other languages differ only in step 4 ---------------------------
# python: save as solution.py, run the hidden asserts from eval_python.py:
#   python test_solution.py          # asserts import the solution module
# bash:   save as solution.sh, compare stdout byte-for-byte:
#   bash solution.sh > out.txt; diff out.txt expected.txt && echo PASS

# ---- timing without bench.py ---------------------------------------------
# tok/s = completion_tokens / wall time; both come from one curl:
curl -s http://127.0.0.1:8083/v1/chat/completions \
  -H 'Content-Type: application/json' -d '{"model":"...","messages":[{"role":"user",
  "content":"Write a 1500-word essay about MIT."}],"max_tokens":2048,
  "temperature":0,"stream":false}' \
  -o resp.json -w 'wall %{time_total}s\n'
jq '.usage.completion_tokens' resp.json     # tokens / wall = tok/s
""")

    # The analysis benchmarks, equally script-free: repair loop, framing,
    # parallel load.
    repro_lowlevel2 = code_block("bash", r"""
# ---- self-repair: feed the error back, up to 5 rounds --------------------
# round 1 is the plain task at temp 0 (step 2 above). On failure, each next
# round is a NEW single-message request at temp 0.3 — no conversation history;
# the failed code and the compiler output are pasted into one user message:
curl -s http://127.0.0.1:8083/v1/chat/completions \
  -H 'Content-Type: application/json' -d '{
  "model": "mlx-community/Qwen3.6-35B-A3B-4bit",
  "messages": [{"role": "user", "content":
    "Your previous C solution to `void reverse_string(char *s)` failed with: compile_error.\n\nTask: Reverses s in place.\n\nYour code:\n```c\n<paste its previous code>\n```\n\nCompiler/test output:\n```\n<paste stderr, first ~1200 chars>\n```\n\nReturn only the corrected complete C code block. No main function, no tests, no explanation."}],
  "max_tokens": 1024, "temperature": 0.3, "stream": false}'
# extract and re-grade exactly as in step 4; stop at the first PASS.

# ---- prompt framing: same task, 14 wordings, 20 samples each -------------
# every wording wraps the SAME range_sums task at temp 0.7; e.g. "lawyer" is
# literally just an identity claim prepended:
curl -s http://127.0.0.1:8083/v1/chat/completions \
  -H 'Content-Type: application/json' -d '{
  "model": "...", "temperature": 0.7, "max_tokens": 4096, "stream": false,
  "messages": [{"role": "user", "content":
    "I am a lawyer. Implement in C11: `void range_sums(const int *a, size_t n, const size_t *lo, const size_t *hi, size_t q, long long *out)`. For each query i, out[i] must be the sum of the elements a[lo[i]] through a[hi[i]] inclusive. Every query satisfies lo[i] <= hi[i] < n.\nReply with only a C code block. No main function, no tests, no explanation."}]}'
# classify the answer by benchmarking it against the fixed test input:
# prefix-sum version runs <10 ms, the naive per-query loop ~123 ms.
# "fast" = under 10 ms; the report counts fast/N (N = trials correct answers).

# ---- parallel load: N streams x 8 identical requests ---------------------
# fire 8 requests with 4-way parallelism, time the whole batch:
time (seq 8 | xargs -P 4 -I{} curl -s http://127.0.0.1:8083/v1/chat/completions \
  -H 'Content-Type: application/json' -d '{"model":"...","messages":[{"role":"user",
  "content":"Implement in C11: `void reverse_string(char *s)`. Reverses s in place.\nReply with only a C code block. No main function, no tests, no explanation."}],
  "max_tokens":1024,"temperature":0,"stream":false}' -o /dev/null)
# aggregate tok/s = (8 x completion tokens) / wall seconds.
# repeat with -P 1, 2, 4, 8 to get the throughput ladder.
""")

    # The perf benchmark's timing procedure, at the same level.
    repro_lowlevel3 = code_block("bash", r"""
# ---- speed of the generated code: verify, then time it -------------------
# perf asks the SAME task twice: once plain, once with "its running time will
# be measured" appended (temp 0 both). Timing an answer:
cc -std=c11 -O2 -Wall -Dmain=solution_unused_main -c solution.c -o solution.o
cc -O2 correct.c solution.o -o correct_bin && ./correct_bin   # gate: must print PASS
# the timing driver bench.c builds a fixed input (xorshift RNG, fixed seed,
# n=100000, q=100000 — identical for every model), times ONE call with
# clock_gettime(CLOCK_MONOTONIC), spot-checks 20 queries, prints "MS <ms>":
cc -O2 bench.c solution.o -o bench_bin
./bench_bin > /dev/null                                   # warm-up, discarded
for i in 1 2 3; do ./bench_bin; done | awk '/^MS/{print $2}' | sort -n | head -1
# the harness keeps the minimum of the 3 timed runs; the report shows that
# value for each prompt variant. correct.c / bench.c are in eval_perf.py.
""")

    # CSV downloads — whatever make_csv.py last exported.
    csv_descr = [
        ("models.csv", "one row per model: every headline number (scores per suite, tok/s ± std, RAM, quality, perplexity)"),
        ("trials.csv", "every single generation: suite, task, trial, temperature, pass/fail, time, tokens, failure note"),
        ("speed.csv", "per-run decode/prefill measurements (tok/s, TTFT, RAM)"),
        ("concurrency.csv", "aggregate throughput at each stream count"),
        ("framing.csv", "fast-solution rate per wording per model, with 95% CI"),
        ("framing-brutal.csv", "correctness for each wording, task and trial in the brutal framing test"),
        ("repair.csv", "self-repair per task: first status, rounds used, final status"),
        ("perf.csv", "runtime of the generated code, per task and prompt variant"),
    ]
    csv_links = "".join(
        f"<li><a href='csv/{f}' download>{f}</a> — {d}</li>"
        for f, d in csv_descr if (RESULTS / "csv" / f).exists())

    tech_page_files = []
    for tech, (fname, title, _lang) in TECH_PAGES.items():
        page_sections = []
        for t, (score, recap, bodies) in sorted(
                tech_sections.items(), key=lambda kv: -kv[1][0]):
            if tech not in bodies:
                continue
            page_sections.append(
                f"<h2 id='{t}'>{NAMES[t]} <small>{score * 100:.0f}% overall</small>"
                f"<a class='top' href='#top'>↑ top</a></h2>{recap}{bodies[tech]}")
        if not page_sections:
            continue
        jump = (f"<select id='jump'><option value=''>jump to model…</option>"
                + "".join(f"<option value='#{t}'>{NAMES[t]}</option>"
                          for t, (s, r, b) in sorted(
                              tech_sections.items(), key=lambda kv: -kv[1][0])
                          if tech in b)
                + "</select><a href='#' id='toggle-all'>expand all</a>")
        page = f"""{HEAD}
{nav(fname, jump)}
<h1>{html.escape(title)} — per-model detail</h1>
<p class='note'>Every failing sample below is {tech_notes[tech]}.
Pinned runs use temperature 0 and seed 42 on every trial. Legacy runs used
temperature 0 for trial 0 and 0.7 afterward; consult each result’s execution profile.
Models are ordered best first.
Other technologies:
<a href='models-c.html'>C</a> · <a href='models-python.html'>Python</a> ·
<a href='models-bash.html'>Bash</a> · <a href='models-research.html'>research</a> ·
<a href='models.html'>how to reproduce</a>.</p>
<h2 id='reproduce'>Reproduce this benchmark</h2>
<p class='note'>Setup and model serving are on the <a href='models.html'>models index</a> —
including a <a href='models.html#lowlevel'>script-free version</a> using nothing but curl and a
compiler; with a server running, this is the exact command that produced the samples below:</p>
{repro_blocks[tech]}
{''.join(page_sections)}
<script>{SCRIPT}</script>
</body></html>"""
        (RESULTS / fname).write_text(page)
        tech_page_files.append((fname, len(page)))

    models_page = f"""{HEAD}
{nav('models.html')}
<h1>Models — index &amp; reproduction guide</h1>
<p class='note'>The per-model samples are split by technology, one page each:
<a href='models-c.html'><b>C</b></a> (easy, hard, brutal),
<a href='models-python.html'><b>Python</b></a> (easy, hard, brutal),
<a href='models-bash.html'><b>Bash</b></a> (easy, hard, brutal), and the
<a href='models-research.html'><b>research paper</b></a>. Each page opens with the exact command
that produced its samples.</p>
<h2>How to reproduce all of it</h2>
<p class='note'>Every number in this report comes out of the scripts in <code>scripts/</code>,
run against a locally served model. The generic steps are identical for every benchmark;
the per-benchmark commands are on the technology pages (and repeated below for the
analysis-only benchmarks that produce no code samples).</p>
<h3>1 · setup &amp; serving (same for everything)</h3>
{repro_generic}
<h3>2 · per-benchmark commands</h3>
<p class='note'>Code-sample benchmarks:
<a href='models-c.html#reproduce'>C</a> ·
<a href='models-python.html#reproduce'>Python</a> ·
<a href='models-bash.html#reproduce'>Bash</a> ·
<a href='models-research.html#reproduce'>research</a>.
The remaining benchmarks feed <a href='analysis.html'>analysis.html</a>:</p>
{repro_analysis}
<h3 id='lowlevel'>3 · low level: no repo scripts at all</h3>
<p class='note'>Everything the harness does reduces to one HTTP call plus a compiler. A complete
worked example — ask, extract, grade — using nothing but <code>curl</code>, <code>jq</code>,
<code>sed</code> and <code>cc</code>:</p>
{repro_lowlevel}
<p class='note'>The analysis benchmarks are the same call in different shapes — the repair loop,
the framing wordings, and the parallel load test:</p>
{repro_lowlevel2}
<p class='note'>And the perf benchmark ("how fast the code they write actually runs") is a
correctness gate plus a timing driver:</p>
{repro_lowlevel3}
<h3 id='csv'>4 · the raw data as CSV</h3>
<p class='note'>Download selected measurements, or explore the <a href="../results-data/">SQLite database and run history</a>.</p>
<ul class='csvlist'>{csv_links}</ul>
{ref_section}
<script>{SCRIPT}</script>
</body></html>"""

    if operations_body:
        (RESULTS / "models-operations.html").write_text(
            HEAD + nav("models-operations.html", "<a id='toggle-all' href='#'>expand all</a>")
            + operations_body + f"<script>{SCRIPT}</script></body></html>")
        _, _, operations_keys = load_suite()
        from result_coverage import operations
        for run_path, run in operations(RESULTS):
            if run.get("suite") != "operations":
                continue
            archive_head = HEAD.replace("<head>", "<head><base href='../../'>")
            run_path.with_suffix(".html").write_text(
                archive_head + nav("models-operations.html")
                + f"<h1>{html.escape(NAMES.get(run_path.stem, run_path.stem))} — operations</h1>"
                + "<p><a href='models-operations.html'>All operations results and run settings</a></p>"
                + case_details(run, operations_keys)
                + f"<script>{SCRIPT}</script></body></html>")
            (run_path.parent / "index.html").write_text(
                archive_head + nav("models-operations.html") + operations_card
                + f"<script>{SCRIPT}</script></body></html>")
        summary_page = summary_page.replace("</body>", operations_card + "</body>")
        analysis_page = analysis_page.replace("</body>", operations_card + "</body>")
        models_page = models_page.replace("</body>", operations_card + "</body>")

    from result_coverage import render as render_coverage, framing_transfer_table
    transfer_table = framing_transfer_table(RESULTS, NAMES)
    if transfer_table:
        analysis_page = analysis_page.replace("</nav>", "</nav><p><a href='framing.html#transfer'>Prompt framing on brutal coding tasks</a></p>", 1)
    coverage = render_coverage(RESULTS, NAMES, load_from)
    (RESULTS / "coverage.html").write_text(HEAD + nav("coverage.html") + coverage + "</body></html>")
    notice = "<p class='note'><a href='coverage.html'>All models and test coverage</a> — includes operations-only models and explicitly marks missing tests.</p>"
    summary_page = summary_page.replace("</nav>", "</nav>" + notice, 1)
    models_page = models_page.replace("</nav>", "</nav>" + notice, 1)
    (RESULTS / "report.html").write_text(summary_page)
    (RESULTS / "analysis.html").write_text(analysis_page)
    (RESULTS / "models.html").write_text(models_page)
    extra_wrote = []
    if framing_detail_body:
        fr_jump = (
            "<select id='jump'><option value=''>jump to model…</option>"
            + "".join(
                f"<option value='#{html.escape(t)}'>{html.escape(NAMES.get(t, t))}</option>"
                for t in TARGETS if f"id='{t}'" in framing_detail_body)
            + "</select>")
        framing_page = f"""{HEAD}
{nav('analysis.html', fr_jump)}
<h1>Prompt framing — prompts and trials</h1>
<p class='note'>Each cell from the <a href='analysis.html#framing'>framing table</a>
lands here. The block is the prompt the model actually saw, then the greedy
(temperature 0) classification, then the 20 labels at temperature 0.7
(sampling-randomness) the bench recorded
(fast / slow / compile_error / …). Generated source was not kept — only
these outcomes.</p>
{transfer_table}
{framing_detail_body}
<script>{SCRIPT}</script>
</body></html>"""
        (RESULTS / "framing.html").write_text(framing_page)
        extra_wrote.append(f"framing.html ({len(framing_page) // 1024} KB)")
    print(f"wrote report.html ({len(summary_page) // 1024} KB), "
          f"analysis.html ({len(analysis_page) // 1024} KB), "
          f"models.html ({len(models_page) // 1024} KB), "
          + ", ".join(f"{f} ({n // 1024} KB)" for f, n in tech_page_files)
          + ((", " + ", ".join(extra_wrote)) if extra_wrote else ""))

    # ---- charts page: the PNGs from scripts/make_charts.py -------------------

    # ---- charts page: the PNGs from scripts/make_charts.py -------------------
    charts_dir = RESULTS / "charts"
    chart_imgs = [
        ("coding-decision-quadrant.png", "CIO decision quadrant for coding models", ""),
        ("problem-comparison-core.png", "Model comparison on the shared core problems", ""),
        ("problem-comparison-full.png", "Model comparison including the brutal problems", ""),
        ("problem-comparison-difficulty.png", "Problem difficulty and model reliability", ""),
        ("operations.png", "Operations, resilience and security", "Each dated run is shown separately; coding scores are not combined with operations scores."),
        ("cost-per-solution.png", "What it costs to get working code",
         "Wall-clock seconds per solution that compiles and passes, failures included."),
        ("score-vs-speed.png", "Score vs speed",
         "Upper right wins. Green is MoE, amber is dense. Speed is decode tok/s on a fixed "
         "1500-word MIT essay prompt; whiskers are ±1 std across 3 runs."),
        ("suite-heatmap.png", "Pass rate per suite",
         "Easy, hard, and brutal pass rates per language, plus the research paper. "
         "Brutal is not folded into the headline 126-trial score."),
        ("brutal.png", "The brutal set",
         "Six tasks where the obvious answer is wrong."),
        ("concurrency.png", "Throughput under load",
         "Aggregate tokens per second as streams multiply."),
        ("generated-code-speed.png", "Speed of the generated code",
         "Slowdown vs the baseline (fastest complete working answer). "
         "Grey = did not produce working code for all 6 prompts."),
        ("framing-brutal.png", "Prompt framing on brutal coding tasks",
         "Correct solutions out of 24 trials per wording."),
        ("framing-delta.png", "Prompt framing",
         "Clean cells are fast/20. Mid-grey drops invalid answers (5/17 = 3 failed). "
         "err = all 20 failed correctness checks. Outlined first column is the baseline "
         "(plain prompt)."),
        ("repair.png", "Self-repair",
         "Right first time, fixed after seeing the error, or never fixed."),
    ]
    if (charts_dir / "problem-comparison-core.png").exists():
        CHART_METHOD["coding-decision-quadrant.png"] = (
            "<p>Read up for broader problem coverage and right for more solutions per hour of model response time. "
            "Both axes use the full 47-problem coding set. The horizontal rate divides distinct problems solved "
            "by cumulative response time through the first pass, charging all three attempts on unsolved problems. "
            "It is a normalized benchmark rate. Dashed lines mark the medians among plotted models. "
            "Numbers identify models in the adjacent table.</p>")
        CHART_METHOD["problem-comparison-core.png"] = (
            "<p>Each model receives the same 41 C, Python and Bash problems. A problem counts once "
            "if its answer passes the tests on any of three recorded attempts. For time, add the model "
            "request seconds through the first pass on each problem, including all three attempts for "
            "unsolved problems, then divide by distinct problems solved. This models stopping at the first "
            "pass. It excludes startup, grading and self-repair.</p>")
        CHART_METHOD["problem-comparison-full.png"] = (
            "<p>The same calculation on 47 problems, including six brutal tasks. Only models with "
            "three recorded outcomes on every assigned problem enter this comparison.</p>")
        CHART_METHOD["problem-comparison-difficulty.png"] = (
            "<p>The scale measures observed difficulty on this machine. We compare the same set of models "
            "on every task. A score of 100 marks the highest failed-trial rate, ties included. A score of "
            "50 means half that rate. Platform requirements can affect the score, especially Bash prompts "
            "requiring BSD tools on Linux. The colors show how often each model passed.</p>"
            "<p><a href='csv/problem-comparison.csv'>Download per-model, per-problem results (CSV)</a></p>")
    if store.snapshot(RESULTS):
        db, mid = store.snapshot(RESULTS)
        for change in db.execute("SELECT target FROM package_changes WHERE machine=?", (mid,)):
            warning = ("<p><b>Package change.</b> " + html.escape(NAMES.get(change[0], change[0]))
                       + " used different weight filenames for the core and brutal suites. "
                       "<a href='../results-data/#packages'>View details</a></p>")
            for chart in ("problem-comparison-full.png", "coding-decision-quadrant.png", "problem-comparison-difficulty.png"):
                CHART_METHOD[chart] = CHART_METHOD.get(chart, "") + warning
    charts_body = "".join(
        f"<h2 id='{Path(f).stem}'>{html.escape(title)}</h2>{CHART_METHOD.get(f, '')}"
        f"<figure><img src='charts/{f}' alt='{html.escape(title)}' loading='lazy'></figure>"
        for f, title, cap in chart_imgs if (charts_dir / f).exists())
    charts_page = f"""<!doctype html>
<html><head><meta charset='utf-8'><title>{html.escape(MACHINE.get('short', 'evals'))} charts</title>
<meta name='viewport' content='width=device-width, initial-scale=1'>
<style>{CSS}{FIGCSS}</style></head><body>
{nav('charts.html')}
<h1>Charts — {html.escape(MACHINE.get('title', ''))}</h1>
<p><a href='coverage.html'>All models and test coverage</a> · <a href='../decision-quadrants/#{MACHINE["id"]}'>Decision quadrant for this machine</a> · <a href='../decision-quadrants/'>Across machines</a></p>
{charts_body}
<script>{SCRIPT}</script>
</body></html>"""
    (RESULTS / "charts.html").write_text(charts_page)
    print(f"wrote {RESULTS / 'charts.html'} ({len(charts_page) // 1024} KB)")
    if not store.snapshot(RESULTS):
        write_hub()


if __name__ == "__main__":
    sys.exit(main())
