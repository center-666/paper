"""Plot the registered summaries from the stored CSV files."""
import os
os.environ["MPLBACKEND"] = "Agg"
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import font_manager
from run import CFG, HERE, read_csv

font = Path("C:/Windows/Fonts/msyh.ttc")
if font.exists():
    font_manager.fontManager.addfont(str(font))
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font)).get_name()
plt.rcParams.update({"axes.unicode_minus": False, "font.size": 9, "figure.dpi": 150})


def main():
    rows = read_csv(HERE / "CURVES.csv")
    names = ["NOM", "AF", "PC-long-0.01", "SIBC-0.001", "SIBC-0.01"]
    colors = ["#555555", "#2878a8", "#bf6c29", "#875e9c", "#c13838"]
    groups = CFG["groups"][1:]
    titles = ["正向大偏置 +0.35 cm", "负向大偏置 −0.35 cm", "正向中偏置 +0.25 cm", "负向中偏置 −0.25 cm"]
    series = {}
    for row in rows:
        if row["group"] in groups and row["method"] in names:
            series.setdefault((row["group"], row["method"]), []).append(float(row["mse"]))
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6.5), sharex=True, constrained_layout=True)
    for ax, group, title in zip(axes.flat, groups, titles):
        for name, color in zip(names, colors):
            values = np.asarray(series[group, name]).reshape(-1, 40).mean(axis=1)
            label = name.replace("PC-long-0.01", "PC（1% 长时域标定）").replace("SIBC-", "SIBC ε=")
            ax.plot(np.arange(len(values))*40+19.5, values, label=label, lw=1.4, color=color)
        ax.axvline(50, color="#777777", ls="--", lw=.8)
        ax.set_title(title)
        ax.grid(alpha=.2)
        ax.set_ylabel("平均 MSE / cm²")
        ax.set_xlabel("时刻 t")
    axes[0, 0].legend(fontsize=7, frameon=False, ncol=1)
    fig.savefig(HERE / "MSE_EVOLUTION.png", dpi=200)
    plt.close(fig)

    summaries = read_csv(HERE / "SUMMARY.csv")
    lookup = {(r["group"], r["window"], r["method"]): r for r in summaries}
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6.5), sharex=True, constrained_layout=True)
    windows = ["to_608", "to_1200", "to_2400"]
    for ax, group, title in zip(axes.flat, groups, titles):
        for name, color in zip(names[1:], colors[1:]):
            values = [float(lookup[group, w, name]["relative_mse_reduction_pct"]) for w in windows]
            label = name.replace("PC-long-0.01", "PC（1% 长时域标定）").replace("SIBC-", "SIBC ε=")
            ax.plot([608,1200,2400], values, marker="o", ms=3, lw=1.4, color=color, label=label)
        ax.set_title(title)
        ax.set_ylabel("相对 NOM 的 MSE 降幅 / %")
        ax.set_xlabel("累计时域终点")
        ax.set_xticks([608,1200,2400])
        ax.grid(alpha=.2)
    axes[0, 0].legend(fontsize=7, frameon=False)
    fig.savefig(HERE / "CUMULATIVE_PERFORMANCE.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
