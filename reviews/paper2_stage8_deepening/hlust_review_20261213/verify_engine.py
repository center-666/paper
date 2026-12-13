# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5"]
# ///
"""Cross-check the new reference process and interval actions against direct array formulas."""
import ctypes,json
import numpy as np
from run_experiments import engine,trajectory,HERE,DATA

def verify(z,index,bias):
    x=trajectory(z,1,index,50,bias)
    refs=np.linspace(-.35,.35,41)
    refs[::4]=np.arange(-5,6)*.07
    weights=refs**2;weights[[0,-1]]*=.5;weights/=weights.sum()
    grid=refs[np.r_[np.arange(0,20,4),np.arange(24,41,4)]]
    response=np.empty((0,2));linear=np.empty(0);curv=np.empty(0);marks=[];dens=[]
    terms=np.empty((0,41));kept=None;direction=None
    P=np.eye(2)*.25;A=np.array([[.94,.08],[.03,.91]])
    maximum=engine().maximum_level
    ptr=np.ctypeslib.ndpointer(np.float64,ndim=1,flags="C_CONTIGUOUS")
    maximum.argtypes=[ctypes.c_int,*([ptr]*5),*[ctypes.c_double]*3,ctypes.c_int,ctypes.c_double]
    maximum.restype=ctypes.c_int
    max_error=0.;bound_error=0.
    for t,row in enumerate(x):
        sent=bool(row[0]);mark=row[1];variance=P[0,0]+.02+(0 if sent else 1/z)
        k=P[:,0]/variance;F=(np.eye(2)-np.outer(k,[1,0]))@A
        P=A@(P-np.outer(k,P[0]))@A.T+np.eye(2)*.0025
        if sent:
            response=np.vstack([response,np.zeros(2)])
            linear=np.r_[linear,0.];curv=np.r_[curv,0.]
            marks.append(mark);dens.append(np.log(-np.expm1(-.5*z*mark**2)))
            terms=np.vstack([terms,np.zeros(41)])
        eta=(response@A.T)[:,0]
        if sent:
            linear+=mark*(1-eta)/variance
            curv+=(1-eta)**2/variance
            with np.errstate(divide="ignore"):
                terms+=np.log(-np.expm1(-.5*z*(mark-refs)**2))-dens[-1]
        else:curv+=eta**2/variance
        response=response@F.T+(k if sent else 0)
        hold=False
        if sent:
            n=len(marks)
            scores=linear[:,None]*refs-.5*curv[:,None]*refs**2+terms
            log_terms=np.log(4/((np.arange(n)+4)*(np.arange(n)+5)))[:,None]+scores
            with np.errstate(divide="ignore"): log_terms+=np.log(weights)
            log_ref=np.logaddexp(np.log(4/(n+4)),np.logaddexp.reduce(log_terms.ravel()))
            h=log_ref+np.log(.01)
            selected=scores[:,np.r_[np.arange(0,20,4),np.arange(24,41,4)]]
            j,i=np.unravel_index(selected.argmax(),selected.shape)
            if h>1e-9 and selected[j,i]>h+1e-9:
                d=grid[i]*response[j];d/=np.linalg.norm(d)
                q=response@d;mask=selected>h+1e-9
                upper=(q[:,None]*grid)[mask].min();unit=.00025*abs(d).sum()
                level=maximum(n,np.array(marks),linear,curv,np.array(dens),q,.35,z,unit,
                    max(0,int(np.floor(upper/unit))+1),h-1e-9)
                if level:
                    intervals=[(j,-.35,.35) for j in range(n)] if kept is None else kept
                    kept_new=[]
                    for j,lo,hi in intervals:
                        if q[j]>0:lo=max(lo,level*unit/q[j])
                        elif q[j]<0:hi=min(hi,level*unit/q[j])
                        else:continue
                        if lo<=hi:kept_new.append((j,lo,hi))
                    if kept_new:kept=kept_new;direction=d
                    else:hold=True
        action=np.zeros(2)
        if kept and not hold:
            s=min(min(lo*(direction@response[j]),hi*(direction@response[j])) for j,lo,hi in kept)
            if s>0: action=direction*min(s,1/abs(direction).sum())
        max_error=max(max_error,float(abs(action-row[9:11]).max()))
        assert max_error<2e-12,(z,index,t,max_error)
        gain=(2*row[5:7]-action)@action
        if action.any():bound_error=max(bound_error,float(action@action-gain))
    return dict(Z=z,index=index,max_action_error=max_error,max_lower_bound_violation=bound_error)

if __name__=="__main__":
    result=[verify(z,i,.35) for z in [2,4] for i in [0,1,7]]
    (DATA/"engine_checks.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
