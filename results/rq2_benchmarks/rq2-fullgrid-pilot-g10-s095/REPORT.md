# RQ2 full-parameter-grid pilot — ae/14, one four-QPU subset

**Date:** 2026-10-29. **Status:** completed structural and publication pilot;
scientific policy comparisons are not inferred from one selected subset.

## Experiment

- QSimBench++ source: `mqt_4_14_cpu`, pinned commit
  `90920baa018f408725bc58b1570199b163b90a06`.
- Campaign/run: `rq2-fullgrid-pilot-g10-s095` /
  `rq2-fullgrid-pilot-g10-s095-g010-s095-096`.
- Workload: `ae/14`, group index 10, subset index `[95,96)`,
  four QPUs, five dataset seeds, three synthetic-replay repeats.
- Shot ceilings: **10,000, 20,000, 40,000, 60,000**.
- Merger: uniform and pilot-frozen consensus.
- Schedulers: static uniform, static pilot, DSS-HA, VAR-HA.
- Experiment A: exact-B measurement allocation comparison.
- Experiment B: epsilon `0.005` and `0.01`, patience `3` and `5`,
  common executed-shot-based convergence checkpoints.
- Expected/observed: **480 trials** × (1 A + 4 B) =
  **2,400 observations**. Completed structural audit.
- The repository [raw archive](../../raw_archive/rq2/rq2-fullgrid-pilot-g10-s095-g010-s095-096/archive_index.json)
  contains `audit.json`, `manifest.json`, and `observations.csv.gz`.
  Original observations CSV.GZ is 50,957 bytes; compressed tar fragment
  is 50,687 bytes, with SHA-256 verification.
- Git publication commit:
  [`b0a4d7a`](https://github.com/GBisi/dstableshots/commit/b0a4d7a285fa28bd11cf3a82b1dc6a13f3612d0a).
- Recorded source-code commit:
  `2a472f7b37c7580ffe2c7f8cc5834eac941dd9bb`.

## Resumability test completed separately

Re-executing the prior three-shard campaign
`rq2-campaign-pilot-g10-4qpu` reported **3 `verified-existing`**,
**0 newly computed**, and no new Git commits, confirming that
already-published raw shards are recognized without replay.

## Remaining campaign gates

No wall-clock or peak-RSS output for this specific **full-grid**
2,400-observation shard has been supplied yet; collect
`runlogs/rq2-fullgrid-pilot.time`. Do not use observations/sec across
different qubit sizes or budgets as a reliable full-campaign
cost predictor. The earlier 14-qubit limited-grid and three-shard
benchmarks are separate measurements.

The plan for all 88 groups and 255 nonempty QPU subsets remains
**1,408 raw shards** (16 chunks per group, chunk-size 16)
and **52,588,800 observations**. Full-run execution is not
yet authorized by this report. Before increasing the execution cap:

1. Verify available DGX storage and project acceptable cumulative
   Git repository size, including historical raw-data backfill.
2. Backfill the completed historical RQ0, RQ1 and RQ1-E source
   output archives, checking each manifest and verifying checksums.
3. Establish a representative larger mixed-subset shard benchmark
   with all budgets and three repeats.
4. Keep auto-publishing serialized; never use PRs or GitHub Actions.

These archives are synthetic iid replay of archived noisy backend
count distributions. They are not chronological real-hardware
measurements; successful structural checks alone do not establish
a fidelity advantage for adaptive schedulers.
