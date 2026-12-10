"""Draw the matrix of signal paths, paired first run and whole-stratum errors."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","matplotlib==3.11.2"]
# ///
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

BASE = Path(__file__).resolve().parents[1] / "submission_evidence/sibc_review"
DATA = BASE / "data"
OUT = BASE / "figures"
STYLE = {"NOM": ("#62666b", "-"), "PC": ("#ae5617", "--"),
         "AF": ("#176443", "-."), "SIBC": ("#124981", "-")}

def save(fig, name):
    OUT.mkdir(exist_ok=True)
    for extension in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{extension}", dpi=320, facecolor="white")
    plt.close(fig)

def system():
    fig, ax = plt.subplots(figsize=(6.3, 2.5))
    fig.subplots_adjust(0,.01,1,.99)
    ax.set(xlim=(0,12), ylim=(0,4))
    ax.axis("off")
    def box(x,y,w,text):
        ax.add_patch(FancyBboxPatch((x,y),w,.64,boxstyle="round,pad=.02,rounding_size=.07",
                                    facecolor="#f6f8fa",edgecolor="#364955",linewidth=.9))
        ax.text(x+w/2,y+.32,text,ha="center",va="center",fontsize=9)
    def path(*points):
        xs,ys=zip(*points)
        ax.plot(xs[:-1],ys[:-1],color="#364955",lw=.9)
        ax.annotate("",points[-1],points[-2],arrowprops=dict(arrowstyle="-|>",lw=.9,
                    color="#364955",shrinkA=0,shrinkB=0))
    box(.05,1.65,1.35,"传感量测")
    box(1.94,1.65,1.42,"随机触发")
    box(4.0,1.65,1.52,"叠加偏置")
    box(6.13,1.65,1.35,"接收记录")
    box(8.05,2.39,1.65,"标称滤波")
    box(8.05,.82,1.65,"区间补偿律")
    box(10.35,1.65,1.58,"补偿估计")
    for start,end in ((1.42,1.92),(3.38,3.98),(5.54,6.11)):
        path((start,1.97),(end,1.97))
    ax.text(3.65,2.52,"发送量测",ha="center")
    ax.text(5.80,2.14,"$z_t$",ha="center")
    path((2.65,1.62),(2.65,.53),(6.80,.53),(6.80,1.62))
    ax.text(4.74,.12,"可信事件位 $\\gamma_t$",ha="center")
    path((7.50,1.97),(7.77,1.97),(7.77,2.71),(8.03,2.71))
    path((7.77,1.97),(7.77,1.14),(8.03,1.14))
    path((8.88,3.06),(8.88,3.54),(2.65,3.54),(2.65,2.32))
    ax.text(5.7,3.66,"标称预测生成的共享中心 $c_t$",ha="center")
    path((9.72,2.71),(11.14,2.71),(11.14,2.32))
    path((9.72,1.14),(11.14,1.14),(11.14,1.62))
    ax.text(10.40,2.85,"$m_t^M$",ha="center")
    ax.text(10.40,.72,"$-a_t$",ha="center")
    save(fig,"system")

def first_run():
    r=np.genfromtxt(DATA/"first.csv",delimiter=",",names=True)
    t=r["t"].astype(int)
    np.testing.assert_array_equal(t,np.arange(608))
    action=np.column_stack((r["a1"],r["a2"]))
    error_difference=np.column_stack((r["eM1"]-r["eR1"],r["eM2"]-r["eR2"]))
    np.testing.assert_allclose(error_difference,action,atol=1e-14,rtol=0)
    size=np.abs(action).sum(axis=1)
    first=int(np.flatnonzero(size)[0])
    decisions=json.loads((DATA/"first_queries.json").read_text())
    previous=next(row for row in decisions if row["t"]==first-1)
    assert first==256 and previous["hold"] and previous["accepted"]==[.025] and not r["sent"][first]
    window=np.arange(first-4,first+9)
    dim=1+int(np.argmax(np.abs(action[window]).max(axis=0)))
    assert dim==1
    fig,axes=plt.subplots(4,1,figsize=(6.3,6.25),
        gridspec_kw={"height_ratios":[1,1,.90,1.13]})
    fig.subplots_adjust(left=.12,right=.978,bottom=.075,top=.947,hspace=.48)
    def paired(ax,indices,j,markers=False):
        for method,col,ls,marker in (("NOM","eM","-", "o"),("SIBC","eR","--","s")):
            ax.plot(indices,r[col+str(j)][indices],ls,color=STYLE[method][0],lw=1.12,
                    marker=marker if markers else None,ms=3.4,fillstyle="none",label=method)
    for j,ax in enumerate(axes[:2],1):
        paired(ax,t,j)
        ax.set_ylabel(f"液位 {j} 误差 / cm")
        ax.set_xlim(0,607)
        ax.tick_params(labelbottom=False)
        ax.axvspan(window[0],window[-1],color="#f0d799",alpha=.45,zorder=-2)
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",ncol=2,frameon=False)
    ax=axes[2]
    ax.plot(t,size,color=STYLE["SIBC"][0],lw=1.12)
    ax.axvline(50,color="#853c25",lw=1,ls="-.")
    ax.text(54,.89,"偏置开始",transform=ax.get_xaxis_transform(),fontsize=8,va="top")
    for row in decisions:
        ax.axvline(row["t"],ls=":",lw=.95,color=".4")
    ax.text(128,.89,"检验",transform=ax.get_xaxis_transform(),fontsize=8,va="top")
    ax.plot(first,size[first],"v",ms=5,color="black")
    ax.annotate(f"首动 {first}",(first,size[first]),(first-88,.102),
                arrowprops=dict(arrowstyle="-",lw=.7),fontsize=8)
    events=t[r["sent"].astype(bool)]
    ax.plot(events,np.full(len(events),.008),"|",transform=ax.get_xaxis_transform(),color=".24",ms=4)
    ax.set(xlim=(0,607),ylabel=r"$\|a_t\|_1$ / cm",xlabel="采样索引 $t$")
    zoom=axes[3]
    paired(zoom,window,dim,True)
    zoom.axvline(first-1,ls=":",color=".5",lw=.9)
    zoom.axvline(first,ls="--",color=".4",lw=.7)
    zoom.set(xlim=(window[0]-.2,window[-1]+.2),xticks=np.unique(np.r_[window[::2],first-1]),
             ylabel=f"液位 {dim} 误差 / cm",xlabel="首次修正附近的采样索引 $t$")
    for ax,label in zip(axes,("(a) 第一维","(b) 第二维","(c) 输出修正","(a) 局部放大")):
        ax.set_title(label,loc="left",fontsize=9,pad=2)
        ax.grid(axis="y",color=".88",linewidth=.5)
    save(fig,"errors")

def group_means():
    fig,axes=plt.subplots(2,1,figsize=(6.3,4.30),sharex=True,sharey=True)
    fig.subplots_adjust(left=.13,right=.976,top=.875,bottom=.12,hspace=.25)
    for ax,case,label in zip(axes,("large_positive","large_negative"),("(a)  +0.35 cm","(b)  −0.35 cm")):
        rows=np.genfromtxt(DATA/(case+".csv"),delimiter=",",names=True)[50:562]
        for method,(color,ls) in STYLE.items():
            ax.plot(rows["t"],rows[method],ls,color=color,lw=1.2,label=method)
        ax.set_title(label,loc="left",fontsize=9,pad=2)
        ax.set_xlim(50,561)
        ax.grid(axis="y",color=".88",linewidth=.5)
    fig.supylabel("跨轨迹平均平方估计误差 / cm²",fontsize=10,x=.016)
    axes[-1].set_xlabel("采样索引 $t$")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",frameon=False,ncol=4)
    save(fig,"means")

def main():
    plt.rcParams.update({"font.family":"Microsoft YaHei","font.size":9,
                         "pdf.fonttype":42,"mathtext.fontset":"stix","axes.unicode_minus":False})
    system()
    first_run()
    group_means()

if __name__=="__main__":
    main()
