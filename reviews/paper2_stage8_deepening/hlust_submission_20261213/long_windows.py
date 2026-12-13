# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5"]
# ///
"""Paired method comparison with exposure counted from the fixed onset."""
import json,csv,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'experiment_2000'))
import run_horizon as sim
METHODS=['NOM','PC','AF','SIBC']
OUT=HERE/'experiment_3000_pilot'

def one(job):
    z,g,i=job
    b=(0,.35,-.35,.25,-.25)[g]
    a=sim.trajectory(z,g,i,50,b,steps=3050,mode=1)
    c=np.zeros((3050,5))
    cut=json.loads((sim.DATA/'thresholds.json').read_text())[str(z)]
    sim.engine().point_filter(z,3050,a,*cut,c)
    err=a[50:,3:5]
    sq=np.column_stack([np.square(err-act).sum(axis=1) for act in (0,c[50:,1:3],a[50:,14:16],a[50:,9:11])])
    rows=[]
    for n in [512,1000,1950,2000,3000]:
        for name,v in zip(METHODS,sq[:n].mean(axis=0)):
            rows.append(dict(Z=z,group=g,index=i,post_steps=n,method=name,mse=v))
    return z,rows,sq

if __name__=='__main__':
    jobs=[(z,g,i) for z in (2,4) for g in range(1,5) for i in range(25)]
    curves={2:np.zeros((3000,4)),4:np.zeros((3000,4))}
    rows=[]
    with ProcessPoolExecutor(12) as pool:
        for z,items,sq in pool.map(one,jobs):
            rows.extend(items)
            curves[z]+=sq
    with (OUT/'post_onset_paired.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    result=[]
    for z in (2,4):
        curves[z]/=100
        np.savetxt(OUT/f'post_mean_Z{z}.csv',np.c_[np.arange(1,3001),curves[z]],delimiter=',',header='post_step,'+','.join(METHODS),comments='')
        large=np.genfromtxt(sim.DATA/f'mean_Z{z}.csv',delimiter=',',names=True)
        for n in [512,1000,1950]:
            result.append(dict(Z=z,post_steps=n,n=8000,**{m:float(np.mean(large[m][50:50+n])) for m in METHODS}))
        for n in [512,1000,1950,2000,3000]:
            vals=curves[z][:n].mean(axis=0)
            individual=np.array([[r['mse'] for r in rows if r['Z']==z and r['post_steps']==n and r['method']==m] for m in METHODS])
            assert np.allclose(vals,individual.mean(axis=1),rtol=1e-12)
            entry=dict(Z=z,post_steps=n,n=100,**dict(zip(METHODS,vals)))
            for j,m in [(1,'PC'),(2,'AF')]:
                diff=(individual[3]-individual[j]).reshape(4,25)
                rng=np.random.default_rng(2809)
                sample=rng.integers(0,25,(5000,4,25))
                bootstrap=diff[np.arange(4)[None,:,None],sample].mean(axis=(1,2))
                entry['difference_vs_'+m]=[float(diff.mean()),*map(float,np.quantile(bootstrap,[.025,.975]))]
            result.append(entry)
    (OUT/'post_window_results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=1))
