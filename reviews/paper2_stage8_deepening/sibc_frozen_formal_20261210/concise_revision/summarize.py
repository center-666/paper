"""Aggregate all registered replay identities, with separate window and full-history counts."""
import csv
import hashlib
import json
from statistics import median
from scipy.stats import t
from replay import CASES, FORMAL, HERE, OUTPUT, WINDOW, np

def save(name,rows):
    with (HERE/name).open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def main():
    rows=[]; summaries=[]; curves=[]; changed=0
    for case,gid,bias,n in CASES:
        group=[]; total=np.zeros((608,6)); nsent=0
        for start in range(0,n,20):
            fn=f"chunk_{start:04}.npz"
            orig=FORMAL/"results/main"/case/fn
            audit=json.loads((FORMAL/"results/action_audit"/case/Path(fn).with_suffix(".json")).read_text())
            with np.load(OUTPUT/case/fn) as new,np.load(orig) as old:
                assert str(new["input_sha256"])==audit["input_sha256"]==hashlib.sha256(orig.read_bytes()).hexdigest()
                records=json.loads(str(old["records"]))
                for j,(v,ev,rec) in enumerate(zip(new["data"],new["sent"],records,strict=True)):
                    i=j+start
                    a=audit["records"][j]; assert i==a["index"]==rec["index"]
                    nsent+=int(ev.sum())
                    before=rec["metrics"]
                    actual=(v[:,2:4]**2).sum(axis=1)
                    total+=old["curves"][j]
                    total[:,4]+=actual-old["curves"][j,:,4].astype(float)
                    risk=v[WINDOW,6]; active=(v[:,4:6]!=0).any(axis=1); steps=np.flatnonzero(active[WINDOW])
                    action_hash=hashlib.sha256(np.ascontiguousarray(v[:,4:6],dtype="<f8").tobytes()).hexdigest()
                    changed+=action_hash!=a["metrics"]["SIBC"]["action_sha256"]
                    for m,r in before.items():
                        rr=a["metrics"][m]
                        if m=="SIBC":
                            mse=actual[WINDOW].mean(); full=int(active.any()); win=len(steps)
                            wait=int(steps[0]) if len(steps) and bias else ""
                            sing=int((risk < -1e-10).sum()); cum=float(risk.sum())
                        else:
                            mse=r["window_MSE"]; full=int(rr["active_608"]>0); win=r["active_steps"]
                            wait=r["waiting_time"] if bias and win else ""
                            sing=rr["negative_risk_steps_512"]; cum=r["conditional_improvement"]
                        group.append(dict(group=case,index=i,method=m,window_mse=mse,active_608=full,
                           active_steps_512=win,wait=wait,negative_steps=sing,conditional_sum=cum))
        assert len(group)==n*6
        rows+=group
        for ti,values in enumerate(total/n):
            curves.append(dict(group=case,time=ti,**dict(zip(("NOM","PC-0","PC-window","Augmented","SIBC","Oracle"),values))))
        nom=np.array([r["window_mse"] for r in group if r["method"]=="NOM"])
        for method in ("NOM","PC-0","PC-window","Augmented","SIBC","Oracle"):
            data=[r for r in group if r["method"]==method]
            mse=np.array([r["window_mse"] for r in data]); diff=nom-mse
            width=float(t.ppf(.975,n-1)*diff.std(ddof=1)/np.sqrt(n))
            waits=[r["wait"] for r in data if r["wait"]!=""]
            summaries.append(dict(group=case,method=method,n=n,mse=mse.mean(),percent=100*diff.mean()/nom.mean(),
                improvement=diff.mean(),ci_low=diff.mean()-width,ci_high=diff.mean()+width,
                active=sum(r["active_steps_512"]>0 for r in data),full=sum(r["active_608"] for r in data),
                single=sum(r["negative_steps"]>0 for r in data),cumulative=sum(r["conditional_sum"] < -1e-10 for r in data),
                worst_cumulative=min(r["conditional_sum"] for r in data),wait=median(waits) if waits else "",
                send_rate=nsent/(608*n)))
    save("trajectory_results.csv",rows);save("summary.csv",summaries);save("curves.csv",curves)
    print("Trajectories with different action byte hashes:",changed)
    print([r for r in summaries if r["method"]=="SIBC"])
if __name__=="__main__":
    from pathlib import Path
    main()
