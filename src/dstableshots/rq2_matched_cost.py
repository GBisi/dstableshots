"""Post-hoc matched-executed-shot RQ2 baseline; original RQ2 code is unchanged.

A static-uniform prefix at the exact realized total shots of a stopping
policy is an offline comparison, not a policy decision or new physical run.
The source is the same archived empirical noisy histogram, conditional iid
resampling with the same replay seed.
"""
from __future__ import annotations

import numpy as np

from .rq0_core import estimate_all


def uniform_prefix(streams, total_shots, merger="uniform", *,
                   pilot=200, batch=50, outcomes=None):
    """Return frozen-weight uniform-prefix estimate and per-device ledger.

    Pilot is counted; one 50-shot post-pilot batch is assigned to device
    0,1,...,m-1 cyclically. This matches RQ2 static_uniform exactly.
    """
    m=len(streams)
    if not 1<=m<=8 or batch<1 or pilot<1 or pilot%batch:
        raise ValueError("Invalid static-uniform replay parameters")
    if total_shots<m*pilot or (total_shots-m*pilot)%batch:
        raise ValueError("Requested shot count does not align with pilot+batch")
    steps=(total_shots-m*pilot)//batch
    loops,remainder=divmod(steps,m)
    taken=np.asarray([pilot+batch*(loops+int(i<remainder))
                      for i in range(m)],dtype=np.int64)
    if any(len(s)<int(n) for s,n in zip(streams,taken)):
        raise ValueError("Insufficient original replay stream for prefix")
    k=outcomes if outcomes is not None else max(
        int(x.max(initial=0)) for x in streams)+1
    if k<1:
        raise ValueError("Outcome count must be positive")
    pilot_counts=np.stack([
        np.bincount(s[:pilot],minlength=k) for s in streams])
    if merger=="uniform" or m==1:
        weights=np.full(m,1.0/m)
    elif merger=="consensus_frozen":
        weights=estimate_all(pilot_counts)["consensus"][1]
    else:
        raise ValueError("Unsupported frozen merger")
    prefix=np.stack([
        np.bincount(s[:int(n)],minlength=k) for s,n in zip(streams,taken)])
    estimate=weights@(prefix/taken[:,None])
    assert int(taken.sum())==total_shots
    return dict(estimate=estimate,taken=taken,weights=weights)


def matched_delta(policy_tvd, uniform_prefix_tvd):
    """Signed additional ideal TVD at identical actual shot count."""
    d=float(policy_tvd)-float(uniform_prefix_tvd)
    ref=float(uniform_prefix_tvd)
    if not 0<=ref<=1 or not 0<=float(policy_tvd)<=1:
        raise ValueError("Invalid ideal-reference TVD")
    return dict(delta_tvd=d,within_relative_1pct=d<=.01*ref+1e-12,
                within_relative_5pct=d<=.05*ref+1e-12)
