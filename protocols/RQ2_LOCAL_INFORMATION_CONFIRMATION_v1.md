# Prospective RQ2 local-information confirmation protocol — draft v1 (2026-11-06)

**Status: REGISTERED DRAFT ONLY; not executed or confirmatory.** Do not mark this as preregistered confirmation until the new data source, primary settings, split, and fixed analysis code are frozen *before* new experimental outcomes are viewed. Existing RQ0/RQ1/RQ1-E/RQ2 data have already been inspected.

## Core question

**Does local empirical-convergence information provide a practically meaningful improvement over pilot-informed variance and global StableShots, at matched total shot cost and under a common stopping rule?**

The conditional preliminary finding from the completed RQ2 analysis is that `DSS_HA` weakly outperforms round-robin but often underperforms `static_pilot` and `VAR_HA`; this motivates a **fresh independent confirmation**, not reuse of the same replay histograms.

## Hypotheses and minimum value

- **H1 (allocation):** With exactly the same total executed shots, `DSS_HA` reduces mean ideal TVD compared with `VAR_HA`. Primary signed comparison `delta = TVD(DSS_HA,ideal) - TVD(VAR_HA,ideal)` (negative favors local information).
- **Practical improvement threshold (provisional, before fresh-data registration):** require an absolute **0.001** decrease in mean TVD before accepting extra controller complexity. Also report whether a cluster CI excludes zero and controls multiplicity; statistical significance alone is insufficient.
- **H2 (stopping):** With a **common total-shot** global detector, a proposed method should save shots **without excessive paired ideal-fidelity degradation** from its own full-budget trajectory; all policies share the same monitoring and budget settings.
- **Mechanism:** Local TVD stability may measure accumulated sampling noise, not ideal bias, so this study explicitly allows and reports negative findings. A failure of H1 supports a simpler globally stopped, pilot/variance-guided controller.

## Prospective fixed design candidates (to freeze before execution)

- At least one **independent** circuit/noise campaign not selected from the already inspected QSimBench++ records. No external calibration circuits; all 200-shot/device pilots are **target-circuit shots and counted**.
- **Mandatory full-universe scientific grid:** evaluate **all 247 combinations of sizes 2–8** from the eight noisy QPUs, **all available algorithm families, sizes, and source seeds** in the independent fresh campaign. Include eight singleton controls. Bounded/sharded subset runs are engineering checks only, not valid substitutes for full QPU-composition scaling. Group/size stratification is required, not optional.
- Primary budget candidate: **40,000 total shots**; report 10k and 60k only as prespecified secondary if available. Batch: **50 shots** per chosen QPU, one device per allocation decision.
- Fixed merge weights for each job: **uniform primary**; frozen leave-one-out consensus from identical 200-shot pilots secondary. Never use ideal information online.
- Primary fixed-budget A: `static_uniform`, `static_pilot`, `VAR_HA`, and `DSS_HA`; exactly equal total shots for all, equal pilots, same per-device synthetic/randomly realized prefixes under controlled pairing, same exploration and minimum floor constraints where applicable.
- Secondary B: global StableShots on each A trajectory; checkpoints after every **200 further total shots**, not 50 shots per device. Freeze `epsilon=.005`, look-back=3, patience=3 as primary; other thresholds exploratory.
- Baseline: corresponding fixed-at-ceiling A, not fixed-at-adaptive-actual-shots as a deployable budget planner.
- Must clearly tag synthetic replay vs independent new simulation or live measurements. Source dataset, code commit, seeds, reference provenance and complete shot ledger recorded.

## Primary and secondary outcomes

1. **Primary absolute quality:** paired ideal-TVD difference DSS_HA minus VAR_HA at exactly matched 40k total shots; grouped CIs by independent logical workload.
2. **Secondary allocation:** DSS_HA minus static_pilot and static_uniform; p95 signed regression, TVD<=.05 success and family/QPU-subset sensitivity.
3. **Primary fidelity preservation description:** for every policy, `delta_stop = TVD(P_stop,P*) - TVD(P_full(B),P*)`, in absolute TVD units, with signed mean/median/p95 and probability of positive regression; **not** equivalent to absolute fidelity.
4. **Relative preservation:** `delta_stop / TVD(P_full(B),P*)` when denominator >0; report fraction within **1% and 5%** of baseline error **over all trials and among actual early stops**. Baseline-zero cases reported separately.
5. **Shot cost:** total executed shots across all QPUs (including pilots), mean and p95 shots, fraction stopping early, shot-saving versus B. If comparing policy B trajectories across methods, state that costs differ; do not claim equal-budget allocation superiority from B alone.
6. **Subgroups and negative regimes:** subset membership, M, circuit family, output sparsity, worst tails; no winner selection using the ideal reference.

## Confirmatory safeguards and decision gates

- Before obtaining new outcomes, freeze the fresh dataset provenance, independent logical-circuit train/test split, 40k study power/repeats, **complete 247-subset universe**, all circuit families/qubit sizes/seeds, parameters, primary endpoint and threshold 0.001, multiple-comparison procedure and clustered confidence method.
- Treat correlated subsets/replays as repeated measures. Do **not** bootstrap each policy row or overlapping subset as an independent circuit.
- If `DSS_HA` does not clear the material 0.001 ideal-TVD gain (with acceptable tails), recommend `VAR_HA` or `static_pilot` with global StableShots. Do not tune DSS_HA on the confirmatory test data.
- If a fresh independent benchmark is unavailable, label any additional analysis of existing QSimBench++ experiments **exploratory**, even if its interval excludes zero.
- RQ1-E detector runs are historically on `50*M`-shot rounds; keep them archived, and use RQ2's **200-total-shot** clock for new cross-M comparison. This is a forward fix, not a retroactive repair.

## Explicit non-changes

Concern C (noisy source histogram finite-sample uncertainty / ideal empirical-reference limitations) is **out of scope and unchanged**. No latency, monetary cost, calibration circuits, online oracle weights, or physical-drift claims.
