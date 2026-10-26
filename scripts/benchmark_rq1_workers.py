#!/usr/bin/env python3
"""CPU/RAM worker-count benchmark on identical partial RQ1 replay workloads."""
from __future__ import annotations
import argparse
import csv
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dataset",type=Path,required=True)
    ap.add_argument("--workers",default="1,4,8")
    ap.add_argument("--max-groups",type=int,default=12)
    ap.add_argument("--run-prefix",default="rq1-benchmark-20261026")
    args=ap.parse_args()
    counts=[int(x) for x in args.workers.split(",")]
    if any(x<1 or x>32 for x in counts):ap.error("workers must be between 1 and 32")
    rows=[];reference_hash=None
    for workers in counts:
        run_id=f"{args.run_prefix}-{workers}w"
        cmd=[sys.executable,str(ROOT/"scripts"/"run_rq1.py"),
             "--dataset",str(args.dataset),"--run-id",run_id,"--workers",str(workers),
             "--max-groups",str(args.max_groups),"--subsets-per-size","2",
             "--repeats","1","--budgets","2000,10000","--epsilons","0.005"]
        print("Running:"," ".join(cmd),flush=True)
        subprocess.run(cmd,cwd=ROOT,check=True)
        location=ROOT/"results"/"rq1"/run_id/"resource_summary.json"
        result=json.loads(location.read_text())
        # Verify that scaling only changes the execution mechanics.
        digest=hashlib.sha256()
        with gzip.open(ROOT/"outputs"/"rq1"/run_id/"observations.csv.gz","rb") as sample:
            for block in iter(lambda:sample.read(1048576),b""):
                digest.update(block)
        current_hash=digest.hexdigest()
        if reference_hash is None:
            reference_hash=current_hash
        elif current_hash!=reference_hash:
            raise RuntimeError("Worker comparison yielded different scientific observations")
        rows.append({"workers":workers,"max_groups":args.max_groups,
                     "run_id":run_id,"scientific_sha256":current_hash,
                     "wall_seconds":result["wall_seconds"],
                     "avg_job_cpu_cores":result["job_cpu_cores_avg_sampled"],
                     "peak_job_cpu_cores":result["job_cpu_cores_peak_sampled"],
                     "peak_job_rss_mib":result["job_rss_mib_peak_sampled"],
                     "avg_job_rss_mib":result["job_rss_mib_avg_sampled"],
                     "min_host_available_gib":result["host_memory_available_gib_min_sampled"],
                     "avg_host_cpu_percent":result["host_cpu_percent_avg_sampled"],
                     "peak_host_cpu_percent":result["host_cpu_percent_peak_sampled"]})
    out=ROOT/"outputs"/"rq1_worker_benchmarks"/args.run_prefix
    out.mkdir(parents=True,exist_ok=True)
    with (out/"worker_comparison.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
    print("Benchmark comparison:",out/"worker_comparison.csv")
    for row in rows:print(row)

if __name__=="__main__":main()
