from experiment import *
from scipy.stats import beta
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def interval(n,N):
    return [0 if not n else beta.ppf(.025,n,N-n+1), 1 if n==N else beta.ppf(.975,n+1,N-n)]

def analyze():
    data=rows(HERE/"PER_TRIAL.csv")
    lock=json.loads((HERE/"LOCK.json").read_text())
    methods=specs(lock["tuned"])
    stats=[]; pairs=[]; activation=[]; distribution=[]
    rng=np.random.default_rng(CONFIG["bootstrap_seed"])
    for g,N in zip(CONFIG["groups"],CONFIG["confirm_n"]):
        grouped={name:sorted([r for r in data if r["group"]==g and r["method"]==name],key=lambda r:int(r["index"])) for name in methods}
        for records in grouped.values():
            assert [int(r["index"]) for r in records]==list(range(N))
            assert [r["frame_sha256"] for r in records]==[r["frame_sha256"] for r in grouped["NOM"]]
        def values(name,key):
            return np.array([float(r[key]) for r in grouped[name]])
        for name in methods:
            for h in ("w","f"):
                def val(key): return values(name,h+"_"+key)
                counts={}
                first=np.array([int(r[h+"_first"]) if r[h+"_first"] else 608 for r in grouped[name]])
                active=first<608
                for label,count in [("activated",int(active.sum())),("single",int(val("single").sum())),("cumulative",int(val("cumulative").sum()))]:
                    lo,hi=interval(count,N)
                    counts.update({label+"_n":count,label+"_p":count/N,label+"_ci_lo":lo,label+"_ci_hi":hi})
                stats.append(dict(group=g,method=name,horizon=h,N=N,mse=val("mse").mean(),
                    reduction_percent=100*(1-val("mse").mean()/values("NOM",h+"_mse").mean()),
                    mean_norm2=val("norm2_mean").mean(),mean_cumulative_delta=val("cum_delta").mean(),
                    min_raw_delta=val("min_delta").min(),max_loss=val("max_loss").max(),
                    mean_negative_mass=val("negative_mass").mean(),negative_steps=int(val("neg_steps").sum()),
                    raw_negative_steps=int(val("raw_neg_steps").sum()),mean_active_steps=val("active_steps").mean(),
                    unactivated=int((~active).sum()),median_first_if_active=np.median(first[active]) if active.any() else "",
                    median_wait_from_50_if_active=np.median(first[active])-50 if active.any() and g!="normal" else "",
                    **counts))
                if h=="f":
                    ordered=np.sort(val("cum_delta"))
                    distribution.extend(dict(group=g,method=name,rank=i+1,N=N,cum_delta=x,cdf=(i+1)/N) for i,x in enumerate(ordered))
                    cumulative=np.cumsum(np.bincount(first,minlength=609)[:608])
                    activation.extend(dict(group=g,method=name,t=t,n=count,N=N,proportion=count/N) for t,count in enumerate(cumulative))
        for eps in CONFIG["risk"]:
            for comp in (f"PC-E-{eps}",f"PC-MC-{eps}",*[k for k in methods if k.startswith("AF")]):
                for h in ("w","f"):
                    d=values(comp,h+"_mse")-values(f"SIBC-{eps}",h+"_mse")
                    dist=np.concatenate([d[rng.integers(N,size=(100,N))].mean(axis=1) for _ in range(20)])
                    lo,hi=np.quantile(dist,[.025,.975])
                    pairs.append(dict(group=g,N=N,epsilon=eps,horizon=h,comparator=comp,difference=d.mean(),ci_lo=lo,ci_hi=hi,draws=len(dist)))
    write(HERE/"SUMMARY.csv",stats);write(HERE/"PAIRED_COMPARISONS.csv",pairs)
    write(HERE/"ACTIVATION.csv",activation);write(HERE/"DISTRIBUTION.csv",distribution)
    return methods,activation,distribution

def draw(methods,activation,distribution):
    plt.rcParams.update({"font.family":"Microsoft YaHei","font.size":9,"axes.unicode_minus":False,"pdf.fonttype":42})
    groups=list(zip(CONFIG["groups"],("正常","正向大偏置","负向大偏置","正向中偏置","负向中偏置")))
    for title,data,xx,yy,out in [
        ("全程累计条件 MSE 改善量的经验分布",distribution,"cum_delta","cdf","CONDITIONAL_GAIN"),
        ("全样本首次非零调整的累计比例",activation,"t","proportion","FIRST_ACTIVATION")]:
        fig,axes=plt.subplots(2,5,figsize=(16,6.7),sharey=True)
        fig.subplots_adjust(left=.055,right=.99,bottom=.17,top=.895,hspace=.24,wspace=.09)
        for row,risk in enumerate(CONFIG["risk"]):
            for col,(g,label) in enumerate(groups):
                ax=axes[row,col]
                for kind,color,style in [("NOM","#808080",":"),("AF-original","#9b5524","-."),("PC-E","#2070a5","--"),("PC-MC","#318163",":"),("SIBC","#9f304c","-")]:
                    name=kind if kind in methods else f"{kind}-{risk}"
                    pts=[p for p in data if p["group"]==g and p["method"]==name]
                    x=[p[xx] for p in pts]; y=[p[yy] for p in pts]
                    if xx=="cum_delta": x=[x[0],*x]; y=[0.,*y]
                    ax.step(x,y,where="post",label=kind,color=color,ls=style,lw=1.35)
                if col==0:ax.set_ylabel(f"风险档 {risk:g}\n累计比例")
                if row==0:ax.set_title(label)
                if xx=="cum_delta":ax.set_xscale("symlog",linthresh=.01)
                else:ax.set_xlim(0,607)
                ax.grid(alpha=.22);ax.set_ylim(-.035,1.035)
        handles,labels=axes[0,0].get_legend_handles_labels()
        fig.legend(handles,labels,loc="lower center",bbox_to_anchor=(.5,.005),ncol=5,frameon=False)
        fig.suptitle(title)
        fig.supxlabel("累计条件 MSE 改善量 / cm²（对称对数轴）" if xx=="cum_delta" else "采样时刻",y=.085)
        for ext in ("png","pdf"):fig.savefig(HERE/f"{out}.{ext}",dpi=220)
        plt.close(fig)

if __name__=="__main__":draw(*analyze())
