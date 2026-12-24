# Shared-prefix KV-cache thrashing in LLM serving

This project studies how shared prefixes and session admission affect throughput and burst recovery in multi-turn LLM serving. The main experiments use a calibrated CPU batching simulator derived from [Prefix-Cache Thrashing](https://arxiv.org/abs/2612.29390v2). A separate TraceLab analysis tests whether nearby client sessions tend to underestimate context growth together.

## Selected results

| Experiment | Finding |
| --- | --- |
| Prefix recurrence and burst recovery | In an independent CPU replication, clustering visits to the same prefix family reduced post-burst non-recovery from 67% to 57% across 20 seeds and five burst sizes. [Replication](EXPERIMENTS.md#independent-h1-replication-results) |
| Shared-prefix session admission | Under strong sharing, counting shared roots once produced 5.05% more completed sessions and 14.66% shorter P95 first-dispatch wait among dispatched sessions than matched additive reservations. The completion gain was 0.40% under weak sharing, and the tuned count cap remained competitive. [Frozen-policy evaluation](EXPERIMENTS.md#frozen-policy-transfer-results) |
| Forecast error timing | In TraceLab, both nearby sessions were underpredicted in 42.73% of eligible pairs versus 37.98% under the matched shuffle. In a separate CPU experiment, clustering forecasts with identical marginal errors reduced completions. The trace identifies client-side timing, with replica placement and shared KV unverified. [Trace and controller results](EXPERIMENTS.md#tracelab-timing-and-causal-controller-results) |

## Research workspace

| Path | Role |
| --- | --- |
| [RESEARCH.md](RESEARCH.md), [LITERATURE.md](LITERATURE.md), [EXPERIMENTS.md](EXPERIMENTS.md) | Hypotheses, prior work, methods, and results. |
| `upstream-fork/` | Separate Git checkout for the calibrated simulator, shared-cache implementation, held-out experiments, and TraceLab analysis. |
| [kvsim/](kvsim/), [tests/](tests/), [configs/smoke.json](configs/smoke.json) | Small serialized reference prototype, deterministic tests, and one runnable config. |
| [scripts/](scripts/) | Private-cache reference comparison and the early prototype pilot. |
| `results/` | Generated manifests, plots, and raw simulation outputs. The workspace ignores this directory and the nested checkout. |

## Reproduce the main experiments

The [fork README](https://github.com/TheLucasSosa/prefix-cache-thrashing/blob/a69590ca32844503186d0cc9adf77477b48e9341/README.md) has the exact experiment commands. Run them from `upstream-fork/` after installing the project dependencies:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install PyYAML==6.0.5 scipy==1.18.1 pandas==3.1.2
cd upstream-fork
PYTHONPATH=src:experiments:. python -m pytest -q tests/test_shared_prefix.py tests/test_shared_prefix_sweep.py tests/test_shared_prefix_stress.py tests/test_eviction.py
```

The experiment code is published on the [GitHub fork's research branch](https://github.com/TheLucasSosa/prefix-cache-thrashing/tree/shared-prefix-research). Reproduce the research from [commit `a69590c`](https://github.com/TheLucasSosa/prefix-cache-thrashing/commit/a69590ca32844503186d0cc9adf77477b48e9341). The upstream baseline is `8c5f5c7fbfcc2dc28caab9967c435c966eed1704`. The experiment ledger records settings and artifact paths for completed runs.

To recreate the research checkout at the published revision:

```sh
git clone --branch shared-prefix-research https://github.com/TheLucasSosa/prefix-cache-thrashing.git upstream-fork
git -C upstream-fork remote add upstream https://github.com/AkshatValse/prefix-cache-thrashing.git
git -C upstream-fork checkout --detach a69590ca32844503186d0cc9adf77477b48e9341
```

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
