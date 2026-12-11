"""Read-only replay quantifying how often the registered MLE step can enlarge lambda."""
from __future__ import annotations
import sys,csv,json
from pathlib import Path
import numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p2_final_baselines_20261212"))
import run_experiments as fair
from run_experiments import frozen
NEW=json.loads((HERE/"CONFIGS.json").read_text())
LOCK=json.loads((fair.BASE/"LOCK.json").read_text())
RISKS=(.001,.01)

def trial(job):
    gid,index,phase=job;group=fair.GROUPS[gid];bias=fair.BIAS[gid]
    seed=NEW["development_seed"] if phase=="history" else NEW["selection_seed"]
    frames,truth=fair.generate(seed,gid,index,2.,bias)
    methods={"PC-E":("PC-E",.001),"SIBC-0.001":("SIBC",.001),"SIBC-0.01":("SIBC",.01)}
    model=fair.previous.Online(methods,LOCK["cuts"])
    mle=np.zeros(2);proposed=np.zeros((2,2),dtype=int);accepted=np.zeros((2,2),dtype=int)
    cap_bound=np.zeros((2,2),dtype=int);fallback=np.zeros((2,2),dtype=int)
    ratios=[[[] for _ in range(2)] for _ in range(2)];mse_outputs=np.zeros((608,2,3,2));nom=np.empty((608,2))
    for frame in frames:
        t,s,c,z=frame;m,K,F,acts=model.step(frame);nom[t]=m
        mle=F@mle
        if s:mle=model.stats[1:3].copy()
        for q,risk in enumerate(RISKS):
            box=model.boxes[f"SIBC-{risk}"]
            base=acts[q+1]
            action_set=[base.copy(),base.copy(),base.copy()]
            if box.box is not None and box.d is not None:
                ids,lo,hi=box.box;d=box.d;proj=model.r.H[ids]@d
                support=float(np.min(np.minimum(lo*proj,hi*proj)))
                if support>0:
                    D=float(d@d);cap=1./np.abs(d).sum();old=min(support/D,cap);up1=min(1.5*support/D,cap);up2=min(1.75*support/D,cap)
                    nominal_step=float(d@mle)/D
                    for j,(rho,up) in enumerate(((.5,up1),(.25,up2))):
                        req=float(np.clip(nominal_step,old,up))
                        if req>old+1e-14 and (not s or base.any()):
                            proposed[q,j]+=1;ratios[q][j].append(req/old-1.)
                        if abs(req-cap)<1e-14 and (not s or base.any()):cap_bound[q,j]+=1
                        if not s or base.any():
                            candidate=d*req;published=m-(m-candidate)
                            endpoint=np.concatenate((lo[:,None]*model.r.H[ids],hi[:,None]*model.r.H[ids]),axis=0)
                            gain=2*(endpoint@published)-float(published@published)
                            if req>old+1e-14 and (not np.isfinite(gain).all() or gain.min()<=1e-12):
                                fallback[q,j]+=1;published=base.copy()
                            elif req>old+1e-14:accepted[q,j]+=1
                            action_set[j+1]=published
            for j,a in enumerate(action_set):mse_outputs[t,q,j,:]=a
    out=[]
    for q,risk in enumerate(RISKS):
        # Compare against the actual frozen SIBC output on every paired step.
        base=np.zeros((608,2))
        original=fair.previous.Online({"PC-E":("PC-E",risk),"SIBC":("SIBC",risk)},LOCK["cuts"])
        for frame in frames:
            tt=frame[0];_,_,_,a=original.step(frame);base[tt]=a[1]
        mse_outputs[:,q,0]=base
        expanded=[]
        for j,rho in enumerate((.5,.25)):
            candidate=mse_outputs[:,q,j+1]
            error_base=np.square(nom-base-truth).sum(axis=1)
            error_new=np.square(nom-candidate-truth).sum(axis=1)
            expanded.append(float((error_base[50:562]-error_new[50:562]).mean()))
        out.append(dict(group=fair.GROUPS[gid],index=index,phase=phase,risk=risk,
            proposed_expand_steps_05=int(proposed[q,0]),accepted_expand_steps_05=int(accepted[q,0]),
            fallback_steps_05=int(fallback[q,0]),cap_bound_steps_05=int(cap_bound[q,0]),
            mean_lambda_increase_05=float(np.mean(ratios[q][0])) if ratios[q][0] else "",
            mean_lambda_increase_025=float(np.mean(ratios[q][1])) if ratios[q][1] else "",
            proposed_expand_steps_025=int(proposed[q,1]),accepted_expand_steps_025=int(accepted[q,1]),
            fallback_steps_025=int(fallback[q,1]),cap_bound_steps_025=int(cap_bound[q,1]),
            MSE_reduction_05=expanded[0],MSE_reduction_025=expanded[1]))
    return out

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--phase",choices=("history","select"),default="select");p.add_argument("--workers",type=int,default=8)
    a=p.parse_args();counts=NEW["history_n"] if a.phase=="history" else NEW["selection_n"]
    jobs=[(g,i,a.phase) for g,n in enumerate(counts) for i in range(n)];rows=[]
    with ProcessPoolExecutor(a.workers,initializer=fair.setup) as pool:
        for block in pool.map(trial,jobs):rows.extend(block)
    out=HERE/f"HEADROOM_{a.phase.upper()}.csv"
    with out.open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    print("saved",len(rows),"rows to",out)
if __name__=="__main__":main()
