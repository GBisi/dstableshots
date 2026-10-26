"""Additional causal checks for paused QPU state and unused shot slots."""
import numpy as np
from dstableshots.rq1_core import simulate_distributed

def test_hierarchical_pausing_does_not_redistribute_slots():
    stable=np.zeros(2200,dtype=np.int32)
    changing=np.concatenate([np.full(50,i%2,dtype=np.int32) for i in range(44)])
    local=simulate_distributed([stable,changing],4000,.00001,"L",outcomes=2)
    global_only=simulate_distributed([stable,changing],4000,.00001,"G",outcomes=2)
    hierarchical=simulate_distributed([stable,changing],4000,.00001,"H",outcomes=2)
    assert np.array_equal(local["per_device_shots"],[450,2000])
    assert np.array_equal(hierarchical["per_device_shots"],[450,2000])
    assert global_only["shots"]==4000
    assert local["shots"]==hierarchical["shots"]==2450
    assert hierarchical["stop_reason"]=="cap"
    assert hierarchical["local_stopped"]==1
    # Paused device still contributes to the final fixed-weight estimator.
    assert hierarchical["estimate"][0] > 0.5
    assert np.allclose(hierarchical["weights"],[0.5,0.5])
