# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","matplotlib==3.11.2"]
# ///
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.ticker import MaxNLocator

HERE=Path(__file__).resolve().parent
DATA=HERE/"data"
BLUE,RED,GREEN,GREY="#1F4E79","#C0502D","#2A7B6F","#6E6E6E"
plt.rcParams.update({"font.family":["Times New Roman","SimSun"],"mathtext.fontset":"stix",
    "font.size":9,"axes.spines.top":False,"axes.spines.right":False,"axes.linewidth":.6,
    "pdf.fonttype":42,"axes.unicode_minus":False,"xtick.direction":"out","ytick.direction":"out"})

def save(fig,name):
    for label in fig.findobj(matplotlib.text.Text):
        if any("\u4e00"<=c<="\u9fff" for c in label.get_text()):
            label.set_fontfamily("SimSun")
    for ext in ("pdf","png","svg"):
        fig.savefig(HERE/"figures"/f"{name}.{ext}",dpi=600)
    plt.close(fig)

def system():
    fig=plt.figure(figsize=(7.1,2.54))
    ax=fig.add_axes([.015,.04,.97,.925])
    ax.set(xlim=(0,500),ylim=(0,171))
    ax.axis("off")
    def label(x,y,s,color="#26323b",size=8.4):
        ax.text(x,y,s,ha="center",va="center",color=color,fontsize=size,zorder=5)
    def line(points,color=GREY,arrow=True):
        ax.plot(*zip(*points),color=color,lw=.8,zorder=2)
        if arrow:
            ax.annotate("",points[-1],points[-2],arrowprops=dict(arrowstyle="-|>",
                color=color,lw=.8,mutation_scale=7,shrinkA=0,shrinkB=0),zorder=3)
    def box(x,y,w,h,labels,edge=GREY,fill="white"):
        ax.add_patch(Rectangle((x,y),w,h,fc=fill,ec=edge,lw=.85,zorder=4))
        shifts=[0] if len(labels)==1 else [5.5,-5.5]
        for shift,s in zip(shifts,labels):
            label(x+w/2,y+h/2+shift,s,edge if edge!=GREY else "#26323b")
    for x,w,title in [(3,105,"传感端"),(117,132,"传输链路"),(258,239,"远程接收端")]:
        ax.add_patch(Rectangle((x,12),w,130,fc="#FAFAFA",ec="#aaa",ls=(0,(3,3)),lw=.65))
        ax.text(x+5,134,title,va="center",fontsize=8.6,color="#26323b")
    box(11,24,89,30,["被估计过程与传感器",r"$\boldsymbol{x}_t,\ y_t$"])
    box(11,91,89,30,["随机事件触发器",r"$y_t,\ \hat y_t^-\mapsto\gamma_t$"])
    box(136,91,92,30,["恒定偏置攻击",r"$z_t=y_t+b\mathbf{1}_{\{t\geq k\}}$"],RED,"#FCF3EE")
    box(298,91,127,30,["标称卡尔曼滤波器 (NOM)"])
    box(298,30,127,30,["攻击幅值区间补偿器 (SIBC)","方向检验与最小投影补偿"],BLUE,"#EDF3F7")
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
    label(437,56,r"$-\boldsymbol{a}_t$",BLUE)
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
    fig,axes=plt.subplots(2,2,figsize=(7.1,3.80),sharex=True)
    fig.subplots_adjust(left=.084,right=.975,top=.875,bottom=.13,wspace=.25,hspace=.54)
    for ax in axes.flat:
        ax.set_xlim(0,600)
        ax.set_xticks([0,150,300,450,600])
        ax.grid(axis="y",alpha=.25,lw=.45)
        ax.set_axisbelow(True)
        ax.axvspan(50,first,color=GREY,alpha=.11,lw=0)
        ax.yaxis.set_major_locator(MaxNLocator(4))
    for j,ax in enumerate(axes[0]):
        ax.plot(t,x[:,3+j],ls="--",lw=.75,color=GREY,label="NOM")
        ax.plot(t,x[:,3+j]-a[:,j],lw=1.05,color=BLUE,label="SIBC")
        ax.set_title(f"({'ab'[j]}) 液位 {j+1} 估计误差 / cm",loc="left",fontsize=9)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc="upper center",ncol=2,
               frameon=False,bbox_to_anchor=(.5,.985))
    ax=axes[1,0]
    ax.plot(t,step,lw=1.35,color=BLUE)
    ax.set_title(r"(c) 补偿步长 $\lambda_t$ / cm",loc="left",fontsize=9)
    ax.plot(sent,np.full(len(sent),.018),"|",color="#303030",ms=2.4,
            transform=ax.get_xaxis_transform())
    ax.set_ylim(0,step.max()*1.14)
    inset=ax.inset_axes([.045,.50,.30,.43],facecolor="white")
    sl=slice(first,nxt+1)
    inset.plot(t[sl],step[sl],color=BLUE,lw=.85)
    inset.scatter([first,nxt],[step[first],step[nxt]],s=4,color=BLUE)
    inset.set_xticks([first,nxt])
    inset.tick_params(axis="x",labelsize=5.7,length=1.8,pad=1)
    inset.set_yticks([])
    inset.margins(x=.10,y=.26)
    for spine in inset.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(.48)
        spine.set_color("#9ca3aa")
    ax=axes[1,1]
    ax.plot(t,gain,color=RED,lw=.95,label=r"离线 $\Delta_t$")
    ax.plot(t,bound,color=BLUE,lw=1.2,label=r"在线 $\|\boldsymbol{a}_t\|_2^2$")
    ax.fill_between(t,0,bound,color=BLUE,alpha=.14)
    ax.set_title(r"(d) 条件改善量 / ($10^{-3}$ cm$^2$)",loc="left",fontsize=9)
    ax.set_ylim(0,gain.max()*1.38)
    ax.legend(loc="upper left",frameon=False,fontsize=7,ncol=1)
    ax.text(.985,.95,r"非零补偿：$\Delta_t\geq\|\boldsymbol{a}_t\|_2^2>0$",transform=ax.transAxes,
            ha="right",va="top",fontsize=6.9)
    for ax in axes[1]:
        ax.set_xlabel(r"采样时刻 $t$ / 步")
    save(fig,"fig2_mechanism")

def means():
    fig,axes=plt.subplots(1,2,figsize=(7.1,2.65),sharex=True,sharey=True)
    fig.subplots_adjust(left=.11,right=.97,bottom=.22,top=.75,wspace=.17)
    kernel=np.ones(15)
    for z,ax,panel in zip((2,4),axes,"ab"):
        data=np.genfromtxt(DATA/f"mean_Z{z}.csv",delimiter=",",names=True)[50:562]
        ts=data["t"]-50
        assert np.array_equal(ts,np.arange(512))
        for method,color,style in [("NOM",GREY,"--"),("PC",RED,":"),("AF",GREEN,"-."),
                                   ("SIBC",BLUE,"-")]:
            raw=data[method]*100
            smooth=np.convolve(raw,kernel,"same")/np.convolve(np.ones(len(raw)),kernel,"same")
            ax.plot(ts,raw,color=color,alpha=.22,lw=.48)
            ax.plot(ts,smooth,color=color,ls=style,lw=1.8 if method=="SIBC" else 1.25,label=method)
        ax.set_title(rf"({panel}) $Z={z}$ cm$^{{-2}}$",loc="left",fontsize=9)
        ax.set_xlim(0,512)
        ax.set_xticks([0,128,256,384,512])
        ax.set_xlabel("攻击后步数")
        ax.grid(axis="y",alpha=.25,lw=.45)
    axes[0].set_ylabel(r"平均 MSE / ($10^{-2}$ cm$^2$)")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",ncol=4,
               frameon=False,bbox_to_anchor=(.54,.99))
    save(fig,"fig3_mean_mse")

if __name__=="__main__":
    system()
    example()
    means()
