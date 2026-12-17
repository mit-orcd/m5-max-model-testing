# m5-max-model-testing

Benchmark local language models on your own hardware. Measure generation speed, run generated code against hidden tests, and see whether a model can diagnose system problems from logs. The suite scores answers with code and recorded evidence.

[Browse machine results](https://mit-orcd.github.io/m5-max-model-testing/) · [Compare models](https://mit-orcd.github.io/m5-max-model-testing/compare.html) · [Results database and history](docs/results-data/index.html) · [Explore the prompts](https://mit-orcd.github.io/m5-max-model-testing/prompt-catalogue.html)

[Response budgets, accuracy and recovered answers](https://mit-orcd.github.io/m5-max-model-testing/v1/budgets.html) · Correct answers above 4,096 tokens still count.

[V3 coding sessions on AMD](https://mit-orcd.github.io/m5-max-model-testing/v3/agent.html) tracks how many problems each model solves immediately or after feedback.

[Version 3 · Input robustness](https://mit-orcd.github.io/m5-max-model-testing/v3/) compares historical answers with stricter coding tests. [Inspect the fixtures and reproduce a replay](docs/benchmark-v3.md).

The quick start below reproduces [Version 1](https://mit-orcd.github.io/m5-max-model-testing/v1/), including the original machine comparisons and historical grades.

Older results use different server builds, context sizes and slot counts. Rankings are provisional. Check the recorded settings when comparing runs.

## Quick start

**1. Set up a fresh checkout.** You need Git, Python 3, Bash, a C compiler (`cc`), and enough memory for the model you choose. Run the examples from the repository root.

```bash
git clone https://github.com/mit-orcd/m5-max-model-testing.git
cd m5-max-model-testing
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/serve.py list
```

**2. Choose one target.** A target is the short name the runners use for a model and serving configuration. Here `gptoss` is an example. Check which runtime and weights your target needs, install that runtime and obtain those weights. For GGUF targets, set `MODELS_DIR` to the directory containing the matching file. The Python requirements cover the benchmark tools. [Runtime setup notes](#runtime-setup-notes)

```bash
export TARGET=gptoss
python scripts/serve.py field "$TARGET" runtime
python scripts/serve.py field "$TARGET" serve_model
```

**3. Start the model in this terminal.** Leave it running until the tests finish. For an Ollama target, use the Ollama daemon with the selected model installed.

```bash
unset PORT
python scripts/serve.py exec "$TARGET"
```

**4. Run a first test in a second terminal.** From the same checkout, activate the environment and select the same target. Once the server is ready, these commands print speed measurements and a C correctness score.

```bash
source .venv/bin/activate
export TARGET=gptoss
python scripts/bench.py --target "$TARGET" --case both --trials 1
python scripts/eval_code.py --target "$TARGET" --set easy --trials 1
```

`--case both` runs two speed measurements, **decode** (generating output) and **prefill** (processing input, where supported). `bench.py` defaults to a 1,200-second request timeout so slow models can respond and a stalled connection eventually stops. Override it on that command with `--timeout SECONDS`. An entire model run can take substantially longer. [Timeout details](docs/testing-explained.md#request-timeouts)

## Run new coding tests as three-round sessions

Use this profile for new coding comparisons. Each of the 124 V3 problems starts with a fresh prompt. The model submits a solution, sees grader feedback if it fails, and gets up to two chances to fix it. A pass ends the session. A solution that passes in round two counts as one solved problem. Its time includes both attempts.

With a running llama.cpp server, set the model name to the exact served ID and the context to the server's per-request capacity. Use a fresh output file for each model and set of weights.

```bash
docker build -f scripts/v2/Dockerfile -t m5-v2-grader:2 .
PYTHONPATH=scripts python -m v3.agent --machine "$(hostname)" \
  --base http://127.0.0.1:8080/v1 --model "$MODEL_ID" --context 65536 \
  --output "agent-results/$TARGET.json"
```

Add `--task quality-code` and use a separate output file for a single problem. Rerun the same command to resume after an interruption. [Read the scoring and feedback rules](docs/benchmark-v3.md#live-coding-sessions).

## Reproduce the full V1 benchmark suite

V1 coding trials start independently. Its separate self-repair test allows five rounds. Keep both historical settings when reproducing the published comparisons.

Use one fresh checkout per machine and run, with one model server active at a time. Run the following in the second terminal using Bash. The checkout ships with a `results` link into the published data. Replace that link locally so the evaluators write to a fresh directory.

```bash
if [ -L results ]; then unlink results; fi
mkdir results
RUN_DATE=$(date +%F)
mkdir -p results/failures "results/operations/$RUN_DATE"
git rev-parse HEAD > results/revision.txt
```

### Speed, quality, coding and research

Keep the server from the quick start running. These commands save the full evaluator output. Some evaluators include progress lines before the final JSON array. Check each command's exit status and review transport errors before submitting scores.

```bash
for spec in 'both speed' 'quality quality'; do
  read -r mode suite <<< "$spec"
  python scripts/bench.py --target "$TARGET" --case "$mode" --trials 3 --json > "results/$TARGET-$suite.json"
done

for spec in 'code c ceval chard' 'python python python pyhard' 'bash bash bash shhard'; do
  read -r runner lang easy hard <<< "$spec"
  for level in easy hard brutal; do
    case "$level" in
      easy) suite=$easy ;;
      hard) suite=$hard ;;
      brutal) suite=brutal-$lang ;;
    esac
    python "scripts/eval_$runner.py" --target "$TARGET" --set "$level" --trials 3 \
      --timeout 1200 --dump-failures results/failures --json > "results/$TARGET-$suite.json"
  done
  suite=repair
  if [ "$lang" != c ]; then suite=repair-$lang; fi
  python scripts/eval_repair.py --target "$TARGET" --lang "$lang" --set all \
    --max-rounds 5 --timeout 1200 --json > "results/$TARGET-$suite.json"
done

python scripts/eval_research.py --target "$TARGET" --trials 3 --timeout 1200 \
  --dump-failures results/failures --json > "results/$TARGET-research.json"
```

### Operations, prompt framing and generated-code performance

Operations tests diagnose incidents, security exposures, reliability risks and trends using synthetic evidence. The framing tests repeat tasks under different wording. The performance test measures the code the model produces. These runners save their own result files under `results/`.

```bash
python scripts/eval_operations.py --target "$TARGET" --timeout 1200 --seed 42 \
  --max-tokens 4096 --output "results/operations/$RUN_DATE/$TARGET.json"
python scripts/eval_framing.py --target "$TARGET" --trials 20
python scripts/eval_framing_brutal.py --target "$TARGET" --trials 4
python scripts/eval_perf.py --target "$TARGET" --trials 3 --dump-code results/failures-perf
```

### Concurrent requests and perplexity

For concurrency, configure the server for parallel requests and record its slot count. For a llama.cpp target, stop the server with Ctrl-C in the first terminal and restart it with `LLAMA_PARALLEL=8 python scripts/serve.py exec "$TARGET"`. In the second terminal, run the concurrency benchmark. Then stop the server to free memory and run perplexity with the matching model and corpus.

```bash
python scripts/bench_concurrent.py --target "$TARGET"
# After stopping the server:
scripts/perplexity.sh "$TARGET" 50 > "results/$TARGET-perplexity.txt" 2>&1
```

Perplexity needs the MLX perplexity tool and compatible weights on macOS, or `llama-perplexity`, a GGUF file and WikiText-2 on Linux. Set `PPL_CORPUS` on Linux to select the corpus file. Record unsupported suites as skipped with the reason. [Perplexity runner](scripts/perplexity.sh)

### Comparable runs across machines

For GGUF comparisons, use the same model file and quantization on each machine. Stop the quick-start server first. Set `MODELS_DIR` and `PINNED_SERVER_BIN` to your weights directory and compatible llama-server executable, then run:

```bash
bash scripts/run-pinned.sh "$TARGET"
```

This runner starts and stops its own server, uses one slot, 16,384 tokens of context, temperature 0 and seed 42 by default. It saves speed, research and easy/hard C, Python and Bash results under `results/pinned/`. It validates existing files before resuming. The other suites above have their own settings. The older `scripts/run-all-benchmarks.sh` covers speed, quality, C and perplexity only.

### Check your saved results

Run this from the same checkout to create a local SQLite index. The pinned runner also does this after a successful run.

```bash
python scripts/results_db.py --local results --output local-results.sqlite
```

The index only reads the supplied directory. It labels an unregistered machine `local`. Review the `run_history` view for all runs and `missing_tests` for missing or ineligible comparisons. A gap can mean a different profile or an optional suite. Check the evidence before rerunning a test.

## Contribute results

**Prefer a pull request.** Include the raw output and enough information for someone else to reproduce it. Add a short `results/run-notes.md` with the machine and accelerator, memory, OS, model identifier and revision, quantization, runtime build, server command, trial counts, and any skipped or interrupted tests. Include the saved benchmark revision, failure samples and settings alongside the scores.

On a branch in your fork, copy the new files into the matching `docs/results*/` directory, preserving subdirectories. For a new machine, use a distinct `docs/results-<machine>/` directory and identify it in the PR so it can be added to the reports. If a filename already exists, keep the rerun separate and identify the previous run in the PR. Stage only the intended result files and notes. Leave the temporary local change to the `results` symlink out of the PR.

**An archive works too.** From the checkout used above, package the fresh results directory and send the archive to the maintainers. Model weights and virtual environments are unnecessary.

```bash
tar -czf "benchmark-results-$TARGET.tar.gz" results/
```

## Rebuild the published reports

The raw results in Git are the source of record. Contributors only need to send the raw files and run notes. Maintainers can rebuild the SQLite snapshot, machine galleries, CSVs, comparison pages and decision quadrants with one command. No models or running servers are needed.

```bash
python scripts/publish_results.py
```

The publisher stages the build, checks the scores and trial exports, and writes the generated site under `docs/`. Review the Git diff before publishing. The standalone report scripts remain available for previews. For an index alone, run `python scripts/results_db.py`.

- [Download the SQLite snapshot](docs/results-data/results.sqlite.gz) and decompress it before opening.
- [Run history](docs/results-data/history.csv) · [Coding trends](docs/results-data/coding-history.csv) · [Coverage gaps](docs/results-data/missing.csv)
- [Selection rules, timestamps and example queries](docs/results-database.md)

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

## Runtime setup notes

- [Apple Silicon setup and serving notes](START-HERE.md) cover the MLX stack. Install the package for the selected runtime in the active environment (`mlx-lm` or `mlx-vlm`).
- [Linux benchmark notes](docs/benchmarks-linux.md) describe the CUDA setup. The [Linux setup script](scripts/linux-setup.sh) targets a specific distribution and GPU configuration. Inspect its paths and build flags before using it on another system.
- [Strix Halo setup](scripts/linux-setup-strix.sh) documents the Radeon configuration. For llama.cpp, point `LLAMA_SERVER_BIN` or, for fork targets, `LLAMA_K2_SERVER_BIN` at your compatible executable.
- [Operations benchmark](docs/operations-benchmark.md) describes the cases, evidence and scoring. [Testing details](docs/testing-explained.md) explain the coding harnesses and request timeouts.
