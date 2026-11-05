# RQ2 exhaustive analysis source bundle

This is a SHA-256-verified source bundle for the complete (1,408-shard,
52,588,800-observation) RQ2 statistical-analysis pipeline. The archive
contains four text files:

- `src/dstableshots/rq2_report.py`: streaming paired statistics, workload
  cluster bootstrap intervals, Experiment A and Experiment B reports.
- `scripts/analyze_rq2.py`: command-line runner.
- `tests/test_rq2_report.py`: synthetic integration and correctness tests.
- `docs/RQ2_ANALYSIS.md`: execution guide.

All experimental raw archives under `results/raw_archive` and local `outputs/rq2`
remain unmodified.

## Pull and install on the DGX (no Mac transfer)

Run from the existing repository checkout:

```bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
git pull --ff-only origin main
cat analysis_packages/rq2_exhaustive_v1/rq2_analysis.tar.xz.part-* \
  > outputs/rq2-analysis-source.tar.xz
printf '%s  %s\n' \
  '6c4d1726804ccd090c3503194da1c32b6fbe180d6a568bcd61f23de82b8dc271' \
  'outputs/rq2-analysis-source.tar.xz' | sha256sum --check
tar -xJf outputs/rq2-analysis-source.tar.xz
python -m pytest -q tests/test_rq2_report.py
python -m compileall -q src scripts tests
```

The tarball is 11,804 bytes; four parts have been uploaded as exact Git
blobs, with each blob hash checked. Extracting creates four ordinary
working-tree source files. Since Git tracks this canonical source package
rather than its extracted files, **do not treat the extracted files as
Git-tracked until they are explicitly committed**. For ongoing maintenance,
commit the extracted files to `main` after testing; never overwrite archived
raw data.

## Execute

```bash
mkdir -p runlogs
set -o pipefail
/usr/bin/time -v -o runlogs/rq2-analysis.time \
  nice -n 10 python -u scripts/analyze_rq2.py \
  2>&1 | tee runlogs/rq2-analysis.log
```

Expected analysis manifest: `status=complete`, `groups=88`,
`observations=52588800`, `paired_units=2692800`.

The analyzer reconstructs RQ1's workload split with seed `20261026`,
but never rewrites original RQ2 split labels or the simulated measurements.
Experiment A computes identical-budget paired ideal-TVD differences.
Experiment B reports separate realized-shot/fidelity summaries and
same-policy B-vs-A differences. Confidence intervals are workload-clustered,
exploratory and unadjusted for multiplicity. No GitHub Actions or PRs
are used.

## Checksums

- Entire tar.xz SHA-256:
  `6c4d1726804ccd090c3503194da1c32b6fbe180d6a568bcd61f23de82b8dc271`
- Git blob SHA-1 part 00: `d737500261087fd7f7245d2db95b452bb7c21d6f`
- Git blob SHA-1 part 01: `779ec24c21b3644ab6df8fc0dd280046045849b2`
- Git blob SHA-1 part 02: `40634371ed78f77fda9f12cbfa40932d2524e70b`
- Git blob SHA-1 part 03: `b8c5c9e916e3719f4930c274caf55155e5255de2`
