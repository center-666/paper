from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission_evidence" / "v7_figures"
DATA = ROOT / "results" / "confirmation"
ROBUST = ROOT / "robustness_exploration"
BLUE, RED, BLACK, GREY = "#1F4E79", "#B23A2B", "#252525", "#A8ADB3"
plt.rcParams.update({
    "font.family": ["SimSun", "Microsoft YaHei", "DejaVu Sans"],
    "font.size": 8,
    "axes.titlesize": 9,
    "axes.labelsize": 8,
    "legend.fontsize": 7.5,
    "axes.linewidth": 0.7,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.unicode_minus": False,
})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{extension}", dpi=600, bbox_inches="tight", pad_inches=0.06,
                    facecolor="white", metadata={"Creator": "v7 manuscript figure reconstruction"})
    plt.close(fig)


def read_csv(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def read_json(path):
    return json.loads(path.read_text(encoding="utf8"))


def architecture():
    fig, ax = plt.subplots(figsize=(6.3, 2.05))
    ax.set(xlim=(0, 13.1), ylim=(0, 4.25))
    ax.axis("off")
    boxes = [
        (0.10, 2.05, 1.80, 0.82, "\u88ab\u63a7\u5bf9\u8c61", "\u72b6\u6001\u4e0e\u91cf\u6d4b"),
        (2.20, 2.05, 2.20, 0.82, "\u4f20\u611f\u4e0e\u89e6\u53d1", "\u672c\u5730\u91cf\u6d4b\u4e0e\u4e2d\u5fc3 $c_t$"),
        (4.70, 2.05, 2.00, 0.82, "\u4e0a\u884c\u91cf\u6d4b\u901a\u9053", "\u89e6\u53d1\u53d1\u9001\u540e\u52a0\u5165\u504f\u7f6e"),
        (7.00, 2.05, 2.00, 0.82, "\u540d\u4e49\u72b6\u6001\u4f30\u8ba1\u5668", "\u63a5\u6536\u91cf\u6d4b\u6216\u9759\u9ed8\u4fe1\u606f"),
        (10.10, 2.05, 2.75, 0.82, "\u8865\u507f\u540e\u4f30\u8ba1\u8f93\u51fa", "$m_t^R=m_t^M-a_t$"),
        (7.05, 0.35, 2.05, 0.78, "\u672c\u6587\u533a\u95f4\u6cd5\uff08FI\uff09", "\u8ba1\u7b97\u5b89\u5168\u8865\u507f\u91cf $a_t$"),
    ]
    for index, (x, y, w, h, title, detail) in enumerate(boxes):
        edge = RED if index == 2 else BLUE if index == 5 else BLACK
        fill = "#FDF1EF" if index == 2 else "#EDF3F8" if index == 5 else "#F5F6F7"
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fill, edgecolor=edge, linewidth=.9,
                               linestyle="--" if index == 2 else "-"))
        ax.text(x + w / 2, y + .54, title, ha="center", va="center", fontsize=7.4,
                weight="bold", color=edge)
        ax.text(x + w / 2, y + .22, detail, ha="center", va="center", fontsize=6.0)

    def arrow(start, end, color=BLACK, style="-"):
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=8,
                                     linewidth=.9, color=color, linestyle=style))

    y = 2.46
    arrow((1.90, y), (2.20, y))
    arrow((4.40, y), (4.70, y))
    arrow((6.70, y), (7.00, y), RED, "--")
    arrow((9.00, y), (9.45, y))
    ax.text(9.21, y + .34, "$m_t^M$", fontsize=7, ha="center",
            bbox={"facecolor": "white", "edgecolor": "none", "pad": .3})
    ax.add_patch(plt.Circle((9.65, y), .16, fill=False, color=BLACK, linewidth=.8))
    ax.text(9.65, y, "$-$", ha="center", va="center", fontsize=9)
    arrow((9.81, y), (10.10, y))

    ax.plot([8.00, 8.00, 3.30], [2.87, 3.56, 3.56], color=BLACK, linewidth=.8)
    arrow((3.30, 3.56), (3.30, 2.87))
    ax.text(5.65, 3.72, "\u4e0b\u884c\u5171\u4eab\u9884\u6d4b\u4e2d\u5fc3 $c_t$", fontsize=6.8, ha="center")

    ax.plot([9.10, 9.65], [.74, .74], color=BLACK, linewidth=.8)
    arrow((9.65, .74), (9.65, y - .16))
    ax.text(9.78, 1.60, "$a_t$", fontsize=7, bbox={"facecolor": "white", "edgecolor": "none", "pad": .3})
    ax.text(4.85, 1.38,
            "\u5386\u53f2\u89c2\u6d4b\u4fe1\u606f\uff1a$c_t,\\gamma_t,\\gamma_t z_t$",
            fontsize=6.2, ha="center")
    ax.text(.12, .08,
            "\u9759\u9ed8\u4e8b\u4ef6\u7531\u4f20\u611f\u7aef\u62a5\u544a\uff1b\u8865\u507f\u4ec5\u4f5c\u7528\u4e8e\u4f30\u8ba1\u8f93\u51fa\uff0c\u4e0d\u56de\u5199\u4e3b\u6ee4\u6ce2\u5668\u72b6\u6001\u3002",
            fontsize=6.0)
    save(fig, "architecture")


def two_tank():
    fig, axes = plt.subplots(2, 1, figsize=(6.3, 3.1), gridspec_kw={"height_ratios": [1.0, 1.05]}, layout="constrained")
    trace_rows = read_csv(ROOT / "submission_evidence" / "v6_figures" / "state_error_and_events.csv")
    trace = {int(row["t"]): row for row in trace_rows}
    t = np.arange(508, 561)
    nom = np.array([float(trace[i]["M0_cm"]) for i in t])
    hs = np.array([float(trace[i]["M2_cm"]) for i in t])
    fi = np.array([float(trace[i]["M3_cm"]) for i in t])
    ax = axes[0]
    ax.plot(t, nom, color=GREY, linewidth=3.2, alpha=.9, zorder=1, label="名义估计器（NOM）")
    ax.plot(t, hs, color=RED, linewidth=1.5, linestyle="--", zorder=2, label="半空间法（HS）")
    ax.plot(t, fi, color=BLUE, linewidth=2.0, zorder=3, label="区间法（FI）")
    mask = (t >= 515) & (t <= 558)
    ax.fill_between(t[mask], fi[mask], hs[mask], color=BLUE, alpha=.12, linewidth=0, zorder=0)
    ax.axvline(511, color=BLACK, linestyle=":", linewidth=.8)
    ax.axvline(515, color=BLACK, linestyle=":", linewidth=.8)
    ax.text(.02, .93, "515\u65f6\u523b\u65b0\u53d1\u5305\u540e\uff1aHS\u5f52\u96f6\uff0cFI\u6301\u7eed\u6709\u654844\u6b65",
            transform=ax.transAxes, ha="left", va="top", fontsize=6.2, color=BLUE,
            bbox={"facecolor": "white", "edgecolor": "#CCD2D8", "pad": 1.1})
    ax.set(xlim=(508, 560), ylabel="残余条件偏置范数 / cm")
    ax.set_title("(a) 有效补偿时窗内的残余偏置", loc="left")
    ax.legend(ncol=3, frameon=False, loc="upper right", fontsize=6.8)
    ax.grid(axis="y", alpha=.22, linestyle="--", linewidth=.5)
    ax.set_xticklabels([])
    # A narrow event strip below panel (a) shows transmission times without obscuring data.
    sent = np.array([bool(int(trace[i]["sent"])) for i in t])
    event_ax = ax.inset_axes([0, -.17, 1, .10])
    event_ax.imshow(sent[np.newaxis, :], aspect="auto", extent=(507.5, 560.5, 0, 1), cmap=matplotlib.colors.ListedColormap(["white", "#5D6670"]), interpolation="nearest")
    event_ax.set_xlim(508, 560)
    event_ax.set_yticks([])
    event_ax.set_xticks([])
    event_ax.set_frame_on(False)
    event_ax.text(508.2, .5, "发送事件", fontsize=5.8, va="center", bbox={"facecolor": "white", "edgecolor": "none", "pad": .1})

    # Average cumulative sum of per-time conditional improvement lower bounds over 20 frozen samples.
    sample_bounds = [read_json(DATA / f"strong_positive-{i:02d}.json")["bounds"] for i in range(20)]
    start, stop = 50, 562
    mean_hs = np.mean([np.cumsum([max(0.0, row[0]) for row in bounds[start:stop]]) for bounds in sample_bounds], axis=0)
    mean_fi = np.mean([np.cumsum([max(0.0, row[1]) for row in bounds[start:stop]]) for bounds in sample_bounds], axis=0)
    times = np.arange(start, stop)
    ax = axes[1]
    ax.plot(times, mean_hs, color=RED, linestyle="--", linewidth=1.5, label="HS")
    ax.plot(times, mean_fi, color=BLUE, linewidth=1.9, label="FI")
    ax.set(xlim=(50, 561), xlabel="时刻 $t$", ylabel="累计条件MSE改善下界均值 / cm$^2$")
    ax.set_title("(b) 20次正向大偏置蒙特卡洛仿真的平均累计下界", loc="left")
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="y", alpha=.22, linestyle="--", linewidth=.5)
    save(fig, "two_tank_dynamics")


def separation():
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.2), layout="constrained")
    for ax, group, title, sign in zip(axes, ("strong_positive", "strong_negative"),
                                     ("正向大偏置", "负向大偏置"), ("+", "−")):
        data = read_json(DATA / f"{group}-00.json")
        times = np.arange(50, 562)
        bounds = np.asarray(data["bounds"], dtype=float)[50:562] * 1000
        send_times = [int(item[0]) for item in data["public"] if item[1] and 50 <= item[0] < 562]
        ax.axhline(.625, color=BLACK, linestyle=":", linewidth=1.0, label="有效阈值 $\\eta$")
        ax.axhline(0, color="#D3D6D9", linewidth=.6)
        ax.plot(times, bounds[:, 0], color=RED, linestyle="--", linewidth=1.2, label="HS下界")
        ax.plot(times, bounds[:, 1], color=BLUE, linewidth=1.45, label="FI下界")
        for send_t in send_times:
            if send_t > 50:
                ax.scatter([send_t], [30.8], marker="v", s=10, color="#737B83", clip_on=True)
        if group == "strong_positive":
            ax.axvspan(515, 558, color=BLUE, alpha=.10, linewidth=0)
            ax.annotate("515时刻后：HS归零\nFI持续有效44步", xy=(536, 8), xytext=(526, 25),
                        arrowprops={"arrowstyle": "-", "lw": .6}, fontsize=6.1,
                        bbox={"facecolor": "white", "edgecolor": "#C4CBD1", "pad": 1.4})
        else:
            ax.axvspan(386, 400, color=BLUE, alpha=.10, linewidth=0)
            ax.annotate("386时刻后：HS归零\nFI持续有效15步", xy=(393, 5), xytext=(397, 25),
                        arrowprops={"arrowstyle": "-", "lw": .6}, fontsize=6.1,
                        bbox={"facecolor": "white", "edgecolor": "#C4CBD1", "pad": 1.4})
        ax.set(xlim=(50, 561), ylim=(-2.2, 32), xlabel="时刻 $t$", title=f"{title}（$b={sign}0.35$ cm）")
        ax.grid(axis="y", alpha=.2, linestyle="--", linewidth=.5)
        if ax is axes[0]:
            ax.set_ylabel("条件MSE改善下界 / ($10^{-3}$ cm$^2$)")
    axes[0].legend(frameon=False, ncol=1, loc="upper left", fontsize=6.2)
    save(fig, "separation_bounds")


def robustness():
    drift = read_csv(ROBUST / "drift_summary.csv")
    fig, ax = plt.subplots(figsize=(5.8, 2.5), layout="constrained")
    scenarios = ["decay_00", "decay_05", "decay_10", "decay_20", "decay_35", "decay_50"]
    decay_x = np.array([0, 5, 10, 20, 35, 50])
    selection = [row for row in drift if row["group"] == "strong_positive" and row["method"] in {"M3", "M3_rho"}]
    method_names = [
        ("M3", BLUE, "-", "\u9759\u6001\u533a\u95f4\u6cd5 FI"),
        ("M3_rho", GREY, "--", "\u6f02\u79fb\u677e\u5f1b\u533a\u95f4\u6cd5 FI-$\\rho$"),
    ]
    for method, color, style, name in method_names:
        rows = {row["scenario"]: row for row in selection if row["method"] == method}
        means = [float(rows[key]["useful_steps_mean"]) for key in scenarios]
        ax.plot(decay_x, means, color=color, linestyle=style, marker="o", markersize=3.5,
                linewidth=1.4, label=name, zorder=3)
    ax.set(xlim=(-2, 56), ylim=(0, 50), xticks=decay_x,
           xlabel="\u8bc4\u4f30\u7a97\u53e3\u5185\u504f\u7f6e\u8870\u51cf / %",
           ylabel="\u5e73\u5747\u6709\u6548\u8865\u507f\u6b65\u6570")
    ax.set_xlabel("\u8bc4\u4f30\u7a97\u53e3\u5185\u504f\u7f6e\u8870\u51cf / %", fontsize=8)
    ax.set_ylabel("\u5e73\u5747\u6709\u6548\u8865\u507f\u6b65\u6570", fontsize=8)
    ax.tick_params(axis="both", labelsize=7)
    ax.grid(axis="y", alpha=.22, linestyle="--", linewidth=.55)
    ax.legend(frameon=False, loc="lower left", fontsize=6.8, ncol=1)

    ax2 = ax.twinx()
    bar_x = [49.25, 51.0]
    bar_values = [28, 0]
    ax2.bar(bar_x, bar_values, width=.55, color=[RED, "#4E8B70"], alpha=.72, zorder=1)
    ax2.text(bar_x[0], 29, "28", ha="center", va="bottom", fontsize=7, color=RED)
    ax2.text(bar_x[1], .8, "0", ha="center", va="bottom", fontsize=7, color="#356B55")
    ax2.set(xlim=(-2, 56), ylim=(0, 35), ylabel="\u4e0b\u754c\u8d8a\u754c\u6b21\u6570")
    ax2.set_ylabel("\u4e0b\u754c\u8d8a\u754c\u6b21\u6570", fontsize=8)
    ax2.tick_params(axis="y", labelsize=7)
    ax.text(.98, .96,
            "\u504f\u7f6e\u8870\u51cf 50%\uff1a\u9759\u6001\u533a\u95f4\u6cd5 28 \u6b21\uff0c\u6f02\u79fb\u677e\u5f1b\u533a\u95f4\u6cd5 0 \u6b21",
            ha="right", va="top", fontsize=6.5, transform=ax.transAxes,
            bbox={"facecolor": "white", "edgecolor": "#C4CBD1", "pad": 2.0})
    save(fig, "decay_dual_axis")


if __name__ == "__main__":
    architecture()
    two_tank()
    separation()
    robustness()
