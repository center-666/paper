"""Compact control diagram with authenticated signal and parallel history paths."""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse


def draw(save):
    fig = plt.figure(figsize=(7, 1.9))
    ax = fig.add_axes([.01, .025, .98, .95], xlim=(0, 16), ylim=(0, 2.65))
    ax.axis('off')
    ink, blue, red = '#4A5568', '#00468B', '#C0392B'
    white = dict(facecolor='white', edgecolor='none', pad=1.8)

    def text(x, y, label, size=8, **kw):
        return ax.text(x, y, label, ha='center', va='center', fontsize=size,
                       zorder=5, **kw)

    def box(left, bottom, width, height, label, edge=ink, fill='white', size=8):
        ax.add_patch(Rectangle((left,bottom),width,height,ec=edge,fc=fill,lw=.9,
                               ls='--' if edge==red else '-',zorder=2))
        return text(left+width/2,bottom+height/2,label,size,linespacing=1.25)

    def arrow(a,b):
        ax.annotate('',b,a,arrowprops=dict(arrowstyle='-|>',color=ink,lw=1,
                    shrinkA=0,shrinkB=0),zorder=3)

    for x,w,label in [(.05,4.48,'传感端'),(4.78,3.05,'上行转换链路'),
                       (8.08,7.85,'远程接收端')]:
        ax.add_patch(Rectangle((x,.06),w,2.09,ec='#B5BBC1',fc='none',ls='--',lw=.7))
        text(x+w/2,2.15,label,8,bbox=white)

    y=1.46
    box(.20,1.13,1.60,.66,'被控对象\n状态与量测',size=7.8)
    box(2.55,1.13,1.80,.66,'传感与随机触发',size=7.5)
    text(3.45,.91,r'依据 $y_t,c_t$ 生成 $\gamma_t$',7.3,bbox=white)
    box(4.92,1.04,2.77,.84,'',red,'#FDF2F2')
    text(6.305,1.66,'触发后载荷偏置',7.8)
    text(6.305,1.44,r'$z_t=y_t+b\ (t\geq k,\gamma_t=1)$',6.7)
    text(6.305,1.18,r'事件位 $\gamma_t$ 由可信记录核验',6.9)
    box(8.90,1.13,2.30,.66,'名义状态估计器\n发送或静默更新',size=7.8)
    box(13.37,1.13,2.40,.66,'补偿估计输出\n'+r'$\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$',size=7.5)
    for a,b in [(1.8,2.55),(4.35,4.92),(7.69,8.90),(11.2,11.97),(12.23,13.37)]:
        arrow((a,y),(b,y))
    text(2.17,1.64,r'$y_t$',8,bbox=white)
    text(4.62,1.97,r'$(\gamma_t,\gamma_t y_t)$',7.5,bbox=white)
    text(8.27,1.97,r'$(\gamma_t,\gamma_t z_t)$',7.5,bbox=white)
    ax.add_patch(Ellipse((12.10,y),.26,.12,ec=ink,fc='white',lw=1,zorder=4))
    text(11.58,1.65,r'$\boldsymbol{m}_t^M$',8,bbox=white)
    text(11.91,1.57,'+',7.5)
    text(12.30,1.34,'−',8)

    # Feedback from the nominal filter; it never uses the compensated output.
    ax.plot([10.05,10.05,3.45],[1.79,2.42,2.42],color=ink,lw=1,zorder=1)
    arrow((3.45,2.42),(3.45,1.79))
    text(6.75,2.55,r'共享预测中心 $c_t=\boldsymbol{C}\boldsymbol{m}_t^-+r_t$',7.6,bbox=white)

    # Tap the RECEIVED signal before the nominal estimator, not its posterior.
    ax.plot([8.57,8.57,9.10],[y,.45,.45],color=ink,lw=1,zorder=1)
    ax.plot([8.57],[y],marker='o',ms=2.5,color=ink,zorder=4)
    arrow((8.57,.45),(9.10,.45))
    box(9.10,.20,2.25,.50,'固定方向与幅值区间\n端点限幅补偿（SIBC）',blue,'#F0F6FA',6.8)
    text(10.15,.91,r'并行读取历史 $(c_t,\gamma_t,\gamma_t z_t)$',7.1,bbox=white)
    ax.plot([11.35,12.10],[.45,.45],color=ink,lw=1,zorder=1)
    arrow((12.10,.45),(12.10,1.40))
    text(12.45,.85,r'$\boldsymbol{a}_t$',8,bbox=white)
    save(fig,'architecture')


if __name__ == "__main__":
    from pathlib import Path
    plt.rcParams.update({"font.family":["Microsoft YaHei"],"mathtext.fontset":"stix","pdf.fonttype":42})
    output=Path(__file__).resolve().parent/"figures"
    output.mkdir(exist_ok=True)
    def save(fig,name):
        for ext in ("pdf","png"):
            fig.savefig(output/(name+"."+ext),dpi=350,bbox_inches="tight",pad_inches=.04)
        plt.close(fig)
    draw(save)
