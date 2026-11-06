# Single-command DSS scaling campaigns: RQ0 v2 + independent confirmation

**Implementation status:** registered and committed. No full new RQ0 v2 or independent confirmation experiments have been run from this document. This controller runs the *same 247 QPU subsets* on every algorithm and size in both stages and automatically publishes every completed, audited raw shard to GitHub main.

**Scientific objective:** ideal-output TVD versus **total** target-circuit shots. Distinguish absolute fidelity and stopping-induced signed fidelity degradation. No latency, provider price, or calibration circuits.

## 1. One script, two stages

Entry point: scripts/run_all_campaigns.py. Both stages use the same script and a common campaign ID. Its default mode is **plan only**; explicit --execute is required. The default execution limit is **one new or recovered shard** for safety; --max-new-shards 0 means all remaining shards, including after resume.

- **Stage rq0:** 88 group shards (all 247 subsets per group), each producing 178,560 policy records; **15,713,280 total records**. Full RQ0-v2 protocol and six budgets 10k, 20k, 40k, 60k, 80k and 100k. Equal and unequal split, 4 deployable aggregation rules. Uses the pinned previously inspected source.
- **Stage confirmation:** 1,408 audited subgroup shards (88 groups x 16 subset blocks), with eight single-QPU controls plus **all 247 distributed subsets**, four allocation policies and uniform/frozen-consensus merge. Primary budget B=40k; six scaling budgets 10k to 100k. Global StableShots epsilon=.005, lookback=3, patience=3 at 200 **total-shot** checkpoints. **31,553,280 policy records**. **Requires fresh, independently generated source data** with recorded provenance. Cannot be run confirmatorily using another resample or duplicate of the inspected archive.

A command with --stage both first completes/verifies RQ0, publishes its aggregate analysis, then completes/verifies independent confirmation and publishes its analysis. If RQ0 has already completed, the same command will verify/skip its archives and continue. The stage selection does not change the planned scientific population.

## 2. Source preparation and authentication

Use a clean authenticated Git checkout of GBisi/dstableshots main. Run on the DGX with the restored source:

/raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu

The current environment running this documentation cannot access that host's restored source. Install the existing repository's dev dependencies first. Every --execute invocation runs the focused preflight pytest checks. Never force push; the campaign fails closed on uncommitted tracked modifications, divergent origin/main, broken archives, wrong source IDs, missing cells or incompatible prior campaign fingerprints.

A **new independent confirmation source** must be a separate QSimBench++-compatible 88-group / five-seed / nine-backend restored campaign, including tables/runs, tables/counts_long, artifacts/runs, and saved logically equivalent original circuits for each backend. The current confirmed-audit contract requires source seeds **0..4**. This source must have *genuinely different logical circuit instances and/or noise configurations* (not merely a new campaign ID or another independent resampling of original aggregate counts). The QSimBench++ published MQT adapter records that its user seed was **not applied to circuit generation**. Therefore simply rerunning mqt-campaign with a different campaign ID and the old axes is NOT sufficient to attest independent logical circuit generation. Modify and validate the generator and/or the backend noise models before declaring a fresh source independent.

Write a separate non-secret JSON file, e.g. /raid/g.bisicchia/datasets/confirmation-20261106-provenance.json:

{
  "source_id": "0123456789abcdef0123456789abcdef01234567",
  "independent_new_campaign": true,
  "different_logical_circuits_or_noise": true,
  "algorithm_size_groups": 88,
  "seeds_per_group": 5,
  "noisy_backends": 8,
  "generation_details": "REPLACE: actual new circuit-generation and/or new backend-noise design, package versions, generation command, snapshot hash and any test of independence",
  "reference_provenance": "REPLACE: saved original circuits and exact noiseless-reference reconstruction"
}

Use a **real immutable source hash or snapshot identifier** in source_id, distinct from QSimBench++ source commit 90920baa018f408725bc58b1570199b163b90a06. The displayed identifier is illustrative only: replace it. The gate checks format and human-readable attestation but **cannot independently prove that circuits or noise differ**. Scientifically verify and freeze this provenance before confirmation.

## 3. Plan everything (does not run experiments)

~~~bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only origin main
source .venv/bin/activate
python -u scripts/run_all_campaigns.py \
  --rq0-dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --campaign-id dss-full-20261106
~~~

## Recovery note — RQ0 first-shard audit fix (2026-11-06)

In the initial deployment the first `ae/4` RQ0 shard was computed but
failed in `validate_output` with `single_observations mismatch`.
The recorded RQ0 source manifest contains the distributed scenario count
(`44,460`) and total observations (`178,560`), but **does not have** a
separate `single_observations` field. The controller now derives the
expected `720` singleton rows as `178,560 - 4*44,460` and checks the
underlying compressed data. It does **not modify experimental data**.

The controller performs a narrowly scoped, logged code-fingerprint repair
when its **only changed fingerprint is the audit controller itself** and no
shard of the campaign has been archived/published or recorded as successful.
This case applies to the shown failed `dss-full-20261106` first shard.
Never delete `outputs/rq0/dss-full-20261106-r0-g000` or the campaign plan.
On resume, it validates and publishes that already computed output before
advancing, using the same original campaign ID. First execute with
`--max-new-shards 1` to verify successful recovery; then run with
`--max-new-shards 0` for the rest.

**Safety:** if any archived or published shard exists, a changed code
fingerprint is deliberately refused rather than automatically rewritten.
Do not delete completed archives to bypass the guard.

## 4. Run the complete RQ0 v2 campaign now

~~~bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only origin main
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
mkdir -p runlogs
set -o pipefail
nice -n 10 python -u scripts/run_all_campaigns.py \
  --rq0-dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --campaign-id dss-full-20261106 \
  --stage rq0 --execute --max-new-shards 0 \
  2>&1 | tee runlogs/dss-full-20261106-rq0.log
~~~

Every shard is counted toward 100% of RQ0 v2 and independently committed/pushed to main under results/raw_archive/rq0e/<run-id>/, with a commit subject such as:

[001.14% RQ0v2] raw(rq0e): verified dss-full-20261106-r0-g000

The completed 88-group analysis is also automatically published, with:

[100.00% RQ0v2] results: verified full rq0 analysis dss-full-20261106

A partially completed attempt is safely resumed with **exactly the same command**. Already published shards are archive-verified and skipped. A failed push leaves the local commit intact; synchronize the existing commit before resuming. Do not rerun completed shards with a new ID just to bypass an error.

## 5. Run both stages after fresh confirmation data are available

~~~bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only origin main
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
mkdir -p runlogs
set -o pipefail
nice -n 10 python -u scripts/run_all_campaigns.py \
  --rq0-dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --confirmation-dataset /raid/g.bisicchia/datasets/NEW-INDEPENDENT-CAMPAIGN \
  --confirmation-provenance /raid/g.bisicchia/datasets/confirmation-20261106-provenance.json \
  --campaign-id dss-full-20261106 \
  --stage both --execute --max-new-shards 0 \
  2>&1 | tee runlogs/dss-full-20261106-both.log
~~~

This command resumes/verifies the already completed RQ0 stage; then runs the fresh-source confirmation. Each confirmation commit subject begins with its percentage, e.g.:

[000.07% Confirmation] raw(confirmation): verified dss-full-20261106-cf-g000-s000-016

The final confirmation report is pushed with a [100.00% Confirmation] prefix. If the *fresh dataset or provenance is unavailable*, the command fails before executing and will not silently substitute the original inspected source.

## 6. Outputs, reports, and safeguards

- Each completed source shard: ignored outputs/rq0/<run-id>/ or outputs/confirmation/<run-id>/, with manifest, observations.csv.gz and audit metadata.
- Every raw shard: checksum-verified Git archive parts, index and original raw-file SHA-256 under results/raw_archive/rq0e/ or results/raw_archive/confirmation/.
- When the whole RQ0 stage is verified: results/rq0/<campaign-id>/REPORT.md, summary.csv, by_workload.csv, by_exact_subset.csv, by_workload_subset.csv.gz and paired_vs_uniform.csv.
- When all confirmation shards are verified: results/confirmation/<campaign-id>/REPORT.md, analysis_manifest.json, absolute_ideal_fidelity.csv, matched_allocation_effects.csv, stopping_vs_fixed.csv, and source_provenance.json.
- Reported quantities: total executed shots (including 200-shot pilots), **absolute ideal TVD**, fixed-budget allocation difference, **signed stopping-minus-full-budget ideal-TVD degradation**, relative preservation over **all and only early stopped** trials, and workload-cluster bootstrap interval for the primary 40k uniform DSS_HA versus VAR_HA contrast.
- Progress journal and frozen code/design fingerprint in ignored outputs/dss_campaigns/<campaign-id>/; a different code blob or source ID cannot silently resume the same completed campaign ID. The controller serializes the campaign with a local file lock.
- Scientific claims remain explicitly source-conditional until independent provenance is verified. A complete factorial sample of overlapping subsets must not be treated as millions of independent logical circuits.

The runner does not create the new logically independent circuit/noise campaign. Source generation is deliberately an explicit prerequisite to avoid converting reuse of already inspected data into a misleading independent confirmation.
