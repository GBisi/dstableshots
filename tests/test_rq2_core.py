"""RQ2 invariants, not claims of source-data experimental success."""
import numpy as np
import pytest

from dstableshots.rq0_core import estimate_all
from dstableshots.rq2_core import POLICIES, simulate_allocation
from scripts.run_rq2 import all_subsets


def streams(seed=123,m=4,shots=10000,k=8):
    rng=np.random.default_rng(seed)
    return [rng.choice(k,size=shots,p=rng.dirichlet(np.ones(k)))
            .astype(np.int32) for _ in range(m)]


def test_all_255_nonempty_subsets_exactly_once():
    s=all_subsets(tuple("ABCDEFGH"))
    assert len(s)==255
    assert sum(len(x)==1 for x in s)==8
    assert sum(len(x)>=2 for x in s)==247
    assert len(set(s))==255
    assert len(all_subsets(("A","B","C","D")))==15


@pytest.mark.parametrize("policy",POLICIES)
@pytest.mark.parametrize("merger",("uniform","consensus_frozen"))
def test_exact_fixed_horizon_shot_ledger_and_frozen_weights(policy,merger):
    seq=streams()
    out=simulate_allocation(seq,10000,policy,merger,outcomes=8,record_trace=True)
    f=out["fixed"]
    assert f["shots"]==10000
    assert int(f["per_device_shots"].sum())==10000
    assert int(f["per_device_shots"].min())>=250
    assert len(out["decisions"])==(10000-4*200)//50
    assert np.isclose(f["estimate"].sum(),1)
    assert np.isclose(f["weights"].sum(),1)
    pilot=np.stack([np.bincount(s[:200],minlength=8) for s in seq])
    expected=(np.full(4,.25) if merger=="uniform"
              else estimate_all(pilot)["consensus"][1])
    np.testing.assert_allclose(f["weights"],expected,atol=1e-14)


@pytest.mark.parametrize("policy",POLICIES)
def test_equal_global_shot_checkpoints_and_policy_reproducibility(policy):
    seq=[np.zeros(10000,dtype=np.int32) for _ in range(3)]
    opts=dict(settings=((.005,3),(.005,5)),outcomes=4,
              record_trace=True)
    a=simulate_allocation(seq,10000,policy,**opts)
    b=simulate_allocation(seq,10000,policy,**opts)
    assert a["decisions"]==b["decisions"]
    assert a["fixed"]["trace_sha256"]==b["fixed"]["trace_sha256"]
    assert a["fixed"]["shots"]==10000
    assert a["global_stopping"][(.005,3)]["shots"]==1600
    assert a["global_stopping"][(.005,5)]["shots"]==2000
    for r in a["global_stopping"].values():
        assert r["check_total_shots"]==r["shots"]
        assert (r["shots"]-3*200)%200==0
        assert int(r["per_device_shots"].sum())==r["shots"]
        assert int(r["per_device_shots"].min())>=200


def test_2qpu_pilot_consensus_equals_uniform():
    seq=streams(m=2)
    u=simulate_allocation(seq,10000,"static_uniform","uniform",outcomes=8)
    c=simulate_allocation(seq,10000,"static_uniform","consensus_frozen",outcomes=8)
    np.testing.assert_allclose(c["fixed"]["weights"],[.5,.5],atol=1e-14)
    np.testing.assert_allclose(c["fixed"]["estimate"],u["fixed"]["estimate"],atol=1e-14)


def test_source_too_short_and_bad_detector_clock():
    seq=streams(shots=2000)
    with pytest.raises(ValueError):
        simulate_allocation(seq,10000,"static_uniform")
    with pytest.raises(ValueError):
        simulate_allocation(streams(),10000,"static_uniform",check_interval=125)


def test_singleton_allocation_control():
    x=simulate_allocation([np.zeros(10000,dtype=np.int32)],10000,
                          "static_uniform","consensus_frozen",outcomes=2)
    assert x["fixed"]["shots"]==10000
    assert x["fixed"]["per_device_shots"].tolist()==[10000]
    assert x["fixed"]["weights"].tolist()==[1.]
