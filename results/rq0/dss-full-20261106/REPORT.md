# RQ0 v2 — All-subset fidelity versus shot cost

**Complete:** 15,713,280 policy records; 88 algorithm-size groups; 247 multi-QPU subsets; eight singleton baselines.

## Selected held-out results, equal allocation, B=40k

| M | Method | Mean ideal TVD | TVD <= 0.05 |
|---:|---|---:|---:|
| 2 | consensus | 0.313597 | 12.63% |
| 2 | robust_consensus | 0.313597 | 12.63% |
| 2 | uniform | 0.313597 | 12.63% |
| 4 | consensus | 0.273461 | 11.12% |
| 4 | robust_consensus | 0.292460 | 9.22% |
| 4 | uniform | 0.311837 | 9.20% |
| 8 | consensus | 0.268713 | 12.24% |
| 8 | robust_consensus | 0.289579 | 5.97% |
| 8 | uniform | 0.310815 | 5.37% |

## Complete results
See summary.csv, by_workload.csv, by_exact_subset.csv,
by_workload_subset.csv.gz, and paired_vs_uniform.csv.
At fixed 40k on the test split, paired_vs_uniform.csv includes
workload-cluster bootstrap intervals (1200 resamples, unadjusted);
other comparisons have no interval and remain descriptive.
All comparisons are exploratory conditional replay, not physical QPU data.
No ideal/reference data informed any deployable method.
