# RQ1 results: rq1-v1-full-4w_new

- Status: FULL
- Workload groups: 88; observation rows: 887040
- Max budgets: [2000, 10000, 40000] total shots; epsilons: [0.005, 0.01]
- Frozen pilot: 200 target-circuit shots per device; no calibration circuits.
- Alpha: uniform or consensus learned from the 200-shot pilot, then frozen.
- Fixed slot plan; paused QPU shots are not reassigned.
- No true measured chronological order: synthetic iid draws from stored noisy aggregate counts.

## Held-out results (primary epsilon 0.005)

| Merger | QPUs | Budget ceiling | Architecture | Executed shots mean | Mean ideal TVD | TVD<=0.05 | Used fewer than cap |
|---|---:|---:|---|---:|---:|---:|---:|
| consensus_frozen | 2 | 2000 | F | 2000 | 0.37414 | 7.2% | 0.0% |
| consensus_frozen | 2 | 2000 | G | 1958 | 0.37413 | 7.2% | 7.4% |
| consensus_frozen | 2 | 2000 | H | 1950 | 0.37413 | 7.3% | 9.3% |
| consensus_frozen | 2 | 2000 | L | 1970 | 0.37412 | 7.3% | 8.1% |
| consensus_frozen | 3 | 2000 | F | 2000 | 0.34093 | 6.1% | 0.0% |
| consensus_frozen | 3 | 2000 | G | 1981 | 0.34093 | 6.1% | 5.7% |
| consensus_frozen | 3 | 2000 | H | 1980 | 0.34093 | 6.1% | 6.4% |
| consensus_frozen | 3 | 2000 | L | 1994 | 0.34092 | 6.2% | 4.8% |
| consensus_frozen | 4 | 2000 | F | 2000 | 0.32956 | 5.6% | 0.0% |
| consensus_frozen | 4 | 2000 | G | 1997 | 0.32956 | 5.6% | 1.5% |
| consensus_frozen | 4 | 2000 | H | 1997 | 0.32956 | 5.6% | 2.0% |
| consensus_frozen | 4 | 2000 | L | 1999 | 0.32956 | 5.6% | 1.0% |
| consensus_frozen | 2 | 10000 | F | 10000 | 0.33131 | 9.5% | 0.0% |
| consensus_frozen | 2 | 10000 | G | 7961 | 0.33140 | 9.3% | 38.9% |
| consensus_frozen | 2 | 10000 | H | 7817 | 0.33138 | 9.3% | 41.5% |
| consensus_frozen | 2 | 10000 | L | 8308 | 0.33127 | 9.6% | 37.6% |
| consensus_frozen | 3 | 10000 | F | 10000 | 0.29736 | 8.2% | 0.0% |
| consensus_frozen | 3 | 10000 | G | 8300 | 0.29733 | 8.0% | 35.9% |
| consensus_frozen | 3 | 10000 | H | 8247 | 0.29732 | 8.0% | 37.3% |
| consensus_frozen | 3 | 10000 | L | 8830 | 0.29723 | 8.1% | 29.6% |
| consensus_frozen | 4 | 10000 | F | 10000 | 0.28528 | 7.0% | 0.0% |
| consensus_frozen | 4 | 10000 | G | 8602 | 0.28525 | 7.1% | 29.2% |
| consensus_frozen | 4 | 10000 | H | 8575 | 0.28524 | 7.1% | 31.3% |
| consensus_frozen | 4 | 10000 | L | 9155 | 0.28519 | 7.3% | 25.9% |
| consensus_frozen | 2 | 40000 | F | 40000 | 0.31526 | 12.1% | 0.0% |
| consensus_frozen | 2 | 40000 | G | 19503 | 0.31630 | 10.9% | 76.8% |
| consensus_frozen | 2 | 40000 | H | 18947 | 0.31630 | 10.9% | 78.0% |
| consensus_frozen | 2 | 40000 | L | 21814 | 0.31573 | 11.9% | 74.6% |
| consensus_frozen | 3 | 40000 | F | 40000 | 0.28092 | 11.1% | 0.0% |
| consensus_frozen | 3 | 40000 | G | 21226 | 0.28174 | 10.1% | 71.2% |
| consensus_frozen | 3 | 40000 | H | 21127 | 0.28173 | 10.1% | 72.3% |
| consensus_frozen | 3 | 40000 | L | 25364 | 0.28114 | 10.8% | 61.4% |
| consensus_frozen | 4 | 40000 | F | 40000 | 0.26829 | 10.2% | 0.0% |
| consensus_frozen | 4 | 40000 | G | 22676 | 0.26893 | 10.2% | 65.7% |
| consensus_frozen | 4 | 40000 | H | 22605 | 0.26890 | 10.2% | 65.7% |
| consensus_frozen | 4 | 40000 | L | 27915 | 0.26839 | 10.2% | 54.5% |
| uniform | 2 | 2000 | F | 2000 | 0.37414 | 7.2% | 0.0% |
| uniform | 2 | 2000 | G | 1958 | 0.37413 | 7.2% | 7.4% |
| uniform | 2 | 2000 | H | 1949 | 0.37413 | 7.3% | 9.4% |
| uniform | 2 | 2000 | L | 1970 | 0.37412 | 7.3% | 8.1% |
| uniform | 3 | 2000 | F | 2000 | 0.37242 | 6.2% | 0.0% |
| uniform | 3 | 2000 | G | 1986 | 0.37242 | 6.2% | 4.1% |
| uniform | 3 | 2000 | H | 1983 | 0.37241 | 6.2% | 6.0% |
| uniform | 3 | 2000 | L | 1994 | 0.37241 | 6.2% | 4.8% |
| uniform | 4 | 2000 | F | 2000 | 0.36567 | 3.8% | 0.0% |
| uniform | 4 | 2000 | G | 1999 | 0.36567 | 3.8% | 0.7% |
| uniform | 4 | 2000 | H | 1998 | 0.36567 | 3.8% | 1.5% |
| uniform | 4 | 2000 | L | 1999 | 0.36567 | 3.8% | 1.0% |
| uniform | 2 | 10000 | F | 10000 | 0.33131 | 9.5% | 0.0% |
| uniform | 2 | 10000 | G | 7961 | 0.33140 | 9.3% | 38.9% |
| uniform | 2 | 10000 | H | 7817 | 0.33138 | 9.3% | 41.5% |
| uniform | 2 | 10000 | L | 8308 | 0.33127 | 9.6% | 37.6% |
| uniform | 3 | 10000 | F | 10000 | 0.32975 | 8.2% | 0.0% |
| uniform | 3 | 10000 | G | 8493 | 0.32976 | 8.0% | 33.3% |
| uniform | 3 | 10000 | H | 8333 | 0.32973 | 8.0% | 37.3% |
| uniform | 3 | 10000 | L | 8830 | 0.32963 | 8.1% | 29.6% |
| uniform | 4 | 10000 | F | 10000 | 0.32240 | 5.0% | 0.0% |
| uniform | 4 | 10000 | G | 8846 | 0.32237 | 5.2% | 27.0% |
| uniform | 4 | 10000 | H | 8722 | 0.32235 | 5.2% | 31.6% |
| uniform | 4 | 10000 | L | 9155 | 0.32231 | 5.3% | 25.9% |
| uniform | 2 | 40000 | F | 40000 | 0.31526 | 12.1% | 0.0% |
| uniform | 2 | 40000 | G | 19503 | 0.31630 | 10.9% | 76.8% |
| uniform | 2 | 40000 | H | 18947 | 0.31630 | 10.9% | 78.0% |
| uniform | 2 | 40000 | L | 21814 | 0.31573 | 11.9% | 74.6% |
| uniform | 3 | 40000 | F | 40000 | 0.31369 | 11.2% | 0.0% |
| uniform | 3 | 40000 | G | 21869 | 0.31444 | 10.1% | 70.6% |
| uniform | 3 | 40000 | H | 21338 | 0.31440 | 10.1% | 71.7% |
| uniform | 3 | 40000 | L | 25364 | 0.31386 | 10.8% | 61.4% |
| uniform | 4 | 40000 | F | 40000 | 0.30579 | 8.2% | 0.0% |
| uniform | 4 | 40000 | G | 23771 | 0.30633 | 8.2% | 64.9% |
| uniform | 4 | 40000 | H | 23001 | 0.30630 | 8.3% | 65.2% |
| uniform | 4 | 40000 | L | 27915 | 0.30585 | 8.3% | 54.5% |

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

- Workers: 4; wall duration: 1136.159 s.
- Sampled average/peak job CPU: 3.1652/13.512 cores.
- Sampled average/peak job RSS: 2638.5825/3891.629 MiB.
- Host CPU busy average/peak: 1.6317/6.0%.
- Minimum host available memory: 900.864 GiB.
- Profiling only; CPU time and RAM are not fidelity-cost objectives.
