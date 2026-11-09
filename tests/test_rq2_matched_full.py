"""RQ2 B full matched-shot pipeline: resumable integrity and workload clustering.

Synthetic summary fixtures only; not source-data research results.
"""
from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path

import pytest

from dstableshots import rq2_matched_full_report as report
from dstableshots import rq2_matched_full_score as score


@pytest.fixture
def fixture_groups(tmp_path,monkeypatch):
    monkeypatch.setattr(score,"ROWS_PER_GROUP",2)
    monkeypatch.setattr(score,"UNIFORM_PER_GROUP",1)
    monkeypatch.setattr(report,"ROWS_PER_GROUP",2)
    monkeypatch.setattr(report,"UNIFORM_PER_GROUP",1)
    monkeypatch.setattr(report,"TOTAL_GROUPS",2)
    groups=tmp_path/"groups"
    groups.mkdir()
    config=dict(budget=40000,epsilon=.005,patience=3)
    records=[]
    for i in range(2):
        rows=[]
        for policy,delta in (("static_uniform",0.0),
                             ("DSS_HA",(-.001 if i==0 else .003))):
            baseline=.25
            rows.append({
                "group_index":i,"algorithm":"mock","qubits":4+i,
                "split_corrected":"test","dataset_seed":0,
                "subset":"FakeAachen+FakeFez","subset_qpus":2,
                "budget":40000,"repeat":0,"merger":"uniform",
                "policy":policy,"epsilon":.005,"patience":3,
                "shots":8000,"policy_ideal_tvd":baseline+delta,
                "uniform_same_shots_ideal_tvd":baseline,
                "signed_allocation_delta_tvd":delta,
                "within_relative_1pct":int(delta<=.01*baseline),
                "within_relative_5pct":int(delta<=.05*baseline),
                "stopped_early":1,
            })
        file=groups/f"g{i:03d}.csv.gz"
        with gzip.open(file,"wt",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        manifest={
            "status":"complete","configuration":config,"group_index":i,
            "algorithm":"mock","qubits":4+i,"split_corrected":"test",
            "rows":2,"uniform_checks":1,"sha256":score.sha256_file(file),
        }
        (groups/f"g{i:03d}.json").write_text(json.dumps(manifest))
        records.extend(rows)
    return groups,config,records


def test_group_checksums_and_resume(fixture_groups):
    groups,config,_=fixture_groups
    assert score.verified_group(groups,0,config)["status"]=="complete"
    assert score.verified_group(groups,1,config)["uniform_checks"]==1
    with pytest.raises(ValueError,match="incompatible"):
        score.verified_group(groups,1,dict(config,budget=10000))


def test_group_corruption_is_detected(fixture_groups):
    groups,config,_=fixture_groups
    file=groups/"g000.csv.gz"
    with file.open("ab") as f:
        f.write(b"tamper")
    with pytest.raises(ValueError,match="Corrupt"):
        score.verified_group(groups,0,config)


def test_summary_clusters_and_tails(fixture_groups,tmp_path):
    groups,config,_=fixture_groups
    out=tmp_path/"compact"
    result=report.summarize(groups,out,start=0,stop=2,
                            config=config,draws=200)
    assert result["full"]
    assert result["matched_rows"]==4
    assert result["uniform_checks"]==2
    meta=json.loads((out/"analysis_manifest.json").read_text())
    assert meta["status"]=="complete"
    assert meta["workload_clusters"]==2
    with (out/"by_subset_size.csv").open(newline="") as f:
        rows=list(csv.DictReader(f))
    selected=[r for r in rows if r["split"]=="test"
              and r["subset_size"]=="all"
              and r["merger"]=="uniform" and r["policy"]=="DSS_HA"]
    assert len(selected)==1
    r=selected[0]
    assert int(r["n"])==2
    assert int(r["n_clusters"])==2
    assert float(r["mean_delta_tvd"])==pytest.approx(.001)
    assert float(r["p95_signed_delta_tvd"])==pytest.approx(.0028,abs=1e-7)
    assert float(r["mean_shots"])==8000
    assert float(r["shot_savings_fraction"])==pytest.approx(.8)
    assert float(r["within_relative_1pct_all"])==pytest.approx(.5)
    assert float(r["within_relative_5pct_early"])==1
    assert float(r["delta_ci_low"])<=.001<=float(r["delta_ci_high"])
    with pytest.raises(FileExistsError):
        report.summarize(groups,out,start=0,stop=2,
                         config=config,draws=20)


def test_total_full_design():
    assert score.SUBSETS==247
    assert score.ROWS_PER_GROUP==29640
    assert score.UNIFORM_PER_GROUP==7410
    assert 88*29640==2608320
    assert 88*7410==652080
