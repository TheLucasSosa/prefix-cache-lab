# Selected research figures

The CPU simulations and the client-side trace analysis answer separate questions. See the [experiment ledger](../EXPERIMENTS.md) for the full methods and limitations.

## 1. Session admission under fixed policies

![Forest plot comparing union admission with additive and count baselines across four overlap conditions](admission.png)

CPU simulation with 20 paired seeds per condition and the same policy settings across workloads. The union gate counts shared prefix roots once. The additive gate charges each session its forecast footprint, and the count cap uses the same pilot-tuned limit across the four conditions. Points give the mean paired percentage change in full-horizon completions, and error bars give 95% seed-bootstrap intervals. The strong-overlap comparison is **+5.05%** versus additive (4.54–5.54%) and **+0.37%** versus count (−0.47% to +1.46%). All count-cap intervals span zero. [Methods and results](../EXPERIMENTS.md#frozen-policy-transfer-results)

## 2. Burst recovery in the independent replication

![Spread and clustered prefix visits compared at five burst sizes](recovery.png)

CPU simulation with 20 fresh paired seeds and five burst sizes. Each point shows the fraction of runs classified as unrecovered at the 8,700-second horizon. The aggregate reduction from **67% to 57%** averages the five sizes within seed, then averages across seeds. The 95% interval resamples whole seeds. This comparison preserves family counts and changes the visit order at one tested load and cache capacity. [Methods and results](../EXPERIMENTS.md#independent-h1-replication-results)

## 3. TraceLab forecast timing

![Observed joint underprediction rate compared with primary, project-matched, and user-matched shuffle reference intervals](trace.png)

An analysis of 1,760 adjacent, same-provider session-start pairs within five minutes in the held-out portion of the [TraceLab v0.0.2 release](https://github.com/uw-syfi/TraceLab/releases/tag/v0.0.2). The dashed line shows the observed share of pairs in which both forecasts underestimated the recorded 30-minute context peak. Dots and bars show the mean and central 95% of 2,000 shuffles within provider, UTC day, and initial-input bin, with project or user added for the corresponding controls. These are permutation reference intervals. Replica placement and cross-session KV sharing are unverified. [Methods and results](../EXPERIMENTS.md#tracelab-timing-and-causal-controller-results)

## Regenerate

From the workspace root with the [project dependencies](../README.md#reproduce-the-main-experiments) installed:

```sh
MPLBACKEND=Agg python scripts/plot_selected_results.py
```

The script uses [summary.json](summary.json), which records the aggregate values and the original result file paths. It needs neither raw simulation logs nor the TraceLab download to redraw the figures.

The [evidence bundle](../evidence/README.md) lets you audit the values behind the figures. See the [content license](../LICENSE-CONTENT.md) for reuse and TraceLab attribution.
