#!/usr/bin/env python3
"""Analyze complete, audited RQ0-v2 or independent-confirmation raw shards.

Streaming analysis: no new simulations, no ideal information enters policies.
"""
from __future__ import annotations
import argparse
import csv
import gzip
import json
import math
from array import array
from collections import defaultdict
from pathlib import Path
import numpy as np
from dstableshots.rq0_core import stable_seed

ROOT=Path(__file__).resolve().parents[1]
BUDGETS=(10000,20000,40000,60000,80000,100000)
POLICIES=("static_uniform","static_pilot","DSS_HA","VAR_HA")


class Stat:
    __slots__=("n","total","target","shot_total","early","good1","good5",
               "early1","early5","hist")
    def __init__(self):
        self.n=0;self.total=0.0;self.target=0;self.shot_total=0
        self.early=0;self.good1=0;self.good5=0;self.early1=0;self.early5=0
        self.hist=None
    def add(self,x,shots=0,baseline=None,budget=None,quantile=False):
        self.n+=1;self.total+=x;self.shot_total+=shots
        self.target+=int(baseline is None and x<=0.05)
        if baseline is not None:
            early=shots<budget
            g1=x<=0.01*baseline+1e-12
            g5=x<=0.05*baseline+1e-12
            self.early+=int(early);self.good1+=int(g1);self.good5+=int(g5)
            self.early1+=int(early and g1);self.early5+=int(early and g5)
        if quantile:
            if self.hist is None:self.hist=array("I",[0])*20001
            self.hist[max(0,min(20000,int(round((x+1)*10000))))]+=1
    def mean(self):return self.total/self.n
    def p95(self):
        if self.hist is None:return ""
        target=math.ceil(.95*self.n);total=0
        for i,num in enumerate(self.hist):
            total+=num
            if total>=target:return (i-10000)/10000
        raise AssertionError("Histogram underflow")


def write(path,columns,rows,compress=False):
    opener=gzip.open if compress else open
    with opener(path,"wt",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=columns);writer.writeheader()
        for row in rows:writer.writerow(row)


def source_files(campaign,stage):
    if stage=="rq0":
        for group in range(88):
            yield ROOT/"outputs/rq0"/f"{campaign}-r0-g{group:03d}"/"observations.csv.gz"
    else:
        for group in range(88):
            for start in range(0,255,16):
                end=min(start+16,255)
                yield (ROOT/"outputs/confirmation"/
                    f"{campaign}-cf-g{group:03d}-s{start:03d}-{end:03d}"/
                    "observations.csv.gz")


def finalize_rq0(campaign):
    dest=ROOT/"results/rq0"/campaign
    if dest.exists():raise FileExistsError(dest)
    dest.mkdir(parents=True)
    cells=defaultdict(Stat);workloads=defaultdict(Stat);subsets=defaultdict(Stat)
    interactions=defaultdict(Stat);paired=defaultdict(Stat)
    paired_clusters=defaultdict(Stat)
    rows=0
    for filename in source_files(campaign,"rq0"):
        if not filename.is_file():raise FileNotFoundError(filename)
        pending_key=None;pending={}
        def finish_pair():
            if pending_key is None:return
            if set(pending)!=set(("uniform","pool","consensus","robust_consensus")):
                raise ValueError("RQ0 paired methods missing")
            for merger in ("pool","consensus","robust_consensus"):
                k=(pending_key[0],pending_key[1],pending_key[2],
                   pending_key[3],merger)
                delta=pending[merger]-pending["uniform"]
                paired[k].add(delta,quantile=True)
                paired_clusters[(k,pending_key[4],pending_key[5])].add(delta)
        with gzip.open(filename,"rt",newline="") as f:
            for r in csv.DictReader(f):
                rows+=1
                split=r["split"];m=int(r["subset_size"])
                alg=r["algorithm"];q=r["qubits"];subset=r["subset"]
                alloc=r["allocation"];b=int(r["budget"]);method=r["policy"]
                error=float(r["ideal_tvd"])
                cells[(split,m,alloc,b,method)].add(error,quantile=True)
                workloads[(split,alg,q,m,alloc,b,method)].add(error)
                subsets[(split,subset,m,alloc,b,method)].add(error)
                interactions[(alg,q,subset,m,alloc,b,method)].add(error)
                if m==1:continue
                new=(split,m,alloc,b,alg,q,subset,r["dataset_seed"],r["repeat"])
                if pending_key is not None and new!=pending_key:
                    finish_pair()
                    pending={}
                pending_key=new
                if method in pending:raise ValueError("RQ0 duplicate within cell")
                pending[method]=error
            finish_pair()
    if rows!=15713280:raise ValueError(f"Incomplete RQ0 v2: {rows} != 15713280")
    def avg(keys,stats,with_tail=False):
        for k,v in sorted(stats.items()):
            row=dict(zip(keys,k),n=v.n,mean_ideal_tvd=v.mean(),
                     target_tvd_le_0p05_fraction=v.target/v.n)
            if with_tail:row["p95_ideal_tvd_approx"]=v.p95()
            yield row
    a=("split","subset_size","allocation","budget","policy")
    b=("split","algorithm","qubits","subset_size","allocation","budget","policy")
    c=("split","subset","subset_size","allocation","budget","policy")
    d=("algorithm","qubits","subset","subset_size","allocation","budget","policy")
    suffix=("n","mean_ideal_tvd","target_tvd_le_0p05_fraction")
    write(dest/"summary.csv",a+suffix+("p95_ideal_tvd_approx",),
          avg(a,cells,with_tail=True))
    write(dest/"by_workload.csv",b+suffix,avg(b,workloads))
    write(dest/"by_exact_subset.csv",c+suffix,avg(c,subsets))
    write(dest/"by_workload_subset.csv.gz",d+suffix,avg(d,interactions),
          compress=True)
    def paired_rows():
        for k,v in sorted(paired.items()):
            row=dict(zip(a,k),n=v.n,mean_signed_delta_tvd=v.mean(),
                     p95_signed_delta_tvd_approx=v.p95(),
                     workload_clusters="",cluster_ci95_low="",cluster_ci95_high="")
            # Preselected primary scaling readout: 40k, held-out split,
            # with algorithm-size grouped sampling uncertainty.
            if k[0]=="test" and k[3]==40000:
                group=[s for (key,_,_),s in paired_clusters.items() if key==k]
                row["workload_clusters"]=len(group)
                if len(group)>1:
                    totals=np.asarray([s.total for s in group],dtype=float)
                    counts=np.asarray([s.n for s in group],dtype=float)
                    rng=np.random.default_rng(20261106)
                    draw=rng.integers(0,len(group),size=(1200,len(group)))
                    boot=totals[draw].sum(axis=1)/counts[draw].sum(axis=1)
                    row["cluster_ci95_low"]=float(np.quantile(boot,.025))
                    row["cluster_ci95_high"]=float(np.quantile(boot,.975))
            yield row
    write(dest/"paired_vs_uniform.csv",
          a+("n","mean_signed_delta_tvd","p95_signed_delta_tvd_approx",
             "workload_clusters","cluster_ci95_low","cluster_ci95_high"),
          paired_rows())
    chosen=[(k,v) for k,v in sorted(cells.items())
            if k[0]=="test" and k[2]=="equal" and k[3]==40000
            and k[1] in (2,4,8) and k[4] in ("uniform","consensus","robust_consensus")]
    lines=["# RQ0 v2 — All-subset fidelity versus shot cost","",
           f"**Complete:** {rows:,} policy records; 88 algorithm-size groups; "
           "247 multi-QPU subsets; eight singleton baselines.","",
           "## Selected held-out results, equal allocation, B=40k","",
           "| M | Method | Mean ideal TVD | TVD <= 0.05 |",
           "|---:|---|---:|---:|"]
    lines.extend(f"| {k[1]} | {k[4]} | {s.mean():.6f} | {s.target/s.n:.2%} |"
                 for k,s in chosen)
    lines+=["","## Complete results",
            "See summary.csv, by_workload.csv, by_exact_subset.csv,",
            "by_workload_subset.csv.gz, and paired_vs_uniform.csv.",
            "At fixed 40k on the test split, paired_vs_uniform.csv includes",
            "workload-cluster bootstrap intervals (1200 resamples, unadjusted);",
            "other comparisons have no interval and remain descriptive.",
            "All comparisons are exploratory conditional replay, not physical QPU data.",
            "No ideal/reference data informed any deployable method."]
    (dest/"REPORT.md").write_text("\n".join(lines)+"\n")
    (dest/"analysis_manifest.json").write_text(json.dumps(
        dict(status="complete",study="RQ0v2",observations=rows,groups=88,
             subset_sizes=list(range(2,9)),source_is_exploratory=True),indent=2)+"\n")
    return rows


def finalize_confirmation(campaign):
    dest=ROOT/"results/confirmation"/campaign
    if dest.exists():raise FileExistsError(dest)
    dest.mkdir(parents=True)
    absolute=defaultdict(Stat); paired=defaultdict(Stat)
    stopping=defaultdict(Stat); clusters=defaultdict(Stat)
    rows=0; source_ids=set()
    def finish_trial(k,policy_values,alg,qubits,split):
        if k is None:return
        _,subset,bs,_,merger=k
        m=len(subset.split("+")); b=int(bs)
        if set(policy_values)!=({"single"} if m==1 else set(POLICIES)):
            raise ValueError("Missing matched allocation policies")
        for method,(fixed,stop) in policy_values.items():
            if fixed is None or stop is None:raise ValueError("Missing A/B arm")
            value,shots=fixed;stopped,used=stop
            absolute[(split,m,b,merger,method,"A_fixed")].add(
                value,shots=shots,quantile=True)
            absolute[(split,m,b,merger,method,"B_global")].add(
                stopped,shots=used,quantile=True)
            stopping[(split,m,b,merger,method)].add(
                stopped-value,shots=used,baseline=value,budget=b,quantile=True)
        if m>1:
            for rhs in ("VAR_HA","static_pilot","static_uniform"):
                lhs="DSS_HA"
                delta=policy_values[lhs][0][0]-policy_values[rhs][0][0]
                key=(split,m,b,merger,lhs,rhs)
                paired[key].add(delta,quantile=True)
                if b==40000 and merger=="uniform" and rhs=="VAR_HA":
                    clusters[(split,alg,qubits)].add(delta)
    for path in source_files(campaign,"confirmation"):
        if not path.is_file():raise FileNotFoundError(path)
        meta=json.loads((path.parent/"manifest.json").read_text())
        if not meta.get("independent_confirmation"):raise ValueError("Not independent source")
        source_ids.add(meta["source_commit"])
        alg=meta["algorithm"];qubits=meta["qubits"]
        split=("validation" if stable_seed(20261107,alg,qubits)%5==0
               else "test")
        pending=None;policy_values={}
        with gzip.open(path,"rt",newline="") as file:
            for r in csv.DictReader(file):
                rows+=1
                key=(r["dataset_seed"],r["subset"],r["budget"],r["repeat"],r["merger"])
                if pending is not None and key!=pending:
                    finish_trial(pending,policy_values,alg,qubits,split)
                    policy_values={}
                pending=key
                p=r["policy"]
                if p not in policy_values:policy_values[p]=[None,None]
                value=(float(r["ideal_tvd"]),int(r["shots"]))
                if r["arm"]=="A_fixed":policy_values[p][0]=value
                elif r["arm"]=="B_global":policy_values[p][1]=value
                else:raise ValueError("Unknown arm")
            finish_trial(pending,policy_values,alg,qubits,split)
    if rows!=31553280:raise ValueError(f"Confirmation not complete: {rows}")
    if len(source_ids)!=1:raise ValueError("Mixed independent source identifiers")
    a=("split","subset_size","budget","merger","policy","arm")
    write(dest/"absolute_ideal_fidelity.csv",
          a+("n","mean_ideal_tvd","p95_ideal_tvd_approx",
             "target_tvd_le_0p05_fraction","mean_shots"),
          (dict(zip(a,k),n=s.n,mean_ideal_tvd=s.mean(),
                p95_ideal_tvd_approx=s.p95(),
                target_tvd_le_0p05_fraction=s.target/s.n,
                mean_shots=s.shot_total/s.n)
           for k,s in sorted(absolute.items())))
    b=("split","subset_size","budget","merger","lhs","rhs")
    write(dest/"matched_allocation_effects.csv",
          b+("n","mean_signed_delta_tvd","p95_signed_delta_tvd_approx"),
          (dict(zip(b,k),n=s.n,mean_signed_delta_tvd=s.mean(),
                p95_signed_delta_tvd_approx=s.p95())
           for k,s in sorted(paired.items())))
    c=("split","subset_size","budget","merger","policy")
    write(dest/"stopping_vs_fixed.csv",
          c+("n","mean_signed_degradation","p95_signed_degradation_approx",
             "mean_shots_saved","early_stop_fraction","within1pct_all",
             "within5pct_all","within1pct_early","within5pct_early"),
          (dict(zip(c,k),n=s.n,mean_signed_degradation=s.mean(),
                p95_signed_degradation_approx=s.p95(),
                mean_shots_saved=k[2]-absolute[k+("B_global",)].shot_total/s.n,
                early_stop_fraction=s.early/s.n,
                within1pct_all=s.good1/s.n,within5pct_all=s.good5/s.n,
                within1pct_early=s.early1/s.early if s.early else "",
                within5pct_early=s.early5/s.early if s.early else "")
           for k,s in sorted(stopping.items())))
    group=[s for (split,_,_),s in clusters.items() if split=="test"]
    primary=None;ci=None
    if len(group)>=2:
        totals=np.asarray([s.total for s in group])
        ns=np.asarray([s.n for s in group])
        primary=float(totals.sum()/ns.sum())
        rng=np.random.default_rng(20261107)
        index=rng.integers(0,len(group),size=(1200,len(group)))
        values=totals[index].sum(axis=1)/ns[index].sum(axis=1)
        ci=[float(np.quantile(values,.025)),float(np.quantile(values,.975))]
    report=[
        "# Fresh-source local-information confirmation: exhaustive QPU subsets","",
        f"**Complete:** {rows:,} records, all 247 multi-QPU subsets,",
        "all eight singleton controls and 88 algorithm-size groups.","",
        "## Primary endpoint",
        "Matched ideal TVD (DSS_HA minus VAR_HA) at the fixed",
        "**40,000 total-shot** budget, uniform merging, test workloads,",
        "pooled across all M=2..8. Negative favors DSS_HA.",
        f"**Mean paired effect:** {primary}; **95% workload-cluster CI:** {ci}.",
        "Practical minimum benefit under discussion: -0.001 absolute TVD.",
        "",
        "## Independent outcomes",
        "absolute_ideal_fidelity.csv: noiseless-reference TVD, shot cost, target success.",
        "matched_allocation_effects.csv: paired fixed-budget policy comparisons.",
        "stopping_vs_fixed.csv: signed stop-minus-fixed ideal TVD, shot savings",
        "and distinct relative preservation rates over all versus early stops.",
        "",
        "## Limits",
        "Source independence requires independent verification of the attested",
        "fresh data provenance; a distinct source ID is not proof of independence.",
        "The measurements still represent simulation streams, not physical QPUs.",
        "Secondary effects are exploratory and not multiplicity-adjusted.",
    ]
    (dest/"REPORT.md").write_text("\n".join(report)+"\n")
    (dest/"analysis_manifest.json").write_text(json.dumps(
        dict(status="complete",study="independent-confirmation",rows=rows,
             groups=88,subsets=247,source_id=next(iter(source_ids)),
             primary_mean_delta_tvd=primary,primary_cluster_CI95=ci,
             bootstrap_draws=1200,bootstrap_seed=20261107,
             primary_test_clusters=len(group)),indent=2)+"\n")
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage",choices=("rq0","confirmation"),required=True)
    p.add_argument("--campaign-id",required=True)
    args=p.parse_args()
    n=(finalize_rq0(args.campaign_id) if args.stage=="rq0"
       else finalize_confirmation(args.campaign_id))
    print(json.dumps({"stage":args.stage,"rows":n,"status":"complete"},indent=2),
          flush=True)


if __name__=="__main__":
    main()
