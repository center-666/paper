# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5"]
# ///
"""Independent, reproducible rerun of the author-specified minimum-projection method."""
import os
for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key]="1"
from pathlib import Path
import argparse, ctypes, csv, json, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np

HERE=Path(__file__).resolve().parent
DATA=HERE/"results"
HORIZON=2000
SEED=202612131701
FIELDS=["Z","group","index","onset","bias","method","mse","nominal","single","actual","peak","wait","active","preactive","full_single","full_harm_steps","window_harm_steps","full_cumulative","tx_total","window_packets","attack_packets_before_comp"]
DLL=None

def engine():
    global DLL
    if DLL is None:
        DLL=ctypes.CDLL(str(HERE/"native/replay.dll"))
        a=np.ctypeslib.ndpointer(np.float64,flags="C_CONTIGUOUS")
        DLL.simulate.argtypes=[ctypes.c_double,ctypes.c_int,ctypes.c_int,ctypes.c_double,a,a,ctypes.c_int]
        DLL.point_filter.argtypes=[ctypes.c_double,ctypes.c_int,a,ctypes.c_double,ctypes.c_double,a]
    return DLL

def noises(group,index,steps):
    phys,event=np.random.SeedSequence([SEED,group,index]).spawn(2)
    rng=np.random.default_rng(phys)
    x=rng.normal(size=2)
    base=800 if group>=200 else 608
    original=np.empty((base,4))
    original[:,0]=rng.normal(size=base)
    original[:,2:]=rng.normal(size=(base,2))
    a=np.empty((steps,4))
    prefix=min(steps,base)
    a[:prefix]=original[:prefix]
    if steps>base:
        tail=rng.normal(size=(steps-base,3))
        a[base:,0]=tail[:,0];a[base:,2:]=tail[:,1:]
    a[:,1]=np.random.default_rng(event).random(steps)
    return np.r_[x,a.ravel()]

def trajectory(z,group,index,onset,bias,steps=HORIZON,mode=1):
    out=np.zeros((steps,20))
    engine().simulate(z,steps,onset,bias,noises(group,index,steps),out,mode)
    if not np.isfinite(out).all():raise ArithmeticError((z,group,index))
    return out

def score(z,group,index):
    out=trajectory(z,group,index,50,0,mode=0)
    pc=np.zeros((HORIZON,5))
    engine().point_filter(z,HORIZON,out,0,0,pc)
    return pc[:,0].max()

def metrics(z,group,index,onset,bias,method,out,action):
    window=slice(onset,onset+512)
    sent=out[:,0].astype(bool)
    e=out[:,3:5]
    delta=out[:,5:7]
    improvement=np.sum((2*delta-action)*action,axis=1)
    sq=np.square(e-action).sum(1)
    active=np.any(action!=0,axis=1)
    waits=np.flatnonzero(active[window])
    active_steps=np.flatnonzero(active)
    if len(active_steps):
        first_active=int(active_steps[0])
        first_packets=int(sent[onset:first_active+1].sum()) if first_active>=onset else 0
    else:
        first_packets=-1
    row=dict(Z=z,group=group,index=index,onset=onset,bias=bias,method=method,
        mse=sq[window].mean(),nominal=np.square(e[window]).sum(1).mean(),
        single=int(improvement[window].min() < -1e-10),
        actual=int((sq[window]-np.square(e[window]).sum(1)).mean()>1e-10),
        peak=max(0.,-improvement.min()),wait=int(waits[0]) if len(waits) else 512,
        active=int(active.any()),preactive=int(active[:onset].any()),
        full_single=int(improvement.min() < -1e-10),full_harm_steps=int((improvement < -1e-10).sum()),
        window_harm_steps=int((improvement[window] < -1e-10).sum()),full_cumulative=int(improvement.sum() < -1e-10),
        tx_total=int(sent.sum()),window_packets=int(sent[window].sum()),attack_packets_before_comp=first_packets)
    return row,sq

def chunk(job):
    phase,z,group,start,count=job
    target=DATA/f"{phase}_Z{z}_G{group}_{start:05d}.npz"
    if target.exists():return str(target.name)
    began=time.perf_counter()
    if phase=="cal":
        values=[score(z,100,index) for index in range(start,start+count)]
        np.savez_compressed(target,scores=values)
    else:
        rows=[];curves=np.zeros((HORIZON,4))
        thresholds=json.loads((DATA/"thresholds.json").read_text())
        cut,strict=thresholds[str(z)]
        for index in range(start,start+count):
            onset=50
            bias=[0.,.35,-.35,.25,-.25][group] if phase=="fixed" else 0
            steps=HORIZON
            if phase=="random":
                rng=np.random.default_rng(np.random.SeedSequence([SEED,200,group,index]))
                onset=int(rng.integers(225))
                lo,hi=[(.10,.20),(.20,.30),(.30,.35)][group//2]
                bias=float(rng.uniform(lo,hi))*(1 if group%2==0 else -1)
                steps=HORIZON
            out=trajectory(z,group if phase=="fixed" else 200+group,index,onset,bias,steps,1 if phase=="fixed" else 2)
            pc=np.zeros((HORIZON,5))
            methods=[("SIBC",out[:,9:11]),("point_step",out[:,11:13])]
            if phase=="fixed":
                engine().point_filter(z,HORIZON,out,cut,strict,pc)
                methods=[("NOM",np.zeros((HORIZON,2))),("PC",pc[:,1:3]),("AF",out[:,14:16]),*methods,("PC_strict",pc[:,3:5])]
            for name,action in methods:
                row,sq=metrics(z,phase+str(group),index,onset,bias,name,out,action)
                rows.append(row)
                if phase=="fixed" and name in ("NOM","PC","AF","SIBC"):
                    curves[:,("NOM","PC","AF","SIBC").index(name)]+=sq
            if phase=="fixed" and group==1:
                example=DATA/f"example_Z{z}_{index:05d}.npz"
                np.savez_compressed(example,trace=out)
        np.savez_compressed(target,rows=json.dumps(rows),curves=curves,count=count)
    return target.name,round(time.perf_counter()-began,2)

def run(phase,n,workers):
    jobs=[]
    if phase=="cal":
        jobs=[(phase,z,100,i,min(100,n-i)) for z in (2,4) for i in range(0,n,100)]
    elif phase=="fixed":
        jobs=[(phase,z,g,i,min(40,total-i)) for z in (2,4) for g in range(5)
              for total in [n*5 if g==0 else n] for i in range(0,total,40)]
    else:
        jobs=[(phase,z,g,i,min(20,n-i)) for z in (2,4) for g in range(6) for i in range(0,n,20)]
    start=time.perf_counter()
    with ProcessPoolExecutor(workers) as pool:
        for i,result in enumerate(pool.map(chunk,jobs),1):
            if i%20==0 or i==len(jobs):print(phase,i,len(jobs),result,"elapsed",round(time.perf_counter()-start),flush=True)

def summarize():
    rows=[]
    for f in DATA.glob("fixed_*.npz"):
        with np.load(f) as x:rows.extend(json.loads(str(x["rows"])))
    for f in DATA.glob("random_*.npz"):
        with np.load(f) as x:rows.extend(json.loads(str(x["rows"])))
    with (DATA/"per_trial.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
    summary=[]
    for phase in ("fixed_attack","fixed_normal","random"):
        for z in (2,4):
            for method in sorted(set(r["method"] for r in rows)):
                rr=[r for r in rows if r["Z"]==z and r["method"]==method and
                    (r["group"].startswith("random") if phase=="random" else
                    r["group"]=="fixed0" if phase=="fixed_normal" else r["group"].startswith("fixed") and r["group"]!="fixed0")]
                if not rr:continue
                mse=np.mean([r["mse"] for r in rr]);nom=np.mean([r["nominal"] for r in rr])
                summary.append(dict(phase=phase,Z=z,method=method,n=len(rr),mse=mse,reduction=100*(1-mse/nom),
                    single=sum(r["single"] for r in rr),actual=sum(r["actual"] for r in rr),
                    active=sum(r["active"] for r in rr),preactive=sum(r["preactive"] for r in rr),
                    peak=max(r["peak"] for r in rr),wait=float(np.median([r["wait"] for r in rr]))))
    (DATA/"summary.json").write_text(json.dumps(summary,indent=2),encoding="utf8")
    for z in (2,4):
        total=np.zeros((HORIZON,4));n=0
        for g in range(1,5):
            for f in DATA.glob(f"fixed_Z{z}_G{g}_*.npz"):
                with np.load(f) as x:total+=x["curves"];n+=int(x["count"])
        if n:np.savetxt(DATA/f"mean_Z{z}.csv",np.c_[np.arange(HORIZON),total/n],delimiter=",",header="t,NOM,PC,AF,SIBC",comments="")
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("phase",choices=["pilot","cal","fixed","random","summarize"])
    p.add_argument("--n",type=int);p.add_argument("--workers",type=int,default=8);a=p.parse_args()
    DATA.mkdir(exist_ok=True)
    if a.phase=="pilot":
        for z in (2,4):
            start=time.perf_counter()
            for i in range(5):
                r=trajectory(z,1,i,50,.35)
                print(z,i,int(r[:,0].sum()),np.flatnonzero(r[:,13]>0)[:1],r[:,2].mean())
            print("seconds",time.perf_counter()-start)
    elif a.phase=="cal":
        run("cal",a.n or 20000,a.workers)
        cuts={}
        for z in (2,4):
            vals=np.concatenate([np.load(f)["scores"] for f in sorted(DATA.glob(f"cal_Z{z}_*.npz"))])
            cuts[str(z)]=np.quantile(vals,[.99,.9995],method="linear").tolist()
        (DATA/"thresholds.json").write_text(json.dumps(cuts,indent=2))
        print(cuts)
    elif a.phase=="summarize":summarize()
    else:run(a.phase,a.n or (2000 if a.phase=="fixed" else 1000),a.workers)
