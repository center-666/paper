"""Validate supplemental cells and summarize registered within-history comparisons."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from supplement_experiments import jobs
from summarize_formal import interval_mean, write_csv, binomial
from formal_experiment import METHODS

HERE=Path(__file__).resolve().parent
PHASES=("sensitivity_development","sensitivity_confirmation","weakly_unstable","event_ablation")


def main():
    normalized=(HERE/"supplement_registration.json").read_bytes().replace(b"\r\n",b"\n")
    raw_hashes={hashlib.sha256(x).hexdigest() for x in (normalized,normalized.replace(b"\n",b"\r\n"))}
    groups, hashes = {}, []
    for phase in PHASES:
        for _,case,_,opts,group,gid,bias,i,seed in jobs(phase):
            path=HERE/"results"/phase/case/group/f"trial_{i:04d}.npz"
            with np.load(path,allow_pickle=False) as obj:
                if str(obj["registration_sha256"]) not in raw_hashes:
                    raise ValueError(f"Foreign supplemental file: {path.name}")
                row, = json.loads(str(obj["records"]))
                curve = obj["curves"]
                if curve.shape != (608,6) or not np.isfinite(curve).all():
                    raise ValueError(f"Malformed supplemental curve: {path.name}")
                if not np.allclose(curve[50:562].mean(axis=0,dtype=float),
                                   [row["metrics"][m]["window_MSE"] for m in METHODS],rtol=6e-8,atol=1e-12):
                    raise ArithmeticError("Archived curve disagrees with window MSE")
            if (row["seed"],row["group_id"],row["index"],row["bias"],row["onset"]) != (seed,gid,i,bias,opts.get("onset",50)):
                raise ValueError("Foreign supplemental trajectory")
            if row["reasons"].get("unavailable") or sum(row["reasons"].values())!=608:
                raise ArithmeticError("Incomplete method history")
            groups.setdefault((phase,case,group),[]).append(row)
            hashes.append({"path":path.relative_to(HERE).as_posix(),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
    outputs,pairs=[],[]
    for (phase,case,group),rows in groups.items():
        n=len(rows)
        for method in METHODS:
            means=[r["metrics"][method]["window_MSE"] for r in rows]
            diff=[r["metrics"]["NOM"]["window_MSE"]-x for r,x in zip(rows,means)]
            gain,lo,hi=interval_mean(diff)
            active=sum(r["metrics"][method]["active_steps"]>0 for r in rows)
            waits=[r["metrics"][method]["first_compensation"]-r["onset"] for r in rows
                   if r["bias"] and r["metrics"][method]["first_compensation"] is not None
                   and r["metrics"][method]["first_compensation"]>=r["onset"]]
            outputs.append({"phase":phase,"case":case,"group":group,"method":method,"n":n,
                        "mean_window_MSE":np.mean(means),"mean_gain":gain,"paired_low":lo,"paired_high":hi,
                        "episodes_active_in_window":active,"active_rate":active/n,
                        "mean_active_steps":np.mean([r["metrics"][method]["active_steps"] for r in rows]),
                        "episodes_with_first_window_action_before_onset":sum(
                            r["metrics"][method]["first_compensation"] is not None and r["bias"]!=0
                            and r["metrics"][method]["first_compensation"]<r["onset"] for r in rows),
                        "first_window_action_at_or_after_onset_n":len(waits),
                        "median_wait_first_window_action_at_or_after_onset":np.median(waits) if waits else None,
                        "mean_conditional_gain":np.mean([r["metrics"][method]["conditional_improvement"] for r in rows]),
                        "any_negative_step_episodes":sum(r["metrics"][method]["single_step_degradation"] for r in rows),
                        "negative_cumulative_episodes":sum(r["metrics"][method]["cumulative_degradation"] for r in rows),
                        "communication_rate":sum(r["communications"] for r in rows)/(n*608),
                        "sibc_query_exclusions":sum(r["coverage_failures"] for r in rows),
                        "sibc_unresolved_queries":sum(r["reasons"].get("unresolved_certificate",0) for r in rows),
                        "query_denominator":sum(len(r["query_log"]) for r in rows)})
        if phase=="event_ablation":
            full=groups["sensitivity_confirmation","baseline",group]
            differences=[]
            for a,b in zip(rows,full,strict=True):
                if (a["seed"],a["index"],a["communications"])!=(b["seed"],b["index"],b["communications"]):
                    raise ValueError("Ablation pairing mismatch")
                for m in ("NOM","PC-0","PC-window","Augmented","Oracle"):
                    if a["metrics"][m]!=b["metrics"][m]:
                        raise ArithmeticError("Comparator changed in same-history ablation")
                differences.append(a["metrics"]["SIBC"]["window_MSE"]-b["metrics"]["SIBC"]["window_MSE"])
            mean,lo,hi=interval_mean(differences)
            pairs.append({"group":group,"n":n,"conditional_only_minus_full_window_MSE":mean,
                          "paired_low":lo,"paired_high":hi})
    root=HERE/"results/tables"
    root.mkdir(parents=True,exist_ok=True)
    write_csv(root/"supplement_methods.csv",outputs)
    write_csv(root/"event_ablation_pairs.csv",pairs)
    write_csv(root/"supplement_input_hashes.csv",hashes)
    print(f"Validated {len(hashes)} supplemental episodes")


if __name__=="__main__":
    main()
