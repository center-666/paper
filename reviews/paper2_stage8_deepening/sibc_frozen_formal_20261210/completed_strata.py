"""Describe each complete registered stratum while preserving the full main table gate."""
import json
from pathlib import Path
import numpy as np
from formal_experiment import GROUPS, METHODS, CHUNK
from register_formal import verify,digest
from summarize_formal import read_group,interval_mean

HERE=Path(__file__).resolve().parent


def main():
    verify()
    tables={}
    for group,gid,bias,n in GROUPS:
        if len(list((HERE/"results/main"/group).glob("chunk_[0-9][0-9][0-9][0-9].npz"))) != n//CHUNK:
            continue
        rows,_,_=read_group(group,gid,bias,n,digest(HERE/"registration.json"))
        methods={}
        sibc=np.array([r["metrics"]["SIBC"]["window_MSE"] for r in rows])
        nom=np.array([r["metrics"]["NOM"]["window_MSE"] for r in rows])
        for m in METHODS:
            vals=[r["metrics"][m] for r in rows]
            mses=np.array([v["window_MSE"] for v in vals])
            waits=[v["waiting_time"] for v in vals if v["waiting_time"] is not None]
            methods[m]={"MSE":float(mses.mean()),"gain_percent_relative_to_NOM":100*float(np.mean(nom-mses)/nom.mean()),
                        "method_minus_SIBC_MSE_paired_mean_low_high":interval_mean(mses-sibc),
                        "window_active_episodes":sum(v["active_steps"]>0 for v in vals),
                        "wait_median_among_active":float(np.median(waits)) if waits else None,
                        "episodes_any_negative_conditional_step":sum(v["single_step_degradation"] for v in vals),
                        "episodes_negative_cumulative_conditional":sum(v["cumulative_degradation"] for v in vals)}
        tables[group]={"n":n,"methods":methods}
    result={"reporting_scope":"complete named strata only; sample identifiers and curves checked",
            "registered_main_total":5400,"strata":tables}
    (HERE/"results/completed_strata.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf8")
    for group, data in tables.items():
        print(group,data["n"],json.dumps(data["methods"]["SIBC"]),data["methods"]["PC-window"]["gain_percent_relative_to_NOM"])


if __name__=="__main__":
    main()
