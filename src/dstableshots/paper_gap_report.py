"""Compact descriptive and workload-cluster results for paper gaps G1/G3/G4.

Each algorithm-size group contributes a cluster; nested subsets and synthetic
repetitions are dependent and never independently bootstrapped. All intervals
are exploratory, unadjusted, and conditional on an inspected archive.
"""
from __future__ import annotations

import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from .rq0_core import stable_seed

COLUMNS_COMMON=("n","workload_clusters","mean_delta_tvd","delta_ci_low",
                "delta_ci_high","p95_signed_delta_tvd","fraction_positive",
                "fraction_negative")


class Acc:
    def __init__(self):
        self.data=[]
        self.clusters=defaultdict(list)

    def add(self,group,value):
        v=float(value)
        if not np.isfinite(v):
            raise ValueError("Nonfinite signed contrast")
        self.data.append(v)
        self.clusters[int(group)].append(v)

    def row(self,key,draws=1200):
        d=np.asarray(self.data,dtype=float)
        if not d.size:
            raise ValueError("No observations for summary cell")
        order=sorted(self.clusters)
        sums=np.array([sum(self.clusters[g]) for g in order],dtype=float)
        ns=np.array([len(self.clusters[g]) for g in order],dtype=int)
        if len(order)>=2:
            rng=np.random.default_rng(stable_seed("paper-gap-ci",20261109,*key))
            draws_idx=rng.integers(0,len(order),size=(draws,len(order)))
            means=sums[draws_idx].sum(axis=1)/ns[draws_idx].sum(axis=1)
            low,high=np.quantile(means,[.025,.975])
        else:
            low=high=np.nan
        return dict(n=int(d.size),workload_clusters=len(order),
                    mean_delta_tvd=float(d.mean()),
                    delta_ci_low=float(low),delta_ci_high=float(high),
                    p95_signed_delta_tvd=float(np.quantile(d,.95)),
                    fraction_positive=float(np.mean(d>1e-11)),
                    fraction_negative=float(np.mean(d< -1e-11)))


def write_table(path,rows,keys):
    if not rows:
        raise ValueError("Refusing to write empty scientific table")
    fields=[*keys,*COLUMNS_COMMON]
    with Path(path).open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        for x in rows:
            writer.writerow(x)


def summarize_g1(group_files,out,*,draws=1200):
    comparisons={
        "validation_global":"multi_minus_validation_global",
        "validation_family":"multi_minus_validation_family",
        "pilot_medoid":"multi_minus_pilot_medoid",
        "oracle_single":"multi_minus_oracle",
    }
    acc=defaultdict(Acc)
    family=defaultdict(Acc)
    absolute=defaultdict(Acc)
    selected=defaultdict(lambda:defaultdict(int))
    seen=0
    for gi,path in group_files:
        with gzip.open(path,"rt",newline="") as f:
            for row in csv.DictReader(f):
                if row["split"]!="test" or int(row["group_index"])!=gi:
                    raise ValueError("G1 validation-label/data mismatch")
                m=row["subset_size"]
                merger=row["merger"]
                for name,column in comparisons.items():
                    for size in ("all",m):
                        acc[(size,merger,name)].add(gi,row[column])
                    family[(row["algorithm"],merger,name)].add(gi,row[column])
                absolute_keys={
                    "distributed_fixed":"multi_fixed_tvd",
                    "validation_global":"single_validation_global_tvd",
                    "validation_family":"single_validation_family_tvd",
                    "pilot_medoid":"single_pilot_medoid_tvd",
                    "oracle_single":"single_oracle_subset_tvd",
                }
                for kind,column in absolute_keys.items():
                    for size in ("all",m):
                        absolute[(size,merger,kind)].add(gi,row[column])
                for kind in ("validation_global","validation_family",
                             "pilot_medoid","oracle_subset"):
                    selected[(m,kind)][row["single_"+kind+"_device"]]+=1
                seen+=1
    def finalize(groups,keys,filename):
        rows=[]
        for key,cell in sorted(groups.items()):
            rows.append(dict(zip(keys,key))|cell.row(key,draws))
        write_table(out/filename,rows,keys)
        return len(rows)
    n=finalize(acc,("subset_size","merger","baseline"),"single_vs_distributed.csv")
    finalize(family,("algorithm","merger","baseline"),"by_algorithm.csv")
    with (out/"absolute_ideal_tvd.csv").open("w",newline="") as f:
        fields=("subset_size","merger","policy","n","workload_clusters",
                "mean_ideal_tvd","mean_ideal_ci_low","mean_ideal_ci_high",
                "p95_ideal_tvd")
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        for key,cell in sorted(absolute.items()):
            stats=cell.row(key,draws)
            writer.writerow(dict(zip(("subset_size","merger","policy"),key))
                |dict(n=stats["n"],workload_clusters=stats["workload_clusters"],
                      mean_ideal_tvd=stats["mean_delta_tvd"],
                      mean_ideal_ci_low=stats["delta_ci_low"],
                      mean_ideal_ci_high=stats["delta_ci_high"],
                      p95_ideal_tvd=stats["p95_signed_delta_tvd"]))
    with (out/"selected_device_counts.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=("subset_size","selection",
                                           "backend","n"))
        writer.writeheader()
        for (m,k),counts in sorted(selected.items()):
            for backend,count in sorted(counts.items()):
                writer.writerow(dict(subset_size=m,selection=k,
                                     backend=backend,n=count))
    return dict(rows=seen,summary_cells=n)


def summarize_g4(group_files,out,*,draws=1200):
    comparisons=("harmonized_minus_original_shots",
                 "harmonized_minus_original_tvd",
                 "original_stop_minus_fixed",
                 "harmonized_stop_minus_fixed")
    allcells=defaultdict(Acc)
    families=defaultdict(Acc)
    extra=defaultdict(lambda:defaultdict(list))
    seen=0
    for gi,path in group_files:
        with gzip.open(path,"rt",newline="") as f:
            for r in csv.DictReader(f):
                if int(r["group_index"])!=gi:
                    raise ValueError("G4 source group mismatch")
                m=r["subset_size"]
                for metric in comparisons:
                    key=(m,r["merger"],metric)
                    allcells[key].add(gi,r[metric])
                    families[(r["algorithm"],m,r["merger"],metric)].add(gi,r[metric])
                key=(m,r["merger"])
                for metric in ("original_g_shots","harmonized_g_shots",
                               "original_g_tvd","harmonized_g_tvd",
                               "original_early","harmonized_early",
                               "original_within_5pct_early",
                               "harmonized_within_5pct_early"):
                    if r[metric]!="":
                        extra[key][metric].append(float(r[metric]))
                seen+=1
    summary=[]
    for key,cell in sorted(allcells.items()):
        m,merger,metric=key
        record=dict(zip(("subset_size","merger","metric"),key))|cell.row(key,draws)
        others=extra[(m,merger)]
        record.update({
            "original_mean_shots":float(np.mean(others["original_g_shots"])),
            "harmonized_mean_shots":float(np.mean(others["harmonized_g_shots"])),
            "original_mean_tvd":float(np.mean(others["original_g_tvd"])),
            "harmonized_mean_tvd":float(np.mean(others["harmonized_g_tvd"])),
            "original_stop_fraction":float(np.mean(others["original_early"])),
            "harmonized_stop_fraction":float(np.mean(others["harmonized_early"])),
            "original_within_5pct_early":(
                float(np.mean(others["original_within_5pct_early"]))
                if others["original_within_5pct_early"] else ""),
            "harmonized_within_5pct_early":(
                float(np.mean(others["harmonized_within_5pct_early"]))
                if others["harmonized_within_5pct_early"] else ""),
        })
        summary.append(record)
    if not summary:
        raise ValueError("No G4 data")
    dimensions=("subset_size","merger","metric")
    extras=("original_mean_shots","harmonized_mean_shots","original_mean_tvd",
            "harmonized_mean_tvd","original_stop_fraction",
            "harmonized_stop_fraction","original_within_5pct_early",
            "harmonized_within_5pct_early")
    with (out/"clock_sensitivity.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=(*dimensions,*COLUMNS_COMMON,*extras))
        w.writeheader();w.writerows(summary)
    rows=[]
    for key,cell in sorted(families.items()):
        rows.append(dict(zip(("algorithm","subset_size","merger","metric"),
                             key))|cell.row(key,draws))
    write_table(out/"by_algorithm.csv",rows,
                ("algorithm","subset_size","merger","metric"))
    return dict(rows=seen,summary_cells=len(summary))


def summarize_g3(group_files,out,*,draws=1200):
    """Nested source-bootstrap contrasts: same sampled measurements both mergers.

    For source uncertainty, resample whole algorithm-size workload clusters
    and *one* of the 32 independently perturbed histograms per selected
    workload cluster. Inner repeats and 5 circuit seeds are averaged within
    each outer replicate rather than treated as independent source replicas.
    """
    allacc=defaultdict(Acc)
    grouped=defaultdict(lambda:defaultdict(list))
    inner_ids=set()
    n=0
    for gi,path in group_files:
        with gzip.open(path,"rt",newline="") as f:
            for r in csv.DictReader(f):
                if int(r["group_index"])!=gi:
                    raise ValueError("G3 group mismatch")
                m=r["subset_size"]
                inner_ids.add(int(r["inner"]))
                key=(m,"consensus_minus_uniform")
                allacc[key].add(gi,r["consensus_minus_uniform"])
                grouped[key][gi,int(r["outer"])].append(
                    float(r["consensus_minus_uniform"]))
                n+=1
    if sorted(inner_ids)!=list(range(len(inner_ids))) or not inner_ids:
        raise ValueError("Incomplete G3 inner bootstrap replay IDs")
    summary=[]
    for key,acc in sorted(allacc.items()):
        base=acc.row(key,draws)
        gids=sorted(acc.clusters)
        outer_lists={
            g:sorted(o for gi,o in grouped[key] if gi==g)
            for g in gids
        }
        common=outer_lists[gids[0]]
        if (len(common)<2 or common!=list(range(len(common))) or
            any(outer_lists[g]!=common for g in gids)):
            raise ValueError("Incomplete or inconsistent G3 source-bootstrap outer IDs")
        out_per_group={}
        for g in gids:
            out_per_group[g]=np.array([
                np.mean(grouped[key][g,o]) for o in common
            ])
            if not np.all(np.isfinite(out_per_group[g])):
                raise ValueError("Missing G3 outer bootstrap source draw")
        rng=np.random.default_rng(stable_seed("paper-g3-nested-ci",20261109,*key))
        nested=[]
        for _ in range(draws):
            gpick=rng.choice(gids,size=len(gids),replace=True)
            values=[]
            for g in gpick:
                values.append(out_per_group[g][rng.integers(0,len(common))])
            nested.append(np.mean(values))
        low,high=np.quantile(nested,[.025,.975])
        summary.append(dict(subset_size=key[0],comparison=key[1],**base,
                            source_and_workload_ci_low=float(low),
                            source_and_workload_ci_high=float(high),
                            within_workload_outer_sd_median=float(
                                np.median([np.std(x,ddof=1)
                                           for x in out_per_group.values()])),
                            outer_resamples=len(common),
                            inner_replays=len(inner_ids)))
    fields=("subset_size","comparison",*COLUMNS_COMMON,
            "source_and_workload_ci_low","source_and_workload_ci_high",
            "within_workload_outer_sd_median","outer_resamples","inner_replays")
    with (out/"source_bootstrap.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader();writer.writerows(summary)
    return dict(rows=n,summary_cells=len(summary))


def summarize(mode,group_files,output,*,draws=1200,extra=None):
    output=Path(output)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite report: {output}")
    output.mkdir(parents=True)
    if mode=="g1":
        results=summarize_g1(group_files,output,draws=draws)
    elif mode=="g3":
        results=summarize_g3(group_files,output,draws=draws)
    elif mode=="g4":
        results=summarize_g4(group_files,output,draws=draws)
    else:
        raise ValueError("Unknown gap")
    registered={"g1":67,"g3":16,"g4":88}[mode]
    full=(len(group_files)==registered)
    text=[
        "# Paper-gap retrospective analysis: "+mode.upper(),"",
        ("Status: **complete** for the frozen full study." if full else
         "Status: **partial smoke only**; do not use for paper-level inference."),
        f"Scored per-trial rows: {results['rows']:,}.",
        f"Distinct algorithm-size workload groups: {len(group_files)}.","",
        "**Exploratory source-conditional evidence only:** the underlying QSimBench++ "
        "archive was previously inspected across RQ0/RQ1/RQ2. Clustering "
        "preserves dependent QPU subsets, five seeds and replay repetitions.",
        "",
        "No new physical measurements; no independent confirmation. "
        "Effect intervals are unadjusted and do not justify declaring a "
        "winner from post-hoc multiple comparisons.",
        "",
        "For G1, positive signed ΔTVD means the distributed fixed-B estimate "
        "is **worse** than the named single-device baseline. Validation-trained "
        "device selection uses noiseless validation labels acquired in the "
        "earlier archive, with that historical training overhead excluded. "
        "The medoid includes every target-circuit pilot in total cost.",
        "For G3, the 100k empirical histogram bootstrap preserves observed "
        "support; it does not capture unseen outcomes, real drift or "
        "misspecification. RQ0 consensus weights are recomputed from all "
        "measured shots, unlike RQ1 pilot-frozen consensus.",
        "For G4, negative Δshots means the 200-total-shot check stops earlier "
        "than the original 50*M-shot check. All other rules are identical; "
        "M=4 must exactly match as a positive control.",
    ]
    (output/"REPORT.md").write_text("\n\n".join(text)+"\n")
    meta=dict(status=("complete" if full else "partial"),mode=mode,
              group_count=len(group_files),full_expected_workloads=registered,
              group_indices=[i for i,_ in group_files],
              clustered_resamples=draws,split_seed=20261026,
              source_archive="QSimBench++ mqt_4_14_cpu, pinned commit 90920baa018f408725bc58b1570199b163b90a06",
              **results)
    if extra:
        meta.update(extra)
    (output/"analysis_manifest.json").write_text(json.dumps(meta,indent=2)+"\n")
    return meta
