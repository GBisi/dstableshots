# RQ0 results - rq0-v1-full-4w

- Dataset: **qsimbenchplusplus_mqt_4_14_cpu**; snapshot: 90920baa018f408725bc58b1570199b163b90a06
- Status: FULL experimental execution
- Scenarios: 1219680; observation rows: 4910400
- Budgets: [2000, 10000, 40000] total shots; repeats: 3
- Consensus lambda: 5.0; shrinkage: 0.5
- Main reference: exact ideal probabilities; secondary: equivalent pooled 500k empirical ideal.
- Ideal references are NOT supplied to aggregation policies.
- Conditional count resampling is NOT true chronological measurement replay.

## Held-out summary

| Allocation | QPUs | Total shots | Policy | Mean ideal TVD | TVD <= 0.05 | N |
|---|---:|---:|---|---:|---:|---:|
| equal | 2 | 2000 | consensus | 0.37368 | 6.7% | 28140 |
| equal | 2 | 2000 | pool | 0.37368 | 6.7% | 28140 |
| equal | 2 | 2000 | robust_consensus | 0.37368 | 6.7% | 28140 |
| equal | 2 | 2000 | uniform | 0.37368 | 6.7% | 28140 |
| equal | 3 | 2000 | consensus | 0.33990 | 5.4% | 56280 |
| equal | 3 | 2000 | pool | 0.37246 | 5.5% | 56280 |
| equal | 3 | 2000 | robust_consensus | 0.35594 | 5.4% | 56280 |
| equal | 3 | 2000 | uniform | 0.37246 | 5.4% | 56280 |
| equal | 4 | 2000 | consensus | 0.33410 | 5.9% | 70350 |
| equal | 4 | 2000 | pool | 0.37172 | 4.3% | 70350 |
| equal | 4 | 2000 | robust_consensus | 0.35261 | 4.3% | 70350 |
| equal | 4 | 2000 | uniform | 0.37172 | 4.3% | 70350 |
| equal | 2 | 10000 | consensus | 0.33036 | 9.3% | 28140 |
| equal | 2 | 10000 | pool | 0.33036 | 9.3% | 28140 |
| equal | 2 | 10000 | robust_consensus | 0.33036 | 9.3% | 28140 |
| equal | 2 | 10000 | uniform | 0.33036 | 9.3% | 28140 |
| equal | 3 | 10000 | consensus | 0.29572 | 7.5% | 56280 |
| equal | 3 | 10000 | pool | 0.32919 | 7.5% | 56280 |
| equal | 3 | 10000 | robust_consensus | 0.31226 | 7.5% | 56280 |
| equal | 3 | 10000 | uniform | 0.32919 | 7.5% | 56280 |
| equal | 4 | 10000 | consensus | 0.28994 | 7.9% | 70350 |
| equal | 4 | 10000 | pool | 0.32852 | 6.1% | 70350 |
| equal | 4 | 10000 | robust_consensus | 0.30900 | 6.1% | 70350 |
| equal | 4 | 10000 | uniform | 0.32852 | 6.1% | 70350 |
| equal | 2 | 40000 | consensus | 0.31360 | 12.6% | 28140 |
| equal | 2 | 40000 | pool | 0.31360 | 12.6% | 28140 |
| equal | 2 | 40000 | robust_consensus | 0.31360 | 12.6% | 28140 |
| equal | 2 | 40000 | uniform | 0.31360 | 12.6% | 28140 |
| equal | 3 | 40000 | consensus | 0.27899 | 10.7% | 56280 |
| equal | 3 | 40000 | pool | 0.31248 | 10.7% | 56280 |
| equal | 3 | 40000 | robust_consensus | 0.29557 | 10.7% | 56280 |
| equal | 3 | 40000 | uniform | 0.31248 | 10.7% | 56280 |
| equal | 4 | 40000 | consensus | 0.27346 | 11.1% | 70350 |
| equal | 4 | 40000 | pool | 0.31184 | 9.2% | 70350 |
| equal | 4 | 40000 | robust_consensus | 0.29246 | 9.2% | 70350 |
| equal | 4 | 40000 | uniform | 0.31184 | 9.2% | 70350 |
| single | 1 | 2000 | single | 0.37677 | 8.3% | 8040 |
| single | 1 | 10000 | single | 0.33306 | 12.0% | 8040 |
| single | 1 | 40000 | single | 0.31597 | 15.8% | 8040 |
| unequal | 2 | 2000 | consensus | 0.37715 | 6.6% | 28140 |
| unequal | 2 | 2000 | pool | 0.37409 | 6.6% | 28140 |
| unequal | 2 | 2000 | robust_consensus | 0.37715 | 6.6% | 28140 |
| unequal | 2 | 2000 | uniform | 0.37715 | 6.6% | 28140 |
| unequal | 3 | 2000 | consensus | 0.34175 | 5.3% | 56280 |
| unequal | 3 | 2000 | pool | 0.37243 | 5.5% | 56280 |
| unequal | 3 | 2000 | robust_consensus | 0.35920 | 5.3% | 56280 |
| unequal | 3 | 2000 | uniform | 0.37748 | 5.2% | 56280 |
| unequal | 4 | 2000 | consensus | 0.33573 | 5.8% | 70350 |
| unequal | 4 | 2000 | pool | 0.37182 | 4.3% | 70350 |
| unequal | 4 | 2000 | robust_consensus | 0.35615 | 4.1% | 70350 |
| unequal | 4 | 2000 | uniform | 0.37804 | 4.1% | 70350 |
| unequal | 2 | 10000 | consensus | 0.33205 | 9.2% | 28140 |
| unequal | 2 | 10000 | pool | 0.33034 | 9.3% | 28140 |
| unequal | 2 | 10000 | robust_consensus | 0.33205 | 9.2% | 28140 |
| unequal | 2 | 10000 | uniform | 0.33205 | 9.2% | 28140 |
| unequal | 3 | 10000 | consensus | 0.29675 | 7.5% | 56280 |
| unequal | 3 | 10000 | pool | 0.32962 | 7.7% | 56280 |
| unequal | 3 | 10000 | robust_consensus | 0.31399 | 7.4% | 56280 |
| unequal | 3 | 10000 | uniform | 0.33201 | 7.4% | 56280 |
| unequal | 4 | 10000 | consensus | 0.29089 | 7.8% | 70350 |
| unequal | 4 | 10000 | pool | 0.32918 | 6.3% | 70350 |
| unequal | 4 | 10000 | robust_consensus | 0.31092 | 6.1% | 70350 |
| unequal | 4 | 10000 | uniform | 0.33221 | 6.1% | 70350 |
| unequal | 2 | 40000 | consensus | 0.31436 | 12.3% | 28140 |
| unequal | 2 | 40000 | pool | 0.31433 | 12.6% | 28140 |
| unequal | 2 | 40000 | robust_consensus | 0.31436 | 12.3% | 28140 |
| unequal | 2 | 40000 | uniform | 0.31436 | 12.3% | 28140 |
| unequal | 3 | 40000 | consensus | 0.27964 | 10.1% | 56280 |
| unequal | 3 | 40000 | pool | 0.31306 | 10.8% | 56280 |
| unequal | 3 | 40000 | robust_consensus | 0.29653 | 9.9% | 56280 |
| unequal | 3 | 40000 | uniform | 0.31385 | 9.7% | 56280 |
| unequal | 4 | 40000 | consensus | 0.27404 | 10.4% | 70350 |
| unequal | 4 | 40000 | pool | 0.31231 | 9.5% | 70350 |
| unequal | 4 | 40000 | robust_consensus | 0.29353 | 8.1% | 70350 |
| unequal | 4 | 40000 | uniform | 0.31366 | 7.8% | 70350 |

## Interpretation safeguards

- Device agreement is not proof of ideal fidelity.
- A and B coincide under exactly equal per-QPU shots.
- For two QPUs, symmetric leave-one-out TVD produces equal consensus weights.
- This experiment measures total measurement cost, not latency.
- Paired effects resample algorithm-size clusters; synthetic draws are not independent circuits.
- Negative or adverse effects must be reported.

## Files

- summary.csv: overall results by split, method, budget and subset size.
- stratified.csv: algorithm/qubit-size breakdown.
- paired_effects.csv: paired effects and clustered bootstrap intervals.
- fidelity_vs_shots_*.png: held-out mean TVD curves.
- manifest.json: reproducibility parameters.
- reference_diagnostics.json: ideal-reference checks.
- Full raw observations remain local in outputs/rq0/<run-id>/.

## Execution resource utilization

- Workers: 4; wall time: 1129.886 s.
- Job RSS (sampled): average 2593.1494 MiB; peak 3896.57 MiB.
- Job CPU utilization: average 2.2745 cores; peak sampled 13.779 cores.
- Host CPU busy: average 1.211%; peak 5.0%.
- Host available RAM: minimum 906.151 GiB.
- See resource_summary.json and resource_timeseries.csv for definitions and samples.
