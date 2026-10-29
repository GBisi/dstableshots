# RQ1 follow-up — G versus H-pause

**Exploratory, post-hoc. Not an independent confirmation.**

Source run: rq1f-2policy-full

Observations: 1,013,760; paired comparisons: 506,880; algorithm-size workload groups: 88.

Paired 95% intervals resample whole algorithm-size groups (1200 bootstrap samples, seed 20261028).

## Four-QPU primary comparison: frozen consensus and epsilon 0.005

| Ceiling | Patience | Mean H minus G shots | Mean H minus G ideal TVD | 95% CI (TVD) |
|---:|---:|---:|---:|---:|
| 10,000 | 3 | -22.6 | -0.000005 | [-0.000014, +0.000003] |
| 10,000 | 5 | -14.2 | -0.000004 | [-0.000010, +0.000002] |
| 20,000 | 3 | -52.1 | -0.000007 | [-0.000021, +0.000004] |
| 20,000 | 5 | -47.6 | -0.000013 | [-0.000023, -0.000005] |
| 40,000 | 3 | -56.2 | -0.000022 | [-0.000035, -0.000011] |
| 40,000 | 5 | -50.0 | -0.000005 | [-0.000012, +0.000000] |
| 60,000 | 3 | -61.6 | -0.000015 | [-0.000027, -0.000006] |
| 60,000 | 5 | -51.4 | -0.000007 | [-0.000018, +0.000003] |

## Files

- summary.csv: mean shots and mean ideal TVD by design cell and policy.
- paired_effects.csv: H minus G paired effect, tail, early-only tolerance, and cluster bootstrap intervals.
- stratified.csv: descriptive effects by algorithm and qubit size.

## Limitations

- Synthetic iid resampling from archived noisy-backend histograms, not live QPU streams.
- H-monitor is mathematically redundant with G under fixed synchronized weights.
- The H versus F-at-cost diagnostic selects fixed N retrospectively and is not a deployable fixed-shot baseline.
- Relative 5% tolerance refers to G ideal TVD, not TVD <= 0.05.
- The report does not compare policies against fixed F at the ceiling.
- Data have previously been inspected; uncertainty intervals do not turn this study into confirmatory evidence.
- No GitHub Actions, Git publishing, or raw observation copying is performed.
