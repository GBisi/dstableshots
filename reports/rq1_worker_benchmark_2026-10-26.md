# RQ1 infrastructure preflight — worker scaling (2026-10-26)

**Scope:** Engineering-only benchmark of the RQ1 synthetic replay runner on the shared DGX, transcribed from user-supplied terminal output. This is **not** a full RQ1 scientific result and is not evidence of any stopping-policy fidelity gain.

## Source data and conditions

- Host: dgx-a100-2; experiment folder: /raid/g.bisicchia/dstableshots.
- Dataset: restored QSimBench++ `mqt_4_14_cpu`.
- Source integration smoke: first **14** algorithm-size groups (`ae/4`–`ae/14`, `bv/4`–`bv/6`), 4 workers, 4,480 policy rows: completed.
- Scaling benchmark: first **12** groups (`ae/4`–`ae/14`, `bv/4`), `--subsets-per-size 2 --repeats 1 --budgets 2000,10000 --epsilons 0.005`. The 1, 4, and 8 worker conditions ran **sequentially**, each producing 7,680 policy rows.
- Scientific result SHA-256 (decompressed observations) identical in all three runs: `4139bbef70661c8805f965a0f1ca1eaef1e8f9dd2048916729ce7fb7d59a8688`.
- Sampling interval: default two seconds. Peak CPU/RSS can be missed or distorted by transient startup; process RSS may double-count shared pages. Host utilization includes other users.

## Observed comparison

| Workers | Duration (s) | Mean job CPU (cores) | Peak sampled job CPU (cores) | Mean RSS (MiB) | Peak RSS (MiB) | Min host available RAM (GiB) | Mean host CPU (%) | Peak host CPU (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 45.841 | 1.7545 | 14.314 | 2559.6098 | 3361.086 | 904.641 | 1.0474 | 2.7 |
| 4 | 24.257 | 3.2805 | 12.803 | 1565.4411 | 2667.586 | 905.653 | 1.9545 | 6.1 |
| 8 | 28.540 | 2.1295 | 7.656 | 1645.5248 | 2561.984 | 906.195 | 1.8462 | 4.1 |

The four-worker condition is **1.89x faster** than one worker (45.841/24.257), while eight workers are **17.7% slower** than four (28.540/24.257 - 1). These are observed end-to-end wall-clock differences, not statistical estimates of general full-campaign speedup.

## Operational decision

Use **4 workers** for full RQ1 v1 execution, with two-second CPU/RAM telemetry enabled, nice priority 10 and single-threaded BLAS/OpenMP environment variables. The benchmark is limited to 12 groups, so the full 88-group workload may scale differently. Sufficient host RAM was available in all three test conditions; no evidence of host-wide CPU saturation was seen. Retain `resource_summary.json` and `resource_timeseries.csv` from the full published RQ1 run for later capacity planning.

This report does not change the preregistered RQ1 detector, fidelity objectives, budgets, data split, or stop-policy definitions.

Machine-readable source transcription: [rq1_worker_benchmark_2026-10-26.csv](rq1_worker_benchmark_2026-10-26.csv).
