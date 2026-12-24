# Shared-prefix KV-cache thrashing in LLM serving

This project studies how shared prefixes and session admission affect throughput and burst recovery in multi-turn LLM serving. The main experiments use a calibrated CPU batching simulator derived from [Prefix-Cache Thrashing](https://arxiv.org/abs/2612.29390v2). A separate TraceLab analysis tests whether nearby client sessions tend to underestimate context growth together.

## Selected results

| Experiment | Finding |
| --- | --- |
| Prefix recurrence and burst recovery | In an independent CPU replication, grouping visits to the same prefix family reduced non-recovery at 8,700 s from 67% to 57% across 20 seeds and five burst sizes. The paired 95% interval was a reduction of 3–19 percentage points. [Replication](EXPERIMENTS.md#independent-h1-replication-results) |
| Shared-prefix session admission | Under strong sharing, counting shared roots once increased completed sessions by **5.05%** (95% interval 4.54–5.54%) versus matched additive reservations and **0.37%** (−0.47% to +1.46%) versus a tuned count cap. The count-cap advantage remains unresolved. The gain over additive fell to 0.40% under weak sharing. [Frozen-policy evaluation](EXPERIMENTS.md#frozen-policy-transfer-results) |
| Forecast error timing | In TraceLab, both nearby sessions were underpredicted in 42.73% of eligible pairs versus 37.98% under the matched shuffle. In a separate CPU experiment, clustering forecasts with identical marginal errors reduced completions. The trace identifies client-side timing, with replica placement and shared KV unverified. [Trace and controller results](EXPERIMENTS.md#tracelab-timing-and-causal-controller-results) |

## Figures

![CPU simulation comparing union admission with additive and count baselines across four overlap conditions](figures/admission.png)

Both baselines use the same arrival traces as the union gate. Error bars show paired 95% seed-bootstrap intervals over 20 seeds per scenario.

![CPU simulation comparing non-recovery for spread and clustered prefix visits across five burst sizes](figures/recovery.png)

Points are descriptive rates at each burst size. The aggregate interval resamples whole seeds so the five burst sizes for a seed stay together.

See the [figure guide](figures/README.md) for the trace panel and captions. The [audit bundle](evidence/README.md) contains per-seed simulator outcomes, aggregate trace statistics, and the commands to recompute the headline results.

## Research workspace

| Path | Role |
| --- | --- |
| [RESEARCH.md](RESEARCH.md), [LITERATURE.md](LITERATURE.md), [EXPERIMENTS.md](EXPERIMENTS.md) | Hypotheses, prior work, methods, and results. |
| `upstream-fork/` | Separate Git checkout for the calibrated simulator, shared-cache implementation, held-out experiments, and TraceLab analysis. |
| [kvsim/](kvsim/), [tests/](tests/), [configs/smoke.json](configs/smoke.json) | Small serialized reference prototype, deterministic tests, and one runnable config. |
| [scripts/](scripts/) | Private-cache reference comparison and the early prototype pilot. |
| [evidence/](evidence/), [figures/](figures/) | Compact audit inputs and shareable plots. |
| `results/` | Generated manifests, plots, and raw simulation outputs. The workspace ignores this directory and the nested checkout. |

## Reproduce the main experiments

The experiment code is published on the [GitHub fork's research branch](https://github.com/TheLucasSosa/prefix-cache-thrashing/tree/shared-prefix-research). Reproduce the research from [commit `a69590c`](https://github.com/TheLucasSosa/prefix-cache-thrashing/commit/a69590ca32844503186d0cc9adf77477b48e9341). The upstream baseline is `8c5f5c7fbfcc2dc28caab9967c435c966eed1704`.

From a fresh clone of this workspace, use Python 3.14.8 and run:

```sh
git clone --branch shared-prefix-research https://github.com/TheLucasSosa/prefix-cache-thrashing.git upstream-fork
git -C upstream-fork remote add upstream https://github.com/AkshatValse/prefix-cache-thrashing.git
git -C upstream-fork checkout --detach a69590ca32844503186d0cc9adf77477b48e9341

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install PyYAML==6.0.5 scipy==1.18.1 pandas==3.1.2 aiohttp==3.14.5
cd upstream-fork
PYTHONPATH=src:experiments:. python -m pytest -q tests/test_shared_prefix.py tests/test_shared_prefix_sweep.py tests/test_shared_prefix_stress.py tests/test_eviction.py
```

The [fork README](https://github.com/TheLucasSosa/prefix-cache-thrashing/blob/a69590ca32844503186d0cc9adf77477b48e9341/README.md) lists experiment commands. The experiment ledger records settings and artifact paths. The published figures can be regenerated from the compact aggregate summary in this repository.

## Reference prototype

`kvsim` uses a single serialized compute slot, block-level eviction, and a session gate that spans tool waits. Keep it for deterministic cache and gate checks, early pilot reproduction, and the private-cache comparison. Develop new calibrated experiments in the fork.

From the workspace root, activate the same environment and run:

```sh
python -m pytest -q tests
python -m kvsim configs/smoke.json results/smoke.json
MPLBACKEND=Agg python -m kvsim.plot results/smoke.png results/smoke.json
```

The config supports `open`, `count`, `additive`, and `union` gates. A count limit is in sessions, while reservation limits are in blocks. Use a new result filename on reruns.

For the original prototype validation and exploratory H1 pilot:

```sh
git clone https://github.com/AkshatValse/prefix-cache-thrashing /tmp/inference-thrashing-reference
git -C /tmp/inference-thrashing-reference checkout 8c5f5c7fbfcc2dc28caab9967c435c966eed1704
PYTHONPATH=. python scripts/reproduce_reference.py /tmp/inference-thrashing-reference results/e0-validation --seeds 0 1 2 --loads 1.35 1.65
PYTHONPATH=. python scripts/pilot_h1.py results/h1
```

The prototype matched the hit-loss pattern in the 18 reference cases but overestimated unfinished sessions after an ungated burst. See the [multi-seed validation](EXPERIMENTS.md#reference-validation-across-rates-and-seeds--2026-12-24) for the comparison.

## License

Original code is [MIT licensed](LICENSE). Original research text, figures, and summaries are [CC BY 4.0](LICENSE-CONTENT.md). The content license also credits the TraceLab dataset.
