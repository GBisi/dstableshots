"""RQ2 post-hoc matched-shot U prefix: exact original scheduling replay."""
import numpy as np
import pytest

from dstableshots.rq0_core import tvd
from dstableshots.rq2_core import simulate_allocation
from dstableshots.rq2_matched_cost import matched_delta, uniform_prefix


@pytest.mark.parametrize("m", [1,2,3,4,6,8])
@pytest.mark.parametrize("merger",["uniform","consensus_frozen"])
@pytest.mark.parametrize("step", [0,1,3,9,27])
def test_static_uniform_prefix_matches_original_scheduler(m,merger,step):
    pilot=200
    B=m*pilot+step*50
    rng=np.random.default_rng(20261109+m+step)
    seq=[rng.integers(0,9,size=B,dtype=np.int32) for _ in range(m)]
    expected=simulate_allocation(seq,B,"static_uniform",merger,
                                 outcomes=9,settings=())["fixed"]
    actual=uniform_prefix(seq,B,merger,outcomes=9)
    assert int(actual["taken"].sum())==B
    np.testing.assert_array_equal(actual["taken"],expected["per_device_shots"])
    np.testing.assert_allclose(actual["weights"],expected["weights"],atol=1e-13)
    np.testing.assert_allclose(actual["estimate"],expected["estimate"],atol=1e-13)


def test_no_more_shots_than_original_stream_and_no_invalid_clock():
    seq=[np.zeros(300,dtype=np.int32),np.ones(300,dtype=np.int32)]
    with pytest.raises(ValueError):
        uniform_prefix(seq,350)
    with pytest.raises(ValueError):
        uniform_prefix(seq,401)
    with pytest.raises(ValueError):
        uniform_prefix(seq,800)
    with pytest.raises(ValueError):
        uniform_prefix(seq,400,merger="oracle")


def test_signed_relative_tolerance_is_computed_against_same_shot_baseline():
    success=matched_delta(.202,.2)
    assert success["delta_tvd"]==pytest.approx(.002)
    assert success["within_relative_1pct"] and success["within_relative_5pct"]
    failure=matched_delta(.215,.2)
    assert not failure["within_relative_1pct"]
    assert not failure["within_relative_5pct"]
    assert matched_delta(0.,0.)["within_relative_1pct"]
    assert not matched_delta(.001,0.)["within_relative_5pct"]
    assert matched_delta(.19,.2)["within_relative_1pct"]


def test_two_qpu_frozen_consensus_equals_uniform_under_pilot():
    rng=np.random.default_rng(12)
    seq=[rng.integers(0,4,size=1000,dtype=np.int32) for _ in range(2)]
    u=uniform_prefix(seq,1000,"uniform",outcomes=4)
    c=uniform_prefix(seq,1000,"consensus_frozen",outcomes=4)
    np.testing.assert_allclose(c["weights"],[.5,.5],atol=1e-13)
    assert tvd(u["estimate"],c["estimate"])==pytest.approx(0,abs=1e-13)
