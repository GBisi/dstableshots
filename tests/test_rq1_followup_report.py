import csv
import json
import pytest
from scripts.report_rq1_followup import analyze

def mock(tmp_path, invalid=False):
    folder=tmp_path/"source"
    folder.mkdir()
    rows=[]
    for alg in ("ae","qft"):
        for seed in range(3):
            k=dict(split="test",algorithm=alg,qubits="4",dataset_seed=str(seed),
                   subset="A+B",budget="10000",repeat="0",epsilon="0.005",
                   merger="uniform",patience="3")
            for policy,shots,d,f in (("G",8000,.2,.2),
                                      ("H-pause",7900,.201,.199)):
                rows.append(dict(k,policy=policy,shots=shots,ideal_tvd=d,
                            fixed_at_cost_tvd=f,delta_vs_fixed_at_cost=d-f,
                            stop_reason="global_stable"))
    if invalid:rows[-1]["shots"]=11000
    with (folder/"observations.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader();w.writerows(rows)
    (folder/"manifest.json").write_text(json.dumps(dict(
        run_id="mock",policies=["G","H-pause"],partial=True,
        groups_evaluated=2,observations=len(rows))))
    return folder

def test_report_valid_and_not_overwritten(tmp_path):
    source=mock(tmp_path)
    dest=tmp_path/"preview"
    x=analyze(source,dest,200,allow_partial=True)
    assert x["observations"]==12 and x["paired_trials"]==6
    with (dest/"paired_effects.csv").open() as f:
        r=list(csv.DictReader(f))
    assert len(r)==1
    assert float(r[0]["mean_h_minus_g_shots"])==-100
    assert abs(float(r[0]["mean_h_minus_g_ideal_tvd"])-.001)<1e-10
    assert (dest/"REPORT.md").is_file()
    assert not (dest/"observations.csv").exists()
    with pytest.raises(FileExistsError):analyze(source,dest,200,allow_partial=True)

def test_wrong_cost_fails(tmp_path):
    with pytest.raises(ValueError,match="Shot cap"):
        analyze(mock(tmp_path,True),tmp_path/"preview",200,allow_partial=True)

def test_partial_requires_opt_in(tmp_path):
    with pytest.raises(ValueError,match="Partial"):
        analyze(mock(tmp_path),tmp_path/"preview",200)
