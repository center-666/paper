# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5"]
# ///
"""Compare all three horizons on the same balanced panel without altering evaluation inputs."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json
import sys
import csv
import gzip
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/"experiment_2000"))
import run_horizon as sim

def one(job):
    z, group, index = job
    bias = [0,.35,-.35,.25,-.25][group]
    path = sim.trajectory(z,group,index,50,bias,steps=3000,mode=2)
    err = path[:,3:5]
    act = path[:,9:11]
    real = np.square(err-act).sum(axis=1)
    nom = np.square(err).sum(axis=1)
    gain = ((2*path[:,5:7]-act)*act).sum(axis=1)
    rows=[]
    for horizon in (1000,2000,3000):
        rows.append(dict(Z=z,group=group,index=index,horizon=horizon,
            window_nominal=nom[50:562].mean(),window_sibc=real[50:562].mean(),
            attack_nominal=nom[50:horizon].mean(),attack_sibc=real[50:horizon].mean(),
            full_single=int(gain[:horizon].min() < -1e-10)))
    return rows

if __name__=="__main__":
    target=HERE/"experiment_3000_pilot"
    target.mkdir(exist_ok=True)
    jobs=[(z,g,i) for z in (2,4) for g in range(1,5) for i in range(25)]
    with ProcessPoolExecutor(6) as pool:
        rows=[r for block in pool.map(one,jobs) for r in block]
    with (target/"paired_horizons.csv").open("w",encoding="utf8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    groups={}; result=[]
    with gzip.open(HERE.parent/"hlust_final_20261213/data/per_trial.csv.gz","rt") as stream:
        for r in csv.DictReader(stream):
            if r['method']=='SIBC' and r['group'] in ('fixed1','fixed2','fixed3','fixed4') and int(r['index'])<25:
                groups[int(r['Z']),int(r['group'][-1]),int(r['index'])]=r
    for r in rows:
        old=groups[r['Z'],r['group'],r['index']]
        assert abs(float(old['mse'])-r['window_sibc'])<1e-12
    for z in (2,4):
        for h in (1000,2000,3000):
            sel=[r for r in rows if r['Z']==z and r['horizon']==h]
            out=dict(Z=z,horizon=h,n=len(sel),full_single=sum(r['full_single'] for r in sel))
            for key in ('window','attack'):
                a=np.mean([r[key+'_sibc'] for r in sel])
                b=np.mean([r[key+'_nominal'] for r in sel])
                out[key+'_mse']=a
                out[key+'_reduction']=100*(1-a/b)
            result.append(out)
    (target/'pilot_results.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(result)
