"""Pure policy primitives for retrospective paper gaps G1, G3 and G4.

No current-circuit ideal probabilities enter any deployable decision.
Original RQ0/RQ1/RQ2 frozen implementations are not modified.
"""
from __future__ import annotations

import numpy as np

from .rq0_core import estimate_all, tvd
from .rq1_core import Detector, capacities


def pilot_medoid(streams, *, pilot=200):
    """Choose the QPU most similar to other QPUs' empirical pilots.

    Uses the same target-circuit pilots that are charged to total cost.
    Ties go to the lowest index; with exactly two QPUs, both have identical
    scores, so selection cannot infer reliability from pairwise agreement.
    """
    if len(streams)<2 or pilot<1 or any(len(x)<pilot for x in streams):
        raise ValueError("Invalid counted pilot streams")
    k=max(int(s[:pilot].max(initial=0)) for s in streams)+1
    p=np.stack([np.bincount(s[:pilot],minlength=k)/pilot
                for s in streams])
    m=len(streams)
    other=(p.sum(axis=0)[None,:]-p)/(m-1)
    distances=.5*np.abs(p-other).sum(axis=1)
    return int(np.argmin(distances))


def selected_single(streams, selected, budget, *, pilot_all=False,
                    pilot=200, outcomes=None):
    """Fixed-B single estimator, optionally selecting using all-QPU pilots.

    Counting rule when pilot_all: (M-1)*pilot shots on other QPUs are
    charged, plus B-(M-1)*pilot on selected device (including own pilot).
    """
    m=len(streams)
    if not 0<=selected<m or budget<1 or any(len(s)<budget for s in streams):
        raise ValueError("Invalid selected index or source stream")
    spent_other=(m-1)*pilot if pilot_all else 0
    keep=budget-spent_other
    if keep<pilot if pilot_all else keep<1:
        raise ValueError("Insufficient cost for counted selection pilots")
    k=(outcomes if outcomes is not None else
       max(int(s.max(initial=0)) for s in streams)+1)
    counts=np.bincount(streams[selected][:keep],minlength=k)
    estimate=counts/keep
    return dict(estimate=estimate,shots=keep+spent_other,
                estimator_shots=keep,selection_shots=spent_other,
                chosen=selected)


def fixed_merge(streams,budget,merger="uniform",*,pilot=200,
                outcomes=None):
    """Original RQ1-E fixed equal allocation with pilot-frozen weights."""
    if len(streams)<2:
        raise ValueError("Need multiple devices")
    m=len(streams)
    taken=capacities(budget,m)
    if np.any(taken<pilot) or any(len(s)<int(n)
                                for s,n in zip(streams,taken)):
        raise ValueError("Source does not permit RQ1-E fixed cap")
    k=(outcomes if outcomes is not None else
       max(int(s.max(initial=0)) for s in streams)+1)
    counts=np.stack([np.bincount(s[:int(n)],minlength=k)
                     for s,n in zip(streams,taken)])
    if merger=="uniform":
        weights=np.full(m,1/m)
    elif merger=="consensus_frozen":
        pilots=np.stack([np.bincount(s[:pilot],minlength=k)
                         for s in streams])
        weights=estimate_all(pilots)["consensus"][1]
    else:
        raise ValueError("Invalid frozen merger")
    return dict(estimate=weights@(counts/taken[:,None]),
                shots=int(taken.sum()),per_device_shots=taken,
                weights=weights,stop_reason="cap")


def simulate_global_total_clock(
    streams,budget,epsilon=.005,merger="uniform",*,check_interval=200,
    batch=50,pilot=200,lookback=3,patience=3,outcomes=None):
    """RQ1-E G with exactly the same slots but a common TOTAL-shot clock.

    After counted pilots, allocate 50-shot batches in cyclic QPU order.
    Take global snapshots at pilot_total + k*check_interval. Never
    reallocate skipped slots or change frozen weights. At M=4, B=40000
    and check_interval=200 this is identical to original RQ1-E G.
    """
    m=len(streams)
    if (m<2 or batch<1 or pilot<1 or pilot%batch
        or check_interval<batch or check_interval%batch
        or budget%m!=0 or (budget//m)%batch
        or budget<m*pilot or
        any(len(s)<budget//m for s in streams)):
        raise ValueError("Invalid equal-batch global clock experiment")
    k=(outcomes if outcomes is not None else
       max(int(s.max(initial=0)) for s in streams)+1)
    counts=np.stack([np.bincount(s[:pilot],minlength=k)
                     for s in streams]).astype(np.int64)
    taken=np.full(m,pilot,dtype=np.int64)
    if merger=="uniform":
        weights=np.full(m,1/m)
    elif merger=="consensus_frozen":
        weights=estimate_all(counts)["consensus"][1]
    else:
        raise ValueError("Invalid frozen merger")
    det=Detector(epsilon,lookback,patience)
    det.update(weights@(counts/taken[:,None]))
    total=m*pilot
    next_check=total+check_interval
    j=0
    reason="cap"
    capacity=budget//m
    while total<budget:
        if taken[j]+batch>capacity:
            raise AssertionError("Unexpected uneven per-device capacity")
        counts[j]+=np.bincount(streams[j][taken[j]:taken[j]+batch],
                               minlength=k)
        taken[j]+=batch
        total+=batch
        j=(j+1)%m
        if total==next_check:
            current=weights@(counts/taken[:,None])
            if det.update(current):
                reason="global_stable"
                break
            next_check+=check_interval
    return dict(estimate=weights@(counts/taken[:,None]),
                shots=total,per_device_shots=taken.copy(),
                weights=weights.copy(),stop_reason=reason,
                global_delta=det.last_delta)


def source_histogram_perturbation(counts,rng):
    """Multinomial bootstrap of the original finite 100k-shot histogram.

    Preserves observed-support zero cells. Source uncertainty beyond
    observed support, hardware drift and model misspecification are NOT
    represented by this plug-in bootstrap.
    """
    a=np.asarray(counts)
    if a.ndim!=1 or np.any(a<0) or not np.all(np.isfinite(a)):
        raise ValueError("Invalid source counts")
    n=int(a.sum())
    if n<1:
        raise ValueError("Empty source histogram")
    return rng.multinomial(n,a/n)


def paired_rq0_merge_error(sampled_counts,ideal):
    """Both RQ0 estimators see exactly the same source-sampled counts."""
    if sampled_counts.shape[1]!=len(ideal):
        raise ValueError("Distribution support mismatch")
    est=estimate_all(sampled_counts)
    uniform=tvd(est["uniform"][0],ideal)
    consensus=tvd(est["consensus"][0],ideal)
    return dict(uniform_tvd=uniform,consensus_tvd=consensus,
                consensus_minus_uniform=consensus-uniform)
