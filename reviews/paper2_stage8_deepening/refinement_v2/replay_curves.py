"""Recover only the two large-bias MSE curves; every ID, frame hash and window MSE must match."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import json

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[2]/"experiments/p2_fair_comparison_20261211"
sys.path.insert(0,str(BASE))
import experiment as ex
import numpy as np

METHODS=("NOM","PC-MC-0.01","AF-original","SIBC-0.01")

def setup(cache):
    ex.CACHE=cache
    ex.setup()

def block(job):
    gid, start, gold, cuts=job
    total=np.zeros((608,4))
    for i,rows in enumerate(gold,start):
        frames,x=ex.generate(ex.CONFIG["confirm_seed"],gid,i)
        assert ex.frame_hash(frames,x)==rows[0]["frame_sha256"]
        receiver=ex.Online({m:ex.specs()[m] for m in METHODS},cuts)
        se=np.empty_like(total)
        for t,frame in enumerate(frames):
            nom,_,_,actions=receiver.step(frame)
            se[t]=np.square(nom-actions-x[t]).sum(axis=1)
        for col,r in enumerate(rows):
            assert r["method"]==METHODS[col] and int(r["index"])==i
            assert r["frame_sha256"]==rows[0]["frame_sha256"]
            np.testing.assert_allclose([se[:,col].mean(),se[50:562,col].mean()],
                                       [float(r["f_mse"]),float(r["w_mse"])],rtol=0,atol=1e-12)
        total+=se
    return gid,total

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",type=Path,default=BASE/"cache")
    parser.add_argument("--workers",type=int,default=4)
    args=parser.parse_args()
    rows={(r["group"],int(r["index"]),r["method"]):r for r in ex.rows(BASE/"PER_TRIAL.csv")}
    cuts=json.loads((BASE/"LOCK.json").read_text())["cuts"]
    jobs=[(gid,i,[[rows[ex.CONFIG["groups"][gid],j,m] for m in METHODS] for j in range(i,i+20)],cuts)
          for gid in (1,2) for i in range(0,500,20)]
    sums={gid:np.zeros((608,4)) for gid in (1,2)}
    with ProcessPoolExecutor(args.workers,initializer=setup,initargs=(args.cache.resolve(),)) as pool:
        for gid,v in pool.map(block,jobs):sums[gid]+=v
    out=[dict(group=ex.CONFIG["groups"][gid],t=t,**dict(zip(METHODS,values/500)))
         for gid,aggregate in sums.items() for t,values in enumerate(aggregate)]
    ex.write(HERE/"FIG3_MSE.csv",out)
    print("Verified 1000 existing frame identities, two horizons and four outputs for each ID.")
