# RQ1 results: rq1-source-smoke

- Status: PARTIAL/SMOKE - NOT scientific evidence
- Workload groups: 14; observation rows: 4480
- Max budgets: [2000] total shots; epsilons: [0.005]
- Frozen pilot: 200 target-circuit shots per device; no calibration circuits.
- Alpha: uniform or consensus learned from the 200-shot pilot, then frozen.
- Fixed slot plan; paused QPU shots are not reassigned.
- No true measured chronological order: synthetic iid draws from stored noisy aggregate counts.

## Held-out results (primary epsilon 0.005)

| Merger | QPUs | Budget ceiling | Architecture | Executed shots mean | Mean ideal TVD | TVD<=0.05 | Used fewer than cap |
|---|---:|---:|---|---:|---:|---:|---:|
| consensus_frozen | 2 | 2000 | F | 2000 | 0.51520 | 12.5% | 0.0% |
| consensus_frozen | 2 | 2000 | G | 1888 | 0.51511 | 12.5% | 13.3% |
| consensus_frozen | 2 | 2000 | H | 1869 | 0.51520 | 12.5% | 16.7% |
| consensus_frozen | 2 | 2000 | L | 1908 | 0.51519 | 12.5% | 16.7% |
| consensus_frozen | 3 | 2000 | F | 2000 | 0.50363 | 12.5% | 0.0% |
| consensus_frozen | 3 | 2000 | G | 1940 | 0.50369 | 12.5% | 12.5% |
| consensus_frozen | 3 | 2000 | H | 1939 | 0.50369 | 12.5% | 14.2% |
| consensus_frozen | 3 | 2000 | L | 1984 | 0.50366 | 12.5% | 10.0% |
| consensus_frozen | 4 | 2000 | F | 2000 | 0.47123 | 16.7% | 0.0% |
| consensus_frozen | 4 | 2000 | G | 1988 | 0.47118 | 16.7% | 5.8% |
| consensus_frozen | 4 | 2000 | H | 1987 | 0.47118 | 16.7% | 8.3% |
| consensus_frozen | 4 | 2000 | L | 1997 | 0.47121 | 16.7% | 5.8% |
| uniform | 2 | 2000 | F | 2000 | 0.51520 | 12.5% | 0.0% |
| uniform | 2 | 2000 | G | 1888 | 0.51511 | 12.5% | 13.3% |
| uniform | 2 | 2000 | H | 1869 | 0.51520 | 12.5% | 16.7% |
| uniform | 2 | 2000 | L | 1908 | 0.51519 | 12.5% | 16.7% |
| uniform | 3 | 2000 | F | 2000 | 0.52740 | 12.5% | 0.0% |
| uniform | 3 | 2000 | G | 1943 | 0.52745 | 12.5% | 10.8% |
| uniform | 3 | 2000 | H | 1942 | 0.52744 | 12.5% | 13.3% |
| uniform | 3 | 2000 | L | 1984 | 0.52743 | 12.5% | 10.0% |
| uniform | 4 | 2000 | F | 2000 | 0.49905 | 12.5% | 0.0% |
| uniform | 4 | 2000 | G | 1993 | 0.49903 | 12.5% | 3.3% |
| uniform | 4 | 2000 | H | 1991 | 0.49903 | 12.5% | 7.5% |
| uniform | 4 | 2000 | L | 1997 | 0.49903 | 12.5% | 5.8% |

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

- Workers: 4; wall duration: 20.141 s.
- Sampled average/peak job CPU: 2.6606/15.625 cores.
- Sampled average/peak job RSS: 1304.4192/1928.246 MiB.
- Host CPU busy average/peak: 1.0889/3.7%.
- Minimum host available memory: 906.126 GiB.
- Profiling only; CPU time and RAM are not fidelity-cost objectives.
