# RQ0 results - rq0-all-groups-smoke-qasmfix

- Dataset: **qsimbenchplusplus_mqt_4_14_cpu**; snapshot: 90920baa018f408725bc58b1570199b163b90a06
- Status: SMOKE/PARTIAL - not scientific evidence
- Scenarios: 880; observation rows: 7040
- Budgets: [2000] total shots; repeats: 1
- Consensus lambda: 5.0; shrinkage: 0.5
- Main reference: exact ideal probabilities; secondary: equivalent pooled 500k empirical ideal.
- Ideal references are NOT supplied to aggregation policies.
- Conditional count resampling is NOT true chronological measurement replay.

## Held-out summary

| Allocation | QPUs | Total shots | Policy | Mean ideal TVD | TVD <= 0.05 | N |
|---|---:|---:|---|---:|---:|---:|
| equal | 2 | 2000 | consensus | 0.25530 | 14.3% | 335 |
| equal | 2 | 2000 | pool | 0.25530 | 14.3% | 335 |
| equal | 2 | 2000 | robust_consensus | 0.25530 | 14.3% | 335 |
| equal | 2 | 2000 | uniform | 0.25530 | 14.3% | 335 |
| single | 1 | 2000 | single | 0.37686 | 8.1% | 2680 |
| unequal | 2 | 2000 | consensus | 0.25989 | 12.2% | 335 |
| unequal | 2 | 2000 | pool | 0.25704 | 12.8% | 335 |
| unequal | 2 | 2000 | robust_consensus | 0.25989 | 12.2% | 335 |
| unequal | 2 | 2000 | uniform | 0.25989 | 12.2% | 335 |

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
