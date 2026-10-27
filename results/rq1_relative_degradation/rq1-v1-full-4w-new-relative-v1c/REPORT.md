# Post-hoc RQ1 paired relative-fidelity degradation — rq1-v1-full-4w-new-relative-v1c

The ideal circuit distribution is an offline diagnostic only. Stopping does not access it. This is an exploratory reanalysis, not the original preregistered primary endpoint.

**Definition:** d_F=TVD(F,ideal), d_A=TVD(A,ideal); signed delta=d_A-d_F. Relative degradation is delta/d_F. A trial passes 1% or 5% when delta<=0.01*d_F or <=0.05*d_F.
When d_F=0, only nonpositive delta passes; relative ratio is undefined.

**IMPORTANT:** Passing does not establish closeness to ideal; it only bounds the additional error relative to paired fixed shots.
Methods which did not actually stop early pass trivially; also inspect the early-stopped-only rates.

## Held-out frozen consensus, 4 QPUs, B=40000, epsilon=0.005

| Method | Shots | Mean signed delta TVD | Within 1% (all/early only) | Within 5% (all/early only) |
|---|---:|---:|---:|---:|
| G | 22676 | +0.000642 | 73.1% / 59.0% | 88.3% / 82.2% |
| H | 22605 | +0.000616 | 73.1% / 59.1% | 88.3% / 82.2% |
| L | 27915 | +0.000099 | 82.7% / 68.3% | 94.2% / 89.4% |

Clustered uncertainty: see cluster_bootstrap.csv (resamples algorithm-size groups).
Algorithm-size breakdown: stratified.csv.
Mean relative degradation is an average of per-trial ratios, not the ratio of the two mean TVDs.
This report does not re-run source simulations or alter the original RQ1 outputs.
