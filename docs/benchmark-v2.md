# Benchmark Version 2

[Browse all V2 problems and results](https://mit-orcd.github.io/m5-max-model-testing/v2/) · [V1 archive and grading audit](https://mit-orcd.github.io/m5-max-model-testing/v1/) · [Database guide](results-database.md)

V2 measures 300 problems. The original reports, prompt catalogue and machine comparisons remain available as V1. Keep the versions separate when comparing scores.

| Suite | Problems | What the model does |
|---|---:|---|
| C | 30 | Implement functions that handle memory, parsing and boundary conditions |
| Python | 30 | Solve data structure, stream processing and concurrency problems |
| Bash | 25 | Process logs and files, update configuration and recover from failed changes |
| SQL | 15 | Query SQLite fixtures with joins, windows, deduplication and reconciliation |
| Maintenance | 20 | Repair two Python modules while preserving their interface |
| Operations | 120 | Assess incidents, healthy controls and incomplete evidence across 40 Linux scenarios |
| Research | 20 | Use an approved policy and signed report among 80 documents and cite both |
| Enterprise | 40 | Extract, reconcile, route and prioritize structured business requests |

## Run V2

Use Python 3.11 or later with the [repository dependencies](../requirements.txt). Run these commands from the repository root. Validation uses the trusted reference solutions on your host and requires Bash, common Unix tools, gzip and a C compiler. It makes no inference requests.

```bash
python scripts/benchmark_v2.py list
python scripts/benchmark_v2.py validate
```

Start a chat-completions server with enough context for the prompts and output. The AMD profile uses one 32,768-token slot. For llama.cpp, pass `--context-tokens 32768` to match that slot. Other servers must support the requested output limit or supply a smaller `--max-tokens` setting. Check the served model ID and record the exact weight file and runtime build. Select a registered machine ID from [the machine descriptors](../scripts/machines/). Set the six variables below for your server. Use a unique name for each run.

```bash
export MACHINE=strix-halo TARGET=example MODEL=served-model-id
export WEIGHTS=example.gguf RUNTIME=runtime-build BASE_URL=http://127.0.0.1:8080/v1
export RUN="data/v2-runs/$MACHINE/$TARGET-$(date -u +%Y%m%dT%H%M%SZ).json"

docker build -f scripts/v2/Dockerfile -t m5-v2-grader:2 .
python scripts/benchmark_v2.py run --base-url "$BASE_URL" \
  --machine "$MACHINE" --target "$TARGET" --model "$MODEL" \
  --weights "$WEIGHTS" --runtime "$RUNTIME" --output "$RUN"
```

For a smoke test, add `--suite enterprise --trials 1`. For one problem use `--task enterprise-invoice_lines`. Use a separate output file for each selection. Operations, enterprise and research can run without Docker. For an authenticated server, use `--api-key-env NAME` to read a key from the environment. Never include secrets in command metadata.

Use the same output path and settings to resume. Each finished trial is saved atomically. A transport error interrupts the run and leaves earlier trials intact. The default HTTP timeout is 1,200 seconds per request and can be changed with `--timeout`. A full run makes 1,260 requests for 900 trials. The runner uses temperature zero and seed 42, so repeated trials measure repeatability. They are not independent samples of diverse answers.

## What counts as a pass

* C, Python, Bash, maintenance and SQL require all their executable checks to pass. The runner uses disposable, network-disabled Linux containers for generated code. It records the local image ID. Rebuild after grading changes and use the same image and architecture when comparing hosts. The Bash prompts use portable tools, including Python where allowed. Tests check behavior such as return codes, file content, quoting and rollback. They cannot prove every implementation constraint.
* Operations sends independent 10:00 and noon UTC requests. The first sees only the evidence available by 10:00. The second must provide a status, host, diagnosis, action, recovery check, metric and evidence IDs. The status decisions earn 10 and 20 points respectively. Host identification earns 5, diagnosis, action and recovery earn 15 each, and the metric and evidence earn 10 each. Numeric answers allow 0.01 absolute error. An incorrect action or recovery always prevents a pass.
* Research and enterprise grade each required field equally. All fields must match for a pass. JSON field order is immaterial. Duplicate keys and missing or extra fields fail. Truncated answers are incomplete. Boolean values and numbers are distinct.
* The report counts a problem as solved if any trial passes. It shows the trial pass count separately. Response time sums all requests including unsuccessful attempts and excludes grading time. Compare runs with matching coverage and settings. A missing run has no score.

Difficulty starts with editorial estimates. Once all [18 AMD targets](../data/v2-cohort.json) have complete current-revision runs with three trials per problem and the default token budget, the site uses each target's latest qualifying run. Each model contributes its pass rate across graded trials with equal weight. A problem stays provisional if a model has no graded trials for it. The minimum pass rates are 90% for Foundation, 70% for Standard, 40% for Advanced, 15% for Expert and 5% for Extreme. Lower rates are Experimental.

## Publish and reproduce

Review the result JSON for sensitive content before contributing it. Keep every run under `data/v2-runs/` and run `python scripts/publish_results.py`. This rebuilds the database, V1 reports, V2 catalogue, downloads and results. Older revisions remain in history. The importer rechecks current structured answers and checks the metadata of executable grades. It never executes submitted code during publication.

The V1 audit rechecks selected quality responses and operations responses with a matching grading key. It uses strict output checks and a limited interpreter for common Python string-reversal expressions. Unsupported equivalent expressions can fail this audit. The V1 operations review checks actions, recovery and numeric evidence. The audit preserves original scores and does not rerun historical models. Older Bash scores can depend on host utilities.

## V2.1 replay and output budgets

The original Comet run put diagnoses and actions into the early status field. The original Flint server allowed internal reasoning to consume the output budget despite a template setting requesting otherwise. The [results page](https://mit-orcd.github.io/m5-max-model-testing/v2/#results) retains the original trials under earlier V2 runs. The original run metadata describes the requested setting. It did not guarantee that the server enforced it.

V2.1 separates the early status request from the noon runbook and specifies the evidence ID and field formats after the logs. Both responses must still pass the original strict checks. A malformed response receives no credit and the grader does not extract partial matches from prose.

For the AMD retries the llama.cpp server uses `--reasoning off --reasoning-budget 0` with the original 4,096-token generation limit. Check the response metadata on the actual server before timing a new model. The runner records completion tokens when supplied and the length of any separate reasoning field, without retaining the contents of that field. In V2.1 truncated code failed before execution.

Use a new output path for this revision. To prioritize affected tasks without excluding the rest of the suite, repeat `--first-task TASK_ID`. To pause after a fixed number of additional trials, add `--checkpoint-after N`. Resume with the same ordered task selection and output path, omitting the checkpoint option to finish. Earlier revisions are excluded from the current calibration. Each complete retry runs all 900 trials to avoid selecting successful attempts across configurations.


## V2.2 response budgets

[Compare accuracy and cost](https://mit-orcd.github.io/m5-max-model-testing/v2/budgets.html). The soft target is 4,096 generated tokens per request. An answer over that target earns full credit if correct. Requests over 16,384 receive a second flag. The default generation ceiling is 32,768. For llama.cpp the runner measures the rendered input and reserves eight tokens of margin. It requests the smaller of the remaining space and the ceiling. Operations has two independently budgeted responses per trial.

A length stop without a verified answer boundary leaves an incomplete answer with null score and pass status. The llama.cpp streaming path retains received answer text when it reaches the 1,200-second deadline. Server or transport failures are unscored and logged separately, with up to three requests per attempt. Repeated failures interrupt the run for later resumption. The default HTTP timeout applies to network inactivity. Both settings use `--timeout`.

The cost charts include failed and incomplete generations. Accuracy uses graded trials. Solved problems count once even when multiple trials pass. The over-budget share includes only correct trials with known token counts. Reasoning and answer splits use explicit server counts or separate tokenization of the response fields. This cannot measure reasoning that the server never exposes. Only character counts and counts of tokens are stored for the reasoning field. No reasoning text is retained. Historical V1 coding data uses the common 4,096-token reference in these charts even where the original evaluator had a lower or higher cap.

### Recovery sweep

The [plan](../data/budget/plan.json) identifies 422 selected V1 trial stops and 282 original V2 stops. Archived duplicate runs are excluded. The original V2 operations prompts are frozen alongside the plan. Validate with `python scripts/budget_replay.py --validate`. For each target use a llama.cpp server on AMD with a single 32,768-token slot, an alias matching the plan, the Docker grader and the matching weights. Run `python scripts/budget_replay.py --target "$TARGET" --base-url "$BASE_URL" --weights "$WEIGHTS" --runtime "$RUNTIME"`. Completed keys are skipped on resume. The new general suite uses a fresh run path. Never mix recovery scores into the full suite.

V1 replays use the original task definitions, language test fixtures and framing prompts in the isolated Linux grader. Sampling uses the recorded temperature for regular trials and 0.7 with seeds 42–45 for brutal framing. Hardware, model packaging, execution environment, sampling or reasoning settings can differ from the original. The recovery ledger separates the source and replay machines and filenames. A recovered pass shows a successful retry, without proving which change caused it.

### Repetition handling

The [repetition chart](https://mit-orcd.github.io/m5-max-model-testing/v2/budgets.html#loops) separates accepted, incorrect and incomplete trials. Streaming checks visible output every 128 or more characters. The grader also checks the final text. Three identical consecutive JSON responses or fenced answers, or three copies of a recognized whole program, establish a loop. A sustained periodic suffix requires at least 1,024 characters and four periods. Short repeated lines alone do not qualify.

Only the first independently delimited answer goes to the normal grader, even if a later copy looks better. A loop without a usable boundary stays incomplete. Both operations responses must be gradable. The runner saves the captured output, time, token measurements and per-request character offsets in the evidence. Stops initiated by the detector use `repetition`. Detection is conservative and can miss paraphrased repetition.

Replaying the same target retries earlier unflagged loops once. SQLite keeps the first recovery in `budget_replays` and its replacement in `budget_loop_reruns`. The `budget_history` and `budget_trials` views count the replacement once. The recovery CSV distinguishes a retry of a prior loop from a loop detected on the current attempt.
