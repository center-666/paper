"""Reuse verified main data and keep conventional methods independent."""
import os
for key in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS"):
    os.environ[key]="1"
import ctypes
import csv
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.stats import beta

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"p2_fair_comparison_20261211"
sys.path.insert(0,str(BASE))
import experiment as previous
from experiment import frozen,pa,write,rows,Nominal
CFG=json.loads((HERE/"CONFIGS.json").read_text())
GROUPS=previous.CONFIG["groups"]
BIAS=previous.CONFIG["bias"]

def setup():
    global native
    previous.setup()
    ext="dll" if os.name=="nt" else "so"
    native=ctypes.CDLL(str(HERE/"cache"/f"native.{ext}"))
    arr=np.ctypeslib.ndpointer(np.float64,flags="C_CONTIGUOUS")
    ints=np.ctypeslib.ndpointer(np.int32,flags="C_CONTIGUOUS")
    native.glr_z.argtypes=[ctypes.c_double,ctypes.c_int,ints,arr,arr]
    native.glr_z.restype=None
    native.sweep.argtypes=[ctypes.c_int,arr,ints,arr,arr,arr,arr,arr,arr]
    native.sweep.restype=None

def plant(z):
    return {**frozen.plant,"Z":z}

def generate(seed,gid,index,z,b=None):
    return frozen.replay.generate(seed,gid,index,BIAS[gid] if b is None else b,50,plant(z))

def prefix(frames,z):
    packets=[(t,v-c) for t,s,c,v in frames if s]
    times=np.array([x[0] for x in packets],dtype=np.int32)
    marks=np.array([x[1] for x in packets])
    data=np.empty((len(times),6))
    native.glr_z(float(z),len(times),times,marks,data)
    assert np.isfinite(data).all()
    return times,data

def nominal(frames,z):
    # Nominal constructor uses only frozen plant, never private data.
    r=Nominal()
    r.Z=z
    estimates=[];transitions=[];gains=[]
    for f in frames:
        m,_,K,F,_=r.step(f)
        estimates.append(m);transitions.append(F);gains.append(K)
    return np.array(estimates),np.array(transitions),np.array(gains)

def register_subsets():
    cal=rows(BASE/"CALIBRATION.csv")
    values=np.array([float(r["continuous"]) for r in cal])
    rng=np.random.default_rng(CFG["subset_seed"])
    out=[]; indices=[]
    for rep in range(CFG["calibration_repeats"]):
        permutation=rng.permutation(10000)
        for n in CFG["calibration_sizes"]:
            ids=permutation[:n]
            indices.append(ids.astype("uint16"))
            fingerprint=hashlib.sha256(ids.astype("<u2").tobytes()).hexdigest()
            for risk in CFG["risk"]:
                rank=int(np.ceil((1-risk)*n))
                cut=np.sort(values[ids])[rank-1]
                lo,hi=beta.ppf([.025,.975],n+1-rank,rank)
                out.append(dict(repeat=rep,n=n,risk=risk,rank=rank,threshold=cut,subset_hash=fingerprint,
                                expected_tail_count=n*risk,order_tail_mean=(n+1-rank)/(n+1),
                                order_tail_ci_lo=lo,order_tail_ci_hi=hi))
    write(HERE/"CALIBRATION_SUBSETS.csv",out)
    offsets=np.r_[0,np.cumsum([len(a) for a in indices])]
    np.savez_compressed(HERE/"SUBSET_INDICES.npz",offsets=offsets,indices=np.concatenate(indices))
    return out

def sweep_block(job):
    gid,start=job
    path=HERE/"parts"/f"scale_{gid}_{start:04d}.npz"
    if path.exists():return
    settings=rows(HERE/"CALIBRATION_SUBSETS.csv")
    cuts,back=np.unique([float(r["threshold"]) for r in settings],return_inverse=True)
    totals=np.zeros((len(cuts),2,10))
    nom_total=np.zeros(2)
    for index in range(start,start+20):
        frames,x=generate(previous.CONFIG["confirm_seed"],gid,index,2)
        m,F,K=nominal(frames,2)
        times,stats=prefix(frames,2)
        score=np.zeros(608);score[times]=stats[:,3]
        points=np.zeros((608,2));points[times]=stats[:,4:6]
        sent=np.array([f[1] for f in frames],dtype=np.int32)
        delta=np.zeros((608,2))
        d=np.zeros(2)
        for t in range(608):
            d=F[t]@d+(BIAS[gid]*K[t] if sent[t] and t>=50 else 0.)
            delta[t]=d
        error=np.column_stack((m-x,m))
        result=np.empty((len(cuts),2,6))
        native.sweep(len(cuts),cuts,sent,F,score,points,error,delta,result)
        # Accumulate only complete physical-trial quantities.
        totals[:,:,0]+=result[:,:,0]
        totals[:,:,1]+=result[:,:,2]
        totals[:,:,2]+=result[:,:,1]<-CFG["tolerance"]
        totals[:,:,3]+=result[:,:,5]>=0
        totals[:,:,4]+=result[:,:,1]
        totals[:,:,5]+=result[:,:,4]
        totals[:,:,6]=np.maximum(totals[:,:,6],result[:,:,3])
        totals[:,:,7]+=np.where(result[:,:,5]>=0,result[:,:,5]-50,0)
        totals[:,:,8]+=np.where(result[:,:,5]>=0,1,0)
        totals[:,:,9]+=np.square(result[:,:,0])
        se=np.square(m-x).sum(axis=1)
        nom_total += [se[50:562].mean(),se.mean()]
        if index==0:
            old=[r for r in rows(BASE/"PER_TRIAL.csv") if r["group"]==GROUPS[gid] and r["index"]=="0"]
            for risk in CFG["risk"]:
                threshold=json.loads((BASE/"LOCK.json").read_text())["cuts"][str(risk)]
                j=np.flatnonzero(cuts==threshold)[0]
                reference=next(r for r in old if r["method"]==f"PC-MC-{risk}")
                for h,tag in enumerate(("w","f")):
                    assert abs(result[j,h,0]-float(reference[tag+"_mse"]))<1e-12
                    assert int(result[j,h,2])==int(reference[tag+"_single"])
    np.savez_compressed(path,totals=totals,nominal=nom_total)

def run_scale(workers):
    register_subsets()
    settings=rows(HERE/"CALIBRATION_SUBSETS.csv")
    cuts,back=np.unique([float(r["threshold"]) for r in settings],return_inverse=True)
    jobs=[(g,i) for g,n in enumerate(previous.CONFIG["confirm_n"]) for i in range(0,n,20)]
    (HERE/"parts").mkdir(exist_ok=True)
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        for i,_ in enumerate(pool.map(sweep_block,jobs),1):
            if i%50==0:print("calibration size",i,"/250",flush=True)
    out=[]
    for g,n in enumerate(previous.CONFIG["confirm_n"]):
        total=np.zeros((len(cuts),2,10));nom=np.zeros(2)
        for start in range(0,n,20):
            with np.load(HERE/"parts"/f"scale_{g}_{start:04d}.npz") as data:
                values=data["totals"]
                maxima=np.maximum(total[:,:,6],values[:,:,6])
                total+=values;total[:,:,6]=maxima
                nom+=data["nominal"]
        for row,j in zip(settings,back):
            for h,tag in enumerate(("w","f")):
                v=total[j,h]
                out.append(dict(group=GROUPS[g],N=n,repeat=row["repeat"],n=row["n"],risk=row["risk"],horizon=tag,
                                threshold=row["threshold"],mse=v[0]/n,nom_mse=nom[h]/n,
                                reduction_percent=100*(1-v[0]/nom[h]),single_n=int(v[1]),cumulative_n=int(v[2]),
                                activated_n=int(v[3]),mean_cum_delta=v[4]/n,mean_negative_mass=v[5]/n,
                                max_loss=v[6],mean_wait_if_active=v[7]/v[8] if v[8] else ""))
    write(HERE/"CALIBRATION_SIZE_RESULTS.csv",out)

def cal_block(job):
    z,start=job
    path=HERE/"parts"/f"cal_Z{z}_{start:05d}.csv"
    if path.exists():return
    out=[]
    for index in range(start,start+100):
        frames,_=generate(CFG["sensitivity_cal_seed"],0,index,z,0.)
        times,data=prefix(frames,z)
        out.append(dict(Z=z,index=index,peak=data[:,3].max(initial=0),sent=len(times)))
    write(path,out)

class SensitivityReceiver:
    def __init__(self,z,cuts):
        self.r=frozen.replay.Receiver(plant(z),frozen.replay.control)
        self.r.queries=()
        self.af=frozen.AF(self.r.A,self.r.B,[1,0],self.r.Q,self.r.R,self.r.P.copy(),z,bias_process_variance=CFG["sensitivity_qb"])
        self.boxes=[frozen.Interval() for _ in CFG["risk"]]
        self.points=np.zeros((2,2))
        self.cuts=cuts

def sensitivity_trial(z,gid,index,cuts):
    frames,x=generate(CFG["sensitivity_confirm_seed"],gid,index,z)
    times,stats=prefix(frames,z)
    r=SensitivityReceiver(z,cuts)
    names=["NOM","AF"]+[f"{kind}-{risk}" for kind in ("PC","SIBC") for risk in CFG["risk"]]
    a=np.zeros((608,len(names),2));m=np.empty((608,2));d=np.zeros(2);risk_delta=np.empty((608,2));cursor=0
    for frame in frames:
        t,s,c,p=frame
        m[t],_,K,F,_=r.r.step(frame)
        d=F@d+(BIAS[gid]*K if s and t>=50 else 0.)
        risk_delta[t]=d
        r.points=r.points@F.T
        allowed=[True,True]
        if s:
            for j,eps in enumerate(CFG["risk"]):
                r.points[j]=stats[cursor,4:6] if stats[cursor,3]>cuts[str(eps)] else 0.
            cursor+=1
            r.r.time=t
            direction,levels=pa.decision(r.r,frozen.search,False,tuple(CFG["risk"]))
            allowed=[box.update(r.r.H,direction,levels[eps][0]) for box,eps in zip(r.boxes,CFG["risk"])]
        r.points/=np.maximum(1.,abs(r.points).sum(axis=1))[:,None]
        a[t,1]=frozen.clipped(m[t]-r.af.step(s,c,p,frozen.replay.control(t)))
        a[t,2:4]=r.points
        for j,box in enumerate(r.boxes):
            if allowed[j]:a[t,4+j]=box.action(r.r.H)[0]
        a[t]=m[t]-(m[t]-a[t])
    se=np.square(m[:,None,:]-a-x[:,None,:]).sum(axis=2)
    improvement=((2*risk_delta[:,None,:]-a)*a).sum(axis=2)
    out=[]
    identity=previous.frame_hash(frames,x)
    for j,name in enumerate(names):
        row=dict(Z=z,group=GROUPS[gid],index=index,method=name,sent=len(times),frame_sha256=identity)
        for tag,mask in (("w",slice(50,562)),("f",slice(None))):
            change=improvement[mask,j];active=a[mask,j].any(axis=1)
            first=np.flatnonzero(active)
            row.update({tag+"_"+key:value for key,value in dict(mse=se[mask,j].mean(),single=int(change.min()<-CFG["tolerance"]),
                cumulative=int(change.sum()<-CFG["tolerance"]),cum_delta=change.sum(),max_loss=max(0.,-change.min()),
                negative_mass=-np.minimum(0.,change).sum(),min_delta=change.min(),
                first=int(first[0]+(50 if tag=="w" else 0)) if first.size else "",active_steps=int(active.sum())).items()})
        out.append(row)
    return out

def eval_block(job):
    z,gid,start=job
    path=HERE/"parts"/f"eval_Z{z}_{gid}_{start:04d}.csv"
    if path.exists():return
    cuts=json.loads((HERE/"SENSITIVITY_LOCK.json").read_text())["cuts"][str(z)]
    result=[r for i in range(start,start+20) for r in sensitivity_trial(z,gid,i,cuts)]
    write(path,result)

def run_sensitivity(workers):
    jobs=[(z,i) for z in CFG["Z"] for i in range(0,CFG["sensitivity_cal_n"],100)]
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        for i,_ in enumerate(pool.map(cal_block,jobs),1):
            if i%60==0:print("Z calibration",i,"/300",flush=True)
    cal=[r for z,i in jobs for r in rows(HERE/"parts"/f"cal_Z{z}_{i:05d}.csv")]
    write(HERE/"SENSITIVITY_CALIBRATION.csv",cal)
    cuts={}
    for z in CFG["Z"]:
        peaks=np.sort([float(r["peak"]) for r in cal if int(r["Z"])==z])
        cuts[str(z)]={str(eps):peaks[int(np.ceil((1-eps)*len(peaks)))-1] for eps in CFG["risk"]}
    (HERE/"SENSITIVITY_LOCK.json").write_text(json.dumps(dict(cuts=cuts),indent=2)+"\n")
    jobs=[(z,g,i) for z in CFG["Z"] for g,n in enumerate(CFG["sensitivity_group_n"]) for i in range(0,n,20)]
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        for i,_ in enumerate(pool.map(eval_block,jobs),1):
            if i%30==0:print("Z evaluation",i,"/135",flush=True)
    records=[r for z,g,i in jobs for r in rows(HERE/"parts"/f"eval_Z{z}_{g}_{i:04d}.csv")]
    write(HERE/"SENSITIVITY_PER_TRIAL.csv",records)

def check_native():
    setup()
    old=json.loads((BASE/"LOCK.json").read_text())
    checks=[]
    for gid,g in enumerate(GROUPS):
        frames,x=generate(previous.CONFIG["confirm_seed"],gid,0,2)
        r=previous.Online(previous.specs(),old["cuts"])
        times,data=prefix(frames,2);prefixes=[]
        for f in frames:
            r.step(f)
            if f[1]:prefixes.append(r.last_peak.copy())
        error=np.abs(data[:,3:]-prefixes).max()
        assert error<1e-12
        checks.append(dict(group=g,index=0,max_prefix_difference=error))
    write(HERE/"NATIVE_CHECK.csv",checks)

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("check","scale","sensitivity"))
    parser.add_argument("--workers",type=int,default=12)
    args=parser.parse_args()
    if args.mode=="check":check_native()
    elif args.mode=="scale":run_scale(args.workers)
    else:run_sensitivity(args.workers)
