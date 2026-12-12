"""Render the fixed-direction submission figures at their final print size from frozen records."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","matplotlib==3.11.2"]
# ///
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle
from matplotlib.ticker import MultipleLocator, StrMethodFormatter
from matplotlib import patheffects
import numpy as np

EVIDENCE = Path(__file__).resolve().parents[1] / "submission_evidence"
DATA = EVIDENCE / "packet_rt0_final"
OUT = DATA / "figures"
WIDTH = 6.10
BLUE, GREY, RED = "#00529B", "#7F8C8D", "#C0392B"
INK, GUIDE = "#475569", "#94A3B8"
LABEL_BOX = dict(fc="white", ec="none", alpha=.85, pad=1.2)


def save(fig, stem, **kwargs):
    for label in fig.findobj(matplotlib.text.Text):
        if "$" in label.get_text() and any("\u4e00"<=c<="\u9fff" for c in label.get_text()):
            label.set_fontfamily("Microsoft YaHei")
    OUT.mkdir(exist_ok=True)
    for ext, metadata in (("pdf", {"CreationDate": None}), ("svg", {"Date": None}), ("png", {})):
        path = OUT / f"{stem}.{ext}"
        fig.savefig(path, dpi=600, metadata=metadata, facecolor="white", **kwargs)
        if ext == "svg":
            lines = path.read_text(encoding="utf8").splitlines()
            path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf8", newline="\n")
    plt.close(fig)


def system(action_symbol=r"\boldsymbol{\delta}^{\mathrm{c}}_t", detail="区间更新与限幅补偿"):
    # Use typographic points so module clearance is measurable at print size.
    width, height, pad = 6.20, 2.78, .18
    fig = plt.figure(figsize=(width, height), dpi=144)
    ax = fig.add_axes((pad/width, pad/height, 1-2*pad/width, 1-2*pad/height))
    ax.set(xlim=(0, (width-2*pad)*72), ylim=(0, (height-2*pad)*72))
    ax.axis("off")
    modules, labels = [], []

    def label(x, y, text, size=8.0, ha="center"):
        item = ax.text(x, y, text, ha=ha, va="center", fontsize=size, zorder=5,
                       fontfamily="SimHei" if any("\u4e00" <= c <= "\u9fff" for c in text) else "Times New Roman")
        labels.append(item)
        return item

    def module(x, y, w, title, detail, face="white", edge=INK, lw=.9):
        box = FancyBboxPatch((x,y),w,25,boxstyle="round,pad=.12,rounding_size=2",
                             fc=face,ec=edge,lw=lw,zorder=3)
        box.set_path_effects([patheffects.withSimplePatchShadow(offset=(.7,-.7),alpha=.08),patheffects.Normal()])
        ax.add_patch(box)
        modules.append((box,[label(x+w/2,y+17.8,title),label(x+w/2,y+7,detail,7.8)]))

    def wire(points, arrow=True):
        x, y = zip(*points)
        ax.plot(x,y,color=INK,lw=.85,zorder=1)
        if arrow:
            ax.annotate("",points[-1],points[-2],arrowprops=dict(arrowstyle="-|>",color=INK,
                        lw=.85,mutation_scale=7,shrinkA=0,shrinkB=0),zorder=2)

    for x, w, title in [(1,78,"传感端"),(85,130,"传输链路"),(221,198,"远程接收端")]:
        ax.add_patch(Rectangle((x,3),w,110,fc="#FAFBFD",ec=GUIDE,lw=.85,ls=(0,(3,2)),zorder=0))
        label(x+4,104,title,8.3,"left")
    module(2,12,76,"被估计过程与传感器",r"$\boldsymbol{x}_t,\ y_t$")
    module(4,62,72,"随机事件触发器",r"$y_t,\hat y_t^-\mapsto\gamma_t$")
    wire([(40,37.5),(40,61.8)])
    label(48,49,r"$y_t$")
    module(116,62,68,"触发后恒定偏置",r"$z_t=y_t+b\mathbf{1}_{\{t\geq k\}}$","#FDF2F2","#B91C1C",1.2)
    wire([(76,74),(115.6,74)])
    label(101,82,r"$\gamma_t=1:y_t$",7.5)
    wire([(184,74),(225,74)],False)
    label(200,82,r"$\gamma_t z_t$")
    wire([(67,61.8),(67,51),(225,51)],False)
    label(148,41,r"触发指示变量 $\gamma_t$（未受篡改）",7.8)
    wire([(225,27),(225,74)],False)
    ax.plot(225,51,"o",color=INK,ms=2.3)
    module(229,62,103,"标称卡尔曼滤波器 (NOM)","触发与未触发条件更新")
    module(229,14,103,"安全区间偏置补偿器 (SIBC)",detail,"#EFF6FF",BLUE,1.35)
    label(280,50,r"历史观测信息集 $\mathcal{H}_t$",7.9)
    wire([(225,74),(228.8,74)])
    wire([(225,27),(228.8,27)])
    wire([(313,87.3),(313,130),(58,130),(58,87.3)])
    label(185,142,r"可信下行反馈：先验量测预测值 $\hat y_t^-=\boldsymbol{C}\hat{\boldsymbol{x}}_t^-$",8.7)
    wire([(332,74),(342,74),(342,57)])
    wire([(332,27),(342,27),(342,44)])
    label(349,81,r"$+\hat{\boldsymbol{x}}_t$")
    label(350,20,f"$-{action_symbol}$")
    ax.add_patch(Circle((342,50.5),6,ec=INK,fc="white",lw=.9,zorder=3))
    label(342,50.5,r"$\Sigma$")
    wire([(348,50.5),(353.6,50.5)])
    module(354,38,63,"补偿后状态估计",r"$\hat{\boldsymbol{x}}^{\mathrm{c}}_t=\hat{\boldsymbol{x}}_t-" + action_symbol + "$")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for patch, pair in modules:
        box = patch.get_window_extent(renderer)
        for line in pair:
            bounds = line.get_window_extent(renderer)
            if box.width < bounds.width+3 or not box.contains(*bounds.min) or not box.contains(*bounds.max):
                raise ValueError(f"Module lacks clearance for {line.get_text()!r}: {box.width}, {bounds.width}, {box}, {bounds}")
    for index, item in enumerate(labels):
        bounds = item.get_window_extent(renderer)
        if any(bounds.overlaps(other.get_window_extent(renderer)) for other in labels[:index]):
            raise ValueError(f"Diagram labels overlap at {item.get_text()!r}")
    save(fig, "system", bbox_inches="tight", pad_inches=pad)


def grid(ax):
    ax.grid(axis="y",color="#E2E8F0",linestyle="--",linewidth=.6)
    ax.tick_params(length=3)
    ax.set_axisbelow(True)


def title(ax, text):
    ax.set_title(text,loc="left",fontweight="bold",fontsize=9.5,pad=4,fontfamily="Microsoft YaHei")


def first_run(action_symbol=r"\delta_t^{\mathrm{c}}"):
    r=np.genfromtxt(DATA/"first.csv",delimiter=",",names=True)
    t=r["t"]
    action=np.column_stack((r["a1"],r["a2"]))
    np.testing.assert_allclose(np.column_stack((r["eM1"]-r["eR1"],r["eM2"]-r["eR2"])),action,atol=1e-14,rtol=0)
    size=np.abs(action).sum(axis=1)
    first=int(t[np.flatnonzero(size)[0]])
    assert first==241 and np.all(r["lower"][size>0]>0)
    assert np.all(r["delta_risk"]>=r["lower"]-1e-12)
    fig,axes=plt.subplots(2,2,figsize=(6.15,3.55),sharex=True)
    fig.subplots_adjust(left=.125,right=.983,top=.866,bottom=.105,wspace=.27,hspace=.46)
    for ax in axes.flat:
        grid(ax)
        ax.axvspan(50,first,color="#F3F4F6",zorder=0)
        ax.axvline(50,color="#94A3B8",ls=(0,(2,2)),lw=.7,zorder=1)
        ax.axvline(first,color="#94A3B8",ls=(0,(2,2)),lw=.7,zorder=1)
        ax.set_xlim(0,608)
        ax.set_xticks([0,150,300,450,600])
    for j,ax in enumerate(axes[0],1):
        title(ax,f"({'ab'[j-1]}) 液位 {j} 估计误差 / cm")
        nom,corr=r[f"eM{j}"],r[f"eR{j}"]
        ax.plot(t,nom,"--",color="#94A3B8",lw=.85,label="NOM [1]")
        ax.fill_between(t,nom,corr,where=t>=first,fc="#BFDBFE",alpha=.55)
        ax.plot(t,corr,color=BLUE,lw=1.15,label=r"SIBC (本文, $\varepsilon=0.01$)")
        ax.yaxis.set_major_locator(MultipleLocator(.25))
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.2f}"))
    legend=fig.legend(*axes[0,0].get_legend_handles_labels(),loc="upper center",ncol=2,frameon=False)
    legend.get_texts()[1].set_weight("bold")
    ax=axes[1,0]
    title(ax,"(c) 输出补偿")
    ax.set_ylabel(r"补偿幅值 $\Vert" + action_symbol + r"\Vert_1$ / cm",fontsize=8,labelpad=2)
    ax.plot(t,size,color=BLUE,lw=1.15)
    ax.fill_between(t,0,size,color="#BFDBFE",alpha=.45)
    peak=max(size)
    ax.set_ylim(-.12*peak,1.7*peak)
    ax.vlines(t[r["sent"]>0],0,.067,transform=ax.get_xaxis_transform(),color=INK,lw=.75)
    ax.yaxis.set_major_locator(MultipleLocator(.1))
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.2f}"))
    for a in axes[:,0]:
        a.text(.23,.99,"首次补偿前等待期",color="#64748B",fontsize=7.3,ha="center",va="top",transform=a.transAxes)
    for x,y,pos,msg in [(50,0,(103,.50*peak),r"$t=50$ 偏置注入"),
                         (first,size[first],(387,1.40*peak),rf"$t={first}$ 首次补偿")]:
        ax.annotate(msg,xy=(x,y),xytext=pos,ha="center",fontsize=7.8,bbox=LABEL_BOX,
                    arrowprops=dict(arrowstyle="->",color=INK,lw=.65))
    ax=axes[1,1]
    title(ax,r"(d) 条件改善量 / ($10^{-3}\,\mathrm{cm}^2$)")
    actual,lower=1000*r["delta_risk"],1000*r["lower"]
    ax.fill_between(t,0,lower,color="#BFDBFE",alpha=.55)
    ax.plot(t,actual,color="#B91C1C",lw=1.15,label=r"离线计算条件改善 $\Delta_t$")
    ax.plot(t,lower,color=BLUE,lw=1.05,label="在线理论下界 Δ̲ₜ")
    ax.set_ylim(-.04*max(actual),1.72*max(actual))
    ax.legend(loc="upper left",frameon=False,fontsize=7.2,labelspacing=.15)
    ax.text(.98,.72,r"非零补偿：$\Delta_t\geq$ 下界 $>0$",fontsize=6.7,
            ha="right",va="top",transform=ax.transAxes,bbox=LABEL_BOX)
    for ax in axes[1]:
        ax.set_xlabel(r"采样时刻 $t$")
    save(fig,"errors")


def group_means():
    fig,axes=plt.subplots(1,2,figsize=(6.15,2.75),sharey=True)
    fig.subplots_adjust(left=.155,right=.981,top=.77,bottom=.23,wspace=.18)
    styles=[("NOM","NOM [1]","#64748B",(0,(4,2)),1.45),
            ("SIBC",r"SIBC (本文, $\varepsilon=0.01$)",BLUE,"-",1.9),
            ("PC","PC [16]","#D97706","--",1.4),("AF","AF [15]","#0D9488","-.",1.4)]
    kernel=np.ones(15)
    for ax,case,tag in zip(axes,("large_positive","large_negative"),("(a) +0.35 cm","(b) −0.35 cm")):
        rows=np.genfromtxt(DATA/(case+".csv"),delimiter=",",names=True)[50:562]
        t=rows["t"]
        grid(ax)
        for name,label,col,ls,lw in styles:
            v=100*rows[name]
            smooth=np.convolve(v,kernel,"same")/np.convolve(np.ones_like(v),kernel,"same")
            ax.plot(t,v,color=col,alpha=.22,lw=.75)
            ax.plot(t,smooth,color=col,ls=ls,lw=lw,label=label)
        title(ax,tag)
        ax.set_xlim(50,561)
        ax.set_xticks([50,200,350,500])
        ax.set_xlabel(r"采样时刻 $t$")
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.1f}"))
    axes[0].set_ylim(3.0,7.55)
    axes[0].set_yticks([3.5,4.5,5.5,6.5])
    axes[0].set_ylabel(r"平均均方误差 / ($10^{-2}$ cm$^2$)",labelpad=7)
    axes[0].annotate("后段接近 AF",xy=(460,4.18),xytext=(305,7.0),fontsize=7.6,
                     arrowprops=dict(arrowstyle="->",lw=.65,color=INK),bbox=LABEL_BOX)
    legend=fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",frameon=False,ncol=4)
    legend.get_texts()[1].set_weight("bold")
    save(fig,"means")


def risk():
    import csv
    with (EVIDENCE/"stage9_audit/fig4_cumulative.csv").open(encoding="utf8") as f:
        records=list(csv.DictReader(f))
    fig,axes=plt.subplots(1,2,figsize=(6.15,3.25),sharey=True)
    fig.subplots_adjust(left=.105,right=.97,top=.77,bottom=.25,wspace=.22)
    styles=[("positive","S001",BLUE,"--"),("positive","S01",BLUE,"-"),
            ("negative","S001","#B45309","--"),("negative","S01","#B45309","-")]
    for ax,group,heading in zip(axes,("large","medium"),("(a) 大偏置（±0.35 cm）","(b) 中等偏置（±0.25 cm）")):
        grid(ax);title(ax,heading)
        for sign,method,color,ls in styles:
            rows=[r for r in records if (r["group"],r["method"])==(group+"_"+sign,method)]
            ts=np.array([int(r["t"]) for r in rows])
            np.testing.assert_array_equal(ts,np.arange(50,608))
            prop=np.array([100*int(r["ever_by_t"])/int(r["n"]) for r in rows])
            assert all(int(r["n"])==500 for r in rows) and np.all(np.diff(prop)>=0)
            label=("正偏置" if sign=="positive" else "负偏置")+(r" ($\varepsilon=0.001$)" if method=="S001" else r" ($\varepsilon=0.01$)")
            ax.step(ts,prop,where="post",color=color,ls=ls,lw=1.45,label=label)
        ax.axvline(561,ls=":",lw=.75,color=GREY)
        ax.axhline(50,ls="--",lw=.65,color=GREY,zorder=0)
        ax.set(xlim=(50,607),ylim=(0,105),xticks=[50,200,350,500,607],yticks=[0,25,50,75,100])
        ax.set_xlabel(r"采样时刻 $t$")
    axes[0].set_ylabel("累计启用比例 / %")
    crossing_t=next(int(r["t"]) for r in records if r["group"]=="large_positive" and r["method"]=="S01"
                    and float(r["ever_by_t"])*100/500>=50)
    axes[0].annotate("中位等待 200 步\n（约 10 次触发量测）",xy=(crossing_t,50),xycoords="data",
                     xytext=(.97,.09),textcoords="axes fraction",ha="right",va="bottom",fontsize=6.8,
                     bbox=LABEL_BOX,arrowprops=dict(arrowstyle="->",color=INK,lw=.65))
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",ncol=4,frameon=False)
    save(fig,"risk")


def main():
    plt.rcParams.update({"font.family":["Times New Roman","SimHei"], "font.size":9,
                         "axes.labelsize":9.5, "xtick.labelsize":8.5, "ytick.labelsize":8.5,
                         "legend.fontsize":8.5, "xtick.direction":"out", "ytick.direction":"out",
                         "axes.edgecolor":"#334155", "axes.linewidth":.85, "axes.spines.top":False,
                         "axes.spines.right":False, "pdf.fonttype":42, "mathtext.fontset":"stix",
                         "svg.hashsalt":"fixed-direction-publication"})
    system()
    first_run()
    group_means()
    risk()


if __name__ == "__main__":
    main()
