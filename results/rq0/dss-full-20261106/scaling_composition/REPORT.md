# RQ0 v2 — Exhaustive Scaling and QPU Composition

**Analysis updated:** November 7, 2026.

**Status:** Completed retrospective analysis of the published RQ0 v2 output. **No new simulations.** Source run: [dss-full-20261106](../REPORT.md), final complete archive commit [71dc0612](https://github.com/GBisi/dstableshots/commit/71dc061247324c77bdb54a1eb634d371cd967139).

**Coverage:** 15,713,280 recorded policy observations; eight algorithm families; qubit sizes 4–14; five source seeds; all 247 distributed subsets of sizes 2–8, plus eight singleton controls; six total-shot budgets (10k, 20k, 40k, 60k, 80k, 100k); equal and unequal allocations; three synthetic replay repetitions. This is **exploratory** on a previously inspected QSimBench++ dataset, including rows historically marked test.

**Estimand:** TVD of a measurement-only deployed merge versus the exact noiseless circuit distribution, at a fixed **total number of executed shots**. The ideal distribution is used only for offline evaluation. No calibration circuits, latency or monetary cost.

## Executive conclusions

1. **Named-backend composition matters much more than average subset-size increments.** At 40k total shots and equal allocation, the average four-QPU consensus TVD is **0.27346**; the all-eight-QPU TVD is **0.26871** (mean difference **0.00475**). Yet the 70 four-QPU combinations span **0.20610–0.35049** (spread **0.14439**). **32 of 70** four-QPU combinations perform better in retrospective aggregate mean TVD than the all-eight-QPU combination. Selecting those combinations by their measured ideal TVD would be an **undeployable oracle**; their existence is diagnostic, not a subset-selection algorithm.
2. **The improvement attributed to consensus is strongly associated with whether FakeKyoto belongs to a subset.** For 35 four-QPU subsets containing FakeKyoto, consensus minus uniform averages **−0.07290 TVD**; for the 35 subsets without it, **−0.00385**. Roughly **95% of the across-subset aggregate improvement** occurs within Kyoto-containing subsets. This supports a heterogeneity/outlier hypothesis, **not** a proof that the learned consensus weights correctly identify ideal fidelity.
3. **Consensus is strongly workload-dependent.** At eight QPUs and 40k shots, it improves Bernstain–Vazirani (BV) mean TVD by **0.09637**, Deutsch–Jozsa by **0.08337**, QNN by **0.06633**, and VQE-real-amplitudes by **0.05236**, but worsens the random-circuit family by **0.00933**. QFT is essentially unchanged.
4. **More shots give diminishing gains.** Eight-QPU consensus means are **0.28498** at 10k, **0.26871** at 40k, and **0.26454** at 100k shots. Increasing the budget from 40k to 100k improves mean TVD by only **0.00417** in this source-replay model; this is compatible with systematic output bias but does not by itself estimate a true underlying hardware noise floor.
5. **Mean improvement is not tail dominance.** At four QPUs and 40k shots, consensus reduces mean TVD by **0.03838**, yet the 95th-percentile absolute ideal TVD increases from about **0.8136** (uniform) to **0.8270** (consensus). The 95th percentile of the signed paired consensus-minus-uniform TVD difference is approximately **+0.0143**.

## 1. Mean ideal TVD by QPU count

![Mean ideal TVD versus participating QPU count](plots/mean_tvd_vs_qpus.svg)

All tables in this report use the recorded **test-split workload groups**, an equal shot allocation and 40,000 **total** shots unless stated otherwise. These are retrospective summaries, not fresh holdout confirmation.

| QPUs | Uniform | Consensus | Robust consensus | p95 uniform / consensus | TVD ≤ 0.05 uniform / consensus |
|---:|---:|---:|---:|---:|---:|
| 2 | 0.31360 | 0.31360 | 0.31360 | 0.8270 / 0.8270 | 12.63% / 12.63% |
| 3 | 0.31248 | 0.27899 | 0.29557 | 0.8213 / 0.8317 | 10.69% / 10.74% |
| 4 | 0.31184 | 0.27346 | 0.29246 | 0.8136 / 0.8270 | 9.20% / 11.12% |
| 5 | 0.31145 | 0.27128 | 0.29118 | 0.8065 / 0.8184 | 7.93% / 11.81% |
| 6 | 0.31116 | 0.27005 | 0.29041 | 0.8017 / 0.8153 | 6.82% / 12.43% |
| 7 | 0.31095 | 0.26928 | 0.28992 | 0.7963 / 0.8013 | 5.92% / 12.40% |
| 8 | 0.31081 | 0.26871 | 0.28958 | 0.7943 / 0.7941 | 5.37% / 12.24% |

**Interpretation:** M=2 consensus and uniform are algebraically identical because leave-one-out TVD disagreement is symmetric with exactly two devices. For M≥3, consensus improves overall mean TVD, but often worsens the upper tail. The eight-QPU paired consensus-minus-uniform mean effect is **−0.04210**, with an exploratory **67-workload-cluster bootstrap 95% interval [−0.05161, −0.03348]**. This interval is unadjusted and does not include uncertainty in the original noisy source histograms.

**Denominator warning:** each row averages across all C(8,M) distinct subsets. The eight-QPU row contains just one subset, while the four-QPU row averages 70. Mean differences across subset sizes are therefore not a matched add-one-device effect.

## 2. Shot-budget scaling

![Mean ideal TVD versus total shots](plots/mean_tvd_vs_shots.svg)

| Total shots | 4 QPUs uniform | 4 QPUs consensus | 8 QPUs uniform | 8 QPUs consensus |
|---:|---:|---:|---:|---:|
| 10,000 | 0.32852 | 0.28994 | 0.32758 | 0.28498 |
| 20,000 | 0.31833 | 0.27978 | 0.31725 | 0.27473 |
| 40,000 | 0.31184 | 0.27346 | 0.31081 | 0.26871 |
| 60,000 | 0.30930 | 0.27104 | 0.30828 | 0.26644 |
| 80,000 | 0.30790 | 0.26971 | 0.30693 | 0.26527 |
| 100,000 | 0.30702 | 0.26889 | 0.30604 | 0.26454 |

At M=8, moving from 10k to 40k shots lowers consensus mean TVD by **0.01627**; the next **60k shots** lower it by just **0.00417**. More shots reduce sampling uncertainty but cannot necessarily eliminate fixed noisy-device bias.

**Unequal allocation:** At B=40k, eight-QPU mean ideal TVD is **0.31368** (uniform), **0.31044** (shot-count pooling), **0.29082** (robust consensus), and **0.26907** (full consensus). Shot-proportional pooling is not equal to equal-device averaging when shot counts differ. Its smaller gain does not establish that shot-count weighting is a reliable device-quality estimate.

## 3. Composition matters more than adding QPUs

![Range of consensus TVD across named subsets of equal size](plots/composition_range.svg)

| QPUs | Named subsets | Best consensus mean TVD | Worst consensus mean TVD | SD across subset means | Subsets beating all-eight |
|---:|---:|---:|---:|---:|---:|
| 2 | 28 | 0.17283 | 0.51828 | 0.10184 | 13 / 28 |
| 3 | 56 | 0.18582 | 0.37746 | 0.04845 | 24 / 56 |
| 4 | 70 | 0.20610 | 0.35049 | 0.03501 | 32 / 70 |
| 5 | 56 | 0.22337 | 0.32992 | 0.02674 | 27 / 56 |
| 6 | 28 | 0.23886 | 0.30664 | 0.01980 | 12 / 28 |
| 7 | 8 | 0.25218 | 0.28639 | 0.01284 | 4 / 8 |
| 8 | 1 | 0.26871 | 0.26871 | 0.00000 | — |

Subset-size variance decreases naturally as the number of possible combinations decreases and as each large subset shares most device members. This is descriptive dispersion, **not** a confidence interval over independently sampled physical QPUs.

The best retrospective four-QPU combination is **FakeAachen + FakeFez + FakeMarrakesh + FakeTorino**, mean TVD **0.20610**. The next three involve FakeAachen, FakeFez and FakeMarrakesh, combined respectively with FakeKyiv (**0.20730**), FakeKawasaki (**0.20872**) and FakeSherbrooke (**0.20924**). These are **hindsight rankings using the evaluation target**, not deployable subset policies.

Removing FakeKyoto from the eight-QPU configuration yields the seven-QPU subset with mean TVD **0.25218**, versus **0.26871** for all eight. Removing FakeAachen instead yields **0.28639**. Both comparisons hold the **total 40k-shot budget** constant but necessarily change shot allocation and merge weights.

### 3.1 Add-one-backend contrasts

For each named backend, all **120** possible nested additions from M=2..7 are evaluated using the published by-exact-subset mean distributions. Across all eight backends, this covers all **960** add-one configuration edges. Negative means the enlarged configuration improves mean ideal fidelity.

| Added QPU | Uniform mean ΔTVD | Consensus mean ΔTVD | Share improved under consensus |
|---|---:|---:|---:|
| FakeAachen | −0.04031 | −0.04192 | 100.0% |
| FakeFez | −0.02678 | −0.03237 | 95.8% |
| FakeKawasaki | +0.00388 | +0.00865 | 11.7% |
| FakeKyiv | −0.00250 | ≈ 0.00000 | 30.8% |
| FakeKyoto | +0.09667 | +0.03335 | 0.0% |
| FakeMarrakesh | −0.03426 | −0.03892 | 100.0% |
| FakeSherbrooke | +0.00804 | +0.01188 | 7.5% |
| FakeTorino | −0.00921 | −0.00923 | 58.3% |

These changes combine backend membership, redistribution of **fixed total shots**, and changed merge weights. They are **configuration-level contrasts**, not isolated causal estimates of device quality; averages use overlapping subset identities. Exact per-source-size breakdowns should be retained for interpretation.

### 3.2 Same-size replacement contrasts

At M=4 and B=40k, replacing FakeKyoto with **FakeAachen** lowers retrospective consensus mean TVD by **0.06380** across its 20 eligible other-device contexts. Replacing it with **FakeMarrakesh** lowers TVD by **0.06126**; replacement with **FakeFez** lowers it by **0.05498**. All 20 contexts improved for each of those three replacement types. Same-M replacement holds the number of QPUs fixed, but not the observations, learned weights, or per-device noise characteristics.

These results indicate that **which devices participate** is a major structural variable. They do **not** establish a target-ideal-free way to select replacements in advance.

## 4. Algorithm-family heterogeneity

Eight QPUs, 40k total shots, equal allocation, pooled over test-split qubit sizes per family:

| Family | Uniform TVD | Consensus TVD | Consensus − uniform |
|---|---:|---:|---:|
| AE | 0.58895 | 0.57147 | −0.01748 |
| BV | 0.18702 | 0.09065 | −0.09637 |
| DJ | 0.29052 | 0.20715 | −0.08337 |
| QAOA | 0.22952 | 0.22090 | −0.00862 |
| QFT | 0.06295 | 0.06295 | ≈ 0 |
| QNN | 0.19642 | 0.13009 | −0.06633 |
| RandomCircuit | 0.63314 | 0.64246 | +0.00933 |
| VQE real amplitudes | 0.26293 | 0.21057 | −0.05236 |

**Adverse case:** For RandomCircuit at M=8, consensus becomes more harmful relative to uniform as shot budget rises: approximately **+0.0051 TVD** at 10k, **+0.0093** at 40k, and **+0.0106** at 100k. At nine qubits, the family-specific difference reaches approximately **+0.02673** at 40k. This weakens any claim that consensus always detects the better devices as sampling improves.

**Near-zero case:** QFT barely changes with consensus, so its advantage is not universal even in the large-ensemble setting.

## 5. Qubit scaling

Eight QPUs, 40k total shots, equal allocation, pooled over available test-split algorithm families for each size:

| Qubits | Uniform TVD | Consensus TVD | Consensus − uniform |
|---:|---:|---:|---:|
| 4 | 0.10349 | 0.04509 | −0.05840 |
| 5 | 0.17222 | 0.11912 | −0.05310 |
| 6 | 0.19454 | 0.16269 | −0.03185 |
| 7 | 0.27646 | 0.22633 | −0.05014 |
| 8 | 0.29585 | 0.26161 | −0.03423 |
| 9 | 0.33723 | 0.30219 | −0.03503 |
| 10 | 0.29075 | 0.24571 | −0.04504 |
| 11 | 0.34359 | 0.30823 | −0.03536 |
| 12 | 0.40069 | 0.36693 | −0.03376 |
| 13 | 0.41931 | 0.36098 | −0.05834 |
| 14 | 0.50562 | 0.46486 | −0.04076 |

High-qubit fidelity remains weak despite the mean consensus benefit. **Caution:** the algorithm-family composition of the test split varies by qubit count. Consequently, this cross-family table is **not** a controlled within-family estimate of pure qubit scaling. The source **by_workload.csv** retains all algorithm×qubit-size cells for a subsequent interaction analysis.

## 6. Evidence strength and limits

**Confirmed within this archived replay model:** strong mean effects of consensus on some QPU compositions and circuit families; adverse upper tails; diminishing gains with more devices and shots; and large retrospective variation among same-size subsets. The published 40k paired consensus-minus-uniform intervals are workload-cluster bootstraps (67 test algorithm-size groups), unadjusted for multiple comparisons. Shared backends and replay histograms produce substantial statistical dependence.

**Not established:** That the retrospective best subset can be chosen deployably; that consensus weights reliably track offline ideal-fidelity rank; that improved consensus on Kyoto-containing subsets is necessarily caused by Kyoto-specific weight suppression; that physical devices will behave identically; or that source histogram conditional replay captures temporal drift.

**Policy boundary:** RQ0's full-sample final consensus weights differ from the 200-shot **pilot-frozen** weights employed in RQ1/RQ2. Do **not** combine their numerical effects as if they represent an identical merging algorithm. The data do not include new calibration circuits. The previously excluded finite-source-noise concern C remains unchanged.

## 7. Next diagnostic and independent confirmation

**Mechanism test (existing data only):** Parse the archived RQ0 raw observation weights for **all 247 subsets and all 88 workloads**; quantify (i) effective active QPU count, (ii) weight suppression by named device, particularly FakeKyoto, (iii) correlation of weights with each device's evaluation-only ideal TVD, and (iv) workloads where consensus harms fidelity. This would discriminate outlier suppression from majority-bias failure without pretending that ideal-label-based selection is deployable.

**Independent confirmation (new data required):** Preserve the already-registered primary comparison **DSS-HA vs VAR-HA** at **40k equal total shots**, uniform merge, all 247 subsets and all circuit families/qubit sizes. Report absolute ideal TVD and separately the paired **stopping-minus-full-budget** fidelity degradation and total executed shots. The original noisy aggregate histograms cannot serve as new independent confirmation.

## Source data and reproducibility

- [RQ0 v2 original summary](../summary.csv): total-shot and subset-size scaling, mean/p95 TVD and target success.
- [RQ0 v2 by-exact-subset](../by_exact_subset.csv): all named 2–8-QPU configurations.
- [RQ0 v2 by-workload](../by_workload.csv): algorithm×qubit-size effects across all M and budgets.
- [RQ0 v2 paired effects](../paired_vs_uniform.csv): consensus/uniform signed comparisons and original cluster intervals.
- [RQ0 v2 complete analysis manifest](../analysis_manifest.json): 15,713,280 observations, 88 groups and sizes 2–8.

The reproducible derived tables are [add-one effects by size and budget](add_one_by_size_and_budget.csv), [same-size replacements](same_size_replacements_40k.csv), [subset composition dispersion](subset_dispersion_by_budget.csv), and their [methodology](DERIVATION.md).

All add-one and same-size replacement statistics here are deterministic contrasts computed from **by_exact_subset.csv**. They compare **mean-level configuration outcomes**, not independently matched per-shot trajectories; the report does not attach new inferential confidence intervals to them.

**Scientific synthesis:** Calibration-free consensus is an effective *conditional* mean-fidelity estimator on these recorded noisy simulator configurations, but its apparent gain is strongly concentrated in specific device memberships and circuit families. Before designing a deployable subset chooser or claiming universal scaling, we need the full raw-weight mechanism diagnostic and genuinely fresh data.
