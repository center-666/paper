# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5"]
# ///
from pathlib import Path
from ctypes import CDLL,c_double,c_int
import json
import numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE=Path(__file__).resolve().parent
def check(job):
    z,i=job
    lib=CDLL(str(HERE/'audit_receiver.dll'))
    arr=np.ctypeslib.ndpointer(np.float64,flags="C_CONTIGUOUS")
    lib.audit_archived.argtypes=[c_double,c_int,arr,arr]
    out=np.zeros(5)
    with np.load(HERE/'experiment_2000/results'/f'example_Z{z}_{i:05d}.npz') as source:
        trace=source['trace']
    lib.audit_archived(z,len(trace),trace,out)
    return [z,i,*out.tolist()]
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        res=list(pool.map(check,[(z,i) for z in (2,4) for i in range(50)]))
    counts=np.array(res)[:,2:]
    summary=dict(sample_size=100,steps=200000,accepted=int(counts[:,0].sum()),candidates=int(counts[:,1].sum()),segments=int(counts[:,2].sum()),missed_or_unresolved=int(counts[:,3].sum()),action_difference=float(counts[:,4].max()))
    (HERE/'data/continuous_check_100.json').write_text(json.dumps(dict(**summary,results=res),indent=2))
    print(summary)
    assert summary['action_difference']<1e-12 and not summary['missed_or_unresolved']
