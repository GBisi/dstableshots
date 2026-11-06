# QPU identity and composition — analysis guide (2026-11-06)

**Status:** Existing-data analysis guide; no new QPU simulations, no oracle selection, and no causal backend-quality guarantee.

**Latest completed descriptive composition analysis:** [QPU add-one and allocation-scaling report](../results/composition/composition-review-2026-11-06/REPORT.md). It evaluates named device additions in the full RQ1-E 247-subset universe and shows the RQ2 high-M budget interaction. [Single-QPU backend breakdown](QPU_SINGLETON_BENCHMARK_ANALYSIS_2026-11-06.md). The new RQ0 v2 uses all 247 subsets but **has not yet been executed**.

### What is already exhaustive?

- RQ0: all **154** subsets of sizes 2–4; mixture weights estimated using target-circuit measurements, *not* 200-shot frozen pilots.
- RQ1-E: **247** subsets of sizes 2–8; **960** nested add-one-QPU edges. Source: `results/rq1_exhaustive/rq1e-v11-six-ceilings-16w/`.
- RQ2: same **247** distributed subsets; four allocation schedulers at exactly matched cost in Experiment A. Source: `results/rq2/rq2-exhaustive-v1/`.

### Two complementary descriptive questions

**1. What happens if QPU q is added to an existing subset S?** Use RQ1-E `marginal_add_one_qpu.csv` (already computed from paired outcomes), stratified by added_qpu, source_size, merger, epsilon, budget and policy. Report signed change in ideal TVD, change in total executed shots, and fraction of paired additions that help. The number of distinct edge types is 960 across the full powerset. **This changes the shot split and potentially pilot consensus weights**, and so is not a device's intrinsic treatment effect.

**2. Do allocation strategies behave differently depending on which QPUs are present?** Use RQ2 `fixed_by_exact_subset.csv`, with paired signed policy effects at fixed total B and same subset. Compare DSS_HA against VAR_HA and static_pilot, stratified by M and membership. This estimates scheduler effect **within a given mixture**; a per-QPU association formed by pooling overlapping subsets is not independent or causal.

### Basic local, read-only analysis

```bash
python scripts/summarize_qpu_membership.py \
  --rq1e-edges results/rq1_exhaustive/rq1e-v11-six-ceilings-16w/marginal_add_one_qpu.csv \
  --rq2-exact-subsets results/rq2/rq2-exhaustive-v1/fixed_by_exact_subset.csv \
  --output-dir outputs/membership-descriptive \
  --split test --budget 40000 --merger consensus_frozen --epsilon 0.005
```

The tool writes `rq1e_add_one_device_descriptive.csv` (marginal addition) and `rq2_membership_policy_association.csv` (policy contrast associated with presence/absence at fixed M). **No new simulations, confidence intervals, or hindsight-optimal policy are produced.**

### Scientific comparisons still worth doing

- Same-M **replace-one-device** comparisons (same algorithm, size, seed, budget, replay, merger), not merely all-M averages. Existing exact-subset *aggregates* can give exploratory contrasts; raw paired rows are required for correct clustered intervals.
- **Between-subset dispersion** at each M from `composition_dispersion.csv`: does choosing devices matter more than increasing M?
- **Families where consensus fails**, including `randomcircuit`, versus families where it helps strongly (`bv`, `dj`, `qnn`) at the published 4-QPU/40k equal-split setting.
- Device identity has to be reported conditionally on the **circuit family, budget, M and merge policy**. No single global QPU ranking should be claimed from this evidence.

### Inference limitations

The source data are simulated noisy distributions from one finite archived campaign, and the same logical workloads and devices appear in many subsets and replay seeds. Do not treat repeated subsets as independent. Existing RQ1-E add-one aggregates contain clustered intervals for their *registered edge strata*. New cross-edge pooled means are descriptive until recomputed with proper group-level pairing. The absolute ideal reference is used for evaluation only, never online. Concern C is deliberately unchanged.
