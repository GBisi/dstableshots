# RQ1-E v1 — Exploratory exhaustive backend-subset and QPU-count sensitivity

**Defined 2026-10-27, after inspection of RQ0 and RQ1.** **Parameter-review note:** the inherited 2k/10k/40k ceiling grid is under discussion; do not run the full study until a separate protocol amendment freezes revised ceilings. See [parameter decision note](../docs/RQ1E_PARAMETER_DECISION.md). This is an explicitly **post-hoc exploratory extension**, not a retroactive preregistered endpoint of RQ1 v1. Preserve [RQ1 v1](RQ1_v1.md), its [paired relative-degradation reanalysis](RQ1_relative_degradation_v1c.md), and published outputs unchanged. RQ2 (adaptive allocation) remains separate.

## Research questions

1. At **constant total shot ceiling B**, what changes as we combine 2, 3, ..., 8 noisy QPUs?
2. For fixed subset size m, how much do noisy-backend **identities** affect final ideal-reference TVD, actual executed shots, and relative fidelity degradation versus full-budget execution?
3. For **matched nested subsets S ⊂ S∪{q}**, how does adding particular backend q alter ideal-reference TVD and shot usage under fixed-shot F and stopping strategies L/G/H?
4. Are the conclusions of selected-subset RQ1 robust when accounting for **all membership combinations** rather than four arbitrary subsets at each size?

These are **descriptive comparisons**, not an oracle method for picking the best QPU set at deployment. Optimal subset selection requires a distinct out-of-sample non-oracle selector and cannot be inferred from exact ideal TVD during deployment.

## Exhaustive combinations

Use the same eight fake noisy QPUs (FakeAachen, FakeFez, FakeKawasaki, FakeKyiv, FakeKyoto, FakeMarrakesh, FakeSherbrooke, FakeTorino). Evaluate **every nonempty unordered subset of size 2–8**:

| QPUs in subset | Distinct subsets |
|---:|---:|
| 2 | 28 |
| 3 | 56 |
| 4 | 70 |
| 5 | 56 |
| 6 | 28 |
| 7 | 8 |
| 8 | 1 |
| **2–8 total** | **247** |

Eight single-QPU controls are also recorded separately, but they are not distributed aggregations.

The subset set is identical across all 88 algorithm–qubit-size workloads and all five circuit seeds; no ranking, quality filtering or hash sampling. There are 960 directed nested pairs **S→S∪{q}**, where 2≤|S|≤7. Each pair is matched by logical circuit, seed, replay, shot ceiling, stopping threshold and merger. Adding q changes the number of allocated shots for existing members, and in frozen-consensus mode it also changes pilot weights: the "marginal add" statistic is therefore **not a controlled causal estimate of q's intrinsic hardware quality**.

## Exact research settings inherited from RQ1

Use pinned QSimBench++ \`mqt_4_14_cpu\` commit \`90920baa018f408725bc58b1570199b163b90a06\`. All 8 algorithms × 11 qubit counts (4–14) × 5 seeds. Preserve RQ1's SHA-256 validation/test split, deterministic synthetic iid replay streams drawn from each backend's recorded 100k counts, random and split seeds \`20261026\`, three repeats, and total ceilings **2,000 / 10,000 / 40,000** shots. Full shot limit is split approximately equally over the QPUs of a subset; it is **never multiplied by subset size**.

Preserve 50-shot batches, three-batch lookback, patience three, and 200 **counted** target-circuit pilot shots per backend. Stop thresholds \`epsilon={0.005,0.01}\`. Distributed policies fixed F, local L, global G, hierarchical H, each with uniform and pilot-frozen consensus aggregation; all decisions remain target-only, non-oracle. Paused devices retain their estimates and weights; unused slots are not reallocated (allocation policies belong to RQ2).

**Structural stopping constraint**: the detector needs six post-pilot-eligible distribution snapshots (the pilot distribution is the first eligible snapshot). Thus the first possible local/global firing is at 450 shots per device. At **B=2000 and m≥5**, a backend's reservation is below 450 shots, making early stopping impossible by construction. Those cases are useful fixed-budget baselines but must **not** be interpreted as empirical failure of local/global stopping. In general, always check how pilot fraction grows with m: m×200/B.

## Outcome definitions and evaluation

For each matched trial and subset, calculate \`d_F=TVD(P_F(B),P_exact_ideal)\` and \`d_a=TVD(P_a(N_a),P_exact_ideal)\`, where \`N_a≤B\`. Report:

- **Signed fidelity degradation:** \`delta_a=d_a-d_F\` (positive worse), mean and p95, plus algorithm-size clustered 95% bootstrap intervals.
- **Relative degradation tolerance:** \`delta_a<=0.01*d_F\` and \`delta_a<=0.05*d_F\`; report proportions across all trials **and only among those that actually saved shots**.
- **Shot usage:** mean actual shots, mean shot-saving %, and probability of stopping before B.
- **Subset-size sensitivity:** aggregate over **all** \`C(8,m)\` possible subsets of each m; compare to F with exactly B total shots.
- **Exact-subset sensitivity:** per named subset, algorithm family, budget, epsilon and merger; quantify within-workload standard deviation/range across all same-size combinations in each matched replay. Never choose an apparent oracle winner as a deployable policy.
- **Nested comparisons:** for matched S→S+q, report \`TVD(P_method,S+q,P*) - TVD(P_method,S,P*)\`, actual-shot difference and fraction of comparisons with lower ideal-reference TVD. Negative differences indicate improvement under the fixed-total-shot condition. Include F, L, G and H.
- **Uncertainty:** cluster bootstrap by algorithm–qubit-size group, never pretend overlapping subsets/seeded replays are independent workloads. Report 95% intervals at size and nested-edge levels.

The exact ideal distribution is an **offline comparative diagnostic only**, **not an operational convergence target**. This extension does not use the originally defined absolute \`TVD<=0.05\` as a scientific success flag. The 1% and 5% levels refer to **relative degradation with respect to fixed-shot ideal TVD**, not differences between noisy distributions. All such analyses are post-hoc.

## Scientific and operational safeguards

A total of **15,776,640 observation rows** is expected: \`88 × 5 × 3 budgets × 3 repeats × 2 epsilons × (247 subsets × 2 mergers × 4 methods + 8 individual QPUs × 2 single policies)\`. At least 25 GiB free disk is required before the **full published** run to protect the shared DGX host; monitor filesystem usage during the run as the original host \`/\` was already 94.6% full. Compact summaries are publishable; **raw observations remain local** and must not be Git-committed.

Use four workers as previously benchmarked, with 2-second job/host CPU/RAM sampling. This much larger job has different scaling characteristics, so worker counts may need reevaluation using representative *partial* source-data runs; do not equate high host free RAM with unlimited shared compute permissions.

A fixture and short source-data smoke run must pass before starting full RQ1-E. Each full source trial must carry all 247 subsets × 2 thresholds × 2 mergers × 4 policies. Record per-size and per-subset statistics and 960 nested comparisons, and verify completeness before publication. The study is reproducible but **not** original chronological QPU shot data or evidence for real-time drift adaptation.
