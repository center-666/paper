"""Validate all registered identities and paired curves before producing formal tables."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import beta, t as student

from formal_experiment import CHUNK, GROUPS, METHODS, SEED, TIMES
from register_formal import digest, verify

HERE = Path(__file__).resolve().parent


def interval_mean(x):
    x = np.asarray(x,float)
    mean = float(x.mean())
    half = float(student.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x)))
    return mean, mean-half, mean+half


def binomial(k,n):
    return (float(beta.ppf(.025,k,n-k+1)) if k else 0.,
            float(beta.ppf(.975,k+1,n-k)) if k!=n else 1.)


def write_csv(path, rows):
    with path.open("w",encoding="utf8",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read_group(group,gid,bias,n,registration):
    directory = HERE/"results/main"/group
    paths = sorted(directory.glob("chunk_[0-9][0-9][0-9][0-9].npz"))
    expected = [directory/f"chunk_{i:04d}.npz" for i in range(0,n,CHUNK)]
    if paths!=expected:
        raise ValueError(f"Incomplete or unexpected blocks for {group}: {len(paths)}/{len(expected)}")
    rows, totals, hashes = [], np.zeros((608,len(METHODS))), []
    for path in paths:
        with np.load(path,allow_pickle=False) as obj:
            if str(obj["registration_sha256"]) != registration:
                raise ValueError(f"Foreign registration: {path.name}")
            batch = json.loads(str(obj["records"]))
            curves = obj["curves"].astype(float)
        if curves.shape!=(len(batch),608,len(METHODS)) or len(batch)!=CHUNK or not np.isfinite(curves).all():
            raise ValueError(f"Invalid curves in {group}/{path.name}")
        for record, curve in zip(batch, curves):
            if (record["seed"],record["group_id"],record["index"],record["bias"],record["onset"])!=(SEED,gid,len(rows),bias,50):
                raise ValueError("Trajectory identity mismatch or duplicate")
            if tuple(x["time"] for x in record["query_log"])!=TIMES:
                raise ValueError("Incomplete query log")
            if record["reasons"].get("unavailable",0) or sum(record["reasons"].values())!=608:
                raise ValueError("Invalid execution history")
            mses = [record["metrics"][m]["window_MSE"] for m in METHODS]
            if not np.allclose(curve[50:562].mean(axis=0),mses,rtol=6e-8,atol=1e-12):
                raise ArithmeticError("Window MSE and stored float32 curves disagree")
            rows.append(record)
        totals += curves.sum(axis=0)
        hashes.append({"path":path.relative_to(HERE).as_posix(),"episodes":len(batch),
                       "sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
    return rows, totals/n, hashes


def collect():
    verify()
    registration = digest(HERE/"registration.json")
    table, diagnostics, raw, curves, inputs = [], [], [], [], []
    for group,gid,bias,n in GROUPS:
        rows,curve,hashes = read_group(group,gid,bias,n,registration)
        inputs.extend(hashes)
        curves.extend({"group":group,"time":i,**dict(zip(METHODS,step))} for i,step in enumerate(curve))
        nom = np.asarray([r["metrics"]["NOM"]["window_MSE"] for r in rows])
        for method in METHODS:
            metrics = [r["metrics"][method] for r in rows]
            mse = np.asarray([v["window_MSE"] for v in metrics])
            delta,lo,hi = interval_mean(nom-mse)
            active = sum(v["active_steps"]>0 for v in metrics)
            waits = [v["waiting_time"] for v in metrics if v["waiting_time"] is not None]
            receipts = [v["received_before_first"] for v in metrics if v["received_before_first"] is not None]
            alo,ahi=binomial(active,n)
            table.append({"group":group,"method":method,"n":n,"mean_window_MSE":float(mse.mean()),
                          "gain_vs_nominal":delta,"gain_paired_95_low":lo,"gain_paired_95_high":hi,
                          "relative_gain_percent":100*delta/nom.mean(),"active_episodes":active,
                          "active_episode_rate":active/n,"active_rate_95_low":alo,"active_rate_95_high":ahi,
                          "mean_active_steps":np.mean([v["active_steps"] for v in metrics]),
                          "mean_longest_run":np.mean([v["longest_active_run"] for v in metrics]),
                          "median_wait_if_active":np.median(waits) if waits else None,
                          "median_frames_onset_through_first_if_active":np.median(receipts) if receipts else None,
                          "episodes_any_step_degradation":sum(v["single_step_degradation"] for v in metrics),
                          "episodes_cumulative_degradation":sum(v["cumulative_degradation"] for v in metrics),
                          "mean_cumulative_conditional_improvement":np.mean([v["conditional_improvement"] for v in metrics])})
            raw.extend({"group":group,"seed":r["seed"],"group_id":gid,"index":r["index"],"method":method,**v}
                       for r,v in zip(rows,metrics))
        diagnostics.append({"group":group,"n":n,"communications":sum(r["communications"] for r in rows),
            "total_steps":n*608,"coverage_query_failures":sum(r["coverage_failures"] for r in rows),
            "coverage_query_unresolved":sum(r["coverage_unresolved"] for r in rows),"queries":4*n,
            "trajectories_with_query_exclusions":sum(bool(r["coverage_failures"]) for r in rows),
            "trajectories_with_undecidable_coverage":sum(bool(r["coverage_unresolved"]) for r in rows),
            "outer_interval_omission_steps":sum(r["interval_failure_steps"] for r in rows),
            "trajectories_with_outer_interval_omission":sum(bool(r["interval_failure_steps"]) for r in rows),
            "augmented_update_fallbacks":sum(r["augmented_failures"] for r in rows),
            "arb_unresolved_output":sum(r["reasons"].get("unresolved_output",0) for r in rows),
            "unresolved_tests":sum(r["reasons"].get("unresolved_certificate",0) for r in rows),
            "max_nominal_publishing_discrepancy":max(r["max_nominal_discrepancy"] for r in rows)})
    return {"method_summary":table,"trajectory_metrics":raw,"diagnostics":diagnostics,
            "mean_mse_curves":curves,"main_input_hashes":inputs}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory",action="store_true")
    args = parser.parse_args()
    if args.inventory:
        for group,_,_,n in GROUPS:
            count = len(list((HERE/"results/main"/group).glob("chunk_[0-9][0-9][0-9][0-9].npz")))
            print(group,count,n//CHUNK)
        return
    tables = collect()
    directory = HERE/"results/tables"
    directory.mkdir(parents=True,exist_ok=True)
    for name,rows in tables.items():
        write_csv(directory/(name+".csv"),rows)
    print(f"Validated {len(tables['main_input_hashes'])} blocks and {len(tables['trajectory_metrics'])//len(METHODS)} episodes")


if __name__ == "__main__":
    main()
