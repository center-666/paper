"""Render the fixed-direction submission figures at their final print size from frozen records."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","matplotlib==3.11.2"]
# ///
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle
from matplotlib.ticker import MultipleLocator
import numpy as np

EVIDENCE = Path(__file__).resolve().parents[1] / "submission_evidence"
DATA = EVIDENCE / "sibc_review/data"
OUT = EVIDENCE / "fixed_direction_final/figures"
WIDTH = 6.10
UPDATES = (127, 255, 383, 511)
BLUE, GREY, RED = "#00529B", "#7F8C8D", "#C0392B"
INK, GUIDE = "#475569", "#94A3B8"
LABEL_BOX = dict(fc="white", ec="none", alpha=.85, pad=1.2)


def save(fig, stem, **kwargs):
    OUT.mkdir(exist_ok=True)
    for ext, metadata in (("pdf", {"CreationDate": None}), ("svg", {"Date": None}), ("png", {})):
        path = OUT / f"{stem}.{ext}"
        fig.savefig(path, dpi=600, metadata=metadata, facecolor="white", **kwargs)
        if ext == "svg":
            lines = path.read_text(encoding="utf8").splitlines()
            path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf8", newline="\n")
    plt.close(fig)


def system():
    # Use typographic points so module clearance is measurable at print size.
    height, pad = 2.69, .15
    width_pt, height_pt = (WIDTH-2*pad)*72, (height-2*pad)*72
    fig = plt.figure(figsize=(WIDTH, height), dpi=144)
    ax = fig.add_axes((pad/WIDTH, pad/height, 1-2*pad/WIDTH, 1-2*pad/height))
    ax.set(xlim=(0, width_pt), ylim=(0, height_pt))
    ax.axis("off")
    modules = []
    labels = []
    zones = [(1, 94, "传感端"), (99, 189, "传输链路"), (195, 418, "远程接收端")]

    def label(x, y, txt, **kwargs):
        if "$" in txt and any("\u4e00" <= c <= "\u9fff" for c in txt):
            kwargs["fontfamily"] = "SimHei"
        item = ax.text(x, y, txt, ha="center", va="center", fontsize=8.5, **kwargs)
        labels.append(item)
        return item

    def module(x, y, width, title, detail, face="#F5F7FA", edge=INK):
        h = 28
        patch = FancyBboxPatch((x, y), width, h, boxstyle="round,pad=0.06,rounding_size=0.08",
                               fc=face, ec=edge, lw=.95, mutation_scale=5, zorder=2)
        ax.add_patch(patch)
        lines = [label(x+width/2, y+20, title), label(x+width/2, y+8, detail)]
        modules.append((patch, lines))

    def wire(points, arrow=True):
        points = np.array(points)
        if not arrow:
            ax.plot(*points.T, color=INK, lw=.85, zorder=1)
            return
        ax.plot(*points[:-1].T, color=INK, lw=.85, zorder=1)
        ax.annotate("", points[-1], points[-2], arrowprops=dict(arrowstyle="-|>", color=INK,
                    lw=.85, mutation_scale=7, shrinkA=0, shrinkB=.6), zorder=2)

    for left, right, title in zones:
        ax.add_patch(Rectangle((left, 1), right-left, 112, fill=False, ec=GUIDE, lw=.85,
                               ls=(0, (3, 2)), zorder=0))
        label((left+right)/2, 104, title)
    module(3.5, 13, 87, "被控对象与传感器", r"$\boldsymbol{x}_t,\ y_t$")
    module(3.5, 62, 87, "随机事件触发器", r"$y_t,c_t\mapsto\gamma_t$")
    wire([(47, 41.4), (47, 61.7)])
    label(54, 51, r"$y_t$")
    module(106, 58, 77, "触发后恒定偏置", r"$z_t=y_t+b\mathbf{1}_{\{t\geq k\}}$", "#FDECEC", RED)
    wire([(90.8, 72), (105.7, 72)])
    label(144, 93, r"$\gamma_t=1:\ y_t$")
    wire([(183.3, 72), (197.8, 72)], False)
    label(178, 93, r"$\gamma_t z_t$")
    wire([(79, 61.7), (79, 45.5), (197.8, 45.5)], False)
    wire([(197.8, 19), (197.8, 76)], False)
    label(144, 37, r"触发指示变量 $\gamma_t$")
    label(144, 24, "（未受篡改）")
    ax.plot(197.8, 45.5, "o", color=INK, ms=2.1)
    module(201, 62, 121, "标称卡尔曼滤波器 (NOM)", "触发与未触发条件更新")
    module(201, 5, 121, "固定方向区间补偿器", "SIBC · 端点投影与限幅", "#EBF3FB", BLUE)
    label(258, 47, r"历史观测信息集 $\mathcal{H}_t$")
    wire([(197.8, 76), (200.7, 76)])
    wire([(197.8, 19), (200.7, 19)])
    wire([(208, 90.3), (208, 124), (15, 124), (15, 90.3)])
    label(111.5, 136, r"触发参考值 $c_t=\boldsymbol{C}\hat{\boldsymbol{x}}_t^-+r_t$")
    wire([(322.3, 76), (327, 76), (327, 53)])
    wire([(322.3, 19), (327, 19), (327, 40)])
    label(338, 85, r"$+\hat{\boldsymbol{x}}_t$")
    label(339, 10, r"$-\boldsymbol{\delta}_t^{\mathrm{c}}$")
    ax.add_patch(Circle((327, 46.5), 6.3, ec=INK, fc="white", lw=.95))
    label(327, 46.5, r"$\Sigma$")
    wire([(333.5, 46.5), (339.4, 46.5)])
    module(339.7, 32.5, 75.5, "补偿后状态估计",
           r"$\hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\boldsymbol{\delta}_t^{\mathrm{c}}$")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for patch, pair in modules:
        box = patch.get_window_extent(renderer)
        for line in pair:
            bounds = line.get_window_extent(renderer)
            if box.width < 1.25*bounds.width or not box.contains(*bounds.min) or not box.contains(*bounds.max):
                raise ValueError(f"Module lacks clearance for {line.get_text()!r}: {box.width}, {bounds.width}, {box}, {bounds}")
    for index, item in enumerate(labels):
        bounds = item.get_window_extent(renderer)
        if any(bounds.overlaps(other.get_window_extent(renderer)) for other in labels[:index]):
            raise ValueError(f"Diagram labels overlap at {item.get_text()!r}")
    save(fig, "system", bbox_inches="tight", pad_inches=pad)


def grid(ax):
    ax.minorticks_on()
    ax.tick_params(which="major", length=3)
    ax.tick_params(which="minor", length=1.7)
    ax.grid(which="major", color="#CBD5E1", linestyle=":", linewidth=.6, alpha=.7)
    ax.set_axisbelow(True)


def endpoint_bounds(record, action):
    """Replay (4)–(6) using the archived event sequence, fixed directions and intervals."""
    plant = json.loads((EVIDENCE.parent/"config/plants.json").read_text(encoding="utf8"))["plants"]["industrial_two_tank"]
    A, Q, P = (np.asarray(plant[key], dtype=float) for key in ("A", "Q", "P0"))
    R, Z = float(plant["R"][0][0]), float(plant["Z"])
    queries = {q["t"]: q for q in json.loads((DATA/"first_queries.json").read_text(encoding="utf8"))}
    assert tuple(queries) == UPDATES and queries[255]["accepted"] == [.025] and queries[255]["hold"]
    response = np.empty((0,2))
    bounds = np.zeros(len(record))
    direction, intervals = None, None
    for t, sent in enumerate(record["sent"]):
        gain = P[:,0] / (P[0,0] + R + (0 if sent else 1/Z))
        update = np.eye(2)
        update[:,0] -= gain
        P = A @ (update @ P) @ A.T + Q
        P = (P+P.T)/2
        if sent:
            response = np.vstack((response, np.zeros(2)))
        response = (response @ A.T) @ update.T
        if sent:
            response += gain
        hold = False
        if t in queries:
            q = queries[t]
            direction = np.array(q["direction"]) if q["direction"] is not None else None
            intervals, hold = q["intervals"], q["hold"]
        correction = np.zeros(2)
        if intervals and not hold:
            keys = np.array(list(intervals), dtype=int)
            endpoints = np.array(list(intervals.values()))
            projection = response[keys] @ direction
            support = np.min(endpoints * projection[:,None])
            if support > 0:
                norm2 = direction @ direction
                step = min(support/norm2, 1/abs(direction).sum())
                correction = step*direction
                bounds[t] = step*(2*support-step*norm2)
        np.testing.assert_allclose(correction, action[t], atol=1e-14, rtol=0)
    return bounds


def first_run():
    r = np.genfromtxt(DATA/"first.csv", delimiter=",", names=True)
    t = r["t"]
    action = np.column_stack((r["a1"], r["a2"]))
    np.testing.assert_array_equal(t, np.arange(608))
    np.testing.assert_allclose(np.column_stack((r["eM1"]-r["eR1"], r["eM2"]-r["eR2"])),
                               action, atol=1e-14, rtol=0)
    size = np.abs(action).sum(axis=1)
    first = int(t[np.flatnonzero(size)[0]])
    lower = endpoint_bounds(r, action)
    assert np.all(r["delta_risk"] >= lower-1e-12)
    assert np.all(r["delta_risk"][size > 0] > 0)

    fig, axes = plt.subplots(4, 1, figsize=(WIDTH, 6.20), sharex=True,
                             gridspec_kw=dict(height_ratios=[1.15, 1.15, 1.05, 1.25]))
    fig.subplots_adjust(left=.145, right=.979, top=.928, bottom=.080, hspace=.28)
    for ax, tag in zip(axes, "abcd"):
        grid(ax)
        ax.text(-.145, 1.01, f"({tag})", transform=ax.transAxes, fontsize=9,
                va="bottom", ha="left")
    for j, ax in enumerate(axes[:2], 1):
        nominal, corrected = r[f"eM{j}"], r[f"eR{j}"]
        ax.fill_between(t, nominal, corrected, where=t>=first, fc=BLUE, alpha=.22, lw=0, zorder=1)
        ax.plot(t, nominal, c=GREY, lw=.95, zorder=2, label="NOM")
        ax.plot(t, corrected, c=BLUE, lw=1.35, zorder=4, label="SIBC")
        ax.axhline(0, c=GUIDE, ls=":", lw=.7)
        ax.margins(y=.08)
        ax.yaxis.set_major_locator(MultipleLocator(.25))
        ax.yaxis.set_minor_locator(MultipleLocator(.125))
        ax.set_ylabel(f"液位 {j} 误差 / cm")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2,
               frameon=False, bbox_to_anchor=(.55, .998))
    ax = axes[2]
    peak = size.max()
    ax.set_ylim(-.135*peak, 1.36*peak)
    ax.plot(t, size, c=BLUE, lw=1.3, zorder=3)
    ax.fill_between(t, 0, size, color=BLUE, alpha=.16, lw=0)
    ax.vlines(t[r["sent"]>0], 0, .08, transform=ax.get_xaxis_transform(), color=INK, lw=.8)
    ax.set_ylabel(r"$\|\boldsymbol{\delta}^{\mathrm{c}}_t\|_1$ / cm")
    for when in (50, *UPDATES):
        onset = when == 50
        ax.axvline(when, c=INK if onset else GUIDE, ls="-" if onset else "--", lw=.75)
        name = "偏置 50" if onset else str(when)
        ax.text(when, .98, name, ha="center", va="top", transform=ax.get_xaxis_transform(),
                fontsize=8.5, bbox=LABEL_BOX)
    ax.plot(first, size[first], "v", ms=4.7, color=RED, zorder=5)
    ax.annotate(f"首次补偿 {first}", xy=(first, size[first]), xytext=(first-86, .64*peak),
                ha="center", fontsize=8.5, bbox=LABEL_BOX,
                arrowprops=dict(arrowstyle="-", lw=.65, color=INK))
    ax = axes[3]
    actual, lower = 1000*r["delta_risk"], 1000*lower
    ax.fill_between(t, 0, lower, fc=BLUE, alpha=.20, lw=0, zorder=3)
    ax.plot(t, actual, c=RED, lw=1.25, zorder=4, label="实际条件改善")
    ax.plot(t, lower, c=BLUE, lw=1.25, zorder=3, label="在线下界")
    ax.set_ylim(-actual.max()*.04, actual.max()*1.52)
    ax.legend(loc="upper right", ncol=2, frameon=False)
    ax.set_ylabel("条件改善量\n/ 10⁻³ cm²")
    ax.set_xlim(0,608)
    ax.xaxis.set_major_locator(MultipleLocator(100))
    ax.xaxis.set_minor_locator(MultipleLocator(50))
    ax.set_xlabel("采样时刻 $t$", fontfamily="SimHei")
    save(fig, "errors")


def group_means():
    fig, axes = plt.subplots(2, 1, figsize=(WIDTH, 4.70), sharex=True, sharey=True)
    fig.subplots_adjust(left=.134, right=.978, top=.895, bottom=.101, hspace=.22)
    styles = dict(NOM=dict(color=GREY, lw=1., zorder=2),
                  SIBC=dict(color=BLUE, lw=1.65, marker="o", ms=3.6, markevery=45, mfc="white", mew=1.1, zorder=5),
                  PC=dict(color="#D95F02", ls="--", lw=1.2, marker="s", ms=3.4, markevery=50, zorder=3),
                  AF=dict(color="#1B9E77", ls="-.", lw=1.2, marker="^", ms=3.6, markevery=(25,50), zorder=4))
    extrema = []
    for ax, case, title in zip(axes, ("large_positive","large_negative"), ("(a)  +0.35 cm","(b)  −0.35 cm")):
        base = np.genfromtxt(DATA/(case+".csv"), delimiter=",", names=True)[50:562]
        t = base["t"]
        np.testing.assert_array_equal(t, np.arange(50,562))
        grid(ax)
        for key, style in styles.items():
            values = base[key]
            ax.plot(t, values, label=key, **style)
            extrema.extend([values.min(), values.max()])
        ax.fill_between(t, base["NOM"], base["SIBC"], color=BLUE, alpha=.13, lw=0, zorder=1)
        for when in UPDATES:
            ax.axvline(when, ls="--", lw=.75, c=GUIDE, zorder=0)
            ax.text(when, 1.018, str(when), transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=8.5, color=INK, bbox=LABEL_BOX)
        ax.set_title(title, loc="left", x=-.06, y=1.015, fontsize=9, pad=1)
        ax.yaxis.set_major_locator(MultipleLocator(.01))
        ax.yaxis.set_minor_locator(MultipleLocator(.005))
    span = max(extrema)-min(extrema)
    axes[0].set_ylim(min(extrema)-.06*span,max(extrema)+.06*span)
    axes[-1].set_xlim(50,561)
    axes[-1].xaxis.set_major_locator(MultipleLocator(50))
    axes[-1].xaxis.set_minor_locator(MultipleLocator(25))
    fig.supylabel("平均平方估计误差 / cm²", x=.012, fontsize=9.5)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(.56,1.01))
    axes[-1].set_xlabel("采样时刻 $t$", fontfamily="SimHei")
    save(fig, "means")


def main():
    plt.rcParams.update({"font.family":["Times New Roman","SimHei"], "font.size":9,
                         "axes.labelsize":9.5, "xtick.labelsize":8.5, "ytick.labelsize":8.5,
                         "legend.fontsize":9, "xtick.direction":"in", "ytick.direction":"in",
                         "axes.edgecolor":"#333333", "axes.linewidth":.8, "axes.spines.top":False,
                         "axes.spines.right":False, "pdf.fonttype":42, "mathtext.fontset":"stix",
                         "svg.hashsalt":"fixed-direction-publication"})
    system()
    first_run()
    group_means()


if __name__ == "__main__":
    main()
