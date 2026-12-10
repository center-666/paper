"""Separate accuracy, conditional-risk and activation increments on the same histories."""
import csv
import json
from pathlib import Path
import numpy as np
from summarize_formal import interval_mean, write_csv, binomial

HERE=Path(__file__).resolve().parent


def main():
    with (HERE/"results/tables/trajectory_metrics.csv").open(encoding="utf8",newline="") as f:
        rows=list(csv.DictReader(f))
    groups={}
    for r in rows:
        groups.setdefault(r["group"],{}).setdefault(int(r["index"]),{})[r["method"]]=r
    output,healthy=[],[]
    for case,records in groups.items():
        for competitor in ("NOM","PC-0","PC-window","Augmented","Oracle"):
            ordered=[(r[competitor],r["SIBC"]) for _,r in sorted(records.items())]
            mse=[float(a["window_MSE"])-float(b["window_MSE"]) for a,b in ordered]
            risk=[float(b["conditional_improvement"])-float(a["conditional_improvement"]) for a,b in ordered]
            steps=[int(b["active_steps"])-int(a["active_steps"]) for a,b in ordered]
            row={"group":case,"competitor":competitor,"n":len(ordered),"positive_MSE_difference_favors":"SIBC",
                 "positive_conditional_difference_favors":"SIBC"}
            for key,values in (("mse_difference",mse),("cumulative_conditional_improvement_difference",risk),
                               ("activation_duration_difference",steps)):
                row[key],row[key+"_ci_low"],row[key+"_ci_high"]=interval_mean(values)
            output.append(row)
    records=[]
    for path in sorted((HERE/"results/action_audit/normal").glob("chunk_*.json")):
        records.extend(json.loads(path.read_text())["records"])
    if len(records)!=3000 or len(groups["normal"])!=3000:
        raise ValueError("Health pairing incomplete")
    from scipy.stats import beta
    def cp975(k,n):
        return (beta.ppf(.0125,k,n-k+1) if k else 0.,beta.ppf(.9875,k+1,n-k) if k<n else 1.)
    for m in ("PC-0","PC-window","Augmented"):
        both=only_s=only_c=neither=0
        for row in records:
            s=row["metrics"]["SIBC"]["active_608"]>0
            c=row["metrics"][m]["active_608"]>0
            both+=s and c
            only_s+=s and not c
            only_c+=c and not s
            neither+=not s and not c
        n=len(records)
        ls,us=cp975(only_s,n)
        lc,uc=cp975(only_c,n)
        healthy.append({"paired_competitor":m,"episodes":n,"both":both,"sibc_only":only_s,"competitor_only":only_c,
                        "neither":neither,"sibc_minus_competitor_healthy_rate":(only_s-only_c)/n,
                        "simultaneous_95_lower":ls-uc,"simultaneous_95_upper":us-lc})
    write_csv(HERE/"results/tables/paired_method_increments.csv",output)
    write_csv(HERE/"results/tables/healthy_discordances.csv",healthy)


if __name__=="__main__":
    main()
