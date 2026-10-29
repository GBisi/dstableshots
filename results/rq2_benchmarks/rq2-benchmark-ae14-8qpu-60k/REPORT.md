# RQ2 high-cardinality benchmark — 8 QPUs, 14 qubits, B=60,000

**Completed:** 2026-10-29. **Status:** stress-test/throughput evidence only; no full-RQ2 policy claims.

- Synthetic iid replay from pinned QSimBench++ commit
  `90920baa018f408725bc58b1570199b163b90a06`.
- Run: `rq2-benchmark-ae14-8qpu-60k`, group index 10, `ae/14`,
  eight noisy backends, subset index 254, five dataset seeds.
- Budget 60,000; one replay repeat; two mergers; four schedulers;
  Experiment A at exact B and Experiment B with epsilon 0.005/0.01 and
  patience 3/5 at common total-shot checkpoints.
- **Expected and recorded observations:** 200.
- **Exit status:** 0; no swap or OOM reported.
- **Wall time:** 34.91 s, including archive/push.
- **CPU:** user 38.59 s, system 19.91 s, reported 167% CPU.
- **Peak RSS:** 3,487,684 KiB (~3.33 GiB).
- **Source-data archive automatically published to `main`:**
  [complete source archive](../../raw_archive/rq2/rq2-benchmark-ae14-8qpu-60k/archive_index.json).
- The lossless package contains manifest and observations.csv.gz,
  9,504 compressed bytes in one Git fragment. Its indexed SHA-256 is
  `dbed08ad7cc6c1eb90ed77d44645261b89598da41cc17b165a5cb8f653ab32fe` (verify from the archive index rather than copying from this note).

## Interpretation

This shows the largest QPU count and qubit size with the maximum
predeclared shot ceiling can finish for one subset and one group.
It is **not** a full-factorial estimate. Runtime scales with
(algorithm, circuit size, subset size, budget, repeats, and source loading)
and cannot safely be extrapolated from a single case.

Next gate: audit each completed shard's exact-B arm, per-device pilot,
global-stop shot grid, frozen merge weights, and complete scheduler ×
merger × detector rows. Then benchmark enough subset sizes/algorithms to
select serial, resumable shard sizes. Avoid simultaneous Git publishers.

The raw archive does not contain the external runlogs timing file;
its resource numbers are transcribed from DGX `time -v` stdout.
