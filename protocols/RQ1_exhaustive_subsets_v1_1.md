# RQ1-E v1.1 — final six-ceiling exhaustive subset protocol

**Frozen 2026-10-27, before the full exhaustive campaign.** RQ1-E remains a **post-hoc exploratory** extension of completed RQ1. This document supersedes the budget and parallelism recommendations in [RQ1-E v1](RQ1_exhaustive_subsets_v1.md), while preserving the original RQ1 results and analyses unchanged.

## Scientific design

- **Subset universe:** all 247 unordered subsets of 2–8 of the eight noisy IBM fake backends, plus eight single-QPU controls.
- **Total shot ceilings:** **10,000, 20,000, 40,000, 60,000, 80,000 and 100,000** (six budgets). The ceiling is **shared across the QPUs** in each subset, not granted to each selected device. For 8 QPUs, 100k corresponds to 12,500 reserved shots/QPU; for 2 QPUs, 50,000 each. Single-QPU F executes 100,000 at the largest ceiling.
- **Archive caveat:** QSimBench++ supplies 100k noisy count histogram samples per backend/circuit. The RQ1 runner samples **synthetic iid shot streams with replacement** from those proportions; a 100k-shot replay is **not** a second independent 100k-shot hardware observation and cannot reveal chronological drift.
- **Workloads:** 88 algorithm–qubit-size groups (8 families × sizes 4–14), five source seeds per group, original validation/test split and deterministic random seeds `20261026`.
- **Synthetic repetitions:** 3 independent synthetic stream draws per seed/budget; matched fixed/stopped approaches and overlapping subsets share the same source streams within a replay.
- **Stopping:** F, L, G, H; 50-shot batches/QPU, 200 counted pilot shots/QPU, lookback=3 and patience=3. Threshold epsilon 0.005 primary and 0.01 sensitivity. No unused shot reassignment.
- **Merging:** uniform and frozen consensus computed from the first 200 shots/QPU, no ideal information used online.
- **Outcomes:** ideal TVD only as an **offline paired reference**, signed increase in TVD relative to full-budget fixed F, per-trial relative-degradation tolerance rates at 1% and 5%, actual shots, 95th-percentile degradation, algorithm–size clustered confidence intervals. Stratify by subset size, membership, algorithm and circuit size; report all 960 paired S-to-S-plus-one-QPU links.
- **Parallelism:** 16 workers based on the completed representative DGX benchmark (4/8/12/16 workers; 16 fastest), two-second CPU/RAM monitoring, one numerical-library thread per process. This is an operational choice, not part of the scientific estimand.
- **Completeness:** 88 × 5 seeds × 6 budgets × 3 repeats × 2 epsilons × (247 subsets × 2 merging rules × 4 stopping policies + 8 single backends × 2 single-QPU policies) = **31,553,280 policy rows**.
- **Publication:** full scientific coverage checks, immutable run ID `rq1e-v11-six-ceilings-16w`, safe shared Git publisher, compact results committed to `results/rq1_exhaustive`. Raw gzipped rows stay in `outputs/rq1_exhaustive` and are not pushed.
- **Server precautions:** check `df -h / /raid`, verify ≥25 GiB free in project filesystem, no duplicate experiment, and monitor free disk during the long job. 100k-shot ceiling doubles row count relative to the original three-ceiling plan and increases total computational work by more than the row count alone suggests.

The old 2k ceiling is excluded because the stopping detector cannot operate for five or more QPUs under that small total. This is not an assertion that the exact ideal distribution is physically attainable.
