"""Post-hoc RQ1 relative-degradation assessment uses matched ideal-TVD rows."""
import csv
import gzip
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1]/"scripts"/"analyze_rq1_relative_degradation.py"
SPEC = importlib.util.spec_from_file_location("rq1_relative_degradation", SCRIPT)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)

FIELDS = ["split","algorithm","qubits","dataset_seed","subset","budget","repeat",
          "epsilon","merger","method","shots","ideal_tvd"]


def test_relative_tolerances_per_trial_and_zero_baseline(tmp_path):
    path = tmp_path/"observations.csv.gz"
    with gzip.open(path, "wt", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for alg, fixed, values in [
            ("a", .3, {"F":(.3,1000),"L":(.302,800),"G":(.31,700),"H":(.32,600)}),
            ("b", 0., {"F":(0.,1000),"L":(0.,800),"G":(.001,700),"H":(.01,600)}),
        ]:
            for method,(error,shots) in values.items():
                writer.writerow(dict(split="test", algorithm=alg, qubits=4,
                    dataset_seed=0, subset="A+B", budget=1000, repeat=0,
                    epsilon=.005, merger="uniform", method=method,
                    shots=shots, ideal_tvd=error))
    records=list(module.matched_comparisons(path))
    assert len(records)==6
    a_l=next(r for r in records if r["algorithm"]=="a" and r["method"]=="L")
    assert abs(a_l["delta_ideal_tvd"]-.002)<1e-10
    assert a_l["within1"]==1 and a_l["within5"]==1
    a_h=next(r for r in records if r["algorithm"]=="a" and r["method"]=="H")
    assert a_h["within1"]==0 and a_h["within5"]==0
    b_l=next(r for r in records if r["algorithm"]=="b" and r["method"]=="L")
    assert b_l["within1"]==1 and b_l["within5"]==1
    b_h=next(r for r in records if r["algorithm"]=="b" and r["method"]=="H")
    assert b_h["within1"]==0 and b_h["within5"]==0
    summary, stratified, paired, count=module.summarize(iter(records))
    assert count==6 and len(summary)==3
    assert len(stratified)==6 and len(paired)==3
    results={r["method"]:r for r in summary}
    assert results["H"]["within_relative_1pct_all"]==0.
    assert results["L"]["within_relative_5pct_all"]==1.
    assert results["H"]["n_early"]==2
    assert results["H"]["n_zero_fixed_tvd"]==1


def test_missing_fixed_baseline_is_rejected(tmp_path):
    path=tmp_path/"missing.csv.gz"
    with gzip.open(path,"wt",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow(dict(split="test",algorithm="a",qubits=4,
            dataset_seed=0,subset="A+B",budget=1000,repeat=0,
            epsilon=.005,merger="uniform",method="H",shots=500,ideal_tvd=.3))
    import pytest
    with pytest.raises(ValueError, match="Missing or unexpected policy"):
        list(module.matched_comparisons(path))
