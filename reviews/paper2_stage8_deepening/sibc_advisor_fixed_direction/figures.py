"""Plot the frozen trajectory and the two full-stratum means."""
from pathlib import Path
import csv
from curve_data import means
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
OUT = HERE / "figures"
plt.rcParams.update({"font.family": "Microsoft YaHei", "font.size": 9,
                     "axes.unicode_minus": False, "mathtext.fontset": "stix"})
STYLES = {"NOM": ("#656565", "-"), "SIBC": ("#1767a3", "-"),
          "PC": ("#c36314", "--"), "AF": ("#235d42", "-.")}

def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / (name+".png"), dpi=350, bbox_inches="tight", pad_inches=.055)
    plt.close(fig)

def system():
    fig, ax = plt.subplots(figsize=(8, 2.5))
    ax.set(xlim=(0,12), ylim=(0,4))
    ax.axis("off")
    def box(x,y,w,label):
        ax.add_patch(FancyBboxPatch((x,y),w,.65,boxstyle="round,pad=.03",fc="white",ec=".25"))
        ax.text(x+w/2,y+.325,label,ha="center",va="center")
    def route(points):
        x,y=zip(*points)
        ax.plot(x[:-1],y[:-1],color=".25",lw=1)
        ax.annotate("",points[-1],points[-2],arrowprops=dict(arrowstyle="-|>",color=".25",shrinkA=0,shrinkB=1))
    box(.1,1.7,1.3,"过程与传感器")
    box(2,1.7,1.3,"随机触发")
    box(4.0,1.7,1.65,"发送载荷 + 偏置")
    box(6.45,1.7,1.25,"接收记录")
    box(8.4,2.45,1.55,"标称预测与更新")
    box(8.4,.8,1.55,"区间与补偿律")
    box(10.65,1.7,1.25,"补偿估计")
    for start,end in [(1.43,1.97),(3.33,3.97),(5.68,6.42)]:
        route([(start,2.025),(end,2.025)])
    route([(2.65,1.67),(2.65,.85),(7.075,.85),(7.075,1.67)])
    ax.text(4.85,.48,"可信事件位（发送或静默）",ha="center")
    route([(7.73,2.025),(8,2.025),(8,2.775),(8.37,2.775)])
    route([(8,2.025),(8,1.125),(8.37,1.125)])
    route([(9.18,3.13),(9.18,3.65),(2.65,3.65),(2.65,2.38)])
    ax.text(5.7,3.74,"共享预测中心 $c_t$",ha="center")
    route([(9.98,2.775),(11.275,2.775),(11.275,2.38)])
    route([(9.98,1.125),(11.275,1.125),(11.275,1.67)])
    ax.text(10.5,2.89,"$m_t^M$",ha="center")
    ax.text(10.5,.8,"$-a_t$",ha="center")
    save(fig,"system")

def results(frozen, replay, summary):
    data, _, sent, _ = replay(1,0,.35)
    np.testing.assert_allclose(data[:,:2]-data[:,2:4],data[:,4:6],rtol=0,atol=1e-14)
    amplitude=np.abs(data[:,4:6]).sum(axis=1)
    first=int(np.flatnonzero(amplitude)[0])
    fig,axes=plt.subplots(3,1,figsize=(7.2,4.3),sharex=True,layout="constrained")
    for j,ax in enumerate(axes[:2]):
        ax.plot(data[:,j],color=STYLES["NOM"][0],lw=1.1,label="NOM")
        ax.plot(data[:,2+j],color=STYLES["SIBC"][0],lw=.85,ls="--",label="SIBC")
        ax.set_ylabel(f"({chr(97+j)}) 液位 {j+1} 误差 / cm")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="outside upper center",ncol=2,frameon=False)
    ax=axes[2]
    ax.plot(amplitude,color=STYLES["SIBC"][0],lw=1)
    ax.axvline(50,color=".25",lw=.9,label="偏置起点")
    for i,t in enumerate((127,255,383,511)):
        ax.axvline(t,color=".35",ls=":",lw=.8,label="检验" if i==0 else None)
    ax.plot(first,amplitude[first],"v",color="black",ms=4,label=f"首次补偿 t={first}")
    ev=np.flatnonzero(sent)
    ax.plot(ev,np.full(len(ev),.035),"|",transform=ax.get_xaxis_transform(),ms=4,color=".35",label="发送")
    ax.legend(loc="upper left",ncol=2,fontsize=7,frameon=False)
    ax.set(xlim=(0,607),xlabel="采样时刻 $t$",ylabel="(c) 补偿量 $\\|a_t\\|_1$ / cm")
    save(fig,"errors")
    with (frozen/"curves.csv").open(encoding="utf8") as f:
        rows=list(csv.DictReader(f))
    fig,axes=plt.subplots(2,1,figsize=(7.2,3.45),sharex=True,sharey=True,layout="constrained")
    for ax,case,title in zip(axes,("large_positive","large_negative"),("+0.35 cm","−0.35 cm")):
        group=[r for r in rows if r["group"]==case and 50<=int(r["time"])<=561]
        assert [int(r["time"]) for r in group]==list(range(50,562))
        series=means(frozen,case,replay)
        for label,key in zip(STYLES,("NOM","SIBC","PC-window","Augmented")):
            values=series[key][50:562]
            np.testing.assert_allclose(values,[float(r[key]) for r in group],atol=1e-12,rtol=0)
            assert abs(np.mean(values)-summary[case,key]["mse"])<1e-9
            color,ls=STYLES[label]
            ax.plot(range(50,562),values,color=color,ls=ls,lw=1,label=label)
        ax.set(xlim=(50,561),ylabel="平方误差 / cm²",title=title)
    fig.legend(*axes[0].get_legend_handles_labels(),loc="outside upper center",ncol=4,frameon=False)
    axes[-1].set_xlabel("采样时刻 $t$")
    save(fig,"mse")
    return first
