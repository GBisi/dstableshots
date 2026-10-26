"""Read the immutable QSimBench++ archive and construct ideal references."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from typing import Iterator
import numpy as np

NOISY_BACKENDS = ("FakeAachen", "FakeFez", "FakeKawasaki", "FakeKyiv",
                  "FakeKyoto", "FakeMarrakesh", "FakeSherbrooke", "FakeTorino")

def original_path(root: Path, alg: str, size: int, seed: int, backend: str, run_id: str) -> Path:
    d = (root / "artifacts" / "runs" / f"algorithm={alg}" /
         f"backend_name={backend}" / f"circuit_size={size}" /
         f"seed={seed}" / f"run_id={run_id}")
    for ext in ("qasm", "qpy"):
        p = d / f"circuit_original.{ext}"
        if p.exists():
            return p
    raise FileNotFoundError(f"Original circuit missing: {d}")

def load_original(path: Path):
    """Load QASM 2, QASM 3, or QPY based on the saved circuit's true format.

    QSimBench++ preferentially exports QASM 3 with the same '.qasm' suffix
    used by its QASM 2 fallback. Never infer the version from the suffix.
    """
    if path.suffix == ".qasm":
        import re
        source = path.read_text(encoding="utf-8")
        match = re.search(r"(?m)^\s*OPENQASM\s+([23])(?:\.\d+)?\s*;", source)
        if not match:
            raise ValueError(f"Missing or unsupported OPENQASM header in {path}")
        version = match.group(1)
        if version == "2":
            from qiskit import qasm2
            return qasm2.load(str(path))
        from qiskit import qasm3
        try:
            return qasm3.load(str(path))
        except Exception as standard_error:
            # The native parser handles some programs unsupported by the
            # optional reference importer, but has its own limitations.
            try:
                return qasm3.load_experimental(str(path))
            except Exception as native_error:
                raise RuntimeError(
                    f"Cannot load OpenQASM 3 circuit {path}. "
                    "Install the optional importer with "
                    "python -m pip install 'qiskit[qasm3-import]'. "
                    f"Standard importer: {standard_error!r}; "
                    f"native importer: {native_error!r}"
                ) from native_error
    if path.suffix == ".qpy":
        from qiskit import qpy
        with path.open("rb") as f:
            return qpy.load(f)[0]
    raise ValueError(f"Unknown circuit format {path}")

def exact_measurement_distribution(circuit) -> np.ndarray:
    """Noiseless probabilities respecting final measurement classical-bit mapping."""
    from qiskit.quantum_info import Statevector
    measurement_map: list[tuple[int, int]] = []
    seen_measurement = False
    for item in circuit.data:
        opname = item.operation.name
        if opname == "measure":
            seen_measurement = True
            measurement_map.append((
                circuit.find_bit(item.qubits[0]).index,
                circuit.find_bit(item.clbits[0]).index,
            ))
        elif seen_measurement and opname not in ("barrier", "measure"):
            raise ValueError("Mid-circuit measurements are unsupported for exact-reference mode")
    if measurement_map:
        nbits = circuit.num_clbits
        if set(c for _, c in measurement_map) != set(range(nbits)):
            raise ValueError("Unwritten classical bits cannot be mapped unambiguously")
        reduced = circuit.remove_final_measurements(inplace=False)
    else:
        nbits = circuit.num_qubits
        measurement_map = [(i, i) for i in range(nbits)]
        reduced = circuit
    state = Statevector.from_instruction(reduced)
    basis_prob = np.abs(np.asarray(state.data, dtype=np.complex128)) ** 2
    basis_idx = np.arange(len(basis_prob), dtype=np.uint32)
    out_idx = np.zeros(len(basis_prob), dtype=np.uint32)
    for q, c in measurement_map:
        out_idx |= ((basis_idx >> q) & 1) << c
    p = np.bincount(out_idx, weights=basis_prob, minlength=1 << nbits)
    p /= p.sum()
    return p

def dense_counts(d: dict[str, int], nbits: int) -> np.ndarray:
    vec = np.zeros(1 << nbits, dtype=np.int64)
    for bitstring, count in d.items():
        idx = int(str(bitstring).replace(" ", ""), 2)
        if idx >= len(vec):
            raise ValueError(f"Outcome exceeds {nbits}-bit width: {bitstring}")
        vec[idx] += int(count)
    return vec

def qsimbench_groups(root: Path, max_groups: int | None = None) -> Iterator[dict]:
    """Stream ordered joined Parquet rows without loading the entire campaign in RAM."""
    try:
        import duckdb
    except ImportError as exc:
        raise RuntimeError("Install dependencies: python -m pip install -e '.[dev]'") from exc
    runs = sorted((root / "tables" / "runs").glob("part-*.parquet"))
    counts = sorted((root / "tables" / "counts_long").glob("part-*.parquet"))
    if not runs or not counts:
        raise FileNotFoundError("Missing restored QSimBench++ Parquet tables")
    con = duckdb.connect()
    cur = con.execute("""
        SELECT r.algorithm, r.circuit_size, r.user_seed, r.backend_name,
               r.run_id, c.bitstring, c.count
        FROM read_parquet(?) AS r
        JOIN read_parquet(?) AS c ON r.run_id = c.run_id
        ORDER BY r.algorithm, r.circuit_size, r.user_seed, r.backend_name
    """, [[str(x) for x in runs], [str(x) for x in counts]])
    current_key = None
    group = {"algorithm": "", "size": 0, "runs": {}}
    yielded = 0
    while True:
        batch = cur.fetchmany(16384)
        if not batch:
            break
        for alg, size, seed, backend, run_id, bitstring, count in batch:
            key = (str(alg), int(size))
            if current_key is not None and key != current_key:
                yield group
                yielded += 1
                if max_groups and yielded >= max_groups:
                    con.close()
                    return
                group = {"algorithm": key[0], "size": key[1], "runs": {}}
            if key != current_key:
                current_key = key
                group["algorithm"], group["size"] = key
            seed = int(seed)
            r = group["runs"].setdefault(seed, {})
            entry = r.setdefault(str(backend), {"run_id": str(run_id), "counts": {}})
            if entry["run_id"] != str(run_id):
                raise ValueError("Multiple run IDs for same workload/backend")
            b = str(bitstring).replace(" ", "")
            entry["counts"][b] = entry["counts"].get(b, 0) + int(count)
    if current_key is not None:
        yield group
    con.close()

def references_and_counts(root: Path, group: dict, verify_circuits: bool = True):
    """Noisy counts per seed, exact ideal per seed, and pooled-ideal diagnostics."""
    alg, size = group["algorithm"], int(group["size"])
    exact_by_seed, counts_by_seed, ideal_counts = {}, {}, []
    for seed, all_backends in sorted(group["runs"].items()):
        expected = set(NOISY_BACKENDS) | {"aer_simulator"}
        if set(all_backends) != expected:
            raise ValueError(f"Missing/unexpected backends for {alg}/{size}/{seed}")
        ref_entry = all_backends["aer_simulator"]
        ref_path = original_path(root, alg, size, seed, "aer_simulator", ref_entry["run_id"])
        p_ref = exact_measurement_distribution(load_original(ref_path))
        nbits = round(np.log2(len(p_ref)))
        observed_ref = dense_counts(ref_entry["counts"], nbits)
        if len(p_ref) != len(observed_ref):
            raise ValueError("Ideal output width mismatch")
        exact_by_seed[seed] = p_ref
        ideal_counts.append(observed_ref)
        noisy = {}
        ref_hash = hashlib.sha256(ref_path.read_bytes()).hexdigest()
        for backend in NOISY_BACKENDS:
            item = all_backends[backend]
            noisy[backend] = dense_counts(item["counts"], nbits)
            if int(noisy[backend].sum()) != 100000:
                raise ValueError(f"Expected 100k shots: {alg}/{size}/{seed}/{backend}")
            if verify_circuits:
                path = original_path(root, alg, size, seed, backend, item["run_id"])
                identical = (path.suffix == ref_path.suffix and
                             hashlib.sha256(path.read_bytes()).hexdigest() == ref_hash)
                if not identical:
                    q = exact_measurement_distribution(load_original(path))
                    if q.shape != p_ref.shape or 0.5 * np.abs(q - p_ref).sum() > 1e-8:
                        raise ValueError(f"Non-equivalent circuits: {alg}/{size}/{seed}/{backend}")
        counts_by_seed[seed] = noisy
    if len(ideal_counts) != 5:
        raise ValueError(f"Expected five ideal runs to construct pooled 500k reference: {alg}/{size}")
    first = next(iter(exact_by_seed.values()))
    compatible = all(p.shape == first.shape and
                     0.5 * np.abs(p - first).sum() <= 1e-8 for p in exact_by_seed.values())
    pooled = np.sum(np.stack(ideal_counts), axis=0) / 500000.0 if compatible else None
    info = {"pooled_reference_available": compatible, "ideal_total_shots": 500000,
            "pooled_reference_tvd_to_exact":
            float(0.5 * np.abs(pooled - first).sum()) if compatible else None}
    return counts_by_seed, exact_by_seed, {"pooled": pooled, "info": info}

def fixture_groups(path: Path) -> Iterator[dict]:
    """Only for end-to-end testing; never evidence from real benchmark workloads."""
    obj = json.loads(path.read_text(encoding="utf-8"))
    for group in obj["groups"]:
        runs, exact = {}, {}
        for entry in group["runs"]:
            seed = int(entry["seed"])
            runs[seed] = {k: np.array(v, dtype=np.int64)
                          for k, v in entry["backends"].items()}
            exact[seed] = np.array(entry["ideal_probabilities"], dtype=float)
        yield {"algorithm": group["algorithm"], "size": group["size"],
               "counts": runs, "exact": exact,
               "pooled": np.array(group["pooled_ideal"], dtype=float)
                         if "pooled_ideal" in group else None,
               "reference_info": {"pooled_reference_available": "pooled_ideal" in group,
                                  "synthetic_fixture": True}}
