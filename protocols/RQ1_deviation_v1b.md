# RQ1 follow-up: noisy fixed-budget distribution deviation (v1b)

**Registered as a post-hoc change in evaluation objective on 2026-10-27, after the full original RQ1 results were viewed.** This is an explicitly **exploratory follow-up**, not a retroactive amendment to the original registered success measure. Preserve the original [RQ1 v1 protocol](RQ1_v1.md) and published run unchanged.

## Rationale and objective

An exact ideal circuit reference is an informative offline diagnostic, but a requirement to reach TVD<=0.05 from that ideal is not a useful **operational success target** for heterogeneous, biased noisy devices. This follow-up instead asks:

> How closely does a stopping architecture reproduce the output distribution of the **same noisy QPUs** operated with the **same merge weights** at the full, predeclared shot ceiling, and how many shots does it save?

No noiseless distribution is used in the outcome metric. The benchmark is an *attainable, empirical, fixed-shot result*, **not** an ideal distribution and **not** the unknown true noisy probability law.

## Matched full-budget benchmark

For circuit/seed/subset/ceiling/repeat/merger cell, let \`P_F(B)\` be the empirical merged distribution of the RQ1 **fixed-shot F** baseline using exactly B total executed shots. Let \`P_a(n)\` be the corresponding distribution returned by an architecture a in {L,G,H} after n<=B actual shots.

Reuse **the identical synthetic per-device shot streams and prefixes** for F, L, G and H, and the same fixed per-QPU shot reservations. Uniform weights are 1/M. Frozen consensus weights are computed from the first 200 target-circuit shots on each selected QPU and held fixed **identically across policies**. All pilot shots count toward n. No calibration circuits, noiseless ideal probabilities, or oracle device selection.

Measure the *non-directional* distribution difference:

\`\`\`text
D_a(B) = TVD(P_a(n), P_F(B)) = 0.5 * sum_x abs(P_a(n,x) - P_F(B,x)).
\`\`\`

The two tolerance flags are \`D_a(B) <= 0.01\` and \`D_a(B) <= 0.05\` (respectively 1 and 5 **percentage points of total variation distance**). These are **absolute TVD units, not a 1% or 5% relative loss**. Report fraction of trials satisfying each flag; report mean, median and 95th percentile of D, together with actual-shot savings. F always has D=0, so its 100% tolerance rate is **tautological** and must never be presented as F's superiority. The meaningful question is the shot savings among L/G/H that remain within a chosen tolerance.

A corresponding matched comparison of \`SS-single\` with \`F-single(B)\` is reported separately.

## Limits: this is deviation, not signed degradation

**TVD is symmetric.** Without an independent reference defining quality, one cannot claim the early-stopped distribution is *worse* than the full-budget one: it is **different**. A low D does not prove correct quantum output or proximity to the unknown true noisy distribution. A common systematic bias can be reproduced with very low D. Similarly, finite-shot stochastic variation in F makes D nonzero even under perfect stationarity. Nested sample prefixes introduce dependence; deliberately use that paired design, not independent baselines, for lower-noise comparisons.

If genuine signed *accuracy deterioration* is later required, define an **independently held-out, high-shot noisy-distribution reference** using disjoint experimental data, and measure \`TVD(P_stop,P_noisy_holdout)-TVD(P_F,P_noisy_holdout)\`. That is a *different*, additionally registered estimand; no such independent reference is claimed here.

## Scope and reproducibility

Retain the exact archived QSimBench++ source, 88 algorithm-size groups, five seeds, SHA-256 validation/test split, 12 deterministic subsets per group (four each of sizes 2, 3, 4), per-QPU/total-shot caps, 50-shot batches, 200-shot pilot, lookback=3, patience=3, epsilon in {0.005,0.01}, B in {2k,10k,40k}, three synthetic repeats, and uniform/frozen-consensus merging.

Reuse **exactly** the original RQ1 stream-seed formula, selection algorithm, local/global/hierarchical implementation and fixed-shot reference from \`rq1_core.py\`. This allows re-generating matched distributions from the source archive. The existing \`outputs/rq1/<run-id>/observations.csv.gz\` cannot be re-used *alone*: it contains scalar ideal TVDs and costs, **not final probability vectors**. Regeneration is necessary; do not pretend the new outcome can be computed from old scalar summaries.

The follow-up will have its **own immutable run ID** and results namespace \`outputs/rq1_deviation\` and \`results/rq1_deviation\`, never overwrite original RQ1 v1 output. Full coverage is 887,040 policy rows (including the single-device controls). Partial tests cannot publish. All non-scientific CPU/RAM profiling is retained, with 4 workers recommended initially on the shared DGX.

## Statistical safeguards

Summary tables are stratified by algorithm/size, subset size, budget, epsilon, and merging rule; compare stopping methods under identical streams. Bootstrap mean policy contrasts by **algorithm-size cluster**, not by synthetic draws or subsets. Report 95th-percentile divergence as well as mean and tolerance fractions; rare harmful shifts can be hidden by average results. Clearly distinguish preregistered stopping-policy settings from this **post-hoc** change in outcome definition.

The absence of ideal-based fidelity evaluation means the analysis **cannot determine if a distribution is computationally correct**. It estimates reproduction of the fixed-shot noisy output only. CPU/RAM utilization remains an engineering capacity measurement, not a quantum-resource objective.
