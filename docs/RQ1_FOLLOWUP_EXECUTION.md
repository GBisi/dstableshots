# RQ1 follow-up execution (exploratory)

This work extends RQ1; it does **not** overwrite or amend frozen experiments. In particular, new held-out source results are exploratory because prior RQ1 held-out outcomes were inspected. A distinct new campaign is necessary for independent confirmatory analysis.

## Local/DGX validation only

GitHub Actions is not used for this follow-up. Run all compilation, unit/integration tests, and fixture smoke tests explicitly in a local environment or on DGX, inspecting the command exit status and logs before executing the source campaign. No GitHub Actions status is a release gate for this study.

## Validate

```bash
python -m pip install -e ".[dev]"
PYTHONPATH=src python -m pytest -q tests/test_rq1_core.py tests/test_rq1_followup.py
PYTHONPATH=src python scripts/run_rq1_followup.py --fixture tests/fixture_rq1.json --run-id rq1f-fixture --budgets 2000 --repeats 1 --max-groups 1
```

## Monitoring-only equivalence and full-run policy selection

The H-monitor arm is an **audit control**, not a distinct scientific stopping strategy under synchronized fixed-weight merging. The TVD convexity inequality implies that `all_local_stable` cannot occur before global stability when every local detector uses the same epsilon/lookback/patience. Run `--policies G,H-pause,H-monitor` for fixtures and small source checks. For the full source-data analysis use `--policies G,H-pause`: this avoids one-third of otherwise redundant policy records. Both options keep original frozen RQ1/RQ1-E results intact. Validation remains manual on local/DGX only.

## Source-data example

```bash
PYTHONPATH=src python scripts/run_rq1_followup.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --run-id rq1f-20261028-full \
  --policies G,H-pause \
  --budgets 10000,20000,40000,60000 \
  --epsilons 0.005,0.01 --patience 3,5 --repeats 3
```

The runner intentionally has no --publish switch. Its raw results are written under ignored `outputs/rq1_followup/<run-id>/`. Inspect and compute cluster-robust contrasts before proposing publication. The source-data run is single-process and may be computationally expensive; use bounded workers in a separately audited runner rather than assuming DGX capacity.

## Interpretation

Under the fixed-weight synchronized configuration, H-monitor is analytically equivalent to G; comparing them is a validation check, not an independent stopping contrast. H-pause versus G isolates the local pausing mechanism. Each policy also receives a retrospective, exactly equal-total-shot F-cost comparator using shared stream prefixes. F-cost's shot budget depends on the adaptive outcome and **cannot be treated as a deployable fixed policy**. All comparisons use exact ideal distribution only for evaluation. The 200-shot/device pilot is included in cost and consensus weights are frozen. Primary fidelity outcome: policy ideal TVD minus F-cost ideal TVD. Report confidence intervals using algorithm-size clusters, and evaluate the H-monitor/G and H-pause/H-monitor paired contrasts with shared trial keys.


## Report completed full run (local only; no GitHub Actions)

A completed run already exists in outputs/rq1_followup/rq1f-2policy-full
(1,013,760 observations; 88 groups). Do not rerun.

Use the offline analyzer to validate paired rows and produce a compact report
inside an ignored preview directory. It will reject incomplete or corrupted
input; preview destination must be new.

~~~bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
python -m pytest -q tests/test_rq1_followup_report.py
python scripts/report_rq1_followup.py \
  --input-dir outputs/rq1_followup/rq1f-2policy-full \
  --output-dir outputs/rq1_followup/rq1f-2policy-full/report_preview \
  --bootstrap 1200
cat outputs/rq1_followup/rq1f-2policy-full/report_preview/REPORT.md
~~~

The output package contains REPORT.md, summary.csv, paired_effects.csv,
stratified.csv and manifest.json. Inspect scientifically before publishing.

Once reviewed, manually copy only those files under
results/rq1_followup/rq1f-2policy-full and stage that exact directory,
then review git diff --cached before committing to the research branch.
Never use git add .; do not stage existing RQ1-E outputs or runlogs.
