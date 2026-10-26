"""RQ1 comparison of stopping architectures with workload-cluster uncertainty."""
from __future__ import annotations
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path
import numpy as np

SUMMARY = ["split","merger","budget","epsilon","subset_size","method","n",
           "mean_shots","median_shots","mean_tvd","median_tvd","p95_tvd",
           "success_at_0p05","early_stop_rate"]
STRATIFIED = ["split","algorithm","qubits","merger","budget","epsilon",
              "subset_size","method","n","mean_shots","mean_tvd","success_at_0p05"]
PAIRED = ["split","merger","budget","epsilon","subset_size","contrast","n_clusters",
          "n_trials","delta_shots","delta_shots_ci_lo","delta_shots_ci_hi",
          "delta_tvd","delta_tvd_ci_lo","delta_tvd_ci_hi"]


def csv_write(path,header,rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=header)
        w.writeheader();w.writerows(rows)


def aggregate(path):
    values=defaultdict(list);sizes=defaultdict(list)
    with gzip.open(path,"rt",newline="",encoding="utf-8") as stream:
        for record in csv.DictReader(stream):
            common=(record["split"],record["merger"],int(record["budget"]),
                    float(record["epsilon"]),int(record["subset_size"]),record["method"])
            shots=int(record["shots"])
            entry=(shots,float(record["ideal_tvd"]),
                   int(record["success_at_0p05"]),int(shots < int(record["budget"])))
            values[common].append(entry)
            sizes[(record["split"],record["algorithm"],int(record["qubits"]),*common[1:])].append(entry)
    overall=[];strata=[]
    for key in sorted(values):
        obs=np.asarray(values[key]); n=len(obs)
        overall.append(dict(zip(SUMMARY,[*key,n,float(obs[:,0].mean()),
            float(np.median(obs[:,0])),float(obs[:,1].mean()),
            float(np.median(obs[:,1])),float(np.quantile(obs[:,1],.95)),
            float(obs[:,2].mean()),float(obs[:,3].mean())])))
    for key in sorted(sizes):
        obs=np.asarray(sizes[key]);n=len(obs)
        strata.append(dict(zip(STRATIFIED,[*key,n,float(obs[:,0].mean()),
            float(obs[:,1].mean()),float(obs[:,2].mean())])))
    return overall,strata


def paired(path,iterations=1200):
    """Pair identical circuit/subset/seed/stream/cap; resample algorithm-size clusters."""
    accum=defaultdict(lambda:[0.,0.,0])
    counts=defaultdict(int)
    previous_key=None;buffer={}
    contrasts=(("L","G"),("H","G"),("H","L"),("L","F"),("G","F"),("H","F"),
               ("SS-single","F-single"))
    def complete(key,by_method):
        if key is None:return
        split,alg,qubits,subset,budget,repeat,epsilon,merger=key
        for lhs,rhs in contrasts:
            if lhs not in by_method or rhs not in by_method:continue
            outer=(split,merger,int(budget),float(epsilon),len(subset.split("+")),f"{lhs}-{rhs}")
            pair=(outer,(alg,qubits))
            stat=accum[pair]
            stat[0]+=by_method[lhs][0]-by_method[rhs][0]
            stat[1]+=by_method[lhs][1]-by_method[rhs][1]
            stat[2]+=1
            counts[outer]+=1
    with gzip.open(path,"rt",newline="",encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key=(row["split"],row["algorithm"],int(row["qubits"]),row["subset"],
                 int(row["budget"]),int(row["repeat"]),float(row["epsilon"]),row["merger"])
            if key!=previous_key:
                complete(previous_key,buffer)
                previous_key=key;buffer={}
            if row["method"] in buffer:
                raise ValueError("Duplicated policy in matched RQ1 trial")
            buffer[row["method"]]=(int(row["shots"]),float(row["ideal_tvd"]))
    complete(previous_key,buffer)
    clusters=defaultdict(list)
    for (outer,cluster),(cost,error,n) in accum.items():
        clusters[outer].append((cost/n,error/n))
    output=[]
    for outer in sorted(clusters):
        arr=np.asarray(clusters[outer],dtype=float)
        mean=arr.mean(axis=0)
        ci=[("",""),("","")]
        if len(arr)>=2:
            rng=np.random.default_rng(20261026)
            boots=arr[rng.integers(0,len(arr),size=(iterations,len(arr)))].mean(axis=1)
            ci=[tuple(np.quantile(boots[:,j],[.025,.975])) for j in (0,1)]
        output.append(dict(zip(PAIRED,[*outer,len(arr),counts[outer],
                  mean[0],*ci[0],mean[1],*ci[1]])))
    return output


def plot_frontier(records,out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for merger in ("uniform","consensus_frozen"):
        fig,ax=plt.subplots(figsize=(8,5))
        for m in (2,3,4):
            for method in ("F","L","G","H"):
                group=sorted((r for r in records if r["split"]=="test" and
                    r["merger"]==merger and r["subset_size"]==m and
                    r["method"]==method and r["epsilon"]==.005),key=lambda r:r["budget"])
                if group:
                    ax.plot([r["mean_shots"] for r in group],
                            [r["mean_tvd"] for r in group],marker="o",label=f"{method}, {m} QPUs")
        ax.set_title(f"RQ1 fidelity vs executed shots: {merger}, eps=0.005")
        ax.set_xlabel("Mean total executed shots across selected QPUs")
        ax.set_ylabel("Mean TVD to exact ideal distribution (lower is better)")
        ax.grid(alpha=.2)
        ax.legend(fontsize=8,ncol=2)
        fig.tight_layout()
        fig.savefig(out/f"fidelity_vs_shots_{merger}.png",dpi=140)
        plt.close(fig)


def analyze(raw,out):
    out.mkdir(parents=True,exist_ok=True)
    rows,strata=aggregate(raw/"observations.csv.gz")
    effects=paired(raw/"observations.csv.gz")
    csv_write(out/"summary.csv",SUMMARY,rows)
    csv_write(out/"stratified.csv",STRATIFIED,strata)
    csv_write(out/"paired_effects.csv",PAIRED,effects)
    for file in ("manifest.json","reference_diagnostics.json"):
        (out/file).write_bytes((raw/file).read_bytes())
    plot_frontier(rows,out)
    cfg=json.loads((raw/"manifest.json").read_text())
    lines=[f"# RQ1 results: {cfg['run_id']}","",
           f"- Status: {'PARTIAL/SMOKE - NOT scientific evidence' if cfg['partial'] else 'FULL'}",
           f"- Workload groups: {cfg['groups_evaluated']}; observation rows: {cfg['observations']}",
           f"- Max budgets: {cfg['budgets']} total shots; epsilons: {cfg['epsilons']}",
           "- Frozen pilot: 200 target-circuit shots per device; no calibration circuits.",
           "- Alpha: uniform or consensus learned from the 200-shot pilot, then frozen.",
           "- Fixed slot plan; paused QPU shots are not reassigned.",
           "- No true measured chronological order: synthetic iid draws from stored noisy aggregate counts.",
           "","## Held-out results (primary epsilon 0.005)","",
           "| Merger | QPUs | Budget ceiling | Architecture | Executed shots mean | Mean ideal TVD | TVD<=0.05 | Used fewer than cap |",
           "|---|---:|---:|---|---:|---:|---:|---:|"]
    for r in rows:
        if r["split"]!="test" or r["epsilon"]!=.005 or r["subset_size"]==1:continue
        lines.append(f"| {r['merger']} | {r['subset_size']} | {r['budget']} | {r['method']} | "
                     f"{r['mean_shots']:.0f} | {r['mean_tvd']:.5f} | "
                     f"{r['success_at_0p05']:.1%} | {r['early_stop_rate']:.1%} |")
    lines += ["","## Interpretation safeguards","",
             "- Compare BOTH shot savings and ideal TVD; stopping is not a fidelity guarantee.",
             "- Original StableShots compares cumulative estimates to snapshots three batches earlier; its step size shrinks relative to sample size, regardless of ideal truth.",
             "- RQ1 weight-freezing consensus is NOT the continuously recomputed consensus of RQ0.",
             "- QPUs halted in L/H retain their current estimate and fixed merge weight.",
             "- Statistical intervals resample algorithm-size clusters, not replay draws.",
             "- Fixed-at-cap is not a matched-actual-shot comparator; interpret the cost/fidelity frontier.",
             "- Source is fake backend noise simulation, not real QPU measurement traces.",
             "","## Reports","",
             "- summary.csv: shot cost, fidelity and cap-saving frequency by architecture.",
             "- paired_effects.csv: matched stopping-policy contrasts with workload-cluster intervals.",
             "- stratified.csv: algorithm/qubit-size breakdown.",
             "- fidelity_vs_shots_*.png: held-out fidelity/cost frontiers.",
             "- resource_summary.json and resource_timeseries.csv: CPU/RAM diagnostics.",
             "- Full per-trial observations remain local in outputs/rq1/<run-id>/."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
