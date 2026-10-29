# RQ2 resource benchmark — ae/4, seven/eight QPUs

**Date:** 2026-10-29. **Status:** source-data smoke / capacity check;
not a representative full-grid throughput benchmark or scientific result.

## Completed workload

- Code and output are committed to `main`.
- Run ID: `rq2-benchmark-ae4-7to8`; QSimBench++ archived source
  commit: `90920baa018f408725bc58b1570199b163b90a06`.
- Algorithm/size: `ae/4` (group index 0), five source seeds.
- Subset offsets: `[246,255)` (eight 7-QPU subsets and one 8-QPU subset).
- Budget: 10,000 total shots; one replay repeat; two fixed mergers.
- Scheduler policies: static uniform, static pilot-informed, DSS-HA,
  VAR-HA. Experiment A uses fixed 10,000 shots; B uses epsilon .005,
  patience 3 and 5, global checks at common total-shot intervals.
- **Expected and observed: 1,080 observation rows** =
  nine subsets × five source seeds × two mergers × four policies ×
  (one fixed-shot + two global-stopped settings).
- Experiment exited normally with `/usr/bin/time -v` exit status **0**.
- Raw output and manifest are archived and pushed directly to `main`:
  [raw archive](../../raw_archive/rq2/rq2-benchmark-ae4-7to8/archive_index.json).
  The lossless raw archive contains two original files, one 64,135-byte
  compressed Git fragment, and SHA-256 checksums.

## Observed host-resource profile

| Metric | Observation |
|---|---:|
| Wall time (includes source loading and Git archive publication) | **10.73 s** |
| User CPU | 15.11 s |
| System CPU | 17.87 s |
| Reported CPU utilization | 307% |
| Maximum RSS | 2,249,532 KiB (about **2.15 GiB**) |
| Major page faults | 2 |
| Swap operations | 0 |
| Process exit status | 0 |

These numbers are transcribed from the DGX `runlogs/rq2-benchmark-7to8.time`
and terminal output. This `time` file lives outside the archived
experiment output directory; the published raw archive **does not**
contain the timing log.

## Interpretation and next gate

The large-subset, small-circuit, low-ceiling smoke succeeded; it does
not justify extrapolating a total wall clock for the full 52,588,800
observation RQ2 campaign. The 14-qubit state space is 1<<14 outcomes,
which differs greatly from the four-qubit 1<<4 case, and the maximum
ceiling is 60,000 versus 10,000 shots here.

Before full execution, benchmark a 14-qubit algorithm-size group at
B=60,000, both epsilon/patience conditions, and all four allocation
schedulers, with a bounded 7/8-QPU subset shard. Verify shot accounting
in Experiment A, common shot-clock checkpoints in Experiment B, recorded
weights and SHA-256 output. Then benchmark medium/low-cardinality
subsets and storage, confirm sequential shard automation and backfill
completed historical RQ0/RQ1/RQ1-E raw datasets.

Do not run the 88-group exhaustive campaign or launch simultaneous
auto-publishing jobs until these gates pass. Every real-source shard
automatically pushes a verifiable compressed archive to `main`, and
multiple concurrent Git publishers could contend for the same branch.
