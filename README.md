# Distributed StableShots (DSS)

Research into **ideal output-distribution fidelity versus total executed shots** for heterogeneous noisy quantum backends. Latency, queues, financial cost and provider pricing are out of scope.

## RQ0: completed and published

The calibration-free aggregation study evaluated uniform merging, count pooling, TVD consensus and robust consensus on QSimBench++'s eight noisy fake backends.

- [Frozen RQ0 protocol](protocols/RQ0_v1.md)
- [RQ0 execution guide](docs/RQ0_EXECUTION.md)
- [Completed RQ0 held-out results and CPU/RAM profile](results/rq0/rq0-v1-full-4w/REPORT.md)
- [RQ0 paired policy comparisons](results/rq0/rq0-v1-full-4w/paired_effects.csv)

## RQ1: completed; exploratory follow-up in development

RQ1 compares **F (fixed shots)**, **L (independent local stopping)**, **G (global stopping)**, **H (hierarchical stopping)**, and fixed/StableShots single-QPU controls. Main merging rule is uniform; secondary is 200-shot-pilot **frozen** consensus. CPU and RAM are monitored for shared-DGX capacity planning, **not** as scientific performance objectives.

- [Frozen RQ1 experimental protocol](protocols/RQ1_v1.md)
- [RQ1 installation, smoke tests, full run and GitHub push](docs/RQ1_EXECUTION.md)
- [RQ1 runner](scripts/run_rq1.py), [stopping core](src/dstableshots/rq1_core.py), [analysis](src/dstableshots/rq1_report.py)
- [1/4/8 worker CPU/RAM benchmark script](scripts/benchmark_rq1_workers.py)

**Status 2026-10-28:** The frozen original RQ1 study is complete (887,040 recorded policy observations). See [full results](results/rq1/rq1-v1-full-4w_new/REPORT.md) and [post-hoc relative fidelity study](results/rq1_relative_degradation/rq1-v1-full-4w-new-relative-v1c/REPORT.md). Synthetic iid replay, not live-QPU data; further replication required for confirmatory claims.

The primary data source is [QSimBench++](https://github.com/GBisi/qsimbenchplusplus), the immutable \`mqt_4_14_cpu\` archive pinned to commit \`90920baa018f408725bc58b1570199b163b90a06\`. Its aggregate counts have no real shot order; RQ1 is synthetic conditional replay.

## RQ1-E: exploratory exhaustive backend-subset sensitivity

A post-hoc extension of RQ1 enumerates **all 247 combinations of 2–8 noisy backends**, plus eight individual QPU controls, at common total-shot ceilings. It studies subset-size effects, the identity of selected QPUs, and all **960 matched nested S-to-S+QPU** comparisons, while preserving the original stopping and merging policies. Signed fidelity degradation is measured **relative to matched fixed-shot ideal TVD**, with 1%/5% tolerance rates. Ideal distributions are not used by deployable policies.

- [Exhaustive protocol](protocols/RQ1_exhaustive_subsets_v1.md)
- [DGX execution and CPU/RAM runbook](docs/RQ1_EXHAUSTIVE_EXECUTION.md)
- [Streaming size/membership analysis](src/dstableshots/rq1_exhaustive_report.py)
- [Exhaustive subset fixture tests](tests/test_rq1_exhaustive.py)

**Status 2026-10-28:** The exhaustive six-ceiling RQ1-E simulation is complete (31,553,280 recorded policy observations, 247 multi-QPU subsets). See [completed exploratory results](results/rq1_exhaustive/rq1e-v11-six-ceilings-16w/REPORT.md). This extension is post-hoc and not an independent confirmation of the original hypothesis. The shot-budget grid is being reviewed: [RQ1-E parameter options](docs/RQ1E_PARAMETER_DECISION.md). The safe Git publishing helper now handles one non-fast-forward retry, and an [exhaustive 4/8/12/16-worker benchmark](scripts/benchmark_rq1_exhaustive_workers.py) is available. Full evaluation requires 15,776,640 policy rows, four initial workers and disk-space checks. The completed RQ1 results remain immutable and must not be misrepresented as exhaustive.

## RQ1 mechanism follow-up (new, not executed)\n\nThe [RQ1 follow-up protocol](protocols/RQ1_followup_v1.md) isolates hierarchical monitoring from local suspension, tests patience five alongside patience three, and adds an offline fixed-at-actual-cost comparator. These are new controls; existing frozen RQ1/RQ1-E results and definitions remain unchanged.\n\n## Next: RQ2

Local-convergence-informed **shot reallocation** remains a separate future study under the [original research agenda](RESEARCH_PROTOCOL.md). RQ1 intentionally skips unused local shot reservations rather than reallocating them.

Large raw observations are ignored under \`outputs/\`. Only completed, fully validated scientific runs may automatically commit and push compact results under \`results/\`. Protocol changes after viewing held-out outcomes require amendments.
