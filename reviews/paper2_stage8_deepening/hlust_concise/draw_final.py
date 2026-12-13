# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","matplotlib==3.11.2"]
# ///
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, ConnectionPatch
from matplotlib.ticker import MaxNLocator

HERE=Path(__file__).resolve().parent
DATA=HERE.parent/"hlust_submission_20261213"/"data"
BLUE,RED,GREEN,GREY="#1F4E79","#C0502D","#2A7B6F","#7A7A7A"
plt.rcParams.update({"font.family":["Times New Roman","SimSun"],"mathtext.fontset":"stix",
    "font.size":8,"axes.labelsize":8.5,"axes.titlesize":8.5,
    "xtick.labelsize":7.7,"ytick.labelsize":7.7,"legend.fontsize":7.7,
    "axes.spines.top":False,"axes.spines.right":False,"axes.linewidth":.75,"axes.edgecolor":"#333333",
    "pdf.fonttype":42,"axes.unicode_minus":False,"xtick.direction":"in","ytick.direction":"in",
    "xtick.major.size":3.0,"ytick.major.size":3.0})

def save(fig,name):
    for label in fig.findobj(matplotlib.text.Text):
        if any("\u4e00"<=c<="\u9fff" for c in label.get_text()):
            label.set_fontfamily("SimSun")
    # Exact 6.5-inch export with tight bounding box and 0.05-inch padding.
    w,h=fig.get_size_inches()
    pad=.08 if name=="fig1_system" else .05
    marker=Rectangle((pad/w,pad/h),1-2*pad/w,1-2*pad/h,transform=fig.transFigure,
                     facecolor="none",edgecolor="none",linewidth=0)
    fig.add_artist(marker)
    for ext in ("pdf","png","svg"):
        fig.savefig(HERE/"figures"/f"{name}.{ext}",dpi=600,bbox_inches="tight",pad_inches=pad,bbox_extra_artists=[marker])
    plt.close(fig)

def system():
    fig=plt.figure(figsize=(6.5,2.50))
    ax=fig.add_axes([.015,.04,.97,.925])
    ax.set(xlim=(0,500),ylim=(0,198))
    ax.axis("off")
    def label(x,y,s,color="#26323b",size=8.4):
        ax.text(x,y,s,ha="center",va="center",color=color,fontsize=size,zorder=5)
    def line(points,color=GREY,arrow=True):
        ax.plot(*zip(*points),color=color,lw=.8,zorder=2)
        if arrow:
            ax.annotate("",points[-1],points[-2],arrowprops=dict(arrowstyle="-|>",
                color=color,lw=.8,mutation_scale=7,shrinkA=0,shrinkB=0),zorder=3)
    def box(x,y,w,h,labels,edge=GREY,fill="white",line_width=.85):
        ax.add_patch(Rectangle((x,y),w,h,fc=fill,ec=edge,lw=line_width,zorder=4))
        shifts=[0] if len(labels)==1 else [5.5,-5.5]
        for shift,s in zip(shifts,labels):
            label(x+w/2,y+h/2+shift,s,edge if edge!=GREY else "#26323b")
    for x,w,title in [(3,105,"传感端"),(117,132,"传输链路"),(258,239,"远程接收端")]:
        ax.add_patch(Rectangle((x,12),w,130,fc="#F8FAFC",ec="#A0AEC0",ls=(0,(3,3)),lw=.7))
        ax.text(x+5,134,title,va="center",fontsize=8.6,color="#26323b")
    box(11,24,89,30,["被估计过程与传感器",r"$\boldsymbol{x}_t,\ y_t$"])
    box(11,91,89,30,["随机事件触发器",r"$y_t,\ \hat y_t^-\mapsto\gamma_t$"])
    box(136,91,92,30,["恒定偏置攻击",r"$z_t=y_t+b\mathbf{1}_{\{t\geq k\}}$"],RED,"#FDF2F0",.85)
    box(298,91,127,30,["标称卡尔曼滤波器 (NOM)"])
    box(298,30,127,30,["安全区间偏置补偿器 (SIBC)","方向检验与最小投影补偿"],BLUE,"#EDF4FA",1.2)
    line([(55,54),(55,91)])
    label(65,74,r"$y_t$")
    line([(100,106),(136,106)])
    label(118,114,r"$y_t$")
    line([(228,106),(270,106)],arrow=False)
    label(247,114,r"$z_t$")
    line([(88,91),(88,73),(270,73)],arrow=False)
    label(179,64,r"可信触发标志 $\gamma_t$")
    line([(270,45),(270,106)],arrow=False)
    ax.plot(270,73,"o",ms=2.3,color=GREY)
    label(285,80,r"$\mathcal{H}_t$")
    line([(270,106),(298,106)])
    line([(270,45),(298,45)])
    line([(375,121),(375,151),(55,151),(55,121)],BLUE)
    label(217,162,r"可信下行反馈 $\hat y_t^-=\boldsymbol{C}\hat{\boldsymbol{x}}_t^-$",BLUE,9)
    line([(425,106),(452,106),(452,83)])
    line([(425,45),(452,45),(452,70)],BLUE)
    label(438,115,r"$\hat{\boldsymbol{x}}_t$")
    label(437,56,r"$\boldsymbol{a}_t$",BLUE)
    label(447,95,r"$+$",GREY,8)
    label(447,58,r"$-$",BLUE,8)
    ax.add_patch(Circle((452,76.5),6.5,fc="white",ec=GREY,lw=.8,zorder=4))
    label(452,76.5,r"$\Sigma$")
    line([(458.5,76.5),(491,76.5)])
    label(480,87,r"$\hat{\boldsymbol{x}}^c_t$",BLUE,9.5)
    save(fig,"fig1_system")

def example():
    with np.load(DATA/"representative.npz") as archive:
        x=archive["trace"][:601]
        first,nxt=int(archive["first"]),int(archive["next"])
    t=np.arange(len(x))
    sent=t[x[:,0].astype(bool)]
    assert 10<=nxt-first-1<=18 and not x[first+1:nxt,0].any()
    a=x[:,9:11]
    step=np.linalg.norm(a,axis=1)
    gain=1000*np.sum((2*x[:,5:7]-a)*a,axis=1)
    bound=1000*x[:,13]
    assert np.all(np.diff(step[first:nxt])<0) and (gain>=bound-1e-9).all()
    fig,axes=plt.subplots(2,2,figsize=(6.5,3.48),sharex=True)
    fig.subplots_adjust(left=.084,right=.975,top=.875,bottom=.13,wspace=.25,hspace=.54)
    for ax in axes.flat:
        ax.set_xlim(0,600)
        ax.set_xticks([0,150,300,450,600])
        ax.grid(axis="y",color="#D0D0D0",alpha=.45,lw=.5)
        ax.set_axisbelow(True)
        ax.axvspan(50,first,color=GREY,alpha=.11,lw=0)
        ax.yaxis.set_major_locator(MaxNLocator(4))
    for j,ax in enumerate(axes[0]):
        nominal_error=x[:,3+j]
        compensated_error=nominal_error-a[:,j]
        ax.plot(t,nominal_error,ls="--",lw=.65,alpha=.6,color=GREY,label="NOM")
        ax.plot(t,compensated_error,lw=.95,color=BLUE,label="SIBC")
        ax.fill_between(t[first:],nominal_error[first:],compensated_error[first:],color=BLUE,alpha=.18,lw=0)
        ax.set_title(f"({'ab'[j]}) 液位 {j+1} 估计误差 / cm",loc="left",fontsize=8.5)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc="upper center",ncol=2,
               frameon=False,bbox_to_anchor=(.5,.985))
    ax=axes[1,0]
    ax.plot(t,step,lw=1.35,color=BLUE)
    ax.set_title(r"(c) 补偿步长 $\lambda_t$ / cm",loc="left",fontsize=8.5)
    ax.plot(sent,np.full(len(sent),.018),"|",color="#303030",ms=2.4,
            transform=ax.get_xaxis_transform())
    ax.set_ylim(0,step.max()*1.14)
    ax.text(135,step.max()*1.12,"等待期",fontsize=7.5,color=GREY,ha="center",va="top")
    inset=ax.inset_axes([.115,.36,.20,.40],facecolor="white",zorder=5)
    sl=slice(first,nxt+1)
    inset.plot(t[sl],step[sl],color=BLUE,lw=.85)
    inset.plot([first,nxt],[step[first],step[nxt]],"o",ms=2.5,color=BLUE)
    inset.set_xticks([first,nxt])
    inset.tick_params(axis="x",labelsize=5.7,length=1.8,pad=1)
    inset.set_yticks([.05,.10,.15],labels=["0.05","0.10","0.15"])
    inset.set(xlim=(first-1,nxt+1),ylim=(.04,.16))
    inset.tick_params(axis="y",labelsize=6.0,length=1.6,pad=1)
    for spine in inset.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(.48)
        spine.set_color("#9ca3aa")
    ax.add_patch(Rectangle((first-1,.04),nxt-first+2,.12,fill=False,ec="#888888",lw=.55,ls="--"))
    for y,yfrac in ((.04,0),(.16,1)):
        ax.add_artist(ConnectionPatch((first-1,y),(1,yfrac),ax.transData,inset.transAxes,
                                     color="#888888",lw=.55,ls="--",zorder=3))
    ax=axes[1,1]
    ax.plot(t,gain,color=RED,lw=.95,label=r"离线 $\Delta_t$")
    ax.plot(t,bound,color=BLUE,lw=1.2,label=r"在线 $\|\boldsymbol{a}_t\|_2^2$")
    ax.fill_between(t,0,bound,color=BLUE,alpha=.16)
    ax.fill_between(t,bound,gain,where=gain>=bound,color=RED,alpha=.10)
    ax.set_title(r"(d) 条件改善量 / ($10^{-3}$ cm$^2$)",loc="left",fontsize=8.5)
    ax.set_ylim(0,gain.max()*1.38)
    ax.legend(loc="upper left",frameon=False,fontsize=7,ncol=1)
    ax.text(.985,.95,r"非零补偿：$\Delta_t\geq\|\boldsymbol{a}_t\|_2^2>0$",transform=ax.transAxes,
            ha="right",va="top",fontsize=6.9)
    for ax in axes[1]:
        ax.set_xlabel(r"采样时刻 $t$ / 步")
    save(fig,"fig2_mechanism")

def means():
    fig,axes=plt.subplots(1,2,figsize=(6.5,2.65),sharex=True,sharey=True)
    fig.subplots_adjust(left=.11,right=.97,bottom=.22,top=.70,wspace=.17)
    kernel=np.ones(15)
    for z,ax,panel in zip((2,4),axes,"ab"):
        data=np.genfromtxt(DATA/f"mean_Z{z}.csv",delimiter=",",names=True)[50:2000]
        ts=data["t"]-49
        assert np.array_equal(ts,np.arange(1,1951))
        for method,color,style in [("NOM",GREY,"--"),("PC",RED,":"),("AF",GREEN,"-."),
                                   ("SIBC",BLUE,"-")]:
            raw=data[method]*100
            smooth=np.convolve(raw,kernel,"same")/np.convolve(np.ones(len(raw)),kernel,"same")
            ax.plot(ts,raw,color=color,alpha=.20,lw=.55)
            width={"NOM":1.1,"PC":1.25,"AF":1.25,"SIBC":1.6}[method]
            ax.plot(ts,smooth,color=color,ls=style,lw=width,label=method)
        ax.set_title(rf"({panel}) $Z={z}$ cm$^{{-2}}$",loc="left",fontsize=8.5)
        ax.set_xlim(0,800)
        ax.set_xticks([0,200,400,600,800])
        ax.set_yticks([3.0,3.5,4.0,4.5,5.0,5.5])
        ax.set_ylim(2.8,5.65)
        ax.set_xlabel("攻击后步数")
        ax.set_axisbelow(True)
        ax.grid(axis="y",color="#D0D0D0",alpha=.45,lw=.5)
        summary=json.loads((DATA/"summary.json").read_text(encoding="utf8"))
        sibc=next(row for row in summary if row["phase"]=="fixed_attack" and row["Z"]==z and row["method"]=="SIBC")
        median=float(sibc["wait"])+1
        ax.axvline(median,color=BLUE,ls=":",lw=.5,alpha=.5)
        ax.text(median,5.61,"中位启动",fontsize=7.0,color=BLUE,ha="center",va="top",bbox=dict(fc="white",ec="none",pad=.3))
        ax.axvline(512,color="#777777",ls="--",lw=.5)
        ax.text(512,5.61,"评价窗口终点",fontsize=7.0,color="#555555",ha="center",va="top",bbox=dict(fc="white",ec="none",pad=.3))
        ax.tick_params(labelleft=True)
    axes[0].set_ylabel(r"平均 MSE / ($10^{-2}$ cm$^2$)")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",ncol=4,
               frameon=False,bbox_to_anchor=(.54,.96))
    save(fig,"fig3_mean_mse")

if __name__=="__main__":
    system()
    means()
