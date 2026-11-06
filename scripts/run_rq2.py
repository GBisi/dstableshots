#!/usr/bin/env python3
"""RQ2 bounded deterministic shard: exhaustive subsets, fixed and stop arms.

Successful source-data shards are losslessly archived and pushed to main.
Fixtures remain local. No GitHub Actions.
"""
import argparse
import csv
import gzip
import json
import subprocess
from itertools import combinations
from pathlib import Path

from dstableshots.rq0_core import stable_seed, tvd
from dstableshots.rq0_data import fixture_groups, qsimbench_groups, references_and_counts
from dstableshots.rq1_core import sample_stream
from dstableshots.rq2_core import MERGERS, POLICIES, simulate_allocation
from dstableshots.raw_archive import archive_and_publish
from dstableshots.rq2_audit import audit_run

ROOT=Path(__file__).resolve().parents[1]


def code_revision():
    p=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,
                     capture_output=True,text=True,check=True)
    return p.stdout.strip()

SOURCE_COMMIT="90920baa018f408725bc58b1570199b163b90a06"
FIELDS=("arm","split","algorithm","qubits","dataset_seed","subset",
        "subset_qpus","budget","repeat","merger","policy","epsilon",
        "patience","shots","ideal_tvd","stop_reason","per_device_shots",
        "merge_weights","check_total_shots","trace_sha256")


def all_subsets(names):
    names=tuple(sorted(names))
    return [s for m in range(1,len(names)+1)
            for s in combinations(names,m)]


def run(args):
    target=ROOT/"outputs"/("confirmation" if args.independent_confirmation else "rq2")/args.run_id
    if target.exists():
        raise FileExistsError("Run ID already exists; choose a fresh ID")
    target.mkdir(parents=True)
    manifest=dict(run_id=args.run_id,
                  protocol=("protocols/RQ2_LOCAL_INFORMATION_CONFIRMATION_v1.md"
                            if args.independent_confirmation else "protocols/RQ2_v1.md"),
                  dataset=str(args.dataset or args.fixture),
                  source_commit=(args.source_id or SOURCE_COMMIT) if args.dataset else None,
                  split_seed=args.split_seed,
                  independent_confirmation=bool(args.independent_confirmation),
                  group_index=args.group_index,subset_start=args.subset_start,
                  subset_count=args.subset_count,budgets=args.budgets,
                  repeats=args.repeats,epsilons=args.epsilons,
                  patience=args.patience,policies=args.policies,
                  mergers=args.mergers,seed=args.seed,
                  record_traces=bool(args.record_traces),
                  code_commit=code_revision(),status="incomplete",
                  partial=True,note="Synthetic iid replay, not live QPU streams")
    def save_manifest():
        (target/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    save_manifest()
    source=fixture_groups(args.fixture) if args.fixture else qsimbench_groups(args.dataset)
    group=next((g for i,g in enumerate(source) if i==args.group_index),None)
    if group is None:raise ValueError("Source group index not found")
    alg,qubits=group["algorithm"],int(group["size"])
    if args.fixture:
        counts,ideals=group["counts"],group["exact"]
    else:
        counts,ideals,_=references_and_counts(args.dataset,group,verify_circuits=True)
    names=tuple(sorted(next(iter(counts.values()))))
    choices=all_subsets(names)
    if len(names)==8 and len(choices)!=255:
        raise AssertionError("Need exactly 255 nonempty 8-QPU subsets")
    chosen=choices[args.subset_start:args.subset_start+args.subset_count]
    if not chosen:raise ValueError("No subsets in selected shard")
    manifest.update(algorithm=alg,qubits=qubits,source_qpus=len(names),
                    possible_subsets=len(choices),selected_subsets=len(chosen),
                    subset_end_exclusive=args.subset_start+len(chosen))
    save_manifest()
    settings=tuple((eps,pat) for eps in args.epsilons for pat in args.patience)
    rows=0
    trace_file=(gzip.open(target/"allocation_traces.jsonl.gz","wt")
                if args.record_traces else None)
    try:
        with gzip.open(target/"observations.csv.gz","wt",newline="") as f:
            writer=csv.DictWriter(f,FIELDS);writer.writeheader()
            for seed,noisy in sorted(counts.items()):
                ideal=ideals[seed]
                split=("validation" if stable_seed(args.split_seed,alg,qubits)%5==0
                       else "test")
                for ceiling in args.budgets:
                    for repeat in range(args.repeats):
                        streams={name:sample_stream(noisy[name],ceiling,
                            stable_seed(args.seed,alg,qubits,seed,name,
                                        ceiling,repeat,"rq2"))
                            for name in names}
                        for subset in chosen:
                            members=[streams[name] for name in subset]
                            policies=(("single",) if len(subset)==1
                                      else args.policies)
                            for merger in args.mergers:
                                for name in policies:
                                    policy=("static_uniform" if name=="single" else name)
                                    result=simulate_allocation(members,ceiling,policy,
                                        merger,settings=settings,outcomes=len(ideal),
                                        record_trace=args.record_traces)
                                    if trace_file:
                                        trace_file.write(json.dumps(dict(
                                            algorithm=alg,qubits=qubits,seed=seed,
                                            subset=list(subset),budget=ceiling,
                                            repeat=repeat,merger=merger,
                                            policy=name,
                                            decisions=result["decisions"]))+"\n")
                                    def emit(arm,out,eps="",pat=""):
                                        nonlocal rows
                                        writer.writerow(dict(arm=arm,split=split,
                                            algorithm=alg,qubits=qubits,
                                            dataset_seed=seed,subset="+".join(subset),
                                            subset_qpus=len(subset),budget=ceiling,
                                            repeat=repeat,merger=merger,policy=name,
                                            epsilon=eps,patience=pat,shots=out["shots"],
                                            ideal_tvd=f'{tvd(out["estimate"],ideal):.12g}',
                                            stop_reason=out["stop_reason"],
                                            per_device_shots=json.dumps(
                                                out["per_device_shots"].tolist(),
                                                separators=(",",":")),
                                            merge_weights=json.dumps(
                                                out["weights"].tolist(),
                                                separators=(",",":")),
                                            check_total_shots=(
                                                out["check_total_shots"] or ""),
                                            trace_sha256=out["trace_sha256"]))
                                        rows+=1
                                    emit("A_fixed",result["fixed"])
                                    for (eps,pat),out in result["global_stopping"].items():
                                        emit("B_global",out,eps,pat)
            print(f"Completed {alg}/{qubits}; {len(chosen)} subsets; {rows} rows",
                  flush=True)
    finally:
        if trace_file:trace_file.close()
    manifest.update(status="complete",groups_evaluated=1,
                    source_seeds_evaluated=len(counts),observations=rows)
    save_manifest()
    audit=audit_run(target)
    (target/"audit.json").write_text(json.dumps(audit,indent=2)+"\n")
    print(f"RQ2 shard audited: {audit['trials']} trials; {audit['observations']} rows",flush=True)
    print(f"RQ2 shard completed: {target}; rows={rows}",flush=True)
    if args.dataset and not args.defer_publish:
        archive,sha=archive_and_publish(ROOT,target,"rq2",args.run_id)
        print(f"Raw archive pushed to main: {archive} {sha}",flush=True)
    elif args.defer_publish:
        print("Audited source shard retained for percent-prefixed campaign publication",flush=True)
    else:
        print("Fixture retained locally",flush=True)
    return manifest


def arguments():
    p=argparse.ArgumentParser(description=__doc__)
    src=p.add_mutually_exclusive_group(required=True)
    src.add_argument("--dataset",type=Path)
    src.add_argument("--fixture",type=Path)
    p.add_argument("--run-id",required=True)
    p.add_argument("--group-index",required=True,type=int)
    p.add_argument("--subset-start",default=0,type=int)
    p.add_argument("--subset-count",required=True,type=int,
                   help="Explicit shard width (1..255); full 8-QPU coverage=255")
    p.add_argument("--budgets",default="10000")
    p.add_argument("--repeats",type=int,default=1)
    p.add_argument("--epsilons",default="0.005")
    p.add_argument("--patience",default="3,5")
    p.add_argument("--mergers",default="uniform,consensus_frozen")
    p.add_argument("--policies",default=",".join(POLICIES))
    p.add_argument("--seed",type=int,default=20261029)
    p.add_argument("--split-seed",type=int,default=20261029,
                   help="Separate from the replay RNG seed for fresh campaigns")
    p.add_argument("--source-id",default=None,
                   help="Immutable identifier of a new independent source campaign")
    p.add_argument("--independent-confirmation",action="store_true")
    p.add_argument("--defer-publish",action="store_true",
                   help="Campaign handles audited publication and percentage commits")
    p.add_argument("--record-traces",action="store_true")
    a=p.parse_args()
    a.budgets=sorted({int(x) for x in a.budgets.split(",")})
    a.epsilons=sorted({float(x) for x in a.epsilons.split(",")})
    a.patience=sorted({int(x) for x in a.patience.split(",")})
    a.mergers=tuple(a.mergers.split(","))
    a.policies=tuple(a.policies.split(","))
    if a.independent_confirmation and (not a.defer_publish or not a.source_id
                                       or a.source_id == SOURCE_COMMIT
                                       or not a.dataset):
        p.error("Confirmation requires a distinct source-id, dataset and deferred publication")
    if a.source_id and not a.independent_confirmation:
        p.error("source-id override only valid for independent confirmation")
    if (not a.run_id.replace("-","").replace("_","").isalnum()
            or a.group_index<0 or a.subset_start<0
            or a.subset_count<1 or a.subset_count>255
            or a.repeats<1 or not a.budgets
            or any(b<10000 or b%50 for b in a.budgets)
            or not a.epsilons or min(a.epsilons)<=0
            or not a.patience or min(a.patience)<1
            or not a.mergers or len(set(a.mergers))!=len(a.mergers)
            or any(x not in MERGERS for x in a.mergers)
            or not a.policies or len(set(a.policies))!=len(a.policies)
            or any(x not in POLICIES for x in a.policies)):
        p.error("Invalid RQ2 shard settings")
    return a


if __name__=="__main__":
    run(arguments())
