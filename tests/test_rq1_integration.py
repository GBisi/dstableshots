"""Serial/parallel reproduction and publication refusal on synthetic fixtures."""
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

def run(run_id,workers):
    cmd=[sys.executable,str(ROOT/"scripts"/"run_rq1.py"),
         "--fixture",str(ROOT/"tests"/"fixture_rq1.json"),
         "--run-id",run_id,"--budgets","800,2000",
         "--repeats","1","--epsilons","0.005,0.01",
         "--subsets-per-size","2","--workers",str(workers),
         "--monitor-interval","0.1"]
    env={**os.environ,"OPENBLAS_NUM_THREADS":"1"}
    result=subprocess.run(cmd,cwd=ROOT,env=env,capture_output=True,text=True,timeout=100)
    assert result.returncode==0,result.stderr

def test_serial_and_parallel_identical():
    ids=["test_"+uuid4().hex[:12],"test_"+uuid4().hex[:12]]
    try:
        for i,w in enumerate((1,2)):run(ids[i],w)
        records=[]
        for rid,w in zip(ids,(1,2)):
            local=ROOT/"outputs"/"rq1"/rid
            report=ROOT/"results"/"rq1"/rid
            with gzip.open(local/"observations.csv.gz","rt",newline="") as f:
                records.append(list(csv.DictReader(f)))
            assert (report/"summary.csv").exists()
            assert (report/"paired_effects.csv").exists()
            assert (report/"resource_timeseries.csv").exists()
            assert (report/"fidelity_vs_shots_uniform.png").exists()
            telemetry=json.loads((report/"resource_summary.json").read_text())
            assert telemetry["workers_requested"]==w
            assert telemetry["worker_reports_received"]==2
            assert telemetry["job_rss_mib_peak_sampled"]>0
            assert json.loads((report/"manifest.json").read_text())["partial"]
        assert records[0]==records[1]
        assert any(r["method"]=="SS-single" for r in records[0])
        assert any(r["method"]=="H" for r in records[0])
        assert all(int(r["shots"])<=int(r["budget"]) for r in records[0])
        bad=subprocess.run([sys.executable,str(ROOT/"scripts"/"run_rq1.py"),
            "--fixture",str(ROOT/"tests"/"fixture_rq1.json"),
            "--run-id","should_not_publish","--publish"],capture_output=True,text=True,cwd=ROOT)
        assert bad.returncode!=0 and "Cannot publish" in bad.stderr
    finally:
        for rid in ids:
            shutil.rmtree(ROOT/"outputs"/"rq1"/rid,ignore_errors=True)
            shutil.rmtree(ROOT/"results"/"rq1"/rid,ignore_errors=True)
