# RQ1-E parameter decision note — discussion, not a frozen protocol

**2026-10-27. Status: under discussion, NO FULL RUN APPROVED.**

The existing [exploratory RQ1-E protocol](../protocols/RQ1_exhaustive_subsets_v1.md) inherited total ceilings [2000,10000,40000] from RQ1. Those values are **not yet scientifically settled** for an exhaustive 2–8 QPU comparison. They must be revisited before launching a full study or changing the runner's publication guards. Existing RQ1 and RQ0 experimental records remain immutable.

## Problem with the 2,000-shot ceiling

RQ1 applies 50 shots per QPU per round, 200 **counted** pilot shots/QPU, lookback 3 eligible distribution snapshots, and 3 consecutive stable confirmations. The earliest local or global detector firing occurs at **450 shots per QPU** (200 pilot + five further 50-shot rounds). Therefore earliest possible total shot consumption is approximately **450m** for m QPUs:

| QPUs | Earliest first stopping opportunity | 2k total: shots/QPU | 10k total: shots/QPU |
|---:|---:|---:|---:|
| 2 | 900 | 1,000 | 5,000 |
| 3 | 1,350 | 667 | 3,333 |
| 4 | 1,800 | 500 | 2,500 |
| 5 | 2,250 | 400 | 2,000 |
| 6 | 2,700 | 333 | 1,667 |
| 7 | 3,150 | 286 | 1,429 |
| 8 | 3,600 | 250 | 1,250 |

So with B=2000, groups of **m≥5 cannot stop**. Even m=4 has a very narrow detection window. Such outcomes mainly describe the detector mechanics rather than differences in QPU quality or stopping effectiveness.

## Suggested ceiling decisions

1. **Recommended primary grid: B ∈ {10,000, 20,000, 40,000}** total executed shots. Two points match the completed RQ1; m=8 gets 1,250, 2,500 and 5,000 slots/device. Clean doubling at higher budgets, but 10k→20k→40k is only a 4x range.
2. **Alternative wider grid: B ∈ {8,000, 20,000, 40,000}**. m=8 gets 1,000, 2,500, 5,000 shots/device; at 8k pilot consumes 20% of the budget for m=8. The 10k comparison with RQ1 is lost.
3. **Costlier extension: add B=80,000 as a fourth ceiling** after pilot throughput and capacity check. This increases the fixed-shot error-reduction dynamic range and post-convergence opportunities but adds 33% more policy rows and potentially much more than 33% run time. Each m=2 device would receive up to 40k simulated shots, under the recorded 100k histogram size.

The present unmodified runner only allows [2000,10000,40000] for automatic publication. **Do not launch a full run with the revised grids until the agreed protocol and publication guard are updated together.**

## Other scientific parameters worth freezing together

- **Subset sizes:** every 2–8 QPU combination (247), plus single-QPU controls. Do not select subsets based on oracle/noiseless fidelity.
- **Budget normalization:** main evaluation at **fixed total B** (scientific objective: shots). An optional distinct design at **fixed per-QPU b**, where total shot budget grows as \`m*b\`, can isolate per-device sampling depth and reveal whether adding devices improves fidelity when it costs extra shots. These two comparisons must not be pooled.
- **Batch/check interval:** retain RQ1's 50 shots **per QPU** for direct comparability. This makes one global check cost \`50m\` total shots, which increases with subset size. Report this structural confound and consider a small sensitivity with a fixed **total** shots/check rather than changing the primary detector.
- **Pilot size:** retain 200 shots/QPU in primary study, always charged to total shots; the pilot fraction \`200m/B\` varies with m. Smaller/larger pilot sensitivity (e.g. 100 and 400) would require separate experiments and avoid uncontrolled tuning on held-out results.
- **Lookback and patience:** retain both at 3 to isolate subset effects. Changing them also moves the first possible stop.
- **Epsilon:** 0.005 primary, 0.01 sensitivity (known from RQ1 to increase degradation). These are **distribution stability** thresholds, not ideal-reference thresholds.
- **Merging:** uniform primary, 200-shot-pilot frozen consensus secondary. Weights never use oracle information, and pausing never reallocates reserved shots.
- **Repeats:** 3 original independent, reproducibly seeded iid replay draws. Increase only if validation shows sampling variance dominates subset effects; increments multiply row count.
- **Metrics:** full-budget fixed F ideal TVD by m and named subset; signed stopping-minus-fixed ideal TVD; relative 1% and 5% tolerances (all trials and early stops only); cost savings; 95th-percentile degradation; algorithm/size clustered bootstrap intervals. All post-hoc/exploratory.
- **Nested comparisons:** all 960 matched S→S+q links under a **fixed total** ceiling. These comparisons include changed per-QPU shot allocations and (with consensus) different learned weights; they are not pure isolated QPU-quality effects.
- **Split and data:** same 88 workload groups × 5 seeds and RQ1 validation/test split. The held-out RQ1 data has already been inspected, so do not describe new RQ1-E results as an independent preregistered confirmatory test.

## Workload and worker choices

At three budgets, two epsilons, three repeats and both merging policies, **15,776,640 observation rows** will be produced. A fourth budget brings the count to **21,035,520** rows. Wall-clock cost depends on stream length and detector cycles, not simply row count.

The previous 1/4/8 worker benchmark used only 12 subsets/workload and found 4 workers best. RQ1-E's 247 subsets/workload justify a new **4/8/12/16** worker benchmark, at a fixed smaller benchmark budget and using 24 diverse workload groups.

Run:
~~~bash
python -m pytest -q tests/test_rq1_publish.py tests/test_rq1_exhaustive.py
nice -n 10 python scripts/benchmark_rq1_exhaustive_workers.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --workers 4,8,12,16 --budget 10000 \
  --run-prefix rq1e-workers-decision-v1
~~~

The benchmark executes each configuration **sequentially**, verifies identical decompressed scientific observations, and saves the local comparison CSV under \`outputs/rq1_worker_benchmarks/rq1e-workers-decision-v1/\`. It does not publish scientific results.

**Stop point:** finalize budgets, (optional) fixed-per-QPU sensitivity, stopping controls and worker cap only after inspecting that benchmark and checking free disk and shared-server load.
