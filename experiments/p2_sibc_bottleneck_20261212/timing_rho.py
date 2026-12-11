"""One-process one-core exclusive paired timing for the added MLE step rule."""
from run_diagnostics import *
import os
import ctypes,time
def pin_cpu():
    if os.name=="nt":
        kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        kernel.GetCurrentProcess.restype=ctypes.c_void_p
        h=ctypes.c_void_p(kernel.GetCurrentProcess())
        a=ctypes.c_size_t();s=ctypes.c_size_t()
        if not kernel.GetProcessAffinityMask(h,ctypes.byref(a),ctypes.byref(s)):raise ctypes.WinError()
        mask=a.value & -a.value
        if not kernel.SetProcessAffinityMask(h,ctypes.c_size_t(mask)):raise ctypes.WinError()
        return mask.bit_length()-1
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});return cpu


def decision_with_mle(receiver,search,verify,risks=(.001,.01)):
    from method import GUARD, log_trigger
    no_search={eps:(0,False) for eps in risks}
    log_ref=np.logaddexp(-math.log(receiver.time+2),np.logaddexp.reduce(receiver.log_mass)-math.log(len(receiver.reference)))
    receiver.latest_mle_updated=False
    if log_ref+math.log(max(risks))<=GUARD or not len(receiver.H):return None,no_search
    amplitudes=receiver.grid[:,None]
    increments=log_trigger(receiver.marks-amplitudes,receiver.Z)-receiver.log_den
    scores=receiver.linear*amplitudes-.5*receiver.curvature*amplitudes**2+np.cumsum(increments[:,::-1],axis=1)[:,::-1]
    j,k=np.unravel_index(scores.argmax(),scores.shape)
    point=receiver.grid[j]*receiver.H[k]
    scale=abs(point).max()
    if scores[j,k]<=0 or scale<1e-14:return None,no_search
    d=np.round(point/scale,6);receiver.latest_mle_vector=point.copy();receiver.latest_mle_updated=True
    q=receiver.H@d;unit=.00025*abs(d).sum();bounds={}
    for eps in risks:
        h=log_ref+math.log(eps)
        if h<=GUARD:bounds[eps]=(0,False);continue
        witnesses=scores>h+GUARD;level=0
        if witnesses.any():
            upper=(amplitudes*q)[witnesses].min();top=max(0,math.floor(upper/unit)+1)
            level=search(len(q),receiver.marks,receiver.linear,receiver.curvature,receiver.log_den,q,receiver.bias_cap,receiver.Z,unit,top,h-GUARD)
        bounds[eps]=(level,True)
    return d,bounds

def run():
    cpu=pin_cpu();fair.setup()
    d,level=fair.pa.decision, fair.pa.load_search(fair.BASE/"cache")
    fair.pa.decision=lambda *args,**kwargs:decision_with_mle(*args,**kwargs)
    timings=[]
    groups=range(5)
    for risk in NEW["risks"]:
        for rho in (1.,.5,.25):
            for g in groups:
                vals=[];packets=[];runs=[]
                for i in range(5,15):
                    frames,truth=fair.generate(NEW["selection_seed"],g,i,2.,BIAS[g])
                    method={"SIBC":("SIBC",risk)}
                    online=fair.previous.Online(method,LOCK["cuts"])
                    actions=[];per=[]
                    mle=np.zeros(2)
                    for frame in frames:
                        t,s,c,z=frame
                        tic=time.perf_counter_ns()
                        m,K,F,out=online.step(frame)
                        mle=F@mle
                        if s and getattr(online.r,"latest_mle_updated",False):mle=online.r.latest_mle_vector.copy()
                        box=online.boxes["SIBC"]
                        base=out[0]
                        if box.box is not None and box.d is not None:
                            ids,lo,hi=box.box;q=online.r.H[ids]@box.d
                            support=float(np.min(np.minimum(lo*q,hi*q)))
                            if support>0 and (not s or base.any()):
                                D=float(box.d@box.d);cap=1./float(np.abs(box.d).sum())
                                old=min(support/D,cap);upper=min((2-rho)*support/D,cap)
                                lam=old if rho==1 else float(np.clip(float(box.d@mle)/D,old,upper))
                                candidate=box.d*lam
                                action=base.copy() if rho==1 else m-(m-candidate)
                                if action.any():
                                    endpoint=np.concatenate((lo[:,None]*online.r.H[ids],
                                                             hi[:,None]*online.r.H[ids]),axis=0)
                                    gain=2*endpoint@action-float(action@action)
                                    if rho<1 and (not np.isfinite(gain).all() or gain.min()<=NEW["numeric_margin"]):
                                        action=base.copy()
                            else:action=base.copy() if rho==1 else np.zeros(2)
                        else:action=np.zeros(2)
                        per.append((time.perf_counter_ns()-tic)*1e-6)
                        actions.append(action)
                    if i>=7:
                        vals.extend(per);packets.extend([bool(f[1]) for f in frames]);runs.append(sum(per))
                a=np.asarray(vals);sent=np.asarray(packets)
                timings.append(dict(risk=risk,rho=rho,group=GROUPS[g],cpu_id=cpu,
                    silent_n=int((~sent).sum()),silent_mean_ms=float(a[~sent].mean()),
                    silent_p95_ms=float(np.quantile(a[~sent],.95)),silent_max_ms=float(a[~sent].max()),
                    packet_n=int(sent.sum()),packet_mean_ms=float(a[sent].mean()),
                    packet_p95_ms=float(np.quantile(a[sent],.95)),packet_max_ms=float(a[sent].max()),
                    run_n=len(runs),run_samples_ms=json.dumps(runs),run_mean_ms=float(np.mean(runs)),run_p95_ms=float(np.quantile(runs,.95)),run_max_ms=float(max(runs))))
    fair.write(THIS/"RHO_TIMING.csv",timings)
if __name__=="__main__":run()
