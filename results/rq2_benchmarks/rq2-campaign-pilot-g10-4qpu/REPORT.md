# RQ2 orchestration pilot — three sequential four-QPU shards

**Date:** 2026-10-29. **Status:** structural/operational evidence only; not
an inferential test of comparative scheduler fidelity.

## Workload and design

- Source: QSimBench++ archived `mqt_4_14_cpu` at
  `90920baa018f408725bc58b1570199b163b90a06`;
  conditional synthetic iid replay, not live QPU sampling.
- Pilot campaign: `rq2-campaign-pilot-g10-4qpu`.
- Group 10: `ae/14`. Four-QPU subsets indexed 92, 93, 94
  (interval `[92,95)`); three sequential one-subset shards.
- Per shard: five source seeds, total-shot ceilings 10,000 and 60,000,
  one replay repeat, two frozen merge configurations, four schedulers.
- Each scheduler/merger combination records one fixed-shot Experiment A row
  and four global-stop Experiment B rows (epsilon .005/.01, patience 3/5).
- Expected and observed: **400 rows / shard**, 80 policy/merger trial
  groups / shard; **1,200 rows / three shards**.

## Operational results

| Shard interval | Observations | Trials | Auto-published raw Git commit |
|---|---:|---:|---|
| `[92,93)` | 400 | 80 | [`6ca9d3b`](https://github.com/GBisi/dstableshots/commit/6ca9d3b50c9317e18ced46ef5a4b95bcb79a21ae) |
| `[93,94)` | 400 | 80 | [`7044f78`](https://github.com/GBisi/dstableshots/commit/7044f78bdf42e649f235a3acc56450e02374ea45) |
| `[94,95)` | 400 | 80 | [`b42ae44`](https://github.com/GBisi/dstableshots/commit/b42ae44bd8347d0ffe3ed633910cddff76c274f7) |

`/usr/bin/time -v` from the DGX reports on the **entire three-shard
controller invocation**, including source initialization for each shard,
structural audits, compression and Git pushes:

| Metric | Observation |
|---|---:|
| Elapsed wall | **1:43.02** (103.02 seconds) |
| CPU user | 103.52 seconds |
| CPU system | 67.48 seconds |
| Reported CPU utilization | 165% |
| Maximum RSS | 3,478,028 KiB (~3.32 GiB) |
| Swaps | 0 |
| Exit status | 0 |

Measured average is **34.34 wall seconds per one-subset shard** for
this *restricted two-budget, one-repeat, single-group* pilot, inclusive of
the per-shard startup and publication overhead. Do **not** extrapolate
linearly from 1,200 observations to the 52.6-million-observation full
campaign: replay work depends strongly on qubit count, shot ceilings,
subset cardinality, time spent reconstructing references, and workload
heterogeneity.

## Reproducibility

GitHub `main` contains all three raw archives in
`results/raw_archive/rq2/`, each with `manifest.json`,
`observations.csv.gz`, and `audit.json`; each archive index includes
SHA-256 checksums of all original files and compressed parts.
No raw data were overwritten or discarded by this report.

The three archived raw manifests record the code commit from which
each shard ran. These Git commit IDs differ across shards because the
previous raw archive was pushed before starting the next shard.
The relevant source blobs were unchanged, as verified by the campaign's
code-blob fingerprint at initialization and resumption.

## Next gates

1. Re-run the **exact same campaign command** to establish that the
   controller reports three `verified-existing` skips and zero newly
   simulated/pushed shards (resume test not yet shown).
2. Benchmark a **full-budget, three-repeat** shard at 14 qubits and a
   previously untested QPU subset before increasing batch limits.
3. Backfill historical complete RQ0, RQ1 and RQ1-E raw observation
   folders with `scripts/publish_raw.py`. Report missing data explicitly;
   do not regenerate prior results merely to publish.
4. Verify free disk space and intended Git history growth before any
   `--max-new-shards 0` uncapped invocation.

Keep large-scale experiments serialized while each shard automatically
archives and publishes its full raw output to GitHub `main`.
