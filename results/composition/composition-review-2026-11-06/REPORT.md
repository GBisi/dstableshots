# Exhaustive QPU composition and local-allocation scaling — reanalysis of completed data

**Produced:** 2026-11-06. **Nature:** exploratory descriptive reanalysis, not new noisy circuit simulation, not independent confirmation. Uses *all* registered RQ1-E add-one edge categories from the 247-subset universe and published RQ2 exact-subset/allocation effects. This is **not** the newly registered RQ0 v2 result.

## RQ1-E: fixed-shot effect of adding each named QPU

Comparison: **test workloads; matched F at exactly 40,000 total shots; epsilon 0.005; baseline subset size 2–7, all 960 logical add-one links across the full eight-device powerset.** Negative signed ideal TVD means adding that backend *improved* the resulting distribution. Descriptive weighted aggregation across all source subset sizes, all source seeds/replays and all original subset configurations. Each row aggregates multiple dependent overlapping subset edges; it must not be interpreted as an independent causal effect or a deployable oracle device selection.

| Added backend | Mean change, uniform merger | Mean change, frozen consensus merger | Improvement rate with consensus |
|---|---:|---:|---:|
| FakeAachen | -0.04046 | -0.04414 | 96.8% |
| FakeFez | -0.02700 | -0.03117 | 93.1% |
| FakeKawasaki | +0.00367 | +0.00636 | 27.7% |
| FakeKyiv | -0.00271 | -0.00135 | 38.5% |
| FakeKyoto | +0.09638 | +0.03382 | 7.1% |
| FakeMarrakesh | -0.03444 | -0.03899 | 97.1% |
| FakeSherbrooke | +0.00786 | +0.00976 | 26.1% |
| FakeTorino | -0.00934 | -0.00861 | 49.0% |

**Strong conditional pattern:** FakeAachen, FakeMarrakesh and FakeFez often improve the ensemble at this setting, whereas FakeKyoto strongly degrades it. The consensus merger attenuates (but does not eliminate) the average harm from adding FakeKyoto compared with uniform merging. Averaging across all starting subset sizes hides considerable structure.

## RQ1-E: scaling of add-one effects by initial subset size

Each row is an exhaustive, paired transition from **M to M+1** QPUs, with the same total shot ceiling B=40,000. All measurements are redistributed among M+1 devices. Frozen consensus pilots and weights can also change. Selected devices show the magnitude trend:

| Starting M | Add FakeAachen (consensus ΔTVD) | Add FakeMarrakesh | Add FakeKyoto |
|---:|---:|---:|---:|
| 2 | -0.08868 | -0.08071 | 0.05748 |
| 3 | -0.04440 | -0.03882 | 0.03630 |
| 4 | -0.03278 | -0.02838 | 0.02747 |
| 5 | -0.02653 | -0.02288 | 0.02237 |
| 6 | -0.02238 | -0.01928 | 0.01900 |
| 7 | -0.01939 | -0.01670 | 0.01653 |

**Interpretation:** At fixed total shots, the magnitude of marginal membership effects generally decreases as M grows for these three backends. The sign and strength may vary with circuit family, source subset and merger. The table does *not* isolate backend quality from changed shot division and merge weights.

## RQ2: when does extra local-convergence allocation information pay off?

Experiment A compares **DSS_HA − VAR_HA** at *exactly the same total shot count*, with frozen consensus, all QPU subsets of the indicated size, and all 88 algorithm–size workload groups. Negative means DSS_HA is better. Unadjusted 95% intervals are clustered by workload, and findings are exploratory.

| Total shots | M=2 ΔTVD | M=4 ΔTVD | M=8 ΔTVD |
|---:|---:|---:|---:|
| 10,000 | +0.000013 | +0.000014 | +0.000823 |
| 20,000 | +0.000004 | +0.000003 | +0.000043 |
| 40,000 | +0.000000 | +0.000012 | -0.000029 |
| 60,000 | +0.000005 | +0.000005 | +0.000000 |

At 10k total shots, the 8-QPU DSS_HA − VAR_HA difference is **+0.000823** (unadjusted workload-cluster CI approx **[+0.000539,+0.001184]**), suggesting a particularly adverse local-change scheduling regime when each backend has shallow sampling. At 40k, the eight-QPU difference becomes **−0.000029** (interval includes zero); there is no consistent material advantage for DSS_HA. These results motivate focusing on **additional information value** rather than on increasingly complex local monitoring for its own sake.

## Single-QPU control interpretation

RQ1-E's fixed single-QPU controls across the same test workloads at 40k shots show very different mean ideal TVDs (see [individual QPU report](../../docs/QPU_SINGLETON_BENCHMARK_ANALYSIS_2026-11-06.md)). However, the best device varies by circuit family: in the published QFT subgroup FakeKyoto is near/best, despite being the overall worst single-QPU mean on the full mixture. This strongly cautions against an unconditional global device ranking.

## Provenance and limitations

- Source 1: `results/rq1_exhaustive/rq1e-v11-six-ceilings-16w/marginal_add_one_qpu.csv` (F method, test split, consensus/uniform, epsilon 0.005, 40k). Unique nested source→expanded subsets cover 960 edges; per-backend aggregates are overlapping observations, not independent experiments.
- Source 2: `results/rq2/rq2-exhaustive-v1/fixed_paired_effects.csv` (all workloads; equal budget; selected M, fixed frozen consensus); labels use the *corrected analysis* splits.
- Source 3: `results/rq1_exhaustive/rq1e-v11-six-ceilings-16w/single_by_backend.csv`.
- The RQ1-E fixed F policy is repeated across epsilon strata; we filter epsilon 0.005 to prevent duplicate counting. QPU addition changes the sample split and potentially the frozen consensus weights. No oracle policy, calibration circuits, physical QPU claims or independent confirmation.
- This diagnostic does **not** resolve concern C (underlying empirical noisy-histogram source uncertainty); that concern was explicitly excluded from the requested corrections.

## Next research gate

First run the already-registered **RQ0 v2** full 247-subset extension on the restored source archive to characterize **uniform, shot-proportional, continuously recomputed consensus and robust consensus** across 2–8 QPUs with all six fixed budgets. Then compare aggregation scaling against *existing* RQ1-E/RQ2 scaling, carefully noting that RQ0 full-sample consensus and RQ1 pilot-frozen consensus are different estimators. Any *new* confirmatory test of DSS_HA vs VAR_HA must cover all 247 subsets in a **fresh independent source campaign** and preserve absolute ideal TVD plus signed full-budget degradation as separate metrics.
