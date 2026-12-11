"""Attribute the paired sample MSE difference arithmetically to action overlap."""
from experiment import *
from concurrent.futures import ProcessPoolExecutor

def block(job):
    g,i0=job
    lock=json.loads((HERE/"LOCK.json").read_text())
    methods={n:v for n,v in specs().items() if n.startswith(("SIBC","PC-E","PC-MC"))}
    names=list(methods)
    out=[]
    for i in range(i0,i0+20):
        frames,x=generate(CONFIG["confirm_seed"],g,i)
        estimates=Online(methods,lock["cuts"])
        loss=[]; active=[]
        for f,state in zip(frames,x,strict=True):
            m,_,_,a=estimates.step(f)
            if 50<=f[0]<=561:
                loss.append(np.square(m-a-state).sum(axis=1))
                active.append(a.any(axis=1))
        se=np.array(loss)
        on=np.array(active)
        for eps in CONFIG["risk"]:
            j=names.index(f"SIBC-{eps}")
            for pc in ("PC-E","PC-MC"):
                k=names.index(f"{pc}-{eps}")
                code=on[:,k].astype(int)+2*on[:,j]
                # Contributions use the complete window as denominator, including inactive runs.
                gain=(se[:,j]-se[:,k])/512
                row=dict(group=CONFIG["groups"][g],index=i,risk=eps,pc=pc)
                for ix,key in enumerate(("neither","point_only","sibc_only","both")):
                    mask=code==ix
                    row[key+"_steps"]=int(mask.sum())
                    row[key+"_contribution"]=gain[mask].sum()
                out.append(row)
    return out

if __name__=="__main__":
    jobs=[(g,i) for g,n in enumerate(CONFIG["confirm_n"]) for i in range(0,n,20)]
    with ProcessPoolExecutor(12,initializer=setup) as pool:
        records=[v for chunk in pool.map(block,jobs) for v in chunk]
    write(HERE/"OVERLAP_PER_TRIAL.csv",records)
    aggregated=[]
    for g in CONFIG["groups"]:
        for eps in CONFIG["risk"]:
            for pc in ("PC-E","PC-MC"):
                a=[r for r in records if (r["group"],r["risk"],r["pc"])==(g,eps,pc)]
                row=dict(group=g,risk=eps,pc=pc,N=len(a))
                for key in ("neither","point_only","sibc_only","both"):
                    row[key+"_percent"]=100*np.mean([r[key+"_steps"] for r in a])/512
                    row[key+"_contribution"]=np.mean([r[key+"_contribution"] for r in a])
                aggregated.append(row)
    write(HERE/"OVERLAP.csv",aggregated)
