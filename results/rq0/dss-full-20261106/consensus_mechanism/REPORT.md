# RQ0 v2 — Consensus-weight mechanism over all 247 subsets

**Completed source-histogram diagnostic only.** Original final-shot weights are taken from all 88 audited raw shards; no QPUs are re-executed. Full 100k-shot single-QPU records on each original circuit and seed give offline backend-to-ideal errors, which were **not available to the deployable RQ0 merger**.

Coverage: **3,912,480 paired distributed scenarios** from all 247 multi-QPU subsets, six total-shot budgets, two allocations and all algorithm-size groups and seeds.

## Learned weights and agreement with ideal source quality

Positive gain = TVD(uniform,ideal) minus TVD(consensus,ideal). Offline quality preference = mean source 100k-shot single-QPU TVD minus consensus-weighted mean source TVD (positive means the learned weights favor more faithful devices). Pair concordance tests whether the higher-weight device has lower offline source TVD.

| QPUs | Mean consensus gain | Harmed | Effective QPUs | Offline quality preference | Pair concordance |
|---:|---:|---:|---:|---:|---:|
| 2 | +0.000000 | 0.0% | 2.00 | +0.000000 | N/A, uniform weights |
| 3 | +0.033483 | 36.9% | 2.74 | +0.034248 | 57.1% |
| 4 | +0.038375 | 29.7% | 3.63 | +0.039400 | 55.7% |
| 5 | +0.040173 | 28.9% | 4.52 | +0.041370 | 53.2% |
| 6 | +0.041116 | 23.9% | 5.42 | +0.042434 | 51.1% |
| 7 | +0.041670 | 21.5% | 6.32 | +0.043106 | 49.4% |
| 8 | +0.042102 | 15.0% | 7.22 | +0.043579 | 48.0% |

Effective count = 1/sum(weights squared), not the number of executing QPUs. M=2 symmetric leave-one-out consensus has identical weights; ranking is statistically unidentifiable.

## FakeKyoto subset membership (M=4, B=40k)

| Kyoto | Scenarios | Mean gain | Fraction harmed | Offline preference |
|---|---:|---:|---:|---:|
| present | 35,175 | +0.072902 | 17.8% | +0.074292 |
| absent | 35,175 | +0.003849 | 41.7% | +0.004509 |

## All-eight backend weights (B=40k)

| Backend | Mean consensus weight | Fraction below 1/8 | Mean single-backend 100k ideal TVD | Fraction worst in subset |
|---|---:|---:|---:|---:|
| FakeAachen | 0.1140 | 64.2% | 0.15653 | 0.0% |
| FakeFez | 0.1372 | 14.1% | 0.20646 | 0.0% |
| FakeKawasaki | 0.1426 | 24.0% | 0.32985 | 9.0% |
| FakeKyiv | 0.1460 | 18.0% | 0.30177 | 0.9% |
| FakeKyoto | 0.0444 | 93.5% | 0.69022 | 89.9% |
| FakeMarrakesh | 0.1227 | 53.7% | 0.17800 | 0.0% |
| FakeSherbrooke | 0.1374 | 25.0% | 0.34656 | 0.0% |
| FakeTorino | 0.1556 | 6.3% | 0.27798 | 0.3% |

## Circuit-family failures (M=8, B=40k)

| Family | Consensus gain | Harmed | Source-quality preference | Pair concordance |
|---|---:|---:|---:|---:|
| ae | +0.017482 | 2.0% | +0.018560 | 53.1% |
| bv | +0.096370 | 0.0% | +0.096379 | 32.5% |
| dj | +0.083370 | 0.0% | +0.083449 | 34.1% |
| qaoa | +0.008618 | 16.7% | +0.008971 | 48.1% |
| qft | -0.000000 | 48.9% | +0.000032 | 55.3% |
| qnn | +0.066325 | 0.0% | +0.072162 | 60.7% |
| randomcircuit | -0.009326 | 75.2% | -0.008570 | 45.9% |
| vqe_real_amp | +0.052361 | 0.0% | +0.056666 | 62.5% |

## Shot-budget sensitivity (all eight QPUs)

| Total shots | Consensus gain | Effective QPUs | Offline preference | Harmed |
|---:|---:|---:|---:|---:|
| 10,000 | +0.042602 | 7.28 | +0.044946 | 13.3% |
| 20,000 | +0.042523 | 7.25 | +0.044382 | 14.3% |
| 40,000 | +0.042102 | 7.22 | +0.043579 | 15.0% |
| 60,000 | +0.041843 | 7.20 | +0.043166 | 17.2% |
| 80,000 | +0.041664 | 7.19 | +0.042866 | 20.2% |
| 100,000 | +0.041500 | 7.18 | +0.042639 | 20.8% |

## Exploratory workload-cluster uncertainty

These 95% bootstrap intervals resample the **algorithm-size workload groups**, not overlapping subset/repeat records. They use 1600 draws, seed 20261109, and are unadjusted, source-conditional and exploratory.

| QPUs | Metric | Estimate | 95% cluster-bootstrap CI | Clusters |
|---:|---|---:|---|---:|
| 4 | Consensus improvement in ideal TVD | +0.038375 | [+0.029481, +0.048150] | 67 |
| 4 | Offline weight–quality preference | +0.039400 | [+0.030482, +0.049119] | 67 |
| 8 | Consensus improvement in ideal TVD | +0.042102 | [+0.032527, +0.052033] | 67 |
| 8 | Offline weight–quality preference | +0.043579 | [+0.033935, +0.053486] | 67 |

## Conditional alignment versus actual consensus outcomes

This table uses ideal-labeled source quality only to stratify the retrospective results: it is **not** a deployable quality estimator or selection rule.

| QPUs | Offline alignment | N | Mean consensus gain | Fraction harmed |
|---:|---|---:|---:|---:|
| 4 | aligned | 50,923 | +0.056152 | 4.9% |
| 4 | not_aligned | 19,427 | -0.008221 | 94.7% |
| 8 | aligned | 878 | +0.049781 | 4.3% |
| 8 | not_aligned | 127 | -0.010987 | 89.0% |

## Interpretation and limits

- An archived backend's 100k single-device ideal TVD equals its original stored noisy histogram error to the exact ideal for the same circuit and seed. This supplies a finite-sample offline *evaluation reference*, not a calibration device.
- Strong positive alignment or Kyoto attenuation would support a backend-quality mechanism, but neither proves that a deployable subset selection policy can recognize those backends on fresh circuits.
- Wrong consensus weighting may arise from shared biased majorities, finite-shot empirical disagreement, or both; correlation in these diagnostics is not a causal mechanism.
- All 247 subsets share the same eight QPUs, source seeds and workloads. Scenario-level percentages are descriptive, not millions of independent validations. Use workload-clustered inference for new scientific claims.
- RQ0's weights come from full target-circuit measurements; RQ1/RQ2 freeze weights after 200 target-circuit shots. Treat these as distinct deployed estimators.
- Concern C (finite-source noisy histogram uncertainty) is unchanged, as requested. No temporal drift or physical-QPU performance can be inferred.

## Machine-readable exhaustive results

Overall, by_algorithm, by_workload, by_exact_subset, by_workload_subset (compressed), Kyoto-present/absent, and backend-weight-by-family tables are published alongside this report, with matching source-archive hashes in the manifest.

**Independent confirmation:** the frozen DSS-HA versus VAR-HA primary test remains unchanged and requires independently generated source circuits or noise conditions.
