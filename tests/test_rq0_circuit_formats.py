"""Regress QSimBench++'s QASM2/QASM3/QPY mixed-format source archive."""
import numpy as np
import pytest

from dstableshots.rq0_data import load_original, exact_measurement_distribution


@pytest.mark.parametrize("fmt", ("qasm2", "qasm3", "qpy"))
def test_saved_original_formats_roundtrip(tmp_path, fmt):
    qiskit = pytest.importorskip("qiskit")
    from qiskit import QuantumCircuit
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    qc.measure([0, 1], [0, 1])
    target = np.array([0.5, 0., 0., 0.5])
    if fmt == "qasm2":
        from qiskit import qasm2
        path = tmp_path / "circuit_original.qasm"
        path.write_text(qasm2.dumps(qc), encoding="utf-8")
    elif fmt == "qasm3":
        from qiskit import qasm3
        path = tmp_path / "circuit_original.qasm"
        path.write_text(qasm3.dumps(qc), encoding="utf-8")
        assert path.read_text().lstrip().startswith("OPENQASM 3")
    else:
        from qiskit import qpy
        path = tmp_path / "circuit_original.qpy"
        with path.open("wb") as stream:
            qpy.dump(qc, stream)
    result = exact_measurement_distribution(load_original(path))
    assert np.allclose(result, target, atol=1e-10)


def test_unknown_version_rejected(tmp_path):
    path = tmp_path / "circuit_original.qasm"
    path.write_text("OPENQASM 4.0;\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unsupported OPENQASM"):
        load_original(path)
