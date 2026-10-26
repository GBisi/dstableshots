# RQ1 v1 — Stopping architectures at fixed total-shot ceilings

**Registered:** 2026-10-26. **Execution status:** implementation complete; source-campaign RQ1 results not yet executed. This document supersedes the provisional RQ1 details in RESEARCH_PROTOCOL.md and leaves RQ2 untested.

## Research question

At a common prespecified total-shot ceiling and a fixed non-oracle merging rule, how do independent local stopping (DSS-L), global stopping (DSS-G), and hierarchical local/global stopping (DSS-H) compare in **ideal bitstring fidelity versus total executed shots**? Wall-clock runtime, CPU load, RAM, latency, provider charges and queueing are **not research objectives**. Host CPU/RAM are captured only to plan shared-machine compute parallelism.

H1: Global/hierarchical coordination sometimes saves shots with limited ideal-fidelity degradation relative to local independent stopping, but no uniformly best architecture is assumed. In particular, cumulative empirical-distribution stability does *not* certify ideal fidelity.

## Source, test split and design

Use the restored, archived QSimBench++ \`mqt_4_14_cpu\` campaign pinned to \`90920baa018f408725bc58b1570199b163b90a06\`: eight algorithms, sizes 4–14, five seeds 0–4, eight noisy IBM fake-backend simulations and exact ideal references reconstructed from saved original circuits. Use the same verified \`rq0_data.references_and_counts\` interface and the same split: validation if \`SHA256(20261026|algorithm|size) % 5 == 0\`, else held-out test.

**No original temporal shot order is available.** For each algorithm/size/seed/backend, total-shot ceiling and synthetic-repeat index, generate an independent, reproducibly seeded iid stream from that backend's *recorded* 100k-shot empirical distribution. All compared stopping policies and QPU subsets receive the **same per-device stream prefixes** within their trial. This is simulated, conditional replay, *not* new hardware measurement or chronological reconstruction, and differs from RQ0's finite-count hypergeometric resampling.

To keep the stopping study computationally tractable while covering all eight noisy models, select **four 2-QPU, four 3-QPU and four 4-QPU subsets** per algorithm/size (12 total), using the smallest stable SHA-256 subset hashes computed solely from algorithm, size and device names—**never from observed quality or ideal outputs**. Hold subsets constant across its five seeds. All eight individual devices are evaluated as single-QPU baselines. Repeats = **3**. Maximum total-shot ceilings = **2,000 / 10,000 / 40,000**. No changes to split, subset selection or settings after inspecting held-out test outcomes without a protocol amendment.

## Detector from original StableShots

The original \`GBisi/portfolio-sb/src/portfolio_stableshots/stable.py\` uses cumulative empirical distributions, batch size 50, look-back 3 **batch snapshots**, stability/patience 3 and epsilon 0.005. Apply exactly this detector shape in RQ1:

After every eligible round, calculate \`d_t = TVD(P_hat_t, P_hat_{t-3})\` and count **three consecutive** checks at or below epsilon; reset streak on a failure. The first possible stop is at the sixth eligible check-round. \`epsilon=0.005\` is the **primary operating point**, and \`epsilon=0.01\` is a separately labeled **preregistered sensitivity point**. Both are applied to global and local detectors for clear architectural comparisons. Any epsilon-dependent shot saving could be a mathematical consequence of comparing increasingly similar cumulative histograms; report it, do not interpret it as verified closeness to the ideal result.

## Fixed schedule and merging

Use deterministic device-name-ordered, round-robin **50 shots per QPU per round**, with final partial slots as needed to implement a ceiling exactly. Each QPU has a fixed maximum reservation \`floor(B/M)\`, with the remainder distributed to the first devices. **Reserved but unused local slots are skipped, not reassigned**. Pausing a QPU never removes its accumulated estimator from the merge and never silently renormalizes its fixed positive weight.

Every distributed method requires **200 initial target-circuit pilot shots per device**, counted in the total shot budget, before any detector is eligible. The two merge variants are fixed **within each trial**:

1. **Uniform**: \`alpha_m = 1/M\` for all shots (primary).
2. **Frozen consensus**: at the 200-shot-per-QPU pilot point compute leave-one-out TVD softmax weights using the RQ0 preregistered \`lambda=5\`, then **freeze weights** for the rest of that trial (secondary). Do not compute weights using ideal probabilities or an additional calibration circuit. This is deliberately different from RQ0 consensus, which recomputed weights using the final measurements.

Both merge variants are evaluated under exactly the same generated streams and stopping rules. Shot-proportional pooling is not primary because stopping-dependent \`n_m/N\` would endogenously change the merger as QPUs stop, confounding architecture with weights.

## Policies

- **F**: Fixed distributed allocation, no adaptive stopping, full B-shot reservation.
- **L / DSS-L**: Each QPU independently checks its local cumulative distribution, permanently stops if stable; no global early termination. Continue remaining reserved device slots until all stable or their own reserved caps are reached. Count only **executed** shots. Convergence checks never resume paused QPUs.
- **G / DSS-G**: All devices execute fixed reserved slots until global merged cumulative distribution reaches stability or the B-shot cap is exhausted. Local signals are not used.
- **H / DSS-H**: Monitor local and global cumulative distributions simultaneously. On local stability, pause that QPU indefinitely, retaining its estimator and fixed weight. **Terminate when (i) global stability passes, OR (ii) all QPUs are locally stable, OR (iii) the reserved schedule is exhausted**. Paused slots are skipped, never reassigned.
- **F-single**: Fixed B shots on each individual selected QPU, evaluated separately as a single-QPU reference.
- **SS-single**: Original single-QPU StableShots detector at the same B ceiling, 50-shot batches, 3-batch lookback, 3 stable checks and epsilon. Evaluate each noisy QPU; no ideal-guided best-QPU selection.

The primary comparison is a **Pareto analysis of ideal TVD versus actual total executed shots**, under common *ceilings* B. Fixed-at-ceiling F and adaptive L/G/H do **not** execute identical shot totals; do not claim they are a matched-actual-cost design.

## Metrics, uncertainty and reports

Per trial: ideal TVD at stopping, actual total executed shots, TVD<=0.05 indicator, stop reason, shots per QPU and local-stop count. Analyze mean and median shots, mean/median/p95 ideal TVD, success fraction and fraction of trials executing fewer than their ceilings. Report both epsilon settings, both merging variants and subset size 2/3/4, separately from individual-QPU baselines.

Report **paired** cost and fidelity differences (L-G, H-G, H-L, L-F, G-F, H-F, SS-single-F-single) on shared streams. Cluster bootstrap 95% intervals by **algorithm-size**, not by artificially multiplied subset/seed/replay observations. Stratify by algorithm and qubit size to identify harmful or premature stops. Report RQ0's lesson that consensus can worsen upper-tail fidelity. No oracle weight selection and no independent fidelity information may enter a policy.

## Infrastructure measurement, not a quantum resource metric

Use reproducible per-group multiprocessing with \`--workers 1|4|8\`, bounded concurrent tasks, deterministic group-ordered output and two-second CPU/RAM sampling. Publish whole-job average/peak sampled RSS, average/peak CPU core-equivalents, host CPU usage and available RAM, worker peak RSS/CPU seconds, and wall-clock duration as **engineering measurements**. Host measurements include other users; RSS sums may double-count shared pages; sampled peaks can miss transients.

A separate **partial, unpublished worker-count benchmark** runs identical fixed workloads at 1, 4 and 8 workers, verifies the SHA-256 of decompressed scientific result rows is identical across configurations, and compares CPU/RAM and wall times. The full experiment starts with four workers on the shared host; further scaling is optional only after reviewing pressure on other tenants.

## Publication and reproducibility

All 88 groups × 5 seeds, twelve algorithm-size-selected subsets, three ceilings, three repeats, two epsilons, two merging policies and four distributed methods, plus both single-QPU baselines, must be present before publication. Expected output: **887,040 per-policy observation rows**. Smoke/partial runs and bypassed circuit verification **cannot** use \`--publish\`. Raw observations remain under ignored \`outputs/rq1/<run-id>/\`. Compact reports, metadata, plots, and CPU/RAM time series are committed and pushed under \`results/rq1/<run-id>/\` using existing Git credentials.

Do not interpret CPU/RAM as a scientific RQ1 outcome, or reuse the held-out test groups to adjust detector thresholds. RQ2 is a separate experiment studying redistribution/allocation and is not implicitly performed here.
