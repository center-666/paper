"""Replay the five frozen strata. Only offline scoring sees truth and injected bias."""
import os
for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key]="1"
import argparse, csv, ctypes, hashlib, io, json, sys, time, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
RT=HERE.parent/"fixed_direction_final/path_a_rt0/results"
sys.path.insert(0,str(HERE.parent/"fast"))
from simulate_rt0 import generate,control,PLANT

CASES=(("normal",0,0.,3000),("large_positive",1,.35,500),("large_negative",2,-.35,500),
       ("medium_positive",3,.25,500),("medium_negative",4,-.25,500))
EPS=(.001,.01,.02,.05)
W=slice(50,562)
MATRIX=np.asarray(PLANT["A"],float)
INPUT=np.asarray(PLANT["B"],float)
NOISE=np.asarray(PLANT["Q"],float)
ARCHIVE=RT/"observations.zip"

def init(cache):
    global path, old
    path=ctypes.CDLL(str(Path(cache).resolve()/("receiver.dll" if os.name=="nt" else "receiver.so"))).path
    arr=np.ctypeslib.ndpointer(dtype=np.float64,flags="C_CONTIGUOUS")
    path.argtypes=[ctypes.c_int,ctypes.c_double,*([arr]*6),ctypes.c_int,ctypes.c_double]
    path.restype=None
    with (RT/"runs.csv").open() as f:
        old={(r["group"],int(r["index"]),r["method"]):r for r in csv.DictReader(f)}

def save_csv(file,rows):
    with file.open("w",newline="",encoding="utf8") as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader();w.writerows(rows)

def filter_history(frames,bias):
    n=len(frames); nom=np.empty((n,2));delta=np.empty_like(nom)
    features=np.empty((n,8));obs=np.empty((n,2));ns=np.empty(n)
    P=np.array(PLANT["P0"],float);prior=np.zeros(2);difference=np.zeros(2)
    for t,s,c,z in frames:
        tic=time.perf_counter_ns()
        V=P[0,0]+.02+(0 if s else .5)
        K=P[:,0]/V
        T=np.eye(2);T[:,0]-=K
        F=T@MATRIX;P=MATRIX@(T@P)@MATRIX.T+NOISE;P=(P+P.T)/2
        residual=(z if s else c)-prior[0]
        nom[t]=prior+K*residual;prior=MATRIX@nom[t]+INPUT@control(t)
        features[t]=(residual,1/V,*K,*F.ravel());obs[t]=(s,z-c if s else 0)
        ns[t]=time.perf_counter_ns()-tic
        difference=F@difference+(bias*K if s and t>=50 else 0)
        delta[t]=difference
    return nom,delta,features,obs,ns

def block(job):
    case,gid,bias,start,size,output,timing=job
    target=output/f"{case}_{start:04}.csv"
    with zipfile.ZipFile(ARCHIVE) as archive:
        with np.load(io.BytesIO(archive.read(f"{case}_{start:04d}.npz"))) as data:
            packs={name:data[name] for name in data.files}
    rows=[]
    for j in range(size):
        index=start+j
        frames,x=generate(202612103202,gid,index,bias,50)
        a,b=packs["offset"][j:j+2]
        np.testing.assert_array_equal(np.array([(t,c,z) for t,s,c,z in frames if s]).reshape(-1,3),
             np.column_stack((packs["t"][a:b],packs["center"][a:b],packs["z"][a:b])))
        nom,delta,coeff,obs,ns=filter_history(frames,bias)
        sent=obs[:,0].astype(bool)
        mse0=np.square((nom-x)[W]).sum(axis=1).mean()
        assert abs(mse0-float(old[case,index,"NOM"]["mse"]))<1e-13
        for mode,method in enumerate(("A","B","original")):
            for e in EPS:
                act=np.zeros((608,2));cost=np.zeros(608);gate=np.zeros(608);miss=np.zeros(608)
                path(mode,e,obs,coeff,act,cost,gate,miss,50,bias)
                assert np.isfinite(act).all() and np.isfinite(gate).all() and np.max(abs(act).sum(axis=1))<=1+1e-12
                estimate=nom-act
                actual=nom-estimate
                loss=np.square((estimate-x)[W]).sum(axis=1).mean()
                risks=((2*delta-actual)*actual).sum(axis=1)[W]
                active=np.any(actual!=0,axis=1)
                first=np.flatnonzero(active[W])
                if mode==2 and e in (.001,.01):
                    reference=old[case,index,"S001" if e==.001 else "S01"]
                    assert abs(loss-float(reference["mse"]))<1e-11,(case,index,loss,reference["mse"])
                    assert int(active.any())==int(reference["full"])
                rows.append(dict(group=case,index=index,method=method,epsilon=e,mse=loss,active=int(bool(first.size)),
                    full=int(active.any()),single=int(risks.min() < -1e-10),cumulative=int(risks.sum() < -1e-10),
                    peak=max(0.,-risks.min()),wait=int(first[0]) if first.size else "",outer_miss=int(miss.any()),
                    packet_count=int(sent.sum()),packet_ns=float((cost+ns)[sent].sum()) if timing else "",
                    step_ns=float((cost+ns).sum()) if timing else ""))
    save_csv(target,rows)
    return target.name

def main():
    p=argparse.ArgumentParser()
    p.add_argument("cache",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--limit",type=int);p.add_argument("--workers",type=int,default=12)
    p.add_argument("--timing",action="store_true")
    args=p.parse_args()
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()=="618c76ace3e393d04d96f4e5c859aaed52214f702eca61ce86313905beee7a82"
    args.output.mkdir(exist_ok=False,parents=True)
    jobs=[]
    for case,gid,b,n in CASES:
        if args.timing and gid not in (1,2):continue
        count=min(n,args.limit or n)
        jobs.extend((case,gid,b,start,min(20,count-start),args.output,args.timing) for start in range(0,count,20))
    init(args.cache)
    if args.workers==1:
        for job in jobs:print(block(job),flush=True)
    else:
        with ProcessPoolExecutor(args.workers,initializer=init,initargs=(args.cache,)) as pool:
            for i,name in enumerate(pool.map(block,jobs),1):
                if i%25==0: print(i,len(jobs),name,flush=True)
if __name__=="__main__":main()
