"""Offline true/nominal projection and step-headroom diagnostics for the frozen SIBC."""
import sys,json,csv
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from run_diagnostics import NEW,THIS,LOCK
import run_experiments as fair
from run_experiments import frozen

RISKS=(.001,.01)
GROUPS=fair.GROUPS
BIAS=fair.BIAS

def trial(job):
    gid,index=job;group=GROUPS[gid];bias=BIAS[gid]
    frames,truth=fair.generate(NEW["development_seed"],gid,index,2.,bias)
    methods={"PC-E":("PC-E",.001),**{f"SIBC-{e}":("SIBC",e) for e in RISKS}}
    model=fair.previous.Online(methods,LOCK["cuts"])
    transition=np.empty((608,2,2));gain=np.empty((608,2))
    nominal=np.empty((608,2));directions=np.zeros((608,2,2));supports=np.zeros((608,2))
    actions=np.zeros((608,2,2));mle=np.zeros((608,2));mle_vector=np.zeros(2);log_e=np.zeros(608)
    box_sizes=np.zeros((608,2));response_diameter=np.zeros((608,2))
    e_cross={e:None for e in RISKS};cert={e:None for e in RISKS};positive={e:None for e in RISKS};first={e:None for e in RISKS}
    for frame in frames:
        t,s,c,z=frame
        m,K,F,out=model.step(frame)
        nominal[t]=m;transition[t]=F;gain[t]=K
        mle_vector=F@mle_vector
        if s:mle_vector=model.stats[1:3].copy()
        if s:
            le=float(np.logaddexp(-np.log(t+2),np.logaddexp.reduce(model.r.log_mass)-np.log(model.r.reference.size)))
            log_e[t]=le
            for e in RISKS:
                if e_cross[e] is None and le>-np.log(e):e_cross[e]=t
        elif t:log_e[t]=log_e[t-1]
        for j,e in enumerate(RISKS):
            box=model.boxes[f"SIBC-{e}"]
            if box.box is None or box.d is None:continue
            d=np.asarray(box.d)
            ids,lo,hi=box.box
            q=model.r.H[ids]@d
            support=float(np.min(np.minimum(lo*q,hi*q)))
            directions[t,j]=d;supports[t,j]=support;box_sizes[t,j]=len(ids)
            endpoints=np.concatenate((lo[:,None]*model.r.H[ids],hi[:,None]*model.r.H[ids]),axis=0)
            response_diameter[t,j]=float(np.sqrt(((endpoints.max(0)-endpoints.min(0))**2).sum()))
            if s and cert[e] is None:cert[e]=t
            if support>0 and positive[e] is None:positive[e]=t
            if support>0:
                active=out[j+1].any()
                if active and first[e] is None:first[e]=t
                actions[t,j]=out[j+1]
                mle[t,j]=float(d@mle_vector)
    delta=np.zeros((608,2));current=np.zeros(2)
    for t in range(608):
        current=transition[t]@current+(bias*gain[t] if frames[t][1] and t>=50 else 0.)
        delta[t]=current
    records=[]
    for j,e in enumerate(RISKS):
        f=first[e]
        tstar=f if f is not None else positive[e]
        d=directions[tstar,j] if tstar is not None else np.zeros(2)
        true_projection=float(d@delta[tstar]) if tstar is not None else ""
        safe=supports[tstar,j] if tstar is not None else ""
        published_lambda=float(d@actions[tstar,j]/(d@d)) if tstar is not None and d@d else ""
        nominal_projection=float(mle[tstar,j]) if tstar is not None else ""
        records.append(dict(group=group,index=index,risk=e,seed=NEW["development_seed"],
            physical_sha=fair.previous.frame_hash(frames,truth),E_cross=e_cross[e],first_certificate=cert[e],
            first_positive_support=positive[e],first_nonzero=f,
            packets_before_first=sum(int(frames[k][1]) for k in range(50,f)) if f is not None else "",
            true_projection_at_first_action=true_projection,safe_lower_at_first_action=safe,
            projection_headroom=true_projection-safe if f is not None else "",
            nominal_MLE_projection_at_first_action=nominal_projection,
            published_lambda=published_lambda,
            old_lambda=safe/(d@d) if f is not None and d@d else "",
            l1_cap_lambda=1/np.abs(d).sum() if f is not None and np.abs(d).sum() else "",
            response_outer_diameter=response_diameter[tstar,j] if tstar is not None else "",
            retained_onsets=box_sizes[tstar,j] if tstar is not None else "",
            positive_support_steps=int((supports[:,j]>0).sum()),
            any_true_group_projection_violation=int(any(
                directions[t,j]@delta[t]+1e-10<supports[t,j]
                for t in range(50,608) if supports[t,j]>0 and np.any(directions[t,j])))))
    return records

def main():
    jobs=[(g,i) for g,n in enumerate(NEW["history_n"]) for i in range(n)]
    out=[]
    with ProcessPoolExecutor(12,initializer=fair.setup) as pool:
        for n,block in enumerate(pool.map(trial,jobs),1):
            out.extend(block)
            if n%50==0:print(n,"/",len(jobs),flush=True)
    fair.write(THIS/"PROJECTION_DIAGNOSTIC.csv",out)
if __name__=="__main__":main()
