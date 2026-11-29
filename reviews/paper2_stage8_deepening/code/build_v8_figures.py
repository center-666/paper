"""Render the four v8 figures from the archived simulations."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, Patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission_evidence/v8_figures"
DATA = ROOT / "results/confirmation"
FI, HS, NOM, DRIFT = "#1B4F72", "#B83A2D", "#C2C8D0", "#4A5568"
plt.rcParams.update({
    "font.family": ["SimSun", "Times New Roman"], "font.size": 9.5,
    "mathtext.fontset": "stix", "font.serif": ["Times New Roman"], "pdf.fonttype": 42,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": .9, "legend.frameon": False, "axes.unicode_minus": False,
})

def save(fig, stem):
    for ax in fig.axes:
        for tick in [*ax.get_xticklabels(), *ax.get_yticklabels()]:
            tick.set_fontfamily("Times New Roman")
    OUT.mkdir(exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{stem}.{ext}", dpi=600)
    plt.close(fig)

def table(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))

def record(group, index):
    return json.loads((DATA / f"{group}-{index:02}.json").read_text(encoding="utf8"))

def grid(ax):
    ax.grid(axis="y", ls="--", lw=.6, color="#C9D0D6", alpha=.35)
    ax.set_axisbelow(True)

def architecture():
    fig = plt.figure(figsize=(8.6, 2.5))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 8.6), ylim=(0, 2.5))
    ax.axis("off")
    def box(x, y, width, label, edge=DRIFT, fill="#F6F8FA"):
        ax.add_patch(Rectangle((x-width/2, y-.25), width, .5, ec=edge, fc=fill, lw=.95))
        ax.text(x, y, label, ha="center", va="center", fontsize=9.5, linespacing=1.12)
    def arrow(a, b):
        ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color=DRIFT, lw=1, shrinkA=0, shrinkB=0))
    y = 1.52
    box(.60,y,.98,"被控对象\n状态与量测")
    box(2.04,y,1.28,"传感与触发\n本地量测 "+r"$y_t$")
    box(3.68,y,1.38,"上行量测通道\n发送后偏置",HS,"#FBF2F0")
    box(5.48,y,1.63,"名义状态估计器\n发送或静默更新")
    box(7.9,y,1.25,"补偿估计输出\n"+r"$m_t^R=m_t^M-a_t$")
    box(5.48,.52,1.63,"本文区间法（FI）\n计算补偿量",FI,"#EDF3F7")
    for a,b in [(1.09,1.40),(2.68,2.99),(4.37,4.665),(6.295,6.91),(7.07,7.275)]:
        arrow((a,y),(b,y))
    ax.add_patch(Ellipse((6.99,y),.16,.16,fc="white",ec=DRIFT))
    ax.text(6.84,1.66,"+",ha="center")
    ax.text(7.08,1.33,"−")
    ax.text(6.55,1.7,r"$m_t^M$",ha="center")
    ax.plot([5.48,5.48,2.04],[1.77,2.06,2.06],color=DRIFT,lw=1)
    arrow((2.04,2.06),(2.04,1.77))
    ax.text(3.76,2.16,"共享预测中心 "+r"$c_t$",ha="center")
    arrow((5.48,1.27),(5.48,.77))
    ax.text(5.32,.96,r"历史观测信息 $(c_t,\gamma_t,\gamma_t z_t)$",ha="right")
    ax.plot([6.295,6.99],[.52,.52],lw=1,color=DRIFT)
    arrow((6.99,.52),(6.99,1.44))
    ax.text(7.09,.84,r"$a_t$")
    save(fig,"architecture")

def dynamics():
    rows = table(ROOT/"submission_evidence/v5_figures/state_error_and_events.csv")
    rows = [row for row in rows if 508 <= int(row["t"]) <= 560]
    t = np.array([int(row["t"]) for row in rows])
    nom, hs, fi = [[float(row[k]) for row in rows] for k in ("M0_cm","M2_cm","M3_cm")]
    sent = t[[bool(int(row["sent"])) for row in rows]]
    fig = plt.figure(figsize=(7.6,4.2))
    layout = fig.add_gridspec(2,1, left=.12,right=.98,bottom=.11,top=.88,hspace=.48)
    top = layout[0].subgridspec(2,1, height_ratios=(6,1),hspace=.03)
    ax = fig.add_subplot(top[0])
    ax.plot(t,nom,color=NOM,lw=3.2,label="名义估计器 NOM")
    ax.plot(t,hs,color=HS,lw=1.6,ls="--",label="半空间法 HS")
    ax.plot(t,fi,color=FI,lw=2,label="区间法 FI")
    ax.fill_between(t,hs,fi,where=(t>=515)&(t<=558),color=FI,alpha=.18,lw=0)
    ax.set(xlim=(508,560),ylim=(.065,.345),ylabel="残余偏置范数 / cm")
    ax.tick_params(axis="x",bottom=False,labelbottom=False)
    ax.axvline(515,color=DRIFT,ls=":",lw=.8)
    ax.text(514.6,.324,r"$t=515$",ha="right",fontsize=8)
    ax.legend(loc="lower center",bbox_to_anchor=(.5,1.04),ncol=3)
    ax.text(0,1.09,"(a)",transform=ax.transAxes)
    grid(ax)
    strip = fig.add_subplot(top[1])
    strip.vlines(sent,0,.95,lw=1.6,color="#5D6D7E")
    strip.set(xlim=(508,560),ylim=(0,1),xticks=range(510,561,10),yticks=[],xlabel="时刻 "+r"$t$")
    strip.spines["left"].set_visible(False)
    strip.text(-.02,.32,"发送",transform=strip.transAxes,ha="right",fontsize=8)
    ax = fig.add_subplot(layout[1])
    mean = np.mean([np.maximum(np.array(record("strong_positive",i)["bounds"])[50:562,:2],0).cumsum(axis=0)
                    for i in range(20)],axis=0)
    ax.plot(range(50,562),mean[:,0],ls="--",lw=1.6,color=HS,label="HS")
    ax.plot(range(50,562),mean[:,1],lw=2,color=FI,label="FI")
    ax.set(xlim=(50,561),xticks=range(100,501,100),xlabel="时刻 "+r"$t$",ylabel="平均累计改善下界 / "+r"cm$^2$")
    ax.text(.01,.83,"(b)   正向大偏置，20 次仿真",transform=ax.transAxes)
    ax.legend(loc="upper left",bbox_to_anchor=(0,.8),ncol=2)
    grid(ax)
    save(fig,"two_tank_dynamics")

def separation():
    fig, axes = plt.subplots(1,2,figsize=(7.8,2.75),sharey=True)
    fig.subplots_adjust(left=.085,right=.985,top=.86,bottom=.29,wspace=.13)
    for ax,(group,lo,hi,start,count) in zip(axes,[
        ("strong_positive",508,561,515,44),("strong_negative",380,404,386,15)]):
        source=record(group,0)
        t=np.arange(lo,hi+1)
        vals=np.asarray(source["bounds"])[t,:2]*1000
        ax.axvspan(start,start+count-1,color="#7998B0",alpha=.14,lw=0)
        ax.axhline(0,color=NOM,lw=.55)
        ax.plot(t,vals[:,1],"-o",color=FI,lw=1.6,ms=2.4,markevery=2,label="FI 下界")
        ax.plot(t,vals[:,0],"--s",color=HS,lw=1.25,ms=2,markevery=3,label="HS 下界")
        ax.axhline(.625,color="#292D31",ls=":",lw=1.15,label=r"有效阈值 $\eta$")
        sends=[v[0] for v in source["public"] if v[1] and lo<=v[0]<=hi]
        ax.scatter(sends,[30.2]*len(sends),marker="v",s=12,color=DRIFT,label="发送时刻")
        ax.set(xlim=(lo,hi),ylim=(-2.2,32),xlabel="时刻 "+r"$t$")
        ax.set_title("正向大偏置（+0.35 cm）" if start==515 else "负向大偏置（−0.35 cm）",fontsize=10)
        ax.text(.67,.68,f"第 {start} 步 HS 归零\nFI 连续有效 {count} 步",transform=ax.transAxes,
                ha="center",va="center",fontsize=8.6,bbox=dict(fc="white",ec="#CFD8DF",lw=.55,pad=2.6))
        grid(ax)
    axes[0].set_ylabel("改善下界 / "+r"$(10^{-3}\ \mathrm{cm}^2)$")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="lower center",ncol=4)
    save(fig,"separation_bounds")

def decay():
    rows=table(ROOT/"robustness_exploration/drift_summary.csv")
    fig, ax=plt.subplots(figsize=(6.4,2.65))
    fig.subplots_adjust(left=.10,right=.90,bottom=.20,top=.79)
    right=ax.twinx()
    right.spines["right"].set_visible(True)
    right.spines["right"].set_color("#922B21")
    right.tick_params(axis="y",colors="#922B21")
    right.set_ylim(0,35)
    right.set_ylabel("下界越界次数",color="#922B21")
    handles=[]
    for method,style,color,label,x in [("M3","-o",FI,"静态 FI",48.2),("M3_rho","--s",DRIFT,r"FI-$\rho$",51.4)]:
        series=sorted((int(v["scenario"][-2:]),float(v["useful_steps_mean"]),int(v["drift_window_violations"]))
                      for v in rows if v["method"]==method and v["group"]=="strong_positive" and v["scenario"].startswith("decay_"))
        decay_pct,steps,counts=zip(*series)
        line,=ax.plot(decay_pct,steps,style,color=color,lw=1.5,ms=3.5,label=label+"（左轴）")
        handles.append(line)
        if counts[-1]:
            right.bar(x,counts[-1],width=2.4,color="#C0392B",edgecolor="#922B21",alpha=.38)
            right.text(x,counts[-1]+1,f"{counts[-1]} 次",color="#922B21",ha="center",fontsize=8)
        else:
            right.plot([x-.8,x+.8],[0,0],lw=2.4,color="#23594D",clip_on=False)
            right.text(x,1.6,"0 次",color="#23594D",ha="center",fontsize=8)
    ax.set(xlim=(-2,55),ylim=(0,48),xticks=decay_pct,xlabel="评估窗口内偏置衰减 / %",ylabel="平均有效补偿步数")
    grid(ax)
    handles.append(Patch(fc="#C0392B",alpha=.38,label="静态 FI 越界次数（右轴）"))
    fig.legend(handles=handles,loc="upper center",ncol=3,fontsize=8)
    save(fig,"decay_dual_axis")

if __name__ == "__main__":
    architecture()
    dynamics()
    separation()
    decay()
