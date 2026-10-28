# RQ1 exhaustive QPU-subset study

- Subsets of 8 noisy backends, sizes 2..8: 247.
- Nested add-one-device edges: 960.
- Paired circuit/seed/budget/replay units: 7920.
- Full source workloads: 88.
- This is a post-hoc exploratory extension of the completed RQ1 campaign.
- No stopping or weight selection sees ideal information; ideal is used in evaluation only.
- Relative tolerance compares additional signed TVD to the matched fixed-shot ideal-TVD error.
- F has zero degradation by definition; F tolerance rates are tautological.
- Full-budget trials automatically pass; early-stop conditional rates are reported separately.
- All comparisons of subset sizes hold the TOTAL shot ceiling fixed.
- A larger subset necessarily gets fewer shots per QPU at the same ceiling.
- Marginal QPU changes reflect membership plus altered shot splitting and possibly pilot weights.

## Held-out frozen consensus, 40k-shot ceiling, epsilon=0.005

| QPUs | Subsets | F mean TVD | H mean shots | H savings | H signed TVD increase | H within 1% if early | H within 5% if early |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 28 | 0.31492 | 18976 | 52.6% | +0.001133 | 61.5% | 80.4% |
| 3 | 56 | 0.27967 | 21131 | 47.2% | +0.000775 | 59.9% | 84.0% |
| 4 | 70 | 0.27300 | 22650 | 43.4% | +0.000608 | 60.4% | 83.5% |
| 5 | 56 | 0.27017 | 23827 | 40.4% | +0.000481 | 62.3% | 85.9% |
| 6 | 28 | 0.26855 | 24825 | 37.9% | +0.000404 | 64.5% | 87.3% |
| 7 | 8 | 0.26751 | 25676 | 35.8% | +0.000352 | 64.7% | 87.5% |
| 8 | 1 | 0.26678 | 26409 | 34.0% | +0.000349 | 64.3% | 88.2% |

## Data files

- by_subset_size.csv: m=2..8, per-policy cost, ideal degradation, tolerance compliance and clustered uncertainty.
- single_summary.csv and single_by_backend.csv: m=1 fixed and StableShots controls (separate stopping rule).
- by_exact_subset.csv: backend combination and algorithm-family breakdown.
- by_algorithm.csv: family-specific m-way sensitivity.
- by_algorithm_size.csv: algorithm/qubit-size-specific m-way sensitivity.
- composition_dispersion.csv: for each workload and subset size, the mean spread across all member combinations in matched replays.
- marginal_add_one_qpu.csv: all paired nested S -> S+q edges; negative ideal-TVD change indicates a fidelity improvement.
- resource_summary.json and resource_timeseries.csv: job and host CPU/RAM instrumentation.

## Scientific safeguards

- No oracle best-subset choice: descriptive comparisons only; deployable subset selection requires another independent validation design.
- Different subset sizes share noisy data and overlap; bootstrap by algorithm-size workload, not subset.
- Fixed pilot: 200 shots/QPU; at B=2000 and m>=5 there are fewer than six eligible checks per QPU, so detector-based early stopping cannot occur by construction.
- Streams are synthetic iid resampling from archived noisy fake-device histograms, not live hardware.
- Keep the original RQ1 v1 and relative-degradation v1c results immutable.

## CPU and RAM instrumentation

- Workers: 16; wall duration: 48909.907 s.
- Sampled average/peak job CPU: 6.7426/17.266 cores.
- Sampled average/peak job RSS: 3848.67/5249.371 MiB.
- Host CPU busy average/peak: 18.4186/95.4%.
- Minimum host available memory: 689.692 GiB.
- Profiling only; CPU time and RAM are not fidelity-cost objectives.
