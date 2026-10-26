# RQ0 computational-execution amendment: process parallelism and telemetry

Date: 2026-10-26. Applies to frozen [RQ0_v1](../../protocols/RQ0_v1.md).

**Change:** Support an optional `--workers N` CPU process pool (default 1; initial recommended 4 on shared DGX), with bounded queued workloads and deterministic per-group compressed result shards. Add time-sampled per-job and whole-host CPU/RAM metrics to the final published results. Require `psutil`.

**Unchanged:** algorithm/size/seed workload grid, all 154 2–4-QPU subsets, sampling distribution, per-scenario deterministic seeds, allocation design, fidelity targets, policies A/B/C/C-R, reference construction, primary statistical analysis, and publication guardrails. `--workers` controls execution mechanics, not quantum sampling.

**Validation:** Unit and integration tests now include serial-versus-parallel equality of per-scenario observations on a synthetic two-group fixture. Run dataset smoke tests with 4 workers before full publication. Record worker count and monitoring interval in the manifest.

**Resource interpretation:** sampled RSS is not unique physical memory; RSS can double-count shared libraries, host utilization reflects other users, and sampled peaks can miss short-lived spikes. Use worker ru_maxrss and process CPU-seconds as additional diagnostics.

**No substantive scientific-protocol amendment:** engineering parallelism only, enabling future controlled scheduling choices.
