"""Frozen-record calibration, full-history replay and single-thread receiver timing."""
import os
for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key]="1"
import argparse,csv,ctypes,gzip,hashlib,io,json,platform,sys,time,zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from scipy.stats import t,beta
HERE=Path(__file__).resolve().parent
RT=HERE.parent/"fixed_direction_final/path_a_rt0"
RESULTS=RT/"results"
sys.path.insert(0,str(RT))
import run as frozen
from run import pa
CASES=pa.CASES;W=pa.WINDOW
METHODS=("PC","AF","S001","S01","grid1","cont01","cont1","cont_fixed")
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def write(p,rows):
    with p.open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
def init(cache,formal):
    global lib, expected
    frozen.setup(formal,cache)
    lib=ctypes.CDLL(str(cache/("glr.dll" if os.name=="nt" else "glr.so"))).glr
    ints=np.ctypeslib.ndpointer(np.int32,flags="C_CONTIGUOUS")
    arr=np.ctypeslib.ndpointer(np.float64,flags="C_CONTIGUOUS")
    lib.argtypes=[ctypes.c_int,ints,arr,arr];lib.restype=None
    expected={(r["group"],int(r["index"]),r["method"]):r for r in read(RESULTS/"runs.csv")}
def packets(group,start):
    with zipfile.ZipFile(RESULTS/"observations.zip") as arc:
        name=f"{group}_{start:05d}.npz" if group=="cal" else f"{group}_{start:04d}.npz"
        with np.load(io.BytesIO(arc.read(name))) as data:
            return {k:data[k] for k in data.files}
def candidate(data,j):
    l,r=data["offset"][j:j+2]
    times=data["t"][l:r].astype(np.int32)
    center=data["center"][l:r];payload=data["z"][l:r]
    stats=np.empty((len(times),6))
    lib(len(times),times,payload-center,stats)
    assert np.isfinite(stats).all() and np.all(stats[:,3]+1e-10>=stats[:,0])
    return times,center,payload,stats
def cal(start):
    data=packets("cal",start);rows=[]
    for j in range(100):
        _,_,_,s=candidate(data,j)
        rows.append(dict(index=start+j,grid=s[:,0].max(initial=0),continuous=s[:,3].max(initial=0)))
    return rows
def run_cal(args):
    with ProcessPoolExecutor(args.workers,initializer=init,initargs=(args.cache,args.formal)) as pool:
        rows=[r for block in pool.map(cal,range(0,10000,100)) for r in block]
    old=read(RESULTS/"calibration.csv")
    np.testing.assert_allclose([r["grid"] for r in rows],[float(r["peak"]) for r in old],atol=1e-10,rtol=0)
    cuts={k+str(rate):float(sorted(r[k] for r in rows)[rank-1]) for k in ("grid","continuous")
          for rate,rank in ((1,9900),(.1,9990))}
    cuts["grid0.1"]=float(sorted(float(r["peak"]) for r in old)[9989])
    write(HERE/"calibration_peaks.csv",rows)
    (HERE/"thresholds.json").write_text(json.dumps(cuts,indent=2)+"\n")
    print(cuts,flush=True)
def engine():
    r=frozen.replay.Receiver(frozen.plant,frozen.replay.control);r.queries=()
    return r
def widen(r,box,d,level):
    if level and box.box is None:
        n=len(r.H);box.box=(np.arange(n),np.full(n,-.5),np.full(n,.5))
    return box.update(r.H,d,level)
def eval_block(job):
    group,gid,b,start=job;data=packets(group,start);cuts=json.loads((HERE/"thresholds.json").read_text())
    rows=[]
    for j in range(20):
        i=start+j;ts,c,z,scores=candidate(data,j)
        frames,x=frozen.replay.generate(frozen.replay.SEED,gid,i,b,50,frozen.plant)
        np.testing.assert_array_equal(np.asarray(frozen.observations(frames)).reshape(-1,3),np.column_stack((ts,c,z)))
        r=engine();af=frozen.AF(r.A,r.B,[1,0],r.Q,r.R,r.P.copy(),r.Z)
        boxes=[frozen.Interval() for _ in range(3)]
        names=list(METHODS)+(["wide"] if gid==1 else [])
        points=np.zeros((5,2));bias=np.zeros(2);nom_trace=np.empty_like(x)
        gains=np.empty((608,len(names)));acts=np.zeros((608,len(names),2))
        offset=0
        for frame in frames:
            tm,sent,center,payload=frame
            nominal,_,K,F,_=r.step(frame);nom_trace[tm]=nominal
            bias=F@bias+(b*K if sent and tm>=50 else 0.)
            points=points@F.T
            allow=[True]*3
            if sent:
                idx=offset;offset+=1
                for p,(q,h) in enumerate(((0,cuts["grid0.1"]),(0,cuts["grid1"]),(3,cuts["continuous0.1"]),
                                         (3,cuts["continuous1"]),(3,cuts["grid0.1"]))):
                    points[p]=scores[idx,q+1:q+3] if scores[idx,q]>h else 0.
                r.time=tm
                d,levels=pa.decision(r,frozen.search,False)
                for p,e in enumerate(pa.EPS):allow[p]=boxes[p].update(r.H,d,levels[e][0])
                if gid==1:
                    r.bias_cap=.50
                    d,levels=pa.decision(r,frozen.search,False,(.01,))
                    r.bias_cap=.35
                    allow[2]=widen(r,boxes[2],d,levels[.01][0])
            points/=np.maximum(1.,abs(points).sum(axis=1))[:,None]
            acts[tm,[0,4,5,6,7]]=points
            acts[tm,1]=frozen.clipped(nominal-af.step(sent,center,payload,frozen.replay.control(tm)))
            for p,m in enumerate((2,3,8) if gid==1 else (2,3)):
                if allow[p]:acts[tm,m]=boxes[p].action(r.H)[0]
            acts[tm]=nominal-(nominal-acts[tm])
            gains[tm]=((2*bias-acts[tm])*acts[tm]).sum(axis=1)
        assert not af.numerical_failures
        nom_mse=float(np.square((nom_trace-x)[W]).sum(axis=1).mean())
        assert abs(nom_mse-float(expected[group,i,"NOM"]["mse"]))<1e-12
        for p,m in enumerate(names):
            se=np.square(nom_trace-acts[:,p]-x).sum(axis=1);active=acts[:,p].any(axis=1)
            row=dict(group=group,index=i,method=m,nom_mse=nom_mse,mse=se[W].mean())
            for tag,begin,end in (("window",50,562),("full",0,608),("post",50,608)):
                first=np.flatnonzero(active[begin:end]);risk=gains[begin:end,p];f=int(first[0]+begin) if first.size else None
                row.update({tag+"_first":f if f is not None else "",tag+"_single":int(risk.min() < -1e-10),
                    tag+"_cum":int(risk.sum() < -1e-10),tag+"_Bmax":max(0.,-float(risk.min())),
                    tag+"_packets":int(np.sum((ts>=50)&(ts<f))) if f is not None else "",
                    tag+"_packets_from0":int(np.sum(ts<f)) if f is not None else ""})
            if m in ("S001","S01","PC","AF"):
                old=expected[group,i,m]
                assert abs(float(old["mse"])-row["mse"])<1e-11,(group,i,m)
                assert row["window_single"]==int(old["single"]) and row["window_cum"]==int(old["cumulative"])
                assert abs(float(old["peak"])-row["window_Bmax"])<1e-10
                assert int(row["full_first"]!="")==int(old["full"])
                assert (row["window_first"]-50 if row["window_first"]!="" else "")==(int(old["wait"]) if old["wait"] else "")
            rows.append(row)
    return rows
def evaluate(args):
    jobs=[(g,gid,b,i) for g,gid,b,n in CASES for i in range(0,n,20)]
    with ProcessPoolExecutor(args.workers,initializer=init,initargs=(args.cache,args.formal)) as pool:
        with gzip.open(HERE/"trajectories.csv.gz","wt",newline="",encoding="utf8") as f:
            writer=None
            for i,rows in enumerate(pool.map(eval_block,jobs),1):
                if writer is None:writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n");writer.writeheader()
                writer.writerows(rows)
                if i%25==0:print(i,"/250",flush=True)
def timing(args):
    init(args.cache,args.formal)
    rows=[]
    for e in (.001,.01):
        for g,gid,b,n in CASES[1:3]:
            for i in (25,*range(10)):
                frames,x=frozen.replay.generate(frozen.replay.SEED,gid,i,b,50,frozen.plant)
                r=engine();box=frozen.Interval();out=[]
                for frame in frames:
                    tic=time.perf_counter_ns()
                    tm,s,c,z=frame
                    nominal,_,_,_,_=r.step(frame);ok=True
                    if s:
                        r.time=tm;d,levels=pa.decision(r,frozen.search,False,(e,))
                        ok=box.update(r.H,d,levels[e][0])
                    estimate=nominal-box.action(r.H)[0] if ok else nominal
                    ns=time.perf_counter_ns()-tic
                    out.append(estimate)
                    if i!=25:rows.append(dict(group=g,index=i,epsilon=e,t=tm,packet=int(s),ns=ns))
                ref=expected[g,i,"S001" if e==.001 else "S01"]
                assert abs(np.square((np.array(out)-x)[W]).sum(axis=1).mean()-float(ref["mse"]))<1e-12
    write(HERE/"timing_steps.csv",rows)
    print(sys.version,np.__version__,platform.processor())
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["cal","eval","time"])
    p.add_argument("formal",type=Path);p.add_argument("cache",type=Path);p.add_argument("--workers",type=int,default=12)
    a=p.parse_args();a.cache=a.cache.resolve();a.formal=a.formal.resolve()
    assert hashlib.sha256((RESULTS/"observations.zip").read_bytes()).hexdigest()=="618c76ace3e393d04d96f4e5c859aaed52214f702eca61ce86313905beee7a82"
    {"cal":run_cal,"eval":evaluate,"time":timing}[a.mode](a)
