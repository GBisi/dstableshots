import csv
import gzip
import hashlib
import json

import pytest

from dstableshots.rq2_audit import FIELDS, audit_run


def fixture(tmp_path):
    target=tmp_path/"rq2"
    target.mkdir()
    manifest=dict(run_id="rq2-audit-fixture",status="complete",
                  source_qpus=2,subset_start=2,subset_end_exclusive=3,
                  selected_subsets=1,algorithm="mock",qubits=2,
                  source_seeds_evaluated=1,budgets=[10000],repeats=1,
                  mergers=["uniform"],policies=["static_uniform","static_pilot",
                  "DSS_HA","VAR_HA"],epsilons=[.005],patience=[3,5])
    (target/"manifest.json").write_text(json.dumps(manifest))
    trace="a"*64
    rows=[]
    for policy in manifest["policies"]:
        common=dict(split="test",algorithm="mock",qubits=2,dataset_seed=0,
          subset="A+B",subset_qpus=2,budget=10000,repeat=0,merger="uniform",
          policy=policy,ideal_tvd=.2,merge_weights="[0.5,0.5]",trace_sha256=trace)
        rows.append(dict(common,arm="A_fixed",epsilon="",patience="",shots=10000,
                         stop_reason="cap",per_device_shots="[5000,5000]",
                         check_total_shots=""))
        rows.append(dict(common,arm="B_global",epsilon=".005",patience=3,
                         shots=1600,stop_reason="global_stable",
                         per_device_shots="[800,800]",check_total_shots=1600))
        rows.append(dict(common,arm="B_global",epsilon=".005",patience=5,
                         shots=10000,stop_reason="cap",
                         per_device_shots="[5000,5000]",check_total_shots=""))
    manifest["observations"]=len(rows)
    (target/"manifest.json").write_text(json.dumps(manifest))
    save(target,rows)
    return target,rows


def save(target,rows):
    with gzip.open(target/"observations.csv.gz","wt",newline="") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def test_complete_shard_passes(tmp_path):
    folder,rows=fixture(tmp_path)
    summary=audit_run(folder)
    assert summary["observations"]==12
    assert summary["trials"]==4
    assert summary["unique_subsets"]==1


@pytest.mark.parametrize("field,value,pattern",[
    ("shots",9950,"A arm"),
    ("per_device_shots","[300,200]","ledger"),
    ("merge_weights","[0.4,0.6]","uniform"),
    ("subset","A+C","subset"),  # nonconsecutive duplicate trial + missing cell
    ("check_total_shots",1700,"checkpoint")
])
def test_invalid_rows_are_rejected(tmp_path,field,value,pattern):
    folder,rows=fixture(tmp_path)
    index=0 if field in ("shots","per_device_shots","merge_weights") else 1
    rows[index][field]=value
    save(folder,rows)
    with pytest.raises(ValueError):
        audit_run(folder)


def test_truncated_or_incomplete_rejected(tmp_path):
    folder,rows=fixture(tmp_path)
    rows.pop()
    save(folder,rows)
    with pytest.raises(ValueError):
        audit_run(folder)
    manifest=json.loads((folder/"manifest.json").read_text())
    manifest["status"]="incomplete"
    (folder/"manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError,match="incomplete"):
        audit_run(folder)
