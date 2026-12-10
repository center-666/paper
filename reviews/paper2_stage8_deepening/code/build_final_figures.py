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
    fig, ax = plt.subplots(figsize=(6.3, 2.10))
    fig.subplots_adjust(.008,.025,.992,.965)
    ax.set(xlim=(0,16), ylim=(0,5.05))
    ax.axis("off")
    ink = "#293640"
    def rect(x,y,w,h,fc,ec,lw=.9,ls="-"):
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
    for x,w,name,col in ((.05,4.65,"传感端","#89929b"),(4.80,3.0,"传输链路","#ad8888"),(7.9,8.02,"远程接收端","#89929b")):
        rect(x,.12,w,3.58,"none",col,.75,(0,(3,2)))
        ax.text(x+w/2,3.40,name,ha="center",va="center",fontsize=9,fontweight="bold")
    box(.16,1.34,1.92,1.03,"被控对象","与传感器")
    box(2.65,1.34,1.94,1.03,"随机事件","触发器")
    path((2.09,1.86),(2.64,1.86))
    ax.text(2.36,2.03,r"$y_t$",ha="center")
    ax.text(1.13,.94,r"$\mathbf{x}_t,\ y_t$",ha="center")
    ax.text(3.59,.94,r"$y_t,c_t\mapsto\gamma_t$",ha="center")
    box(5.29,1.34,2.44,1.03,"触发后恒定偏置",r"$z_t=y_t+b\,\mathbf{1}_{t\geq k}$","#FDF2F2","#C0392B")
    path((4.60,1.86),(5.28,1.86))
    ax.text(4.89,2.50,r"$\gamma_t=1:\ y_t$",ha="center",fontsize=8.5,backgroundcolor="white")
    path((4.44,1.33),(4.44,.36),(8.30,.36),(8.30,1.86),arrow=False)
    ax.text(6.18,.47,r"发送标志 $\gamma_t$（未受篡改）",ha="center",fontsize=8.5)
    path((7.75,1.86),(8.30,1.86),arrow=False)
    ax.text(7.99,2.06,r"$\gamma_t z_t$",ha="center",fontsize=8.5,backgroundcolor="white")
    ax.plot(8.30,1.86,"o",color=ink,ms=2.5)
    ax.text(10.30,1.70,r"$\mathcal{H}_t=\{(c_s,\gamma_s,\gamma_s z_s)\}_{s\leq t}$",ha="center",fontsize=8.5)
    box(8.72,2.15,3.36,.92,"标称估计器 (NOM)","发送或静默条件更新","#F7F9FB")
    box(8.72,.52,3.36,.92,"区间偏置补偿器 (SIBC)","区间更新与限幅补偿","#EEF5FC","#0055A4")
    path((8.30,1.86),(8.30,2.61),(8.71,2.61))
    path((8.30,1.86),(8.30,.98),(8.71,.98))
    path((9.02,3.08),(9.02,4.03),(3.60,4.03),(3.60,2.39))
    ax.text(7.95,4.49,r"共享预测中心 $c_t=\mathbf{C}\mathbf{m}_t^-+r_t$",ha="center",va="center",fontsize=9)
    ax.plot(12.9,1.82,"o",mfc="white",mec=ink,ms=11)
    ax.text(12.9,1.82,r"$\Sigma$",ha="center",va="center",fontsize=8.5)
    path((12.09,2.61),(12.9,2.61),(12.9,2.05))
    path((12.09,.98),(12.9,.98),(12.9,1.59))
    ax.text(12.48,2.76,r"$+\mathbf{m}_t^M$",ha="center",fontsize=8.5)
    ax.text(12.48,.55,r"$-\mathbf{a}_t$",ha="center",fontsize=8.5)
    box(13.32,1.27,2.42,1.10,"补偿后状态估计",r"$m_t^R=m_t^M-a_t$")
    path((13.12,1.82),(13.30,1.82))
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
    window=np.arange(250,341)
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
        if j==1:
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
    ax.plot(events,np.full(len(events),.008),"|",transform=ax.get_xaxis_transform(),color="#555555",ms=7,mew=1.4)
    ax.set(xlim=(0,608),ylabel=r"$\|a_t\|_1$ / cm")
    zoom=axes[3]
    paired(zoom,window,dim)
    zoom.axvline(first-1,ls=":",color=".5",lw=.9)
    zoom.axvline(first,ls="--",color=".4",lw=.7)
    zoom.set(xlim=(window[0]-.2,window[-1]+.2),xticks=window[::10],
             ylabel=f"液位 {dim} 误差 / cm",xlabel="采样时刻 $t$")
    for ax,label in zip(axes,("(a) 液位 1 估计误差","(b) 液位 2 估计误差","(c) 输出补偿幅值","(d) 首次补偿后液位 1 误差局部放大")):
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
            ax.text(when,.985,str(when),transform=ax.get_xaxis_transform(),ha="center",va="top",fontsize=8.5,color=".35",backgroundcolor="white")
        for method,(color,ls,width) in STYLE.items():
            ax.plot(rows["t"],rows[method],ls,color=color,lw=width,label=method)
        ax.set_title(label,loc="left",fontsize=9,pad=2)
        ax.set(xlim=(50,561),ylim=(.032,.070))
        ax.grid(axis="y",color=".48",linewidth=.55,alpha=.25,linestyle=":")
    fig.supylabel("平均均方误差 / cm²",fontsize=10,x=.016)
    axes[-1].set_xlabel("采样时刻 $t$")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",frameon=False,ncol=4)
    for ax in axes:
        for text in ax.get_xticklabels()+ax.get_yticklabels():
            text.set_fontname("Times New Roman")
    save(fig,"means")

def comparison():
    import csv
    with (DATA/"supplement_risk.csv").open(encoding="utf8") as file:
        risks=[r for r in csv.DictReader(file) if r["group"]=="large_positive"]
    with (DATA/"matched_windows.csv").open(encoding="utf8") as file:
        sibc_peak=float(next(csv.DictReader(file))["sibc_peak"])
    assert len(risks)==500 and sibc_peak==0
    rates=[100*np.mean([float(r[key])>1e-10 for r in risks]) for key in ("pc_peak","af_peak")]+[0.]
    peaks=[max(float(r[key]) for r in risks) for key in ("pc_peak","af_peak")]+[sibc_peak]
    with (DATA/"supplement_period.csv").open(encoding="utf8") as file:
        periods=list(csv.DictReader(file))
    reductions, enabled, delays = [], [], []
    for p in (128,64,32):
        runs=[r for r in periods if int(r["period"])==p]
        assert len(runs)==200 and all(int(r["increased"])==0 for r in runs)
        waits=[int(r["delay"]) for r in runs if r["delay"]]
        enabled.append(len(waits)/2)
        reductions.append(100*(1-sum(float(r["sibc"]) for r in runs)/sum(float(r["nominal"]) for r in runs)))
        delays.append(int(np.median(waits)))
    fig,(a,b)=plt.subplots(1,2,figsize=(6.3,2.48),gridspec_kw={"width_ratios":[.90,1.15]})
    fig.subplots_adjust(left=.077,right=.92,top=.75,bottom=.30,wspace=.54)
    x=np.arange(3)
    colors=[STYLE[m][0] for m in ("PC","AF","SIBC")]
    bars=a.bar(x,rates,.53,color=colors)
    a.bar_label(bars,labels=[f"{r:.1f}%" for r in rates],fontsize=8.5,padding=1)
    a.set(ylim=(0,111),xticks=x,xticklabels=["PC","AF","SIBC"],ylabel="增大比例 / %")
    for j,h in enumerate(peaks):
        a.text(j,-.24,f"{h:.4f}",transform=a.get_xaxis_transform(),ha="center",fontsize=8.5)
    a.set_title("(a) 单步条件风险",loc="left",y=1.20,fontsize=9)
    a.text(0,1.10,"柱为比例，下排为最大过冲 / cm²",transform=a.transAxes,fontsize=8.5)
    bars=b.bar(x,reductions,.49,color="#b1c8de",edgecolor="#59758c")
    b.bar_label(bars,fmt="%.2f",fontsize=8.5,label_type="center")
    b.set(ylim=(0,15),ylabel="MSE 降幅 / %",xticks=x,xticklabels=["128 (4)","64 (8)","32 (16)"],xlabel="更新间隔 / 步（更新次数）")
    right=b.twinx()
    right.spines["right"].set_visible(True)
    right.plot(x,enabled,"o-",color=STYLE["SIBC"][0],lw=1.5,ms=4)
    right.set(ylim=(0,105),yticks=[0,50,100],ylabel="启用率 / %")
    for j,y in enumerate(enabled):
        right.annotate(f"{y:g}%",(j,y),xytext=(0,6),textcoords="offset points",ha="center",fontsize=8.5)
    b.set_title("(b) 更新间隔敏感性",loc="left",y=1.20,fontsize=9)
    b.text(0,1.10,"中位延迟 "+" / ".join(map(str,delays))+" 步",transform=b.transAxes,fontsize=8.5)
    b.text(.5,-.44,"三种间隔的单步条件 MSE 增大均为 0/200",transform=b.transAxes,ha="center",fontsize=8.5)
    save(fig,"comparison")

def main():
    plt.rcParams.update({"font.family":"Microsoft YaHei","font.size":9,
                         "xtick.direction":"in","ytick.direction":"in","axes.linewidth":.8,
                         "axes.spines.right":False,"axes.spines.top":False,"svg.hashsalt":"sibc",
                         "pdf.fonttype":42,"mathtext.fontset":"stix","axes.unicode_minus":False})
    system()
    first_run()
    group_means()
    comparison()

if __name__=="__main__":
    main()
