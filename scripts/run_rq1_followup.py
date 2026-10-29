#!/usr/bin/env python3
"""RQ1 mechanism follow-up: new exploratory evaluation, never modifies frozen results."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from dstableshots.rq0_core import stable_seed, tvd
from dstableshots.rq0_data import qsimbench_groups, fixture_groups, references_and_counts
from dstableshots.rq1_core import sample_stream, simulate_distributed
from dstableshots.rq1_followup import monitoring_only_h, fixed_at_actual_shots
from dstableshots.raw_archive import archive_and_publish
from run_rq1 import selected_subsets

ROOT=Path(__file__).resolve().parents[1]
FIELDS=("split","algorithm","qubits","dataset_seed","subset","budget",
        "repeat","epsilon","merger","patience","policy","shots","ideal_tvd",
        "fixed_at_cost_tvd","delta_vs_fixed_at_cost","stop_reason")

def run(args):
    target=ROOT/"outputs"/"rq1_followup"/args.run_id
    if target.exists(): raise FileExistsError(target)
    target.mkdir(parents=True)
    manifest=dict(run_id=args.run_id,protocol="protocols/RQ1_followup_v1.md",
                  dataset=str(args.dataset or args.fixture),source_commit="90920baa018f408725bc58b1570199b163b90a06" if args.dataset else None,
                  budgets=args.budgets,repeats=args.repeats,epsilons=args.epsilons,
                  patience=args.patience,policies=args.policies,subset_per_size=args.subsets_per_size,
                  seed=args.seed,partial=bool(args.fixture or args.max_groups),
                  note="Exploratory synthetic iid replay; actual-cost comparator selected after stopping")
    (target/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    source=fixture_groups(args.fixture) if args.fixture else qsimbench_groups(args.dataset,args.max_groups)
    rows=0
    groups=0
    with (target/"observations.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,FIELDS);writer.writeheader()
        for group in source:
            if args.max_groups and groups>=args.max_groups:break
            alg=group["algorithm"]; qubits=int(group["size"]);groups+=1
            if args.fixture:
                counts,exact=group["counts"],group["exact"]
            else:
                counts,exact,_=references_and_counts(args.dataset,group,verify_circuits=True)
            split="validation" if stable_seed(args.seed,alg,qubits)%5==0 else "test"
            for dataset_seed,noisy in sorted(counts.items()):
                names=tuple(sorted(noisy))
                if len(names)<2: continue
                chosen=(selected_subsets(names,alg,qubits,args.subsets_per_size)
                        if len(names)>=4 else [names])
                ideal=exact[dataset_seed]
                for cap in args.budgets:
                    for repeat in range(args.repeats):
                        streams={b:sample_stream(noisy[b],cap,
                            stable_seed(args.seed,alg,qubits,dataset_seed,b,cap,repeat,"rq1"))
                            for b in names}
                        for subset in chosen:
                            members=[streams[b] for b in subset]
                            for eps in args.epsilons:
                                for merge in ("uniform","consensus_frozen"):
                                    for patience in args.patience:
                                        for policy in args.policies:
                                            if policy=="H-monitor":
                                                result=monitoring_only_h(
                                                    members,cap,eps,merger=merge,
                                                    patience=patience,outcomes=len(ideal))
                                            elif patience==3:
                                                result=simulate_distributed(
                                                    members,cap,eps,"H" if policy=="H-pause" else "G",
                                                    merge,outcomes=len(ideal))
                                            else:
                                                # Frozen original core supports a custom patience
                                                result=simulate_distributed(
                                                    members,cap,eps,"H" if policy=="H-pause" else "G",
                                                    merge,patience=patience,outcomes=len(ideal))
                                            fixed=fixed_at_actual_shots(members,result["shots"],
                                                merger=merge,outcomes=len(ideal))
                                            actual=tvd(result["estimate"],ideal)
                                            fc=tvd(fixed["estimate"],ideal)
                                            writer.writerow(dict(split=split,algorithm=alg,qubits=qubits,
                                                dataset_seed=dataset_seed,subset="+".join(subset),
                                                budget=cap,repeat=repeat,epsilon=eps,merger=merge,
                                                patience=patience,policy=policy,shots=result["shots"],
                                                ideal_tvd=f"{actual:.12g}",fixed_at_cost_tvd=f"{fc:.12g}",
                                                delta_vs_fixed_at_cost=f"{actual-fc:.12g}",
                                                stop_reason=result["stop_reason"]))
                                            rows+=1
            print(f"Completed {alg}/{qubits}; rows {rows}",flush=True)
    manifest.update(groups_evaluated=groups,observations=rows)
    (target/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"Exploratory observations saved to {target}",flush=True)
    if args.dataset:
        archive,sha=archive_and_publish(ROOT,target,"rq1followup",args.run_id)
        print(f"Raw archive pushed to main: {archive} {sha}",flush=True)
    else:
        print("Fixture retained locally",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument("--dataset",type=Path)
    source.add_argument("--fixture",type=Path)
    p.add_argument("--run-id",required=True)
    p.add_argument("--budgets",default="10000,40000")
    p.add_argument("--epsilons",default="0.005")
    p.add_argument("--patience",default="3,5")
    p.add_argument("--policies",default="G,H-pause,H-monitor",
                   help="Comma-separated subset of G,H-pause,H-monitor. "
                        "Use G,H-pause for full follow-up; H-monitor is a validation control.")
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--subsets-per-size",type=int,default=4)
    p.add_argument("--max-groups",type=int,default=None)
    p.add_argument("--seed",type=int,default=20261026)
    a=p.parse_args()
    a.budgets=sorted({int(x) for x in a.budgets.split(",")})
    a.epsilons=sorted({float(x) for x in a.epsilons.split(",")})
    a.patience=sorted({int(x) for x in a.patience.split(",")})
    a.policies=tuple(x.strip() for x in a.policies.split(","))
    if (not a.policies or len(a.policies)!=len(set(a.policies)) or
            any(x not in {"G","H-pause","H-monitor"} for x in a.policies)):
        p.error("--policies must contain distinct members of G,H-pause,H-monitor")
    if not a.run_id.replace("-","").replace("_","").isalnum() or a.repeats<1 or a.subsets_per_size<1:
        p.error("Invalid run identification or repeat count")
    if not a.budgets or min(a.budgets)<1600 or min(a.epsilons)<=0 or min(a.patience)<1:
        p.error("Invalid budget or detector settings")
    run(a)
