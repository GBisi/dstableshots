# Distributed StableShots (DSS)

**Fidelity versus total shot cost** for distributed quantum-circuit measurement. Latency, queues, money and provider pricing are out of scope.

## Active research: RQ0 (frozen protocol v1)

- [RQ0 experimental protocol](protocols/RQ0_v1.md) — deployable, target-circuit-only policies **A: uniform**, **B: raw count pooling**, **C: leave-one-out TVD consensus**, and **C-R: shrinkage consensus**. No calibration circuits or oracle-optimized weights.
- [Execution guide](docs/RQ0_EXECUTION.md) — install, validate, run against a restored QSimBench++ campaign, analyze and **automatically git-push compact final results**.
- [RQ0 runner](scripts/run_rq0.py), [analyzer](scripts/analyze_rq0.py), and [tests](tests/test_rq0_core.py).
- [QSimBench++ source](https://github.com/GBisi/qsimbenchplusplus) — 100k aggregate noisy simulated shots per backend/seed, with five ideal runs enabling an equivalence-checked 500k pooled empirical reference. Exact ideal probabilities are primary where applicable.

**Status as of 2026-10-26:** RQ0 code implemented and validated with unit tests and a synthetic fixture; full archived QSimBench++ run and its results **not yet executed or published**. QSimBench++ archive and DuckDB/Qiskit were unavailable to the assistant's test container. No claims of observed fidelity gains are made.

## Longer-term program: RQ1 and RQ2

See the [initial research agenda](RESEARCH_PROTOCOL.md) for distributed stopping (RQ1) and stability-aware allocation (RQ2). Its original oracle-mixture RQ0 design has been **superseded** by [RQ0_v1](protocols/RQ0_v1.md).

Large raw observations remain local and ignored under outputs/. Completed, validated full runs can push compact summaries and reports under results/rq0/<run-id>/ using authenticated Git.

Research changes after inspecting held-out results must be recorded as protocol amendments.
