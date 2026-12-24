# Audit the headline results

This bundle contains only simulator outcomes per seed and aggregate trace statistics.
The [figure summary](../figures/summary.json) is what the figure generator reads.
The original logs and raw TraceLab records remain outside the repository.
See the [content license and TraceLab attribution](../LICENSE-CONTENT.md).

From the workspace root, install the [pinned dependencies](../requirements.txt)
and run:

```sh
python scripts/audit_results.py
MPLBACKEND=Agg python scripts/plot_selected_results.py
```

The audit recomputes the simulator estimates and checks them against the figure
inputs. For TraceLab it checks the figure against the archived aggregate output.
The trace replay commands below independently reproduce the shuffle analysis.

## Simulator inputs

| File | Contents | Original output |
| --- | --- | --- |
| [admission.csv](admission.csv) | 240 rows covering 20 seeds, four overlap scenarios, and three admission policies. Records completions, dispatch wait, unfinished sessions, and root savings. | `results/fork-admission-transfer/manifest.json` |
| [recovery.csv](recovery.csv) | 100 matched spread and clustered outcomes across 20 seeds and five burst sizes. | `results/fork-h1-replication/manifest.json` |
| [trace.json](trace.json) | Aggregate results for the primary shuffle and the project and user controls. Includes the source checksum, split counts, and permutation intervals. | `results/tracelab-error-timing*.json` |

For admission, compute `100 × (union completions / baseline completions − 1)`
for each seed and average the seed-level changes. The audit also computes the
strong-overlap P95 dispatch-wait reduction versus additive across the paired
runs. The wait quantile is measured among dispatched sessions, and the CSV
includes unfinished counts for context.

For recovery, subtract clustered from spread using an indicator for
`not_recovered`. Average across the five sizes within each seed, then across
seeds. The 95% intervals resample whole seeds 10,000 times with NumPy seeds
1327 for admission and 151 for recovery.

To regenerate the simulator inputs, follow the [environment setup](../README.md#reproduce-the-main-experiments)
and pin the [fork at `a69590c`](https://github.com/TheLucasSosa/prefix-cache-thrashing/commit/a69590ca32844503186d0cc9adf77477b48e9341).
Run from `upstream-fork/`:

```sh
PYTHONPATH=src python experiments/shared_prefix_transfer.py ../results/fork-admission-transfer --seeds $(seq 400 419)
PYTHONPATH=src python experiments/shared_prefix_sweep.py ../results/fork-h1-replication --seeds $(seq 500 519) --bursts 50 55 60 65 70
python experiments/shared_prefix_report.py ../results/fork-h1-replication/manifest.json ../results/fork-h1-replication/summary.json --aggregate
```

The admission sweep uses 0.22 sessions/s, a 300,000-token pool, an 8,700 s
run, and a count cap of 24. The recovery sweep uses 1.35 times the upstream
all-miss arrival rate, a 300,000-token pool, and the same horizon. The
[experiment ledger](../EXPERIMENTS.md) gives the full protocol and controls.
Use fresh output paths if these runs already exist.

## TraceLab replay

Download `syfi_coding_trace.jsonl.gz` from the public
[TraceLab v0.0.2 release](https://github.com/uw-syfi/TraceLab/releases/tag/v0.0.2).
The archived checksum is in [trace.json](trace.json). Run from the pinned fork:

```sh
TRACE=/path/to/syfi_coding_trace.jsonl.gz
python experiments/tracelab_error_timing.py "$TRACE" ../results/tracelab-error-timing.json
python experiments/tracelab_error_timing.py "$TRACE" ../results/tracelab-error-timing-project.json --stratify project
python experiments/tracelab_error_timing.py "$TRACE" ../results/tracelab-error-timing-user.json --stratify user
```

Compare each output with its corresponding record in [trace.json](trace.json).
The 2,000 shuffles are deterministic with seed 3117. The figure uses the pooled
results for the same 1,760 held-out pairs. The trace captures client-side start
timing. Replica placement and cross-session KV sharing remain unverified.
