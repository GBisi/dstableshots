"""Pure, deployable RQ0 aggregation methods and deterministic shot allocation."""
from __future__ import annotations
import hashlib
from itertools import combinations
from typing import Iterable
import numpy as np

POLICIES = ("uniform", "pool", "consensus", "robust_consensus")

def tvd(p: np.ndarray, q: np.ndarray) -> float:
    if p.shape != q.shape:
        raise ValueError("TVD requires equal-shaped distributions")
    return float(0.5 * np.abs(p - q).sum())

def subsets(backends: Iterable[str], min_size: int = 2, max_size: int = 4):
    names = tuple(sorted(backends))
    for k in range(min_size, min(max_size, len(names)) + 1):
        yield from combinations(names, k)

def stable_seed(*values: object) -> int:
    digest = hashlib.sha256("|".join(map(str, values)).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")

def allocate(total: int, names: tuple[str, ...], mode: str, seed: int) -> np.ndarray:
    if total < len(names):
        raise ValueError("A positive shot allocation to each QPU is required")
    rng = np.random.default_rng(seed)
    factors = np.ones(len(names), dtype=float)
    if mode == "unequal":
        factors = rng.permutation(np.arange(1, len(names) + 1, dtype=float))
    elif mode != "equal":
        raise ValueError(f"Unknown allocation mode: {mode}")
    scaled = factors * (total - len(names)) / factors.sum()
    counts = np.floor(scaled).astype(np.int64) + 1
    leftover = total - int(counts.sum())
    if leftover:
        for j in np.argsort(-(scaled - np.floor(scaled)), kind="stable")[:leftover]:
            counts[j] += 1
    assert int(counts.sum()) == total and np.all(counts > 0)
    return counts

def draw_from_counts(counts: np.ndarray, shots: int, rng: np.random.Generator) -> np.ndarray:
    """Conditional resampling without replacement; never exceeds observed counts."""
    if shots < 1 or shots > int(counts.sum()):
        raise ValueError("Shot count must be in [1, original recorded shots]")
    return rng.multivariate_hypergeometric(counts, int(shots))

def estimate_all(sampled_counts: np.ndarray, lam: float = 5.0,
                 shrinkage: float = 0.5) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Return (distribution, weights) for all policies, using target-circuit samples only."""
    if sampled_counts.ndim != 2 or sampled_counts.shape[0] < 2:
        raise ValueError("Need at least two QPU count rows")
    if not (lam >= 0 and 0 <= shrinkage <= 1):
        raise ValueError("Invalid consensus parameters")
    shots = sampled_counts.sum(axis=1)
    if np.any(shots <= 0):
        raise ValueError("All included QPUs require positive shots")
    p = sampled_counts / shots[:, None]
    m = len(shots)
    uniform = np.full(m, 1.0 / m)
    pool = shots / shots.sum()
    loo = (p.sum(axis=0)[None, :] - p) / (m - 1)
    disagreement = 0.5 * np.abs(p - loo).sum(axis=1)
    logits = -lam * disagreement
    raw = np.exp(logits - logits.max())
    consensus = raw / raw.sum()
    robust = (1 - shrinkage) * uniform + shrinkage * consensus
    weights = {"uniform": uniform, "pool": pool, "consensus": consensus,
               "robust_consensus": robust}
    return {key: (w @ p, w) for key, w in weights.items()}
