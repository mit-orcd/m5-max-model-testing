# Working on this benchmark repository

Read [README.md](README.md) for runner setup and [the database guide](docs/results-database.md) for selection rules. Run commands from the repository root in the project's Python environment.

## Benchmark versions

Keep original V1 grades and raw evidence intact. Use the [V2 runner and scoring guide](archive/benchmark-v2.md) for the 300-problem suite. Query `v2_history` and `v2_missing` separately from V1. Give each new run a unique path under `data/v2-runs/`. Resume only the same profile and revision. Validate reference answers with `python scripts/benchmark_v2.py validate`. Never treat references as model results. Keep V2 evidence local. Publish only V1 and V1-based V3 comparisons with `python scripts/publish_results.py`.

Use the three-round V3 agent profile in README.md for new coding sessions. Keep these results separate from archived replays and V1 independent trials.

## Before scheduling benchmarks

1. Check `git status -sb` and coordinate with anyone working on the same machine, result tree or generated reports. Identify who owns each run and who will rebuild the site.
2. Rebuild the local index from current evidence with `python scripts/results_db.py`. The ignored `results.sqlite` is disposable. A stale index can miss recent runs.
3. Query coverage and history in `results.sqlite` before spending GPU time. Replace the example machine and target as needed.

```sql
SELECT target, suite, reason FROM missing_tests
WHERE machine = 'strix-halo' AND target = 'qwen38flash'
ORDER BY suite;

SELECT suite, component, selected, recorded_at, utc, weights, version, path
FROM run_history
WHERE machine = 'strix-halo' AND target = 'qwen38flash'
ORDER BY suite, recorded_at, path;

SELECT * FROM package_changes WHERE machine = 'strix-halo';
```

4. Check active jobs, pending queues and unimported results on the authorized host. A gap may reflect a different profile, an alias, a partial run or an optional suite. Import usable evidence first. Resume only requested gaps unless a rerun is requested or needed for comparability.
5. For ranked subsets, use the current machine ranking and record which models qualified. Keep that list fixed during the sweep.

## Coordinate shared machines

- Check GPU workloads, listening ports and disk space before starting a server. Give each independent job its own working directory, outputs, logs and port.
- Keep competing inference workloads off the GPU during timed measurements. Use mock endpoints for unrelated validation. Never stop another worker's server or remove its weights or outputs without authorization.
- Record host, target, suite, output path, job or process ID and port at handoff. Verify progress from recent trial output and process state. Distinguish queued, running, completed, imported and published work.

## Preserve evidence and model identity

- Raw results in Git are the source of record. Check where `results` points before writing. A fresh checkout links it to published M5 Max data. Follow the README's isolated collection workflow.
- The pinned runner archives replaced output under `history-*`. For manual integrations, preserve the prior file there under its original name. Retain interrupted output, the benchmark revision and runtime settings.
- Check machine, model family, variant, quantization, weight revision or checksum, runtime and suite profile. Verify aliases against recorded evidence before changing `family_of` in `scripts/make_report.py`. Add a regression test for each alias correction.
- Record new timestamps with explicit UTC offsets. Preserve unknown times and unzoned local dates. Never infer run time from file modification or Git commit dates.
- Keep shared selection and validation in `scripts/results_db.py` and `scripts/results_schema.sql`. Update the database guide and tests when changing the schema, eligibility rules or metrics.

## Rebuild and verify reports

Before publishing benchmark results, run the full suite and central publisher.

```bash
python -m unittest discover -s tests
python scripts/publish_results.py
git diff --check
git status -sb
```

- Fix the generator when a chart, table, caption or export is wrong. Never hand-edit generated pages, images, CSVs or the SQLite snapshot. Standalone renderers are for previews. The publisher rebuilds all registered machines and shared comparisons from one snapshot.
- Check changed scores against `coding_trials` and the originating files. Verify gallery links, model counts, denominators, coverage gaps and the compressed database download. Investigate unexplained ranking changes before publishing.
- Distinguish the 126-trial headline from the 41-problem coding quadrant and the 47-problem comparison including brutal tasks. For cost per solution, count time through the first pass and all attempts on unsolved problems. Only correct framing answers qualify as fast or slow.
- Review the diff for unrelated work. Keep local SQLite files, weights and temporary logs out of Git. Include the generated download when publishing the site. After an authorized push, verify GitHub Pages before calling the results live.

## V3 saved-code grading

See [the V3 guide](docs/benchmark-v3.md). Keep the source attempts and historical grades intact. Use the isolated V3 Docker supervisor for replay. Never execute model submissions in a database build. Preserve the frozen replay snapshot and its rubric. Do not extrapolate V1 failure dumps to a model pass rate. Verify both paired denominators and the diagnostic archive when publishing.

The live AMD V3 queue publishes from a dedicated release checkout. Coordinate before changing main during collection. Import only append-only round histories and keep the model and runtime metadata beside the sessions. Regenerate the dashboard through the central publisher.
