# Main-paper figure blueprint — from the DSS evidence audit

**Companion:** [claim evidence audit](PAPER_CLAIM_EVIDENCE_AUDIT_2026-11-09.md).
**Status:** figure specifications **only**, no figures claimed to have
been generated or independently visually checked. The underlying
source tables already exist; no new scientific simulation is required.

**Figure rule:** each main panel must give the reader a meaningful
scientific decision: is distributing worth it, can merging help,
how much can stopping save without unacceptable degradation,
and how sensitive is that gain to detector timing?
All figures compare **total counted shots**, not per-device shot
ceilings. Show workload-cluster uncertainty and adverse outcomes
without interpreting replay observations as independent QPU runs.

## Figure 1 — Single-device selection sets the bar for distributed execution

**Question:** At B=40,000 **total shots**, when does fixed
multi-QPU estimation outperform a competent single QPU?

**Source:** \`results/paper_validation/
paper-g1-single-competitiveness-v1/\`
\`single_vs_distributed.csv\` and \`absolute_ideal_tvd.csv\`.

**Population:** corrected 67 test algorithm-size groups; 5 source
seeds × 3 synthetic repeats; 70 size-4 subsets or one size-8
subset per workload; both mergers available, but primary is
**pilot-frozen consensus**. M=4 and M=8 data do not have equal
numbers of subset-level rows; present them separately and never
pool without explicit target weighting.

**Panel A (absolute fidelity):**
x=policy (fixed distributed frozen consensus,
validation-trained global single, pilot-medoid single),
y=mean absolute ideal TVD (0 is ideal), two distinct M=4/M=8
facets. Add 95% workload-cluster uncertainty if
desired; **do not** infer paired significance from overlapping
marginal CI bars.

Target values:
- M=4: 0.272995 distributed, 0.192772 validation single,
  0.261124 pilot-medoid.
- M=8: 0.266776 distributed, 0.187734 validation single,
  0.259252 pilot-medoid.

**Panel B (primary paired inference):**
x=mean \(\Delta={\rm TVD}(multi)-{\rm TVD}(single)\),
vertical zero line, bootstrap 95% CI, y=single baseline
within M=4 and M=8 facets. Values:
- M=4 vs validation single +0.080223
  [+0.067531,+0.094294]; vs pilot medoid +0.011872
  [+0.005797,+0.018346].
- M=8 vs validation single +0.079042
  [+0.066221,+0.093365]; vs pilot medoid +0.007524
  [-0.003699,+0.019154].

*Annotation:* the validation-trained selector used past
validation *ideal labels*, with historical training cost
excluded. The pilot-medoid charges 200 target-circuit
shots *per participating device*; the selected QPU gets
B-(M-1)*200 estimator shots. Never label a hindsight-oracle
winner as deployable.

**One-sentence caption takeaway:** "With access to
prior ideal-labeled validation tasks, selecting a single
QPU often outperforms fixed distributed estimation at
the same total shot cost; a fully charged pilot-only
selector gives a much closer and heterogeneous comparison."

**Supplementary panel:** per-algorithm contrasts, including
the post-hoc QFT exception where four-QPU frozen-consensus
multi beats validation-family single by -0.007819 TVD
(6 workload clusters, unadjusted CI), and p95 adverse
paired difference. Do **not** replace this with a
cherry-picked QFT main outcome.

## Figure 2 — Merging helps conditionally, composition matters

**Question:** Does increasing QPU count or using
agreement-based consensus reliably improve fidelity?

**Source:** \`results/rq0/dss-full-20261106/\`
\`paired_vs_uniform.csv\`, \`summary.csv\` and
\`scaling_composition/subset_dispersion_by_budget.csv\`;
optionally \`by_exact_subset.csv\` to plot all subset identities.

**Population:** corrected test split, equal shot allocation,
B=40,000, **full-sample RQ0 consensus** (not G1's
pilot-frozen estimator). All size-4 subsets and the one
size-8 configuration.

**Panel A:** paired **consensus minus uniform** ideal-TVD
mean ± 95% workload-cluster CI for M=2, M=4, M=8,
zero line; M=2 exactly zero by symmetry.
M=4 -0.038375 [-0.047376,-0.030349],
M=8 -0.042102 [-0.051609,-0.033484].
For M=4, signed paired p95 +0.0143
shows that the mean gain is not tail dominance.

**Panel B:** distributions of *subset mean absolute* ideal
TVD at the same B for all 70 size-4 combinations;
one horizontal line for the all-eight result.
Range of four-QPU means 0.206099–0.350487,
all-eight mean 0.268713, and 32/70 selected
four-QPU means below that line.
Plot actual named subset-level means (from
\`by_exact_subset.csv\`) as **descriptive configurations**;
do not attach an inferential CI based on 70
overlapping subsets as if independent data.

**Panel C (optional small counterexample inset or
supplement):** M=8 family-specific consensus gain:
BV about -0.09637, RandomCircuit +0.00933.
If plotted, label non-multiplicity-adjusted exploratory
family comparison and source
\`consensus_mechanism/REPORT.md\`.

**Takeaway:** "Consensus may substantially improve
the average relative to naive uniform merging,
but device composition, circuit family and
adverse tails determine whether it is beneficial."
This is **not** a contradiction of Figure 1:
the reference comparator is different and the
consensus estimator is full-sample, not frozen.

## Figure 3 — Global stopping: shot savings and the cost of premature convergence

**Question:** How does a global stopping detector
change the *measured* fidelity–shot frontier?

**Primary source:** \`results/rq1_exhaustive/
rq1e-v11-six-ceilings-16w/by_subset_size.csv\`.
Use split=test, merger=consensus_frozen,
subset_size=4, epsilon=0.005, method=F/G,
budgets B=10k,20k,40k,60k,80k,100k.

**Panel A:** x=actual **mean total executed shots**,
y=**mean absolute ideal TVD**, curves for fixed F
and stopping G at each same-ceiling B, connected
*only within* the same B to show its cost/accuracy
tradeoff. Distinguish actual N from the ceiling.
At B=40k: F (40,000,0.272995), G
(22,714,0.273616). Do not imply this is
a fixed-N paired comparison: same source replay,
different N by design.

**Panel B:** x=budget ceiling, y=mean executed
shot saving percentage and early-stop-only
relative 5%-fidelity-preservation pass rate.
If dual axes would confuse, use separate
aligned panels; **do not** place different
units on the same unlabeled scale. At B=40k,
G saves 43.21% of total shots, and
83.48% of actually early-stopped cases pass
the \(\Delta\le 0.05\,{\rm TVD}(F,ideal)\)
tolerance (16.52% fail).

**Tail annotation:** at B=40k the
paired G-minus-F delta mean +0.0006208
(95% workload-cluster CI
[+0.0003388,+0.0009765]), signed
p95 +0.006507; absolute TVD remains
~0.2736, not a high-fidelity guarantee.
No-early-stop cases pass preservation
checks tautologically; figure must
show early-only rates.

**Takeaway:** "A global convergence detector
cuts shots substantially, but stable empirical
mixtures can remain far from the ideal and
some early terminations cause nontrivial
additional fidelity loss."

## Figure 4 — Detector granularity changes conclusions about scaling

**Question:** Are cross-QPU stopping cost trends
properties of the number of devices or of the
chosen checkpoint frequency?

**Source:** \`results/paper_validation/
paper-g4-200shot-global-clock-v1/clock_sensitivity.csv\`,
merger=consensus_frozen, M=2/4/8,
metrics \`harmonized_minus_original_shots\` and
\`harmonized_minus_original_tvd\`.

**Population:** same 88 algorithm-size workload
groups, 5 seeds, 3 replay streams, preselected
four M=2 subsets, four M=4 subsets,
one M=8 subset, B=40k, identical
pilot-frozen weights, same fixed
per-device 50-shot allocations.
Original detector checks at each 50*M
total additional shots (100/200/400);
harmonized at every **200 total**
additional shots after counted pilots.

**Panel A:** paired change in *executed total shots*
x=QPU count, y=N_200-N_(50M) mean
with workload-cluster 95% intervals:
M=2 +3506 [+2844,+4166],
M=4 **0 exactly**,
M=8 -3337 [-4058,-2595].
Add an inset showing original and harmonized
mean absolute N for each M.

**Panel B:** paired ideal-TVD change
TVD_200 - TVD_(50M):
M=2 -0.000771
[-0.001100,-0.000502],
M=4 0 exactly,
M=8 +0.000398
[+0.000203,+0.000611].
Show adverse tails and early-only
preservation rates if space allows;
otherwise report those in supplement.
The M=4 exact equality is a
**reconstruction / control assertion**.

**Takeaway:** "A fixed 200-total-shot
checkpoint largely eliminates an artificial
cross-M difference caused by using one
full M-device round between checks;
earlier stopping trades some mean fidelity
for fewer shots in the eight-QPU case."
Do not claim a 200-shot clock is optimal.

## Negative result: compact main text + supplementary table, not a fifth figure

- RQ1 H-pause minus G, four QPUs, B=40k:
  **-56.2 shots** (-0.14% of ceiling),
  mean ideal TVD -0.0000222. This is a
  practically small increment even if an
  exploratory CI excludes zero.
- RQ2 A, equal B=40k, four QPUs:
  DSS_HA minus VAR_HA mean +0.0000119
  ideal TVD (interval spans zero);
  small-budget eight-QPU B=10k
  DSS_HA penalty +0.000823 on average.
- Post-hoc RQ2 B matched-stopping diagnostics
  are not direct same-N DSS-vs-VAR comparisons.
- Source G3 bootstrap robustness at size 4
  and 14 across eight families:
  four-QPU consensus-minus-uniform mean
  -0.03313 (source+workload CI
  [-0.06308,-0.00994]),
  eight-QPU -0.03961
  ([-0.05570,-0.02456]).
  These are supportive source-conditional checks,
  not a new physical uncertainty model.

## Graphical and statistical consistency checks before final rendering

1. Verify CSV selector cardinalities before plotting
   (G1 67 clusters, RQ0 test 67,
   G4 88, G3 16).
2. Use error bars on **paired** contrasts;
   marginal/absolute TVD error bars are
   not a substitute for paired inference.
3. Mark B as the **total** shot budget,
   and explicit N as **executed** shots
   when stopping occurs.
4. Distinguish **full-sample consensus**
   from **pilot-frozen consensus** in
   captions, legends and estimator formulas.
5. Do not sort or select devices/subsets by
   offline ideal fidelity and describe the
   resulting ranking as an online policy.
6. Respect field signs:
   G1 (distributed - single) **positive means
   worse distributed**; RQ0 (consensus -
   uniform) negative means consensus better;
   G4 (200-clock - original clock)
   negative shots means more savings.
7. Histograms can have tails far from
   their mean; preserve paired p95 and
   individual outcome or early-stop
   failure information where possible.
8. Discuss RQ0/RQ1/RQ2 published "test"
   workloads as **originally partitioned
   but already repeatedly inspected**,
   not as independent confirmation.
9. The original 8-backend universe and
   synthetic stationary noisy histogram
   setting limits conclusions. No
   runtime, price or real hardware claims.

**Recommended main-text order:** first the
single-QPU decision baseline (Fig 1);
then why aggregation and composition can
help or harm (Fig 2); then global stopping
at measured fidelity cost (Fig 3);
finally the controller-check-clock control
(Fig 4). Conclude with diminishing
returns of more local monitoring /
adaptive allocation and source-conditional
uncertainty limitations.
