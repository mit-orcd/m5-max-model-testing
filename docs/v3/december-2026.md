# AMD V3 coding sessions · December 20, 2026

Paused at 16:03 EST for a January 2027 restart. The queue, continuation helper, campaign inference server and automatic publisher were stopped. No automatic restart is scheduled. The last graded round ended at 21:02:43 UTC. A request cancelled during shutdown has no recorded grade.

[Dashboard](https://mit-orcd.github.io/m5-max-model-testing/v3/agent.html) · [Session CSV](agent-sessions.csv) · [Queue state](../../data/v3/amd/status.json) · [Raw evidence](../../data/v3/amd) · [Method](../benchmark-v3.md#live-coding-sessions)

## Checkpoint

- **3,596 of 5,208 problems finished (69.0%)**. There are 1,612 left, including two partially attempted problems. A problem closes on a pass or after three rounds.
- **27 full suites**, six partially tested models and nine models with no graded rounds. The 7,554 saved rounds include four rounds from open sessions. Those sessions are excluded from the charts until closed.
- Across completed suites, 1,299 problems passed immediately, 328 more passed on the second attempt and 82 more on the third. Time per solution includes unsuccessful attempts and grading.
- Qwen 3.8 27B solved the most problems (92). Qwen 4 35B had the lowest time per solution among models with solves (20.9 seconds, 86 solved). Aya Expanse recorded zero passes despite 372 nonempty submissions. Review its output format and grader feedback before interpreting that result.
- The publisher lost Python dependencies after the 2,745-problem checkpoint. This rebuild adds 851 finished problems. The machine also had an independent inference server at shutdown. Check for overlap before using timing differences for capacity planning.

## January work list

| Target | Finished | Solved | Left | Next action |
|---|---:|---:|---:|---|
| qwen35-122b | 94 | 61 | 30 | Resume first using the retained three shards. Repeat the interrupted request. |
| gptoss120 | 85 | 60 | 39 | Docker memory failure. Resume sql-availability at round 3. |
| laguna-s | 34 | 27 | 90 | Docker memory failure. Resume bash-count_matches at round 3. |
| inkling2-mini | 24 | 9 | 100 | Read timeout. Check the chat template and reasoning settings. 37 of 54 rounds reached the length limit with empty output. |
| mistral-medium35 | 6 | 6 | 118 | Docker memory failure. Keep partial results out of the full comparison. |
| devstral2-123b | 5 | 4 | 119 | Docker memory failure. Verify grader headroom while the model is loaded. |
| coder-next | 0 | 0 | 124 | Vulkan device lost at model load. Check the runtime before retrying. |

Eight untouched targets remain queued for 124 problems each — nemotron3, aya, coder, deepseek-32b, katcoder, mistral-small4, ornith and qwen36-35b.

## Restart procedure

1. Wait for approval in January. Check the AMD host for other GPU jobs and verify free RAM, disk space and Docker health. About 45 GiB of disk was free at pause. Finish the cached Qwen run before staging large downloads. Preserve the weights until the run and its backup are verified.
2. Restore the campaign from the AMD checkpoint if needed. Verify the four pinned manifests cover all 42 targets, and compare the saved JSON and metadata against this commit. Keep the original V3 runner revision `3010275`, image digest, weights, server options and model IDs. Rebuild the local index with `python scripts/results_db.py`. Confirm 3,596 closed sessions and two open sessions.
3. Use the existing evidence directory and the same per-model output paths. The runner resumes after the last saved grade. Skip every file with a verified complete summary. Preserve previous rounds. Record changed templates, weights, runtime or grading configurations as new runs. Check memory with an isolated grading probe before continuing the affected models.
4. Restore the publisher in a durable Python environment with the repository dependencies. Check its checkout against the current main branch, run all tests and rebuild through `python scripts/publish_results.py`. Verify the dashboard, CSV and SQLite totals agree after the first resumed checkpoint. Re-enable a single automatic publisher only when that check succeeds.

## Completed models

| Model ID | First pass | Fixed in round 2 | Fixed in round 3 | Solved / 124 | Seconds per solution |
|---|---:|---:|---:|---:|---:|
| qwen27 | 80 | 10 | 2 | 92 | 43.6 |
| qwen4-35b | 58 | 16 | 12 | 86 | 20.9 |
| gemma31 | 72 | 10 | 4 | 86 | 61.7 |
| qwen38flash | 79 | 6 | 1 | 86 | 74.3 |
| qwen36-27b | 77 | 8 | 0 | 85 | 61.3 |
| flint11 | 21 | 52 | 8 | 81 | 150.3 |
| gemma | 65 | 10 | 4 | 79 | 22.7 |
| k2horizon | 48 | 28 | 2 | 78 | 193.3 |
| comet60 | 68 | 6 | 2 | 76 | 30.7 |
| qwen35-27b | 66 | 6 | 4 | 76 | 72.9 |
| flint | 37 | 28 | 9 | 74 | 110.1 |
| nemotron35-super-vl | 65 | 7 | 2 | 74 | 134.0 |
| nemotron35-bolt | 63 | 7 | 1 | 71 | 32.7 |
| gptoss | 60 | 5 | 6 | 71 | 32.7 |
| qwen35 | 58 | 11 | 0 | 69 | 31.0 |
| lfm25-24b | 7 | 52 | 3 | 62 | 153.6 |
| laguna | 48 | 10 | 2 | 60 | 32.4 |
| gemma4-12b | 47 | 11 | 2 | 60 | 65.1 |
| granite41-30b | 55 | 4 | 1 | 60 | 77.9 |
| north-mini-code | 47 | 2 | 1 | 50 | 28.3 |
| nemotron35-lightning | 45 | 4 | 0 | 49 | 28.6 |
| hypernova60 | 46 | 1 | 2 | 49 | 318.2 |
| glm-flash | 42 | 1 | 0 | 43 | 30.0 |
| devstral | 22 | 10 | 5 | 37 | 163.7 |
| seed-oss | 16 | 11 | 5 | 32 | 2,149.6 |
| lfm3-1.7b | 7 | 12 | 4 | 23 | 288.7 |
| aya-expanse32 | 0 | 0 | 0 | 0 | — |
