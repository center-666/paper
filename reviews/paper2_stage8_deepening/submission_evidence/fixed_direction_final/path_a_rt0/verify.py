"""Independently check the saved batch, packet likelihood and the example's risk identity."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import zipfile
import numpy as np
import run as exp


def rows(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def save(path, items):
    with path.open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(items)


def independent(root):
    trace=np.genfromtxt(root/"example.csv",delimiter=",",names=True)
    rp=exp.replay
    history,x=rp.generate(rp.SEED,1,0,.35,50,exp.plant)
    cands=[(.35,50),(-.25,0),(.175,225)]
    r=rp.Receiver(exp.plant,rp.control)
    r.queries=()
    means=np.zeros((len(cands),2))
    ratios=np.zeros(len(cands))
    times=[]
    max_ll=max_delta=max_ref=0.
    for frame in history:
        t,sent,c,z=frame
        if sent:
            times.append(t)
        prior=r.prior.copy()
        S=r.P[0,0]+r.R
        nom,_,K,_,_=r.step(frame)
        assert bool(trace["sent"][t])==sent
        max_ref=max(max_ref,abs(c-prior[0]))
        for j,(b,k) in enumerate(cands):
            v=c-means[j,0]
            if sent:
                beta=b*int(t>=k)
                residual=z-beta-means[j,0]
                ref=z-c
                log_trigger=lambda e: math.log(-math.expm1(-r.Z*e*e/2))
                inc=((z-prior[0])**2-residual**2)/(2*S)+log_trigger(ref-beta)-log_trigger(ref)
            else:
                residual=v
                inc=((c-prior[0])**2-v*v)/(2*(S+1/r.Z))
            ratios[j]+=inc
            idx=np.searchsorted(times,k)
            compact=0.
            if idx<len(times):
                compact=(b*r.linear[idx]-.5*b*b*r.curvature[idx]+
                         np.sum(exp.log_trigger(r.marks[idx:]-b,r.Z)-r.log_den[idx:]))
            max_ll=max(max_ll,abs(compact-ratios[j]))
            posterior=means[j]+K*residual
            if j==0:
                a=np.array([trace["a1"][t],trace["a2"][t]])
                direct=2*(nom-posterior)@a-a@a
                max_delta=max(max_delta,abs(direct-trace["delta"][t]))
            means[j]=r.A@posterior+r.B@rp.control(t)
    assert max_ll<1e-10 and max_delta<1e-12 and max_ref<2e-14
    active=(trace["a1"]!=0)|(trace["a2"]!=0)
    margin=(trace["delta"]-trace["lower"])[active]
    return dict(first=int(trace["t"][active][0]),active_steps=int(active.sum()),
                bound_positive=int((trace["lower"][active]>0).sum()),
                delta_ge_bound=int((margin>=0).sum()),min_bound=trace["lower"][active].min(),
                min_slack=margin.min(),max_direct_risk_error=max_delta,max_direct_loglik_error=max_ll,
                max_reference_difference=max_ref)



def compare_original(data):
    # Check the online interval implementation against path_a's original batch evaluator.
    checked=0
    for group,gid,b,n in exp.pa.CASES:
        frames,truth=exp.replay.generate(exp.replay.SEED,gid,0,b,50,exp.plant)
        sent=np.asarray([r[1] for r in frames])
        H=np.zeros((608,int(sent.sum()),2))
        bias=np.zeros((608,2))
        nominal=np.empty_like(bias)
        r=exp.replay.Receiver(exp.plant,exp.replay.control)
        r.queries=()
        decisions={}
        for frame in frames:
            t,event=frame[:2]
            nominal[t],_,K,F,_=r.step(frame)
            H[t,:len(r.H)]=r.H
            bias[t]=F@bias[t-1]+(K*b if event and t>=50 else 0.)
            if event:
                r.time=t
                d,levels=exp.pa.decision(r,exp.search,False)
                decisions[t]=(len(r.H),d,levels)
        for eps,method in zip(exp.pa.EPS,("S001","S01")):
            expected,=[row for row in data if row["group"]==group and row["method"]==method and row["index"]=="0"]
            orig=exp.pa.evaluate((H,bias,nominal,truth,decisions),sent,None,"send",eps,"bisect")
            assert abs(orig["mse"]-float(expected["mse"]))<1e-13
            for field in ("active","full","single","cumulative","wait"):
                assert str(orig[field])==expected[field]
            checked+=1
    return checked


def record_chunk(root,name):
    path=root/"records"/name
    if path.is_file():
        return np.load(path)
    with zipfile.ZipFile(root/"observations.zip") as archive:
        return np.load(io.BytesIO(archive.read(name)))


def exceptional_run(root, data):
    # Reconstruct the receiver's whole information stream from the stored packets.
    from_archive=[]
    for row in data:
        if row["group"]!="normal" or row["method"]!="S001" or row["full"]!="1" or row["active"]!="0":
            continue
        i=int(row["index"])
        start=i//20*20
        with record_chunk(root,f"normal_{start:04d}.npz") as z:
            a,b=z["offset"][i-start:i-start+2]
            packets=dict(zip(z["t"][a:b],zip(z["center"][a:b],z["z"][a:b])))
        r=exp.replay.Receiver(exp.plant,exp.replay.control)
        r.queries=()
        box=exp.Interval()
        hits=[]
        for t in range(608):
            c=r.prior[0]
            event=t in packets
            z=None
            if event:
                c0,z=packets[t]
                assert abs(c0-c)<2e-14
            nominal=r.step((t,event,c,z))[0]
            allowed=True
            if event:
                r.time=t
                d,levels=exp.pa.decision(r,exp.search,True,(.001,))
                allowed=box.update(r.H,d,levels[.001][0])
            if allowed and np.any(nominal!=(nominal-box.action(r.H)[0])):
                hits.append(t)
        assert hits and not any(50<=t<=561 for t in hits)
        from_archive.append(dict(index=i,first=hits[0],last=hits[-1],steps=len(hits)))
    return from_archive

def package(out, data):
    # Record every transmitted continuous value losslessly. The remaining 608-step
    # flags and reference values follow from the timestamps and the NOM recursion.
    files=list((out/"records").glob("*.npz"))
    archive=out/"observations.zip"
    if not archive.exists():
        assert len(files)==350
        with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_STORED) as dest:
            for path in sorted(files):
                dest.write(path,path.name)
    expected={(r["group"],int(r["index"])):int(r["sent"]) for r in data if r["method"]=="NOM"}
    with zipfile.ZipFile(archive) as dest:
        names=dest.namelist()
        assert len(set(names))==len(names)==350
        total=0
        for name in names:
            key,start=Path(name).stem.rsplit("_",1)
            content=dest.read(name)
            if files:
                assert content==(out/"records"/name).read_bytes()
            with np.load(io.BytesIO(content)) as z:
                sizes=np.diff(z["offset"])
                assert len(sizes)==(100 if key=="cal" else 20)
                assert z["offset"][0]==0 and sum(sizes)==len(z["z"])==len(z["center"])==len(z["t"])
                assert np.isfinite(z["center"]).all() and np.isfinite(z["z"]).all()
                for i,n in enumerate(sizes):
                    times=z["t"][z["offset"][i]:z["offset"][i+1]].astype(int)
                    assert np.all(np.diff(times)>0) and np.all(times<608)
                    if key!="cal":
                        assert expected[key,int(start)+i]==n
                total+=len(sizes)
    assert total==15000


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("formal","cache","out"):
        p.add_argument(arg,type=Path)
    args=p.parse_args()
    root=args.out.resolve()
    exp.setup(args.formal.resolve(),args.cache.resolve())
    cal=rows(root/"calibration.csv")
    assert len(cal)==10000 and len({r["index"] for r in cal})==10000
    scores=sorted(float(r["peak"]) for r in cal)
    threshold=scores[9989]
    data=rows(root/"runs.csv")
    assert len(data)==25000 and len({(r["group"],r["index"],r["method"]) for r in data})==25000
    results=[]
    for g,gid,b,n in exp.pa.CASES:
        for m in exp.METHODS:
            block=[r for r in data if (r["group"],r["method"])==(g,m)]
            assert sorted(int(r["index"]) for r in block)==list(range(n))
            mse=statistics.mean(float(r["mse"]) for r in block)
            if m=="NOM":
                base=mse
            res=dict(group=g,b=b,n=n,method=m,mse=mse,reduction=100*(1-mse/base),
                     sending_rate=100*sum(int(r["sent"]) for r in block)/(608*n))
            res.update({k:sum(int(r[k]) for r in block) for k in ("active","full","single","cumulative")})
            waits=[int(r["wait"]) for r in block if r["wait"]!=""]
            res.update(peak=max(float(r["peak"]) for r in block),wait=statistics.median(waits) if waits else "")
            results.append(res)
    save(root/"summary.csv",results)
    frozen=rows(exp.HERE.parent/"path_a/summary.csv")
    paired=[]
    for new in results:
        if new["method"] not in ("S001","S01"):
            continue
        eps={"S001":.001,"S01":.01}[new["method"]]
        old,=[r for r in frozen if r["group"]==new["group"] and r["period"]=="send" and
              r["scheme"]=="bisect" and float(r["epsilon"])==eps]
        paired.append(dict(group=new["group"],epsilon=eps,previous=float(old["percent"]),
                           rt0=new["reduction"],difference_pp=new["reduction"]-float(old["percent"]),
                           previous_wait=old["wait"],rt0_wait=new["wait"]))
    save(root/"offset_comparison.csv",paired)
    report=dict(threshold=threshold,calibration_exceedances=sum(s>threshold for s in scores),
                calibration_seed=exp.CAL_SEED,formal_seed=exp.replay.SEED,example=independent(root))
    report["original_path_a_checks"]=compare_original(data)
    report["outside_window_S001"]=exceptional_run(root,data)
    package(root,data)
    report["observations_sha256"]=hashlib.sha256((root/"observations.zip").read_bytes()).hexdigest()
    (root/"verification.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
