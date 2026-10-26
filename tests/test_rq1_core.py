"""Unit tests for RQ1 causal stopping and shot accounting."""
import numpy as np
from dstableshots.rq1_core import Detector,sample_stream,capacities,simulate_single,simulate_distributed

def test_detector_lookback_patience():
    d=Detector(.005)
    for _ in range(5):
        assert not d.update(np.array([1.,0]))
    assert d.update(np.array([1.,0]))
    assert d.last_delta==0

def test_early_stop_and_shot_budget():
    streams=[np.zeros(800,dtype=np.int32) for _ in range(4)]
    for method in ("F","L","G","H"):
        output=simulate_distributed(streams,2000,.005,method,outcomes=4)
        assert output["shots"]<=2000
        assert output["estimate"].shape==(4,)
        assert output["estimate"][0]==1
        if method=="F": assert output["shots"]==2000
        else: assert output["shots"]<2000

def test_pilot_freeze_and_consensus():
    streams=[np.zeros(800,dtype=np.int32),np.ones(800,dtype=np.int32),np.ones(800,dtype=np.int32)]
    x=simulate_distributed(streams,2000,.005,"H","consensus_frozen",outcomes=4)
    assert np.all(x["per_device_shots"]<=capacities(2000,3))
    assert abs(sum(x["weights"])-1)<1e-10
    assert x["shots"]<=2000
    assert x["shots"]>=600

def test_seed_repeat():
    counts=np.array([940,30,30,0])
    a=sample_stream(counts,150,42)
    assert np.array_equal(a,sample_stream(counts,150,42))
    assert np.max(a)<4

def test_single_stable():
    stream=np.zeros(3000,dtype=np.int32)
    assert simulate_single(stream,2000,.005,True,outcomes=4)["shots"]==300
    assert simulate_single(stream,2000,.005,False,outcomes=4)["shots"]==2000
