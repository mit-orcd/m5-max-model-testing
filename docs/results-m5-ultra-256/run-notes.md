# Run notes: Apple M5 Ultra, Mac Studio, 256 GB (`m5-ultra-256`)

Repo: mit-orcd/m5-max-model-testing @ 3e69f53b5757c43566204a77c01bbb1fb57e9194 (1200 s default timeout included).
Runs 2026-12-07 to 2026-12-08. Targets: gptoss, qwen27, gemma, coder-next, gptoss120, qwen35-122b.

## Machine
- Mac Studio, Apple M5 Ultra: 36-core CPU (12 Super + 24 Performance), 80-core GPU, 256 GB unified memory.
- macOS 27.0 (26A428). Apple clang 21.0.0 (clang-2100.3.34.2).
- Python 3.14.7 (Homebrew), mlx 0.32.5, mlx-lm 0.32.2, mlx-vlm 0.8.4, transformers 5.27.0, huggingface_hub 2.6.0.
- bash 5.3.20 (Homebrew) first on PATH for the pinned runs and the qwen35-122b MLX run; the other MLX runs used /bin/bash 3.2 (see harness notes).
- One model server at a time; nothing else loaded on the box during the runs.

## Two passes, kept apart
1. **Pinned llama.cpp pass** (`scripts/run-pinned.sh`, results in `pinned/`). This is the pass that matches the published M5 Max rows and the only one `make_report.comparable_run()` accepts: pinned, seed 42, gnu11, one slot, 16384 context, temperature 0, `reasoning_effort=none`.
   - llama.cpp mainline tag b13057, commit 05446fd8bd13905421743c10e7311f5915ca9501 (`llama-server --version`: 1.1.1-dev, build 1, commit 05446fd), Metal, AppleClang 21.0.0, Release, built on this machine. The published M5 Max rows used b10671-35999d101, so the two builds differ.
   - `PINNED_SERVER_BIN=~/erb/llama.cpp/build/bin/llama-server`, `MODELS_DIR=~/models`, `-ngl 99 -c 16384 --parallel 1 --flash-attn on --jinja`.
   - GGUFs: gpt-oss-20b-MXFP4 (ggml-org), Qwen3.8-27B-Q4_K_M (bartowski), gemma-4-26B-A4B-it-UD-Q4_K_M (unsloth), Qwen3-Coder-Next-Q4_K_M (unsloth), gpt-oss-120b-MXFP4 (ggml-org), Qwen3.5-122B-A10B Q4_K_M, 3 shards (unsloth).
   - Suites: C/Python/Bash easy+hard, research, speed; 3 trials each. Wall time per target 3.5 to 10 min.
2. **MLX pass** (unpinned, results in the top level of this directory, as for the published M5 Max MLX rows): `mlx_lm.server --max-tokens 16384 --prompt-cache-size 0` (`mlx_vlm.server --max-kv-size 65536` for qwen27, plain `mlx_vlm.server` for qwen35-122b), temperature 0 on trial 0 and 0.7 on trials 1-2, no seed, 1200 s timeouts on every evaluator call. Suites: concurrency 1-16, generated-code perf, framing (20 trials), speed, quality, C/Python/Bash easy+hard, brutal x3, repair x3, research, framing-brutal, operations, WikiText perplexity (`mlx_lm.perplexity`, 50 samples).
   - MLX weights: mlx-community gpt-oss-20b-MXFP4-Q8, gemma-4-26b-a4b-it-4bit, Qwen3.8-27B-4bit, Qwen3-Coder-Next-4bit, gpt-oss-120b-MXFP4-Q8, Qwen3.5-122B-A10B-4bit.
   - The WikiText perplexity numbers in `csv/models.csv` come from MLX weights, not from the GGUFs, so they are not comparable with perplexities from `llama-perplexity`.
   - The `stack` column in the MLX-only table is labelled `llama.cpp` by the report generator; the rows are MLX.

## Harness notes
- `BENCH_PINNED=1` plus an MLX server returns 404 on every request that sends the llama.cpp alias as the model id (mlx-lm 0.32.2 honours the field), so the MLX pass is unpinned.
- `run-all-missing.sh` never runs `eval_operations.py` or `eval_framing_brutal.py`; run as extra steps. It also passes 600/900 s timeouts that were raised to 1200 s in a local copy (not committed).
- `has_local_weights` uses `find` without `-L`; huggingface_hub 2.x blobs are symlinks.
- `"${extra[@]}"` on an empty array aborts under `set -u` with macOS /bin/bash 3.2 (`run-pinned.sh:75`, and `serve_mlx` for qwen35-122b). Fixed here by putting Homebrew bash 5.3.20 first on PATH.
- `perplexity.sh` fetches missing MLX weights from the Hub when they are not on disk.
- `results/` was repointed to `docs/results-m5-ultra-256` during the runs and restored before commit.

## Skipped or incomplete
- Concurrency levels follow `run-all-missing.sh`: 1,2,4,8,12,16 (1,2,4 for qwen35-122b).
- The qwen35-122b MLX run was started twice: the first attempt died at server start on the bash 3.2 bug (1 s, no results written); the weights were then refetched and the target rerun in full.
- Nothing skipped. Pinned runs have no concurrency, framing, brutal, repair, quality or operations suites (the pinned runner does not include them).
