"""Produce control-oriented main tables, loss distributions and finite sensitivities."""
from run_experiments import *
from scipy.stats import beta
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def selected(name):
    return name in ("NOM","AF-original") or name.startswith(("PC-MC-","SIBC-"))

def cp(n,N):
    return (0. if n==0 else beta.ppf(.025,n,N-n+1),1. if n==N else beta.ppf(.975,n+1,N-n))

def main_tables():
    main=[r for r in rows(BASE/"SUMMARY.csv") if selected(r["method"])]
    write(HERE/"MAIN_PRECISION_RISK.csv",main)
    costs=[r for r in rows(BASE/"COST.csv") if selected(r["method"])]
    write(HERE/"MAIN_COST.csv",costs)
    paired=[r for r in rows(BASE/"PAIRED_COMPARISONS.csv") if not r["comparator"].startswith("PC-E")]
    write(HERE/"MAIN_PAIRED.csv",paired)
    per=[r for r in rows(BASE/"PER_TRIAL.csv") if selected(r["method"])]
    nom={(r["group"],r["index"],h):float(r[h+"_mse"]) for r in per if r["method"]=="NOM" for h in ("w","f")}
    loss=[];distribution=[];summary=[]
    for row in per:
        for h in ("w","f"):
            distribution.append(dict(group=row["group"],index=row["index"],method=row["method"],horizon=h,
                mse=float(row[h+"_mse"]),nominal_mse=nom[row["group"],row["index"],h],
                mse_decrease=nom[row["group"],row["index"],h]-float(row[h+"_mse"]),
                max_single_loss=float(row[h+"_max_loss"]),negative_mass=float(row[h+"_negative_mass"]),
                net_loss=max(0.,-float(row[h+"_cum_delta"])),cumulative_delta=float(row[h+"_cum_delta"]),
                negative_steps=int(row[h+"_neg_steps"]),single=int(row[h+"_single"]),cumulative=int(row[h+"_cumulative"])))
    write(HERE/"LOSS_PER_TRIAL.csv",distribution)
    for g in GROUPS:
        for method in sorted({r["method"] for r in distribution}):
            for h in ("w","f"):
                data=[r for r in distribution if (r["group"],r["method"],r["horizon"])==(g,method,h)]
                item=dict(group=g,method=method,horizon=h,N=len(data))
                for key in ("mse","mse_decrease","max_single_loss","negative_mass","net_loss","cumulative_delta"):
                    v=np.array([r[key] for r in data])
                    item.update({key+"_"+stat:val for stat,val in zip(("mean","median","p95","max"),(v.mean(),np.median(v),np.quantile(v,.95),v.max()))})
                item.update(single_n=sum(r["single"] for r in data),cumulative_n=sum(r["cumulative"] for r in data))
                for name in ("single","cumulative"):
                    lo,hi=cp(item[name+"_n"],len(data))
                    item[name+"_ci_lo"]=lo;item[name+"_ci_hi"]=hi
                harmful=[r for r in data if r["single"]]
                item["harmful_mse_mean"]=np.mean([r["mse"] for r in harmful]) if harmful else ""
                item["harmful_nom_mse_mean"]=np.mean([r["nominal_mse"] for r in harmful]) if harmful else ""
                summary.append(item)
    write(HERE/"LOSS_SUMMARY.csv",summary)

def scale_summary():
    data=rows(HERE/"CALIBRATION_SIZE_RESULTS.csv")
    subset=rows(HERE/"CALIBRATION_SUBSETS.csv")
    result=[]
    for n in CFG["calibration_sizes"]:
        for risk in CFG["risk"]:
            cut=[r for r in subset if int(r["n"])==n and float(r["risk"])==risk]
            for g in GROUPS:
                for h in ("w","f"):
                    a=[r for r in data if int(r["n"])==n and float(r["risk"])==risk and r["group"]==g and r["horizon"]==h]
                    N=int(a[0]["N"])
                    out=dict(n=n,risk=risk,group=g,horizon=h,N=N,repeats=len(a),expected_tail_count=n*risk,
                        order_tail_mean=float(cut[0]["order_tail_mean"]),order_tail_ci_lo=float(cut[0]["order_tail_ci_lo"]),
                        order_tail_ci_hi=float(cut[0]["order_tail_ci_hi"]))
                    metrics={"threshold":[float(r["threshold"]) for r in a],"mse":[float(r["mse"]) for r in a],
                             "reduction_percent":[float(r["reduction_percent"]) for r in a],
                             "activation_rate":[int(r["activated_n"])/N for r in a],
                             "single_rate":[int(r["single_n"])/N for r in a],
                             "cumulative_rate":[int(r["cumulative_n"])/N for r in a]}
                    for key,v in metrics.items():
                        for label,x in zip(("mean","p05","median","p95","min","max"),(np.mean(v),*np.quantile(v,[.05,.5,.95]),min(v),max(v))):
                            out[key+"_"+label]=x
                    result.append(out)
    write(HERE/"CALIBRATION_SIZE_SUMMARY.csv",result)

def sensitivity_summary():
    per=rows(HERE/"SENSITIVITY_PER_TRIAL.csv")
    out=[]
    for z in CFG["Z"]:
        for g in GROUPS:
            group=[r for r in per if int(r["Z"])==z and r["group"]==g]
            methods=sorted({r["method"] for r in group})
            for h in ("w","f"):
                nominal=np.mean([float(r[h+"_mse"]) for r in group if r["method"]=="NOM"])
                for m in methods:
                    a=[r for r in group if r["method"]==m];N=len(a)
                    first=np.array([int(r[h+"_first"]) for r in a if r[h+"_first"]])
                    mse=np.mean([float(r[h+"_mse"]) for r in a])
                    r=dict(Z=z,group=g,method=m,horizon=h,N=N,mse=mse,reduction_percent=100*(1-mse/nominal),
                        communication_percent=100*np.mean([int(r["sent"])/608 for r in a]),
                        mean_wait_if_active=first.mean()-50 if len(first) and g!="normal" else "",
                        median_wait_if_active=np.median(first)-50 if len(first) and g!="normal" else "",
                        mean_active_steps=np.mean([int(r[h+"_active_steps"]) for r in a]),
                        unactivated=N-len(first),mean_cum_delta=np.mean([float(r[h+"_cum_delta"]) for r in a]),
                        mean_negative_mass=np.mean([float(r[h+"_negative_mass"]) for r in a]),
                        min_raw_delta=min(float(r[h+"_min_delta"]) for r in a))
                    for kind,count in [("activated",len(first)),("single",sum(int(r[h+"_single"]) for r in a)),("cumulative",sum(int(r[h+"_cumulative"]) for r in a))]:
                        lo,hi=cp(count,N)
                        r.update({kind+"_n":count,kind+"_ci_lo":lo,kind+"_ci_hi":hi})
                    out.append(r)
    write(HERE/"SENSITIVITY_SUMMARY.csv",out)
    paired=[]
    rng=np.random.default_rng(CFG["bootstrap_seed"])
    for z in CFG["Z"]:
        for g in GROUPS:
            group=[r for r in per if int(r["Z"])==z and r["group"]==g]
            indexed={(r["method"],int(r["index"])):r for r in group}
            count=len([r for r in group if r["method"]=="NOM"])
            for eps in CFG["risk"]:
                for comp in (f"PC-{eps}","AF"):
                    for h in ("w","f"):
                        differences=np.array([float(indexed[comp,i][h+"_mse"])-float(indexed[f"SIBC-{eps}",i][h+"_mse"]) for i in range(count)])
                        samples=np.concatenate([differences[rng.integers(count,size=(100,count))].mean(axis=1) for _ in range(20)])
                        lo,hi=np.quantile(samples,[.025,.975])
                        paired.append(dict(Z=z,group=g,epsilon=eps,comparator=comp,horizon=h,N=count,
                                           difference=differences.mean(),ci_lo=lo,ci_hi=hi,draws=len(samples)))
    write(HERE/"SENSITIVITY_PAIRED.csv",paired)

def figures():
    plt.rcParams.update({"font.family":"Microsoft YaHei","font.size":9,"axes.unicode_minus":False,"pdf.fonttype":42})
    loss=rows(HERE/"LOSS_PER_TRIAL.csv")
    fig,ax=plt.subplots(2,2,figsize=(10,7))
    for i,risk in enumerate(CFG["risk"]):
        for kind,color in (("PC-MC","#2279a7"),("SIBC","#ad3653"),("AF-original","#b37832")):
            method=kind if kind=="AF-original" else f"{kind}-{risk}"
            a=[r for r in loss if r["group"]!="normal" and r["method"]==method and r["horizon"]=="f"]
            for j,key in enumerate(("negative_mass","max_single_loss")):
                v=np.sort([float(r[key]) for r in a])
                ax[i,j].step(np.r_[v[0],v],np.r_[0,np.arange(1,len(v)+1)/len(v)],where="post",label=("AF" if kind=="AF-original" else kind),color=color)
                ax[i,j].set_xscale("symlog",linthresh=.001)
                ax[i,j].set_ylim(-.03,1.03);ax[i,j].grid(alpha=.2)
                ax[i,j].set_xlabel("负改善累计量 / cm²" if j==0 else "最大单步条件损失 / cm²")
        ax[i,0].set_ylabel(f"风险档 {risk:g}\n经验累计比例")
    fig.suptitle("2000次攻击仿真的补偿损失分布（全样本）")
    fig.subplots_adjust(bottom=.16,top=.9,hspace=.35,wspace=.22)
    h,l=ax[0,0].get_legend_handles_labels()
    fig.legend(h,l,loc="lower center",ncol=3,frameon=False)
    fig.savefig(HERE/"COMPENSATION_LOSS.png",dpi=240);fig.savefig(HERE/"COMPENSATION_LOSS.pdf")
    plt.close(fig)
    scale=rows(HERE/"CALIBRATION_SIZE_SUMMARY.csv")
    fig,ax=plt.subplots(2,2,figsize=(10,7))
    for i,risk in enumerate(CFG["risk"]):
        for j,metric in enumerate(("threshold","activation_rate")):
            a=sorted([r for r in scale if r["group"]=="normal" and r["horizon"]=="f" and float(r["risk"])==risk],key=lambda r:int(r["n"]))
            x=[int(r["n"]) for r in a];factor=100 if j else 1
            mid=[factor*float(r[metric+"_median"]) for r in a]
            lo=[factor*float(r[metric+"_p05"]) for r in a];hi=[factor*float(r[metric+"_p95"]) for r in a]
            ax[i,j].plot(x,mid,"o-",color="#246e89")
            ax[i,j].fill_between(x,lo,hi,color="#246e89",alpha=.18,label="子集重复的5%–95%分位范围")
            if j:ax[i,j].axhline(100*risk,ls="--",color="#a83e55",label="目标比例")
            ax[i,j].set_xscale("log");ax[i,j].set_xticks(x,labels=[str(v) for v in x])
            ax[i,j].grid(alpha=.22);ax[i,j].set_xlabel("正常标定样本数")
            ax[i,j].set_ylabel(f"风险档 {risk:g}\n"+("连续 log-GLR 门限" if not j else "确认集正常调整比例 / %"))
    fig.suptitle("PC标定规模的有限样本影响")
    fig.subplots_adjust(bottom=.17,top=.9,hspace=.35,wspace=.25)
    h,l=ax[0,1].get_legend_handles_labels();fig.legend(h,l,loc="lower center",ncol=2,frameon=False)
    fig.savefig(HERE/"CALIBRATION_SIZE.png",dpi=240);fig.savefig(HERE/"CALIBRATION_SIZE.pdf")
    plt.close(fig)
    data=rows(HERE/"SENSITIVITY_SUMMARY.csv")
    fig,ax=plt.subplots(2,2,figsize=(10,7))
    chart=[]
    for i,risk in enumerate(CFG["risk"]):
        for method,color in [(f"PC-{risk}","#2279a7"),(f"SIBC-{risk}","#ad3653"),("AF","#b37832"),("NOM","#777777")]:
            points=[]
            for z in CFG["Z"]:
                a=[r for r in data if int(r["Z"])==z and r["group"]!="normal" and r["method"]==method and r["horizon"]=="w"]
                mse=np.mean([float(r["mse"]) for r in a]);single=sum(int(r["single_n"]) for r in a)
                points.append((z,mse,100*single/400))
                chart.append(dict(risk=risk,method=method,Z=z,pooled_attack_window_mse=mse,pooled_single_risk_percent=100*single/400))
            ax[i,0].plot([p[0] for p in points],[p[1] for p in points],"o-",label=method.split("-")[0],color=color)
            ax[i,1].plot([p[0] for p in points],[p[2] for p in points],"o-",label=method.split("-")[0],color=color)
        for j in range(2):
            ax[i,j].set_xticks(CFG["Z"]);ax[i,j].set_xlabel("触发参数 Z");ax[i,j].grid(alpha=.22)
        ax[i,0].set_ylabel(f"风险档 {risk:g}\n攻击窗口平均 MSE / cm²")
        ax[i,1].set_ylabel("至少一次单步条件退化 / %")
    fig.suptitle("通信稀疏度敏感性（四种攻击等权汇总）")
    fig.subplots_adjust(bottom=.17,top=.9,hspace=.35,wspace=.25)
    h,l=ax[0,0].get_legend_handles_labels();fig.legend(h,l,loc="lower center",ncol=4,frameon=False)
    fig.savefig(HERE/"COMMUNICATION.png",dpi=240);fig.savefig(HERE/"COMMUNICATION.pdf")
    plt.close(fig);write(HERE/"COMMUNICATION_CHART.csv",chart)

if __name__=="__main__":
    main_tables()
    scale_summary()
    sensitivity_summary()
    figures()
