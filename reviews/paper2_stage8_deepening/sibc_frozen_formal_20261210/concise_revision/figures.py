from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
HERE=Path(__file__).resolve().parent
OUT=HERE/"figures"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.family":["Microsoft YaHei"],"axes.unicode_minus":False,"font.size":9,"mathtext.fontset":"stix"})
def save(fig,name):
    fig.savefig(OUT/(name+".png"),dpi=350,bbox_inches="tight",pad_inches=.04)
    plt.close(fig)
def system():
    fig,ax=plt.subplots(figsize=(8.4,2.6))
    ax.set(xlim=(0,10),ylim=(0,3.25));ax.axis("off")
    def box(x,y,w,h,label):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.02",fc="white",ec=".25",lw=.9))
        ax.text(x+w/2,y+h/2,label,ha="center",va="center",fontsize=8.5)
    def arrow(a,b):
        ax.annotate("",b,a,arrowprops={"arrowstyle":"-|>","lw":1,"color":".25","shrinkA":0,"shrinkB":0})
    box(.05,1.65,1.25,.7,"过程与传感器")
    box(1.85,1.65,1.3,.7,"随机触发")
    box(3.8,1.65,1.45,.7,"载荷转换\n持续偏置")
    box(6.2,1.65,1.35,.7,"标称估计器")
    box(6.2,.15,1.35,.8,"参数区间\n限幅补偿")
    box(8.7,1.65,1.15,.7,"补偿估计")
    for a,b in [(1.32,1.82),(3.17,3.78),(5.27,6.18),(7.57,8.67)]:arrow((a,2),(b,2))
    ax.text(1.56,2.13,"$y_t$",ha="center");ax.text(3.48,2.15,"发送时",ha="center",fontsize=7)
    ax.text(5.72,2.13,"$z_t$",ha="center");ax.text(8.1,2.13,"$m_t^M$",ha="center")
    ax.plot([5.62,5.62],[2,.55],color=".25",lw=1);arrow((5.62,.55),(6.18,.55))
    ax.text(4.25,.28,"接收历史（含静默）",fontsize=8)
    ax.plot([7.57,9.27],[.55,.55],color=".25",lw=1);arrow((9.27,.55),(9.27,1.63))
    ax.text(8.45,.7,"$-a_t$")
    ax.plot([6.87,6.87,2.48],[2.37,2.92,2.92],color=".25",lw=1);arrow((2.48,2.92),(2.48,2.37))
    ax.text(4.65,3.0,"共享预测中心 $c_t$",ha="center",fontsize=8)
    save(fig,"system")
def results():
    base=HERE.parent/"results/representative.npz"
    with np.load(base) as b,np.load(HERE/"replays/large_positive/chunk_0000.npz") as a:
        x=b["states"]; est=b["estimates"]; ev=np.flatnonzero(b["events"])
        v=a["data"][0]
        np.testing.assert_allclose(est[:,0]-x,v[:,:2],atol=1e-12)
        first=np.flatnonzero(np.any(v[:,4:6]!=0,axis=1))
        errors=[est[:,j]-x for j in (0,2,3)]+[v[:,2:4]]
    styles=[("NOM","-","0.62"),("PC","--","#385d87"),("AF",":","#884926"),("SIBC","-.","0.12")]
    fig,axes=plt.subplots(2,1,figsize=(7.3,3.6),sharex=True,layout="constrained")
    for j,ax in enumerate(axes):
        for err,(lab,ls,c) in zip(errors,styles):
            ax.plot(err[:,j],ls,lw=.85,color=c,label=lab)
        ax.axhline(0,color=".75",lw=.5)
        ax.axvline(50,lw=.8,color=".25")
        for q in (127,255,383,511):ax.axvline(q,lw=.6,ls=":",color=".4")
        if first.size:ax.plot(first[0],.96,"v",transform=ax.get_xaxis_transform(),color="black",ms=5)
        ax.plot(ev,np.full(len(ev),.02),"|",transform=ax.get_xaxis_transform(),color=".4",ms=4)
        ax.set_ylabel(f"状态 {j+1} 误差 / cm");ax.set_xlim(0,607)
    fig.legend(*axes[0].get_legend_handles_labels(),loc="outside upper center",ncol=4,frameon=False)
    axes[-1].set_xlabel("采样时刻 $t$");save(fig,"errors")
    with (HERE/"curves.csv").open(encoding="utf8") as f: rows=list(csv.DictReader(f))
    fig,axes=plt.subplots(2,1,figsize=(7.3,3.6),sharex=True,sharey=True,layout="constrained")
    for ax,case,title in zip(axes,("large_positive","large_negative"),("+0.35 cm","−0.35 cm")):
        sub=[r for r in rows if r["group"]==case and 50<=int(r["time"])<=561]
        for k,(lab,ls,c) in zip(("NOM","PC-window","Augmented","SIBC"),styles):
            ax.plot([int(r["time"]) for r in sub],[float(r[k]) for r in sub],ls,color=c,lw=1,label=lab)
        ax.set_title(f"载荷偏置 {title}",fontsize=9);ax.set_ylabel("MSE / cm²")
    axes[-1].set_xlim(50,561);axes[-1].set_xlabel("采样时刻 $t$")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="outside upper center",ncol=4,frameon=False)
    save(fig,"mse")
    print("Representative first action",first[:1])
if __name__=="__main__":
    system();results()
