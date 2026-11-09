# DSS manuscript evidence audit — 2026-11-09

**Status:** completed claim-by-claim audit of existing published result tables; **no new
simulation or experimental observations**. Scientific code, registered experiment
protocols and original source records remain unchanged.

**Paper framing:** empirical systems study, not a universal superiority claim
for Distributed StableShots: **When does coordination across heterogeneous
noisy quantum processors improve fidelity and shot efficiency, and when is
simpler single-device or global control preferable?**

**Main objective:** ideal-noiseless output TVD versus **total counted target-circuit
measurement shots**. Timing, queueing, device charges and energy are excluded.
Exact ideal references are used in **offline evaluation only** except for the
explicitly labeled historical **validation-trained device selector**; that
selector learns device preferences from earlier *validation-workload* ideal
labels and is never trained on its *test-workload* ideal.

The archive is previously inspected and all three newer G1/G3/G4 analyses
are retrospective/exploratory. The corrected "test" subset is a reproducible
partition, **not** an untouched external confirmation set. The original
8 noisy fake-backend distributions come from finite 100k-shot archived
histograms; synthetic streams are conditional IID draws, not ordered physical
hardware measurement histories.

## 1. Evidence admission criteria

- **Measurement validity:** comparing fixed strategies at the same **total**
  shot budget, or reporting both actual N and TVD when budgets differ;
  pilots are counted. Paired contrasts require the same workload/circuit
  seed, QPU membership, sampling repetition, budget and, where relevant,
  merger.
- **Uncertainty:** resample **algorithm–qubit-size workload clusters**, not
  overlapping QPU subsets, source-circuit seeds or synthetic replay trials.
  Report unadjusted exploratory cluster-bootstrap intervals, adverse signed
  p95 and fraction of individual improvements/regressions where available.
  Do not interpret millions of correlated replay rows as millions of
  independent hardware experiments.
- **Practical importance:** decide whether a finding would change device
  selection, estimator design or shot-budget planning. The *editorial*
  heuristics of ~0.001 absolute TVD or >=5% of the 40k shot ceiling
  (>=2k shots) were considered **after inspecting the archive**; these
  are not pre-registered equivalence margins, and cannot prove null effects.
- **Multiplicity and provenance:** many configurations and family slices
  were inspected; exploratory confidence intervals are not corrected for
  multiplicity. Selected best-subset / hindsight best-device labels are
  **offline oracles**, never online algorithms. A numerically nonzero but
  tiny effect need not receive a main figure.
- **Distinct mergers:** RQ0 uses **full-sample continuously recomputed**
  consensus weights. RQ1/RQ1-E/RQ2/G1/G4 use consensus weights **frozen
  after 200 target-circuit pilot shots per QPU**. Never pool estimates
  across these estimators as if identical.

## 2. Claim register — audited against the CSVs

### C1 — Primary: distributed sampling is **not automatically preferable**
to using a well-selected single noisy QPU at a fixed total shot cost.

**Dataset:** G1, corrected 67 test algorithm–size workloads, 5 source
seeds, 3 synthetic repeats, 70 distinct four-QPU subsets and sole
eight-QPU subset. B=40,000 **total** shots; pilot-frozen consensus
merger; same per-device replay prefixes across competitors.

Define signed paired difference
\(\Delta_{\rm single}={\rm TVD}({\rm distributed\ fixed})
-{\rm TVD}({\rm selected\ single\ fixed})\);
**positive means distributed is worse**.

| Baseline vs frozen-consensus distributed | M | Distributed TVD | Single TVD | Mean signed delta | Cluster 95% CI | Positive fraction |
|---|---:|---:|---:|---:|---|---:|
| Validation-trained global single | 4 | 0.272995 | 0.192772 | +0.080223 | [+0.067531,+0.094294] | 88.95% |
| Validation-trained global single | 8 | 0.266776 | 0.187734 | +0.079042 | [+0.066221,+0.093365] | 90.75% |
| Validation-trained *family* single | 4 | 0.272995 | 0.186572 | +0.086424 | [+0.071889,+0.100265] | 89.68% |
| Validation-trained *family* single | 8 | 0.266776 | 0.159729 | +0.107048 | [+0.088077,+0.126610] | 90.95% |
| Target-circuit pilot-medoid single | 4 | 0.272995 | 0.261124 | +0.011872 | [+0.005797,+0.018346] | 51.95% |
| Target-circuit pilot-medoid single | 8 | 0.266776 | 0.259252 | +0.007524 | [-0.003699,+0.019154] | 42.79% |

**Conclusion:** among these source conditions, a historically
ideal-trained choice of a single QPU has much better mean ideal
fidelity than distributing B=40k shots at fixed cost. The *pilot-only*
selector narrows the gap considerably; for M=8 its paired CI includes
zero, and distributed is actually better in a majority of individual
trials despite a higher mean error. Do **not** call a universal
single-QPU victory.

**Fairness qualifications:** the historically validation-trained
selector learns from ideal-labeled *past* workloads and its training
acquisition cost is **excluded**; it is an informative **prior-quality
reference**, not a calibration-free online QPU selector. The
pilot-medoid uses **200 target shots on each enrolled QPU** and gives
the chosen QPU only B-(M-1)*200 shots to estimate the output; all pilot
shots are charged against B. With two QPUs symmetric agreement gives
no reliability ranking, so G1 selected M=4 and 8. A hindsight best
individual QPU is a distinct, **undeployable oracle**. Every frozen
distributed F mean is checked against original RQ1-E F on test,
M=4/8; the completed runner passed its publication gate.

**Adverse/exception:** QFT is a real within-archive exception.
For the 4-QPU all-subset, frozen-consensus distributed minus
validation-family single mean is **-0.007819** (95% workload-cluster
CI [-0.011849,-0.003991], six QFT algorithm-size clusters).
Against pilot-medoid it is **-0.010198**
(CI [-0.014723,-0.005960]). This slice is *post-hoc* and not
multiplicity-adjusted: use as a demonstrative counterexample, not
a validated universal QFT rule.

**Source table selectors:**
- \`results/paper_validation/paper-g1-single-competitiveness-v1/
single_vs_distributed.csv\`: subset_size=4/8,
  merger=consensus_frozen; baseline=validation_global /
  validation_family / pilot_medoid.
- Same folder \`absolute_ideal_tvd.csv\`: same M, merger; policy=
  distributed_fixed / validation_global / validation_family / pilot_medoid.
- \`by_algorithm.csv\`: algorithm=qft, merger=consensus_frozen,
  baseline=validation_family or pilot_medoid.
- \`analysis_manifest.json\`: 142,710 paired rows; 67 corrected test
  workload groups, 21 validation-trained workload groups; frozen
  source code/data lineage.

**Editorial:** MAIN CLAIM and MAIN FIGURE 1. No blanket claim
that an informed single QPU is always best or that pilot-medoid is
as accurate as the validation-label-informed selector.

### C2 — Primary: composition and merger strongly affect accuracy;
consensus is conditional and has failure modes.

**Dataset:** full RQ0 v2, B=40,000 total shots, equal per-QPU allocation,
corrected test workloads, **full-sample** consensus vs uniform at matched B.

| M | Uniform ideal TVD | Full consensus ideal TVD | Paired consensus-minus-uniform | Cluster 95% CI | Signed paired p95 |
|---:|---:|---:|---:|---|---:|
| 2 | 0.313597 | 0.313597 | 0 | [0,0] | 0 |
| 4 | 0.311837 | 0.273461 | -0.038375 | [-0.047376,-0.030349] | +0.0143 |
| 8 | 0.310815 | 0.268713 | -0.042102 | [-0.051609,-0.033484] | +0.0155 |

M=2 equal weights are **algebraically identical** under symmetric
leave-one-out disagreement; do not treat as independent evidence
for a learned consensus preference. The M=4 95th percentile of
**absolute** ideal TVD is **higher** for consensus (about 0.8270
versus uniform 0.8136), even though the mean improves. Signed
p95 >0 means a harmful tail remains.

**Composition:** among all 70 size-4 named subsets, consensus
mean ideal TVD ranges **0.206099–0.350487** at B=40k,
whereas all eight QPUs give **0.268713**. **32/70** four-QPU
subsets retrospectively beat all eight. The best subset is an
**offline oracle ranking**, and changing M changes individual
shot shares, membership and possibly merging weights.

**Mechanistic context:** the learned full-sample consensus weight
for FakeKyoto in the all-eight case is about 0.0444 (uniform
baseline 0.125); its offline per-device ideal TVD is about 0.6902.
This is consistent with effective downweighting of a severely
biased/disagreeing source, **not proof of learned ideal-fidelity
ranking** (eight-way pair concordance is only ~48%).
At M=8/B=40k, RandomCircuit mean *worsens* by about
+0.00933 consensus-minus-uniform while BV improves by
about -0.09637. This is circuit-conditional behavior.

**Source table selectors:**
- \`results/rq0/dss-full-20261106/paired_vs_uniform.csv\`:
  split=test, allocation=equal, budget=40000,
  policy=consensus, subset_size=2/4/8.
- Same folder \`summary.csv\`: split=test, allocation=equal,
  budget=40000, subset_size=2/4/8,
  policy=consensus/uniform.
- \`results/rq0/dss-full-20261106/scaling_composition/
subset_dispersion_by_budget.csv\`: policy=consensus,
  budget=40000, M=4/8.
- \`results/rq0/dss-full-20261106/consensus_mechanism/REPORT.md\`:
  source-weight mechanism, Kyoto sensitivity, family failure cases.

**Editorial:** MAIN CLAIM and MAIN FIGURE 2. Explain the
benefit *relative to uniform merging*, not as proof of superiority
to the selected-single G1 baseline. RQ0's full-sample estimator is
not numerically interchangeable with pilot-frozen G1.

### C3 — Primary efficiency: global stopping can save a large fraction
of shots, **but does not certify ideal fidelity**.

**Dataset:** original RQ1-E exhaustive, corrected 67 test workloads,
70 four-QPU subsets, frozen pilot-consensus, epsilon=0.005,
B=40,000, original round-based global G with 50*M=200
**total** shots between checks. Exact same source/split and F
fixed-shot estimator as G1 M=4.

| Method | Mean executed total shots | Mean absolute ideal TVD | Signed G-minus-F TVD | Within 5% of own F error *if early* |
|---|---:|---:|---:|---:|
| F fixed | 40,000 | 0.272995 | 0 by design | N/A |
| G global | 22,714 | 0.273616 | +0.000621 | 83.48% |

G reduction **17,285.6 shots = 43.21% of B**;
G-minus-F signed ideal TVD 95% workload-cluster CI
**[+0.000339,+0.000977]**; paired signed
p95 **+0.00651**. Early-stop frequency **65.65%**.
About **16.52% of early-stopped cases do not satisfy**
the 5%-relative-degradation tolerance.
The threshold means \(\Delta_{\rm TVD}\le 0.05\,
{\rm TVD}(F,P^*)\); this is **NOT** \({\rm TVD}\le0.05\)
and is NOT guaranteed from convergence alone.
No-early-stop cases trivially pass preservation checks and must
never inflate the early-only statistic.

**Relation to earlier RQ1 v1:** the earlier *sampled*
four-QPU test study reported G ~22,676 mean shots and 0.26893
ideal TVD. The full exhaustive **RQ1-E** M=4 results above
(22,714, 0.273616) cover all 70 size-4 subsets and
provide the better main-paper estimate. Do not splice the old
sampled study's 0.26829 F with new exhaustive G.

**Source selectors:**
- \`results/rq1_exhaustive/rq1e-v11-six-ceilings-16w/
by_subset_size.csv\`: split=test, budget=40000,
  epsilon=0.005, subset_size=4, merger=consensus_frozen,
  method=F/G; fields mean_shots, mean_ideal_tvd,
  mean_signed_delta_tvd, early_stop_rate,
  within_relative_5pct_early, p95_signed_delta_tvd,
  delta_ci_low/high, shots_ci_low/high.

**Editorial:** MAIN CLAIM and MAIN FIGURE 3; report *absolute
ideal TVD and executed N* together, plus early-only adverse risk,
not just average saving.

### C4 — Main systems qualification: the global check interval
is part of the algorithm and confounds naive cross-M comparisons.

**Dataset:** G4, 88 workload clusters, 5 circuit seeds,
3 IID repetitions, 4 preselected M=2 subsets, 4 preselected
M=4 subsets, 1 M=8 subset, frozen consensus, B=40k,
epsilon=0.005. Identical replay streams, pilot, fixed
allocation and merger; only the checkpoint clock differs.
Original checks after 50*M total new shots; harmonized checks
after **200 total new shots**. Comparing stop times is a
*same-trial paired effect*; both use common F for degradation.

| M | Original mean N | 200-shot clock mean N | New minus old shots | Cluster 95% CI (shots) | New minus old ideal TVD |
|---:|---:|---:|---:|---|---:|
| 2 | 20,346 | 23,851 | +3,506 | [+2,844,+4,166] | -0.000771 |
| 4 | 23,305 | 23,305 | **0 exactly** | [0,0] | **0 exactly** |
| 8 | 26,695 | 23,358 | -3,337 | [-4,058,-2,595] | +0.000398 |

M=2 TVD paired CI **[-0.001100,-0.000502]**;
M=8 TVD paired CI **[+0.000203,+0.000611]**.
With M=2 the common clock checks *less often* and typically
stops later; with M=8 it checks *more often* and typically
stops earlier, trading a little additional fidelity.
M=4 has *identical* costs and estimates by construction and
passes the DGX control. Difference is substantial in shots
(about 8–9% of the 40k ceiling), not necessarily in ideal TVD.
It does not invalidate within-M F/G contrasts; it limits
attribution of cross-M patterns to backend count alone.

**Source selectors:**
- \`results/paper_validation/paper-g4-200shot-global-clock-v1/
clock_sensitivity.csv\`: merger=consensus_frozen,
  subset_size=2/4/8,
  metric=harmonized_minus_original_shots and
  harmonized_minus_original_tvd.
- Same file: original/harmonized early-stop fractions and
  within_relative_5pct_early. \`analysis_manifest.json\`:
  23,760 rows, 88 workload groups.

**Editorial:** MAIN FIGURE 4 (or inset of Figure 3 if page
budget is tight). For a cross-M stopping comparison, use
**harmonized** G200, not unqualified original M-dependent
monitoring.

### C5 — Supporting methodological robustness: finite-histogram
perturbation does not erase the selected consensus mean gains.

**Dataset:** G3, 16 deliberately selected algorithm-size
workloads (size 4 and 14 for each of eight families), one
deterministically selected 4-QPU subset plus the eight-way
subset; five source seeds, 32 outer source-histogram
multinomial resamples and 3 paired inner draws;
B=40k, full-sample RQ0 consensus versus uniform.

| M | Mean signed consensus-minus-uniform TVD | Source-plus-workload 95% CI | Median within-workload outer SD |
|---:|---:|---|---:|
| 4 | -0.033128 | [-0.063081,-0.009944] | 0.000203 |
| 8 | -0.039613 | [-0.055697,-0.024562] | 0.000229 |

The archive's **finite empirical histogram** perturbations
do not reverse these selected *mean* effects. However,
M=4 signed p95 **+0.00993** and ~30.4% of scored rows
have consensus worse than uniform; this is *not*
individual-case robustness, and 16 workloads do not equal
67 independent test workloads. Plug-in bootstrap fixes
observed support and cannot capture unseen outcomes,
noise-model misspecification or temporal drift.

**Source:** \`results/paper_validation/
paper-g3-source-uncertainty-v1/source_bootstrap.csv\`:
\`source_and_workload_ci_low/high\` (not merely the
workload-only \`delta_ci_*\` columns).

**Editorial:** SUPPORTING evidence in the main results
paragraph or supplementary robustness figure/table. Not a
new independent validation claim.

### C6 — Supporting negative finding: hierarchical pausing and
local-stability allocation have modest incremental benefit.

**RQ1 G-vs-H direct paired follow-up**, M=4, B=40k,
epsilon=.005, patience 3, frozen consensus, 88 workload
clusters: H minus G **-56.16 shots** (cluster 95% CI
[-94.09,-24.96]) and **-0.0000222 ideal TVD**
(CI [-0.0000347,-0.0000108]).
The shot benefit is **0.14% of 40k** and the TVD effect is
tiny. Statistical nonzero is not a practical breakthrough.

**RQ2 fixed-budget A**, all workloads, M=4, B=40k,
frozen consensus: DSS_HA minus VAR_HA **+0.00001186
TVD** (cluster 95% CI [-0.00000386,+0.00002636])
at **exactly equal total shots**.
At M=8/B=10k DSS_HA is *worse* by **+0.000823**
(CI [+0.000539,+0.001184]), a non-universal adverse
small-budget regime. This comparison is exploratory,
unadjusted for the many fixed-shot contrasts.

**RQ2 B matched stopping at own N:** for M=4,
corrected test split and frozen consensus, DSS_HA
minus its same-N static-uniform prefix **-0.0001445**
while VAR_HA minus **its own** same-N uniform prefix
**-0.0002312**. These reference N values differ; comparing
the two mean improvements does **not** test a direct
identical-N DSS-versus-VAR allocation effect.

**Source selectors:**
- \`results/rq1_followup/rq1f-2policy-full/
paired_effects.csv\`: subset_qpus=4, budget=40000,
  epsilon=0.005, patience=3, merger=consensus_frozen.
- \`results/rq2/rq2-exhaustive-v1/fixed_paired_effects.csv\`:
  split=all, subset_size=4, budget=40000,
  merger=consensus_frozen, lhs_policy=DSS_HA,
  rhs_policy=VAR_HA; and M=8, budget=10000.
- \`results/rq2_matched_cost/
rq2b-equalshots-full-40k-e005-p3-v1/
by_subset_size.csv\`: split=test, subset_size=4,
  merger=consensus_frozen, policy=DSS_HA/VAR_HA.

**Editorial:** one succinct main-text table or paragraph
establishing diminishing returns; full allocation grids,
confidence intervals, tiny family differences and
post-hoc matched-N diagnostics in the supplement.
Avoid an affirmative claim of statistical *equivalence*,
since no prospective equivalence test was registered.

## 3. Priority ranking for the manuscript

| Rank | Scientific statement | Decision | Where |
|---:|---|---|---|
| 1 | Strong prior-informed single-QPU choice usually beats distributed fixed-B estimation | **PRIMARY; context-qualified** | Main Fig 1 |
| 2 | Agreement-based merging can help greatly relative to uniform, but composition and consensus failure matter | **PRIMARY; conditional** | Main Fig 2 |
| 3 | Global stopping saves ~43% average shots for selected M=4/B=40k protocol but incurs early-stop fidelity risk | **PRIMARY** | Main Fig 3 |
| 4 | Check frequency explains part of apparent cross-QPU-count stopping trend | **MAIN SYSTEMS CONTROL** | Main Fig 4 |
| 5 | Source-histogram bootstrap preserves selected mean consensus effect | **SUPPORTING / LIMITATIONS** | Brief main text, supplement |
| 6 | Hierarchical/local-convergence adaptation gives tiny marginal advantage | **NEGATIVE DESIGN LESSON** | Compact main text, supplement |
| — | Retrospective best 4-QPU subset, hindsight-best single | **DIAGNOSTIC ORACLES** | Supplement / qualified illustration |
| — | Real-hardware superiority, latency/money savings, universal ideal-fidelity accuracy guarantees | **NOT EVALUATED** | Explicit limitations |

**Suggested one-sentence contribution:** "We characterize the
fidelity–measurement-cost trade-off of heterogeneous shot-wise execution,
showing that single-device quality selection often dominates distributed
fixed-shot estimates, consensus merging helps conditionally, and global
stopping achieves large shot savings while adding local controller
complexity offers limited incremental benefit."

## 4. Essential citation / methods boundary

Related previous work on shot-wise distribution, black-box incremental
execution, single-backend StableShots and QoS-aware Quantum Broker
motivates the question but must not be repackaged as novel mechanics.
Our new claim is the **controlled empirical comparison** of
membership/merging, stopping, and allocation under a **total-shots**
objective with **ideal-output evaluation**. Earlier StableShots
stability with respect to a large sampled noisy-backend reference
is not an ideal-fidelity guarantee.

**No additional campaigns are planned** per the paper's scope
decision. Conclusions must remain source-conditional. All intervals
above are exploratory and unadjusted; no independent QPU campaigns
or hardware traces were collected.

## 5. Manuscript language guardrails

Write: "Under the archived heterogeneous noisy-backend model,
validation-trained single-QPU selection outperformed distributed
fixed-shot estimation on average, but the conclusion depends on
selection information and workload family."

Do NOT write: "A single QPU is always better than distributed
quantum execution." Do NOT write: "Consensus learns which
backend is nearest the ideal" or "global stopping preserves
fidelity without loss". Do NOT claim a novel device-selection
algorithm: validation-family/global uses past ideal labels and
excludes historical training costs. Do NOT imply that the
post-hoc matched-N stopping scorer is a direct same-N
DSS_HA-vs-VAR_HA experiment.

Rely on signed **paired** differences with confidence intervals
for claims, and on mean/p95 **absolute ideal TVD** for the
interpretation of accuracy; never replace one with the other.
