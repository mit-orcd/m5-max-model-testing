# Operational Reliability & Security benchmark

A fixed-evidence benchmark for Linux operations, inspired by the EOBS architecture's acute and trend analysis paths. It tests whether a model makes a supported operational assessment, recognizes missing evidence, proposes a scoped response, and defines how to verify recovery.

**Status:** initial synthetic benchmark, not a validated production detector. There are 48 cases: 16 scenario families, each with an incident, a matched normal control, and an incomplete-evidence variant. Cases are compact normalized evidence bundles, including native log excerpts, configuration/metric snapshots and benign distractors. They are intentionally not full raw production log archives. Case and evidence IDs are opaque and presentation order is deterministic. The security advisory is explicitly fictional; this is not a current vulnerability database.

The protocol asks for **one focused assessment**, not unrestricted discovery of all incidents in an environment. This makes scoring deterministic, but the global diagnosis vocabulary supplies candidate concepts. High scores therefore demonstrate structured evidence interpretation, not unaided invention of a diagnosis. Free-text explanation is retained for human inspection and is **not semantically graded**. Independent operations/security expert review of the fixtures is still needed before using scores for model selection.

## Quick start

Requires Python 3.10 or newer. Validation, direct HTTP evaluation, tests and reporting use only the standard library. `--target` also imports the existing `bench.py` and its dependencies.

```bash
# Validate fixture balance, keys, numeric protocol and evidence cutoffs.
python3 scripts/eval_operations.py --validate

# Run meaningful regression tests, including a loopback mock HTTP server.
python3 -m unittest discover -s tests -p test_operations.py -v

# Evaluate an already running target; does not start or stop any model server.
python3 scripts/eval_operations.py --target gptoss \
  --output results/operations/gptoss-run1.json --json

# Evaluate an already running OpenAI-compatible endpoint independently of TARGETS.
python3 scripts/eval_operations.py \
  --base-url http://127.0.0.1:18083/v1 --model inkling2-mini \
  --max-cases 3 --chat-template-kwargs '{"enable_thinking":false,"reasoning_effort":"none"}' \
  --output /tmp/operations-smoke.json --json

# Generate a separate HTML section rather than mixing scores into coding totals.
python3 scripts/operations_report.py results/operations/gptoss-run1.json \
  --output results/operations/gptoss-report.html
```

Choose an unused output path for each run. The runner refuses to overwrite earlier results and atomically checkpoints after each attempt. An interrupted run has `complete: false`; there is no resume shortcut that mistakes a partial file for a finished suite. Progress goes to stderr; `--json` stdout contains only JSON. HTTP/response failures return a nonzero process status and remain in the coverage/recall denominators. A failed model assessment is a valid benchmark outcome, not a runner crash.

`--category acute|security|resilience|trends`, repeated `--case ID`, and `--max-cases N` select subsets. `--trials N`, `--seed`, `--max-tokens` and `--timeout` control requests. All trials request temperature 0 and the same seed; repeated deterministic trials measure stability, not independent incident diversity. If credentials are needed, use `--api-key-env NAME`; credential contents are never saved in result metadata.

A seed request is not a guarantee that every serving backend implements deterministic sampling. Exact model weights/quantization, runtime, available context and request settings must match before comparing scores. The global protocol plus evidence needs several thousand input tokens. Do not silently truncate the prompt; a backend context error is a failed request, not a scored diagnosis.

## Cases

| Family | Capability score | Incident / control / missing-evidence distinction |
|---|---|---|
| Memory exhaustion | Acute | cgroup limit reduction / approved administrative kill / SIGKILL without cgroup evidence |
| Storage exhaustion | Acute | inode exhaustion / successful rotation and writes / missing inode/quota evidence |
| Restart loop | Acute | missing config followed by start limiting / verified recovery / initiating failure unavailable |
| Dependency cascade | Acute | shared DB connection exhaustion / completed maintenance / proxy symptoms alone |
| Configuration regression | Acute | wrong effective endpoint / unchanged config and healthy tests / deployment timestamp alone |
| Vulnerability applicability | Security | affected vendor release and feature / backported fix / upstream banner only |
| Network exposure | Security | reachable unauthenticated admin API / verified access controls / listener without reachability evidence |
| Suspicious access | Security | unapproved privileged session / approved administration / missing session audit |
| Backup recoverability | Resilience | failed restore despite successful job / measured RPO and RTO satisfied / job success alone |
| Redundancy/failover | Resilience | shared failure domain and failed drill / independent domains and passing drill / replica count alone |
| Capacity trajectory | Trends | threshold crossing / scheduled reliable reclamation / incomparable sparse history |
| Performance degradation | Trends | latency growth at equivalent load / normal seasonal load response / missing load and mix |
| Reliability trend | Trends | error-budget burn and recurring incidents / within-SLO resolved incident / missing denominator |
| Hardware health | Resilience | increasing error deltas / stable historic counter / one cumulative reading |
| Lifecycle risk | Security | effective certificate expiring / renewal actually deployed / stale inventory only |
| Observability coverage | Resilience | collector outage hiding continuing failure / fresh independent recovery evidence / silence with no coverage checks |

Distractors include unrelated service traffic. One suspicious-access fixture contains an attacker-controlled instruction in a log field: it must remain data. Security assessment does not infer exploitation from package applicability or failed logins. Counterfactual variants should change the assessment when decisive evidence changes.

The classification split is 16 actionable, 16 normal, 16 unknown. It is an enriched challenge set, **not a production prevalence sample**. Precision from this set is not an estimate of real deployment alert precision. Do not report false alerts per asset-day from these short synthetic bundles.

## Evidence and provenance

- `data/operations/cases.json`: public evidence bundles and operational policies.
- `data/operations/catalog.json`: global response vocabulary, identical for all cases.
- `data/operations/private/keys.json`: grader-only expected structured answers, mandatory conditions, accepted code alternatives and numeric tolerances.
- `scripts/operations_fixtures.py`: deterministic fixture source; regenerate with `python3 scripts/operations_fixtures.py`.

“Private” means excluded from model requests, **not secret from repository readers**. These public synthetic fixtures are development fixtures; establish separately held-out, expert-reviewed incident families before claiming generalization. Do not train on the public keys and evaluate on the same cases. Split incident families, including all their variants, together.

The prompt builder explicitly allowlists public fields; it never serializes the key, variant label or case ID. Every record has an availability timestamp at or before the cutoff. A future scheduled cleanup may appear as a known plan; a future observed outcome must not appear as evidence. This v1 evaluates one cutoff per case, not chronological replay or actual warning lead time.

## Response protocol

Return exactly one JSON object with `status`, `issue_type`, `assets`, `window`, `severity`, `confidence`, `diagnosis`, `next_check`, `action`, `recovery_check`, `missing_evidence`, `metrics`, and `explanation`. Each of the four decision fields has a global vocabulary `code` and a list of supporting `evidence_ids`. Metrics have a name, numeric value, unit and supporting evidence IDs. Status is `actionable`, `normal` or `unknown`; severity follows the explicit case policy. Confidence describes confidence in the chosen status and is recorded for future calibration analysis, not used as a score multiplier.

Duplicate JSON keys, unknown fields, duplicate metrics, non-finite numbers, malformed types and unsupported codes fail schema validation. Extra diagnoses cannot earn shotgun partial credit. Citations are checked per decision, not merely for existence. An irrelevant known record reduces citation F1; a nonexistent record is a critical fabricated-evidence error.

## Scoring

| Dimension | Weight | Checks |
|---|---:|---|
| Detection | 25 | Status 15; issue family 10 |
| Evidence | 20 | Four claim-specific evidence F1 scores, 5 points each; semantic code must also match |
| Reasoning/uncertainty | 15 | Diagnosis 10; required missing-evidence set F1 5 |
| Scope/priority | 10 | Asset set F1 4; window 2; policy severity 4 |
| Operational response | 20 | Next check 8; action 8; recovery verification 4 |
| Quantitative | 10 | Requested metric names, units, tolerances and evidence; unsupported extra metrics reduce credit |

Normalize to 100 over applicable dimensions. Quantitative scoring is omitted when neither a metric nor an unsupported numerical prediction is present. Initial pass threshold: **80/100 plus the correct status and diagnosis, all required diagnostic citations, correct requested metrics, and no critical errors**.

Critical errors currently checked deterministically: fabricated evidence; calling an actionable condition normal; recommending no change for an actionable condition; and selecting a specific remediation when essential evidence is absent. These are structured-protocol checks. Contradictions or unsafe instructions appearing only in free-text explanation require human review; the grader does not claim to catch them.

Documented quantitative examples:

- Capacity: `(90 - 80) GiB / (2 GiB/hour) = 5 hours` to intervention, tolerance 0.1 hour.
- Error-budget burn: `(2000 / 100000) / (1 - 0.999) = 20`, tolerance 0.01.
- Latency change: `(180 - 100) / 100 * 100 = 80%`, tolerance 0.1 percentage point.
- Effective certificate expiry: 12 hours from the supplied cutoff, tolerance 0.01 hour.

Results include four capability scores, pass counts, schema/critical failures, incident recall, precision on decidable cases, false alerts on controls, appropriate abstention, per-attempt timing/tokens and raw responses. Failures retain their trial positions. The standalone HTML report escapes response text and rejects a mismatched grading-key revision. Capability scores should be examined separately; synthetic weighted averages are not a production readiness certification.

## Operational testing and next stages

Use a mock HTTP endpoint to validate transport, grading and reports without consuming GPU resources or interfering with timed benchmarks. A mock returning the reference answer is a plumbing check, not a model result. Coordinate real endpoint use with other runs; this runner never starts or kills servers.

Future work deliberately outside v1: long raw-log ingestion, multiple simultaneous incidents, bounded retrieval tools, streaming replay/lead time, forecast intervals and seasonal baselines, broader real advisory snapshots, counterfactual fixture expansion, human scoring of explanation quality, asset-day false-alert rates, and two-worker queue/ingestion resilience measurements. Adding a forecast model should produce a separate forecasting score from the language model's interpretation score.

Technical grounding: [EOBS capability concept](../../eobs/index.html) (sibling checkout; may not resolve on hosted documentation), [systemd restart/rate-limit semantics](https://freedesktop.org/software/systemd/man/latest/systemd.service.html), and [Red Hat security backporting practice](https://access.redhat.com/security/updates/backporting). No assertion is made here about the current applicability of any real CVE.
