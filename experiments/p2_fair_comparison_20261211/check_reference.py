"""Independent scalar reference-model recursion on five archived observation sequences."""
from experiment import *
from scipy.special import logsumexp

def main():
    audit.init(CACHE,FORMAL)
    setup()
    cuts=json.loads((HERE/"LOCK.json").read_text())["cuts"]
    results=[]
    for gid,group in enumerate(CONFIG["groups"]):
        frames,_=generate(CONFIG["dev_seed"],gid,0)
        times,centers,payload,_=audit.candidate(audit.packets(group,0),0)
        np.testing.assert_array_equal(np.column_stack([times,centers,payload]),frozen.observations(frames))
        engine=Online(specs(),cuts)
        ref=engine.r.reference
        priors=np.zeros((len(ref),2))
        logmass=np.full(len(ref),-np.inf)
        log_product=last_log_e=error=product_error=0.
        for frame in frames:
            t,s,c,z=frame
            prior=engine.r.prior.copy()
            S=engine.r.P[0,0]+engine.r.R
            shift=priors[:,0]-prior[0]
            if s:
                shift=shift+ref
                obs=z-ref
                residual=z-prior[0]
                num=np.log(-np.expm1(-engine.r.Z*(z-c-ref)**2/2))
                den=np.log(-np.expm1(-engine.r.Z*(z-c)**2/2))
                ratio=(residual*shift-.5*shift**2)/S+num-den
            else:
                obs=np.full(len(ref),c)
                ratio=((c-prior[0])*shift-.5*shift**2)/(S+1/engine.r.Z)
            # Conditional mixture q_t / p0_t uses only pre-observation mixture weights.
            newmass=np.logaddexp(logmass,-math.log((t+1)*(t+2)))+ratio
            log_now=np.logaddexp(-math.log(t+2),logsumexp(newmass)-math.log(len(ref)))
            log_product+=log_now-last_log_e
            m,K,_,a=engine.step(frame)
            reference_log=np.logaddexp(-math.log(t+2),logsumexp(engine.r.log_mass)-math.log(len(ref)))
            error=max(error,abs(log_now-reference_log))
            product_error=max(product_error,abs(log_product-reference_log))
            posterior=priors+(obs-priors[:,0])[:,None]*K
            priors=posterior@engine.r.A.T+engine.r.B@frozen.replay.control(t)
            logmass=newmass
            last_log_e=log_now
        assert max(error,product_error)<1e-10
        # A direction alone cannot generate an action from an empty or nonpositive projection.
        box=frozen.Interval()
        H=np.array([[1.,0.]])
        assert not box.action(H)[0].any()
        assert box.update(H,np.array([1.,0.]),1)
        assert box.action(H)[0].any() and not box.action(-H)[0].any()
        assert not box.update(H,np.array([-1.,0.]),1)
        results.append(dict(group=group,index=0,steps=len(frames),max_abs_log_e_error=error,max_abs_log_product_error=product_error))
    write(HERE/"REFERENCE_CHECK.csv",results)
if __name__=="__main__": main()
