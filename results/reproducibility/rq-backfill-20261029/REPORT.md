# Reproducibility backfill and RQ2 campaign capacity gate

**Date:** 2026-10-29. **Status:** historical raw data published; RQ2 scaling still gated.

## Historical raw-data archival — completed on main

All three complete historical QSimBench++ replay output folders were
losslessly archived by `scripts/publish_raw.py`, with per-file
SHA-256 checksums and compressed chunks of at most 32 MiB.
GitHub `main` has been checked for the three archive indexes and
the declared manifests, original-file lists, and fragment sizes.
**Independent full-file verification/restoration on the DGX should still
be run**; index existence alone is not byte-level validation.

| Research question | Run ID | Source observations | Compressed archive bytes | Parts | Raw archive commit |
|---|---|---:|---:|---:|---|
| RQ0 | `rq0-v1-full-4w` | 4,910,400 | 106,484,265 | 4 | [`8c78ed9`](https://github.com/GBisi/dstableshots/commit/8c78ed965d35b527b2b82aae4ad75b038d711835) |
| RQ1 | `rq1-v1-full-4w_new` | 887,040 | 8,202,983 | 1 | [`efca86f`](https://github.com/GBisi/dstableshots/commit/efca86fd23875f7966bfa00949ba612bfd1fa17d) |
| RQ1-E | `rq1e-v11-six-ceilings-16w` | 31,553,280 | 350,797,362 | 11 | [`fd2d635`](https://github.com/GBisi/dstableshots/commit/fd2d63586123eb00355973ef615a1bd1306dcc24) |
| **Total** | | **37,350,720** | **465,484,610** | **16** | |

Losslessly published source folders each contain `manifest.json`,
`observations.csv.gz`, and `reference_diagnostics.json`.
Recorded original compressed observation sizes are 106,480,378 bytes
(RQ0), 8,358,641 bytes (RQ1), and 353,098,987 bytes (RQ1-E).
Source raw files remain on DGX and are **not** replaced or deleted
by the publication process.

Archives:
- [RQ0](../../raw_archive/rq0/rq0-v1-full-4w/archive_index.json)
- [RQ1](../../raw_archive/rq1/rq1-v1-full-4w_new/archive_index.json)
- [RQ1-E](../../raw_archive/rq1e/rq1e-v11-six-ceilings-16w/archive_index.json)

## RQ2 full-grid pilot and resource utilization

The existing RQ2 pilot `rq2-fullgrid-pilot-g10-s095-g010-s095-096`
completed and audited **2,400 observations**, or 480 trial groups.
It evaluated all four prescribed budgets, all three repeats, both
mergers, all four schedulers, and four detector configurations,
on a single four-QPU subset from the 14-qubit `ae` workload.

DGX `runlogs/rq2-fullgrid-pilot.time`, as supplied in the console,
measured for the one-shard controller invocation (including archive
publication):

| Metric | Observed |
|---|---:|
| Wall | **73.21 s** |
| User CPU | 77.95 s |
| System CPU | 19.82 s |
| Reported CPU utilization | 133% |
| Peak RSS | 3,467,152 KiB (about **3.31 GiB**) |
| Major page faults | 6 |
| Swaps | 0 |
| Exit status | 0 |

The DGX `df -h /raid` output reports total size **14 TB**,
**9.3 TB** used, **4.0 TB** available, **71%** utilization.
The three historical raw working directories occupy approximately
102 MiB (RQ0), 8 MiB (RQ1), and 337 MiB (RQ1-E) locally.
The RQ1 follow-up raw output archive was published and checksum-verified
separately before this backfill.

## Remaining gates before 1,408-shard campaign

1. Run `scripts/publish_raw.py --verify` on all three historical
   archives on DGX (particularly the 11-part RQ1-E archive).
2. Benchmark one **complete 16-subset, full-budget, three-repeat** shard
   at 14 qubits (e.g. indices `[96,112)` of group 10).
   This measures shard-size and repeated source loading behavior;
   do not infer whole-campaign runtime from one selected subset.
3. Inspect wall time, peak RSS, compressed Git-archive size, and
   structural coverage. The full planned design remains **1,408 shards
   and 52,588,800 observations**.
4. If benchmark gates pass, run small explicitly bounded sequential
   batches, using one publisher at a time and observing any Git repository
   growth constraints. No `--max-new-shards 0` uncapped run is recommended
   until those measurements have been reviewed.

The raw archive records are scientific replay results conditioned on
archived QSimBench++ counts. They are **not** real chronological
hardware measurements and publication does not imply confirmatory
fidelity claims.
