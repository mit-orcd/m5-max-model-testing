# m5-max-model-testing

> **Experimental.** The pages and scores under `docs/` are an unfinished local bench. Older runs used different servers, context sizes, and slot counts. A shared-profile rerun (one slot, 16384 context, temperature 0, seed 42) is still in progress, and the hub and compare pages have not been rebuilt from it. Matched runs still differ by GPU backend, compiler, shell, and Python. Treat any ranking as provisional.

Local LLM benchmarking for agentic coding. Scores are machine-verified (compile + hidden tests, no LLM judge).

- **macOS:** MLX on Apple Silicon (this repo’s original target: M5 Max, 128 GB).
- **Linux:** llama.cpp CUDA / vLLM / SGLang / Ollama on NVIDIA. Baseline: [docs/benchmarks-linux.md](docs/benchmarks-linux.md) (RTX 6000 Pro Workstation 96 GB). Not ROCm.

**Mac deployed:** gpt-oss-20b — 83.3 tok/s, 43/48 C, 11.7 GB, 19/19 one-shot self-repair.
**Mac most accurate:** qwen3.8-flash-next 125B — 46/48 C, 24/24 Python, 19/19 self-repair, 33.5 tok/s.

## How the testing works

[View all workflow diagrams on GitHub Pages](https://mit-orcd.github.io/m5-max-model-testing/how-testing-works.html).

[Browse the full prompt catalogue](https://mit-orcd.github.io/m5-max-model-testing/prompt-catalogue.html) — one searchable catalogue shared by all machines, with complete prompts, scoring-source links, repair templates and recorded examples. Download it as [plain text](https://mit-orcd.github.io/m5-max-model-testing/prompt-catalogue.txt) or [Markdown](https://mit-orcd.github.io/m5-max-model-testing/prompt-catalogue.md). It is generated from the evaluator sources whenever reports are rebuilt; regenerate it alone with `python scripts/make_prompt_catalogue.py`.

We give models the same tasks, check their answers, and publish the evidence behind their scores.

![How we compare AI models](docs/diagrams/friendly-01-overview.svg)

### Can a model fix its own mistakes?

![How self-repair testing works](docs/diagrams/friendly-02-self-repair.svg)

### Can it identify system problems?

![How system analysis testing works](docs/diagrams/friendly-03-operations.svg)

### How does C code without `main()` run?

The model writes the function. The benchmark compiles it into an object file, then links it with a test program that supplies `main()`.

![How C functions compile and link with the test program](docs/diagrams/technical-01-c-compilation.svg)

### How do we check the answers?

The test program calls the function with controlled inputs and compares its output with known answers. Compiling successfully is only the first step.

![How controlled inputs and expected answers are checked](docs/diagrams/technical-02-controlled-inputs.svg)

For the implementation details, see [how code is compiled and checked](docs/testing-explained.md):
where `main()` comes from, where controlled inputs and expected answers live, and why compiling successfully is only the first step.

## Quick start

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

**Mac**

```bash
.venv/bin/pip install mlx-lm mlx-vlm
.venv/bin/python scripts/serve.py exec gptoss &  # benchmark endpoint on :8083
.venv/bin/python scripts/bench.py --target gptoss --case both --trials 2
.venv/bin/python scripts/eval_code.py --target gptoss --trials 1 --json
# full sweep: scripts/run-all-benchmarks.sh
```

**Linux (NVIDIA CUDA)** — `scripts/linux-setup.sh` is Rocky/EL10, writes under `/home`, builds for Blackwell (`sm_120`). On Ubuntu set `MODELS_DIR`/`HF_HOME`, install gcc/cmake/ninja/CUDA yourself, and change `CMAKE_CUDA_ARCHITECTURES` to your GPU.

```bash
export MODELS_DIR=$HOME/models HF_HOME=$HOME/hf
scripts/linux-setup.sh                 # add --with-vllm for vLLM pairs; scripts/linux-sglang-setup.sh for SGLang
scripts/download-models.sh scripts/models-linux.txt   # ~200 GB; or edit the list down to gpt-oss
export LLAMA_SERVER_BIN=$HOME/llama.cpp/build/bin/llama-server   # wherever it built
.venv/bin/python scripts/serve.py exec gptoss &  # benchmark endpoint on :8083
.venv/bin/python scripts/bench.py --target gptoss --case both --trials 2
.venv/bin/python scripts/eval_code.py --target gptoss --trials 1 --json
# full sweep: scripts/run-all-benchmarks.sh
```

Set `HF_TOKEN` or Hugging Face downloads crawl. Linux tok/s is not comparable to the Mac; quality rankings are.

## Request timeout

`python scripts/bench.py` defaults to `--timeout 1200` (**20 minutes**), matching the current AMD sweep. Override it with `--timeout SECONDS` when needed. It prevents a stalled request from waiting indefinitely while allowing slow models and long prompt processing more time than the old three-minute default.

This is an HTTP read/write/pool timeout, not a time budget for an entire model or suite. A streaming response can run longer while data continues arriving; connection establishment still has a separate five-second timeout. Generated-code execution and server-startup probes have their own limits. See [timeout details](docs/testing-explained.md#request-timeouts).

## Docs

- [`docs/operations-benchmark.md`](docs/operations-benchmark.md) — log analysis, vulnerabilities, resilience and reliability: 48 synthetic evidence cases with deterministic scoring
- [`docs/index.html`](docs/index.html) — hub: machines first
- [`docs/compare.html`](docs/compare.html) — same model + same tests across machines
- `docs/results/report.html` — M5 Max report · `docs/results-linux/report.html` — RTX 6000 Pro Workstation
- `docs/benchmarks.md` — Mac writeup · `docs/benchmarks-linux.md` — Linux writeup
- `START-HERE.md` — Mac live stack and gotchas
- `scripts/run-all-benchmarks.sh` — speed + quality + C + perplexity (platform-detected)
- `scripts/run-linux-missing.sh` — remaining Linux suites (Python/Bash/hard/repair/…)
