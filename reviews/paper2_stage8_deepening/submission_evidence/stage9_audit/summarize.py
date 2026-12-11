"""Rebuild all report tables from the per-trajectory and per-step audit CSVs."""
import csv,gzip,json
from collections import defaultdict
import numpy as np
from scipy.stats import beta,t
from audit import HERE,CASES,read,write
def ci(x):
    x=np.asarray(x,float);m=x.mean();h=t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))
    return m,m-h,m+h
def exact(k,n):
    return (beta.ppf(.025,k,n-k+1) if k else 0., beta.ppf(.975,k+1,n-k) if k<n else 1.)
def events(data,tag):
    return dict(active=sum(r[tag+"_first"]!="" for r in data),
        single=sum(int(r[tag+"_single"]) for r in data),cumulative=sum(int(r[tag+"_cum"]) for r in data),
        Bmax=max(float(r[tag+"_Bmax"]) for r in data))
def quant(data):
    return np.quantile(data,[.25,.5,.75],method="linear") if data else ["","",""]
def main():
    groups=defaultdict(list)
    with gzip.open(HERE/"trajectories.csv.gz","rt",encoding="utf8",newline="") as f:
        for r in csv.DictReader(f):groups[r["group"],r["method"]].append(r)
    health=[];mse=[];safe=[];wait=[];curves=[];paired=[];time=[]
    for (g,m),rs in groups.items():
        n=len(rs);assert n==next(x[3] for x in CASES if x[0]==g)
        assert sorted(int(r["index"]) for r in rs)==list(range(n))
        x=np.array([float(r["mse"]) for r in rs]);z=np.array([float(r["nom_mse"]) for r in rs])
        mean,low,high=ci(z-x)
        mse.append(dict(group=g,method=m,n=n,mean_NOM=z.mean(),mean_MSE=x.mean(),NOM_minus_method=mean,ci_low=low,ci_high=high,reduction_pct=100*mean/z.mean()))
        for tag in ("window","full"):
            counts=events(rs,tag)
            safe.append(dict(group=g,method=m,horizon=tag,n=n,**counts))
            if g=="normal" and tag=="full":
                k=counts["active"];low,high=exact(k,n)
                health.append(dict(method=m,n=n,active=k,rate_pct=100*k/n,lower95_pct=100*low,upper95_pct=100*high))
        if g!="normal" and m in ("S001","S01","wide"):
            for tag in ("window","post"):
                active=[r for r in rs if r[tag+"_first"]!=""]
                row=dict(group=g,method=m,horizon=tag,n=n,nonactivated=n-len(active),activated=len(active),
                         pre_onset_active=sum(r["full_first"]!="" and int(r["full_first"])<50 for r in rs))
                for key,vals in (("wait",[int(r[tag+"_first"])-50 for r in active]),
                        ("packets_since_onset",[int(r[tag+"_packets"]) for r in active]),
                        ("packets_since_zero",[int(r[tag+"_packets_from0"]) for r in active])):
                    for suffix,v in zip(("q1","median","q3"),quant(vals)):row[key+"_"+suffix]=v
                wait.append(row)
            if m!="wide":
                first=np.array([int(r["full_first"]) if r["full_first"]!="" else 608 for r in rs])
                post=np.array([int(r["post_first"]) if r["post_first"]!="" else 608 for r in rs])
                for tm in range(50,608):
                    k=int((first<=tm).sum());j=int((post<=tm).sum())
                    curves.append(dict(group=g,method=m,t=tm,n=n,ever_by_t=k,ever_fraction=k/n,
                                       first_since_onset_by_t=j,since_onset_fraction=j/n))
    for g,_,_,n in CASES:
        for base,cont in (("PC","cont01"),("grid1","cont1"),("PC","cont_fixed")):
            left={int(r["index"]):r for r in groups[g,base]}
            right={int(r["index"]):r for r in groups[g,cont]}
            gain=[float(left[i]["mse"])-float(right[i]["mse"]) for i in range(n)]
            v,l,h=ci(gain)
            for tag in ("single","cum"):
                a=np.array([int(left[i]["window_"+tag]) for i in range(n)],bool)
                b=np.array([int(right[i]["window_"+tag]) for i in range(n)],bool)
                paired.append(dict(group=g,n=n,grid=base,continuous=cont,metric=tag,grid_only=int((a&~b).sum()),
                               cont_only=int((~a&b).sum()),both=int((a&b).sum()),neither=int((~a&~b).sum()),
                               mse_grid_minus_cont=v,ci_low=l,ci_high=h))
    raw=read(HERE/"timing_steps.csv")
    for e in (".001",".01"):
        for event in (0,1):
            vals=[float(r["ns"])*1e-6 for r in raw if float(r["epsilon"])==float(e) and int(r["packet"])==event]
            time.append(dict(epsilon=float(e),packet=event,n=len(vals),mean_ms=np.mean(vals),p95_ms=np.percentile(vals,95),max_ms=max(vals)))
    for name,rows in (("healthy_full_cp",health),("paired_window_mse",mse),("safety_by_horizon",safe),
                      ("waiting_packets",wait),("fig4_cumulative",curves),("pc_discordances",paired),("timing_summary",time)):
        write(HERE/(name+".csv"),rows)
    assert len(curves)==4*2*558
if __name__=="__main__":main()
