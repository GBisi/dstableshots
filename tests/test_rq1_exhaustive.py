"""Exhaustive RQ1 fixture integration: all subsets, nested pairs, serial equivalence."""
from __future__ import annotations
import csv
import gzip
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]


def _run(name, workers):
    cmd=[sys.executable,str(ROOT/"scripts"/"run_rq1.py"),
         "--fixture",str(ROOT/"tests"/"fixture_rq1.json"),
         "--subset-mode","exhaustive","--max-subset-size","8",
         "--run-id",name,"--workers",str(workers),
         "--budgets","2000","--repeats","1","--epsilons","0.005",
         "--monitor-interval","0.1"]
    env={**os.environ,"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1",
         "MKL_NUM_THREADS":"1","NUMEXPR_NUM_THREADS":"1"}
    p=subprocess.run(cmd,cwd=ROOT,env=env,capture_output=True,text=True,timeout=100)
    assert p.returncode==0,p.stderr


def test_exhaustive_fixture_and_parallel_equality():
    run_ids=[f"test_rq1e_{uuid4().hex[:12]}" for _ in range(2)]
    try:
        results=[]
        for name,workers in zip(run_ids,(1,2)):
            _run(name,workers)
            local=ROOT/"outputs"/"rq1_exhaustive"/name
            published=ROOT/"results"/"rq1_exhaustive"/name
            manifest=json.loads((published/"manifest.json").read_text())
            assert manifest["subset_mode"]=="exhaustive"
            assert manifest["distinct_subsets"]==11  # C(4,2)+C(4,3)+C(4,4)
            assert manifest["selected_subsets_per_seed"]==11
            assert manifest["nested_add_one_qpu_edges"]==16
            assert manifest["matched_trial_units"]==2
            with gzip.open(local/"observations.csv.gz","rt",newline="") as f:
                obs=list(csv.DictReader(f))
            assert len(obs)==2*(11*2*4 + 4*2)
            assert {int(r["subset_size"]) for r in obs}=={1,2,3,4}
            with (published/"by_subset_size.csv").open(newline="") as f:
                summary=list(csv.DictReader(f))
            assert {int(r["subset_size"]) for r in summary}=={2,3,4}
            for r in summary:
                if r["method"]=="F":
                    assert float(r["mean_signed_delta_tvd"])==0.0
                    assert float(r["mean_shots"])==2000
                assert 0<=float(r["within_relative_5pct_all"])<=1
            with (published/"marginal_add_one_qpu.csv").open(newline="") as f:
                marginal=list(csv.DictReader(f))
            assert len(marginal)>0
            assert {int(r["source_size"]) for r in marginal}=={2,3}
            assert (published/"by_algorithm_size.csv").exists()
            assert (published/"composition_dispersion.csv").exists()
            assert (published/"single_summary.csv").exists()
            assert (published/"single_by_backend.csv").exists()
            assert (published/"resource_summary.json").exists()
            results.append(obs)
        assert results[0]==results[1]
    finally:
        for name in run_ids:
            shutil.rmtree(ROOT/"outputs"/"rq1_exhaustive"/name,ignore_errors=True)
            shutil.rmtree(ROOT/"results"/"rq1_exhaustive"/name,ignore_errors=True)


def test_number_of_exhaustive_subsets_and_nested_links():
    from itertools import combinations
    names=tuple("ABCDEFGH")
    subsets={s for n in range(2,9) for s in combinations(names,n)}
    links=[(s,tuple(sorted((*s,q)))) for s in subsets if len(s)<8
           for q in names if q not in s]
    assert len(subsets)==247
    assert len(links)==960
    assert len({(left,right) for left,right in links})==960
