> **Current status (2026-11-06):** This is the original archival v0.1 proposal, **not the live source of protocol status**. Frozen RQ0 and RQ1, exhaustive RQ1-E, and RQ2 have completed results; RQ1-E and RQ2 remain exploratory. For current conclusions and corrective decisions see [evidence synthesis](docs/EVIDENCE_SYNTHESIS_2026-11-06.md); for a proposed independent confirmation see [RQ2 local-information draft](protocols/RQ2_LOCAL_INFORMATION_CONFIRMATION_v1.md). Historical language below is preserved unchanged for provenance.

# Distributed StableShots — Research protocol (v0.1)

**Registered:** 2026-10-26  
**Status:** proposed; no DSS experiments executed or results claimed.  
**Scope:** fidelity to the ideal circuit output **versus total shot count**. Execution latency, provider queueing, money, pricing, and makespan are explicitly excluded.  
**Source concepts:** StableShots (online cumulative TVD stopping); shot-wise execution (multi-QPU split, merge, calibration); QSimBench++ (cross-backend noisy simulation data).

## 1. Research objective and definitions

For one fixed logical quantum circuit `C`, let `P*` denote its ideal noiseless measured-bitstring distribution. Each eligible QPU `m=1,...,M` yields a generally different stationary noisy distribution `P_m`; after `n_m` measurements, its empirical estimate is `P_hat_m`. For a convex merge, `P_hat_G = sum_m alpha_m P_hat_m`, with `alpha_m >= 0` and `sum alpha_m=1`. **The allocation fraction `n_m/sum_j n_j` and the merge weight `alpha_m` are conceptually distinct.**

**Primary fidelity metric:** `TVD(P_hat_G,P*) = 0.5 sum_x |P_hat_G(x)-P*(x)|`.  
**Primary cost metric:** `N_total = sum_m n_m`, counting ALL shots used by the measured workload across all QPUs (including pilots/warm-ups if used as workload evidence). Calibration shots from separate circuits must additionally be reported as an upfront and amortized cost, not silently excluded.

We aim to characterize the Pareto frontier of fidelity versus total shot cost, including the fraction of trials achieving an ideal-TVD threshold `tau` at budget `B`. No adaptive policy is allowed to observe held-out `P*` when deciding allocation, weights, or stopping. Ideal fidelity is an **offline test metric**, not a convergence guarantee.

**Assumptions for the core study:** same logical circuit and measurement basis across devices; per-device stationary independently sampled outcomes; fixed candidate QPU set for each trial; available batch-count updates. Relaxations belong to later robustness work.

## 2. Questions and falsifiable hypotheses

### RQ0 — Potential for fidelity gains through merging
**Question:** When does merging heterogeneous QPU output distributions improve ideal fidelity beyond the best single QPU?

Measure oracle convex-mixture headroom:
`H(C,S) = min_{m in S} TVD(P_m,P*) - min_{alpha in simplex(S)} TVD(sum_{m in S} alpha_m P_m,P*) >= 0`.
Calculate separately for backend sets `S`, algorithms, sizes, and output support profiles. Report uniform-merge and calibration-derived-merge performance too. Oracle `alpha` is diagnostic only; use an independent evaluation distribution to avoid fitting to the same finite-sample reference. A near-zero headroom would *weaken the rationale for adaptive merging* but not disprove distributed stopping benefits.

### RQ1 — Local, global, or hierarchical stopping?
**Question:** At matched total-shot constraints and fixed merge/allocation policies, which stopping architecture provides the best ideal-TVD versus total-shot trade-off?

H1: Global coordination can save aggregate shots over independent local stopping without a material fidelity penalty in some workload regimes. Assess where this fails. In particular, local stopping shot totals must not inadvertently change the merge policy when weights are intended to be fixed.

### RQ2 — Does local convergence help allocation?
**Question:** Given a common global termination rule and fixed merge weights, does local stability-driven adaptive allocation improve the fidelity–shots frontier over static allocation or variance-based allocation?

H2: Local monitoring provides a useful scheduling signal only under identifiable conditions; it is **not** assumed that slow local stabilization implies high value of further shots. Explicitly benchmark variance reduction as an alternative acquisition heuristic.

## 3. Policies and baselines (core RQ0–RQ2)

- **F-single-each:** fixed total budget on each eligible individual QPU; best hindsight QPU reported separately as oracle.
- **SS-single-each:** original single-QPU StableShots, evaluated on each eligible QPU.
- **F-dist-pool:** fixed-budget shot-wise splitting, merge by raw counts (weights proportional to realized shots).
- **F-dist-weighted:** fixed-budget multi-QPU, predeclared calibrated convex merge weights.
- **DSS-L:** StableShots independently per QPU, final merge after all local stops; evaluate fixed merge weights separately from raw pooling, and record stop imbalance.
- **DSS-G:** globally applied StableShots on merged cumulative estimates, with fixed split and fixed weights.
- **DSS-H:** simultaneous local and global monitoring with fixed allocation and a *predeclared* hierarchical stopping rule; monitoring by itself must not be mistaken for an intervention.
- **DSS-HA:** global termination and local-informed pause/resume or priority-based adaptive allocation, with fixed merge weights.
- **VAR-HA:** same global termination with variance-reduction allocation rather than local-stability priorities (important RQ2 baseline).
- **Oracle-mix:** offline convex weights fit to ideal reference, strictly excluded from deployable comparisons.

**Not part of the initial core:** dynamically learned merge weights, direct fidelity-risk prediction, queue/cost scheduling, and noise drift. These require protocol amendments and distinct analyses.

## 4. Controlled experimental design

### Stage A — RQ0 feasibility
1. Read and verify QSimBench++ restored `runs`, `counts_long`, and reference provenance.
2. Match backends by *logical circuit*, algorithm, size, and seed; verify circuit equivalence where compiler/seed effects may differ.
3. Compute ideal references (prefer exact noiseless statevector probabilities where feasible) and independent estimates of the noisy device distributions.
4. Quantify ideal TVD, oracle headroom, feasible convex-mixture performance, uniform merging, and per-backend heterogeneity.
5. Use fitting/evaluation separation for oracle weights (e.g., statistically independent sampled portions of reference material); report high-shot reference uncertainty.

### Stage B — RQ1 replay
1. Generate *synthetic, independently seeded* outcome streams from estimated `P_m` or clearly labeled conditional permutations of the aggregate counts. Preserve input/held-out independence.
2. Reveal batches sequentially and execute F/SS/DSS-L/DSS-G/DSS-H on comparable workloads and total-budget ceilings.
3. For count pooling, use shot-weighted aggregation; for fixed-weight estimators, merge normalized backend estimates. Do not accidentally conflate these methods.
4. Calibrate `b, look-back, patience, epsilon, minimum shots`, and stopping caps **using validation data only**. The original StableShots configuration is a baseline candidate, not automatically a valid global setting.
5. Evaluate on held-out circuits/backends according to the preregistered split.

### Stage C — RQ2 allocation
1. Reuse the same fixed merge weights and global stop rule for all compared schedulers.
2. Contrast static uniform, static reliability-based, local-stability priorities, and marginal variance-reduction priorities.
3. Track total-shot cost *including* shots on locally paused or reactivated QPUs. A paused backend's existing estimator remains in the fixed-weight merge; do not accidentally drop or renormalize it.
4. Record stop reason and all allocation decisions to reconstruct experiments.

**Design safeguards:** Fixed minimum per-device sampling before nonzero-weight merging; avoid undefined `P_hat_m` for `n_m=0`; treat global comparison windows in shots, not just number of asynchronous events; reset/redefine patience when changing weights (not needed in initial fixed-weight core).

## 5. Data limitations and source integrity

The QSimBench++ `mqt_4_14_cpu` campaign contains **3,960 runs (8 algorithms × 11 sizes × 9 backends × 5 execution seeds), 100,000 shots/run**, of which eight backends are noisy simulated IBM fake backends and one is an ideal Aer simulator. The stored results are **aggregate counts, not ordered shot outcomes** (`--no-store-shot-outcomes`). Thus online DSS experiments derived from this dataset are **synthetic stream replay**, not historical replay, physical QPU experiments, or evidence for actual temporal drift. Seed variation can also change transpilation, and cross-device logical equivalence must be checked. Pin the archived snapshot rather than moving `main`.

The underlying high-shot aggregate counts are finite samples: generated replay streams are conditional on estimated `P_m`, not perfect independent observations of true backend distributions. Separate fitting and evaluation evidence when estimating performance; identify all conditioning explicitly.

## 6. Metrics, statistics, and reporting

**Primary:** ideal TVD; total shots across all QPUs; target success `Pr[TVD <= tau]` at given total budget `B`. Suggested validation targets: `tau in {0.01, 0.05, 0.10}`; specify one primary target (initial candidate `0.05`) and budget grid **before testing**. Compare achieved frontier, not a single favorable operating point.

**Secondary:** average/median TVD, 90th/95th-percentile TVD, cap and stop rates, time-to-stop **in shots only**, shots per QPU, local/global convergence status, premature-stop frequency, backend disagreement, `H(C,S)`, calibration overhead, and distribution shift between reference and replay.

**Analysis:** paired workload-policy comparisons at equal total budget; uncertainty via clustered/bootstrap intervals with *logical circuit* as unit of generalization (not each synthetic replay as an independent circuit); performance stratified by algorithm, size, output sparsity, backend diversity, and QPU subset. Report frontier plots `TVD vs total shots` and `success rate vs total shots`, plus negative and adverse regimes. Use structured backend/circuit holdout where viable. Avoid optimizing hyperparameters on held-out data.

**Interpretation:** Stability of `P_hat_G` is *not proof of ideal fidelity*. Merging fixed backend biases can converge to a stable, inaccurate mixture. Local and global stability can disagree due to cancellation. RQ2 policies are not permitted to use the unknown ideal distribution to select QPUs.

## 7. Deliverables and reproducibility conventions

Planned artifacts (not yet created):
- `src/` deterministic replay, aggregation, stopping, allocation interfaces.
- `tests/` correctness and invariance tests (TVD, pooling vs fixed weights, shot accounting, deterministic replay).
- `configs/` frozen validation/test grids and seeded policies.
- `results/` machine-readable summaries, run manifests, and provenance hashes.
- `reports/` dated RQ0, RQ1, RQ2 analyses (including negative results).
- `docs/protocol_amendments/` dated changes, explaining deviations before test evaluation.

Every experiment record should include dataset commit/snapshot, logical circuit ID, backend set, method and parameters, merge weights, seeds, batch sizes, cap, cumulative shot ledger, final distribution, fidelity reference provenance, stopping reason, code revision, and calibration cost assumptions.

## 8. Sequence and decision gates

**Gate 0 (RQ0):** Is there measurable oracle convex-mixture headroom and under which circuit/backend conditions? If little headroom, do not infer that dynamic merging should help; still test stopping.

**Gate 1 (RQ1):** Does global or hierarchical stopping produce a better fidelity–shots frontier than local independent stopping or fixed shot-wise distribution? Characterize counterexamples.

**Gate 2 (RQ2):** Does local-driven adaptive allocation outperform static and variance-guided allocation at matched ideal-fidelity thresholds and total-shot budgets? If not, retain simpler global control.

## 9. Protocol amendments and status

v0.1 registers the program and definitions. **No implementations, experimental datasets, analyses, or positive results are claimed here.** Before running held-out tests, freeze specific budgets, backend-subset selection, repeat counts, split rules, and parameters in a dated amendment.
