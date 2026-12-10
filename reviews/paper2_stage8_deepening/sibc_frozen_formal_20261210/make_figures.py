"""Generate manuscript exhibits from validated frozen trajectories."""
from pathlib import Path
import csv
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE=Path(__file__).resolve().parent
METHODS=("NOM","PC-0","PC-window","Augmented","SIBC","Oracle")
STYLES=("-","--","-.",":","-","--")
COLORS=("#555555","#939393","#267292","#9c4f48","#111111","#677041")


def make(review=False):
    font_manager.findfont("Microsoft YaHei",fallback_to_default=False)
    plt.rcParams.update({"font.family":["Microsoft YaHei"],"axes.unicode_minus":False,
                         "font.size":9,"savefig.bbox":"tight","pdf.fonttype":42})
    out=HERE/("manuscript_review" if review else "manuscript")/"figures"
    out.mkdir(parents=True,exist_ok=True)
    with np.load(HERE/"results/representative.npz",allow_pickle=False) as obj:
        truth,estimated,events=obj["states"],obj["estimates"],obj["events"]
    assert truth.shape==(608,2) and estimated.shape==(608,6,2)
    fig,axes=plt.subplots(2,1,figsize=(7.0,4.1),sharex=True,layout="constrained")
    for j,ax in enumerate(axes):
        ax.plot(truth[:,j],color="0.65",linewidth=1,label="真实液位")
        for i in (0,2,4,5):
            ax.plot(estimated[:,i,j],STYLES[i],color=COLORS[i],linewidth=1,label=METHODS[i])
        ax.axvline(50,color="0.45",linewidth=.7,linestyle=":")
        ax.set_ylabel(f"液位偏差 {j+1} (cm)")
    axes[-1].set_xlabel("采样拍")
    axes[0].legend(ncol=5,fontsize=8)
    for ext in ("png","pdf"):
        fig.savefig(out/f"representative.{ext}",dpi=320)
    plt.close(fig)
    if review:
        from summarize_formal import read_group
        from register_formal import digest,verify
        verify()
        curves=[]
        for case,gid,bias in (("large_positive",1,.35),("large_negative",2,-.35)):
            _,avg,_=read_group(case,gid,bias,500,digest(HERE/"registration.json"))
            curves.extend({"group":case,**dict(zip(METHODS,step))} for step in avg)
    else:
        with (HERE/"results/tables/mean_mse_curves.csv").open(encoding="utf8",newline="") as stream:
            curves=list(csv.DictReader(stream))
    fig,axes=plt.subplots(2,1,figsize=(7.0,4.4),sharex=True,layout="constrained")
    for ax,case,label in zip(axes,("large_positive","large_negative"),("大正偏置","大负偏置")):
        rows=[r for r in curves if r["group"]==case]
        assert len(rows)==608
        for i,m in enumerate(METHODS):
            ax.plot([float(r[m]) for r in rows],STYLES[i],color=COLORS[i],linewidth=1,label=m)
        ax.set_title(label,fontsize=9)
        ax.set_ylabel("平均平方误差 (cm²)")
        ax.set_xlim(50,561)
    axes[0].legend(ncol=3,fontsize=8)
    axes[-1].set_xlabel("采样拍")
    for ext in ("png","pdf"):
        fig.savefig(out/f"mc_mse.{ext}",dpi=320)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--review",action="store_true")
    make(parser.parse_args().review)
