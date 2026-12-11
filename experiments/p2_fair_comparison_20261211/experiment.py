"""Fair comparison using the manuscript's zero-offset receiver and prefix likelihoods."""
import os
for key in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key]="1"
import csv
import ctypes
import hashlib
import json
import math
import sys
from pathlib import Path
from time import perf_counter_ns
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STAGE = ROOT / "reviews/paper2_stage8_deepening"
EVIDENCE = STAGE / "submission_evidence"
FORMAL = Path(os.getenv("P2_FORMAL", str(Path("D:/wenxian/paper2") / STAGE.relative_to(ROOT) / "sibc_frozen_formal_20261210")))
CACHE = HERE / "cache"
CONFIG = json.loads((HERE/"CONFIGS.json").read_text())
sys.path.insert(0,str(EVIDENCE/"stage9_audit"))
import audit
frozen = audit.frozen
pa = audit.pa

def setup():
    global prefix
    frozen.setup(FORMAL,CACHE)
    ext = "dll" if os.name=="nt" else "so"
    prefix = ctypes.CDLL(str(CACHE/f"prefix.{ext}"))
    prefix.create_prefix.restype=ctypes.c_void_p
    prefix.free_prefix.argtypes=[ctypes.c_void_p]
    prefix.free_prefix.restype=None
    prefix.step_prefix.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_double,np.ctypeslib.ndpointer(np.float64,flags="C_CONTIGUOUS")]
    prefix.step_prefix.restype=None

def rows(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def write(path, records):
    tmp = path.with_suffix(path.suffix+".tmp")
    with tmp.open("w",encoding="utf8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    os.replace(tmp,path)

def generate(seed,gid,i):
    return frozen.replay.generate(seed,gid,i,CONFIG["bias"][gid],50,frozen.plant)

def frame_hash(frames,truth):
    arr=np.array([(t,float(s),c,z if s else 0.) for t,s,c,z in frames],dtype="<f8")
    return hashlib.sha256(arr.tobytes()+np.asarray(truth,dtype="<f8").tobytes()).hexdigest()

class Nominal:
    def __init__(self):
        p=frozen.plant
        self.A,self.B,self.Q,self.P=(np.array(p[k],float) for k in ("A","B","Q","P0"))
        self.Z,self.R=float(p["Z"]),float(p["R"][0][0])
        self.prior=np.zeros(2)
    def step(self,frame):
        t,s,c,z=frame
        K=self.P[:,0]/(self.P[0,0]+self.R+(0 if s else 1/self.Z))
        T=np.eye(2)
        T[:,0]-=K
        F=T@self.A
        self.P=self.A@(T@self.P)@self.A.T+self.Q
        self.P=(self.P+self.P.T)/2
        m=self.prior+K*((z if s else c)-self.prior[0])
        self.prior=self.A@m+self.B@frozen.replay.control(t)
        return m,None,K,F,None

def specs(tuned=None,historical=False):
    out={"NOM":("NOM",0),"AF-original":("AF",1e-4)}
    if tuned is not None and tuned!=1e-4:
        out["AF-tuned"]=("AF",tuned)
    if historical:
        out["PC-grid-old"]=("grid",.001)
    for risk in CONFIG["risk"]:
        for kind in ("PC-E","PC-MC","SIBC"):
            out[f"{kind}-{risk}"]=(kind,risk)
    return out

class Online:
    """One or several isolated method states with common prior-only likelihood cache."""
    def __init__(self,methods,cuts):
        self.methods=methods
        self.cuts=cuts
        self.r=(audit.engine() if any(k in ("PC-E","SIBC") for k,_ in methods.values()) else Nominal())
        self.boxes={n:frozen.Interval() for n,(k,_) in methods.items() if k=="SIBC"}
        self.af={n:frozen.AF(self.r.A,self.r.B,[1,0],self.r.Q,self.r.R,self.r.P.copy(),self.r.Z,bias_process_variance=v)
                 for n,(k,v) in methods.items() if k=="AF"}
        self.points={n:np.zeros(2) for n,(k,_) in methods.items() if k.startswith("PC") or k=="grid"}
        self.risks=tuple(v for k,v in methods.values() if k=="SIBC")
        self.crossed={v:False for k,v in methods.values() if k in ("PC-E","SIBC")}
        self.last_peak=None
        self.native_state=prefix.create_prefix() if self.points else None
        self.stats=np.empty(6)
    def __del__(self):
        if getattr(self,"native_state",None):
            prefix.free_prefix(self.native_state)
    def step(self,frame):
        t,s,c,z=frame
        r=self.r
        m,_,K,F,_=r.step(frame)
        if self.points:
            prefix.step_prefix(self.native_state,int(s),z-c if s else 0.,self.stats)
        if s:
            if self.points:
                grid=self.stats[0]
                grid_point=self.stats[1:3]
                peak=self.stats[3:]
                self.last_peak=peak
            if self.crossed:
                log_e=np.logaddexp(-math.log(t+2),np.logaddexp.reduce(r.log_mass)-math.log(r.reference.size))
                for risk in self.crossed:
                    self.crossed[risk] |= bool(log_e > -math.log(risk))
            if self.boxes:
                r.time=t
                d,levels=pa.decision(r,frozen.search,False,self.risks)
        actions={}
        for name,(kind,v) in self.methods.items():
            a=np.zeros(2)
            if name in self.points:
                if not s:
                    a=F@self.points[name]
                elif kind=="grid":
                    if grid > self.cuts["grid0.1"]: a=grid_point
                else:
                    passed=(log_e > -math.log(v)) if kind=="PC-E" else (peak[0]>self.cuts[str(v)])
                    if passed: a=peak[1:]
                self.points[name]=a=frozen.clipped(a)
            elif name in self.af:
                a=frozen.clipped(m-self.af[name].step(s,c,z,frozen.replay.control(t)))
            elif name in self.boxes:
                box=self.boxes[name]
                if not s or box.update(r.H,d,levels[v][0]):
                    a=box.action(r.H)[0]
            actions[name]=m-(m-a)
            if kind in ("PC-E","SIBC") and not self.crossed[v] and actions[name].any():
                raise ArithmeticError("Nonzero displacement precedes reference crossing")
        return m,K,F,np.array(list(actions.values()))

def evaluate(frames,x,b,methods,cuts,check=False):
    model=Online(methods,cuts)
    n=len(frames)
    actions=np.empty((n,len(methods),2))
    delta=np.zeros(2)
    bias=np.empty((n,2)); nominal=np.empty_like(bias)
    mu_prior=np.zeros(2)
    peaks=[]
    for t,frame in enumerate(frames):
        _,s,c,z=frame
        m,K,F,actions[t]=model.step(frame)
        nominal[t]=m
        delta=F@delta+(b*K if s and t>=50 else 0.)
        bias[t]=delta
        if check:
            observation=(z-(b if t>=50 else 0.)) if s else c
            mu=mu_prior+K*(observation-mu_prior[0])
            mu_prior=model.r.A@mu+model.r.B@frozen.replay.control(t)
            np.testing.assert_allclose(m-mu,delta,atol=3e-14,rtol=1e-13)
            if s and model.last_peak is not None: peaks.append(model.last_peak.copy())
    if np.abs(actions).sum(axis=2).max()>1+1e-12 or not np.isfinite(actions).all():
        raise ArithmeticError("Invalid published output")
    se=np.square(nominal[:,None,:]-actions-x[:,None,:]).sum(axis=2)
    risk=((2*bias[:,None,:]-actions)*actions).sum(axis=2)
    sent=np.array([f[1] for f in frames])
    result=[]
    for j,name in enumerate(methods):
        row={"method":name,"sent":int(sent.sum())}
        for tag,mask in (("w",slice(50,562)),("f",slice(None))):
            change=risk[mask,j]
            active=actions[mask,j].any(axis=1)
            first=np.flatnonzero(active)
            origin=50 if tag=="w" else 0
            fields=dict(mse=se[mask,j].mean(),min_delta=change.min(),cum_delta=change.sum(),
                        max_loss=max(0.,-change.min()),negative_mass=-np.minimum(0,change).sum(),
                        neg_steps=int((change < -CONFIG["tol"]).sum()),raw_neg_steps=int((change<0).sum()),
                        single=int(change.min() < -CONFIG["tol"]),cumulative=int(change.sum() < -CONFIG["tol"]),
                        first=int(first[0]+origin) if first.size else "",active_steps=int(active.sum()),
                        norm2_mean=np.square(actions[mask,j]).sum(axis=1).mean())
            row.update({tag+"_"+k:v for k,v in fields.items()})
        result.append(row)
    return result,np.array(peaks)
