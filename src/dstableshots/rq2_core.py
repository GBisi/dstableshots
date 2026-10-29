"""RQ2 causal shot allocation: one 50-shot batch per decision.

Experiment A and all global-stop detector settings share one allocation
trajectory. No ideal distribution enters this module.
"""
from collections import deque
from hashlib import sha256

import numpy as np

from .rq0_core import estimate_all, tvd
from .rq1_core import Detector

POLICIES = ("static_uniform", "static_pilot", "DSS_HA", "VAR_HA")
MERGERS = ("uniform", "consensus_frozen")


def _estimate(counts, taken, weights):
    return weights @ (counts / taken[:, None])


def _shares(counts, weights):
    p = counts / counts.sum(axis=1)[:, None]
    variance = np.maximum(1. - (p*p).sum(axis=1), 1e-4)
    values = weights * np.sqrt(variance)
    return values / values.sum()


def _choose(policy, counts, taken, pilot, weights, shares, histories,
            decision, ceiling, batch):
    m = len(taken)
    left = (ceiling - int(taken.sum())) // batch
    minimum = max(pilot, int(np.floor(.10*ceiling/m/batch))*batch)
    deficit = np.maximum(0, (minimum-taken+batch-1)//batch)
    if int(deficit.sum()) > left:
        raise AssertionError("Cannot meet per-QPU final shot floor")
    if int(deficit.sum()) == left and deficit.any():
        return int(np.flatnonzero(deficit)[0])
    if policy == "static_uniform":
        return decision % m
    if policy == "static_pilot":
        added = taken - pilot
        return int(np.argmax(shares*(int(added.sum())+batch) - added))
    if decision % (4*m) == 4*m-1:
        return int(np.argmin(taken))  # same exploration frequency for HA/VAR
    if policy == "DSS_HA":
        change = np.array([
            tvd(h[-1],h[0]) if len(h)==4 else .05 for h in histories
        ])
        return int(np.argmax(weights*(change+1e-4)/np.sqrt(taken)))
    if policy == "VAR_HA":
        p = counts / taken[:, None]
        variability = np.maximum(1.-(p*p).sum(axis=1), 1e-4)
        gain = weights**2 * variability * (1./taken - 1./(taken+batch))
        return int(np.argmax(gain))
    raise ValueError("Unrecognized allocation policy")


def simulate_allocation(streams, ceiling, policy, merger="uniform", *,
                        settings=((.005,3),(.005,5),(.01,3),(.01,5)),
                        outcomes=None, pilot=200, batch=50,
                        check_interval=200, lookback=3, record_trace=False):
    """Fixed-shot and global-stop outcomes sharing exactly the same shot stream."""
    if policy not in POLICIES or merger not in MERGERS:
        raise ValueError("Unknown policy or merger")
    m = len(streams)
    if (m < 1 or batch<=0 or pilot<1 or pilot%batch or ceiling%batch
            or ceiling<m*pilot or check_interval<1
            or check_interval%batch or any(len(x)<ceiling for x in streams)):
        raise ValueError("Invalid source streams, budget or detector clock")
    configs=tuple(settings)
    if (len(set(configs))!=len(configs)
            or any(e<=0 or p<1 for e,p in configs)):
        raise ValueError("Invalid detector settings")
    k=outcomes if outcomes is not None else max(
        int(s.max(initial=0)) for s in streams)+1
    counts=np.stack([np.bincount(s[:pilot],minlength=k)
                     for s in streams]).astype(np.int64)
    taken=np.full(m,pilot,dtype=np.int64)
    weights=(estimate_all(counts)["consensus"][1]
             if merger=="consensus_frozen" and m>1
             else np.full(m,1./m))
    shares=_shares(counts,weights)
    histories=[deque([counts[j]/pilot],maxlen=4) for j in range(m)]
    detectors={config:Detector(config[0],lookback,config[1])
               for config in configs}
    initial=_estimate(counts,taken,weights)
    for detector in detectors.values():
        detector.update(initial)  # common total-shot pilot checkpoint
    snapshots={}
    total=int(taken.sum()); next_check=total+check_interval
    digest=sha256()
    digest.update(f"pilots={pilot},m={m};".encode())
    trace=[] if record_trace else None

    def snapshot(reason,checkpoint):
        return {"shots":int(taken.sum()),"estimate":_estimate(counts,taken,weights),
                "per_device_shots":taken.copy(),"weights":weights.copy(),
                "stop_reason":reason,"check_total_shots":checkpoint,
                "trace_sha256":digest.hexdigest()}

    decision=0
    while total<ceiling:
        j=_choose(policy,counts,taken,pilot,weights,shares,histories,
                  decision,ceiling,batch)
        start=int(taken[j]); end=start+batch
        counts[j]+=np.bincount(streams[j][start:end],minlength=k)
        taken[j]=end
        histories[j].append(counts[j]/taken[j])
        total+=batch;decision+=1
        digest.update(bytes([j]))
        if trace is not None:trace.append(j)
        if total==next_check:
            current=_estimate(counts,taken,weights)
            for config,detector in detectors.items():
                if config not in snapshots and detector.update(current):
                    snapshots[config]=snapshot("global_stable",total)
            next_check+=check_interval

    minimum=max(pilot,int(np.floor(.10*ceiling/m/batch))*batch)
    if int(taken.sum())!=ceiling or np.any(taken<minimum):
        raise AssertionError("Final shot accounting or quota failed")
    fixed=snapshot("cap",None)
    for config in configs:
        if config not in snapshots:snapshots[config]=fixed.copy()
    return {"fixed":fixed,"global_stopping":snapshots,"decisions":trace}
