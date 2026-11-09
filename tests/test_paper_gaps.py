"""Focused safeguards for the three retrospective paper-gap follow-ups."""
from __future__ import annotations

import csv
import gzip

import numpy as np
import pytest

from dstableshots.paper_gap_core import (
    fixed_merge, paired_rq0_merge_error, pilot_medoid, selected_single,
    simulate_global_total_clock, source_histogram_perturbation,
)
from dstableshots.paper_gap_scoring import (
    corrected_split, score_g1, score_g3, score_g4, subsets_for_gap,
    training_ranks,
)
from dstableshots.rq0_core import tvd
from dstableshots.rq1_core import simulate_distributed
from dstableshots.rq0_data import NOISY_BACKENDS


def toy_source():
    base=np.array([
        [80000,15000,5000,0],
        [50000,25000,25000,0],
        [10000,85000,5000,0],
        [25000,40000,35000,0],
        [70000,10000,20000,0],
        [40000,35000,25000,0],
        [75000,10000,15000,0],
        [10000,10000,80000,0],
    ],dtype=np.int64)
    noisy=dict(zip(NOISY_BACKENDS,base))
    return ({i:noisy for i in range(5)},
            {i:np.array([.6,.3,.1,0.]) for i in range(5)},
            {})


def test_pilot_medoid_and_accounted_cost():
    a=np.zeros(2000,dtype=np.int32)
    b=np.r_[np.zeros(150,dtype=np.int32),
              np.ones(50,dtype=np.int32),
              np.zeros(1800,dtype=np.int32)]
    c=np.ones(2000,dtype=np.int32)
    seq=[a,b,c]
    assert pilot_medoid(seq)==1
    result=selected_single(seq,1,1000,pilot_all=True,outcomes=2)
    assert result["shots"]==1000
    assert result["estimator_shots"]==600
    assert result["selection_shots"]==400
    np.testing.assert_allclose(result["estimate"].sum(),1.)


def test_two_qpu_pilot_agreement_is_uninformative():
    seq=[np.zeros(1000,dtype=np.int32),
         np.ones(1000,dtype=np.int32)]
    assert pilot_medoid(seq)==0


def test_global_200_clock_exactly_matches_original_for_four_qpus():
    rng=np.random.default_rng(20261109)
    streams=[rng.integers(0,4,size=4000,dtype=np.int32)
             for _ in range(4)]
    for merger in ("uniform","consensus_frozen"):
        for eps in (.005,.05,.3):
            original=simulate_distributed(
                streams,4000,eps,"G",merger,outcomes=4)
            matched=simulate_global_total_clock(
                streams,4000,eps,merger,outcomes=4,
                check_interval=200)
            assert matched["shots"]==original["shots"]
            np.testing.assert_array_equal(
                matched["per_device_shots"],
                original["per_device_shots"])
            np.testing.assert_allclose(
                matched["estimate"],original["estimate"],atol=1e-13)
            np.testing.assert_allclose(
                matched["weights"],original["weights"],atol=1e-13)


@pytest.mark.parametrize("m",[2,4,8])
def test_common_clock_and_fixed_budget_shot_invariants(m):
    seq=[np.full(4000,j%4,dtype=np.int32) for j in range(m)]
    for merger in ("uniform","consensus_frozen"):
        f=fixed_merge(seq,4000,merger,outcomes=4)
        a=simulate_global_total_clock(
            seq,4000,.005,merger,outcomes=4)
        assert f["shots"]==4000
        assert m*200<=a["shots"]<=4000
        assert int(a["per_device_shots"].sum())==a["shots"]
        assert np.isclose(a["weights"].sum(),1)
        assert np.isclose(a["estimate"].sum(),1)
        assert a["shots"]%200==0 or a["shots"]==4000


def test_source_histogram_bootstrap_preserves_observed_support():
    orig=np.array([90000,10000,0,0],dtype=np.int64)
    a=source_histogram_perturbation(orig,np.random.default_rng(42))
    b=source_histogram_perturbation(orig,np.random.default_rng(42))
    np.testing.assert_array_equal(a,b)
    assert a.sum()==100000
    assert np.all(a[2:]==0)
    p=np.array([.5,.5,0,0])
    raw=np.stack([orig,[30000,70000,0,0]])
    out=paired_rq0_merge_error(raw,p)
    assert out["consensus_minus_uniform"]==pytest.approx(0,abs=1e-12)


def test_deterministic_subset_plan_and_no_oracle_selection():
    for m in ("g1","g3","g4"):
        assert subsets_for_gap(m,"ae",4)==subsets_for_gap(m,"ae",4)
    assert len(subsets_for_gap("g1","ae",5))==71
    assert len(subsets_for_gap("g3","ae",4))==2
    assert len(subsets_for_gap("g4","ae",4))==9
    assert all(len(s) in (2,4,8)
               for s in subsets_for_gap("g4","ae",4))
    assert corrected_split("ae",4)=="validation"
    assert corrected_split("ae",5)=="test"


def test_validation_training_ignores_test_ideal(monkeypatch):
    import dstableshots.paper_gap_scoring as scoring
    requested=[]
    counts,ideals,info=toy_source()
    def mocked(_dataset,group,**kwargs):
        requested.append((group["algorithm"],group["size"]))
        return counts,ideals,info
    monkeypatch.setattr(scoring,"references_and_counts",mocked)
    data=[dict(algorithm="ae",size=4),dict(algorithm="ae",size=5)]
    prior=training_ranks(None,data)
    assert requested==[("ae",4)]
    assert prior["training_workload_count"]==1
    assert min(prior["global_scores"],key=prior["global_scores"].get)=="FakeFez"


def test_all_three_scorers_on_source_fixture(monkeypatch,tmp_path):
    import dstableshots.paper_gap_scoring as scoring
    data=toy_source()
    monkeypatch.setattr(scoring,"references_and_counts",
                        lambda *args,**kwargs:data)
    prior={
        "global_scores":{q:float(i) for i,q in enumerate(sorted(NOISY_BACKENDS))},
        "family_scores":{"ae":{q:float(i) for i,q in enumerate(sorted(NOISY_BACKENDS))}},
    }
    g1=tmp_path/"g1.csv.gz"
    n=score_g1(1,dict(algorithm="ae",size=5),tmp_path,prior,g1,
               budget=1600,repeats=1)
    assert n==5*71*2
    with gzip.open(g1,"rt",newline="") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==n
    assert all(int(r["single_pilot_estimator_shots"])+
               (int(r["subset_size"])-1)*200==1600 for r in rows)
    assert all(r["split"]=="test" for r in rows)

    g4=tmp_path/"g4.csv.gz"
    n=score_g4(0,dict(algorithm="ae",size=4),tmp_path,g4,
               budget=4000,repeats=1)
    assert n==5*9*2
    with gzip.open(g4,"rt",newline="") as f:
        rows=list(csv.DictReader(f))
    assert all(int(r["harmonized_g_shots"])<=4000 for r in rows)
    assert all(float(r["harmonized_minus_original_tvd"])==pytest.approx(0,abs=1e-12)
               for r in rows if int(r["subset_size"])==4)

    g3=tmp_path/"g3.csv.gz"
    n=score_g3(0,dict(algorithm="ae",size=4),tmp_path,g3,
               budget=4000,outer=2,inner=1)
    assert n==5*2*1*2
    with gzip.open(g3,"rt",newline="") as f:
        rows=list(csv.DictReader(f))
    assert all(np.isfinite(float(r["consensus_minus_uniform"])) for r in rows)

    import json
    from dstableshots.paper_gap_report import summarize
    for mode,index,source in (("g1",1,g1),("g3",0,g3),("g4",0,g4)):
        output=tmp_path/("report-"+mode)
        meta=summarize(mode,[(index,source)],output,draws=20)
        assert meta["status"]=="partial"
        assert json.loads((output/"analysis_manifest.json").read_text())["status"]=="partial"
        assert "partial smoke" in (output/"REPORT.md").read_text()
    with (tmp_path/"report-g1"/"absolute_ideal_tvd.csv").open(newline="") as f:
        absolute=list(csv.DictReader(f))
    assert any(r["policy"]=="distributed_fixed" and r["subset_size"]=="4"
               for r in absolute)
    with (tmp_path/"report-g3"/"source_bootstrap.csv").open(newline="") as f:
        bootstrap=list(csv.DictReader(f))
    assert bootstrap and all(int(r["outer_resamples"])==2 and
                             int(r["inner_replays"])==1 for r in bootstrap)
    with (tmp_path/"report-g4"/"clock_sensitivity.csv").open(newline="") as f:
        clocks=list(csv.DictReader(f))
    assert any(r["metric"]=="harmonized_minus_original_shots" for r in clocks)
