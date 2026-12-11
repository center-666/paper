"""Development-only direction references under the existing SIBC parameter outer set."""
import sys,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from run_diagnostics import NEW,THIS,BIAS,GROUPS
RISK=.001
import run_experiments as fair
from run_experiments import frozen
LOCK=json.loads((fair.BASE/"LOCK.json").read_text())


def run_one(job):
    gid,i=job;group=GROUPS[gid];bias=BIAS[gid]
    frames,truth=fair.generate(NEW["selection_seed"],gid,i,2.,bias)
    methods={"PC-E":("PC-E",RISK),"SIBC":("SIBC",RISK)}
    model=fair.previous.Online(methods,LOCK["cuts"])
    acts=np.zeros((608,3,2));nom=np.empty((608,2));trans=np.empty((608,2,2));gains=np.empty((608,2))
    mle=np.zeros(2);adj=None;last_fixed=None;conditioned=False
    for frame in frames:
        t,s,c,z=frame;m,K,F,out=model.step(frame);nom[t]=m;trans[t]=F;gains[t]=K
        mle=F@mle
        if s:mle=model.stats[1:3].copy()
        box=model.boxes["SIBC"]
        fixed=box.d.copy() if box.box is not None and box.d is not None else None
        if fixed is not None:
            changed=last_fixed is None or not np.array_equal(fixed,last_fixed)
            if changed:adj=fixed.copy()
            elif adj is not None:
                try:
                    adj=np.linalg.solve(F.T,adj)
                    adj=adj/max(1e-300,np.abs(adj).max())
                except np.linalg.LinAlgError:adj=None
            last_fixed=fixed.copy()
        else:adj=None
        if box.box is None:continue
        for j,direction in enumerate((fixed,mle,adj)):
            if direction is None or not np.isfinite(direction).all() or np.abs(direction).max()<1e-14:continue
            d=np.asarray(direction,dtype=float)/np.abs(direction).max()
            temp=frozen.Interval();temp.box=box.box;temp.d=d
            a=temp.action(model.r.H)[0]
            if s and not out[1].any():a=np.zeros(2)
            acts[t,j]=m-(m-a)
    bias_trace=np.zeros((608,2));d=np.zeros(2)
    for frame in frames:
        t,s,c,z=frame
        d=trans[t]@d+(bias*gains[t] if s and t>=50 else 0.)
        bias_trace[t]=d
    risk=((2*bias_trace[:,None,:]-acts)*acts).sum(axis=2)
    se=np.square(nom[:,None,:]-acts-truth[:,None,:]).sum(axis=2)
    labels=("fixed","mle_direction","adjoint")
    out=[]
    for j,label in enumerate(labels):
        r=risk[50:562,j];a=acts[50:562,j]
        out.append(dict(group=group,index=i,risk=RISK,method=label,
            mse=float(se[50:562,j].mean()),single=int(r.min()<-NEW["tolerance"]),
            cumulative=int(r.sum()<-NEW["tolerance"]),min_delta=float(r.min()),
            negative_mass=float(-np.minimum(r,0).sum()),active_steps=int(a.any(axis=1).sum()),
            physical_sha=fair.previous.frame_hash(frames,truth)))
    return out

def main():
    jobs=[(g,i) for g,n in enumerate(NEW["selection_n"]) for i in range(n)]
    results=[]
    with ProcessPoolExecutor(8,initializer=fair.setup) as pool:
        for block in pool.map(run_one,jobs):results.extend(block)
    fair.write(THIS/"DIRECTION_REFERENCES.csv",results)
if __name__=="__main__":main()
