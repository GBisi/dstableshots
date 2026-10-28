"""Isolated RQ1 follow-up controls. These do not change the frozen RQ1 policies."""
from __future__ import annotations
import numpy as np
from .rq1_core import BATCH, LOOKBACK, PATIENCE, PILOT_SHOTS, Detector, capacities, _merge
from .rq0_core import estimate_all

def monitoring_only_h(streams, cap, epsilon=.005, *, merger="uniform",
                      patience=PATIENCE, batch=BATCH, pilot=PILOT_SHOTS,
                      lookback=LOOKBACK, outcomes=None):
    """Monitor every local estimate without pausing. Stop on global OR all-local stability.

    This isolates the effect of the hierarchical stop predicate from selective
    local suspension. Unused slots are never reallocated.
    """
    if merger not in ("uniform", "consensus_frozen"):
        raise ValueError("Unknown merger")
    if batch <= 0 or pilot <= 0 or pilot % batch or patience <= 0 or lookback <= 0:
        raise ValueError("Invalid detector settings")
    m = len(streams)
    if m < 2:
        raise ValueError("At least two devices required")
    limits = capacities(cap, m)
    if np.any(limits < pilot) or any(len(s) < lim for s, lim in zip(streams, limits)):
        raise ValueError("Insufficient source streams")
    k = outcomes or max(int(s.max(initial=0)) for s in streams) + 1
    counts = np.zeros((m,k), dtype=np.int64)
    taken = np.zeros(m, dtype=np.int64)
    weights = np.full(m, 1/m)
    local = [Detector(epsilon, lookback, patience) for _ in streams]
    global_detector = Detector(epsilon, lookback, patience)
    reason = "cap"
    for step in range(int(np.max((limits + batch - 1)//batch))):
        changed = False
        for j,s in enumerate(streams):
            add = min(batch, int(limits[j] - taken[j]))
            if add <= 0: continue
            np.add.at(counts[j], s[taken[j]:taken[j]+add], 1)
            taken[j] += add
            changed = True
        if not changed: break
        if int(taken.min()) < pilot: continue
        if step == pilot//batch-1 and merger == "consensus_frozen":
            weights = estimate_all(counts)["consensus"][1]
        current = _merge(counts, taken, weights)
        locally_stable = [det.update(counts[j]/taken[j])
                          for j,det in enumerate(local)]
        globally_stable = global_detector.update(current)
        if globally_stable:
            reason = "global_stable"; break
        if all(locally_stable):
            reason = "all_local_stable"; break
    return dict(estimate=_merge(counts,taken,weights), shots=int(taken.sum()),
                per_device_shots=taken.copy(), weights=weights.copy(),
                stop_reason=reason, local_stopped=sum(d.fired for d in local),
                global_delta=global_detector.last_delta)

def fixed_at_actual_shots(streams, consumed, *, merger="uniform",
                          pilot=PILOT_SHOTS, outcomes=None):
    """Non-oracle fixed equal-slot comparator at an adaptive policy's actual cost.

    Its shot count is chosen *retrospectively* from the adaptive run. It is a
    diagnostic, NOT a deployable baseline with an advance-known budget.
    Frozen consensus uses its own first pilot shots from each QPU.
    """
    m=len(streams)
    limits=capacities(int(consumed),m)
    if np.any(limits < pilot) or any(len(s)<lim for s,lim in zip(streams,limits)):
        raise ValueError("Not enough budget or source data")
    k=outcomes or max(int(s.max(initial=0)) for s in streams)+1
    counts=np.stack([np.bincount(s[:lim],minlength=k)
                     for s,lim in zip(streams,limits)])
    weights=np.full(m,1/m)
    if merger=="consensus_frozen":
        pilots=np.stack([np.bincount(s[:pilot],minlength=k) for s in streams])
        weights=estimate_all(pilots)["consensus"][1]
    elif merger!="uniform":
        raise ValueError("Unknown merger")
    return dict(estimate=_merge(counts,limits,weights), shots=int(limits.sum()),
                per_device_shots=limits, weights=weights)
