# Distributed StableShots (DSS)

Research into **ideal output-distribution fidelity versus total executed shots** for heterogeneous noisy quantum backends. Latency, queues, financial cost and provider pricing are out of scope.

## RQ0: completed and published

The calibration-free aggregation study evaluated uniform merging, count pooling, TVD consensus and robust consensus on QSimBench++'s eight noisy fake backends.

- [Frozen RQ0 protocol](protocols/RQ0_v1.md)
- [RQ0 execution guide](docs/RQ0_EXECUTION.md)
- [Completed RQ0 held-out results and CPU/RAM profile](results/rq0/rq0-v1-full-4w/REPORT.md)
- [RQ0 paired policy comparisons](results/rq0/rq0-v1-full-4w/paired_effects.csv)

## RQ1: registered, code available; full results not yet executed

RQ1 compares **F (fixed shots)**, **L (independent local stopping)**, **G (global stopping)**, **H (hierarchical stopping)**, and fixed/StableShots single-QPU controls. Main merging rule is uniform; secondary is 200-shot-pilot **frozen** consensus. CPU and RAM are monitored for shared-DGX capacity planning, **not** as scientific performance objectives.

- [Frozen RQ1 experimental protocol](protocols/RQ1_v1.md)
- [RQ1 installation, smoke tests, full run and GitHub push](docs/RQ1_EXECUTION.md)
- [RQ1 runner](scripts/run_rq1.py), [stopping core](src/dstableshots/rq1_core.py), [analysis](src/dstableshots/rq1_report.py)
- [1/4/8 worker CPU/RAM benchmark script](scripts/benchmark_rq1_workers.py)

**Status 2026-10-26:** RQ1 synthetic fixture and serial/parallel consistency have been tested in the development environment. Source-dataset RQ1 integration and full DGX RQ1 execution must be run on the user's DGX before any experimental conclusion is asserted.

The primary data source is [QSimBench++](https://github.com/GBisi/qsimbenchplusplus), the immutable \`mqt_4_14_cpu\` archive pinned to commit \`90920baa018f408725bc58b1570199b163b90a06\`. Its aggregate counts have no real shot order; RQ1 is synthetic conditional replay.

## Next: RQ2

Local-convergence-informed **shot reallocation** remains a separate future study under the [original research agenda](RESEARCH_PROTOCOL.md). RQ1 intentionally skips unused local shot reservations rather than reallocating them.

Large raw observations are ignored under \`outputs/\`. Only completed, fully validated scientific runs may automatically commit and push compact results under \`results/\`. Protocol changes after viewing held-out outcomes require amendments.
