#!/usr/bin/env python3
"""Post-hoc RQ2 B allocation comparison against static uniform at exact stopped shots.

Uses completed immutable RQ2 source-data shards and reconstructs ONLY a
static-uniform prefix from the original deterministic conditional IID streams.
Does not rerun any adaptive scheduler or modify original observations.
Run one audited shard at a time, then pool results by workload cluster.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
from pathlib import Path

import numpy as np

from dstableshots.rq0_core import stable_seed, tvd
from dstableshots.rq0_data import qsimbench_groups, references_and_counts
from dstableshots.rq1_core import sample_stream
from dstableshots.rq2_matched_cost import matched_delta, uniform_prefix

ROOT=Path(__file__).resolve().parents[1]
SOURCE="90920baa018f408725bc58b1570199b163b90a06"
HEADERS=("algorithm","qubits","split_corrected","dataset_seed","subset",
         "subset_qpus","budget","repeat","merger","policy","epsilon",
         "patience","shots","policy_ideal_tvd","uniform_same_shots_ideal_tvd",
         "signed_allocation_delta_tvd","within_relative_1pct",
         "within_relative_5pct","stopped_early")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dataset",type=Path,required=True)
    ap.add_argument("--source-root",type=Path,default=ROOT/"outputs"/"rq2")
    ap.add_argument("--campaign",default="rq2-exhaustive-v1")
    ap.add_argument("--group-index",type=int,required=True)
    ap.add_argument("--subset-start",type=int,required=True)
    ap.add_argument("--subset-end",type=int,required=True)
    ap.add_argument("--budget",type=int,default=40000)
    ap.add_argument("--epsilon",type=float,default=.005)
    ap.add_argument("--patience",type=int,default=3)
    ap.add_argument("--run-id",required=True)
    args=ap.parse_args()
    if not 0<=args.group_index<88 or not 0<=args.subset_start<args.subset_end<=255:
        ap.error("Invalid group/subset slice")
    if args.budget not in (10000,20000,40000,60000):
        ap.error("Original RQ2 source budgets are 10k/20k/40k/60k")
    if args.epsilon not in (.005,.01) or args.patience not in (3,5):
        ap.error("Invalid frozen original RQ2 global detector")
    if not args.run_id.replace("_","").replace("-","").isalnum():
        ap.error("Invalid run id")
    expected=f"{args.campaign}-g{args.group_index:03d}-s{args.subset_start:03d}-{args.subset_end:03d}"
    shard=args.source_root/expected
    meta=json.loads((shard/"manifest.json").read_text())
    audit=json.loads((shard/"audit.json").read_text())
    if (meta.get("status")!="complete" or audit.get("status")!="verified"
            or meta.get("source_commit")!=SOURCE
            or int(meta.get("group_index",-1))!=args.group_index
            or int(meta.get("subset_start",-1))!=args.subset_start
            or int(meta.get("subset_end_exclusive",-1))!=args.subset_end):
        raise ValueError("Source shard is not the audited original completed RQ2 experiment")
    output=ROOT/"outputs"/"rq2_matched_cost"/args.run_id
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    (output/"manifest.json").write_text(json.dumps({
        "status":"incomplete","source_shard":str(shard),"dataset":str(args.dataset),
        "source_commit":SOURCE,"group_index":args.group_index,
        "subset_slice":[args.subset_start,args.subset_end],
        "budget":args.budget,"epsilon":args.epsilon,"patience":args.patience,
        "evaluation":"static uniform at exactly each B stopping policy shot count",
        "source_split_correction":20261026,
        "note":"Exploratory conditional-iid replay from archived histograms; no new hardware measurement",
    },indent=2)+"\n")
    source=qsimbench_groups(args.dataset,args.group_index+1)
    group=next((g for i,g in enumerate(source) if i==args.group_index),None)
    if group is None:
        raise ValueError("Unable to locate source algorithm-size group")
    alg,qubits=group["algorithm"],int(group["size"])
    if (alg,qubits)!=(meta["algorithm"],int(meta["qubits"])):
        raise ValueError("Original RQ2 source group and dataset differ")
    counts,ideals,_=references_and_counts(args.dataset,group,verify_circuits=True)
    streams_by_trial={}
    scored=0
    uniforms=0
    cache={}
    split=("validation" if stable_seed(20261026,alg,qubits)%5==0 else "test")
    with gzip.open(shard/"observations.csv.gz","rt",newline="") as raw, \
            (output/"paired_matched_shots.csv").open("w",newline="") as outfile:
        reader=csv.DictReader(raw)
        writer=csv.DictWriter(outfile,fieldnames=HEADERS)
        writer.writeheader()
        for row in reader:
            if (row["arm"]!="B_global" or int(row["budget"])!=args.budget
                    or float(row["epsilon"])!=args.epsilon
                    or int(row["patience"])!=args.patience
                    or int(row["subset_qpus"])<2):
                continue
            seed=int(row["dataset_seed"])
            repeat=int(row["repeat"])
            total=int(row["shots"])
            members=tuple(row["subset"].split("+"))
            merger=row["merger"]
            trial=(seed,args.budget,repeat)
            if trial not in streams_by_trial:
                streams_by_trial[trial]={
                    q:sample_stream(counts[seed][q],args.budget,
                      stable_seed(meta["seed"],alg,qubits,seed,q,args.budget,repeat,"rq2"))
                    for q in sorted(counts[seed])
                }
            reference=ideals[seed]
            streams=[streams_by_trial[trial][q] for q in members]
            key=(trial,members,merger,total)
            result=cache.get(key)
            if result is None:
                result=uniform_prefix(streams,total,merger,outcomes=len(reference))
                cache[key]=result
            recorded_weights=np.asarray(json.loads(row["merge_weights"]))
            if not np.allclose(recorded_weights,result["weights"],atol=1e-12):
                raise ValueError("Reconstructed frozen weights mismatch source policy")
            baseline=tvd(result["estimate"],reference)
            measured=float(row["ideal_tvd"])
            if row["policy"]=="static_uniform":
                uniforms+=1
                if abs(baseline-measured)>5e-10:
                    raise ValueError("Uniform-prefix reconstruction disagrees with immutable original RQ2 source")
            delta=matched_delta(measured,baseline)
            writer.writerow(dict(
                algorithm=alg,qubits=qubits,split_corrected=split,dataset_seed=seed,
                subset=row["subset"],subset_qpus=len(members),budget=args.budget,
                repeat=repeat,merger=merger,policy=row["policy"],
                epsilon=args.epsilon,patience=args.patience,shots=total,
                policy_ideal_tvd=measured,uniform_same_shots_ideal_tvd=baseline,
                signed_allocation_delta_tvd=delta["delta_tvd"],
                within_relative_1pct=int(delta["within_relative_1pct"]),
                within_relative_5pct=int(delta["within_relative_5pct"]),
                stopped_early=int(total<args.budget)))
            scored+=1
    if scored==0 or uniforms==0:
        raise ValueError("No matched source policy results or no static uniform validation rows")
    manifest=json.loads((output/"manifest.json").read_text())
    manifest.update(status="complete",matched_rows=scored,uniform_self_checks=uniforms)
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"Matched-shot scoring complete: {scored} B rows, {uniforms} static-uniform validation rows")
    print(f"Results: {output}")


if __name__=="__main__":
    main()
