# DSS evidence synthesis and corrective decisions — 2026-11-06

**Status:** Review of completed, immutable campaigns. No new quantum-simulation data or independent confirmatory claims. **Scientific objective:** ideal-output TVD versus total executed shots; latency and monetary cost excluded. **Concern C (finite-source noisy-histogram/reference uncertainty) is intentionally NOT modified by this review.**

## Decision: no wholesale RQ0/RQ1 reruns

* **RQ0 v1** already enumerated every 2-, 3-, and 4-QPU subset of eight noisy backends: 28+56+70=154, at equal and unequal allocations. It used consensus weights recomputed from available target-circuit shots. A 5–8-QPU extension is **optional** and would answer only the larger-ensemble version of this particular aggregator question.
* **RQ1 v1** used 12 selected subsets, but **RQ1-E v1.1** already covers **all 247 multi-QPU subsets of sizes 2–8**, eight singleton controls and **960 matched add-one-QPU links**, at six fixed total-shot ceilings. **Do not repeat RQ1 merely to enumerate subsets.**
* **RQ2** also covers all 247 multi-QPU subsets and eight singleton controls under the fixed-budget allocation comparison (A) and total-shot-checkpoint stopping comparison (B). Its full analysis manifest reports **52,588,800 observations**, status `complete`, and 88 workload groups.

RQ0's continuously recomputed consensus is **not identical** to RQ1/RQ2's weights frozen from 200 target-circuit pilot shots. Do not pool their effect estimates as if they tested the same merging policy.

## What published data show (selective, exact settings)

| Study / setting | Observed result | Interpretation |
|---|---|---|
| RQ0, equal 4-QPU, 40k total shots, held-out | Uniform: mean ideal TVD **0.31184**, p95 **0.81357**; full consensus: mean **0.27346**, p95 **0.82701**; robust consensus: mean **0.29246**, p95 **0.82322** | Consensus improves the mean but worsens the upper tail: **not uniform dominance**. |
| RQ0, same setting, family breakdown | Full consensus minus uniform mean TVD: `bv` about **-0.09317**, `dj` **-0.08565**, `qnn` **-0.05181**, `qft` ≈ 0, `randomcircuit` **+0.00333** | Strong circuit-family effect, including harmful regimes. |
| RQ1, held-out, 4 QPUs, 40k ceiling, frozen consensus, epsilon=.005 | F 40,000 shots, ideal TVD 0.26829; G 22,676 shots, TVD 0.26893; H 22,605 shots, TVD 0.26890 | About **43% fewer shots** for G/H; mean absolute TVD increases ≈ 0.00064/0.00061. The absolute fidelity remains far from ideal on average. |
| RQ1 relative-degradation follow-up, same setting | Among **early-stopped G trials**, **82.2%** were within **5% of their own full-budget ideal-TVD error** | This is fidelity preservation, **not** `TVD<=.05` success; full-cap trials pass trivially if included. |
| RQ1 follow-up, 4 QPUs, 40k, epsilon=.005, patience=3 | H-pause minus G: **-56.2 mean shots**, **-0.000022 mean ideal TVD** | Incremental H improvement is very small in practical terms. |
| RQ2 A, 40k, frozen consensus, all 247 multi-QPU subsets | static_uniform 0.271821; DSS_HA 0.271768; VAR_HA 0.271763; static_pilot 0.271760 mean ideal TVD | DSS_HA only slightly improves over round-robin; **pilot/variance** strategies are slightly better at equal cost. |
| RQ2 A, 10k, frozen consensus, 8-QPU subset | DSS_HA minus VAR_HA **+0.000823** mean TVD (unadjusted 95% workload-cluster CI ~[+0.000539,+0.001184]) | Concrete adverse local-stability allocation regime; exploratory, not multiplicity-adjusted. |
| RQ2 B, 40k ceiling, consensus, epsilon=.005, patience=3 | DSS_HA ~23,120 shots and 0.272382 ideal TVD; VAR_HA ~23,190 shots and 0.272307 | Global stopping saves ~42% of shots. Differences between schedulers remain small. |

Sources: `results/rq0/rq0-v1-full-4w/{summary.csv,stratified.csv}`, `results/rq1/rq1-v1-full-4w_new/REPORT.md`, `results/rq1_relative_degradation/rq1-v1-full-4w-new-relative-v1c/REPORT.md`, `results/rq1_followup/rq1f-2policy-full/REPORT.md`, `results/rq2/rq2-exhaustive-v1/{REPORT.md,analysis_manifest.json,fixed_policy_summary.csv,fixed_paired_effects.csv,stopping_frontier.csv}`.

**Do not describe tiny but statistically nonzero differences as an important practical improvement.** Published intervals are exploratory, generally unadjusted, and clusters/overlapping subsets are not independent replications.

## Does a particular QPU / QPU combination matter?

**Existing data suffice for descriptive composition analysis:**

1. RQ1-E `by_exact_subset.csv` gives exact-subset performance by algorithm, budget, merger and stopping method.
2. RQ1-E `marginal_add_one_qpu.csv` summarizes **960 nested S→S+q comparisons**, including signed ideal-TVD change, additional executed shots and frequency of improvement. Negative TVD change means an improvement. Compare added device, original subset size, budget, and circuit family (where underlying raw analysis permits).
3. RQ1-E `composition_dispersion.csv` quantifies within-size heterogeneity. `single_by_backend.csv` provides singleton controls.
4. RQ2 `fixed_by_exact_subset.csv` shows, by exact subset at identical total cost, the *paired allocation-policy* effects. It does **not** by itself provide the absolute fidelity ranking of each subset.
5. For genuine substitution-style composition analysis at fixed QPU count, compare same-size subsets differing by one device under the same budget, merger and workload; treat subset overlaps as dependent and distinguish replacing one backend from adding one.

**What cannot yet be inferred:** a universally best QPU, an oracle-free optimal-subset selector, live hardware generalization, or the *intrinsic causal effect of a device*. At fixed total shot budget, adding a QPU also reallocates shots (and with consensus changes the estimated weights); the add-one estimate is the **effect of the entire changed distributed configuration**, not a device-quality constant. Avoid ranking device identities from all-marginal averages without stratification.

To summarize published RQ1-E add-one effects and RQ2 subset-membership associations locally without resimulation, use `scripts/summarize_qpu_membership.py` and the source CSVs. The script produces descriptive summaries, **not independent causal intervals**. The published source aggregates are sufficient for these descriptions; a new QPU simulation campaign is not required.

## Corrective actions (historical results remain immutable)

**A — Consensus tail risk and adverse regimes.** Elevate mean, median, p95, target-success and family-specific negative regimes jointly. The main scientific statement is conditional: consensus can improve mean ideal fidelity but worsen tail fidelity. Its benefit does not prove correctness or reliable device ranking.

**B — Stopping-clock mismatch.** RQ1/RQ1-E check once per round of `50 * M` new shots, so equal look-back/patience correspond to different total-shot intervals for different M. **Do not retroactively reinterpret or change frozen runs.** Future cross-M stopping comparisons must check at fixed **200 additional total shots** (the implemented RQ2 design) after an explicitly counted per-QPU pilot, with epsilon/look-back/patience frozen. For historical RQ1-E, flag detector-clock differences in all cross-M interpretations.

**D — Exploratory evidence / independent confirmation.** Preserve registered-versus-post-hoc labels. RQ1-E and RQ2 use previously inspected benchmark workloads, so neither their 31.55M nor 52.59M rows are independent confirmation. A *new* source campaign of independent logical circuits and/or genuinely new backend noise settings must be acquired and split **before viewing outcomes** for confirmatory claims. A prospective design is in `protocols/RQ2_LOCAL_INFORMATION_CONFIRMATION_v1.md`. The present commit documents a plan; it does not resolve external validation by fiat.

**E — Documentation and split-label consistency.** README status now points to completed RQ2 analysis. RQ2 raw observations from the frozen source runner have **29 wrong validation/test labels** due to use of replay-seed `20261029` rather than original split seed `20261026`. The analysis already publishes `corrected_split_labels.csv` and `workload_splits.csv`, reconstructed from the original RQ1 split, and reports the corrected split in `analysis_manifest.json`. **Always use those corrected analysis labels, never the stale raw CSV `split` field.** Do not alter frozen raw observations, archive hashes or historical source code. Any *new* runner must use a separate `split_seed` independent of its RNG/replay seed, with tests checking the mapping.

**Statistical focus.** Absolute ideal TVD stays a **primary quality metric**. Signed `TVD(stop,ideal)-TVD(full-budget,ideal)` is a **second, separate fidelity-preservation metric**. Report relative degradation against the full-budget error **both over all trials and early-stopped trials only**, plus shot savings and p95 adverse outcomes. An effective but biased mixture can preserve its own poor fidelity after early stopping.

**Concern C intentionally excluded:** No modifications here to the finite 100k/noisy empirical distribution source model or the pooled empirical ideal-reference issue. Exact noiseless references remain the original offline benchmark when feasible.

## Conditional scientific claim supported so far

> On conditional iid replay of the pinned noisy QSimBench++ aggregates, calibration-free consensus improves average ideal-distribution fidelity on selected heterogeneous configurations, but does not uniformly improve upper-tail fidelity; global StableShots reduces total executed shots while approximately preserving fixed-budget ideal error; more elaborate local-stability allocation generally provides diminishing or negative incremental benefit relative to simple pilot/variance-informed scheduling.

This statement remains **exploratory and source-conditional**, not a universal fidelity guarantee or a confirmed result for physical QPUs.
