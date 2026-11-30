"""Rebuild the v12 figures directly from frozen records."""
import csv
import json
import re
import shutil
from tempfile import gettempdir
from PIL import Image
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission_evidence/final_figures"
DATA = ROOT / "results/confirmation"
FI, HS, NOM, DRIFT = "#00468B", "#C0392B", "#555555", "#4A5568"
plt.rcParams.update({
    "font.family": ["SimSun", "Times New Roman"], "font.size": 8,
    "axes.labelsize": 9.5, "axes.titlesize": 9.5,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "mathtext.fontset": "stix", "font.serif": ["Times New Roman"],
    "pdf.fonttype": 42, "ps.fonttype": 42, "axes.unicode_minus": False,
    "axes.spines.top": True, "axes.spines.right": True,
    "axes.linewidth": .8, "axes.edgecolor": "#222222", "legend.frameon": False,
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
        fig.savefig(OUT / f"{stem}.{ext}", dpi=600, bbox_inches="tight", pad_inches=.18)
    # Check rendered text extents against the exported tight box and raster margins.
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    export_box=fig.get_tightbbox(renderer).padded(.18).transformed(fig.dpi_scale_trans)
    clipped=[]
    rendered_text=list(fig.texts)
    for axis in fig.axes:
        rendered_text.extend(axis.texts)
        if axis.axison:
            rendered_text.extend([axis.title,axis.xaxis.label,axis.yaxis.label])
            rendered_text.extend(axis.get_xticklabels()+axis.get_yticklabels())
    for legend in fig.legends:
        rendered_text.extend(legend.get_texts())
    for artist in rendered_text:
        if not artist.get_visible() or not artist.get_text().strip():
            continue
        bounds=artist.get_window_extent(renderer)
        if bounds.width and bounds.height and (
            bounds.x0<export_box.x0-1 or bounds.y0<export_box.y0-1
            or bounds.x1>export_box.x1+1 or bounds.y1>export_box.y1+1):
            clipped.append(artist.get_text())
    raster=np.asarray(Image.open(OUT/f"{stem}.png").convert("RGB"))
    assert not clipped,(stem,"text clipping",clipped)
    assert np.any(raster[:int(.25*len(raster)),:,:]<230),(stem,"empty upper region")
    assert np.all(raster[:2,:,:]>245),(stem,"ink touches top crop")
    validation=Path(gettempdir())/"paper2-v12-validation"
    validation.mkdir(exist_ok=True)
    (validation/f"{stem}_render_check.json").write_text(
        json.dumps({"text_bounds_inside_export":True,"upper_region_contains_content":True,
                    "top_edge_clear":True,"png_size":[int(raster.shape[1]),int(raster.shape[0])]}),
        encoding="utf8")
    plt.close(fig)

def table(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))

def record(group, index):
    return json.loads((DATA / f"{group}-{index:02}.json").read_text(encoding="utf8"))

def grid(ax):
    ax.tick_params(direction="in", top=True, right=True, length=3.5, width=.8)
    ax.grid(ls=":", lw=.6, color="#CCCCCC", alpha=.65)
    ax.set_axisbelow(True)

def architecture():
    fig = plt.figure(figsize=(7.0, 2.25))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 7), ylim=(0, 2.30))
    ax.axis("off")
    def box(x, y, width, label, edge=DRIFT, fill="#FFFFFF"):
        ax.add_patch(Rectangle((x-width/2, y-.25), width, .5, ec=edge, fc=fill, lw=.9,
                               linestyle="--" if edge == HS else "-"))
        ax.text(x, y, label, ha="center", va="center", fontsize=9, linespacing=1.16)
    def arrow(a, b):
        ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color=DRIFT, lw=1.1, shrinkA=0, shrinkB=0))
    for left,width,label in [(.03,2.36,"传感端"),(2.48,1.26,"开放无线信道"),(3.86,3.12,"远程接收端")]:
        ax.add_patch(Rectangle((left,.02),width,1.64,fc="none",ec="#B5BBC1",lw=.65,ls="--",zorder=0))
        ax.text(left+.08,1.62,label,fontsize=8,color="#555555",va="bottom")
    y = 1.23
    box(.51,y,.88,"被控对象\n状态与量测")
    box(1.75,y,1.17,"传感与触发\n"+r"本地量测 $y_t$")
    box(3.12,y,1.17,"上行量测通道\n发送后偏置",HS,"#FDF2F2")
    box(4.65,y,1.42,"名义状态估计器\n发送或静默更新")
    box(6.4,y,1.16,"补偿估计输出\n"+r"$\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$")
    box(4.65,.34,1.42,"本文区间法（FI）\n计算补偿量",FI,"#F0F6FA")
    for a,b in [(.95,1.165),(2.335,2.535),(3.705,3.94),(5.36,5.59),(5.73,5.82)]:
        arrow((a,y),(b,y))
    ax.add_patch(Ellipse((5.66,y),.14,.14,fc="white",ec=DRIFT,lw=1.1))
    ax.text(5.55,1.34,"+",ha="center",fontsize=8)
    ax.text(5.77,1.10,"−",ha="center",fontsize=8)
    ax.text(5.47,1.56,r"$\boldsymbol{m}_t^M$",ha="center",fontsize=9)
    ax.plot([4.65,4.65,1.75],[1.48,1.78,1.78],color=DRIFT,lw=1.1)
    arrow((1.75,1.78),(1.75,1.48))
    ax.text(3.2,1.95,r"共享预测中心 $c_t$",ha="center",fontsize=9)
    arrow((4.65,.98),(4.65,.59))
    ax.text(4.88,.76,"历史观测信息\n"+r"$(c_t,\gamma_t,\gamma_t z_t)$",ha="left",va="center",fontsize=8)
    ax.plot([5.36,5.66],[.34,.34],lw=1.1,color=DRIFT)
    arrow((5.66,.34),(5.66,1.16))
    ax.text(5.76,.72,r"$\boldsymbol{a}_t$",fontsize=9)
    save(fig,"architecture")

def dynamics():
    rows = table(ROOT/"submission_evidence/v5_figures/state_error_and_events.csv")
    rows = [row for row in rows if 508 <= int(row["t"]) <= 560]
    t = np.array([int(row["t"]) for row in rows])
    nom, hs, fi = [[float(row[k]) for row in rows] for k in ("M0_cm","M2_cm","M3_cm")]
    sent = t[[bool(int(row["sent"])) for row in rows]]
    fig = plt.figure(figsize=(7.0,3.65))
    fig.subplots_adjust(top=.86)
    layout = fig.add_gridspec(2,1,left=.12,right=.98,bottom=.14,top=.91,hspace=.95)
    top = layout[0].subgridspec(2,1,height_ratios=(6,1),hspace=.10)
    ax = fig.add_subplot(top[0])
    ax.plot(t,nom,color=NOM,lw=1.3,ls="-.",marker="^",ms=4.2,mfc="white",
            markevery=(0,3),label="名义估计器 NOM",zorder=2)
    ax.plot(t,hs,color=HS,lw=1.5,ls="--",marker="s",ms=4.0,mfc="white",
            markevery=(1,3),label="半空间法 HS",zorder=3)
    ax.plot(t,fi,color=FI,lw=1.9,marker="o",ms=3.8,markevery=(2,3),
            label="区间法 FI",zorder=4)
    ax.set(xlim=(508,560),ylim=(.06,.34),ylabel=r"$\|\boldsymbol{\delta}_t^+-\boldsymbol{a}_t\|_2\ /\ \mathrm{cm}$")
    ax.tick_params(axis="x",labelbottom=False)
    for event in (511,515):
        ax.axvline(event,color="#9AA2AA",ls="--",lw=.7)
    ax.text(511.3,.332,"511 同步更新",ha="left",va="top",fontsize=8,
            bbox=dict(fc="white",ec="none",pad=.8))
    ax.text(516,.07,"515 HS 失效退回 NOM",ha="left",va="bottom",fontsize=8)
    ax.legend(loc="lower center",bbox_to_anchor=(.5,1.02),ncol=3,borderaxespad=.3,frameon=False)

    grid(ax)
    strip = fig.add_subplot(top[1])
    strip.vlines(sent,0,.95,lw=1.4,color=DRIFT)
    strip.set(xlim=(508,560),ylim=(0,1),xticks=[510,520,530,540,550,560],
              yticks=[],xlabel=r"时刻 $t$")
    strip.tick_params(direction="in",top=True,right=True,length=3.5,width=.8)
    strip.text(-.07,.32,"发送",transform=strip.transAxes,ha="right",fontsize=8)

    strip.text(.5,-2.7,"(a)",transform=strip.transAxes,ha="center",va="top",fontsize=8)
    ax = fig.add_subplot(layout[1])
    mean = np.mean([np.maximum(np.array(record("strong_positive",i)["bounds"])[50:562,:2],0).cumsum(axis=0)
                    for i in range(20)],axis=0)
    assert np.all(mean[:255-50] == 0), "Pre-255 annotation must match the frozen records."
    ax.plot(range(50,562),mean[:,0],ls="--",lw=1.5,color=HS,marker="s",
            ms=3.2,mfc="white",markevery=25,label="HS")
    ax.plot(range(50,562),mean[:,1],lw=1.9,color=FI,marker="o",
            ms=3.0,markevery=25,label="FI")
    for update in (255,383,511):
        ax.axvline(update,color="#C5CBD1",ls="--",lw=.55,alpha=.6)
        ax.text(update,.98,str(update),transform=ax.get_xaxis_transform(),va="top",ha="center",fontsize=7,color="#777777")
    ax.set(xlim=(240,561),xticks=[250,300,350,400,450,500,550],xlabel=r"时刻 $t$",
           ylabel=r"平均累计改善下界 / cm$^2$")
    ax.text(.5,-.40,"(b)",transform=ax.transAxes,ha="center",va="top",fontsize=8)
    pre_update = ax.text(265,.113,r"$t<255$ 时两法未启动",ha="left",va="top",fontsize=8)
    ax.legend(loc="upper left",bbox_to_anchor=(.02,.78),ncol=2)
    grid(ax)
    # Reject overlap with the 255 update label before exporting.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    update_255 = next(item for item in ax.texts if item.get_text() == "255")
    a, b = pre_update.get_window_extent(renderer), update_255.get_window_extent(renderer)
    assert not a.overlaps(b), "Pre-255 annotation overlaps the update label."
    save(fig,"two_tank_dynamics")

def separation():
    fig, axes = plt.subplots(1,2,figsize=(7.0,2.35),sharey=True)
    fig.subplots_adjust(left=.085,right=.98,top=.94,bottom=.42,wspace=.16)
    for ax,(group,lo,hi,start,count) in zip(axes,[
        ("strong_positive",508,561,515,44),("strong_negative",380,404,386,15)]):
        source=record(group,0)
        t=np.arange(lo,hi+1)
        vals=np.asarray(source["bounds"])[t,:2]*1000
        ax.axvspan(start,start+count-1,color="#EEF3F8",alpha=.6,lw=0)
        for boundary in (start,start+count-1):
            ax.axvline(boundary,color="#ADB5BD",ls="--",lw=.65)
        ax.axhline(0,color=NOM,lw=.55)
        ax.plot(t,vals[:,1],"-o",color=FI,lw=1.6,ms=2.4,markevery=2,label="FI 下界")
        ax.plot(t,vals[:,0],"--",color=HS,lw=1.6,label="HS 下界")
        ax.axhline(.625,color="#D97706",ls=":",lw=1.35,label=r"有效阈值 $\eta$")
        sends=[v[0] for v in source["public"] if v[1] and lo<=v[0]<=hi]
        ax.scatter(sends,[30.2]*len(sends),marker="v",s=12,color=DRIFT,label="发送时刻")
        ax.set(xlim=(lo,hi),ylim=(-3.0,32),xlabel=r"时刻 $t$")
        ax.text(.5,-.35,"(a)" if start==515 else "(b)",transform=ax.transAxes,ha="center",va="top",fontsize=8)
        ax.text(.70,.66,f"第 {start} 时刻 HS 归零\nFI 连续有效 {count} 步",transform=ax.transAxes,
                ha="center",va="center",fontsize=7.5,bbox=dict(fc="white",ec="#CFD8DF",lw=.55,pad=2.6))
        grid(ax)
    axes[0].set_ylabel(r"改善下界 / $(10^{-3}\ \mathrm{cm}^2)$")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="lower center",bbox_to_anchor=(.53,.015),ncol=4)
    save(fig,"separation_bounds")

def decay():
    rows=table(ROOT/"robustness_exploration/drift_summary.csv")
    fig,axes=plt.subplots(1,2,figsize=(7.0,2.25),gridspec_kw={"width_ratios":[1.85,1.0],"wspace":.32})
    fig.subplots_adjust(left=.085,right=.98,bottom=.29,top=.94)
    counts=[]
    for method,style,color,label in [("M3","-o",FI,"静态 FI"),("M3_rho","--s",DRIFT,"漂移松弛 FI-d")]:
        series=sorted((int(v["scenario"][-2:]),float(v["useful_steps_mean"]),int(v["drift_window_violations"]))
                      for v in rows if v["method"]==method and v["group"]=="strong_positive" and v["scenario"].startswith("decay_"))
        decay_pct,steps,exceed=zip(*series)
        axes[0].plot(decay_pct,steps,style,color=color,lw=1.6,ms=3.5,
                     mfc=color if method=="M3" else "white",label=label)
        axes[0].annotate(f"{steps[-1]:.1f}",xy=(50,steps[-1]),xytext=(-3,12 if method=="M3" else -10),
                         textcoords="offset points",ha="right",fontsize=8,color=FI if method=="M3" else "#222222")
        counts.append(exceed[-1])
    ax=axes[0]
    ax.set(xlim=(-2,53),ylim=(10,48),xticks=[0,10,20,30,40,50],
           xlabel="偏置总衰减比例 / %",ylabel="平均有效补偿步数")
    ax.text(.5,-.39,"(a)",transform=ax.transAxes,ha="center",va="top",fontsize=8)
    ax.legend(loc="lower left")
    grid(ax)
    ax=axes[1]
    ax.bar(0,counts[0],width=.36,color="#D98880",edgecolor="#922B21",lw=1.0,hatch="///")
    if counts[1]==0:
        ax.hlines(0,.82,1.18,color=FI,lw=2.4,clip_on=False)
    for x,v in enumerate(counts):
        ax.text(x,v+1.2,f"{v} 次",ha="center",fontsize=8,color=HS if x==0 else FI)
    ax.set(xlim=(-.5,1.5),ylim=(0,34),xticks=[0,1],xticklabels=["静态 FI","FI-d"],ylabel="下界越界次数")
    ax.text(.5,-.39,"(b)",transform=ax.transAxes,ha="center",va="top",fontsize=8)
    grid(ax)
    save(fig,"decay_2panel")

if __name__ == "__main__":
    architecture()
    dynamics()
    # Figures 3 and 4 are frozen for this final pass; preserve their exact files.
    OUT.mkdir(exist_ok=True)
    for stem in ("separation_bounds", "decay_2panel"):
        for ext in ("pdf", "png"):
            shutil.copy2(ROOT / f"submission_evidence/v12_figures/{stem}.{ext}", OUT / f"{stem}.{ext}")
