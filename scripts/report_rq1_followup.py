#!/usr/bin/env python3
"""Offline, local-only paired analysis of RQ1 G versus H-pause."""
import argparse
import csv
import json
import math
import shutil
from array import array
from collections import defaultdict
from pathlib import Path

import numpy as np

KEY = ("split","algorithm","qubits","dataset_seed","subset","budget",
       "repeat","epsilon","merger","patience")

def new_stats():
    return dict(n=0, gs=0., hs=0., gd=0., hd=0., hf=0., early=0,
                early_rel5=0, worse=0,
                differences=array("d"), clusters=defaultdict(lambda: [0.,0.,0.,0.]))

def add(st,g,h):
    gs,hs=int(g["shots"]),int(h["shots"])
    gd,hd=float(g["ideal_tvd"]),float(h["ideal_tvd"])
    hf=float(h["fixed_at_cost_tvd"])
    delta=hd-gd
    cluster=(g["algorithm"],int(g["qubits"]))
    st["n"]+=1
    st["gs"]+=gs; st["hs"]+=hs
    st["gd"]+=gd; st["hd"]+=hd; st["hf"]+=hf
    st["early"]+=hs<int(g["budget"])
    st["early_rel5"]+=hs<int(g["budget"]) and delta<=.05*gd+1e-12
    st["worse"]+=delta>1e-12
    st["differences"].append(delta)
    vals=st["clusters"][cluster]
    vals[0]+=1
    vals[1]+=hs-gs
    vals[2]+=delta
    vals[3]+=hd-hf

def check(g,h):
    if (g["policy"],h["policy"])!=("G","H-pause"):
        raise ValueError("Expected consecutive G and H-pause rows")
    if any(g[k]!=h[k] for k in KEY):
        raise ValueError("Mismatched pairing keys")
    cap=int(g["budget"]); m=len(g["subset"].split("+"))
    for r in (g,h):
        shots=int(r["shots"])
        d=float(r["ideal_tvd"])
        f=float(r["fixed_at_cost_tvd"])
        delta=float(r["delta_vs_fixed_at_cost"])
        if shots<200*m or shots>cap:
            raise ValueError("Shot cap/pilot violated")
        if not (0<=d<=1 and 0<=f<=1 and
                all(math.isfinite(z) for z in (d,f,delta)) and
                abs(d-f-delta)<1e-8):
            raise ValueError("Invalid fidelity/comparator value")
    if abs(float(g["ideal_tvd"])-float(g["fixed_at_cost_tvd"]))>1e-8:
        raise ValueError("G should equal fixed-at-actual-cost")

def interval(stats,nboot,rng):
    a=np.asarray(list(stats["clusters"].values()),dtype=float)
    if len(a)<2:
        return [""]*6
    drawn=a[rng.integers(0,len(a),size=(nboot,len(a)))].sum(axis=1)
    values=drawn[:,1:]/drawn[:,[0]]
    q=np.quantile(values,[.025,.975],axis=0)
    return [float(q[0,0]),float(q[1,0]),float(q[0,1]),
            float(q[1,1]),float(q[0,2]),float(q[1,2])]

def write_csv(path,records):
    if not records: raise ValueError("Empty result table")
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]))
        w.writeheader();w.writerows(records)

def analyze(inp,out,nboot=1200,seed=20261028,allow_partial=False):
    if out.exists():
        raise FileExistsError("Report destination exists; use a new path")
    manifest=json.loads((inp/"manifest.json").read_text())
    if manifest.get("partial") and not allow_partial:
        raise ValueError("Partial source needs --allow-partial")
    if set(manifest.get("policies",[]))!={"G","H-pause"}:
        raise ValueError("Only G,H-pause input supported")
    overall=defaultdict(new_stats)
    by_workload=defaultdict(new_stats)
    n=0
    with (inp/"observations.csv").open(newline="") as f:
        r=csv.DictReader(f)
        while True:
            g=next(r,None)
            if g is None:break
            h=next(r,None)
            if h is None:raise ValueError("Truncated last pair")
            check(g,h)
            key=(len(g["subset"].split("+")),int(g["budget"]),
                 float(g["epsilon"]),g["merger"],int(g["patience"]))
            add(overall[key],g,h)
            add(by_workload[(g["algorithm"],int(g["qubits"]),*key)],g,h)
            n+=1
    if 2*n!=manifest["observations"]:
        raise ValueError("Observation count differs from manifest")
    if len({k[:2] for k in by_workload})!=manifest["groups_evaluated"]:
        raise ValueError("Workload group count differs from manifest")
    if not manifest.get("partial") and manifest["groups_evaluated"]!=88:
        raise ValueError("Expected 88 full-campaign workloads")

    rng=np.random.default_rng(seed)
    paired=[]; summary=[]; stratified=[]
    for key,st in sorted(overall.items()):
        m,cap,eps,merger,patience=key
        count=st["n"]
        ci=interval(st,nboot,rng)
        pair=dict(subset_qpus=m,budget=cap,epsilon=eps,merger=merger,
                  patience=patience,n_pairs=count,n_clusters=len(st["clusters"]),
                  mean_h_minus_g_shots=(st["hs"]-st["gs"])/count,
                  mean_h_minus_g_shots_ci_low=ci[0],
                  mean_h_minus_g_shots_ci_high=ci[1],
                  mean_h_minus_g_ideal_tvd=(st["hd"]-st["gd"])/count,
                  mean_h_minus_g_ideal_tvd_ci_low=ci[2],
                  mean_h_minus_g_ideal_tvd_ci_high=ci[3],
                  p95_h_minus_g_ideal_tvd=float(np.quantile(st["differences"],.95)),
                  fraction_h_worse=st["worse"]/count,
                  mean_h_minus_fixed_at_cost_tvd=(st["hd"]-st["hf"])/count,
                  mean_h_minus_fixed_at_cost_ci_low=ci[4],
                  mean_h_minus_fixed_at_cost_ci_high=ci[5],
                  h_early_fraction=st["early"]/count,
                  h_within_5pct_of_g_early=(
                      st["early_rel5"]/st["early"] if st["early"] else ""))
        paired.append(pair)
        for policy in ("G","H-pause"):
            s=st["gs"] if policy=="G" else st["hs"]
            d=st["gd"] if policy=="G" else st["hd"]
            summary.append(dict(subset_qpus=m,budget=cap,epsilon=eps,
                merger=merger,patience=patience,policy=policy,n=count,
                mean_shots=s/count,savings_vs_ceiling_pct=100*(1-s/count/cap),
                mean_ideal_tvd=d/count))
    for (alg,qubits,m,cap,eps,merger,patience),st in sorted(by_workload.items()):
        stratified.append(dict(algorithm=alg,qubits=qubits,
            subset_qpus=m,budget=cap,epsilon=eps,merger=merger,
            patience=patience,n_pairs=st["n"],
            mean_h_minus_g_shots=(st["hs"]-st["gs"])/st["n"],
            mean_h_minus_g_ideal_tvd=(st["hd"]-st["gd"])/st["n"],
            mean_h_minus_fixed_at_cost_tvd=(st["hd"]-st["hf"])/st["n"]))
    out.mkdir(parents=True)
    write_csv(out/"summary.csv",summary)
    write_csv(out/"paired_effects.csv",paired)
    write_csv(out/"stratified.csv",stratified)
    shutil.copy2(inp/"manifest.json",out/"manifest.json")
    lines=[
      "# RQ1 follow-up — G versus H-pause",
      "",
      "**Exploratory, post-hoc. Not an independent confirmation.**",
      "",
      "Source run: "+manifest["run_id"],
      "",
      "Observations: "+format(2*n,",")+
        "; paired comparisons: "+format(n,",")+
        "; algorithm-size workload groups: "+str(manifest["groups_evaluated"])+".",
      "",
      "Paired 95% intervals resample whole algorithm-size groups "+
        "("+str(nboot)+" bootstrap samples, seed "+str(seed)+").",
      "",
      "## Four-QPU primary comparison: frozen consensus and epsilon 0.005",
      "",
      "| Ceiling | Patience | Mean H minus G shots | Mean H minus G ideal TVD | 95% CI (TVD) |",
      "|---:|---:|---:|---:|---:|",
    ]
    for row in paired:
        if row["subset_qpus"]!=4 or row["merger"]!="consensus_frozen" or row["epsilon"]!=.005:
            continue
        lines.append("| {:,} | {} | {:+.1f} | {:+.6f} | [{:+.6f}, {:+.6f}] |".format(
            row["budget"],row["patience"],row["mean_h_minus_g_shots"],
            row["mean_h_minus_g_ideal_tvd"],
            row["mean_h_minus_g_ideal_tvd_ci_low"],
            row["mean_h_minus_g_ideal_tvd_ci_high"]))
    lines+=["",
      "## Files",
      "",
      "- summary.csv: mean shots and mean ideal TVD by design cell and policy.",
      "- paired_effects.csv: H minus G paired effect, tail, early-only tolerance, "
        "and cluster bootstrap intervals.",
      "- stratified.csv: descriptive effects by algorithm and qubit size.",
      "",
      "## Limitations",
      "",
      "- Synthetic iid resampling from archived noisy-backend histograms, not live QPU streams.",
      "- H-monitor is mathematically redundant with G under fixed synchronized weights.",
      "- The H versus F-at-cost diagnostic selects fixed N retrospectively and is "
        "not a deployable fixed-shot baseline.",
      "- Relative 5% tolerance refers to G ideal TVD, not TVD <= 0.05.",
      "- The report does not compare policies against fixed F at the ceiling.",
      "- Data have previously been inspected; uncertainty intervals do not turn "
        "this study into confirmatory evidence.",
      "- No GitHub Actions, Git publishing, or raw observation copying is performed.",
      ""]
    (out/"REPORT.md").write_text("\n".join(lines))
    return dict(observations=2*n,paired_trials=n,groups=manifest["groups_evaluated"],
                strata=len(overall),summary_rows=len(summary),
                stratified_rows=len(stratified),output=str(out))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input-dir",required=True,type=Path)
    p.add_argument("--output-dir",required=True,type=Path)
    p.add_argument("--bootstrap",type=int,default=1200)
    p.add_argument("--seed",type=int,default=20261028)
    p.add_argument("--allow-partial",action="store_true")
    a=p.parse_args()
    if a.bootstrap<200:p.error("At least 200 bootstrap draws required")
    print(json.dumps(analyze(a.input_dir,a.output_dir,a.bootstrap,a.seed,
                             a.allow_partial),indent=2))

if __name__=="__main__":
    main()
