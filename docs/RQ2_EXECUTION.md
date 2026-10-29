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
compressed observations, and optional detailed trace. The runner does
not commit, push, or invoke GitHub Actions. Manifests are marked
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
