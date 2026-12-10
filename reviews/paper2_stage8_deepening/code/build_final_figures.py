"""Draw the matrix of signal paths, paired first run and whole-stratum errors."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","matplotlib==3.11.2"]
# ///
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

BASE = Path(__file__).resolve().parents[1] / "submission_evidence/sibc_review"
DATA = BASE / "data"
FI = BASE.parent / "fi_final"
OUT = FI / "figures"
STYLE = {"NOM": ("#4D4D4D", "-", 1.1), "FI": ("#0055A4", "-", 1.6),
         "PC": ("#D95F02", "--", 1.2), "AF": ("#1B9E77", "-.", 1.2)}

def save(fig, name):
    OUT.mkdir(exist_ok=True)
    for extension in ("pdf", "svg", "png"):
        path = OUT / f"{name}.{extension}"
        metadata = {"Date": None} if extension=="svg" else {"CreationDate": None} if extension=="pdf" else {}
        fig.savefig(path, dpi=600, facecolor="white", metadata=metadata)
        if extension=="svg":
            lines = path.read_text(encoding="utf8").splitlines()
            path.write_text("\n".join(line.rstrip() for line in lines)+"\n",encoding="utf8",newline="\n")
    plt.close(fig)

def system():
    fig, ax = plt.subplots(figsize=(6.3, 2.10))
    fig.subplots_adjust(.008,.025,.992,.965)
    ax.set(xlim=(0,16), ylim=(0,5.05))
    ax.axis("off")
    ink = "#293640"
    def rect(x,y,w,h,fc,ec,lw=.9,ls="-"):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.01,rounding_size=.06",
                                    facecolor=fc,edgecolor=ec,linewidth=lw,linestyle=ls))
    def box(x,y,w,h,title,detail,face="white",edge=ink):
        rect(x,y,w,h,face,edge)
        ax.text(x+w/2,y+h*.66,title,ha="center",va="center",fontsize=8.5)
        ax.text(x+w/2,y+h*.27,detail,ha="center",va="center",fontsize=8.5)
    def path(*points,arrow=True):
        xs,ys=zip(*points)
        if not arrow:
            ax.plot(xs,ys,color=ink,lw=.85)
            return
        ax.plot(xs[:-1],ys[:-1],color=ink,lw=.85)
        ax.annotate("",points[-1],points[-2],arrowprops=dict(arrowstyle="-|>",lw=.85,
                    mutation_scale=8,color=ink,shrinkA=0,shrinkB=0))
    for x,w,name,col in ((.06,3.18,"传感端","#89929b"),(3.36,3.66,"传输链路","#ad8888"),(7.13,8.80,"远程接收端","#89929b")):
        rect(x,.13,w,3.55,"none",col,.75,(0,(3,2)))
        ax.text(x+w/2,3.38,name,ha="center",va="center",fontsize=9,fontweight="bold")
    box(.33,2.19,2.62,.80,"被控对象与传感器",r"$\mathbf{x}_t,\ y_t$")
    box(.33,.61,2.62,.88,"随机事件触发器",r"$y_t,c_t\mapsto\gamma_t$")
    path((1.42,2.17),(1.42,1.50))
    ax.text(1.61,1.83,r"$y_t$",va="center")
    box(3.60,1.60,3.17,1.02,"触发后恒定偏置",r"$z_t=y_t+b\,\mathbf{1}_{t\geq k}$","#FDF2F2","#C0392B")
    path((2.97,1.17),(3.20,1.17),(3.20,2.11),(3.58,2.11))
    ax.text(5.18,2.79,r"输入 $y_t$（$\gamma_t=1$）",ha="center",fontsize=8.5)
    path((2.96,.80),(3.18,.80),(3.18,.42),(7.36,.42),(7.36,2.11),arrow=False)
    ax.text(5.22,.53,r"触发指示变量 $\gamma_t$（未受篡改）",ha="center",fontsize=8)
    path((6.79,2.11),(7.36,2.11),arrow=False)
    ax.text(5.26,1.20,r"输出 $\gamma_t z_t$",ha="center",fontsize=8.5)
    ax.plot(7.36,2.11,"o",color=ink,ms=2.5)
    ax.text(9.96,1.62,r"历史观测信息集 $\mathcal{H}_t$",ha="center",fontsize=8.5)
    box(7.64,2.07,4.91,.94,"标称卡尔曼滤波器 (NOM)","触发与未触发条件更新","#F7F9FB")
    box(7.64,.39,4.91,.96,"固定幅值区间补偿器 (FI)","方向递推、区间端点与限幅补偿","#EEF5FC","#0055A4")
    path((7.36,2.11),(7.36,2.53),(7.63,2.53))
    path((7.36,2.11),(7.36,.88),(7.63,.88))
    path((8.05,3.02),(8.05,4.02),(.18,4.02),(.18,1.05),(.32,1.05))
    ax.text(4.5,4.32,r"触发参考值 $c_t=\mathbf{C}\mathbf{m}_t^-+r_t$",ha="center",va="center",fontsize=9)
    ax.plot(13.18,1.74,"o",mfc="white",mec=ink,ms=11)
    ax.text(13.18,1.74,r"$\Sigma$",ha="center",va="center",fontsize=8.5)
    path((12.56,2.53),(13.18,2.53),(13.18,1.96))
    path((12.56,.88),(13.18,.88),(13.18,1.52))
    ax.text(12.98,2.70,r"$+\mathbf{m}_t^M$",ha="center")
    ax.text(13.11,.56,r"$-\mathbf{a}_t$",ha="center")
    box(13.61,1.22,2.16,1.03,"补偿后状态估计",r"$m_t^R=m_t^M-a_t$")
    path((13.37,1.74),(13.60,1.74))
    save(fig,"system")

def first_run():
    r=np.genfromtxt(FI/"first.csv",delimiter=",",names=True)
    t=r["t"]
    action=np.column_stack((r["a1"],r["a2"]))
    diff=np.column_stack((r["eM1"]-r["eR1"],r["eM2"]-r["eR2"]))
    np.testing.assert_allclose(diff,action,atol=1e-14,rtol=0)
    size=np.abs(action).sum(axis=1)
    first=int(np.flatnonzero(size)[0])
    assert np.all(r["lower"]<=r["delta_risk"]+1e-12)
    assert np.all(r["delta_risk"][size>0]>0)
    fig,axes=plt.subplots(4,1,figsize=(6.3,3.98),sharex=True)
    fig.subplots_adjust(left=.146,right=.987,bottom=.115,top=.925,hspace=.30)
    for j,ax in enumerate(axes[:2],1):
        for method,key in (("NOM","eM"),("FI","eR")):
            color,ls,lw=STYLE[method]
            ax.plot(t,r[key+str(j)],ls,color=color,lw=lw,label=method)
        ax.set_ylabel(f"({chr(96+j)}) 液位 {j}\n误差 / cm",fontsize=8.5)
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",ncol=2,frameon=False)
    ax=axes[2]
    ax.plot(t,size,color=STYLE["FI"][0],lw=1.2)
    for when in (127,255,383,511):
        ax.axvline(when,ls=":",lw=.85,color=".5",zorder=0)
    ax.plot(t[r["sent"]>0],np.full(int(sum(r["sent"])),.04),"|",transform=ax.get_xaxis_transform(),color=".35",ms=5.5,mew=1.05)
    ax.plot(first,size[first],"v",ms=4,color="black")
    ax.annotate(f"首次补偿 {first}",(first,size[first]),xytext=(-69,11),textcoords="offset points",arrowprops=dict(arrowstyle="-",lw=.65),fontsize=8)
    ax.set_ylabel("(c) 补偿量\n1 范数 / cm",fontsize=8.5)
    ax=axes[3]
    ax.plot(t,r["delta_risk"],color="#0055A4",lw=1.4,label="实际条件改善")
    ax.plot(t,r["lower"],"--",color="#D95F02",lw=1.2,label="在线下界")
    ax.legend(loc="upper left",ncol=1,frameon=False,fontsize=8,handlelength=1.6)
    ax.set_ylabel("(d) 条件改善\n/ cm²",fontsize=8.5)
    ax.set(xlim=(0,607),xlabel="采样时刻 $t$")
    for ax in axes:
        ax.grid(axis="y",alpha=.25,linestyle=":")
    save(fig,"errors")

def group_means():
    fig,axes=plt.subplots(2,1,figsize=(6.3,2.96),sharex=True,sharey=True)
    fig.subplots_adjust(left=.13,right=.976,top=.875,bottom=.12,hspace=.25)
    for ax,case,label in zip(axes,("large_positive","large_negative"),("(a)  +0.35 cm","(b)  −0.35 cm")):
        rows=np.genfromtxt(DATA/(case+".csv"),delimiter=",",names=True)[50:562]
        for when in (127,255,383,511):
            ax.axvline(when,color=".57",lw=.7,ls="--",zorder=0)
            ax.text(when,.995,str(when),transform=ax.get_xaxis_transform(),ha="center",va="top",fontsize=8.5,color=".35")
        for method,(color,ls,width) in STYLE.items():
            values = np.genfromtxt(FI/(case+".csv"),delimiter=",",names=True)["FI"][50:562] if method=="FI" else rows[method]
            ax.plot(rows["t"],values,ls,color=color,lw=width,label=method,
                    marker="o" if method=="NOM" else None,markevery=32,ms=2.6,
                    mfc="white",mec=color,zorder=3 if method=="NOM" else 4)
        ax.plot(rows["t"][::32],rows["NOM"][::32],"o",mfc="white",mec=STYLE["NOM"][0],ms=2.6,zorder=5)
        ax.set_title(label,loc="left",fontsize=9,pad=2)
        ax.set(xlim=(50,561),ylim=(.030,.075))
        ax.grid(axis="y",color=".48",linewidth=.55,alpha=.25,linestyle=":")
    fig.supylabel("平均均方误差 / cm²",fontsize=10,x=.016)
    axes[-1].set_xlabel("采样时刻 $t$")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",frameon=False,ncol=4)
    for ax in axes:
        for text in ax.get_xticklabels()+ax.get_yticklabels():
            text.set_fontname("Times New Roman")
    save(fig,"means")

def main():
    plt.rcParams.update({"font.family":"Microsoft YaHei","font.size":9,
                         "xtick.direction":"in","ytick.direction":"in","axes.linewidth":.8,
                         "axes.spines.right":False,"axes.spines.top":False,"svg.hashsalt":"sibc",
                         "pdf.fonttype":42,"mathtext.fontset":"stix","axes.unicode_minus":False})
    system()
    first_run()
    group_means()

if __name__=="__main__":
    main()
