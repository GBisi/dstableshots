"""Causal RQ1 batch-by-batch synthetic replay of original StableShots detectors.

Methods: fixed F, independent local L, global G and hierarchical H.
All use precommitted round-robin shot slots, with no redistribution of slots.
"""
from __future__ import annotations
from dataclasses import dataclass
from collections import deque
import numpy as np
from .rq0_core import estimate_all, tvd

BATCH = 50
LOOKBACK = 3
PATIENCE = 3
PILOT_SHOTS = 200
LAMBDA = 5.0

@dataclass
class Detector:
    epsilon: float
    lookback: int = LOOKBACK
    patience: int = PATIENCE
    def __post_init__(self):
        self.snapshots = deque(maxlen=self.lookback+1)
        self.streak = 0
        self.last_delta = None
        self.fired = False

    def update(self, distribution: np.ndarray) -> bool:
        self.snapshots.append(np.array(distribution, copy=True))
        if len(self.snapshots) == self.lookback+1:
            self.last_delta = tvd(self.snapshots[-1], self.snapshots[0])
            self.streak = self.streak + 1 if self.last_delta <= self.epsilon else 0
            self.fired = self.streak >= self.patience
        return self.fired


def sample_stream(counts: np.ndarray, capacity: int, seed: int) -> np.ndarray:
    """Independent synthetic draws conditional on high-shot source proportions."""
    if capacity < 0 or int(counts.sum()) <= 0:
        raise ValueError("Invalid source distribution or capacity")
    rng = np.random.default_rng(seed)
    probability = np.asarray(counts, dtype=float) / float(counts.sum())
    cdf = np.cumsum(probability)
    cdf[-1] = 1.0
    return np.searchsorted(cdf, rng.random(capacity), side="right").astype(np.int32)


def capacities(total: int, devices: int) -> np.ndarray:
    if total < devices * PILOT_SHOTS:
        raise ValueError("Ceiling must permit pilot on every selected device")
    return np.array([total//devices + (j < total % devices) for j in range(devices)])


def _merge(counts: np.ndarray, taken: np.ndarray, weights: np.ndarray) -> np.ndarray:
    if np.any(taken <= 0):
        raise ValueError("Every included device requires a nonzero estimate")
    return weights @ (counts / taken[:,None])


def simulate_distributed(
    streams: list[np.ndarray], cap: int, epsilon: float, method: str,
    merger: str = "uniform", batch: int = BATCH, pilot: int = PILOT_SHOTS,
    lookback: int = LOOKBACK, patience: int = PATIENCE, outcomes: int | None = None,
) -> dict:
    """Replay one matched trial using cumulative-estimate StableShots detectors.

    F: run to fixed cap. L: stop each QPU independently. G: stop globally.
    H: permanently pause locally stable QPUs and stop on global stability OR
    all local detectors fired. Paused slots are skipped, not reassigned.
    """
    if method not in ("F", "L", "G", "H") or merger not in ("uniform", "consensus_frozen"):
        raise ValueError("Unknown stopping or merging rule")
    if batch <= 0 or pilot < 1 or pilot % batch or lookback < 1 or patience < 1 or epsilon <= 0:
        raise ValueError("Invalid stopping configuration")
    m = len(streams)
    if m < 2:
        raise ValueError("Distributed policies need at least two QPUs")
    limit = capacities(cap, m)
    if np.any(limit < pilot) or any(len(x) < c for x,c in zip(streams,limit)):
        raise ValueError("Each stream must cover its reserved shot slots")
    k = outcomes if outcomes is not None else max(int(x.max(initial=0)) for x in streams) + 1
    counts = np.zeros((m,k), dtype=np.int64)
    taken = np.zeros(m, dtype=np.int64)
    local = [Detector(epsilon,lookback,patience) for _ in streams]
    global_detector = Detector(epsilon,lookback,patience)
    locally_paused = np.zeros(m,dtype=bool)
    weights = np.full(m,1/m)
    maxrounds = int(np.max((limit + batch - 1)//batch))
    if method == "F":
        # F has no online decisions, so skip unnecessary intermediate snapshots.
        for j, stream in enumerate(streams):
            counts[j] = np.bincount(stream[:limit[j]], minlength=k)
            taken[j] = limit[j]
        if merger == "consensus_frozen":
            initial = np.stack([
                np.bincount(stream[:pilot], minlength=k) for stream in streams
            ])
            weights = estimate_all(initial)["consensus"][1]
        return {"estimate": _merge(counts,taken,weights), "shots": int(taken.sum()),
                "per_device_shots": taken.copy(), "stop_reason": "cap",
                "local_stopped": 0, "rounds": maxrounds-pilot//batch+1,
                "weights": weights.copy(), "global_delta": None}
    stable_rounds = 0
    reason = "cap"
    for round_index in range(maxrounds):
        changed = False
        for j, stream in enumerate(streams):
            if locally_paused[j]:
                continue
            count = min(batch, max(0,int(limit[j]-taken[j])))
            if count <= 0:
                continue
            left = int(taken[j]); right = left + count
            np.add.at(counts[j], stream[left:right], 1)
            taken[j] = right
            changed = True
        if not changed:
            break
        if int(taken.min()) < pilot:
            continue
        if round_index == pilot//batch - 1:
            if merger == "consensus_frozen":
                weights = estimate_all(counts)["consensus"][1]
        current = _merge(counts,taken,weights)
        if method in ("L", "H"):
            for j in range(m):
                if not locally_paused[j]:
                    if local[j].update(counts[j]/taken[j]):
                        locally_paused[j] = True
        if method in ("G", "H"):
            global_detector.update(current)
        stable_rounds += 1
        if method == "L" and bool(np.all(locally_paused)):
            reason = "all_local_stable"; break
        if method == "G" and global_detector.fired:
            reason = "global_stable"; break
        if method == "H":
            if global_detector.fired:
                reason = "global_stable"; break
            if bool(np.all(locally_paused)):
                reason = "all_local_stable"; break
    cost = int(taken.sum())
    assert cost <= cap and np.all(taken <= limit)
    return {
        "estimate": _merge(counts,taken,weights), "shots": cost,
        "per_device_shots": taken.copy(), "stop_reason": reason,
        "local_stopped": int(np.count_nonzero(locally_paused)),
        "rounds": stable_rounds, "weights": weights.copy(),
        "global_delta": global_detector.last_delta,
    }


def simulate_single(stream: np.ndarray, cap: int, epsilon: float,
                    adaptive: bool = True, batch: int = BATCH,
                    lookback: int = LOOKBACK, patience: int = PATIENCE,
                    outcomes: int | None = None) -> dict:
    det = Detector(epsilon,lookback,patience)
    counts = np.zeros(outcomes if outcomes is not None else int(stream.max(initial=0))+1,dtype=np.int64)
    if len(stream) < cap:
        raise ValueError("Insufficient single-QPU stream")
    if not adaptive:
        counts=np.bincount(stream[:cap],minlength=len(counts))
        return {"estimate":counts/cap,"shots":cap,"stop_reason":"cap",
                "per_device_shots":np.array([cap]),"local_stopped":0,
                "rounds":(cap+batch-1)//batch,"global_delta":None}
    shots = 0; reason = "cap"
    while shots < cap:
        upto = min(shots+batch,cap)
        np.add.at(counts, stream[shots:upto], 1)
        shots = upto
        if adaptive and det.update(counts/shots):
            reason="stable";break
    return {"estimate": counts/shots,"shots":shots,"stop_reason":reason,
            "per_device_shots":np.array([shots]),"local_stopped":int(reason=="stable"),
            "rounds":(shots+batch-1)//batch,"global_delta":det.last_delta}
