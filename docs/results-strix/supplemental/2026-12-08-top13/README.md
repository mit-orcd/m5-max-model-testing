# AMD top 13 coverage run

The ranking was frozen from the AMD coding results at commit `761a9b3`. The model manifest records each revision and weight checksum. The evaluator scripts used that same repository commit.

Brutal prompt framing uses six tasks, four conditions and four samples per task. Each condition uses the same four seeds (42 through 45) at temperature 0.7. Basic quality uses six probes with three trials each (18 total). The first trial uses temperature 0.0 and the other two use 0.7. Laguna-S concurrency uses eight server slots with 16,384 tokens per slot. Perplexity uses 50 chunks of the WikiText-2 raw test split, context 512 and seed 0. The result logs include the corpus checksum.

[AMD top 13 coverage](https://mit-orcd.github.io/m5-max-model-testing/results-strix/coverage.html#top13)

The December 9 completions used the mapped-weight recovery configuration with bounded GPU offload and the prompt cache disabled. The saved JSON records the exact command, server fingerprint, and model revision.

| Model | Quality evidence | Brutal framing evidence |
| --- | --- | --- |
| nemotron-3-super 120B | [18/18](../../pinned/nemotron3-quality.json) | [Per-trial outcomes](../../framing-brutal/nemotron3-framing-brutal.json) |
| glm-4.7-flash | [16/18](../../pinned/glm-flash-quality.json) | [Per-trial outcomes](../../framing-brutal/glm-flash-framing-brutal.json) |
| laguna-xs.2 | [18/18](../../pinned/laguna-quality.json) | [Per-trial outcomes](../../framing-brutal/laguna-framing-brutal.json) |

The quality counts match the recorded replies and the run log. GLM returned fenced JSON on two trials where the probe required a bare JSON object. Each framing file contains 96 outcomes and matches its final checkpoint.

## December 10 Qwen framing continuation

The sequential run resumed the two existing checkpoints with their original trial identities, sample seeds, scorer and 1,200-second request timeout.

- Qwen3.8 Flash Next 125B used the mapped recovery profile with six GPU layers and 39 outcomes already saved. [Starting checkpoint](qwen38flash-framing-start-checkpoint.json) · [Framing outcomes and server command](../../framing-brutal/qwen38flash-framing-brutal.json)
- Qwen3.8 27B used the lean mapped profile with six GPU layers, repacking disabled and prompt cache disabled. It started with 24 saved outcomes. [Starting checkpoint](qwen27-framing-start-checkpoint.json) · [Framing outcomes and server command](../../framing-brutal/qwen27-framing-brutal.json)

[Continuation launcher](resume-qwen-dec10.py)
