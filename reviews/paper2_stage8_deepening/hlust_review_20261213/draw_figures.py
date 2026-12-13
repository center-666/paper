# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","matplotlib==3.11.2"]
# ///
"""Draw scientific figures from the independently archived unit-direction rerun."""
from pathlib import Path
import csv,json,gzip
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,FancyBboxPatch,Circle
from matplotlib import font_manager
from run_experiments import HERE,DATA,HORIZON,trajectory

FIG=HERE/"figures";FIG.mkdir(exist_ok=True)
BLUE,RED,GREEN,GREY="#1F4E79","#C0502D","#2A7B6F","#6E6E6E"
plt.rcParams.update({"font.family":["Times New Roman","SimSun"],"mathtext.fontset":"stix",
    "font.size":9,"axes.spines.top":False,"axes.spines.right":False,
    "axes.linewidth":.6,"pdf.fonttype":42,"svg.fonttype":"none",
    "axes.unicode_minus":False,"xtick.direction":"out","ytick.direction":"out"})

def save(fig,name):
    for label in fig.findobj(matplotlib.text.Text):
        if any('\u4e00'<=c<='\u9fff' for c in label.get_text()):
            label.set_fontfamily('SimSun')
    for suffix in ["pdf","png"]:
        fig.savefig(FIG/(name+"."+suffix),dpi=600,bbox_inches="tight",pad_inches=.05,
            metadata={"CreationDate":None} if suffix=="pdf" else {})
    plt.close(fig)

def system():
    f,ax=plt.subplots(figsize=(7.1,2.85))
    f.subplots_adjust(left=.01,right=.99,top=.98,bottom=.02)
    ax.set(xlim=(0,510),ylim=(0,185));ax.axis("off")
    def label(x,y,s,size=8.5,color="#303840"):
        return ax.text(x,y,s,ha="center",va="center",fontsize=size,color=color)
    def wire(points,col=GREY):
        xs,ys=zip(*points);ax.plot(xs,ys,lw=.85,color=col,zorder=1)
        ax.annotate("",points[-1],points[-2],arrowprops=dict(arrowstyle="-|>",lw=.85,
            color=col,mutation_scale=7,shrinkA=0,shrinkB=0))
    def box(x,y,w,h,lines,col=GREY,fill="white",text="#303840"):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.2,rounding_size=2",
            fc=fill,ec=col,lw=.95,zorder=3))
        for yy,s in zip(np.linspace(y+h-9,y+9,len(lines)),lines):
            label(x+w/2,yy,s,8.2,text)
    for x,w,title in [(1,103,"传感端"),(112,130,"传输链路"),(252,256,"远程接收端")]:
        ax.add_patch(Rectangle((x,4),w,151,fc="#FAFAFA",ec="#AAAAAA",ls=(0,(3,3)),lw=.65,zorder=0))
        ax.text(x+6,146,title,fontsize=9,color="#303840")
    box(7,28,91,36,["被估计过程与传感器",r"$\boldsymbol{x}_t,\ y_t$"])
    box(9,102,87,31,["随机事件触发器",r"$y_t,\ \hat y_t^-\ \mapsto\gamma_t$"])
    wire([(49,64),(49,102)])
    label(61,82,r"$y_t$")
    box(132,103,92,31,["触发后恒定偏置",r"$z_t=y_t+b\,\mathbf{1}_{\{t\geq k\}}$"],RED,"#FCF3EE")
    wire([(96,118),(132,118)])
    label(114,129,r"$y_t$",8)
    wire([(224,118),(277,118)])
    label(246,128,r"$z_t$",8)
    box(277,105,135,32,["标称卡尔曼滤波器（NOM）","触发与未触发条件更新"])
    box(277,14,135,59,["安全区间偏置补偿（SIBC）","递推响应与似然","到达时检验方向与收紧区间","每步按最小投影输出补偿"],BLUE,"#EDF3F7")
    wire([(86,102),(86,86),(265,86),(265,44),(277,44)])
    wire([(265,86),(265,109),(277,109)])
    label(172,77,r"可信触发标志 $\gamma_t$",8.3)
    wire([(306,105),(306,73)])
    label(333,88,r"$\mathcal{H}_t$",8)
    wire([(365,137),(365,172),(64,172),(64,133)],BLUE)
    label(213,181,r"可信下行反馈 $\hat y_t^-=\boldsymbol{C}\hat{\boldsymbol{x}}_t^-$",9,BLUE)
    wire([(412,121),(448,121),(448,104)])
    wire([(412,44),(448,44),(448,88)],BLUE)
    label(428,131,r"$\hat{\boldsymbol{x}}_t$",9)
    label(433,66,r"$-\boldsymbol{a}_t$",9,BLUE)
    ax.add_patch(Circle((448,96),7,fc="white",ec=GREY,lw=.85,zorder=3))
    label(448,96,r"$\Sigma$",9)
    wire([(455,96),(503,96)])
    label(480,116,"监测输出",8.5)
    label(480,81,r"$\hat{\boldsymbol{x}}^c_t$",10,BLUE)
    save(f,"fig1_system")

def read_rows():
    plain=DATA/'per_trial.csv'
    stream=plain.open(encoding='utf8') if plain.exists() else gzip.open(DATA/'per_trial.csv.gz','rt',encoding='utf8')
    with stream:yield from csv.DictReader(stream)

def example():
    rows=[r for r in read_rows() if r["Z"]=="2" and r["group"]=="fixed1" and r["method"]=="SIBC"]
    median=float(np.median([int(r["wait"]) for r in rows]))
    chosen=min(rows,key=lambda r:(abs(int(r["wait"])-median),int(r["index"])))
    index=int(chosen["index"])
    example_path=DATA/f'example_Z2_{index:05d}.npz'
    if example_path.exists():x=np.load(example_path)['trace']
    else:
        with np.load(DATA/'representative.npz') as archived:
            assert int(archived['index'])==index
            x=archived['trace']
    t=np.arange(HORIZON);active=x[:,13]>0;first=int(t[active][0])
    sends=t[x[:,0].astype(bool)];next_sent=int(sends[sends>first][0])
    action=x[:,9:11];lam=np.linalg.norm(action,axis=1)
    gain=np.sum((2*x[:,5:7]-action)*action,axis=1)
    assert np.min(gain-x[:,13])>=-1e-12
    np.savez_compressed(DATA/"representative.npz",trace=x,index=index,first=first,next=next_sent)
    (DATA/"representative.json").write_text(json.dumps(dict(Z=2,bias=.35,index=index,first=first,
        next_sent=next_sent,median_wait=median,lambda_first=lam[first],lambda_before_next=lam[next_sent-1],
        lambda_next=lam[next_sent],bound_first=x[first,13],bound_next=x[next_sent,13]),indent=2))
    fig,axes=plt.subplots(2,2,figsize=(7.0,4.0),sharex=True)
    fig.subplots_adjust(left=.085,right=.988,bottom=.105,top=.87,wspace=.27,hspace=.53)
    for ax in axes.flat:
        ax.grid(axis="y",alpha=.25,lw=.5);ax.set_axisbelow(True)
        ax.axvspan(50,first-1,color=GREY,alpha=.10,lw=0)
        ax.axvline(50,color=GREY,ls=":",lw=.6);ax.set_xlim(0,HORIZON-1);ax.set_xticks([0,250,500,750,999])
    for j,ax in enumerate(axes[0]):
        ax.plot(t,x[:,3+j],ls="--",lw=.8,color=GREY,label="NOM")
        ax.plot(t,x[:,3+j]-action[:,j],lw=1.8,color=BLUE,label="SIBC")
        ax.set_title(f"({'ab'[j]}) 液位 {j+1} 估计误差 / cm",loc="left",fontsize=9,pad=4)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc="upper center",ncol=2,frameon=False,bbox_to_anchor=(.5,.985))
    ax=axes[1,0];ax.plot(t,lam,lw=1.8,color=BLUE)
    ax.set_title(r"(c) 补偿步长 $\lambda_t$ / cm",loc="left",fontsize=9,pad=4)
    ax.plot(sends,np.full(len(sends),-.008),"|",color="black",ms=3,clip_on=False)
    ax.set_ylim(0,lam.max()*1.65)
    inset=ax.inset_axes([.44,.63,.54,.31])
    sel=slice(first,next_sent+2)
    inset.plot(t[sel],lam[sel],color=BLUE,lw=1.1,marker="o",ms=1.8)
    inset.set_xticks([first,next_sent]);inset.set_yticks([])
    inset.grid(axis="y",alpha=.2)
    inset.set_title("局部放大",fontsize=7,pad=1)
    inset.annotate(f"{lam[first]:.4f}",(first,lam[first]),xytext=(2,4),textcoords="offset points",fontsize=6.2)
    inset.annotate(f"{lam[next_sent-1]:.4f}",(next_sent-1,lam[next_sent-1]),xytext=(-4,-8),textcoords="offset points",ha="right",fontsize=6.2)
    inset.annotate(f"{lam[next_sent]:.4f}",(next_sent,lam[next_sent]),xytext=(-2,4),textcoords="offset points",ha="right",fontsize=6.2)
    inset.set_ylim(0,lam[next_sent]*1.3)
    ax=axes[1,1]
    ax.plot(t,gain*1000,color=RED,lw=1.15,label=r"离线 $\Delta_t$")
    ax.plot(t,x[:,13]*1000,color=BLUE,lw=1.8,label=r"在线 $\|\boldsymbol{a}_t\|_2^2$")
    ax.fill_between(t,0,x[:,13]*1000,color=BLUE,alpha=.14)
    ax.set_title(r"(d) 条件改善量 / ($10^{-3}$ cm$^2$)",loc="left",fontsize=9,pad=4)
    ax.legend(loc="upper left",frameon=False,fontsize=6.7,ncol=1)
    ax.text(.99,1.20,r"非零补偿：$\Delta_t\geq\|\boldsymbol{a}_t\|_2^2>0$",transform=ax.transAxes,
        ha="right",va="bottom",fontsize=6.5)
    for ax in axes[1]:ax.set_xlabel(r"采样时刻 $t$")
    save(fig,"fig2_mechanism")
    return first,next_sent,index

def means():
    fig,axes=plt.subplots(1,2,figsize=(7,2.65),sharex=True,sharey=True)
    fig.subplots_adjust(left=.09,right=.99,bottom=.20,top=.75,wspace=.15)
    for z,ax,panel in zip([2,4],axes,"ab"):
        data=np.genfromtxt(DATA/f"mean_Z{z}.csv",delimiter=",",names=True)
        ts=data["t"][50:]-50
        for method,color,style in [("NOM",GREY,"--"),("PC",RED,":"),("AF",GREEN,"-."),("SIBC",BLUE,"-")]:
            raw=data[method][50:]*100
            smooth=np.convolve(raw,np.ones(15),"same")/np.convolve(np.ones(len(raw)),np.ones(15),"same")
            ax.plot(ts,raw,color=color,alpha=.25,lw=.5)
            ax.plot(ts,smooth,color=color,ls=style,lw=1.8 if method=="SIBC" else 1.3,label=method)
        ax.set_title(rf"({panel}) $Z={z}$ cm$^{{-2}}$",loc="left",fontsize=9)
        ax.set_xlim(0,HORIZON-51);ax.set_xlabel("攻击后步数")
        ax.axvline(511,color=GREY,ls=":",lw=.65,alpha=.7)
        ax.grid(axis="y",alpha=.25,lw=.5)
    axes[0].set_ylabel(r"平均 MSE / ($10^{-2}$ cm$^2$)")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="upper center",ncol=4,frameon=False,bbox_to_anchor=(.54,.99))
    save(fig,"fig3_mean_mse")

if __name__=="__main__":
    system();print(example());means()
