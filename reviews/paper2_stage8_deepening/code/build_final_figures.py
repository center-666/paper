# /// script
# dependencies = ["matplotlib>=3.8", "numpy>=1.26", "pillow>=10"]
# ///
"""Rebuild the final figures directly from frozen records."""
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
    sent_from_csv = t[[bool(int(row["sent"])) for row in rows]]
    source = record("strong_positive", 0)
    sent_from_record = np.array([item[0] for item in source["public"]
                                 if item[1] and 508 <= item[0] <= 560], dtype=int)
    assert np.array_equal(sent_from_csv, sent_from_record), "Figure send markers must match the frozen public record."

    sample_t = np.arange(508, 561)
    sample_bounds = np.asarray(source["bounds"])[508:561, :2] * 1000
    assert len(t) == len(sample_t) and np.array_equal(t, sample_t)
    eta = .625
    fig, axes = plt.subplots(2, 1, figsize=(7.0, 4.35), sharex=True,
                             gridspec_kw={"height_ratios": [1.05, 1.0], "hspace": .12})
    fig.subplots_adjust(left=.145, right=.985, top=.88, bottom=.13)
    ax_top, ax_bounds = axes

    ax_top.plot(t, nom, color="#9E9E9E", lw=2.0, label="名义估计器 NOM", zorder=2)
    key_indices = {int(np.where(t == event)[0][0]) for event in (511, 515)}
    hs_markers = sorted(set(range(1, len(t), 6)) | key_indices)
    ax_top.plot(t, hs, color="#C62828", lw=1.5, ls="--", marker="s", ms=4.0,
                mfc="white", markevery=hs_markers, label="半空间法 HS", zorder=3)
    ax_top.plot(t, fi, color="#1565C0", lw=2.0, marker="o", ms=3.5,
                markevery=4, label="区间法 FI", zorder=4)
    for event in sent_from_record:
        ax_top.axvline(event, color="#9AA2AA", ls=":", lw=.7, alpha=.45, zorder=1)
        ax_bounds.axvline(event, color="#9AA2AA", ls=":", lw=.7, alpha=.45, zorder=1)
    ax_top.scatter(sent_from_record, np.full(len(sent_from_record), .98), marker="v",
                   s=22, color="#4A5568", transform=ax_top.get_xaxis_transform(),
                   clip_on=False, label="发送时刻", zorder=6)
    ax_top.set(xlim=(508, 560), ylim=(.12, .33),
               ylabel=r"$\|\boldsymbol{\delta}_t^+-\boldsymbol{a}_t\|_2\ /\ \mathrm{cm}$")
    ax_top.tick_params(axis="x", labelbottom=False)
    ax_top.axvline(511, color="#56616D", ls="--", lw=.8, alpha=.8, zorder=1)
    ax_top.annotate("511：方向约束更新", xy=(511, fi[511-508]), xytext=(512.5, .315),
                    arrowprops=dict(arrowstyle="->", lw=.75, color="#56616D"),
                    fontsize=7.5, ha="left", va="center",
                    bbox=dict(facecolor="white", edgecolor="none", alpha=.88, pad=1.2))
    ax_top.legend(loc="lower center", bbox_to_anchor=(.5, 1.02), ncol=4,
                  columnspacing=1.2, handlelength=2.0, frameon=False)
    ax_top.text(.5, .025, "(a)", transform=ax_top.transAxes, ha="center", va="bottom",
                fontsize=8, color="#333333")
    grid(ax_top)

    start, end = 515, 558
    ax_bounds.axvspan(start, end, color="#DCEAF5", alpha=.48, lw=0, zorder=0)
    ax_bounds.axhline(0, color="#333333", lw=.7, zorder=2)
    ax_bounds.plot(sample_t, sample_bounds[:, 0], color="#C62828", ls="--", lw=1.6,
                   label="半空间法 HS", zorder=3)
    ax_bounds.plot(sample_t, sample_bounds[:, 1], color="#1565C0", lw=1.9, marker="o",
                   ms=3.2, markevery=3, label="区间法 FI", zorder=4)
    ax_bounds.axhline(eta, color="#D97706", ls=":", lw=1.8,
                      label=r"有效阈值 $\eta=0.625$", zorder=5)
    ax_bounds.axvline(511, color="#56616D", ls="--", lw=.8, alpha=.8, zorder=1)
    ax_bounds.annotate("515 后 HS 下界归零", xy=(515, sample_bounds[515-508, 0]),
                       xytext=(519, 5.0), arrowprops=dict(arrowstyle="->", lw=.75, color="#56616D"),
                       fontsize=7.5, ha="left", va="center",
                       bbox=dict(facecolor="white", edgecolor="none", alpha=.90, pad=1.2))
    ax_bounds.text(553.5, 1.25, r"$\eta=0.625$", color="#B85C00", fontsize=7.5,
                   ha="right", va="bottom", bbox=dict(facecolor="white", edgecolor="none", pad=.7))
    ax_bounds.text(526.5, 22.0, "FI 连续有效 44 步", color="#315C7D", fontsize=7.5,
                   ha="center", va="center", bbox=dict(facecolor="white", edgecolor="none", alpha=.82, pad=1.0))
    ax_bounds.set(xlim=(508, 560), ylim=(-2.5, 29),
                  xticks=[510, 520, 530, 540, 550, 560],
                  xlabel=r"时刻 $t$",
                  ylabel=r"条件 MSE 改善下界 / $(10^{-3}\ \mathrm{cm}^2)$")
    ax_bounds.legend(loc="upper right", ncol=2, frameon=False, columnspacing=1.0)
    ax_bounds.text(.5, .025, "(b)", transform=ax_bounds.transAxes, ha="center", va="bottom",
                   fontsize=8, color="#333333")
    grid(ax_bounds)
    save(fig, "two_tank_dynamics")


def mean_cumulative_gain():
    records = [record("strong_positive", index) for index in range(20)]
    cumulative = [np.maximum(np.asarray(item["bounds"])[50:562, :2], 0).cumsum(axis=0)
                  for item in records]
    mean = np.mean(cumulative, axis=0)
    time = np.arange(50, 562)
    assert np.all(mean[:255-50] == 0), "Pre-255 values in the frozen records must remain zero."

    fig, ax = plt.subplots(figsize=(7.0, 2.8))
    fig.subplots_adjust(left=.13, right=.985, top=.91, bottom=.22)
    ax.plot(time, mean[:, 0], ls="--", lw=1.6, color="#C62828", marker="s",
            ms=3.0, mfc="white", markevery=28, label="半空间法 HS")
    ax.plot(time, mean[:, 1], lw=2.0, color="#1565C0", marker="o",
            ms=3.0, markevery=28, label="区间法 FI")
    for update in (255, 383, 511):
        ax.axvline(update, color="#AEB7C0", ls="--", lw=.75, alpha=.75, zorder=1)
        ax.text(update, .98, str(update), transform=ax.get_xaxis_transform(),
                va="top", ha="center", fontsize=7.5, color="#59636E",
                bbox=dict(facecolor="white", edgecolor="none", pad=.4))
    ax.set(xlim=(240, 561), xticks=[250, 300, 350, 400, 450, 500, 550],
           xlabel=r"时刻 $t$", ylabel=r"平均累计条件 MSE 改善下界 / $\mathrm{cm}^2$")
    pre_update = ax.text(265, .06, r"$t<255$：两法未启动", ha="left", va="bottom",
                         fontsize=7.5, bbox=dict(facecolor="white", edgecolor="none", pad=.8))
    ax.legend(loc="upper left", ncol=2, frameon=False)
    grid(ax)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    update_255 = next(item for item in ax.texts if item.get_text() == "255")
    assert not pre_update.get_window_extent(renderer).overlaps(update_255.get_window_extent(renderer)), \
        "The pre-update annotation must not overlap the 255 label."
    save(fig, "mean_cumulative_gain")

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
    from final_architecture import draw
    draw(save)
    dynamics()
    mean_cumulative_gain()
    decay()
    for stale in (OUT / "separation_bounds.pdf", OUT / "separation_bounds.png"):
        stale.unlink(missing_ok=True)
