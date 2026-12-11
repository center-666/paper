"""Run replay before development, freeze gates, then execute registered trial blocks."""
from experiment import *
from concurrent.futures import ProcessPoolExecutor
import argparse
from time import perf_counter
from scipy.integrate import quad
from math import exp,sqrt,pi

def load_cuts():
    registered=json.loads((EVIDENCE/"stage9_audit/thresholds.json").read_text())
    return {"grid0.1":registered["grid0.1"],".001":registered["continuous0.1"],".01":registered["continuous1"],
            "0.001":registered["continuous0.1"],"0.01":registered["continuous1"]}

def replay_check():
    audit.init(CACHE,FORMAL)
    setup()
    gold=audit.expected
    historical=[]
    for gid,group in enumerate(CONFIG["groups"]):
        data=audit.packets(group,0)
        ts,center,payload,scores=audit.candidate(data,0)
        frames,x=generate(CONFIG["dev_seed"],gid,0)
        np.testing.assert_array_equal(frozen.observations(frames),np.column_stack((ts,center,payload)))
        metrics,peaks=evaluate(frames,x,CONFIG["bias"][gid],specs(historical=True),load_cuts(),True)
        np.testing.assert_allclose(peaks,scores[:,3:],atol=2e-9,rtol=0)
        for row in metrics:
            name={"PC-grid-old":"PC","AF-original":"AF","SIBC-0.001":"S001","SIBC-0.01":"S01","NOM":"NOM"}.get(row["method"])
            if name:
                expected=gold[group,0,name]
                assert abs(row["w_mse"]-float(expected["mse"]))<1e-12
                assert row["w_single"]==int(expected["single"]) and row["w_cumulative"]==int(expected["cumulative"])
                historical.append(dict(group=group,index=0,method=name,stored=expected["mse"],replayed=row["w_mse"],peak_max_error=np.max(abs(peaks-scores[:,3:]))))
    write(HERE/"HISTORICAL_REPLAY.csv",historical)
    # Mixed-kernel normalization including send factor at the pre-attack clean measurement.
    for shift,b in ((0.,0.),(.09,.35),(-.12,-.25)):
        S=.27
        silent=exp(-shift**2/(2*(S+.5)))/sqrt(1+2*S)
        def send(z):
            return exp(-(z-b-shift)**2/(2*S))/sqrt(2*pi*S)*(-math.expm1(-(z-b)**2))
        assert abs(quad(send,-np.inf,np.inf)[0]+silent-1)<1e-11
    print("Five frozen histories matched",flush=True)

def development(job):
    gid,start=job
    group=CONFIG["groups"][gid]
    archive=audit.packets(group,start)
    methods={"NOM":("NOM",0),**{str(v):("AF",v) for v in CONFIG["qb"]}}
    output=[]
    for j in range(20):
        frames,x=generate(CONFIG["dev_seed"],gid,start+j)
        lo,hi=archive["offset"][j:j+2]
        np.testing.assert_array_equal(frozen.observations(frames),np.column_stack([archive[k][lo:hi] for k in ("t","center","z")]))
        metrics,_=evaluate(frames,x,CONFIG["bias"][gid],methods,{})
        output+= [dict(group=group,index=start+j,method=row["method"],mse=row["w_mse"]) for row in metrics]
    return output

def calibration_init():
    audit.init(CACHE,FORMAL)

def prepare(workers):
    replay_check()
    tic=perf_counter()
    with ProcessPoolExecutor(workers,initializer=calibration_init) as pool:
        peaks=[row for block in pool.map(audit.cal,range(0,10000,100)) for row in block]
    old=rows(EVIDENCE/"stage9_audit/calibration_peaks.csv")
    assert all(int(a["index"])==b["index"] for a,b in zip(old,peaks,strict=True))
    for field in ("grid","continuous"):
        np.testing.assert_allclose([float(x[field]) for x in old],[x[field] for x in peaks],atol=1e-11,rtol=0)
    cuts=load_cuts()
    for v,rank in zip(CONFIG["risk"],CONFIG["threshold_ranks"]):
        cuts[str(v)]=sorted(x["continuous"] for x in peaks)[rank-1]
    write(HERE/"CALIBRATION.csv",peaks)
    cal_sec=perf_counter()-tic
    tic=perf_counter()
    jobs=[(g,i) for g,n in enumerate(CONFIG["dev_n"]) for i in range(0,n,20)]
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        dev=[row for block in pool.map(development,jobs) for row in block]
    write(HERE/"DEVELOPMENT.csv",dev)
    scores=[]
    for v in CONFIG["qb"]:
        ratios={}
        for g in CONFIG["groups"]:
            def mean(m): return np.mean([a["mse"] for a in dev if a["group"]==g and a["method"]==m])
            ratios[g]=mean(str(v))/mean("NOM")
        scores.append(dict(q_b=v,**ratios,score=np.mean(list(ratios.values()))))
    write(HERE/"AF_SELECTION.csv",scores)
    best=min(scores,key=lambda x:(x["score"],x["q_b"]))["q_b"]
    lock=dict(tuned=best,cuts=cuts,calibration_replay_seconds=cal_sec,development_seconds=perf_counter()-tic,
              calibration_source="archived public packets; no new physical generation",workers=workers,
              code_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [HERE/"experiment.py",HERE/"prefix.cpp",HERE/"CONFIGS.json",HERE/"PROTOCOL.md"]})
    (HERE/"LOCK.json").write_text(json.dumps(lock,indent=2)+"\n")
    print(lock,flush=True)

def confirm(job):
    gid,start=job
    lock=json.loads((HERE/"LOCK.json").read_text())
    ident=hashlib.sha256((HERE/"LOCK.json").read_bytes()).hexdigest()
    out=HERE/"parts"/f"{ident[:10]}_{gid}_{start:04d}.csv"
    if out.exists(): return
    methods=specs(lock["tuned"])
    output=[]
    for i in range(start,start+20):
        frames,x=generate(CONFIG["confirm_seed"],gid,i)
        ident_frame=frame_hash(frames,x)
        metrics,_=evaluate(frames,x,CONFIG["bias"][gid],methods,lock["cuts"])
        for row in metrics:
            output.append(dict(group=CONFIG["groups"][gid],index=i,frame_sha256=ident_frame,**row))
    write(out,output)

def run_confirmation(workers):
    lock=json.loads((HERE/"LOCK.json").read_text())
    for name,digest in lock["code_sha256"].items(): assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==digest
    jobs=[(g,i) for g,n in enumerate(CONFIG["confirm_n"]) for i in range(0,n,20)]
    (HERE/"parts").mkdir(exist_ok=True)
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        for i,_ in enumerate(pool.map(confirm,jobs),1):
            if i%25==0: print(i,"/250 blocks",flush=True)
    ident=hashlib.sha256((HERE/"LOCK.json").read_bytes()).hexdigest()
    records=[r for g,i in jobs for r in rows(HERE/"parts"/f"{ident[:10]}_{g}_{i:04d}.csv")]
    assert len(records)==5000*len(specs(lock["tuned"]))
    write(HERE/"PER_TRIAL.csv",records)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["prepare","confirm"])
    p.add_argument("--workers",type=int,default=12)
    args=p.parse_args()
    if args.mode=="prepare": prepare(args.workers)
    else: run_confirmation(args.workers)
