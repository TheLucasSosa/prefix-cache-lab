# Experimental protocol

This ledger records the initial protocol, completed CPU simulations, independent replications, and held-out trace analysis. The initial protocol describes starting design choices. Later entries record the settings used for each completed run.

## E0 · Reference reproduction gates

1. Pin the [reference artifact](https://github.com/AkshatValse/prefix-cache-thrashing), dependency environment, and v2 paper. Record the exact source figure, config and metric mapping. Run the smallest CPU sweep spanning rates below the reference all-miss rate and between the all-miss and hit-supported rates, with and without the published session cap. Retain both raw runs and the upstream command. Reproduce direction of queue growth, follow-up hit behavior and gated throughput. Where comparable machine-readable results exist, predeclare numeric tolerances from reported variance or deterministic precision before running the port. Document missing settings and distinguish qualitative reproduction from matching a curve.
2. Port the reference event semantics to SimPy first, including FCFS, work accounting, running reservations, turn and tool-time rules, LRU variant, and gate release. Use the exact reference assumptions for this mode. Drive tiny fixtures with identical arrival and service events and compare transition traces where upstream instrumentation permits.
3. Test Proposition C.61 separately. With a prewarmed universal prefix of p blocks, compare event times, hit lengths on the private suffix, and queue paths to an otherwise matched private run with capacity M − p and the proposition's private work function. Check p = 0 and positive p. Require pathwise equality after projecting away the shared block. Use the theorem's admissible model and parameter domain.
4. Run matched burst/no-burst synthetic twins patterned after [Bursts That Outlast Themselves](https://arxiv.org/html/2611.13412v1). Match the base arrivals and session attributes, then superimpose a burst stream. Verify a healthy control and distinguish persistent backlog and hit degradation from a transient queue. If E0 fails, diagnose semantics, load normalization, timing and horizon before using the extension to interpret results.

## Model and instrumentation

Use Python with SimPy for arrival, session admission, request dispatch, prefill, first token, decode completion, tool completion, and release. NumPy supplies independent random streams for arrivals, attributes, families, and burst events. Each session arrives exogenously, then submits its next request only after the previous decode and tool delay. Generate stable session IDs and per-turn draws ahead of scheduling. Use a deterministic tie rule and log it. Initially use a single normalized compute resource with explicit placement limits. Add a batched or processor-sharing sensitivity only after reproducing the reference server as specified.

Model an append-only block trie with lineage-sensitive identity and longest contiguous reuse. A branch diverging at some position cannot reuse a later equal token span. Full immutable blocks may share, partial tail blocks reserve physical pages privately, and in-flight reservations never count as ready cached KV. Start with serialized materialization and declare how simultaneous requests would coalesce in a batched variant. Running requests pin their materialized blocks and reserve remaining capacity as required by the model. Tool-idle cached blocks are evictable. Evict unpinned leaves in least-recently-used order, with deterministic ties. Log physical residency, pinned and evictable occupancy, pending allocation, projected reservations, and logical demand separately. Record cache state transitions, actual allocation shortfalls and reservation prediction errors. Future projected reservation is policy state and does not itself occupy cache.

Use a synthetic service model with explicit base, prefill and decode cost, all held fixed across policies. Define first token as prefill plus the first decode step. Start with linear uncached-token prefill, then use a depth-sensitive variant where the cost of a miss grows with prefix position. Compute an independently derived all-miss service demand per session and validate empirical saturation. Disable cache reuse for that reference while preserving physical feasibility. GPU timings require independent measurement.

Modules will cover workloads, SimPy engine, cache, policies, metrics, and plotting. pytest must cover seeded repeatability, event and reservation conservation, exact branch identity, longest contiguous hits, cold and warm starts, shared last-owner release, pinned leaf protection, partial tails, blocking on growth, impossible footprints, and collapse/recovery classification. Require progress after overrun and release events. Queue a blocked request when another can release space and fail fast for a physically impossible request. For projected-budget exceptions, stop new admissions while existing sessions drain on overrun, and explicitly flag a head session whose forecast exceeds budget. Apply a declared common eligibility rule before comparison so differing policies cannot silently discard difficult sessions.

## E1 · Sharing, capacity and load

Use equal-length synthetic sessions in the core experiment, with eight turns, a 64-block initial prompt, four blocks of growth between consecutive prompts, 16 tokens per block, and exponential tool waits with mean one normalized time unit. Use 16 generated tokens per turn and include their pages in peak footprint. Normalize time to an all-miss first turn and report the exact simulated cost coefficients before confirmation. Stress with variable turn count, context growth, tool delays, and context-dependent costs in later slices.

- Shared length within a family in blocks ∈ {0, 16, 32, 48}. Hold each turn's total length fixed by replacing private prefix blocks. Family count ∈ {1, 4, 16}. Assign family membership uniformly or with Zipf exponent 1 in a sensitivity slice. Include two-level nested sharing and report its common-root depth separately.
- Capacity starts at {8, 16, 32} times the peak logical footprint of one core session in blocks. The low, middle and high budgets are common across compared policies and sharing settings.
- Offered load is measured in new sessions per normalized unit. Screen at λ/λ_all-miss ∈ {0.70, 0.90, 1.00, 1.10, 1.30, 1.60}. Report absolute normalized rates and both all-miss and warm service references. Compare no sharing, prewarmed universal sharing, and cold competing branches at matched lengths.
- For the H1 recurrence check, construct paired finite arrival streams with identical family counts and lengths and the same attainable hits at infinite capacity under the defined start state. Hold base session arrivals fixed and rearrange family labels in time. Record the actual cold-prefix cost, recurrence intervals, and branch overlap. Verify the matching with an unlimited-capacity run.
- For the H1 compute ablation, charge the simulated prefill cost that would apply to session-local reuse only, using a shadow reuse attribution rule defined before confirmation. Preserve physical sharing and report mixed effects due to changed scheduling. Compare with a no-sharing, same-length control.

Pilot selected corner and midpoint cells with five seeds. Use the middle capacity across the load grid, then expand near transition brackets and at low/high capacity with confirmatory runs. Avoid assuming a monotone threshold. Use local refinements only where a bracket is consistent and report any disjoint sustainable regions.

## E2 · Burst prevention and recovery

For each selected workload with a sustainable no-burst twin, screen 2× and 4× total offered load for 25 or 100 mean all-miss session work times. Hold the workload clock at baseline afterwards. Pair no burst, a burst from the existing family mix, and a burst from distinct or concentrated families at equal added session count in a sensitivity slice. Select a below-all-miss and a warm-only base point where available. Record time series for the backlog, private reuse, prefix-family evictions, and throughput. Report failure incidence and right-censored recovery times. Evaluate start-time gates first. A suspension policy, if included for recovery, is a separate intervention with the same trigger across compared runs.

## E3 · Policy comparison (H2 and H3)

Use identical cache semantics and available information. Tune on pilot seeds only and give competitors equal tuning opportunities.

| Policy | Comparison role |
| --- | --- |
| No cross-turn caching and FCFS | All-miss service reference. |
| FCFS request scheduling with prefix-aware allocation and tail-first LRU | Main engine control with physical sharing enabled where specified. |
| Reference active-session count cap | Reproduce paper gate, then tune a count cap under the same workload. |
| Additive projected session budget | Hold forecast, headroom, eviction and FCFS order fixed. Compare with the candidate union gate. Include an adaptation of the published burst budget rule or label any proxy by its exact rule. |
| Longest-prefix-match request scheduling with LRU | Tests current-residency locality. Use aging for any out-of-order variant and disclose its settings. |
| PEEK-inspired cluster ordering with LRU, then queue-aware eviction | Match documented queue signals where feasible, describe omitted mechanisms, and label approximations. Compare cluster ordering with and without the session gate. |
| Conditional quick demotion or depth-aware eviction | Optional pressure sensitivity based on Fancy Eviction. Keep session admission fixed to isolate eviction. |

Inspect CARTA's no-compaction rule and BASIN's additive reservation rule when freezing comparator configurations. A matched single-replica adaptation may omit disaggregated memory borrowing or agent-visible rewriting when disclosed. Treat clairvoyant peak forecasts as oracle diagnostics. For deployable variants, derive a quantile forecast from pilot data and use only observed context and declared or estimated future growth. Test forecast error, stale cold-prefix estimates, reserve headroom, and long-tail sessions. Track per-family wait and throughput, especially for rare families. Log policy computation and stop new admissions on reservation overrun as defined in the model.

### Confirmatory comparisons

- **H1.** At a fixed base rate, capacity and burst duration near the transition, compare clustered versus interleaved prefix-family assignments under ungated FCFS. Match arrival epochs, logical lengths, family counts, prefix topology and total attainable cross-session hits in an unbounded-cache preflight. Match burst composition across arms. Require both no-burst twins to be healthy at the selected rate and report how often that eligibility criterion fails. Sweep burst magnitude and estimate the paired difference in non-recovery probability at a common horizon. Locate a transition bracket where the grid supports one. Log recurrence gaps, family evictions, and private-prefix recomputation. Repeat a representative comparison with the memory-only counterfactual.
- **H2.** Use a prespecified near-pressure workload mixing hot and cold families, different prefix lengths, and private growth variation. The primary baseline is one fixed count cap selected on pilot seeds. A matched additive peak-reservation gate tests whether deduplication contributes beyond size-aware admission. Compare steady completed-session throughput and log, at each gate's observed decision state, whether the same candidate would fit under the other accounting rule. Keep request-level sharing enabled in all arms. Report backlog and tail latency at matched offered load.
- **H3.** At matched actual growth and forecast generation, compare the union-minus-additive throughput difference at low and high overlap. At fixed high overlap, compare union-minus-count throughput under calibrated and increasingly downward-biased private-growth forecasts. Use symmetric upward-bias settings and centered noise as controls. Calibrate degradation levels with pilot data, use only information available at the decision event, and report realized signed bias and absolute error after clipping. Test the paired change in each throughput contrast. Record reservation overruns, cache misses, and queue delay to distinguish pressure caused by underprediction from admission delay caused by conservative forecasts.

## Outcomes and decision rules

For each seed and policy, track offered, queued outside the gate, admitted, rejected, active, completed, and censored sessions. Measure sessions/s, requests/s, generated tokens/s, token-weighted prefix hit ratio by first and later turns, longest cached span, within-session versus cross-session reuse where attribution is unambiguous, original prefill work and repeated prefill work, and time-weighted cache occupancy by state. Record admission wait, end-to-end session latency, request latency, TTFT and P95/P99 for each latency measure. Request TTFT begins at request ready time and includes request queuing. Report first-turn arrival-to-first-token separately so pre-admission delay is visible. Report completion fraction with latency quantiles and flag sparse P99 or substantial censoring.

Use all-miss session compute work as a time unit for observation windows. Pilot defaults are 250 units of warmup, 1,000 units of observation, 50-unit metric buckets, and at least 500 post-burst units. Extend near-boundary or censored settings to at least 4× the observation period on the same seeds. Keep arrivals running for stability measurement. An optional arrival-stopped drain estimates outstanding cohort latencies separately. Cold-start experiments report startup separately and do not discard their initial misses from the cold-start outcome.

- **Sustainable rate.** For a finite run require at least 98% completion-to-offered rate in the measured interval, at most 2% of offered rate in fitted total unfinished-session backlog growth, zero rejections, and agreement across both halves. Report the highest tested passing load and a neighboring failing load, plus seed pass fraction. Mark ambiguous when intervals overlap the cutoff or longer horizons change classification. Report the outside-gate queue as part of backlog.
- **Recovery.** Use consecutive 50-unit windows after burst end. Declare recovery at the end of the first three consecutive windows with private follow-up hit fraction within five percentage points of the paired control, throughput within 10% of control, and unfinished backlog at most the control backlog plus one window of baseline arrivals. Also require the no-burst twin to be sustainable. Report unrecovered runs as right-censored at observation end.
- **H2 practical margin.** The provisional target is at least 5% higher steady completed-session throughput than the fixed count cap at matched offered load in the prespecified heterogeneous near-pressure cells. Report paired intervals and any throughput, queueing, or tail-latency tradeoffs. Also report sustainable rate, P95 arrival-to-first-token, and worst-family P95 admission wait. Report the matched additive contrast for H2 and the two paired attenuation contrasts for H3 with intervals.

## Reproducibility and budget

Use pilot seeds 0–4 and held-out seeds 100–119. Pair by base session ID and seed, preserve independent burst draws, and bootstrap paired run-level differences with 95% intervals. Summarize rate brackets by seed and use run-level resampling for tails and recovery summaries. Report window sensitivity, reject/admission counts, and cohort sizes. Publish a run manifest with config IDs, parameters, code and data revisions, dependency lock, host, exact command, seed and wall-clock cost. Preserve immutable raw event or window data, metric summaries, and Matplotlib plotting recipes. Produce load/capacity heatmaps, burst timelines, paired policy effects, and an ablation table. Target at most eight CPU-hours for the first confirmatory sweep. Benchmark the pilot before allocating the budget, prioritize reference and near-boundary cells, and record skipped cells. Use published workload statistics for robustness if a trace lacks session linkage or cross-session identifiers. Label synthetic trace-shaped runs accordingly.

## E4 · Optional vLLM validation

If a suitable consumer GPU is available, pin one vLLM revision and one small open-weight full-attention model that fits. Use a closed-loop client and a fixed model, output length and KV budget. Measure APC-on/off calibration plus matched private/grouped workloads with cold and warm starts. Collect client TTFT, completions, queue delay, engine cache counters and GPU timings. Compare the direction of effects and the existence of a degradation regime. A client gate can test session admission if the needed block footprint can be reconstructed and verified. GPU results belong in a separate table with hardware and revision. Omit this phase if CPU findings are sufficient for the report or hardware is unavailable.

## Ledger

| ID | Status | Evidence |
| --- | --- | --- |
| E0–E4 | In progress | See the run details and milestone status below. |

### First implementation and pilot · 2026-12-24

Commands and environment setup are in [README.md](README.md). The pinned upstream comparison used seed 0, a 300,000-token pool, base rate 1.65 × 0.071534 sessions/s, an 8,700 s horizon, and a 200-session burst over 60 s starting at 1,200 s. The cap was 20. Reusing the upstream session trajectories, the local model used 50-token blocks, serialized service, a linear cost derived from the upstream Model K calibration, and tail-first block eviction. Local metrics and upstream classifications use their respective implementations. The qualitative check compares whether follow-ups get any cached prefix in the last 3,000 s.

| Arm | Upstream follow-up hit fraction | Local follow-up hit fraction | Local unfinished sessions at horizon |
| --- | --- | --- | --- |
| No burst | 1.00 | 1.00 | 8 |
| Burst | 0.00 | 0.00 | 445 |
| Burst with count cap | 1.00 | 1.00 | 8 |

This is a one-seed qualitative reproduction. Model K costs, the local single compute slot, and the upstream calibrated batching implementation do not support a pathwise or absolute latency comparison across simulators. The separate warm universal-prefix unit fixture compares projected event paths within the local model. Raw comparison data and resolved upstream configuration are in the generated `results/e0/` directory.

The implementation smoke-tested open, count, additive, and union modes on the same heterogeneous workload, with clustered and unsorted labels. The burst produced large backlog under open admission on this fixture. The three gate modes each completed 157 sessions out of 159 by the horizon in both assignments, so this fixture does not distinguish their throughput. Verified JSON export and the backlog plot.

The exploratory H1 script ran 40 simulations for each of two base rates, with five paired pilot seeds, eight 32-block prefix families, and 800 physical blocks. At 0.45 sessions per time unit, the unsorted no-burst arm had median late backlog growth of 33 sessions per 100 time units, versus 4 for clustered labels. This rate is unsuitable for a clean paired burst-recovery comparison. At 0.34, both no-burst arms had zero median late backlog growth. At bursts of 5 and 10 the median late private hit fraction was 0.938 in both arms, while at 15 it fell to zero in both. Median late backlog growth at 15 was 22 sessions per 100 time units for unsorted labels and 14 for clustered labels. That pilot brackets a useful region between 10 and 15 added sessions and does not establish a shift in recovery probability. Generated pilot manifests are in `results/h1-pilot-final/` and `results/h1-pilot-lower/`.

| Milestone | Status |
| --- | --- |
| E0 pinned upstream and local comparison | One-seed qualitative match. |
| E0 warm universal prefix | Deterministic local fixture passed. |
| E1/E2 recurrence grid | Exploratory. Confirmatory recurrence-gap and attainable-reuse checks, per-seed recovery classification, and held-out sweeps remain pending. |
| E3 admission policy code | Count and both reservation policies exercised. Confirmatory policy evaluation remains pending. |
| E4 GPU | Pending, optional. |

### Reference validation across rates and seeds · 2026-12-24

Reran the upstream 300,000-token calibrated CPU cases at 1.35 and 1.65 times the paper's reference rate, seeds 0–2, with control, burst, and capped arms. Settings match the published artifact's [paired check](https://github.com/AkshatValse/prefix-cache-thrashing/blob/8c5f5c7fbfcc2dc28caab9967c435c966eed1704/reproduce/analysis/regime/derived/note_paired_check.txt). The upstream outcomes matched all 18 archived labels. The local model used exactly the same arrival times, turn counts, and tool waits without retuning. Raw logs and the manifest are in `results/e0-validation/`.

| Arm | Upstream follow-up hit fraction, final 3,000 s | Local follow-ups with a hit | Upstream unfinished at horizon | Local unfinished at horizon |
| --- | --- | --- | --- | --- |
| No burst | 100% in all 6 | 99.97%–100% | 5–10 | 4–8 |
| Ungated burst | 0% in all 6 | 0% in all 6 | 248–398 | 289–449 |
| Burst, cap 20 | 100% in all 6 | 99.97%–100% | 5–10 | 4–8 |

The local model finished within two sessions of upstream in each healthy arm. In the ungated burst arms it left 13–21% more unfinished sessions and completed 5–8% fewer. Over the final 3,000 s the unfinished-session count rose by 52–108 upstream and 52–130 locally across those arms. This is agreement on the collapse regime, with a systematic quantitative difference after collapse. The upstream hit metric is admission-time reuse of a whole idle context. The local hit metric uses completed follow-ups and recognizes partial prefixes. Checking for full prior-context reuse in the local data changed only two runs by one hit each. The implementation differences include serialized versus calibrated batched service and block-tail versus whole-session eviction. Their individual effects have yet to be isolated.

Separately, the upstream `reproduce/analysis/verify_threshold.py` recomputed a threshold of 1.00547 times the reference rate from 23 archived classifications, with a nominal profile interval of [0.97088, 1.03713]. This recomputes an analysis of archived observations. The published figure checker passed on the distributed PDFs and input tables. Full figure regeneration stopped at the lifetime chart's layout assertion under the local Matplotlib version. No engine experiments were rerun.

The CPU baseline is validated for the direction of the cache-feedback effect at these two rates. Quantitative validation remains open for the all-miss service rate, post-burst backlog trajectory, exact onset boundary, and timing against an engine. Before confirmatory sharing measurements, measure cache-disabled saturation under identical demand, compare stopping horizons and backlog slopes, and isolate service-model differences from eviction granularity. Use a held-out reference condition if the local cost model is recalibrated.

#### Quantitative error on the matched CPU runs

Across the 12 healthy arms, completion count mean absolute error was 1.33 sessions and the maximum was 2. Across the six collapsed arms, the local model completed 41–78 fewer sessions, with a mean absolute error of 54.83, and accumulated 0–33 more unfinished sessions in the final 3,000 s. At the start of that window, it already had 41–45 additional unfinished sessions in every collapsed arm.

| Offered load | Upstream late completions/s | Local late completions/s | Local relative error |
| --- | ---: | ---: | ---: |
| 1.35 × reference | 0.0802 | 0.0789 | −1.7% |
| 1.65 × reference | 0.0891 | 0.0824 | −7.5% |

Rates pool the final 3,000 s across the three ungated burst seeds at each load. Late completed-session throughput depends on the turn mix and which sessions finish within the window. The local configured all-miss capacity from expected serialized work, using the reference truncated geometric turn distribution, is 0.071534 sessions/s. The upstream archived closed-loop, turns-normalized calibration averaged 0.072187 sessions/s at 300,000 tokens, a difference of 0.9%. These capacity figures use different estimators and are not a matched saturation experiment. Their proximity does not explain, by itself, the larger transient discrepancy. No parameters were fitted to these validation results.

### Shared prefixes in the upstream batching engine

The fork's opt-in full-reservation mode models disjoint equal-length family roots and session-private suffixes. It charges a family root once, exposes it to other requests once prefill has materialized it, and blocks followers while their root is pending. Running users and resident suffixes protect roots from eviction. Eviction ranks whole private suffixes and eligible whole family roots by recency. Existing private-context hit metrics preserve their meaning. Shared-only hits and family evictions are recorded separately. The mode currently supports unprotected LRU and the existing count gate. It does not yet implement nested families, partial suffix eviction or projected session reservations.

With sharing disabled, all 18 rerun upstream records matched the saved validation runs, including the window trajectories and summaries after excluding wall-clock timing. The fork's targeted suites passed 129 tests with six skips before the final metrics-only adjustment. The shared-cache and eviction suites passed all 30 tests after that adjustment.

The fork smoke driver used seed 0 at 1.35 times the reference rate. With four 800-token families, the burst runs completed 846 private versus 886 shared sessions, with zero family-root evictions and zero late private hit rate in both. With 512 families and 1,200-token roots, they completed 846 versus 848, and the shared arm recorded 9,718 family-root evictions. These are smoke checks of cold reuse and eviction, not controlled comparisons across family structures. Generated logs are in `results/fork-shared-final/`, `results/fork-competing-roots/`, and `results/fork-e0/`.

### H1 paired recurrence protocol in the fork

Pilot seeds 0–2 at 1.35× reference used 128 families, 1,200-token roots, 300,000-token cache, and a 60-second burst at 1,200 s. Both assignments recovered at burst 25 in all three pairs. At burst 50 one spread arm failed to recover while its clustered twin recovered. Both arms failed at 75 and 100 in all three pairs. The held-out design uses seeds 100–119 and burst sizes 50, 55, 60, 65, and 70 with an 8,700 s horizon.

Each block of arrivals uses the same multiset of family labels in both arms. The spread arm cycles a random family permutation; the clustered arm brings repeated family labels together. Arrival epochs, turn counts, tool delays, prefix length, and burst-session labels are paired. The analytical attainable first-turn cross-session reuse is the number of arrivals beyond the first arrival in each family, times 1,200 tokens. An oversized-cache run on pilot seed 0, with and without a 60-session burst, checked that all sessions completed, no roots were evicted, and both realized first-turn reuse totals equaled that bound.

The recovery rule uses 100-second windows. The no-burst control must exceed 80% private follow-up reuse and have absolute backlog drift no larger than the greater of 10 sessions and 5% of completions in the last 3,000 s. For recovery, require three consecutive qualifying 300-second windows at the horizon, each with at least 80% private follow-up hits, at least 90% of the matched control completions, and unfinished backlog at most 20 sessions above control. Overlapping windows smooth the time series. The first qualifying sequence is also logged, so a later relapse can be distinguished from a run that never recovers. Report per-size paired effects with seed-bootstrap intervals and a sign test among discordant pairs. Each burst size is a separate comparison, so isolated pointwise results do not establish an overall effect.

### H1 held-out result · fork CPU simulation

All 20 pairs qualified at each burst size. The table reports non-recovery by the fixed 8,700 s horizon. Differences are spread minus clustered. The intervals use the paired seed bootstrap. The exact sign test uses only discordant pairs and has limited resolution here.

| Burst sessions | Spread | Clustered | Difference | Discordant spread only / clustered only | One-sided sign p |
| --- | ---: | ---: | ---: | ---: | ---: |
| 50 | 9/20 | 5/20 | +20 pp | 4 / 0 | 0.0625 |
| 55 | 10/20 | 10/20 | 0 pp | 0 / 0 | 1.0000 |
| 60 | 12/20 | 11/20 | +5 pp | 1 / 0 | 0.5000 |
| 65 | 15/20 | 14/20 | +5 pp | 1 / 0 | 0.5000 |
| 70 | 18/20 | 16/20 | +10 pp | 2 / 0 | 0.2500 |

The intervention changed the recurrence distribution. Across seeds, median family revisit gaps were 1,328 s for spread and 9.6 s for clustered, while the median seed's 90th-percentile gap rose from 1,483 s to 4,151 s under clustering. Thus the comparison is between evenly spaced revisits and short runs of visits separated by long gaps. It does not establish a monotone relationship with every recurrence statistic. Clustered assignments had fewer median root evictions at all tested burst sizes. At 50 sessions, medians were 121 clustered versus 479.5 spread. Private recomputation medians were lower with clustering at 50 and higher at 55–70, so the eviction difference does not by itself explain the recovery outcomes.

The recovery differences are directionally consistent with H1 for this assignment contrast, but no individual exact sign test crossed 0.05, even before accounting for multiple burst sizes. At 55, the bootstrap interval degenerates because all observed pairs agreed. Treat it as a description of the sample rather than evidence of equivalence. The experiment holds one base load, one prefix size and one cache capacity fixed. It does not establish a general stability threshold or a throughput result for H2.

Results, including the 240 run files and pair-level classifications, are in `results/fork-h1-heldout/`. The oversized-cache check is in `results/fork-h1-preflight/`. Commands are in the fork README. The memory-only ablation and admission-policy port remain open.

### Admission evaluation settings frozen after the pilot

Pilot seeds 0–2 tested six count caps and six shared reservation budgets at absolute arrival rates 0.15 and 0.22 sessions/s, with a 200-session burst. Select the count cap with minimum mean terminal unfinished sessions separately at each rate (20 and 24 respectively). Select one reservation budget by the same criterion over the common grid, applied identically to additive and union (240,000 tokens, best for both at both rates). Forecast a 15-turn peak using only the registered workload setting; update the reservation if a later observed context exceeds it. Keep the observed trajectories fixed across policies and forecast-bias conditions. The holdout uses seed IDs 200–219, outside the H1 and policy pilot sets.

Primary H2 comparison is full-horizon completions per unit time, with the 5% practical margin, and a secondary comparison of late throughput. At a fixed offer over the finite horizon, also compare terminal unfinished sessions, sessions still waiting outside the gate, and first-request dispatch wait including the gate. Wait quantiles apply to admitted first requests and are potentially censored by differences in who gets admitted. High and weak overlap are tested at 0.22 sessions/s; the latter retains only 20% of original family assignments, using identical arrival, turn and tool draws. The signed-forecast check at high overlap and 0.22 sessions/s compares 10, 15 and 20 forecast turns with the same actual sessions. For H3, compare how gains versus additive and count change, including cases where either contrast is negative.

### Budget-edge follow-up

The initial pilot chose the top of its budget grid. An expanded pilot on the original pilot seeds extended the common additive/union grid to 270,000 and 300,000 tokens. At 0.22 sessions/s both policies again minimized terminal unfinished sessions at the high endpoint, which now equals the physical pool. Freeze that setting and the original pilot-tuned count cap of 24 for an independent check on seeds 300–319. This follow-up tests whether the original reservation-budget choice materially affected the count comparison. Preserve the original 240,000-token evaluation and its H3 contrasts in the record.

The centered-noise check reuses the full-pool follow-up's 20 seed trajectories at 0.22 sessions/s. It perturbs each 15-turn forecast by an independent, equally likely +8 or −8 turns, with a separate seed stream. Both reservation gates receive identical perturbed forecasts. The count cap stays at 24. This tests dispersion without a systematic forecast shift in expectation. Record realized mean error and mean absolute error since centering in forecast units need not imply zero error against actual peaks.

### Completed mechanism and admission evaluation

**H1.** The memory-only ablation used all 20 original held-out pairs at each of the five burst sizes. In burst-size order 50/55/60/65/70, spread versus clustered non-recovery counts were 8/6, 10/10, 12/10, 16/14, and 17/17. The exploratory equal-weight average over the five sizes was +8 percentage points for spread minus clustered with full sharing (95% seed-bootstrap interval +4 to +12), and +6 points with memory-only sharing (+2 to +10). Resampling seeds preserves dependence across burst sizes. The interaction was +2 points (−3 to +7). The recurrence effect persists in the memory-only counterfactual. The data do not resolve an incremental contribution from cross-session prefill savings. The pooled analysis was added after the pointwise H1 protocol and is exploratory. Output is in `results/fork-h1-mechanism.json`.

**H2 and H3.** The table reports mean paired percentage changes in completed sessions over the common horizon and 95% paired seed-bootstrap intervals, 20 seeds per row. The count cap was tuned on the pilot seeds for each load. Reservation budget and forecasts match between the union and additive gates. The 300,000-token follow-ups used fresh seed IDs 300–319.

| Condition | Union vs. count | Union vs. additive |
| --- | ---: | ---: |
| 0.15 sessions/s, high overlap, 240k budget | −0.01% [−0.04, +0.01] | +0.24% [+0.04, +0.58] |
| 0.22 sessions/s, high overlap, 240k budget | −16.60% [−17.62, −15.58] | +5.90% [+5.55, +6.23] |
| 0.22 sessions/s, weak overlap, 240k budget | −15.44% [−17.03, −13.77] | +0.43% [+0.35, +0.52] |
| 0.22 sessions/s, high overlap, 300k budget | +0.67% [−0.26, +1.65] | +4.94% [+4.19, +5.57] |
| 0.22 sessions/s, high overlap, 300k budget and centered noise | −2.38% [−3.54, −1.23] | +5.33% [+4.89, +5.79] |

The union gate reduced full-pool terminal backlog by 96.25 sessions relative to additive accounting (interval −108.45 to −81.65), and reduced first-request dispatch wait P95 by 134 s (−159 to −113). Relative to the tuned count cap, full-horizon completions and P95 did not show a resolved improvement. Late throughput was 0.239 sessions/s for union, 0.234 for count, and 0.230 for additive. The late values measure completions while earlier backlog is draining. The full-horizon comparison does not meet H2's 5% count-cap improvement target.

At the initial budget, reducing overlap lowered the gain over additive by 5.46 percentage points (−5.78 to −5.14). Relative to count, shifting the nominal forecast from 15 to 10 turns **improved** the union contrast by 13.27 points (+12.89 to +13.65) while raising reservation overruns. This was the opposite direction from the signed-underprediction conjecture in that configuration. The 10-turn forecast also had lower absolute error than the 15-turn forecast under the skewed turn-count distribution, so this is a result about forecast settings and budget pressure, not a clean degradation in predictive accuracy.

Centered forecast perturbations at the full-pool budget raised peak forecast mean absolute error from 6,759 to 7,859 tokens. They reduced the union gain versus count by 3.05 points (−3.60 to −2.45), while the change versus additive was +0.39 points (−0.14 to +0.95). This supports sensitivity to unpredictable context growth relative to the tuned count cap in this workload. It does not show that noise eliminates the benefit of deduplication relative to additive accounting.

Source outputs and paired intervals are in `results/fork-admission-effects-complete.json` and the corresponding pilot and held-out run directories. These results use simulated full reservation, one engine calibration, exact synthetic family labels, and a nominal peak forecast. No GPU measurements were collected. All 18 original sharing-disabled reference cases still match the archived upstream outputs after dropping wall-clock timings. The targeted upstream and project extension suite passed 135 tests with six upstream skips.

### Frozen-policy workload transfer protocol

Freeze the policies tuned in the earlier strong-sharing 0.22 sessions/s pilot. The count cap is 24, the shared budget is 300,000 KV tokens, and the peak forecast is 15 turns. Evaluate seed IDs 400–419 at 0.22 sessions/s with the same burst and 8,700 s horizon. Compare static strong sharing, static weak sharing, and shifts in both directions at 4,300 s. Weak sharing keeps 20% of original family labels and treats the rest as private. The change applies to newly arriving sessions. Hold arrival epochs, turn counts, tool waits and forecast inputs fixed across gate and shift arms. Retain the original family draw and thinning coin for every arrival.

A matched finite-horizon comparison uses total completed sessions and first-turn dispatch wait; for the shift comparison separately report completions after 4,300 s and the unfinished count at the boundary. The gating diagnostic records distinct candidates that would fit under union but would be blocked under additive accounting at the same observed state, and the shared-root reservation savings at admission. More opportunities can correlate with better performance without proving that an opportunity count generalizes to another deployment. Report effects against both baselines, including losses, without retuning on these seeds.

### Independent H1 replication protocol

The first H1 batch identified an exploratory aggregate difference across five burst sizes. Replicate that estimand on seed IDs 500–519 before reusing it as the headline result. Freeze the original recurrence assignments, 128 families, 1,200-token roots, 300,000-token pool, 1.35× reference base load, original recovery classifier, and burst counts 50, 55, 60, 65, and 70. The primary effect is spread-minus-clustered non-recovery, averaged over those burst sizes per seed and then across seeds. Resample whole seeds for the interval. Count paired cases with ineligible controls explicitly. Also report the per-burst counts to show where any effect is concentrated. This independently tests the same simulator configuration. It does not extend inference to another engine or to other capacities.

### Independent H1 replication results

All 100 paired seed-by-burst cells were eligible. Across the five predeclared burst sizes and 20 fresh seeds, the spread arm failed to recover in 67 cases and the clustered arm in 57. The mean paired reduction was **10 percentage points** with a 95% seed-bootstrap interval of **3–19 points**. Counts from 50 to 70 added sessions were 9/6, 12/10, 14/10, 16/15, and 16/16 (spread/clustered). The primary analysis resamples seeds so the five burst sizes per seed are not treated as independent. This replicates the aggregate direction at one fixed workload configuration. See `results/fork-h1-replication/summary.json` and `non-recovery.png`.

### Frozen-policy transfer results

Twenty additional seeds (400–419) were tested in each scenario with no per-scenario retuning. Effects below compare full-horizon completed sessions, with paired seed-bootstrap intervals. Root savings describe the difference between additive and unique root reservations over the admitted set, averaged at union admission events.

| Workload | Union vs. additive | Union vs. tuned count | Mean root reservation savings at admission |
| --- | ---: | ---: | ---: |
| Static strong overlap | +5.05% [+4.54, +5.54] | +0.37% [−0.47, +1.46] | 20,280 tokens |
| Static weak overlap | +0.40% [+0.32, +0.48] | +1.06% [−0.31, +2.48] | 1,605 tokens |
| Strong to weak | +3.04% [+2.79, +3.29] | +0.85% [−0.40, +2.23] | 12,127 tokens |
| Weak to strong | +2.88% [+2.68, +3.06] | +0.97% [−0.23, +2.38] | 9,809 tokens |

The strong-minus-weak difference in the union gain over additive was **4.65 percentage points** [4.12, 5.14], paired by seed. Strong sharing also reduced the per-run P95 first-request dispatch wait by **14.66%** [12.55, 17.32] relative to additive, measured among dispatched first requests and including gate delay. Final unfinished sessions averaged 71.25 under union and 169.0 under additive in this scenario, so the dispatch-wait samples have different admitted cohorts. The post-shift completion gain versus additive was +1.22% for strong to weak and +5.34% for weak to strong. These comparisons include pre-shift sessions finishing after the boundary, so they characterize the transition with carryover. Against the count cap, all **full-horizon** completion intervals include zero.

The transferable result is a reproducible advantage over **matched additive reservations** when overlap is strong, with approximately one-twelfth of that effect when overlap is weak. An advantage over the tuned count cap is unresolved. The first and second independent high-load, full-pool strong-sharing evaluations found +4.94% and +5.05% over additive, respectively. These are CPU simulations, with one upstream engine calibration and synthetic workloads. The evidence does not support GPU throughput or production-latency claims.

Raw paired runs and comparisons are in `results/fork-admission-transfer/manifest.json`. The local source snapshot is `results/fork-research-source.patch`, verified with `git apply --check` at the pinned upstream revision. Commands are in the fork README.

### Correlated forecast-error experiment protocol

Reuse the frozen 0.22 sessions/s workload with 300,000 physical and reservation tokens, strong prefix sharing, a 200-session burst, and a count cap of 24. Use fresh seeds 600–619. Construct low and high peak forecasts (7 and 23 turns) with the same number of each within every realized turn-count bin for every compared condition and seed. The independent arm permutes assignments inside each bin. The correlated arms preferentially assign each forecast sign to alternating arrival-time blocks, with a phase offset per seed and random tie breaks inside sign groups. This offline construction uses realized turn counts only to match the error distribution exactly. The scheduler receives the assigned forecast and the same online observations as before.

The primary contrast is 300-second correlated blocks versus independently ordered forecasts for the union gate. Hypothesize that correlation reduces full-horizon completions and increases P95 first-request dispatch wait. Report additive and count baselines, and 60- and 900-second block lengths as sensitivity checks. Report adjacent-arrival sign agreement, mean absolute and signed forecast errors, terminal unfinished sessions, and reservation overrun events. Pair by seed and bootstrap whole seeds. An increase in average hold-back or overruns cannot establish worse throughput on its own. The forecast patterns are controlled stress conditions rather than estimates of error correlation in production.

### Bounded bypass and fairness protocol

At 0.22 sessions/s use the established 300,000-token union gate, 15-turn forecast, and count cap of 24. Use independent seed IDs 700–719 and two already specified family mixes, static strong sharing and weak-to-strong shift at 4,300 s. Compare strict FIFO union, bounded bypass union, and the count cap. Bypass can admit the first fitting request among the next eight queued starts, at most twice per blocked head. Disable bypass when the head has waited 30 s and always admit the head first when it fits. The same physical allocator and session forecasts run in both union arms.

Primary outcome is fraction of eligible first arrivals dispatched within 120 s. Count unserved arrivals as failures when they had at least 120 s of observation. Report overall results and subgroup results for rare families (groups 4 and 5), other shared families, and private arrivals. Also report completed sessions, P95 first dispatch wait among dispatched arrivals, and actual bypass counts. The prespecified trade-off is higher overall on-time dispatch with no more than a two-percentage-point decline for rare families. Report intervals as well as medians and do not pool the two workloads when judging the trade-off.

### Correlation with informative task-size forecasts

Repeat the correlated-error test on seeds 800–819, comparing independent ordering with 300-second blocks. Give each session one of two visible task classes with equal probability. Generate the actual number of turns and tool gaps from the reference trajectory generator using class-specific mean turn counts of 8 and 22, each capped at 60. Use its class mean as the forecast center and apply ±5-turn perturbations. The offline assignment matches forecast signs within the joint class and realized-turn-count bins, so both ordering arms have identical signed-error distributions and forecast histograms. Fix arrivals, prefix families, gates, and all other parameters. Use the same primary completion and P95 first-dispatch contrasts as the original correlation experiment.

### Shrinkage check for informative forecasts

On the same 20 informative-task seeds, repeat the independent and 300-second correlated conditions with forecasts shrunk toward the visible class mean. Use ±2 turns in place of ±5, preserving each session's forecast sign, arrivals, tool delays, and context trajectory. The shrinkage weight is fixed at 0.4. The comparator is the unshrunk policy with the identical seed and forecast sign order. Report full-horizon completions and P95 first-dispatch wait; also report whether shrinkage closes the deficit versus the count cap. This is a paired intervention on synthetic forecast noise with a known class prior. It does not evaluate a learned calibration method.

### Forecast timing, shrinkage, and fairness results

**Matched error distributions, different timing.** Across seeds 600–619, every correlated treatment exactly matched the independent arm's multiset of signed forecast errors for each seed. With 300-second blocks, adjacent arrivals agreed in forecast sign 85.7% of the time versus 50.2% in the independent arm. Paired 95% seed-bootstrap intervals for the union gate are below.

| Error ordering | Change in completed sessions vs. independent | Change in P95 first-dispatch wait | Union completions vs. matched additive |
| --- | ---: | ---: | ---: |
| Independent | Reference | Reference | +5.57% [+5.14, +5.97] |
| 60 s blocks | −0.52% [−0.85, −0.22] | +51 s [+16, +85] | +5.07% [+4.53, +5.57] |
| 300 s blocks | −2.88% [−3.64, −2.23] | +188 s [+140, +240] | +3.12% [+2.47, +3.76] |
| 900 s blocks | −3.40% [−4.43, −2.48] | +146 s [+70, +229] | +2.71% [+1.89, +3.48] |

The 300-second condition produced 822 additional reservation-overrun events on average for the union gate [696, 953]. These count observed growth events while projected demand exceeds the gate budget, not physical allocation failures. The matched additive gate also degraded under 300-second correlation, with 0.58% fewer completions [0.31%, 0.83% fewer] and 95 s longer P95 wait [70, 121]. The tuned count cap does not consult the forecasts. Under 300-second correlation the union gate completed 5.86% fewer sessions than count [4.78%, 6.91% fewer]. The independent versus clustered assignments are controlled stress patterns, not production measurements of error autocorrelation.

**Task class and shrinkage.** On fresh seeds 800–819 with visible task-size classes, the 300-second condition still reduced union completions by 0.67% [0.39%, 0.99% fewer] and raised P95 wait by 66 s [43, 89]. This workload and its forecast amplitude differ from the first experiment, so the change in magnitude cannot be attributed uniquely to task-class information. Shrinking the perturbation from ±5 to ±2 turns in the matched correlated runs lowered mean absolute error from 7,030 to 6,565 tokens. It yielded 1.49% more completions [1.24%, 1.76%] and 94 s shorter P95 wait [78, 108 s shorter] versus the unshrunk union gate. Shrinkage also helped the independent-ordering arm by 1.08% [0.89%, 1.28%] in completions. After shrinkage the correlated union arm was +0.57% versus the tuned count cap [−1.69%, +2.85%]. The intervention used a visible synthetic task-class prior rather than a learned calibrator.

**Bounded bypass.** Across seeds 700–719, the bypass gate issued only 1.4 bypasses per run in the strong arm and 1.2 in the weak-to-strong arm. The change in on-time dispatch was +0.031 percentage points [−0.165, +0.242] and +0.017 points [−0.005, +0.048], respectively. Rare-family changes were −0.019 and +0.061 points, with intervals above the prespecified −2-point non-inferiority margin. The tested rule met that margin but did not establish an overall gain. The 30-second head-wait guard limited opportunities under sustained queueing. Raising that guard would be a new fairness trade-off, not implied by this result. The count cap's on-time fractions were 21.08% and 16.38% compared with vanilla union's 19.35% and 13.99% in the two scenarios.

Raw results are in `results/fork-admission-correlated*/` and `results/fork-admission-fairness/`. The new figure is `results/fork-correlated-effects.png`. The sharing-disabled upstream regression again matched all 18 archived comparison cases, excluding wall-clock timings.

The targeted fork suite passed 141 tests with six upstream skips. The standalone suite passed 11 tests. The stress source snapshot is `results/fork-stress-source.patch`, checked against the pinned upstream checkout.

### Causal forecast shrinkage comparison

Use independent seeds 900–919 with the existing informative-task workload, independently ordered forecasts and 300-second correlated blocks. Forecast centers are the visible 8- and 22-turn task priors. Compare raw forecasts, fixed shrinkage to 40% of each forecast's deviation from its task prior, and adaptive shrinkage to the same factor only when the last 16 observed forecast deviations (including the candidate) have absolute signed sum at least 60% of their absolute sum. Use whole-turn rounded predictions. This is an input-signal controller. It uses arrival-time forecasts and priors, and never uses actual future lengths, forecast errors, or gate outcomes. Freeze all three rules and the tuned count cap of 24. Compare paired completion counts and P95 first-dispatch waits for both orderings. Report the number of forecasts modified. Fixed shrinkage is the key baseline for deciding whether monitoring adds value.

### Timestamped TraceLab residual analysis protocol

Use the public TraceLab v0.0.2 JSONL release. Group rounds by provider and session ID. Require a valid recorded round zero and at least one positive input-token count. Use the earliest parseable event timestamp in round zero as the session-start proxy. Predict the maximum observed input-plus-output tokens during the next 30 minutes from initial input length and provider. Exclude starts in the final 30 minutes of each provider's observed coverage. The target is a client-side recorded context proxy, not physical KV occupancy. It includes single-round sessions. A timestamped session after round zero contributes only if its recorded event time lies in the horizon.

Fit on the earliest 60% of each provider's eligible sessions and retain the remaining 40% chronologically. Predict initial input plus the training median excess peak in each provider/initial-input quartile. The primary statistic is the fraction of adjacent held-out starts within the same provider and 300 seconds of one another for which both residuals are positive. Compare against 2,000 permutations of the held-out signed residuals within provider, UTC start day, and fixed initial-input bin. This preserves residual distributions and coarse temporal drift at the observed start epochs. Report one-sided permutation results per provider as context alongside the pooled statistic. Keep raw data outside the project, retain no identifiers or timestamps in the result summary, and attribute the release. The trace has no verified cross-session block identity for this analysis, so do not infer shared KV or server co-location.

The primary TraceLab comparison was followed by two exploratory controls that tighten the permutation strata by pseudonymous project or by pseudonymous user in addition to provider, day, and initial-input bin. These controls ask whether the observed timing pattern survives work-mix differences already visible in the trace. They can also reduce the number of permutable observations and make the null distributions more conservative. No IDs are written to result files.

### TraceLab timing and causal controller results

Analyzed 665,453 recorded rounds from the public [TraceLab v0.0.2 release](https://github.com/uw-syfi/TraceLab/releases/tag/v0.0.2). After the timestamp and coverage filters, the chronological held-out sets contained 2,121 Claude sessions and 1,059 Codex sessions. The test had 1,760 adjacent same-provider start pairs within 300 seconds. The statistic is the share of adjacent pairs in which both forecasts underestimated the recorded 30-minute peak.

| Comparison | Observed pairs | Shuffle expectation | Excess |
| --- | ---: | ---: | ---: |
| Provider, UTC day, initial-input bin | 42.73% | 37.98% | +4.75 pp |
| Also match pseudonymous project | 42.73% | 40.01% | +2.72 pp |
| Also match pseudonymous user | 42.73% | 40.12% | +2.60 pp |

The primary shuffle reference interval was [36.70%, 39.32%]. Project and user intervals were [38.92%, 41.08%] and [38.98%, 41.19%]. No draw among 2,000 shuffles reached the observed pooled rate in any of the three comparisons (plus-one permutation p = 1/2001). The provider-level primary excesses were +5.24 pp for Claude (1,306 pairs) and +3.34 pp for Codex (454 pairs). The primary predictor underestimated 64.8% and 36.8% of the respective held-out sessions, which is why shuffling preserves provider and other strata. The project/user controls had fewer exchangeable observations. The permutation tests use exchangeability within the specified strata as their null, so remaining local workload changes are possible explanations. Event timestamps are client-side proxies, and the analysis establishes neither co-location on a serving replica nor cross-session sharing. The raw public trace remains outside the project. Only aggregate outcomes and its SHA-256 are in `results/tracelab-error-timing*.json`.

The separate simulated controller check used fresh seeds 900–919 and the informative-task setting. At 300-second forecast correlation, causal shrinkage raised completions **0.92%** [0.60%, 1.25%] and reduced P95 first-dispatch wait by **63 s** [44, 83 s] versus raw forecasts. Fixed shrinkage did better, **+1.29%** [0.99%, 1.60%] and **−84 s** [−106, −65]. Directly versus fixed, causal shrinkage completed **0.36% fewer** sessions [0.19%, 0.58% fewer] and had **21 s higher** P95 wait [10, 34]. Causal shrinkage modified a mean of 1,653 forecasts in the correlated runs and 39 with independent ordering, out of 2,113 per run. Its improvement over raw forecasts was unresolved under independent ordering. Fixed shrinkage still helped with independent ordering. Neither controller established a completion improvement versus the tuned count cap. These experiments support the timestamped trace timing signal and the simulated utility of a simple prior, while the tested adaptive detector brought no advantage over fixed shrinkage.

The simulation summary is in `results/fork-admission-adaptive/manifest.json` and the comparison graphic is `results/trace-and-controller.png`. The targeted test subset passed 44 tests.

## Figures for sharing

The [figure guide](figures/README.md) provides the frozen-policy admission comparison, the independent burst-recovery replication, and the TraceLab shuffle comparison. Each caption identifies its evidence source, the comparison unit, and the meaning of any error bars.
