"""Recover pointwise estimates on the published zero-offset histories and check every window MSE."""
import argparse
import csv
import io
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import zipfile

HERE=Path(__file__).resolve().parent
RT0=HERE.parent/"fixed_direction_final/path_a_rt0"
sys.path.insert(0,str(RT0))
import run as exp
from run import np


def block(job):
    group,gid,b,start,threshold,expected=job
    curves=np.zeros((608,4))
    first=None
    with zipfile.ZipFile(RT0/"results/observations.zip") as archive:
        data=np.load(io.BytesIO(archive.read(f"{group}_{start:04d}.npz")))
    for j in range(20):
        frames,x=exp.replay.generate(exp.replay.SEED,gid,start+j,b,50,exp.plant)
        a,e=data["offset"][j:j+2]
        np.testing.assert_array_equal(np.array(exp.observations(frames)),np.column_stack((data["t"][a:e],data["center"][a:e],data["z"][a:e])))
        r=exp.replay.Receiver(exp.plant,exp.replay.control)
        r.queries=()
        af=exp.AF(r.A,r.B,[1,0],r.Q,r.R,r.P.copy(),r.Z)
        box=exp.Interval()
        point=np.zeros(2)
        se=np.zeros_like(curves)
        sample=[]
        for frame in frames:
            t,event,c,z=frame
            nom,_,_,F,_=r.step(frame)
            point=F@point
            allow=True
            if event:
                score,amp,k=exp.grid_max(r)
                point=amp*r.H[k] if score>threshold else np.zeros(2)
                r.time=t
                d,levels=exp.pa.decision(r,exp.search,False,(.01,))
                allow=box.update(r.H,d,levels[.01][0])
            point=exp.clipped(point)
            corr=box.action(r.H)[0] if allow else np.zeros(2)
            ac=exp.clipped(nom-af.step(event,c,z,exp.replay.control(t)))
            errors=np.array([nom,nom-point,nom-ac,nom-corr])-x[t]
            se[t]=(errors**2).sum(axis=1)
            if gid==1 and j+start==0:
                sample.append([t,event,*errors[0],*errors[3],*(nom-(nom-corr))])
        np.testing.assert_allclose(se[exp.W].mean(axis=0),expected[j],rtol=0,atol=1e-13)
        curves+=se
        if sample:
            first=np.array(sample)
    return group,curves,first


def main():
    p=argparse.ArgumentParser()
    p.add_argument("formal",type=Path)
    p.add_argument("cache",type=Path)
    args=p.parse_args()
    results=RT0/"results"
    threshold=json.loads((results/"verification.json").read_text())["threshold"]
    with (results/"runs.csv").open() as f:
        scores={(r["group"],int(r["index"]),r["method"]):float(r["mse"]) for r in csv.DictReader(f)}
    jobs=[]
    totals={}
    for group,gid,b,n in exp.pa.CASES[1:3]:
        totals[group]=np.zeros((608,4))
        for i in range(0,n,20):
            expected=[[scores[group,j,m] for m in ("NOM","PC","AF","S01")] for j in range(i,i+20)]
            jobs.append((group,gid,b,i,threshold,expected))
    with ProcessPoolExecutor(10,initializer=exp.setup,initargs=(args.formal.resolve(),args.cache.resolve())) as pool:
        for g,curves,first in pool.map(block,jobs):
            totals[g]+=curves
            if first is not None:
                trace=np.genfromtxt(results/"example.csv",names=True,delimiter=",")
                np.testing.assert_allclose(first[:,6:8],np.column_stack((trace["a1"],trace["a2"])),rtol=0,atol=1e-14)
                np.savetxt(HERE/"first.csv",np.column_stack((first,trace["delta"],trace["lower"])),delimiter=",",header="t,sent,eM1,eM2,eR1,eR2,a1,a2,delta_risk,lower",comments="",fmt="%.17g")
    for g,arr in totals.items():
        np.savetxt(HERE/(g+".csv"),np.column_stack((np.arange(608),arr/500)),delimiter=",",header="t,NOM,PC,AF,SIBC",comments="",fmt="%.17g")


if __name__=="__main__":
    main()
