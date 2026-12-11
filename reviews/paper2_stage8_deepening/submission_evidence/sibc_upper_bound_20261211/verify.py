"""Check the grouped matched reference against 608 separate candidate starts."""
import ctypes, json, sys
from pathlib import Path
import numpy as np
from scipy.special import logsumexp
from run import generate,control,PLANT,MATRIX,INPUT,filter_history
import run
def main(cache):
    run.init(cache)
    counts=0;maximum_error=0.
    for gid,bias in ((0,0.),(1,.35),(2,-.35)):
        frames,x=generate(202612103202,gid,0,bias,50)
        nom,delta,coeff,obs,ns=filter_history(frames,bias)
        actions=np.zeros((608,2));gate=np.zeros(608)
        run.path(1,.01,obs,coeff,actions,np.zeros(608),gate,np.zeros(608),50,bias)
        amps=.35*np.array([-1,-.75,-.5,-.25,.25,.5,.75,1])
        prior=np.zeros((608,8,2));ll=np.zeros((608,8));start=np.arange(608)[:,None]
        for t,s,c,z in frames:
            inv=coeff[t,1];gain=coeff[t,2:4]
            y=z-amps*(start<=t) if s else c
            residual=y-prior[:,:,0]
            ll+=(coeff[t,0]**2-residual**2)*.5*inv
            if s:ll+=np.log(-np.expm1(-(y-c)**2))-np.log(-np.expm1(-(z-c)**2))
            prior=(prior+residual[:,:,None]*gain)@MATRIX.T+INPUT@control(t)
            direct=np.logaddexp(np.log(.5),np.log(.5/608/8)+logsumexp(ll))
            maximum_error=max(maximum_error,abs(direct+np.log(.01)-gate[t]));counts+=1
        assert maximum_error<1e-10
    lib=ctypes.CDLL(str(cache.resolve()/("receiver.dll" if sys.platform=="win32" else "receiver.so")))
    ar=np.ctypeslib.ndpointer(np.float64,flags="C_CONTIGUOUS")
    lib.project.argtypes=[ctypes.c_int,ar,ar,ar,ar]
    for vertices,answer in (([[-1,-1],[2,-1],[0,2]],[0,0]),([[1,1],[1,-1]],[1,0]),
                            ([[0,0]],[0,0]),([[2,2],[3,3]],[.5,.5]),([[-1,0],[1,0]],[0,0])):
        H=np.array(vertices,float);u=np.ones(len(H));out=np.zeros(2)
        lib.project(len(H),H,u,u,out);np.testing.assert_allclose(out,answer,rtol=0,atol=1e-13)
    lib.tighten.argtypes=[ctypes.c_int,ar,ar,ar,ar,ctypes.c_double,ctypes.c_double,ar,ar,ctypes.c_int]
    tested=0
    from method import Fast, log_trigger
    for gid,bias in ((1,.35),(2,-.35)):
        frames,_=generate(202612103202,gid,0,bias,50)
        receiver=Fast(model=PLANT,control=control);receiver.queries=()
        grid=np.linspace(-.35,.35,4001)
        for frame in frames:
            receiver.step(frame)
            if frame[0] not in (127,255,383,511,607): continue
            n=len(receiver.H)
            for cut in (0.2,3.,8.):
                lo=np.full(n,-.35);hi=np.full(n,.35)
                lib.tighten(n,receiver.marks,receiver.linear,receiver.curvature,receiver.log_den,receiver.Z,cut,lo,hi,n)
                for k in range(n):
                    ll=receiver.linear[k]*grid-.5*receiver.curvature[k]*grid**2
                    for z,den in zip(receiver.marks[k:],receiver.log_den[k:]):
                        ll+=log_trigger(z-grid,receiver.Z)-den
                    feasible=grid[ll>=cut]
                    if feasible.size:
                        assert lo[k]<=feasible.min()+1e-13 and hi[k]>=feasible.max()-1e-13
                    tested+=1
    print(json.dumps(dict(reference_frames=counts,max_log_reference_error=maximum_error,geometry_cases=5,grid_interval_checks=tested)))
if __name__=="__main__":main(Path(sys.argv[1]))
