# RQ1 results: rq1-parallel-compare-v1-1w

- Status: PARTIAL/SMOKE - NOT scientific evidence
- Workload groups: 12; observation rows: 7680
- Max budgets: [2000, 10000] total shots; epsilons: [0.005]
- Frozen pilot: 200 target-circuit shots per device; no calibration circuits.
- Alpha: uniform or consensus learned from the 200-shot pilot, then frozen.
- Fixed slot plan; paused QPU shots are not reassigned.
- No true measured chronological order: synthetic iid draws from stored noisy aggregate counts.

## Held-out results (primary epsilon 0.005)

| Merger | QPUs | Budget ceiling | Architecture | Executed shots mean | Mean ideal TVD | TVD<=0.05 | Used fewer than cap |
|---|---:|---:|---|---:|---:|---:|---:|
| consensus_frozen | 2 | 2000 | F | 2000 | 0.59471 | 0.0% | 0.0% |
| consensus_frozen | 2 | 2000 | G | 2000 | 0.59471 | 0.0% | 0.0% |
| consensus_frozen | 2 | 2000 | H | 2000 | 0.59471 | 0.0% | 0.0% |
| consensus_frozen | 2 | 2000 | L | 2000 | 0.59471 | 0.0% | 0.0% |
| consensus_frozen | 3 | 2000 | F | 2000 | 0.59681 | 0.0% | 0.0% |
| consensus_frozen | 3 | 2000 | G | 2000 | 0.59681 | 0.0% | 0.0% |
| consensus_frozen | 3 | 2000 | H | 2000 | 0.59681 | 0.0% | 0.0% |
| consensus_frozen | 3 | 2000 | L | 2000 | 0.59681 | 0.0% | 0.0% |
| consensus_frozen | 4 | 2000 | F | 2000 | 0.55961 | 0.0% | 0.0% |
| consensus_frozen | 4 | 2000 | G | 2000 | 0.55961 | 0.0% | 0.0% |
| consensus_frozen | 4 | 2000 | H | 2000 | 0.55961 | 0.0% | 0.0% |
| consensus_frozen | 4 | 2000 | L | 2000 | 0.55961 | 0.0% | 0.0% |
| consensus_frozen | 2 | 10000 | F | 10000 | 0.58953 | 0.0% | 0.0% |
| consensus_frozen | 2 | 10000 | G | 9560 | 0.58980 | 0.0% | 20.0% |
| consensus_frozen | 2 | 10000 | H | 9560 | 0.58980 | 0.0% | 20.0% |
| consensus_frozen | 2 | 10000 | L | 9934 | 0.58956 | 0.0% | 10.0% |
| consensus_frozen | 3 | 10000 | F | 10000 | 0.58930 | 0.0% | 0.0% |
| consensus_frozen | 3 | 10000 | G | 9870 | 0.58930 | 0.0% | 13.0% |
| consensus_frozen | 3 | 10000 | H | 9870 | 0.58930 | 0.0% | 13.0% |
| consensus_frozen | 3 | 10000 | L | 10000 | 0.58930 | 0.0% | 0.0% |
| consensus_frozen | 4 | 10000 | F | 10000 | 0.55579 | 0.0% | 0.0% |
| consensus_frozen | 4 | 10000 | G | 9960 | 0.55583 | 0.0% | 3.0% |
| consensus_frozen | 4 | 10000 | H | 9960 | 0.55583 | 0.0% | 3.0% |
| consensus_frozen | 4 | 10000 | L | 10000 | 0.55579 | 0.0% | 0.0% |
| uniform | 2 | 2000 | F | 2000 | 0.59471 | 0.0% | 0.0% |
| uniform | 2 | 2000 | G | 2000 | 0.59471 | 0.0% | 0.0% |
| uniform | 2 | 2000 | H | 2000 | 0.59471 | 0.0% | 0.0% |
| uniform | 2 | 2000 | L | 2000 | 0.59471 | 0.0% | 0.0% |
| uniform | 3 | 2000 | F | 2000 | 0.61571 | 0.0% | 0.0% |
| uniform | 3 | 2000 | G | 2000 | 0.61571 | 0.0% | 0.0% |
| uniform | 3 | 2000 | H | 2000 | 0.61571 | 0.0% | 0.0% |
| uniform | 3 | 2000 | L | 2000 | 0.61571 | 0.0% | 0.0% |
| uniform | 4 | 2000 | F | 2000 | 0.58473 | 0.0% | 0.0% |
| uniform | 4 | 2000 | G | 2000 | 0.58473 | 0.0% | 0.0% |
| uniform | 4 | 2000 | H | 2000 | 0.58473 | 0.0% | 0.0% |
| uniform | 4 | 2000 | L | 2000 | 0.58473 | 0.0% | 0.0% |
| uniform | 2 | 10000 | F | 10000 | 0.58953 | 0.0% | 0.0% |
| uniform | 2 | 10000 | G | 9560 | 0.58980 | 0.0% | 20.0% |
| uniform | 2 | 10000 | H | 9560 | 0.58980 | 0.0% | 20.0% |
| uniform | 2 | 10000 | L | 9934 | 0.58956 | 0.0% | 10.0% |
| uniform | 3 | 10000 | F | 10000 | 0.60939 | 0.0% | 0.0% |
| uniform | 3 | 10000 | G | 9882 | 0.60943 | 0.0% | 12.0% |
| uniform | 3 | 10000 | H | 9882 | 0.60943 | 0.0% | 12.0% |
| uniform | 3 | 10000 | L | 10000 | 0.60939 | 0.0% | 0.0% |
| uniform | 4 | 10000 | F | 10000 | 0.57998 | 0.0% | 0.0% |
| uniform | 4 | 10000 | G | 9960 | 0.58002 | 0.0% | 3.0% |
| uniform | 4 | 10000 | H | 9960 | 0.58002 | 0.0% | 3.0% |
| uniform | 4 | 10000 | L | 10000 | 0.57998 | 0.0% | 0.0% |

## Interpretation safeguards

- Compare BOTH shot savings and ideal TVD; stopping is not a fidelity guarantee.
- Original StableShots compares cumulative estimates to snapshots three batches earlier; its step size shrinks relative to sample size, regardless of ideal truth.
- RQ1 weight-freezing consensus is NOT the continuously recomputed consensus of RQ0.
- QPUs halted in L/H retain their current estimate and fixed merge weight.
- Statistical intervals resample algorithm-size clusters, not replay draws.
- Fixed-at-cap is not a matched-actual-shot comparator; interpret the cost/fidelity frontier.
- Source is fake backend noise simulation, not real QPU measurement traces.

## Reports

- summary.csv: shot cost, fidelity and cap-saving frequency by architecture.
- paired_effects.csv: matched stopping-policy contrasts with workload-cluster intervals.
- stratified.csv: algorithm/qubit-size breakdown.
- fidelity_vs_shots_*.png: held-out fidelity/cost frontiers.
- resource_summary.json and resource_timeseries.csv: CPU/RAM diagnostics.
- Full per-trial observations remain local in outputs/rq1/<run-id>/.

## CPU and RAM instrumentation

- Workers: 1; wall duration: 45.841 s.
- Sampled average/peak job CPU: 1.7545/14.314 cores.
- Sampled average/peak job RSS: 2559.6098/3361.086 MiB.
- Host CPU busy average/peak: 1.0474/2.7%.
- Minimum host available memory: 904.641 GiB.
- Profiling only; CPU time and RAM are not fidelity-cost objectives.
