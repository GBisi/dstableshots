# Run RQ1-E exhaustive QPU-subset sensitivity (2–8 QPUs)

See [RQ1-E v1 protocol](../protocols/RQ1_exhaustive_subsets_v1.md). Exploratory post-hoc extension of RQ1; no changes to original RQ1 outputs, stopping decisions or CPU/RAM metric definitions.

## Setup and preflight on DGX

~~~bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
df -h / /raid
du -sh outputs/rq1 results/rq1
pgrep -af 'scripts/run_rq1.py'
~~~

Check filesystem free space. The last recorded login showed **94.6% full \`/\`**; exhaustive raw replay produces many millions of rows and should not be launched if shared storage is under pressure.

## Validate fixture (not scientific)

~~~bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python scripts/run_rq1.py \
  --fixture tests/fixture_rq1.json \
  --subset-mode exhaustive --max-subset-size 8 \
  --run-id rq1e-fixture-smoke-v1 \
  --budgets 2000 --repeats 1 --epsilons 0.005 \
  --workers 2
~~~

The fixture has only four fake backend labels. It therefore has **11 multi-backend subsets** (6 pairs, 4 triples and 1 quadruple), not 247. This must be reflected in the fixture report; no fixture may be published as a scientific run.

## Actual QSimBench++ source smoke

~~~bash
nice -n 10 python -u scripts/run_rq1.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --subset-mode exhaustive --max-subset-size 8 \
  --run-id rq1e-source-smoke-v1 \
  --workers 4 --max-groups 2 \
  --budgets 2000,10000 --repeats 1 --epsilons 0.005
~~~

Expected for two source algorithm–size groups: **39,840 policy rows**. Verify \`results/rq1_exhaustive/rq1e-source-smoke-v1/REPORT.md\` covers 247 combinations per workload and 960 nested add-one-QPU links. These are smoke-only results and are never pushed automatically.

## Recovering the October 27 benchmark reporting failure

The original `rq1e-workers-decision-v1-4w` benchmark ran the costly
source replay but failed on a Python 3.10 f-string in the reporter.
**Do not delete the original output.** The raw observations and manifest should
still be at `outputs/rq1_exhaustive/rq1e-workers-decision-v1-4w/`.

After `git pull --ff-only` and activating the venv, check reporter compilation
and fixture integration before any new full replay:

~~~bash
python -m compileall -q src scripts tests
python -m pytest -q tests/test_rq1_exhaustive.py tests/test_rq1_publish.py tests/test_git_publication_contract.py

python scripts/recover_rq1_exhaustive_report.py \
  --run-id rq1e-workers-decision-v1-4w
~~~

Recovery only recomputes the **compact scientific report**; it never resamples
shots. The original crash prevented saving CPU/RAM telemetry, so that
specific 4-worker run **cannot enter an unbiased resource benchmark**. Leave
it archived and use the new benchmark prefix below for fresh worker comparisons.

~~~bash
nice -n 10 python scripts/benchmark_rq1_exhaustive_workers.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --workers 4,8,12,16 --budget 10000 \
  --run-prefix rq1e-workers-decision-v2
~~~

The replay runner now pre-imports the report module before any calculations and
writes resource telemetry under its local output directory when later reporting
fails. A GitHub Actions workflow compiles the entire codebase under Python 3.10
and runs the exhaustive fixture test.

## Finalize parameters and benchmark stronger parallelism

**Do not launch the full command below yet.** The inherited B=2000 ceiling makes stopping structurally impossible for subsets of 5–8 QPUs. Review the [parameter decision note](RQ1E_PARAMETER_DECISION.md) first. The current frozen publication guard has not been changed; the full command remains a reference until we agree on new budgets.

The old non-fast-forward push failure is now handled by `rq1_publish.publish_results`: one guarded automatic fetch/rebase/retry of only the newly created results commit. Divergent local history, conflicts, authentication errors, or repeated remote changes stop safely and leave local results intact. A separate local-bare-repository regression test is available:

~~~bash
python -m pytest -q tests/test_rq1_publish.py tests/test_rq1_exhaustive.py
~~~

For exhaustive worker scaling, use the dedicated representative benchmark (24 groups: eight algorithms × sizes 4/9/14) before choosing workers:

~~~bash
nice -n 10 python scripts/benchmark_rq1_exhaustive_workers.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --workers 4,8,12,16 --budget 10000 \
  --run-prefix rq1e-workers-decision-v1
~~~

Output: `outputs/rq1_worker_benchmarks/rq1e-workers-decision-v1/worker_comparison.csv`. The four configurations run sequentially and validate the exact scientific output hash; no partial run is published.

## Full exhaustive RQ1-E (only after validating smoke and available storage)

Use a fresh \`tmux\` session and an unused immutable run ID. This is a **large campaign**; do not start in an ordinary SSH process or run it alongside another full experiment. Avoid starting if the root filesystem or shared \`/raid\` partition is close to full.

~~~bash
tmux new -s rq1e-full
~~~

Inside:

~~~bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
mkdir -p runlogs
set -o pipefail
nice -n 10 python -u scripts/run_rq1.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --subset-mode exhaustive --max-subset-size 8 \
  --run-id rq1e-v1-all-subsets-4w \
  --workers 4 --monitor-interval 2 \
  --budgets 2000,10000,40000 \
  --repeats 3 --epsilons 0.005,0.01 \
  --publish \
  2>&1 | tee runlogs/rq1e-v1-all-subsets-4w.log
~~~

Progress monitor from another SSH terminal:

~~~bash
tail -n 15 runlogs/rq1e-v1-all-subsets-4w.log
df -h / /raid
pgrep -af 'scripts/run_rq1.py'
~~~

Detach \`Ctrl+B\`, \`D\` without stopping. Do not launch duplicate immutable IDs. The runner now attempts a safe one-time fetch/rebase/retry if the remote advanced, and leaves the local commit intact on conflicts or authentication errors. Inspect the error and Git state before manually retrying. Never force-push.

## Results

- **Raw (ignored):** \`outputs/rq1_exhaustive/<run-id>/observations.csv.gz\`.
- **Compact published:** \`results/rq1_exhaustive/<run-id>/\`.

Report files:

- \`REPORT.md\`: subset-count curve; fixed-budget ideal TVD; stopping savings and relative-degradation tolerances.
- \`by_subset_size.csv\`: all 2..8-QPU sizes, F/L/G/H, primary/sensitivity thresholds, merger, bootstrap intervals.
- \`by_exact_subset.csv\`: named backend combinations, algorithm-family strata and stopping outcomes.
- \`by_algorithm.csv\`: algorithm-family sensitivity by subset size.
- \`marginal_add_one_qpu.csv\`: matched \`S -> S+q\` effects on ideal TVD and executed shots, including confidence intervals.
- \`resource_summary.json\`, \`resource_timeseries.csv\`: CPU and RAM telemetry.
- \`manifest.json\`, \`reference_diagnostics.json\`: source provenance and exact ideal reference checks.

Report comparative ideal-TV D changes, not the obsolete absolute ideal-TV D <=0.05 success target. At B=2000 and subset size >=5, early stopping is structurally impossible because each QPU has fewer than the six 50-shot post-pilot-eligible checkpoints required for the detector.
