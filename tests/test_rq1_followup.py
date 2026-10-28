import numpy as np
from dstableshots.rq1_core import simulate_distributed
from dstableshots.rq1_followup import monitoring_only_h, fixed_at_actual_shots

def test_monitor_only_does_not_pause_and_matches_global_on_constant_streams():
    streams=[np.zeros(2000,dtype=np.int32) for _ in range(3)]
    x=monitoring_only_h(streams,3000,outcomes=4)
    g=simulate_distributed(streams,3000,.005,"G",outcomes=4)
    assert x["shots"]==g["shots"]
    assert np.array_equal(x["per_device_shots"],g["per_device_shots"])

def test_monitor_only_vs_pausing_on_asymmetric_streams():
    rng=np.random.default_rng(3)
    streams=[np.zeros(10000,dtype=np.int32),rng.integers(0,4,10000,dtype=np.int32)]
    only=monitoring_only_h(streams,10000,epsilon=.005,outcomes=4)
    pause=simulate_distributed(streams,10000,.005,"H",outcomes=4)
    assert only["shots"]<=10000 and pause["shots"]<=10000
    assert only["per_device_shots"][0]>=pause["per_device_shots"][0]
    assert all(x>=200 for x in only["per_device_shots"])

def test_matched_fixed_is_exact_cost_and_not_oracle():
    streams=[np.array([j%4]*2000,dtype=np.int32) for j in range(4)]
    out=fixed_at_actual_shots(streams,1800,merger="consensus_frozen",outcomes=4)
    assert out["shots"]==1800
    assert sum(out["weights"])==1
    assert np.isclose(out["estimate"].sum(),1)
    assert all(out["per_device_shots"]==450)

def test_patience_five_delays_not_necessarily_improves_accuracy():
    streams=[np.zeros(3000,dtype=np.int32) for _ in range(2)]
    p3=monitoring_only_h(streams,4000,patience=3,outcomes=4)
    p5=monitoring_only_h(streams,4000,patience=5,outcomes=4)
    assert p5["shots"]>p3["shots"]
    assert p3["shots"]>=900


def test_monitor_only_identical_to_global_for_fixed_weight_random_streams():
    # Convexity makes all-local stopping logically redundant when weights are fixed.
    for m in (2, 3, 4):
        rng = np.random.default_rng(112 + m)
        streams = [rng.choice(8, size=5000,
                   p=rng.dirichlet(np.ones(8))).astype(np.int32) for _ in range(m)]
        for merger in ("uniform", "consensus_frozen"):
            for patience in (3, 5):
                h = monitoring_only_h(streams, 6000, .005,
                    merger=merger, patience=patience, outcomes=8)
                g = simulate_distributed(streams, 6000, .005, "G", merger,
                    patience=patience, outcomes=8)
                assert h["shots"] == g["shots"]
                assert h["stop_reason"] == g["stop_reason"]
                np.testing.assert_array_equal(h["per_device_shots"], g["per_device_shots"])
                np.testing.assert_allclose(h["estimate"], g["estimate"], rtol=0, atol=1e-15)
