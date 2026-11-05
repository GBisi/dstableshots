"""RQ2 analysis tests; all fixtures synthetic and never published."""
import csv
import gzip
import json
from itertools import combinations
from pathlib import Path

import pytest

from dstableshots.rq0_core import stable_seed
from dstableshots.rq2_audit import FIELDS
from dstableshots.rq2_core import POLICIES
from dstableshots.rq2_report import (
    Average, ClusterBootstrap, Contrast, SETTINGS, _iter_units, analyze,
)


def _fixture(root: Path):
    names = tuple(f"Fake{i}" for i in range(8))
    subsets = [s for n in range(1, 9) for s in combinations(names, n)][:16]
    run_id = "rq2-exhaustive-v1-g000-s000-016"
    output = root / run_id
    output.mkdir(parents=True)
    policies_per_slice = sum(1 if len(s) == 1 else 4 for s in subsets)
    total_rows = policies_per_slice * 5 * 4 * 3 * 2 * 5
    manifest = dict(run_id=run_id,status="complete",source_commit=
        "90920baa018f408725bc58b1570199b163b90a06", group_index=0,
        subset_start=0,subset_end_exclusive=16,selected_subsets=16,
        source_qpus=8,source_seeds_evaluated=5,groups_evaluated=1,
        algorithm="ae",qubits=4,
        budgets=[10000,20000,40000,60000],repeats=3,epsilons=[.005,.01],
        patience=[3,5],policies=list(POLICIES),
        mergers=["uniform","consensus_frozen"],seed=20261029,
        observations=total_rows)
    (output / "manifest.json").write_text(json.dumps(manifest))
    (output / "audit.json").write_text(json.dumps(dict(
        status="verified",observations=total_rows)))
    split = "validation" if stable_seed(20261029,"ae",4)%5==0 else "test"
    effect = dict(static_uniform=0.,static_pilot=-.004,VAR_HA=-.012,
                  DSS_HA=-.020,single=0.)
    with gzip.open(output / "observations.csv.gz","wt",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS)
        writer.writeheader()
        for seed in range(5):
            for b in [10000,20000,40000,60000]:
                for repeat in range(3):
                    for subset in subsets:
                        ss = "+".join(subset)
                        for merger in ["uniform","consensus_frozen"]:
                            ps = ["single"] if len(subset)==1 else POLICIES
                            for policy in ps:
                                err = .2 + .001*seed + .003*len(subset) + effect[policy]
                                common = dict(split=split,algorithm="ae",qubits=4,
                                    dataset_seed=seed,subset=ss,subset_qpus=len(subset),
                                    budget=b,repeat=repeat,merger=merger,policy=policy,
                                    per_device_shots="[]",merge_weights="[]",
                                    check_total_shots="",trace_sha256="a"*64)
                                writer.writerow(dict(common,arm="A_fixed",epsilon="",
                                    patience="",shots=b,ideal_tvd=err,stop_reason="cap"))
                                for epsilon, patience in SETTINGS:
                                    early=(epsilon,patience)==(.005,3)
                                    writer.writerow(dict(common,arm="B_global",
                                        epsilon=epsilon,patience=patience,
                                        shots=b-200 if early else b,
                                        ideal_tvd=err+.001 if early else err,
                                        stop_reason="global_stable" if early else "cap"))
    return output, manifest


def test_fixed_and_stopping_statistics():
    a=Average()
    a.add((10000, .2, "cap"),10000)
    a.add((10000, .1, "cap"),10000)
    x=a.record(10000)
    assert x["mean_ideal_tvd"] == pytest.approx(.15)
    assert x["mean_shots"] == 10000
    assert x["target_tvd_le_0p05_fraction"] == 0
    s=Average()
    s.add((9800,.2,"global_stable"),10000,stopping=True)
    s.add((10000,.1,"cap"),10000,stopping=True)
    y=s.record(10000,stopping=True)
    assert y["saved_fraction"] == pytest.approx(.01)
    assert y["median_shots"] == 9800
    assert y["p95_shots"] == 10000
    assert y["early_stop_fraction"] == .5


def test_contrast_direction_and_cluster_ci():
    r=Contrast()
    r.add((10000,.1,"cap"),(10000,.2,"cap"),quantiles=True)
    r.add((10000,.3,"cap"),(10000,.2,"cap"),quantiles=True)
    v=r.record()
    assert v["n"]==2
    assert v["mean_delta_tvd"]==pytest.approx(0,abs=1e-14)
    assert v["fraction_better_tvd"]==.5
    assert v["fraction_worse_tvd"]==.5
    assert v["p95_signed_delta_tvd_approx"]==pytest.approx(.1,abs=.0001)
    c0=Contrast();c1=Contrast()
    c0.add((900,.1,"cap"),(1000,.2,"cap"))
    c1.add((800,.3,"cap"),(1000,.2,"cap"))
    boot=ClusterBootstrap(nboot=80,seed=8)
    a=boot.intervals({0:c0,1:c1})
    b=ClusterBootstrap(nboot=80,seed=8).intervals({0:c0,1:c1})
    assert a==b
    assert a["n_clusters"]==2
    assert a["delta_tvd_ci_low"]<=a["delta_tvd_ci_high"]


def test_parser_and_partial_end_to_end(tmp_path):
    source, manifest = _fixture(tmp_path / "raw")
    units=list(_iter_units(source / "observations.csv.gz", manifest))
    assert len(units)==5*4*3*16*2
    assert all(len(arms)==1 if len(key[1].split("+"))==1 else len(arms)==4
               for key,arms in units)
    out=tmp_path/"analysis"
    result=analyze(tmp_path/"raw",out,start_group=0,stop_group=1,
                   subset_stop=16,allow_partial=True,nboot=100)
    assert result["status"]=="partial"
    assert result["observations"]==24000
    assert result["paired_units"]==1920
    assert result["groups"]==1
    assert (out/"REPORT.md").is_file()
    with (out/"fixed_paired_effects.csv").open() as f:
        data=list(csv.DictReader(f))
    row=next(r for r in data if r["split"]=="all" and r["subset_size"]=="all"
             and r["budget"]=="10000" and r["merger"]=="uniform"
             and r["lhs_policy"]=="DSS_HA" and r["rhs_policy"]=="static_uniform")
    assert int(row["n"])==120
    assert float(row["mean_delta_tvd"])==pytest.approx(-.02)
    assert int(row["n_clusters"])==1
    with (out/"stopping_vs_fixed.csv").open() as f:
        stops=list(csv.DictReader(f))
    sr=next(r for r in stops if r["split"]=="all" and r["subset_size"]=="all"
             and r["budget"]=="10000" and r["merger"]=="uniform"
             and r["epsilon"]=="0.005" and r["patience"]=="3"
             and r["policy"]=="DSS_HA")
    assert int(sr["n"])==120
    assert float(sr["mean_delta_tvd"])==pytest.approx(.001)
    assert float(sr["mean_delta_shots"])==-200
    with pytest.raises(FileExistsError):
        analyze(tmp_path/"raw",out,start_group=0,stop_group=1,
                subset_stop=16,allow_partial=True,nboot=0)


def test_missing_shard_refused_and_full_range_guard(tmp_path):
    with pytest.raises(ValueError):
        analyze(tmp_path,tmp_path/"bad",stop_group=1,allow_partial=False)
    with pytest.raises(FileNotFoundError):
        analyze(tmp_path,tmp_path/"missing",stop_group=1,
                subset_stop=16,allow_partial=True,nboot=0)
