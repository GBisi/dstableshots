# RQ2 v1 — exhaustive-subset allocation, then global stopping

**Registered:** 2026-10-29. **Status:** implementation/validation pending; no RQ2 results claimed.
**Nature:** exploratory (QSimBench++ workloads have already been inspected for RQ0/RQ1/RQ1-E).
This is a new RQ2 study, not an amendment to frozen RQ0/RQ1 results.

## Central question

With the same selected QPUs, fixed non-oracle convex merge weights, and shot ceiling,
does local-convergence-driven allocation improve ideal bitstring TVD compared with
static uniform, static pilot-informed, and marginal-variance-driven allocation?

**Experiment A (primary):** every policy executes **exactly B total shots**. Only
the allocation changes. Compare paired ideal TVD at identical shot costs.

**Experiment B (secondary):** all policies use the *same* global TVD detector
configuration and a *common total-executed-shot checkpoint grid*. Compare
ideal-TVD-versus-actual-shot frontiers and failures. A policy stopping later and
using more shots does NOT demonstrate superior allocation at matched cost.

Do not pool A and B as a single causal effect.

## Data, matching, subsets and splitting

Archive: QSimBench++ `mqt_4_14_cpu`, pinned to source commit
`90920baa018f408725bc58b1570199b163b90a06`. Eight noisy backends,
88 algorithm/size groups, five source seeds each. References are exact
noiseless circuit probabilities reconstructed only for post-hoc evaluation.
The archive stores aggregated counts, **not temporal shot-order records**.

Generate deterministic conditional iid replay streams with per-backend
SHA-256 seeds, independent of scheduler, merger, and comparison arm.
Within a (circuit, source seed, B, repeat, QPU) trial, every scheduler
consumes **identical per-QPU stream prefixes** for any allocation it makes.
No ideal-reference value, post-pilot backend count, or hindsight selection
can affect scheduling.

Enumerate **all 247 distributed subsets of sizes 2–8**:
C(8,2)+C(8,3)+...+C(8,8)=247. Record the additional eight
single-QPU subsets as **single-policy controls** only; their allocation
comparisons are tautological. Thus every nonempty subset (255 total) is covered.
All subsets are chosen independently of measured quality.

Reuse the SHA-256 algorithm-size validation/test split from RQ1 for
descriptive stratification only; it is **not an unexamined holdout**.

## Counts, weights, and causal policy definitions

Pilots: **200 shots per QPU**, counted in B. All remaining shots arrive
in **one 50-shot batch assigned to exactly one QPU per scheduler decision**.
Budgets must be multiples of 50 and permit all pilots.
All decisions see only cumulative outcomes of executed shots.

Merger: `uniform` or `consensus_frozen`, computed **once** from all
200-shot/QPU pilots. Merge normalized per-QPU empirical distributions
with these fixed nonnegative weights throughout. Never renormalize away a
nonselected, temporarily paused, or reactivated QPU; never substitute
realized-shot pooling for fixed weights.

With two QPUs, leave-one-out consensus disagreements are equal, so the
two consensus weights are identically 1/2: `consensus_frozen` and
`uniform` are mathematically redundant; retain as a code-equivalence
audit or deduplicate in summaries.

**Four scheduler policies** (all share pilot/shot batches/merge):

1. `static_uniform`: cyclic round-robin selection after equal pilots.
2. `static_pilot`: freeze post-pilot target fractions proportional to
   `alpha_i * sqrt(max(1 - ||p_hat_i,pilot||_2^2, 1e-4))`.
   At each step choose the QPU most below its target cumulative share
   of post-pilot shots; deterministic tie-breaking.
3. `DSS_HA`: assign batches by an explicit local empirical-distribution
   change score. Maintain each backend's last four **local** snapshots
   (updated only after that backend receives a batch); after four
   snapshots, score `alpha_i * (TVD(new, snapshot[-4]) + 1e-4)
   / sqrt(n_i)`. Before sufficient history, use a declared 0.05
   prior change score. The signal is not guaranteed to predict
   lower ideal TVD; record its negative regimes.
4. `VAR_HA`: prioritize the estimated one-batch marginal reduction
   `alpha_i^2 * max(1 - ||p_hat_i||_2^2, 1e-4)
      * (1/n_i - 1/(n_i + 50))`.
   This is a multinomial integrated-squared-error variance surrogate,
   **not** an exact optimizer for TVD.

For both dynamic policies, every `4*M`-th post-pilot decision is a
deterministic least-sampled-QPU exploration step. Both dynamic methods
use the same forced exploration frequency. All four schedulers obey a
**final-horizon floor** of at least `max(200, floor(0.1*B/M/50)*50)`
shots per QPU. Reserve batches toward unmet floors when needed to
make the floor feasible by B. Experiment B may stop before that
post-pilot floor; it always satisfies the 200-shot/QPU pilot minimum.
A backend can be selected again after many unselected decisions:
inactivity is not permanent removal. All costs are actual shots.

## Global detector (Experiment B only)

The detector is exactly the RQ1 `Detector` applied to the merged
distribution, with lookback=3 checkpoints, epsilon in {0.005, 0.01}
and patience in {3,5}. **All** schedulers start the detector with
the same merged pilot snapshot at total shots `M*200`, then check
after each **200 additional *total* executed shots**, irrespective
of how many QPUs were sampled or how many scheduler decisions occurred.
When the ceiling is not a checkpoint, any remaining shots are executed
but no off-grid detector evaluation occurs. Early stop at first firing;
otherwise stop at B. Global detector itself never affects allocation
preferences, so one allocation trajectory can be reused for both A and
the four B detector configurations.

A and B use identical schedule prefixes for the same scheduler and B.
Equal *decision counts* are explicitly not an alternative checkpoint rule.

## Design grid, full coverage and compute gate

Budgets B={10000,20000,40000,60000}; three independent repeats per
source seed; 2 mergers; four schedulers. Experiment B has 2 epsilons
and 2 patience settings (4 detectors). Each distributed trial
therefore contributes 4 Experiment-A rows and 16 Experiment-B rows.

Expected FULL exhaustive distributed records:
88 groups * 5 seeds * 247 subsets * 4 B * 3 repeats *
2 mergers * 4 schedulers * (1 A + 4 B) = **52,166,400 rows**.
Plus 8 singleton controls, 1 policy, same budget/repeat/merger/detector
design: **422,400 rows**. Total **52,588,800 rows**.

This scope is far more expensive than RQ1. **Do not launch the full
campaign without** passing unit tests, fixture integration, one-group
real-source smoke, resource benchmark, and confirming deterministic
shard/resume behavior. Partition by algorithm-size group and write
durable per-group outputs; do not rely on one nonresumable multi-day
process. Singletons may be computed as cheap checks independent of
multi-QPU scheduler comparisons.

## Metrics and scientific checks

Primary A outcome: matched signed ideal-TVD difference at exactly B shots,
including tails and target attainment, with workload-group clustered
uncertainty. Secondary B outcomes: mean/median/p95 ideal TVD, actual shots,
TVD-versus-cost Pareto plots, early stopping fraction and stop reasons,
plus fidelity at **predefined** cost reference points. A is the key
allocation-effect test; B captures the full stopping interaction.

Record subset identity, backend order, per-QPU allocations and pilot
weights, stop checkpoint, scheduler/configuration, cumulative shot count,
replay seed, program revision and source provenance. Maintain deterministic
allocation-ledger hashes for audit; optionally save detailed traces on
small runs. Verify exact B in A, minimum pilots, fixed weights, common
checkpoint totals, no ideal leakage and deterministic pairing.

Uncertainty is clustered by algorithm and qubit size (and where
appropriate use distinct circuit identities); repeated replay draws
are not independent circuits. Report subgroup effects by M, merger,
epsilon, patience, budget and algorithm. Treat 2-QPU duplicate mergers
as equivalent in any aggregated inference. No deployment latency,
provider costs or physical-drift conclusions; no false claims that
sampling-variance optimization guarantees ideal-fidelity improvement.

## Publication rule

No GitHub Actions or PR workflows. Local/DGX validation only. Raw
records remain under ignored `outputs/rq2/`; **no auto-push**.
Only publish compact validated results explicitly to `main`
after scientific checks, without modifying archived RQ1 results.


## Reproducibility storage amendment (2026-10-29)

The original v1 note said raw outputs would not be automatically published.
Per the updated user requirement, completed **real-source RQ2 shards** now
must losslessly archive every file in their run output directory, split
the resulting compressed tar stream into <=32 MiB parts, verify SHA-256
checksums and commit/push the archive directly to `main`.
Incomplete results and synthetic fixture tests are not auto-published.
An interrupted Git push does **not** warrant rerunning an already complete
experiment; the raw local output and archive are preserved.
This is a data-storage amendment only: scientific allocation algorithms,
experimental arms, metrics, and frozen comparison rules are unchanged.
The QSimBench++ source snapshot remains separately pinned; its original
backend count archive is not duplicated into every per-run package.
