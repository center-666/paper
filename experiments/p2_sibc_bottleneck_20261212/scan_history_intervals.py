"""Finite continuous-log-likelihood outer-interval diagnostic; never alters online decisions."""
from __future__ import annotations
import ctypes,json,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.optimize import linprog
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p2_final_baselines_20261212"))
import run_experiments as fair
from run_experiments import frozen,write,rows
from run_diagnostics import origin_in_outer_hull
NEW=json.loads((HERE/"CONFIGS.json").read_text())
BASE=fair.BASE
LOCK=json.loads((BASE/"LOCK.json").read_text())
GROUPS=fair.GROUPS
BIAS=fair.BIAS
RESOLUTION=1e-5
NODE_BUDGET=1024
CAPACITY=100000

def intersect(a,b):
    out=[]
    for l1,u1 in a:
        for l2,u2 in b:
            lo=max(l1,l2);hi=min(u1,u2)
            if lo<=hi:out.append((lo,hi))
    out.sort();merged=[]
    for lo,hi in out:
        if merged and lo<=merged[-1][1]+1e-13:merged[-1]=(merged[-1][0],max(merged[-1][1],hi))
        else:merged.append((lo,hi))
    return merged

def read_outer(receiver,cut):
    n=len(receiver.r.H)
    if not n:return {},0,0
    triples=np.empty(CAPACITY*3);unresolved=ctypes.c_int();overflow=ctypes.c_int()
    count=native.outer_likelihood_intervals(n,receiver.r.marks,receiver.r.linear,receiver.r.curvature,
        receiver.r.log_den,receiver.r.Z,cut,.35,RESOLUTION,NODE_BUDGET,triples,CAPACITY,
        ctypes.byref(unresolved),ctypes.byref(overflow))
    out={}
    for k,l,u in triples[:3*count].reshape(-1,3):out.setdefault(int(k),[]).append((l,u))
    return out,unresolved.value,overflow.value

def geometry(intervals,H,include_zero):
    points=[]
    for k,segments in intervals.items():
        for lo,hi in segments:
            points.extend((lo*H[k],hi*H[k]))
    if include_zero:points.append(np.zeros(2))
    if not points:return dict(nonempty=False,contains_origin=True,components=0,width=0.,distance=0.)
    points=np.asarray(points);fit=linprog(np.zeros(len(points)),A_eq=np.vstack((points.T,np.ones(len(points)))),
        b_eq=np.array([0.,0.,1.]),bounds=(0,None),method="highs")
    dist=0.
    if not fit.success:
        from scipy.spatial import ConvexHull
        unique=np.unique(points,axis=0)
        try:poly=unique[ConvexHull(unique).vertices]
        except Exception:poly=unique
        dist=min(float(np.linalg.norm(a+np.clip(-a@v/max(v@v,1e-300),0,1)*v))
                 for a,v in ((a,b-a) for a,b in zip(poly,np.roll(poly,-1,axis=0))))
    return dict(nonempty=True,contains_origin=bool(fit.success),components=sum(len(x) for x in intervals.values()),
                width=float(sum(hi-lo for seg in intervals.values() for lo,hi in seg)),distance=dist)

def trial(gid,index):
    group=GROUPS[gid];seed=NEW["development_seed"]
    frames,truth=fair.generate(seed,gid,index,2.,BIAS[gid])
    ref=next(r for r in rows(BASE/"PER_TRIAL.csv") if r["group"]==group and int(r["index"])==index)
    assert fair.previous.frame_hash(frames,truth)==ref["frame_sha256"]
    model=fair.previous.Online({"PC-E":("PC-E",.001),"SIBC":("SIBC",.001)},LOCK["cuts"])
    hist={.001:{},.01:{}};future={.001:True,.01:True}
    first_cur={e:None for e in hist};first_hist={e:None for e in hist}
    aggregate={e:dict(unresolved=0,overflow=0) for e in hist}
    records=[];original_first=None
    for frame in frames:
        t,s,c,z=frame
        _,_,_,actions=model.step(frame)
        if s:
            loge=float(np.logaddexp(-np.log(t+2),np.logaddexp.reduce(model.r.log_mass)-np.log(model.r.reference.size)))
            for eps in hist:
                cut=loge+np.log(eps)
                cur,u,o=read_outer(model,cut);aggregate[eps]["unresolved"]+=u;aggregate[eps]["overflow"]+=o
                cumulative={}
                for k,segments in cur.items():
                    if k in hist[eps]:cumulative[k]=intersect(hist[eps][k],segments)
                    elif future[eps]:cumulative[k]=segments
                    else:cumulative[k]=[]
                future[eps]=future[eps] and cut<=0
                cg=geometry(cur,model.r.H,cut<=0)
                hg=geometry(cumulative,model.r.H,future[eps])
                if cg["nonempty"] and not cg["contains_origin"] and first_cur[eps] is None:first_cur[eps]=t
                if hg["nonempty"] and not hg["contains_origin"] and first_hist[eps] is None:first_hist[eps]=t
                hist[eps]=cumulative
                records.append(dict(group=group,index=index,t=t,risk=eps,log_e=loge,cut=cut,
                    current_nonempty=cg["nonempty"],current_origin_in_outer_hull=cg["contains_origin"],
                    current_components=cg["components"],current_width=cg["width"],current_hull_distance=cg["distance"],
                    history_nonempty=hg["nonempty"],history_origin_in_outer_hull=hg["contains_origin"],
                    history_components=hg["components"],history_width=hg["width"],history_hull_distance=hg["distance"],
                    unresolved_nodes=u,overflow=o,_current=cur,_history=cumulative,_future=future[eps]))
        if original_first is None and t>=50 and actions[1].any():original_first=t
    if BIAS[gid]!=0:
        affected_index=sum(int(frame[1]) for frame in frames if frame[0]<50)
        for item in records:
            if item["t"]<50:
                current_ok=history_ok=True
            else:
                # If the attack has not yet affected a transmitted packet, it belongs to the shared future-onset class.
                sends_at_or_after=sum(int(frame[1]) for frame in frames if 50<=frame[0]<=item["t"])
                attack_group=affected_index
                not_yet_group=sends_at_or_after==0
                current_segments=item["_current"].get(attack_group,[])
                history_segments=item["_history"].get(attack_group,[])
                current_ok=(item["_future"] and not_yet_group) or any(lo<=BIAS[gid]<=hi for lo,hi in current_segments)
                history_ok=(item["_future"] and not_yet_group) or any(lo<=BIAS[gid]<=hi for lo,hi in history_segments)
            item["true_parameter_in_current_outer"]=current_ok
            item["true_parameter_in_history_outer"]=history_ok
    else:
        for item in records:item["true_parameter_in_current_outer"]="not_applicable";item["true_parameter_in_history_outer"]="not_applicable"
    for item in records:
        del item["_current"];del item["_history"];del item["_future"]
    return dict(group=group,index=index,seed=seed,physical_sha=ref["frame_sha256"],
        first_current_excludes=first_cur,first_history_excludes_origin=first_hist,
        original_first_nonzero=original_first,records=records,search=aggregate)

def worker_init():
    fair.setup()
    global native
    native=ctypes.CDLL(str(HERE/"cache"/("outer.dll" if sys.platform=="win32" else "outer.so")))
    arr=np.ctypeslib.ndpointer(np.float64,flags="C_CONTIGUOUS")
    native.outer_likelihood_intervals.argtypes=[ctypes.c_int,*([arr]*4),ctypes.c_double,ctypes.c_double,
        ctypes.c_double,ctypes.c_double,ctypes.c_int,arr,ctypes.c_int,ctypes.POINTER(ctypes.c_int),ctypes.POINTER(ctypes.c_int)]
    native.outer_likelihood_intervals.restype=ctypes.c_int

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--n-per-group",type=int,default=2);p.add_argument("--workers",type=int,default=4)
    a=p.parse_args()
    jobs=[(g,i) for g in range(5) for i in range(a.n_per_group)]
    results=[]
    with ProcessPoolExecutor(a.workers,initializer=worker_init) as pool:
        for i,r in enumerate(pool.map(worker_trial,(job for job in jobs)),1):
            results.append(r);print(i,"/",len(jobs),flush=True)
    flat=[row for res in results for row in res["records"]]
    write(HERE/"HISTORY_INTERVAL_DIAGNOSTIC.csv",flat)
    summaries=[]
    for r in results:
        for eps,vals in r["search"].items():
            summaries.append(dict(group=r["group"],index=r["index"],risk=eps,first_current_excludes_origin=vals if False else r["first_current_excludes"][eps],
                first_history_excludes_origin=r["first_history_excludes_origin"][eps],original_first_nonzero=r["original_first_nonzero"],
                unresolved_nodes=vals["unresolved"],overflow=vals["overflow"]))
    write(HERE/"HISTORY_INTERVAL_SUMMARY.csv",summaries)

def worker_trial(job):
    # worker_init creates module-global library/function pointers
    return trial(*job)

if __name__=="__main__":main()
