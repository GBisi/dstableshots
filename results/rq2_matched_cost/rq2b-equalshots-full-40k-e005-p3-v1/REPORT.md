# RQ2 stopping: equal-executed-shot allocation comparison

Coverage: 88 algorithm/qubit-size workloads; 2,608,320 matched B policy rows; 652,080 original static-uniform self-checks.

The original 52.59-million-row RQ2 experiment was **not rerun**. Each stopped policy was evaluated against a reconstructed static-uniform prefix using exactly that policy's own actual shot count N.

Signed delta = policy ideal TVD at N - uniform ideal TVD at the same N (negative favors the policy). This is NOT a direct same-N DSS_HA-versus-VAR_HA comparison, because their stopping N differs.

The primary evidence for direct equal-shot allocation contrasts remains original RQ2 Experiment A. This B diagnostic is post-hoc and exploratory.

Report mean signed delta, 95th percentile signed delta, 1%/5% relative tolerance both overall and conditional on actual early stopping, and workload-cluster bootstrap intervals. The exact oracle distribution is an offline evaluation reference only.

Two-QPU frozen consensus and uniform merging are mathematically identical and should not count as independent replications.

Raw original QSimBench++ ordered shots do not exist: this is conditional IID replay from archived histograms, not hardware time-series evidence.

The correction to the original 29 split-label mismatches is retained: R Q1 split seed 20261026 is used for these outputs.

## uniform: size-aggregated comparison

| Policy | Mean signed TVD | p95 signed TVD | Mean actual shots | Within 1% (early) | Within 5% (early) |
|---|---:|---:|---:|---:|---:|
| static_uniform | +0.0000000 | +0.00000 | 24187 | 100.0% | 100.0% |
| static_pilot | -0.0000782 | +0.00110 | 24090 | 94.1% | 99.5% |
| DSS_HA | -0.0000514 | +0.00160 | 23859 | 90.3% | 98.9% |
| VAR_HA | -0.0001052 | +0.00110 | 24069 | 94.2% | 99.6% |

## consensus_frozen: size-aggregated comparison

| Policy | Mean signed TVD | p95 signed TVD | Mean actual shots | Within 1% (early) | Within 5% (early) |
|---|---:|---:|---:|---:|---:|
| static_uniform | -0.0000000 | +0.00000 | 23370 | 100.0% | 100.0% |
| static_pilot | -0.0001599 | +0.00205 | 23175 | 83.4% | 98.2% |
| DSS_HA | -0.0001259 | +0.00183 | 23120 | 84.5% | 98.3% |
| VAR_HA | -0.0001957 | +0.00208 | 23190 | 83.9% | 98.2% |

