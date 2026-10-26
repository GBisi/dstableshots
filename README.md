# Distributed StableShots (DSS)

Research repository for **fidelity–shot-cost trade-offs** in adaptive multi-QPU measurement execution.

**Current status:** research protocol registered (2026-10-26); experiments and results not yet started.

The initial study focuses on **RQ0–RQ2**: whether merging heterogeneous QPU outputs can improve ideal fidelity, how local/global stopping compare, and whether local convergence signals improve shot allocation. **Latency, queue time, and monetary pricing are out of scope.** Cost means the **total number of shots across every QPU**.

- [Research protocol](RESEARCH_PROTOCOL.md) — objectives, hypotheses, baselines, dataset constraints, metrics, study design, and reporting rules.
- [Source dataset: QSimBench++](https://github.com/GBisi/qsimbenchplusplus) — high-shot noisy-backend simulation aggregates, not recorded chronological shot streams.

The protocol is a **versioned pre-experiment plan**, not a claim of empirical results. Any substantive design changes should be documented as dated protocol amendments before inspecting held-out test results.
