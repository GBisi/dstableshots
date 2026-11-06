# RQ0 v2 — Exhaustive calibration-free merging (247 QPU subsets)

**Registered:** 2026-11-06. **Status:** frozen design for an *exploratory extension*, not yet executed. RQ0 v1 is historical and must not be overwritten. Prior RQ0, RQ1-E and RQ2 results on this same QSimBench++ archive have been inspected; do not call this a new independent confirmation.

## Research question

**RQ0-E:** How does ideal-output fidelity versus the **total number of executed target-circuit shots** scale with the number and identities of the QPUs in a distributed ensemble, across **all** candidate backend subsets, algorithm families and qubit sizes?

No external calibration, ideal reference, or hindsight-known QPU ranking enters any deployable merge policy. Latency and monetary execution costs are excluded.

## Source and full factorial design (mandatory for scientific conclusions)

- QSimBench++ archived `mqt_4_14_cpu` from pinned source commit `90920baa018f408725bc58b1570199b163b90a06`. Verify restored source counts and circuit logical equivalence.
- **All 88** algorithm × qubit-size groups: eight circuit families × every size 4 through 14, **all five source seeds** per group. No source subset chosen on quality.
- **All 247** combinations of 2..8 QPUs selected from the same eight noisy simulated IBM backends (28+56+70+56+28+8+1). Also evaluate all **eight single-QPU controls** at the same total-shot ceilings.
- **Total** shot budgets across the selected QPUs: `[10000,20000,40000,60000,80000,100000]`, as in RQ1-E v1.1. Do not award the ceiling to each QPU separately.
- Allocation regimes: `equal` (as equal as integer shots permit) and `unequal` (precommitted randomized permutation of ratios 1:2:...:M, independent of ideal information); three deterministic independent synthetic replay draws **conditional on the archived noisy counts** per cell.
- Four measurement-only deployable mergers: `uniform` normalized device means; `pool` total shot-proportional pooling; `consensus` leave-one-out TVD softmax with `lambda=5.0`; and `robust_consensus` = 0.5 uniform + 0.5 consensus. RQ0 uses full available measurements for its consensus weights; this is **not** the 200-shot frozen-consensus policy from RQ1/RQ2.
- Reference for offline ideal TVD: the exact noiseless distribution reconstructed from the saved logical circuit, respecting measurement mapping; compatible pooled five × 100k-shot ideal histograms form an explicitly secondary **500k** reference.
- Preserve original algorithm-size validation/test split via SHA-256 seed `20261026`, with all five source seeds and overlapping subsets of each group on the same side. Repeated analysis of this archive remains **exploratory** on both labels.

## Expected full coverage

Distributed scenario cells:
`88 groups × 5 seeds × 247 subsets × 2 allocations × 6 budgets × 3 repeats = 3,912,480`.

Distributed method rows: `3,912,480 × 4 mergers = 15,649,920`.

Individual controls: `88 × 5 × 8 backends × 6 budgets × 3 repeats = 63,360`.

**Expected observations: 15,713,280 rows**, 88 groups, all 247 multi-QPU subsets, all six budgets. The runner must check these numbers and the allowed configuration before publication. Partial smoke/benchmarks must never be reported as scientific full coverage.

## Primary and secondary outcomes

- **Primary:** ideal TVD of the returned merged distribution versus **total shots** for every M=2..8 (not only aggregates of M=2..4).
- **Secondary:** median/p95 ideal TVD, `Pr(TVD<=0.05)`, changes in fidelity from adding a device under a fixed *total* budget, all named-subset differences and spread at each M, circuit family, qubit size and budget, and worst regressions from consensus. Report separate size-1 controls and clearly state that comparing one versus multiple devices does not choose a best QPU from oracle information.
- Report mean ideal TVD and target success by **exact subset**, algorithm, qubit size, and **algorithm × qubit-size × named-subset interaction** (not just M); compress the large interaction table. Overlapping subsets share backend streams and are correlated.
- For RQ0, policies always execute exactly B and do not stop, so paired full-budget fidelity degradation is not a distinct outcome here. For RQ1/RQ2 and future stopping experiments, retain **both** absolute ideal TVD and signed degradation from the paired full-budget ideal-TVD error, including early-stopped-only risk.

## Algebraic checks and limitations

- Equal per-QPU counts imply `uniform == pool` exactly; for M=2, symmetric leave-one-out consensus implies `consensus == uniform == robust_consensus` regardless of `lambda`. Label these as identities, not independent replication.
- For unequal allocation, weights proportional to shots need not improve ideal fidelity relative to uniform weighting.
- Consensus closeness to the other QPUs is **not** evidence of closeness to the ideal. Explicitly report harmful device ensembles, 95th-percentile errors and family-specific patterns.
- Baselines cannot access `P*` for inference, weight tuning, subset selection or deployment. The ideal is evaluation-only.
- Shot streams are synthetic draws conditional on stored 100k noisy measurement histograms with no genuine temporal order. Cross-repeat draws and overlapping subsets are **not** independently generated hardware results. No inference about drift or physical QPU performance is claimed.
- Cluster statistical uncertainty by algorithm-size workload rather than individual subset/repeat records. No universal claims without a fresh independent source campaign.

## Execution and publication

**Preferred implementation:** `scripts/run_all_campaigns.py --stage rq0 --execute --max-new-shards 0` with `--rq0-dataset` pointing to the pinned restored archive. The registered full run is split into **88 audited workload-group shards**, each producing **178,560 policy rows**, with a source archive commit starting `[XX.XX% RQ0v2]` and an aggregate scientific report committed at 100%. See `docs/RUN_ALL_CAMPAIGNS.md`. This does not change the v2 statistical design.


- Use `scripts/run_rq0.py --study v2` and the frozen grid above. The `--study v1` default retains existing historical RQ0 v1 configuration and its separate full-coverage checks.
- Smoke tests can use a fixture or bounded groups, but full scientific results require all groups, seeds, subsets, budgets, and repetitions, plus successful original-circuit checks.
- Raw source results and resulting files must be checksum audited and archived according to the repository's existing publication contract; reports and manifests must reference this v2 protocol, source commit, study version and exact parameter grid.
- New publication under a unique `rq0e-...` run ID; never replace `rq0-v1-full-4w`.

## Decision point

RQ0-E and the completed exhaustive RQ1-E/RQ2 constitute an **exhaustive descriptive scaling program on the pinned QSimBench++ archive**. Future research questions involving subset composition, stopping or allocation must define all 247 subsets across all 88 workload groups as the scientific target universe. Bounded shards are allowed only for computation/validation and cannot support full-universe claims.
