# Running RQ0 (fidelity versus total shots)

This guide uses the preregistered protocol in [RQ0_v1.md](../protocols/RQ0_v1.md). It performs **no calibration-circuit execution** and does **not** simulate wall-clock or queue latency.

## Prerequisites

- Python >=3.10 and enough RAM/disk for the restored QSimBench++ campaign and generated output. The environment needs the OpenQASM 3 importer (installed automatically by the current pyproject.toml); previous installations should rerun `python -m pip install -e '.[dev]'`. Qiskit also offers a native experimental QASM 3 fallback.
- Git clone of this repository with push access, and working authentication (SSH key or credential helper). The publishing script uses standard local git, never an embedded token.
- Checked-out QSimBench++ dataset snapshot at commit 90920baa018f408725bc58b1570199b163b90a06.
- Restore the QSimBench++ archive according to its README (compressed chunks in Git are **not** the ready-to-query Parquet tables).

From a local checkout of GBisi/dstableshots:

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
~~~

## Smoke test (must succeed before the real campaign)

~~~bash
python scripts/run_rq0.py \
  --fixture tests/fixture_rq0.json \
  --run-id rq0-smoke-local \
  --budgets 20,40 \
  --repeats 2 \
  --max-subset 3
~~~

This synthetic fixture is **not** real benchmark evidence; the runner refuses to publish fixture results.

## First source-data integration smoke test

The QSimBench++ archive contains **OpenQASM 3, OpenQASM 2 and QPY** originals. The loader detects the QASM version from the file header instead of assuming that every `.qasm` is QASM 2. A dataset-wide one-subset smoke run is recommended to exercise every algorithm family. Do not reuse run IDs after a failed run: partial output folders are intentionally retained.

Point to the restored QSimBench++ dataset directory (the one containing tables/ and artifacts/):

~~~bash
python scripts/run_rq0.py \
  --dataset ../datasets/mqt_4_14_cpu \
  --run-id rq0-source-smoke \
  --max-groups 1 \
  --max-subsets 3 \
  --repeats 1
~~~

Inspect the ideal-reference diagnostics, original-circuit equivalence checks, and outputs. This does not publish because it is truncated.

## Full experiment and automatic push

Choose a **fresh** run ID each time. This command executes the full analysis, writes a report and plots, commits compact results, and pushes them to the currently checked-out Git branch:

~~~bash
python scripts/run_rq0.py \
  --dataset ../datasets/mqt_4_14_cpu \
  --run-id rq0-v1-full \
  --budgets 2000,10000,40000 \
  --repeats 3 \
  --min-subset 2 \
  --max-subset 4 \
  --lambda-consensus 5 \
  --shrinkage 0.5 \
  --publish
~~~

**Authentication:** check that `git push` works before running. If push fails, the script raises an error and the compact results remain committed locally; fix authentication and push manually. The script will not fabricate a remote success response.

**Git cleanliness:** the publisher refuses to stage results when unrelated modifications to *tracked* files are present. It commits only the generated results directory.

## Output layout

- Local, ignored: outputs/rq0/<run-id>/observations.csv.gz — every matched synthetic sampling cell and policy.
- Committed: results/rq0/<run-id>/manifest.json — experiment parameters and provenance.
- Committed: results/rq0/<run-id>/reference_diagnostics.json — pooled 500k eligibility and empirical-vs-exact reference TVD.
- Committed: results/rq0/<run-id>/summary.csv — means, medians, p95, success at ideal-TVD<=0.05.
- Committed: results/rq0/<run-id>/stratified.csv — per-algorithm/per-size summaries.
- Committed: results/rq0/<run-id>/paired_effects.csv — paired deltas vs uniform and algorithm-size cluster bootstrap intervals.
- Committed: results/rq0/<run-id>/fidelity_vs_shots_equal.png and fidelity_vs_shots_unequal.png.
- Committed: results/rq0/<run-id>/REPORT.md.

To regenerate the compact analysis without rerunning sampling:

~~~bash
python scripts/analyze_rq0.py --run-id rq0-v1-full
~~~

This regeneration does not automatically push revised reports; review changes and use git add/commit/push as appropriate.

## Scientific caveats

1. These are conditional synthetic draws from archived 100k aggregate counts, not chronological QPU-shot traces.
2. A valid pooled 500k empirical ideal reference is **secondary**, not the primary exact ideal reference. Only pool when the saved original circuits have equivalent exact distributions.
3. Quasi-uniform high-dimensional distributions can have substantial empirical-reference error even at 500k shots.
4. Lambda=5 and rho=0.5 are frozen exploratory policy constants. The test data must not be used to quietly retune them.
5. The repository's first protocol proposed an oracle-mixture study. The registered RQ0_v1 supersedes that RQ0 design: **no oracle-weight policy and no separate calibration circuits**.

## Bounded parallel RQ0 on shared DGX (recommended)

The machine has a large number of logical CPUs, but it is shared. Begin with **4 workers** and keep scientific parameters unchanged. RQ0 uses **CPU processes**, not GPUs. Each worker evaluates one algorithm-size group, writes a gzip shard locally, and the main process merges shards in deterministic group order before the usual analysis and optional Git push.

Run `python -m pip install -e '.[dev]'` after pulling this change because `psutil` is now required. Test first:

~~~bash
python -m pytest -q

python scripts/run_rq0.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --run-id rq0-parallel-smoke-4w \
  --workers 4 --max-groups 8 --max-subsets 3 \
  --budgets 2000 --repeats 1
~~~

Full registered run, including monitoring and automatic push:

~~~bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python -u scripts/run_rq0.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --run-id rq0-v1-full \
  --workers 4 --monitor-interval 2 \
  --budgets 2000,10000,40000 --repeats 3 \
  --min-subset 2 --max-subset 4 \
  --lambda-consensus 5 --shrinkage 0.5 \
  --publish
~~~

**Telemetry in published output:**

- `resource_summary.json`: average and sampled peak whole-job RAM (MiB), CPU cores consumed (1 core = 100% of a single logical CPU), average/peak whole-host CPU load, mean/min host available RAM, worker peak RSS and total worker CPU seconds, sample count and wall duration.
- `resource_timeseries.csv`: time series for plotting resource use. The main report includes a short executive resource summary.

RSS sums the resident sets of the parent and worker processes and may count shared pages multiple times. Host utilization includes **other users' jobs**. Peaks are sampled every 2 s, so instantaneous spikes between samples can be missed; `ru_maxrss` provides a separate lifetime peak for each worker. Telemetry never changes sampled counts, seeds, ideal references, or aggregation weights.

If an RQ0 run has already started, **do not launch a duplicate run**. Check `pgrep -af 'scripts/run_rq0.py'`; let an existing run finish or stop it deliberately before choosing a new run ID. The runner intentionally refuses to overwrite results.

