"""Rebuild the v9 figures directly from frozen records."""
import csv
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission_evidence/v9_figures"
DATA = ROOT / "results/confirmation"
FI, HS, NOM, DRIFT = "#1B4F72", "#B83A2D", "#C2C8D0", "#4A5568"
plt.rcParams.update({
    "font.family": ["SimSun", "Times New Roman"], "font.size": 9.5,
    "axes.labelsize": 9.5, "axes.titlesize": 9.5,
    "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5,
    "mathtext.fontset": "stix", "font.serif": ["Times New Roman"],
    "pdf.fonttype": 42, "ps.fonttype": 42, "axes.unicode_minus": False,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": .9, "legend.frameon": False,
})

def save(fig, stem):
    # STIX typesets Latin words in Chinese labels, while SimSun supplies Chinese.
    for artist in fig.findobj(match=matplotlib.text.Text):
        label = artist.get_text()
        if any("\u4e00" <= char <= "\u9fff" for char in label):
            pieces = re.split(r"(\$[^$]*\$)", label)
            for index in range(0, len(pieces), 2):
                pieces[index] = re.sub(r"[A-Za-z0-9]+", lambda word: r"$\mathrm{" + word[0] + "}$", pieces[index])
            artist.set_text("".join(pieces))
    for ax in fig.axes:
        for tick in [*ax.get_xticklabels(), *ax.get_yticklabels()]:
            if not any("\u4e00" <= c <= "\u9fff" for c in tick.get_text()):
                tick.set_fontfamily("Times New Roman")
    # Include the same seven-inch canvas in every tight bounding box.
    fig.add_artist(Rectangle((0, 0), 1, 1, transform=fig.transFigure,
                             facecolor="none", edgecolor="none", in_layout=True))
    OUT.mkdir(exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{stem}.{ext}", dpi=600, bbox_inches="tight", pad_inches=.12)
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
    fig = plt.figure(figsize=(7.0, 2.15))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 7), ylim=(0, 2.15))
    ax.axis("off")
    def box(x, y, width, label, edge=DRIFT, fill="#F6F8FA"):
        ax.add_patch(Rectangle((x-width/2, y-.25), width, .5, ec=edge, fc=fill, lw=.95))
        ax.text(x, y, label, ha="center", va="center", fontsize=9.5, linespacing=1.16)
    def arrow(a, b):
        ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color=DRIFT, lw=.95, shrinkA=0, shrinkB=0))
    y = 1.23
    box(.51,y,.88,"被控对象\n状态与量测")
    box(1.75,y,1.17,"传感与触发\n"+r"本地量测 $y_t$")
    box(3.12,y,1.17,"上行量测通道\n发送后偏置",HS,"#FBF2F0")
    box(4.65,y,1.42,"名义状态估计器\n发送或静默更新")
    box(6.4,y,1.16,"补偿估计输出\n"+r"$m_t^R=m_t^M-a_t$")
    box(4.65,.34,1.42,"本文区间法（FI）\n计算补偿量",FI,"#EDF3F7")
    for a,b in [(.95,1.165),(2.335,2.535),(3.705,3.94),(5.36,5.59),(5.73,5.82)]:
        arrow((a,y),(b,y))
    ax.add_patch(Ellipse((5.66,y),.14,.14,fc="white",ec=DRIFT,lw=.95))
    ax.text(5.55,1.36,"+",ha="center",fontsize=8.5)
    ax.text(5.77,1.08,"−",ha="center",fontsize=8.5)
    ax.text(5.47,1.56,r"$m_t^M$",ha="center",fontsize=9.5)
    ax.plot([4.65,4.65,1.75],[1.48,1.78,1.78],color=DRIFT,lw=.95)
    arrow((1.75,1.78),(1.75,1.48))
    ax.text(3.2,1.9,r"共享预测中心 $c_t$",ha="center",fontsize=9.5)
    arrow((4.65,.98),(4.65,.59))
    ax.text(4.51,.76,r"历史观测信息 $(c_t,\gamma_t,\gamma_t z_t)$",ha="right",fontsize=8.5)
    ax.plot([5.36,5.66],[.34,.34],lw=.95,color=DRIFT)
    arrow((5.66,.34),(5.66,1.16))
    ax.text(5.76,.72,r"$a_t$",fontsize=9.5)
    save(fig,"architecture")

def dynamics():
    rows = table(ROOT/"submission_evidence/v5_figures/state_error_and_events.csv")
    rows = [row for row in rows if 508 <= int(row["t"]) <= 560]
    t = np.array([int(row["t"]) for row in rows])
    nom, hs, fi = [[float(row[k]) for row in rows] for k in ("M0_cm","M2_cm","M3_cm")]
    sent = t[[bool(int(row["sent"])) for row in rows]]
    fig = plt.figure(figsize=(7.0,4.1))
    layout = fig.add_gridspec(2,1,left=.11,right=.98,bottom=.12,top=.85,hspace=.52)
    top = layout[0].subgridspec(2,1,height_ratios=(6,1),hspace=.04)
    ax = fig.add_subplot(top[0])
    ax.plot(t,nom,color=NOM,lw=3.2,label="名义估计器 NOM",zorder=1)
    ax.plot(t,hs,color=HS,lw=1.6,ls="--",label="半空间法 HS",zorder=2)
    ax.plot(t,fi,color=FI,lw=2,label="区间法 FI",zorder=3)
    ax.fill_between(t,hs,fi,where=(t>=515)&(t<=558),color=FI,alpha=.20,lw=0)
    ax.set(xlim=(508,560),ylim=(.06,.34),ylabel="残余条件偏置 / cm")
    ax.tick_params(axis="x",bottom=False,labelbottom=False)
    for event in (511,515):
        ax.axvline(event,color="#98A2AD",ls=":",lw=.8)
    ax.text(511,.325,"511 同步更新",ha="left",va="top",fontsize=8.5,
            bbox=dict(fc="white",ec="none",alpha=.9,pad=1))
    ax.text(516,.08,"515 HS失效",ha="left",va="bottom",fontsize=8.5)
    ax.legend(loc="lower center",bbox_to_anchor=(.57,1.0),ncol=3,borderaxespad=.4)
    ax.set_title("（a）活跃窗口残余条件偏置与发送事件",loc="left",pad=28)
    grid(ax)
    strip = fig.add_subplot(top[1])
    strip.vlines(sent,0,.95,lw=1.6,color="#5D6D7E")
    strip.set(xlim=(508,560),ylim=(0,1),xticks=range(510,561,10),yticks=[],xlabel=r"时刻 $t$")
    strip.spines["left"].set_visible(False)
    strip.text(-.02,.32,"发送",transform=strip.transAxes,ha="right",fontsize=8.5)
    ax = fig.add_subplot(layout[1])
    mean = np.mean([np.maximum(np.array(record("strong_positive",i)["bounds"])[50:562,:2],0).cumsum(axis=0)
                    for i in range(20)],axis=0)
    assert np.all(mean[:255-50] == 0), "The pre-255 zero-bound annotation must match frozen records."
    ax.plot(range(50,562),mean[:,0],ls="--",lw=1.6,color=HS,label="HS")
    ax.plot(range(50,562),mean[:,1],lw=2,color=FI,label="FI")
    for update in (255,383,511):
        ax.axvline(update,color="#C8CDD3",ls="--",lw=.65,alpha=.6)
    ax.set(xlim=(240,561),xticks=[255,300,383,450,511,561],xlabel=r"时刻 $t$",
           ylabel=r"平均累计改善下界 / cm$^2$")
    ax.set_title("（b）20 次正向大偏置仿真的平均累计改善下界",loc="left",pad=10)
    ax.text(.03,.91,r"$t<255$ 时两法未启动，下界均为 0",transform=ax.transAxes,va="top",fontsize=8.5)
    ax.legend(loc="upper left",bbox_to_anchor=(.02,.75),ncol=2)
    grid(ax)
    save(fig,"two_tank_dynamics")

def separation():
    fig, axes = plt.subplots(1,2,figsize=(7.0,2.55),sharey=True)
    fig.subplots_adjust(left=.085,right=.98,top=.85,bottom=.31,wspace=.16)
    for ax,(group,lo,hi,start,count) in zip(axes,[
        ("strong_positive",508,561,515,44),("strong_negative",380,404,386,15)]):
        source=record(group,0)
        t=np.arange(lo,hi+1)
        vals=np.asarray(source["bounds"])[t,:2]*1000
        ax.axvspan(start,start+count-1,color="#7998B0",alpha=.14,lw=0)
        ax.axhline(0,color=NOM,lw=.55)
        ax.plot(t,vals[:,1],"-o",color=FI,lw=1.6,ms=2.4,markevery=2,label="FI 下界")
        ax.plot(t,vals[:,0],"--",color=HS,lw=1.6,label="HS 下界")
        ax.axhline(.625,color="#D97706",ls=":",lw=1.35,label=r"有效阈值 $\eta$")
        sends=[v[0] for v in source["public"] if v[1] and lo<=v[0]<=hi]
        ax.scatter(sends,[30.2]*len(sends),marker="v",s=12,color=DRIFT,label="发送时刻")
        ax.set(xlim=(lo,hi),ylim=(-3.2,32),xlabel=r"时刻 $t$")
        ax.set_title(r"(a) 正向大偏置（$b=+0.35$ cm）" if start==515
                     else r"(b) 负向大偏置（$b=-0.35$ cm）",fontsize=9.5,pad=9)
        ax.text(.70,.66,f"第 {start} 步 HS 归零\nFI 连续有效 {count} 步",transform=ax.transAxes,
                ha="center",va="center",fontsize=8.5,bbox=dict(fc="white",ec="#CFD8DF",lw=.55,pad=2.6))
        grid(ax)
    axes[0].set_ylabel(r"改善下界 / $(10^{-3}\ \mathrm{cm}^2)$")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="lower center",bbox_to_anchor=(.53,.015),ncol=4)
    save(fig,"separation_bounds")

def decay():
    rows=table(ROOT/"robustness_exploration/drift_summary.csv")
    fig,axes=plt.subplots(1,2,figsize=(7.0,2.45),gridspec_kw={"width_ratios":[1.85,1.0],"wspace":.32})
    fig.subplots_adjust(left=.085,right=.98,bottom=.23,top=.82)
    counts=[]
    for method,style,color,label in [("M3","-o",FI,"静态 FI"),("M3_rho","--s",DRIFT,r"漂移松弛 FI-$\rho$")]:
        series=sorted((int(v["scenario"][-2:]),float(v["useful_steps_mean"]),int(v["drift_window_violations"]))
                      for v in rows if v["method"]==method and v["group"]=="strong_positive" and v["scenario"].startswith("decay_"))
        decay_pct,steps,exceed=zip(*series)
        axes[0].plot(range(len(steps)),steps,style,color=color,lw=1.6,ms=3.5,label=label)
        counts.append(exceed[-1])
    ax=axes[0]
    ax.set(ylim=(10,48),xticks=range(6),xticklabels=[f"{v}%" for v in decay_pct],
           xlabel="评估窗口内偏置衰减",ylabel="平均有效补偿步数")
    ax.set_title("(a) 不同偏置衰减下的有效补偿步数",loc="left",pad=10)
    ax.legend(loc="lower left")
    grid(ax)
    ax=axes[1]
    ax.bar([0,1],counts,width=.45,color=["#C86C64",FI],edgecolor=[HS,FI],alpha=.8)
    if counts[1]==0:
        ax.hlines(0,.78,1.22,color=FI,lw=2.4,clip_on=False)
    for x,v in enumerate(counts):
        ax.text(x,v+1.2,f"{v} 次",ha="center",fontsize=8.5,color=HS if x==0 else FI)
    ax.set(xlim=(-.5,1.5),ylim=(0,34),xticks=[0,1],xticklabels=["静态 FI",r"FI-$\rho$"],ylabel="下界越界次数")
    ax.set_title("(b) 50% 衰减下的下界越界次数",loc="center",pad=10)
    grid(ax)
    save(fig,"decay_2panel")

if __name__ == "__main__":
    architecture()
    dynamics()
    separation()
    decay()
