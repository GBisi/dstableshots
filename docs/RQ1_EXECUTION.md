# RQ1 execution, monitoring and worker-count benchmark

See the frozen [RQ1 v1 protocol](../protocols/RQ1_v1.md). RQ1 studies ideal fidelity versus total executed shots, **not** queueing, monetary cost, wall-clock performance, CPU or RAM. The latter are collected only to choose appropriate parallelism on a shared host.

## Prerequisites and tests

Run on the same host where QSimBench++ was restored and RQ0 successfully completed:

~~~bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
~~~

Source dataset: \`/raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu\`, with \`tables/runs\`, \`tables/counts_long\`, and \`artifacts/runs\`.

## Synthetic end-to-end smoke test (no dataset dependencies beyond Python packages)

~~~bash
python scripts/run_rq1.py \
  --fixture tests/fixture_rq1.json \
  --run-id rq1-fixture-smoke \
  --budgets 800,2000 --epsilons 0.005 \
  --repeats 1 --subsets-per-size 2 --workers 2
~~~

Synthetic/partial runs are blocked from publication.

## Real source-data smoke test

First run a small selection including QASM 2/3/QPY circuit families. Retain the default circuit equivalence checks.

~~~bash
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

python scripts/run_rq1.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --run-id rq1-source-smoke \
  --workers 4 --max-groups 14 --subsets-per-size 2 \
  --budgets 2000 --epsilons 0.005 --repeats 1
~~~

## Benchmark parallelism BEFORE the full study

This **sequentially** executes three identical, intentionally partial experiments with 1, 4 and 8 workers; it does not launch all three runs concurrently. Each run profiles actual process and whole-host CPU/RAM; the benchmark checks that the SHA-256 of the decompressed observation stream matches exactly across worker counts.

~~~bash
python scripts/benchmark_rq1_workers.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --workers 1,4,8 \
  --max-groups 12 \
  --run-prefix rq1-parallel-compare-v1
~~~

The comparison CSV is local:
\`outputs/rq1_worker_benchmarks/rq1-parallel-compare-v1/worker_comparison.csv\`.

Compare wall time, average CPU core-equivalents, peak job RSS and minimum available host RAM. Eight workers are an **experiment**, not a default recommendation. Keep the machine considerate of other tenants (e.g., \`nice -n 10\`). Host metrics include other users, and per-job summed RSS may double-count shared libraries.

## Full preregistered experiment, auto-push

Before launching, confirm no other RQ1 process is running with
\`pgrep -af 'scripts/run_rq1.py'\`. Use a fresh run ID—existing output folders are deliberately immutable. Run inside \`tmux new -s rq1-full\` on the DGX.

~~~bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
mkdir -p runlogs
set -o pipefail
nice -n 10 python -u scripts/run_rq1.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --run-id rq1-v1-full-4w \
  --workers 4 --monitor-interval 2 \
  --budgets 2000,10000,40000 \
  --repeats 3 --epsilons 0.005,0.01 \
  --subsets-per-size 4 \
  --publish \
  2>&1 | tee runlogs/rq1-v1-full-4w.log
~~~

The runner checks complete coverage, writes final aggregate reports and plots, commits the **compact** results to the currently checked-out branch, and executes \`git push origin HEAD:<branch>\`. It does not contain credentials; existing Git HTTPS/SSH authentication must have push permission. If Git push fails, the local commit and reports remain available; fix authentication and push manually.

Monitor from a separate terminal:

~~~bash
tail -f /raid/g.bisicchia/dstableshots/runlogs/rq1-v1-full-4w.log
~~~

Do not modify running code or run two instances against the same run ID.

## Outputs

Local raw, ignored: \`outputs/rq1/<run-id>/observations.csv.gz\`.

Compact published directory: \`results/rq1/<run-id>/\`, containing:

- \`REPORT.md\`: summary of fidelity, shots, stopping and resource profile.
- \`summary.csv\`: mean/median/p95 TVD, shot totals, TVD<=0.05, fraction using fewer than cap.
- \`stratified.csv\`: results by algorithm and qubit size.
- \`paired_effects.csv\`: paired differences L-G, H-G, H-L, L-F, G-F, H-F, SS-single-F-single, with bootstrap intervals by algorithm/size cluster.
- \`fidelity_vs_shots_uniform.png\`, \`fidelity_vs_shots_consensus_frozen.png\`.
- \`manifest.json\`, \`reference_diagnostics.json\`.
- \`resource_summary.json\`: sampled average/peak job RSS, job CPU-core equivalents, whole-host CPU, host available RAM and worker CPU time.
- \`resource_timeseries.csv\`: 2-second sampling series.

The reported CPU peak is sampled rather than exact; whole-host utilization includes other users. Operational elapsed time is captured solely to inform the worker-count study.

**Research caution:** these are synthetic iid streams conditioned on noisy backend count histograms. They are not actual QPU shot timestamps or hardware-replay evidence, and an empirical stability condition cannot prove fidelity to the ideal distribution.
