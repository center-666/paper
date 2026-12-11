"""Independently maximize each smooth piece using the frozen Python derivative/Brent method."""
import sys,json
from pathlib import Path
from scipy.optimize import brentq
import audit
from audit import np,frozen,CASES,packets,candidate,engine,HERE
from scipy import __version__ as scipy_version

def reference(r):
    best=0.
    for k in range(len(r.H)):
        marks=r.marks[k:];den=r.log_den[k:].sum();a=r.linear[k];h=r.curvature[k]
        def val(b):
            return a*b-.5*h*b*b+frozen.log_trigger(marks-b,r.Z).sum()-den
        def slope(b):
            x=marks-b
            return a-h*b-(r.Z*x/np.expm1(.5*r.Z*x*x)).sum()
        cuts=np.unique(np.r_[-.35,marks[abs(marks)<.35],.35])
        for l,u in zip(cuts[:-1],cuts[1:]):
            dl=np.inf if l in marks else slope(l);dr=-np.inf if u in marks else slope(u)
            if dl<=0:arg=l
            elif dr>=0:arg=u
            else:arg=brentq(lambda b: dl if b==l else dr if b==u else slope(b),l,u,xtol=1e-14)
            best=max(best,val(arg))
    return best
def main():
    formal,cache=map(lambda v:Path(v).resolve(),sys.argv[1:3]);audit.init(cache,formal)
    errors=[]
    for g,gid,b,n in CASES:
        data=packets(g,0);times,c,z,stats=candidate(data,0)
        frames,_=frozen.replay.generate(frozen.replay.SEED,gid,0,b,50,frozen.plant)
        r=engine();j=0
        for f in frames:
            r.step(f)
            if f[1]:
                errors.append(abs(reference(r)-stats[j,3]));j+=1
    assert max(errors)<1e-9
    out=dict(reference_packets=len(errors),max_abs_continuous_log_GLR_error=max(errors),scipy=scipy_version)
    (HERE/"continuous_check.json").write_text(json.dumps(out,indent=2)+"\n");print(out)
if __name__=="__main__":main()
