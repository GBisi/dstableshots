# RQ2 exhaustive allocation: DGX verification (not yet validated)

Source protocol: [RQ2_v1](../protocols/RQ2_v1.md). Includes all 255
nonempty QPU subsets, of which 247 have two or more QPUs and four
distinct allocation policies; eight singletons are one-policy controls.

**Do not launch the 52.6-million-row full factorial study yet.**
The new RQ2 runner has not been verified on the QSimBench++ source
archive or benchmarked for the very large exhaustive design.

All runs are explicitly bounded by one `--group-index` (0..87) and
`--subset-count`. The complete 8-QPU subset index is 0..254:
indices 0..7 are singletons; indices 8..254 are distributed subsets
in subset-size then lexicographic order.

## Verify code and synthetic fixture on DGX

```bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
git switch main
git pull --ff-only origin main
python -m compileall -q src scripts tests
python -m pytest -q tests/test_rq2_core.py
python -u scripts/run_rq2.py \
 --fixture tests/fixture_rq1.json \
 --run-id rq2-fixture-first-pair \
 --group-index 0 --subset-start 4 --subset-count 1 \
 --budgets 10000 --repeats 1 --epsilons 0.005 \
 --patience 3,5 --record-traces
```

Fixture has four QPUs: subset indices 0..3 singletons and index 4 is
the first two-QPU subset. Expected fixture smoke records: four policies,
two mergers, one A row and two B rows per policy = **24 rows**.

## Real QSimBench++ bounded source smoke (after fixture passes)

```bash
python -u scripts/run_rq2.py \
 --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
 --run-id rq2-source-first-pair \
 --group-index 0 --subset-start 8 --subset-count 1 \
 --budgets 10000 --repeats 1 --epsilons 0.005 \
 --patience 3,5
```

Expected source smoke: five source seeds × one pair × four policies ×
two mergers × (one A + two B settings) = **120 rows**.

Outputs are isolated in ignored `outputs/rq2/<run-id>/`: a manifest,
compressed observations, and optional detailed trace. After a **successful real-source shard**, the runner archives every file
under that run's ignored outputs folder, verifies SHA-256 checksums, splits
the compressed archive into <=32-MiB Git blobs and directly commits/pushes
it to `main`. Fixture runs remain local; no GitHub Actions or PRs.
If the push fails, the raw source data and local archive are not deleted.
Investigate git authentication or network errors without rerunning. Manifests are marked
`status=incomplete` until a shard finishes. Existing RQ1/E output and
logs must not be deleted.

## Full design size and execution gate

Four budgets × three repeats × two mergers × all 247 distributed
subsets × all 88 groups × five source seeds × four policies ×
(A and 4 B detector configurations): **52,166,400 rows**.
Eight singleton controls add **422,400 rows**.
Total **52,588,800 rows**, split into small deterministic group/subset
shards, then later aggregated after validation.

Before attempting exhaustive execution, benchmark several algorithm/size
groups across subset sizes 2..8; assess runtime/RSS; test interruption,
restart with a new run ID and completed shard collection; verify all
observational invariants and pilot/checkpoint timings. No further
full-run advice is justified until these gates pass.


## Completed real-source smoke test: publish without rerunning

The initial source smoke `rq2-source-first-pair` generated 120 records
prior to installing automatic publication. First update `main`, validate
the new archiver, then publish the **existing** output folder:

```bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
git switch main
git pull --ff-only origin main
python -m pytest -q tests/test_raw_archive.py tests/test_rq2_core.py
python scripts/publish_raw.py \
  --rq rq2 \
  --source outputs/rq2/rq2-source-first-pair \
  --run-id rq2-source-first-pair
python scripts/publish_raw.py --verify \
  results/raw_archive/rq2/rq2-source-first-pair
```

To backfill the previously completed **full** RQ1 follow-up (raw
1,013,760-observation CSV, not only its published summaries):

```bash
python scripts/publish_raw.py \
  --rq rq1followup \
  --source outputs/rq1_followup/rq1f-2policy-full \
  --run-id rq1f-2policy-full
```

Other existing RQ0/RQ1/RQ1-E completed runs use the same command with
`--rq rq0`, `rq1` or `rq1e` and their **actual** output folders
under `outputs/`. Do not guess an archived source path: first list
local completed manifests. Each archive includes all files under its
specific source folder (manifest, observations, diagnostics, traces and
any other files there). Logs stored separately under `runlogs/` are
not included; retain or archive those separately if relevant.

On authentication failure, the local raw output remains available.
If the archive commit was created but the push failed, inspect
`git status -sb` and `git log --oneline -3`, then retry
`git push origin main`. Do not rerun a completed experiment or
force-push. If the archive was created but no commit exists, review and
stage **only** that archive path before manually committing.

The full 52.6-million-row campaign will produce a large cumulative Git
history. Benchmark both compute and compressed repository growth before
launching all shards. Every fragment is <100 MB (32 MiB by default),
with original-file and archive SHA-256 checksums and restoration support.

## Structural-audit gate (added after the 14-qubit stress test)

Each **new** successfully completed RQ2 source-data shard now calls the
streaming structural audit before Git archival/publication, and includes its
`audit.json` in the losslessly published run output. This checks complete
A/B design cells, all executed shots and pilots, exact-B Experiment A,
merge-weight freezing, and global stopping on 200-total-shot checkpoints.
The check is a structural verification, not a scientific or statistical
significance test.

Before launching any larger shard, verify the new validator and the
existing **already-published** stress-test data without rerunning it:

```bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
git switch main
git pull --ff-only origin main
python -m compileall -q src scripts tests
python -m pytest -q tests/test_rq2_audit.py tests/test_rq2_core.py tests/test_raw_archive.py
python scripts/audit_rq2.py outputs/rq2/rq2-benchmark-ae14-8qpu-60k
python scripts/publish_raw.py --verify \
  results/raw_archive/rq2/rq2-benchmark-ae14-8qpu-60k
```

Expected audit: **one subset, five source seeds, 40 scheduler/merger
trials and 200 observation records**. The former source shard remains
untouched; new shards have their audit report captured in their raw
archives automatically.

Full-experiment gate remains blocked until this verification and
bounded per-subset-size capacity testing pass. No automatic full 88-group
scheduling is enabled. Do not run RQ2 auto-publishing from multiple
shells at once: each successfully completed shard commits to `main`.
