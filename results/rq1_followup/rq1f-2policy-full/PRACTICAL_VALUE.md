# RQ1 follow-up: practical significance and controller decision

**Analysis date:** 2026-10-29. **Status:** post-hoc exploratory screening, **not** a new confirmatory test.

Source: [full paired follow-up](paired_effects.csv), [policy means](summary.csv), [experimental manifest](manifest.json), and [original follow-up report](REPORT.md). This document evaluates *incremental* effects of **H-pause** relative to **G**, not their original shot savings relative to the ceiling-budget F.

## Evidence and coverage

- Published source: **1,013,760 observations**, **506,880 matched G/H-pause pairs**, **88 algorithm–qubit-size clusters**, across **96 settings** (2/3/4 QPUs × 4 ceiling budgets × 2 epsilons × 2 mergers × 2 patience configurations).
- Each setting has **5,280 pairs** and reports algorithm-size cluster-bootstrap 95% confidence intervals using **1,200 replicates**. Reported intervals are **unadjusted for 96 comparisons**.
- All **96/96 settings** have a negative mean H−G shot difference whose reported 95% cluster-bootstrap interval is also entirely negative.
- Mean H−G ideal TVD is negative in **77/96** settings and positive in **19/96**. Its reported 95% interval is entirely below zero in **34/96** settings and entirely above zero in **0/96**; these are descriptive, multiple-comparison-unadjusted results, not a noninferiority finding.
- Largest observed within-setting **95th percentile of signed H−G ideal TVD** is **0.001136**. A positive value denotes worse H fidelity on a trial. Across settings, the proportion of trials where H's TVD exceeds G's reaches **11.40%**. This does not bound the extreme maximum.
- Offline equal-actual-shot F-cost diagnostics are **retrospective**. They do not prove H's superiority to any fixed advance-selected budget or to the original F at the ceiling.

## Incremental savings by backend count and merger

Percentage gain = 100 × (mean G shots − mean H shots) / mean G shots. Percentages are **relative to G's realized mean cost**, not to the total-shot ceiling.

| QPUs | Merger | Gain range, 16 settings | Mean of 16 cell gains | Meets exploratory screen | Worst cell p95 signed TVD change |
|---:|---|---:|---:|---:|---:|
| 2 | Uniform | 1.55–2.72% | 2.12% | 13/16 | 0.001136 |
| 2 | Frozen consensus | 1.55–2.72% | 2.12% | 13/16 | 0.001136 |
| 3 | Uniform | 1.30–2.15% | 1.79% | 16/16 | 0.000874 |
| 3 | Frozen consensus | 0.27–0.98% | 0.58% | 0/16 | 0.000295 |
| 4 | Uniform | 1.01–2.52% | 1.87% | 16/16 | 0.000575 |
| 4 | Frozen consensus | 0.16–0.70% | 0.31% | 0/16 | 0.000087 |

These are equal-weight summaries across parameter settings (not estimates of a new deployment distribution).

## Screening rule (explicitly post-hoc)

A setting passes **only** if:

1. H saves **at least 1.00%** of G's realized mean shots;
2. observed **p95(H ideal TVD − G ideal TVD) ≤ 0.001** absolute TVD;
3. the reported 95% clustered confidence interval for **mean H−G shots** is entirely below zero.

**58/96 settings pass this illustrative screen.** These thresholds were chosen **after** viewing outcomes and are a practical filter only. In particular, the empirical 95th percentile is not a confidence upper bound on the population tail, and a small average TVD change does not exclude occasional regressions.

## Representative 4-QPU setting

At ceiling 40,000, epsilon 0.005 (negative mean TVD change means slightly better H fidelity):

| Merger | Patience | Mean G shots | Additional shots saved by H | Gain versus G | Mean H−G ideal TVD | p95 H−G ideal TVD |
|---|---:|---:|---:|---:|---:|---:|
| Uniform | 3 | 24130.1 | 608.2 | 2.52% | -0.000022 | 0.000417 |
| Uniform | 5 | 24652.1 | 587.9 | 2.38% | -0.000012 | 0.000279 |
| Frozen consensus | 3 | 23264.6 | 56.2 | 0.24% | -0.000022 | 0.000000 |
| Frozen consensus | 5 | 23800.4 | 50.0 | 0.21% | -0.000005 | 0.000000 |

Uniform merging yields a materially larger *incremental* shot reduction than frozen consensus in these configurations. This is not a controlled cross-merger causal comparison: both the global stability trajectory and stopping allocation differ between mergers.

## Decision

**Keep G as the default stopping architecture**, because it has a simpler state/control model and captures most of the saving relative to a fixed ceiling. **Retain H-pause as an optional research policy**, especially with uniform merging and three or four QPUs (all 32/32 cells pass the exploratory screen). For two QPUs, the incremental reduction is around 1.55–2.72% across mergers, with a less favorable observed worst-case p95, so its value depends on operational complexity and risk tolerance.

With frozen consensus, H-pause's incremental gain for three QPUs is **0.27–0.98%** and for four QPUs **0.16–0.70%**. Without quantitative control-overhead measurements, those small gains are not enough to recommend extra architecture as the default.

**Do not claim guaranteed fidelity, statistical noninferiority, reduced latency, reduced provider costs, or an absolute TVD quality threshold.** CPU/GPU use, orchestration effort and pause/resume overhead were not experimental response variables, and this study used synthetic iid replay from noisy archived backend histograms, not live hardware. Shot ceilings were independently seeded in the original runner, so do not interpret paired changes *across ceilings* as matched replay trajectories.

## Reproducing the decision matrix

[practical_value_matrix.csv](practical_value_matrix.csv) is derived, one row per published setting, solely from paired_effects.csv and summary.csv. Join by `subset_qpus,budget,epsilon,merger,patience` and G policy. Compute:

- `additional_shots_saved_by_h = -mean_h_minus_g_shots`
- `incremental_savings_pct_of_g_shots = 100 * additional_shots_saved_by_h / G.mean_shots`
- `exploratory_screen = meets_screen` if the three screening criteria above hold; otherwise `below_screen`.
- Carry over the precomputed cluster-bootstrap confidence intervals, p95 signed TVD and worsening fractions **without recalculating or treating correlated rows as independent**.

This decision matrix is a deterministic derived artifact, not a new independent experiment or a modified preregistered protocol.
