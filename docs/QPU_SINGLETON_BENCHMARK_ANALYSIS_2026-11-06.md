# QPU-specific single-backend evidence — completed RQ1-E reanalysis (2026-11-06)

**Source:** `results/rq1_exhaustive/rq1e-v11-six-ceilings-16w/single_by_backend.csv`. No new simulations. Exact source configuration: **test-split workload groups; 40,000 total shots per single QPU; epsilon 0.005**. We choose the **F-single** row for fidelity and **SS-single** for individual stopping control. Each device appears on the same held-out set. These are mean ideal TVDs on synthetic replay conditional on the QSimBench++ noisy histograms; ideal is *offline evaluation only*.

## Eight individual noisy QPUs at B=40,000

| Backend | Fixed-shot mean ideal TVD | Single StableShots mean shots | SS minus fixed mean ideal TVD |
|---|---:|---:|---:|
| FakeAachen | 0.16590 | 11056 | +0.00599 |
| FakeMarrakesh | 0.18773 | 11455 | +0.00636 |
| FakeFez | 0.21533 | 11827 | +0.00570 |
| FakeTorino | 0.28570 | 12584 | +0.00407 |
| FakeKyiv | 0.30918 | 13036 | +0.00410 |
| FakeKawasaki | 0.33590 | 13090 | +0.00374 |
| FakeSherbrooke | 0.35299 | 13191 | +0.00340 |
| FakeKyoto | 0.69608 | 16791 | +0.00251 |

**Not a deployable QPU ranking.** These values use the ideal distribution *after the experiment* to diagnose backend differences, across this particular mixture of circuit families and sizes. A high mean can mask strong performance on a subset of workloads. Compare every family, budget and device composition rather than selecting a global winner.

## Circuit-family interaction

| Algorithm family | Lowest mean TVD backend | Mean TVD | Highest mean TVD backend | Mean TVD | Spread |
|---|---|---:|---|---:|---:|
| `ae` | FakeAachen | 0.3389 | FakeKyoto | 0.8867 | 0.5478 |
| `bv` | FakeAachen | 0.0429 | FakeKyoto | 0.9107 | 0.8678 |
| `dj` | FakeAachen | 0.0852 | FakeKyoto | 0.9775 | 0.8922 |
| `qaoa` | FakeAachen | 0.1391 | FakeKyoto | 0.4033 | 0.2642 |
| `qft` | FakeKyoto | 0.0739 | FakeKawasaki | 0.0841 | 0.0102 |
| `qnn` | FakeMarrakesh | 0.0640 | FakeKyoto | 0.6480 | 0.5840 |
| `randomcircuit` | FakeAachen | 0.4455 | FakeKyoto | 0.8288 | 0.3833 |
| `vqe_real_amp` | FakeMarrakesh | 0.0980 | FakeKyoto | 0.6261 | 0.5281 |

**Interpretation:** A device that is poor on average can still be competitive or best on an individual family. For example, the listed QFT result reverses the overall relative ranking. Thus backend identity and circuit identity interact. A scalar global reliability score is not sufficient to define an oracle-free subset selector.

## What this file cannot establish

- It is a single-device descriptive analysis, **not** a controlled estimate of the impact of adding that device to an ensemble. Changing subset membership affects both the mixture and shot allocation.
- It is not a complete exhaustive combination report; RQ1-E already contains all 960 add-one-QPU comparisons, and RQ2 contains exact-subset allocation contrasts. Use `scripts/summarize_qpu_membership.py` over the pinned source CSVs on the research host for the next descriptive step, without resimulation.
- Overlapping source workloads, synthetic repeat streams and different subsets are correlated. No new independent validation is claimed. Uncertainty and testing across multiple families are not supplied by this descriptive table.
- It does not modify concern C or the reference-source assumptions of archived experiments.
