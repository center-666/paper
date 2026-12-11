"""Summarize paired rho data and freeze at most one candidate."""
from __future__ import annotations
import csv,hashlib,json
from pathlib import Path
import numpy as np
from scipy.stats import bootstrap
HERE=Path(__file__).resolve().parent
CFG=json.loads((HERE/"CONFIGS.json").read_text())
RHOS=(1.,.5,.25)
GROUPS=("large_positive","large_negative","medium_positive","medium_negative")
def read(name):
    with (HERE/name).open(encoding="utf8",newline="") as f:return list(csv.DictReader(f))
def write(name,records):
    with (HERE/name).open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n");w.writeheader();w.writerows(records)
def summarize(source,dest,phase):
    rows=read(source);out=[]
    for risk in ("0.001","0.01"):
        for rho in RHOS:
            for group in CFG["groups"]:
                a=[r for r in rows if r["risk"]==risk and float(r["rho"])==rho and r["group"]==group]
                if not a:continue
                mse=np.array([float(r["actual_MSE_window"]) for r in a])
                nom=np.array([float(r["nominal_MSE_window"]) for r in a])
                rec=dict(phase=phase,risk=risk,rho=rho,group=group,N=len(a),mse_mean=mse.mean(),nominal_mse_mean=nom.mean(),
                    reduction_percent=100*(1-mse.mean()/nom.mean()),nonzero_runs=sum(int(r["nonzero_steps_window"])>0 for r in a),
                    single_runs=sum(int(r["single_window"]) for r in a),cumulative_runs=sum(int(r["cumulative_window"]) for r in a),
                    max_loss=max(float(r["max_loss_full"]) for r in a),mean_negative_mass=np.mean([float(r["negative_mass_window"]) for r in a]),
                    numeric_fallback_steps=sum(int(r["numeric_fallback_steps"]) for r in a),
                    limit_bound_fraction=np.mean([float(r["limit_bound_fraction"]) for r in a]))
                out.append(rec)
    write(dest,out);return rows

def paired_interval(a,b,seed,draws=2000):
    a=np.asarray(a);b=np.asarray(b);diff=a-b
    rng=np.random.default_rng(seed);samples=np.empty(draws)
    for i in range(draws):samples[i]=diff[rng.integers(len(diff),size=len(diff))].mean()
    return float(diff.mean()),float(np.quantile(samples,.025)),float(np.quantile(samples,.975))
def freeze_selection():
    rows=read("RHO_SELECT.csv");timing=read("RHO_TIMING.csv");decisions=[];passed_by_risk={}
    for risk in ("0.001","0.01"):
        per_rho={}
        base_rows=[r for r in rows if r["risk"]==risk and float(r["rho"])==1.]
        for rho in RHOS:
            current=[r for r in rows if r["risk"]==risk and float(r["rho"])==rho]
            base_by={(r["group"],int(r["index"])):r for r in base_rows}
            attack_diff=[];group_diff=[]
            for group in GROUPS:
                cr=[r for r in current if r["group"]==group]
                br=[r for r in base_rows if r["group"]==group]
                if not br:continue
                d=np.array([float(base_by[group,int(r["index"])]["actual_MSE_window"])-float(r["actual_MSE_window"]) for r in cr])
                group_diff.append(float(d.mean()))
                if group!="normal":attack_diff.extend(d.tolist())
            nom_by_group={g:np.mean([float(r["nominal_MSE_window"]) for r in current if r["group"]==g]) for g in GROUPS}
            group_gain=[]
            for g in GROUPS:
                cand=np.mean([float(r["actual_MSE_window"]) for r in current if r["group"]==g])
                base=np.mean([float(r["actual_MSE_window"]) for r in base_rows if r["group"]==g])
                group_gain.append(100*(base-cand)/nom_by_group[g])
            gain=float(np.mean(group_gain))
            rng=np.random.default_rng(CFG["bootstrap_seed"]+int(float(risk)*1e6)+int(rho*100))
            groupsamples=[]
            for _ in range(2000):
                values=[]
                for g in GROUPS:
                    cr=[r for r in current if r["group"]==g]
                    br={int(r["index"]):r for r in base_rows if r["group"]==g}
                    ids=np.array([int(r["index"]) for r in cr])
                    pick=rng.integers(len(ids),size=len(ids))
                    nom=float(np.mean([float(r["nominal_MSE_window"]) for r in cr]))
                    values.append(100*np.mean([float(br[int(ids[k])]["actual_MSE_window"])-float(cr[k]["actual_MSE_window"]) for k in pick])/nom)
                groupsamples.append(np.mean(values))
            ci_lo,ci_hi=np.quantile(groupsamples,[.025,.975])
            normal_extra=np.mean([float(r["actual_MSE_window"])-float(base_by[("normal",int(r["index"]))]["actual_MSE_window"]) for r in current if r["group"]=="normal"])
            risk_single=sum(int(r["single_window"]) for r in current if r["group"]!="normal")
            base_single=sum(int(r["single_window"]) for r in base_rows if r["group"]!="normal")
            risk_cum=sum(int(r["cumulative_window"]) for r in current if r["group"]!="normal")
            base_cum=sum(int(r["cumulative_window"]) for r in base_rows if r["group"]!="normal")
            paired_activation=all(r["activation_sha256"]==base_by[(r["group"],int(r["index"]))]["activation_sha256"] for r in current)
            max_loss=max(float(r["max_loss_full"]) for r in current)
            base_max=max(float(r["max_loss_full"]) for r in base_rows)
            if rho==1:
                mean_ratio=1.;p95=float(np.quantile([float(x) for q in timing if q["risk"]==risk and float(q["rho"])==1 for x in json.loads(q["run_samples_ms"])],.95))
            else:
                cand_times=[float(x) for q in timing if q["risk"]==risk and float(q["rho"])==rho for x in json.loads(q["run_samples_ms"])]
                base_times=[float(x) for q in timing if q["risk"]==risk and float(q["rho"])==1 for x in json.loads(q["run_samples_ms"])]
                mean_ratio=float(np.mean(cand_times)/np.mean(base_times));p95=float(np.quantile(cand_times,.95))
            timing_pass=mean_ratio<=1.25 and p95<1000.
            meets=(rho==1. or (gain>=.5 and all(x>=0 for x in group_diff) and ci_lo>0 and
                    risk_single<=base_single and risk_cum<=base_cum and max_loss<=base_max+1e-12 and
                    normal_extra<=1e-12 and paired_activation and timing_pass))
            per_rho[rho]=meets
            decisions.append(dict(risk=risk,rho=rho,group_equal_gain_pp=gain,paired_boot_lo_pp=ci_lo,
                paired_boot_hi_pp=ci_hi,group_gain_pp=";".join(map(str,group_gain)),group_paired_differences=";".join(map(str,group_diff)),
                normal_extra_mse=normal_extra,attack_single_runs=risk_single,baseline_single_runs=base_single,
                attack_cumulative_runs=risk_cum,baseline_cumulative_runs=base_cum,max_loss=max_loss,baseline_max_loss=base_max,
                activation_matches=paired_activation,timing_mean_ratio=mean_ratio,timing_p95_ms=p95,timing_pass=timing_pass,meets_all_criteria=meets))
        valid=[r for r in (.5,.25) if per_rho[r]]
        passed_by_risk[risk]=max(valid) if valid else 1.
    selected=passed_by_risk["0.001"] if passed_by_risk["0.001"]==passed_by_risk["0.01"] else 1.
    write("RHO_SELECTION_TABLE.csv",decisions)
    lock=dict(selected_rho=selected,risk_specific_candidates=passed_by_risk,source="RHO_SELECT.csv",n_unique_selection_seed=CFG["selection_seed"],
        no_confirm_used=True,code_hashes={n:hashlib.sha256((HERE/n).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
            for n in ("run_diagnostics.py","timing_rho.py","summarize_rho.py","CONFIGS.json","PROTOCOL.md")},
        timing_hash=hashlib.sha256((HERE/"RHO_TIMING.csv").read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
        result_hash=hashlib.sha256((HERE/"RHO_SELECT.csv").read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    (HERE/"RHO_SELECTION.json").write_text(json.dumps(lock,indent=2)+"\n",encoding="utf8")
    return lock
if __name__=="__main__":
    summarize("BOTTLENECK_HISTORY.csv","BOTTLENECK_SUMMARY.csv","historical diagnosis")
    summarize("RHO_SELECT.csv","RHO_SELECT_SUMMARY.csv","new development selection")
    print(json.dumps(freeze_selection(),indent=2))
