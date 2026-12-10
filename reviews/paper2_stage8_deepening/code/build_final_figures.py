"""Draw the matrix of signal paths, paired first run and whole-stratum errors."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","matplotlib==3.11.2"]
# ///
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

BASE = Path(__file__).resolve().parents[1] / "submission_evidence/sibc_review"
DATA = BASE / "data"
OUT = BASE / "figures"
STYLE = {"NOM": ("#4D4D4D", "-", 1.1), "SIBC": ("#0055A4", "-", 1.6),
         "PC": ("#D95F02", "--", 1.2), "AF": ("#1B9E77", "-.", 1.2)}

def save(fig, name):
    OUT.mkdir(exist_ok=True)
    for extension in ("pdf", "svg", "png"):
        path = OUT / f"{name}.{extension}"
        metadata = {"Date": None} if extension=="svg" else {"CreationDate": None} if extension=="pdf" else {}
        fig.savefig(path, dpi=600, facecolor="white", metadata=metadata)
        if extension=="svg":
            lines = path.read_text(encoding="utf8").splitlines()
            path.write_text("\n".join(line.rstrip() for line in lines)+"\n",encoding="utf8",newline="\n")
    plt.close(fig)

def system():
    fig, ax = plt.subplots(figsize=(6.1, 2.00))
    fig.subplots_adjust(0,.01,1,.99)
    ax.set(xlim=(0,16), ylim=(0,4.65))
    ax.axis("off")
    ink = "#293640"
    def rect(x,y,w,h,fc,ec,lw=.8,ls="-"):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.01,rounding_size=.06",
                                    facecolor=fc,edgecolor=ec,linewidth=lw,linestyle=ls))
    def box(x,y,w,h,title,detail,face="white",edge=ink):
        rect(x,y,w,h,face,edge)
        ax.text(x+w/2,y+h*.66,title,ha="center",va="center",fontsize=8.5)
        ax.text(x+w/2,y+h*.27,detail,ha="center",va="center",fontsize=8.5)
    def path(*points,arrow=True):
        xs,ys=zip(*points)
        if not arrow:
            ax.plot(xs,ys,color=ink,lw=.85)
            return
        ax.plot(xs[:-1],ys[:-1],color=ink,lw=.85)
        ax.annotate("",points[-1],points[-2],arrowprops=dict(arrowstyle="-|>",lw=.85,
                    mutation_scale=8,color=ink,shrinkA=0,shrinkB=0))
    for x,w,name,color in ((.09,3.28,"传感端","#81909a"),(3.54,3.65,"传输链路","#bd8077"),
                           (7.35,8.55,"远程接收端","#81909a")):
        rect(x,.11,w,3.62,"none",color,.75,(0,(3,2)))
        ax.text(x+w/2,3.46,name,ha="center",va="center",fontsize=9,fontweight="bold")
    box(.56,2.06,2.64,.92,"被控对象与传感器",r"$x_t,\ y_t$")
    box(.56,.73,2.64,.88,"随机事件触发器",r"$y_t,\ c_t\ \mapsto\ \gamma_t$")
    path((1.88,2.04),(1.88,1.62))
    box(3.83,.94,3.05,1.22,"触发后恒定偏置",r"$z_t=y_t+b\,\mathbf{1}_{t\geq k}$","#fff5f2","#a46b61")
    path((3.21,1.30),(3.81,1.30))
    ax.text(5.34,2.54,r"仅发送时 $\gamma_t=1$",ha="center",fontsize=8.5)
    # Record junction: the trusted flag bypasses the measurement channel.
    path((1.88,.72),(1.88,.38),(7.77,.38),(7.77,1.53),arrow=False)
    ax.text(5.34,.45,r"发送标志 $\gamma_t$",ha="center",fontsize=8.5)
    path((6.90,1.55),(7.77,1.55),arrow=False)
    ax.plot(7.77,1.55,"o",color=ink,ms=2.6)
    ax.text(7.62,1.78,r"$\mathcal{H}_t$",ha="right",fontsize=9)
    box(8.22,2.04,3.71,.92,"标称估计器 (NOM)","发送或静默条件更新")
    box(8.22,.60,3.71,.92,"区间偏置补偿器 (SIBC)","区间更新与限幅补偿","#eaf2fa","#32638d")
    path((7.77,1.55),(7.77,2.50),(8.20,2.50))
    path((7.77,1.55),(7.77,1.06),(8.20,1.06))
    path((10.07,2.98),(10.07,4.02),(.28,4.02),(.28,1.17),(.55,1.17))
    ax.text(6.18,4.15,r"共享预测中心 $c_t=Cm_t^-+r_t$",ha="center",fontsize=8.7)
    # The signs at the summing node apply only to the two incoming estimates.
    ax.plot(12.82,1.79,"o",mfc="white",mec=ink,ms=12,lw=.8)
    ax.text(12.82,1.79,r"$\Sigma$",ha="center",va="center",fontsize=8.5)
    path((11.95,2.50),(12.82,2.50),(12.82,2.02))
    path((11.95,1.06),(12.82,1.06),(12.82,1.56))
    ax.text(12.41,2.63,r"$+m_t^M$",ha="center",fontsize=8.5)
    ax.text(12.41,.64,r"$-a_t$",ha="center",fontsize=8.5)
    box(13.27,1.26,2.44,1.06,"补偿后状态估计",r"$m_t^R=m_t^M-a_t$")
    path((13.04,1.79),(13.25,1.79))
    save(fig,"system")

def first_run():
    r=np.genfromtxt(DATA/"first.csv",delimiter=",",names=True)
    t=r["t"].astype(int)
    np.testing.assert_array_equal(t,np.arange(608))
    action=np.column_stack((r["a1"],r["a2"]))
    error_difference=np.column_stack((r["eM1"]-r["eR1"],r["eM2"]-r["eR2"]))
    np.testing.assert_allclose(error_difference,action,atol=1e-14,rtol=0)
    size=np.abs(action).sum(axis=1)
    first=int(np.flatnonzero(size)[0])
    decisions=json.loads((DATA/"first_queries.json").read_text())
    previous=next(row for row in decisions if row["t"]==first-1)
    assert first==256 and previous["hold"] and previous["accepted"]==[.025] and not r["sent"][first]
    window=np.arange(first-4,first+9)
    dim=1+int(np.argmax(np.abs(action[window]).max(axis=0)))
    assert dim==1
    fig,axes=plt.subplots(4,1,figsize=(6.3,4.52),
        gridspec_kw={"height_ratios":[1,1,1,1.03]})
    fig.subplots_adjust(left=.12,right=.978,bottom=.096,top=.934,hspace=.54)
    def paired(ax,indices,j,markers=False):
        for method,col,ls,marker in (("NOM","eM","-", "o"),("SIBC","eR","-","s")):
            ax.plot(indices,r[col+str(j)][indices],ls,color=STYLE[method][0],lw=STYLE[method][2],
                    marker=marker if markers else None,ms=3.4,fillstyle="none",label=method)
    for j,ax in enumerate(axes[:2],1):
        paired(ax,t,j)
        ax.set_ylabel(f"液位 {j} 误差 / cm")
        ax.set_xlim(0,608)
        ax.axhline(0,color=".7",lw=.52,zorder=-1)
        ax.tick_params(labelbottom=False)
        ax.axvspan(window[0],window[-1],color="#f0d799",alpha=.33,zorder=-2)
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",ncol=2,frameon=False)
    ax=axes[2]
    ax.plot(t,size,color=STYLE["SIBC"][0],lw=1.12)
    ax.axvspan(first,607,color="#d8eafa",alpha=.50,zorder=-3)
    ax.axvline(50,color=".15",lw=1.0)
    ax.text(54,.89,"偏置开始",transform=ax.get_xaxis_transform(),fontsize=8,va="top")
    for row in decisions:
        ax.axvline(row["t"],ls=":",lw=.95,color=".4")
    ax.text(132,.89,"区间更新",transform=ax.get_xaxis_transform(),fontsize=8,va="top")
    ax.plot(first,size[first],"v",ms=5,color="black")
    ax.annotate(f"首次补偿 $t={first}$",(first,size[first]),(first-88,.102),
                arrowprops=dict(arrowstyle="-",lw=.7),fontsize=8)
    events=t[r["sent"].astype(bool)]
    ax.plot(events,np.full(len(events),.008),"|",transform=ax.get_xaxis_transform(),color=".24",ms=4)
    ax.set(xlim=(0,608),ylabel=r"$\|a_t\|_1$ / cm")
    zoom=axes[3]
    paired(zoom,window,dim,True)
    zoom.axvline(first-1,ls=":",color=".5",lw=.9)
    zoom.axvline(first,ls="--",color=".4",lw=.7)
    zoom.set(xlim=(window[0]-.2,window[-1]+.2),xticks=np.unique(np.r_[window[::2],first-1]),
             ylabel=f"液位 {dim} 误差 / cm",xlabel="采样时刻 $t$")
    for ax,label in zip(axes,("(a) 第一维","(b) 第二维","(c) 输出修正","(a) 局部放大")):
        ax.set_title(label,loc="left",fontsize=9,pad=2)
        ax.grid(axis="y",color=".48",linewidth=.55,alpha=.25,linestyle=":")
    for ax in axes:
        for text in ax.get_xticklabels()+ax.get_yticklabels():
            text.set_fontname("Times New Roman")
    save(fig,"errors")

def group_means():
    fig,axes=plt.subplots(2,1,figsize=(6.3,4.30),sharex=True,sharey=True)
    fig.subplots_adjust(left=.13,right=.976,top=.875,bottom=.12,hspace=.25)
    for ax,case,label in zip(axes,("large_positive","large_negative"),("(a)  +0.35 cm","(b)  −0.35 cm")):
        rows=np.genfromtxt(DATA/(case+".csv"),delimiter=",",names=True)[50:562]
        for when in (127,255,383,511):
            ax.axvline(when,color=".57",lw=.7,ls="--",zorder=0)
        for method,(color,ls,width) in STYLE.items():
            ax.plot(rows["t"],rows[method],ls,color=color,lw=width,label=method)
        ax.set_title(label,loc="left",fontsize=9,pad=2)
        ax.set_xlim(50,561)
        ax.grid(axis="y",color=".48",linewidth=.55,alpha=.25,linestyle=":")
    fig.supylabel("平均均方误差 / cm²",fontsize=10,x=.016)
    axes[-1].set_xlabel("采样时刻 $t$")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",frameon=False,ncol=4)
    for ax in axes:
        for text in ax.get_xticklabels()+ax.get_yticklabels():
            text.set_fontname("Times New Roman")
    save(fig,"means")

def main():
    plt.rcParams.update({"font.family":"Microsoft YaHei","font.size":9,
                         "xtick.direction":"in","ytick.direction":"in","axes.linewidth":.8,
                         "axes.spines.right":False,"axes.spines.top":False,"svg.hashsalt":"sibc",
                         "pdf.fonttype":42,"mathtext.fontset":"stix","axes.unicode_minus":False})
    system()
    first_run()
    group_means()

if __name__=="__main__":
    main()
