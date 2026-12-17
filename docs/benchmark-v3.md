# Version 3 · Coding robustness

GitHub Pages shows V3 replays of saved V1 answers. The full local database also contains replays of V2 answers.

[Compare original and replay grades](https://mit-orcd.github.io/m5-max-model-testing/v3/) · [Inspect the checks](https://mit-orcd.github.io/m5-max-model-testing/v3/#cases) · [Download all trial links](https://mit-orcd.github.io/m5-max-model-testing/v3/trials.csv)

The published replay compares saved code. The first release takes a fixed snapshot of the repository at `755ac00`. It reuses the original input prompts and evaluates stronger requirements. It does not pretend the authors of historical answers saw those requirements. Later inference checkpoints are separate. Log diagnosis, research and enterprise scores remain under their own historical rubrics.

The task set includes 120 V2 programming tasks, the three V1 performance tasks and the V1 reverse-string expression. Shared V1 code uses the V3 harness based on V2, including its portability changes. When present, compressed prompt captures provide additional V1 code. The importer matches task prompts and per-prompt trial order. V1 framing uses the original C preamble. Repair rounds use the extracted code in the stored round, counted once per attempt. Framing and repair runs without saved source have no replay. The 59 counterexamples from the input audit inform the regression checks.

## How to read the comparison

The original and V3 columns use the same saved submissions. Some original passes fail on perfectly valid boundary values. Other differences reflect new requirements, changed runtimes or test harnesses. The comparison alone cannot prove an old answer violated its original prompt.

V1 dumps normally contain failures only. Keep these and the additional historical C arena samples outside the paired pass rates. A performance sample is matched only when machine, target, task, timing condition and trial identify a unique result. V2 outputs use the source run ID, task and trial. Recoveries and loop retries are separate cohorts. A recorded repetition cut selects only the previously graded prefix. Empty responses cannot be executed. Incomplete generations with saved text are diagnostic only. Do not pool the cohorts into a model ranking.

## Scoring

| Dimension | Weight | Check |
|---|---:|---|
| Functional correctness | 35 | Baseline executable fixtures, or V3 execution of the V1 expression |
| Boundaries | 20 | At least one additional task-specific case, including legitimate unusual input |
| Malformed input | 20 | Applicable validation or rejection rules |
| Error handling and integrity | 15 | Examples include exact file restoration, preserving prior state, repeatable repairs and SQL reconciliation |
| Resources | 10 | Larger SQL and performance workloads, otherwise functional success and completion within the time limit |

Each applicable dimension earns its full weight or zero. Divide earned weight by applicable weight and multiply by 100. Missing dimensions are excluded. The production readiness flag requires every applicable check to pass, including integrity. It is a test threshold with no guarantee of safe deployment. The mean of partial scores differs from the percentage meeting that threshold.

V3 treats NaN and Infinity as invalid JSON. File readers must handle an unterminated final record. CSV fields may contain quoted commas. Configuration changes must reject zero, negative, nonnumeric and oversized ports. A failed installation must preserve exact original bytes. Broken archives and missing files must not yield plausible success counts. Selected maintenance tasks must signal bad data with an explicit validation exception. The [case definitions](../scripts/v3/cases.py) and [generated checks](../scripts/v3/rubric.py) specify the exact inputs, exceptions and expected outcomes. Tests do not add arbitrary invalid pointers to C signatures or require malformed inputs where well-formed data is guaranteed.

## Live coding sessions

The `v3-agent` profile records each problem once. Report cumulative problems solved by rounds 1, 2 and 3 against the same denominator. A result of [45, 68, 73] on 100 problems means 45 immediate passes, 23 repairs on the second attempt, 5 on the third and 27 unsolved. Keep sessions separate from historical independent trials and replay charts.

Each request uses temperature 0 and seed 42. The first prompt is the base task shown in the V3 catalogue. Each revision includes the original prompt, previous grader messages in order and the most recent submission. Feedback identifies failing categories and can include a compiler location or exception class. Hidden fixtures, expected answers and reference solutions stay out of the prompt. The model must return a complete replacement. Each submission runs through the same Docker checks. A partial score alone does not end the session.

The 1,200-second timeout and 32,768-token ceiling apply per response. The server must support streaming, template rendering and token counting. The runner records each prompt, answer, usage, stop reason, checks and elapsed time. The session total includes inference and grading. An incomplete generation consumes a round. A transport or grader exception stops the run and preserves previously graded rounds. Resume with the same model weights, image, settings and output file.

## Reproduce the replay

Use a detached copy of the evidence from the source revision with the V3 scripts and schema, or run against the current evidence to create a new cohort. Run the following from the project root with dependencies installed. The replay host needs Docker and the same immutable grader image for comparable results. The first release used the AMD host. Grade only in the disposable containers.

```sh
python scripts/results_db.py
export PYTHONPATH="$PWD/scripts"
python -m v3.inventory /tmp/jobs.json
docker build -f scripts/v2/Dockerfile -t m5-v2-grader:2 .
python -m v3.replay --validate
python -m v3.replay --input /tmp/jobs.json --output /tmp/grades.jsonl --jobs 4
python -m v3.storage --host strix-halo --output /tmp/replay.json.gz /tmp/grades.jsonl
```

Use the actual grader host for `--host`. The manifest can be generated locally, copied to the AMD machine and the result log copied back. Jobs are pairs of task ID and source text. The same interface accepts a single pair inside a JSON array for checking new code. The SHA-256 key includes both the task and exact submitted text. Use an empty output path for a changed image or rubric. Resume the same run with its existing JSONL. Validation checks a reference and a negative control for every task and challenges the graders with 59 previously accepted wrong solutions. Reference answers are validation controls only. Failures in launching a container require retrying the affected job before packaging.

Each submission runs on one CPU with a read-only root, no network, dropped capabilities, 512 MiB memory, 64 processes and a temporary 96 MiB filesystem. Each case gets a fresh working directory. Ordinary tasks have a 12-second resource check across grading, including compilation. The SQL query guard is two seconds per generated check. The supervisor has a separate 90-second deadline. A worker killed with status 137 receives no credit. Scores compare correctness under these limits, not inference speed.

For the published snapshot, `data/v3/replay.json.gz` records the grading image, timestamps, dimension results and immutable links to source trials. Preserve this file before publishing another cohort. Run `python scripts/publish_results.py` to rebuild the shared database and charts. Standard builds do not run submitted code.
