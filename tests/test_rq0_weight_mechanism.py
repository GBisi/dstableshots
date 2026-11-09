"""RQ0 weight mechanism regression tests: exact pairing and no ideal leakage."""
from __future__ import annotations

import csv
import gzip
from pathlib import Path

import pytest

from dstableshots.rq0_weight_mechanism import (
    Scenario, compute_mechanism, read_scenarios, MechanismSummary,
    Outcome, cluster_bootstrap,
)


def sample(weights=(.7,.2,.1),quality=(.05,.25,.65),
           uniform=.25, consensus=.10):
    return Scenario(
        split="test",algorithm="bv",qubits=4,seed=0,
        subset="FakeAachen+FakeFez+FakeKyoto",
        allocation="equal",budget=40000,repeat=0,
        weights=tuple(weights),source_errors=tuple(quality),
        uniform_tvd=uniform,consensus_tvd=consensus,robust_tvd=.175,
    )


def test_correct_alignment_and_effective_backend_count():
    x=compute_mechanism(sample())
    assert x["gain"] == pytest.approx(.15)
    assert x["offline_quality_preference"]>0
    assert x["effective_qpus"] < 3
    assert x["pair_compared"] == 3
    assert x["pair_correct"] == 3
    assert x["top_eligible"] == 1
    assert x["top_correct"] == 1
    stats=MechanismSummary()
    stats.consume(sample())
    assert stats.n==1
    key=("test","equal",40000,3)
    assert stats.overall[key].export()["mean_consensus_gain_tvd"] == pytest.approx(.15)


def test_wrong_weight_quality_alignment_and_harm():
    x=compute_mechanism(sample(weights=(.1,.2,.7),
                               uniform=.25,consensus=.4))
    assert x["harmful"]
    assert x["gain"] == pytest.approx(-.15)
    assert x["offline_quality_preference"]<0
    assert x["pair_correct"] == 0
    assert x["top_correct"] == 0


def test_two_qpu_consensus_is_uninformative_about_quality():
    s=Scenario("test","bv",4,0,"FakeAachen+FakeFez","equal",40000,0,
               (.5,.5),(.1,.8),.3,.3,.3)
    x=compute_mechanism(s)
    assert x["gain"]==0
    assert x["top_eligible"]==0
    assert x["pair_compared"]==0
    assert x["effective_qpus"] == pytest.approx(2)


def make_fixture(path:Path, *,include_robust=True):
    fields=("split","algorithm","qubits","dataset_seed","subset",
            "subset_size","allocation","budget","repeat","policy",
            "ideal_tvd","pooled_ideal_tvd","weights")
    common=dict(split="test",algorithm="bv",qubits=4,dataset_seed=0)
    with gzip.open(path,"wt",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        for backend,error in (("FakeAachen",.05),("FakeFez",.25),
                              ("FakeKyoto",.65)):
            writer.writerow(dict(common,subset=backend,subset_size=1,
                                 allocation="single",budget=100000,repeat=0,
                                 policy="single",ideal_tvd=error,
                                 pooled_ideal_tvd="",weights="1"))
        methods=[
            ("uniform",".333333333;.333333333;.333333333",.25),
            ("pool",".333333333;.333333333;.333333333",.25),
            ("consensus",".7;.2;.1",.10),
        ]
        if include_robust:
            methods.append(
                ("robust_consensus",".5166666667;.2666666667;.2166666667",.175)
            )
        for policy,w,error in methods:
            writer.writerow(dict(
                common,subset="FakeAachen+FakeFez+FakeKyoto",subset_size=3,
                allocation="equal",budget=40000,repeat=0,policy=policy,
                ideal_tvd=error,pooled_ideal_tvd="",weights=w
            ))


def test_archive_weights_use_100k_offline_source_reference(tmp_path):
    p=tmp_path/"observations.csv.gz"
    make_fixture(p)
    rows=list(read_scenarios(p,expected_full=False))
    assert len(rows)==1
    s=rows[0]
    assert s.weights==(.7,.2,.1)
    assert s.source_errors==(.05,.25,.65)
    assert s.uniform_tvd==.25
    assert compute_mechanism(s)["pair_correct"]==3


def test_unpaired_raw_methods_fail(tmp_path):
    p=tmp_path/"observations.csv.gz"
    make_fixture(p,include_robust=False)
    with pytest.raises(ValueError,match="Missing policies"):
        list(read_scenarios(p,expected_full=False))


def test_cannot_label_fixture_as_complete_full_data(tmp_path):
    p=tmp_path/"observations.csv.gz"
    make_fixture(p)
    with pytest.raises(ValueError,match="Missing source controls"):
        list(read_scenarios(p,expected_full=True))


def test_two_qpu_equal_consensus_identity_enforced(tmp_path):
    p=tmp_path/"observations.csv.gz"
    fields=("split","algorithm","qubits","dataset_seed","subset",
            "subset_size","allocation","budget","repeat","policy",
            "ideal_tvd","pooled_ideal_tvd","weights")
    common=dict(split="test",algorithm="qft",qubits=4,dataset_seed=0)
    with gzip.open(p,"wt",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader()
        for name in ("FakeAachen","FakeFez"):
            w.writerow(dict(common,subset=name,subset_size=1,
                            allocation="single",budget=100000,repeat=0,
                            policy="single",ideal_tvd=.2,weights="1"))
        for method,weights in (
            ("uniform","0.5;0.5"),("pool","0.5;0.5"),
            ("consensus","0.7;0.3"),("robust_consensus","0.6;0.4")
        ):
            w.writerow(dict(common,subset="FakeAachen+FakeFez",
                            subset_size=2,allocation="equal",budget=40000,
                            repeat=0,policy=method,ideal_tvd=.25,
                            weights=weights))
    with pytest.raises(ValueError,match="Two-QPU symmetry"):
        list(read_scenarios(p,expected_full=False))



def test_workload_cluster_bootstrap_uses_group_means_not_shots():
    a=Outcome()
    b=Outcome()
    for _ in range(10):
        a.add(compute_mechanism(sample(uniform=.2,consensus=.1)))
    b.add(compute_mechanism(sample(uniform=.3,consensus=.4)))
    effect=cluster_bootstrap([a,b],metric="gain",bootstraps=100,seed=5)
    assert effect["n_clusters"]==2
    assert effect["mean"]==pytest.approx((10*.1-.1)/11)
    assert effect["ci95_low"]<=effect["mean"]<=effect["ci95_high"]
    assert cluster_bootstrap([a],metric="gain") is None
