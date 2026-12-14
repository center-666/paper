"""Final editorial revision from the frozen instructor-review manuscript."""
from pathlib import Path
from collections import defaultdict
from statistics import mean,median
import csv,gzip,re,json,hashlib

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"hlust_submission_sealed_20261214"
OLD=HERE.parent/"hlust_submission_20261213"
s=(BASE/"manuscript.md").read_text(encoding="utf8")
def para(prefix,value):
    global s
    pattern=r"(?m)^"+re.escape(prefix)+r"[^\n]*"
    s,n=re.subn(pattern,lambda _:value,s,count=1)
    assert n==1,prefix
def section(first,last,value):
    global s
    a=s.index(first); b=s.index(last,a+len(first))
    s=s[:a]+value.strip()+"\n\n"+s[b:]
def grid(headers,rows):
    return "\n".join("| "+" | ".join(map(str,r))+" |" for r in [headers,["---"]*len(headers),*rows])
with gzip.open(BASE/"data/per_trial.csv.gz","rt",encoding="utf8") as stream:
    groups=defaultdict(list)
    for r in csv.DictReader(stream): groups[int(r["Z"]),r["group"],r["method"]].append(r)
def mse(rr):return mean(float(r["mse"]) for r in rr)
def reduction(rr):return 100*(1-mse(rr)/mean(float(r["nominal"]) for r in rr))
def count(rr,key):return sum(int(r[key]) for r in rr)

para("**摘要**",r"""**摘要**　针对随机事件触发远程状态估计中恒定偏置攻击起始时刻与幅值难以同时辨识、按单一参数估计补偿易引发过量修正的问题，提出安全区间偏置补偿方法（SIBC）。接收端利用可信触发信息与接收量测的联合似然在线检验补偿方向，更新各候选起点的攻击幅值区间，无需无攻击样本离线标定门限。根据估计偏差沿给定方向的最小投影，确定可补偿条件及最坏情形下的最优限幅补偿幅值，保持标称滤波和触发机制不变。在模型准确、触发信息与下行预测可信且连续幅值检验有效时，对任一固定真实攻击参数，以至少 $1-\varepsilon$ 的概率保证有限时域内条件均方误差（MSE）不高于标称估计，非零补偿的改善量不小于补偿量二范数的平方。双容液位数值仿真中，$\varepsilon=0.01$ 时，两档固定起点试验的窗口平均 MSE 分别降低 15.3% 和 26.5%，全程均未观察到瞬时条件 MSE 增大。相同补偿启用条件下，小幅值随机攻击试验中发生瞬时条件 MSE 增大的仿真次数分别由 58 和 30 减至各 1 次，均减少逾 96%。""")
para("**Abstract**",r"""**Abstract**　A safe interval bias compensation (SIBC) method is proposed for stochastic event-triggered remote state estimation under constant bias attacks. The attack onset and amplitude can remain ambiguous, allowing compensation based on a single parameter estimate to overcorrect. The receiver uses the joint likelihood of trusted triggering information and received measurements to test correction directions and update amplitude intervals for candidate onsets. The threshold is determined online without attack-free calibration. The minimum projection of the estimation bias along a given direction determines compensability and the bounded correction magnitude that maximizes the worst-case improvement, while preserving the nominal filter and triggering mechanism. Under an accurate model, trusted triggering information and downlink predictions, and valid continuous-amplitude tests, for each fixed true attack parameter the conditional mean-square error (MSE) never exceeds that of the nominal estimate over a finite horizon with probability at least $1-\varepsilon$. On this event, every nonzero correction reduces the conditional MSE by at least the squared Euclidean norm of the correction. Numerical simulations of a two-tank model at $\varepsilon=0.01$ show window-averaged MSE reductions of 15.3% and 26.5% in two fixed-onset settings, with no observed instantaneous conditional MSE increase over the full horizon. With matched compensation-enabling conditions, the numbers of simulations with an instantaneous conditional MSE increase under small random-onset biases fell from 58 and 30 to one in each setting, both reductions exceeding 96%.""")
section("### 3.1　","### 3.2　",r"""### 3.1　基于事件触发信息的攻击参数约束

收到 $z_t$ 后，扣除候选偏置得到原始量测 $z_t-b$。若它等于共享预测值 $\hat y_t^-$，则式（2）的发送概率为零，与已发生的发送矛盾。未触发时，候选偏置引起的预测均值偏移也影响触发概率。记 $r_{j,t}=\mathbf C\mathbf A\mathbf G_{j,t-1}$，其对数似然比增量为 $-b^2r_{j,t}^2/[2(S_t+1/Z)]$，可约束幅值大小，但不能独自区分正负。

记 $\ell_{j,t}(b)$ 为候选参数 $(j,b)$ 相对无攻击模型的历史观测对数似然比。真实参数若被误排除，补偿将失去改善保证，故需控制有限时域内的总误排除概率。观测前选取幅值节点 $b_r$ 和非负权重 $w_r$，满足 $\sum_{r=1}^M w_r=1$；对发送序号取 $\pi_j=4/[(j+3)(j+4)]$。多模型加权似然基准与自适应检验门限为

$$
\begin{aligned}
E_t&=\frac4{n_t+4}+\sum_{j=1}^{n_t}\pi_j
       \sum_{r=1}^M w_r\exp[\ell_{j,t}(b_r)],\\
h_t&=\ln(\varepsilon E_t),\quad 0<\varepsilon<1.
\end{aligned}\tag{10}
$$

首项对应首个受攻击量测尚未到达的模型，后一项比较已到达发送序号与各参考幅值。权重用于兼顾不同攻击起始时刻，不要求真实攻击服从该分布。称满足

$$
\ell_{j,t}(b)\geq h_t\tag{11}
$$

的参数在当前时刻可行。门限随观测在线更新，其有限时域参数保留概率见附录 A。当 $h_t\leq0$ 时，当前信息尚不能排除无偏置情形。""")
section("### 3.2　","### 3.3　",r"""### 3.2　补偿方向的确定与攻击幅值区间更新

**确定候选方向。**　量测到达且 $h_t>0$ 时，在已到达的发送序号及预设幅值中选取对数似然比最大者 $(\hat j,\hat b)$，记候选偏差 $\hat{\boldsymbol\delta}_t=\hat b\mathbf G_{\hat j,t}$。若最大值超过门限且偏差非零，取

$$
\tilde{\boldsymbol d}
=\frac{\hat{\boldsymbol\delta}_t}{\|\hat{\boldsymbol\delta}_t\|_2}.
\tag{12}
$$

**检验方向有效性。**　令 $q_j=\tilde{\boldsymbol d}^{\mathsf T}\mathbf G_{j,t}$。为保证全部可行参数满足 $bq_j>\zeta>0$，检验

$$
\max_{\substack{|b|\leq b_{\max}\\bq_j\leq\zeta}}\ell_{j,t}(b)<h_t,
\quad j=1,\ldots,n_t.\tag{13}
$$

待检幅值范围为空时，该序号自动通过。利用对数似然比的分段严格凹性与待检范围关于 $\zeta$ 的单调性，可保守判定式（13）并求取正下界 $\zeta$，求解见附录 B。

**更新攻击幅值区间。**　首次通过检验时，为已到达序号初始化 $I_j=[-b_{\max},b_{\max}]$；此后仅收紧已保存的补偿区间，

$$
I_j\leftarrow I_j\cap\{b:bq_j\geq\zeta\}.\tag{14}
$$

$q_j>0$ 时提高下限，$q_j<0$ 时降低上限；$q_j=0$ 或更新后下限高于上限时，舍去该序号。若至少一个区间保留，接受新方向和区间。交集全空时保留原方向与区间，仅当前时刻取零补偿。

似然检验始终覆盖随量测到达持续增加的候选序号，补偿区间则仅累积已有序号的历史约束。量测到达时用 $\zeta$ 检验方向，各采样时刻按当前单位响应与保存的区间重算 $s_t$。""")
section("**1）","### 3.4　",r"""**1）　标称滤波与偏差递推。**　各采样时刻更新标称估计。量测到达时纳入新的候选起点，令其此前的单位响应和对数似然比为零。先用前一时刻响应更新各候选的对数似然比，再按式（5）递推单位响应，按式（10）更新 $E_t,h_t$。

**2）　方向与区间更新。**　量测到达且 $h_t>0$ 时，按式（12）提议方向，用式（13）检验全部候选。通过后按式（14）收紧补偿区间；至少一个区间保留时接受新方向与区间，交集全空时保留原值。

**3）　输出补偿。**　有可用方向与区间时，按式（7）、（8）确定 $\lambda_t$，取 $\boldsymbol a_t=\lambda_t\boldsymbol d$；无可用方向、区间或当前更新的交集全空时取零。输出 $\hat{\boldsymbol x}_t-\boldsymbol a_t$，下一时刻预测仍使用标称估计。

**注**　未触发、检验失败或数值未决时沿用已有方向与区间。交集全空时只暂停当前时刻的补偿，后续沿用原值。""")

# Tables are recalculated from unrounded frozen trial metrics.
groups=defaultdict(list)
with gzip.open(BASE/"data/per_trial.csv.gz","rt",encoding="utf8") as stream:
    for row in csv.DictReader(stream):
        groups[int(row["Z"]),row["group"],row["method"]].append(row)
def stats(rows):
    m=mean(float(r["mse"]) for r in rows)
    n=mean(float(r["nominal"]) for r in rows)
    return m,100*(1-m/n)
def ncount(rows,key):return sum(int(r[key]) for r in rows)
def table(headers,rows):
    return "\n".join("| "+" | ".join(map(str,r))+" |" for r in [headers,["---"]*len(headers),*rows])
t1=[];t2=[];t3=[];values={}
methods=[("NOM","NOM"),("PC","PC (99%)"),("PC_strict","PC (99.95%)"),("AF","AF"),("SIBC","SIBC")]
for z in (2,4):
    for method,label in methods:
        rows=[r for k in range(1,5) for r in groups[z,"fixed"+str(k),method]]
        assert len(rows)==8000
        m,drop=stats(rows)
        waiting="—" if method in ("NOM","AF") else str(int(median(int(r["wait"]) for r in rows)))
        t1.append([z if method=="NOM" else "",label,f"{100*m:.2f}（{'—' if method=='NOM' else f'{drop:.1f}%'}）",waiting,ncount(rows,"full_single"),ncount(rows,"actual")])
    for small in (False,True):
        for method,label in (("point_step","点估计"),("SIBC","区间 (SIBC)")):
            rows=[r for k in range(2 if small else 6) for r in groups[z,"random"+str(k),method]]
            _,drop=stats(rows)
            t3.append([z if not small and method=="point_step" else "",
                ("小幅值 (0.10–0.20)" if small else "全部 (0.10–0.35)") if method=="point_step" else "",
                label,f"{drop:.1f}",ncount(rows,"full_single"),ncount(rows,"actual")])
            values[z,small,method]=dict(drop=drop,bad=ncount(rows,"full_single"),actual=ncount(rows,"actual"))
for method,label in methods:
    cells=[label]
    for z in (2,4):
        rows=groups[z,"fixed0",method]; assert len(rows)==10000
        cells.extend([ncount(rows,"active"),f"{100*mean(float(r['mse']) for r in rows):.2f}",f"{1000*max(float(r['peak']) for r in rows):.2f}"])
    t2.append(cells)

section("## 4　","## 附录 A",r"""## 4　双容液位仿真

### 4.1　仿真模型与对照方法

本节基于双容液位耦合数值模型进行仿真，采样周期 $T_s=1\text{ s}$。除特别说明外，液位、偏置与补偿幅值单位为 cm，方差及 MSE 单位为 cm²，触发参数 $Z$ 单位为 cm⁻²。取两容器相对工作点的液位偏差为状态，仅测量第一容器液位，离散模型矩阵为

$$
\mathbf A=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},
\quad \mathbf B=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
$$

取 $\mathbf C=[1,0]$、$\mathbf m_0=\mathbf0$、$\mathbf P_0=0.25\mathbf I$、$\mathbf Q=0.0025\mathbf I$、$R=0.02$。已知控制输入 $\boldsymbol u_t$ 从 $[0.15,0.05]^{\mathsf T}$ 开始，每 60 s 与 $[0.08,0.05]^{\mathsf T}$ 交替。取 $Z=2,4$、$|b|\leq0.35$、$a_{\max}=1$ 和 $\varepsilon=0.01$。多模型加权似然基准采用 41 个等距参考幅值，权重正比于幅值平方，两端减半后归一化；方向候选幅值为 $\pm0.07l$（$l=1,\ldots,5$）。

标称滤波（NOM）、点补偿（PC）、增广偏置滤波（AF）和 SIBC 共用预测值、观测信息及输出限幅。PC 在量测到达时对连续幅值求最大似然估计，超过门限后补偿，未触发时递推已有补偿量。其门限由每档 20 000 次独立无攻击仿真全程最大统计量的 99% 和 99.95% 分位数确定。AF 将偏置建模为随机游走，初始方差与经预先灵敏度对比选取的增量方差均为 $10^{-4}$；发送时匹配后验前两阶矩，未触发时按等效量测更新。

每次仿真持续 2 000 s。固定起点试验在 $t=50\text{ s}$ 注入偏置，每档对 $\pm0.25$、$\pm0.35$ 各仿真 2 000 次，另设 10 000 次无攻击试验。窗口 MSE 在攻击后 512 s 及全部仿真上对两液位平方误差之和取平均。全程条件恶化统计至少一次瞬时条件 MSE 高于标称值的试验，实际窗口恶化统计窗口 MSE 高于标称值的试验，比较余量均为 $10^{-10}$。窗口内未补偿时延迟按 512 s 计入中位数。

### 4.2　典型单次仿真响应

图 2 给出 $Z=2$、$b=+0.35$ 时的典型单次仿真响应。在 $t=231\text{ s}$ 确认方向后，连续 16 个采样时刻未收到量测，单位响应随滤波动态衰减，补偿幅值平滑回落；$t=248\text{ s}$ 量测再次到达后补偿幅值回升。恒定偏置所需的补偿量随估计偏差变化，图 2（d）中改善量始终不低于在线下界，非零补偿时下界为正。

![](figures/fig2_mechanism.png)

**图 2　单次仿真的估计误差、补偿幅值及条件改善量**

**Fig. 2　Estimation errors, correction magnitude and conditional improvement**

注　估计误差为估计值减真实值。灰带表示首次补偿前等待期，图 2（c）底部短线表示量测到达。

### 4.3　固定起点攻击下的性能对比

SIBC 无需离线标定检验门限，在两档固定起点试验中使窗口平均 MSE 分别降低 15.3% 和 26.5%，各 8 000 次仿真的全程均未观察到瞬时条件 MSE 增大（表 1）。少数试验的实际窗口误差仍高于标称滤波，因为单次后验残差会使平方误差围绕条件均值波动。

**表 1　固定起点攻击下的估计精度与条件风险**

**Table 1　Estimation accuracy and conditional risk under fixed-onset attacks**

TABLE1

注　每档 8 000 次仿真，窗口为攻击后 512 s，全程为 2 000 s。括号内为相对 NOM 的降幅，延迟取各次仿真中位数，AF 持续修正。

**表 2　无攻击时的输出修正与估计误差**

**Table 2　Output correction and estimation errors without attacks**

TABLE2

注　每档 10 000 次无攻击仿真。补偿次数与最大损失统计全程 2 000 s，平均 MSE 采用第 50–561 s 共同评价时段，AF 持续修正。

![](figures/fig3_mean_mse.png)

**图 3　固定起点攻击后前 800 s 的平均 MSE**

**Fig. 3　Mean MSE over the first 800 s after attack onset**

注　每档 8 000 次仿真。细线为逐时刻均值，主线为 15 s 居中滑动均值，PC 曲线采用 99% 门限。

图 3 中，SIBC 需积累观测以确认方向，初期误差下降慢于 PC。在 $Z=4$ 时，其后段误差低于 AF 并逐渐接近 PC。提高 PC 门限至 99.95% 分位数后，无攻击误补偿频次与 SIBC 接近，固定攻击试验中却仍有数百次瞬时条件 MSE 恶化（表 1）；其无攻击最大条件损失也约为 SIBC 的 7–100 倍（表 2）。高检测门限能够推迟启动，但无法替代区间约束对补偿幅值的限制。

两档上行量测发送率分别为 5.1% 和 9.4%（不计下行反馈和标志同步），首次补偿前含当前时刻平均收到约 11–13 个受攻击量测。算法在各采样时刻的平均计算耗时为毫秒级，受检最大耗时低于 1 s 采样周期，满足在线实时计算要求。

### 4.4　攻击幅值不确定时的补偿对比

随机攻击起始时间从 $0,1,\ldots,224\text{ s}$ 中等概率抽取，幅值绝对值在 0.10–0.20、0.20–0.30 和 0.30–0.35 内分别均匀抽取，各组正负幅值各仿真 1 000 次。点估计策略采用与 SIBC 相同的补偿启用条件、方向及限幅，以最近一次通过检验的点估计偏差递推至当前时刻后的非负投影确定补偿幅值。

**表 3　区间策略与点估计策略的比较**

**Table 3　Interval-based and point-estimate correction strategies**

TABLE3

注　每档共 6 000 次仿真，小幅值组 2 000 次；指标同表 1。中、大幅值组的两种策略具有相同的全程条件恶化次数。

小幅值攻击信噪比较低，可行幅值范围较宽，按单点偏差估计容易过量修正。区间策略仅补偿候选偏差沿给定方向共有的分量，使两档小幅值组的全程条件恶化次数分别由 58 和 30 降至各 1 次，均减少逾 96%（表 3）。合计全部幅值，区间策略牺牲部分平均 MSE 降幅，实际窗口恶化次数则均减少一半以上。

无攻击时，区间策略将最大瞬时条件损失降至点估计策略的约 1% 和 10%。两档随机试验中分别仅出现 2 次和 3 次攻击前误启动，发生率均不超过 0.05%，低于 $\varepsilon=0.01$ 给出的概率上界。这些误启动仍可能使后续条件误差持续增大，如何及时重置误选方向值得后续研究。

## 5　结论

本文针对随机事件触发下攻击参数辨识不足时的过量补偿问题，提出安全区间偏置补偿方法。可信触发信息和接收量测的联合似然用于检验补偿方向及更新幅值区间，门限在线确定，无需无攻击样本离线标定。给定方向下的最小投影给出可补偿条件及最优限幅补偿幅值，并以至少 $1-\varepsilon$ 的概率保证有限时域内 $\Delta_t\geq\|\boldsymbol a_t\|_2^2$，保持标称滤波与触发机制不变。

双容液位仿真中，SIBC 使两档固定起点试验的窗口平均 MSE 分别降低 15.3% 和 26.5%，全程未观察到瞬时条件 MSE 增大。小幅值随机攻击下，区间策略的有害补偿次数较点估计策略减少逾 96%。方向确认需要更多观测，首次补偿较晚，平均精度因此有所损失。本文方法适用于标量量测、恒定偏置与开环监测输出，后续需研究误选方向重置、多维量测及闭环反馈下的补偿。
""")
s=s.replace("TABLE1",table(["Z / (cm⁻²)","方法","窗口 MSE / (10⁻² cm²)（降幅）","首次补偿延迟 / s","全程条件恶化 / 次","实际窗口恶化 / 次"],t1))
s=s.replace("TABLE2",table(["方法","非零补偿 / 次","平均 MSE / (10⁻² cm²)","最大损失 / (10⁻³ cm²)","非零补偿 / 次","平均 MSE / (10⁻² cm²)","最大损失 / (10⁻³ cm²)"],t2))
s=s.replace("TABLE3",table(["Z / (cm⁻²)","攻击幅值 / cm","幅值策略","窗口 MSE 降幅 / %","全程条件恶化 / 次","实际窗口恶化 / 次"],t3))
s=re.sub(r"(?m)^\*\*数值实现说明。\*\*[^\n]*\n?","",s)
# Keep all essential analytical conditions but use compact, non-procedural language.
start=s.index("### A.2")
end=s.index("## 附录 B",start)
s=s[:start]+r"""### A.2　在线门限的有限时域保留概率

**1）因果混合模型。**　观测开始前，独立于初态、噪声和触发随机数，以概率 $\pi_jw_r$ 选定 $(j,r)$。每个时刻先依据原始量测作触发决定，仅当发送序号达到 $j$ 后才在上行量测中叠加 $b_r$。各模型均遵循相同的预测与触发时序，发送和未触发概率之和为 1，发送后量测平移保持密度积分不变，故混合模型给出归一化观测分布 $\mathbb Q$。

**2）历史观测密度关联。**　记截至 $t$ 的同一历史在无攻击模型、固定真实参数及混合模型下的联合密度分别为 $p_0^{(t)}$、$p_\theta^{(t)}$、$q^{(t)}$。$j>n_t$ 时相应分支尚未注入偏置，似然比为 1；否则为 $\exp[\ell_{j,t}(b_r)]$。按 $\pi_jw_r$ 加权得到 $q^{(t)}=p_0^{(t)}E_t$。

**3）首次越界概率。**　令 $A_t$ 为真实参数首次不满足式（11）的事件。在 $A_t$ 上有 $p_\theta^{(t)}<\varepsilon q^{(t)}$。对触发标志求和、接收量测积分，得 $\Pr_\theta(A_t)\leq\varepsilon\mathbb Q(A_t)$。这些事件两两互斥，因而

$$
\Pr_\theta\!\left(\bigcup_{t=0}^{T-1} A_t\right)
\leq\varepsilon\sum_{t=0}^{T-1}\mathbb Q(A_t)
\leq\varepsilon.\tag{A3}
$$

因此任一固定真实参数在有限时域内始终满足式（11）的概率至少为 $1-\varepsilon$，其幅值无需落在参考节点上。无攻击发送密度为零的孤立量测值，在任一固定参数下均为零概率事件。

""" + s[end:]
start=s.index("## 附录 B");end=s.index("## 参考文献",start)
s=s[:start]+r"""## 附录 B　连续幅值检验的计算

### B.1　对数似然比的分段严格凹性

固定 $j,t$，记 $f(b)=\ell_{j,t}(b)$。式（A2）中高斯密度贡献的项为关于 $b$ 的凹二次函数或常数。从第 $j$ 次发送起，按 $b=\tilde y_s$ 分割幅值区间，这些点的发送概率为零，故 $f(b)=-\infty$。

令 $\psi(x)=\ln g(x)$、$u=Zx^2/2$。对 $x\ne0$，

$$
\psi''(x)=Z\frac{\mathrm e^u(1-2u)-1}{(\mathrm e^u-1)^2}<0.\tag{B1}
$$

分子在 $u=0$ 为零，其导数为 $-\mathrm e^u(1+2u)<0$，故不等式成立。每个已到达序号至少含一个发送项，因此 $f$ 在各分段内部严格凹。

### B.2　保守上界检验与正下界求解

对各光滑分段的搜索区间 $[l,r]$ 取中点 $m$，由凹函数切线上界[30]，

$$
\max_{b\in[l,r]}f(b)
\leq f(m)+\tfrac12(r-l)|f'(m)|.\tag{B2}
$$

上界低于 $h_t$ 时可排除该区间；其余情况利用导数符号缩小极大值所在范围，直至可确认上界或发现可行参数。单点区间直接比较函数值，数值未决时不接受该下界。

固定方向后，式（13）的待检范围随 $\zeta$ 增大而扩大，空集自动通过。因此，可在候选网格参数给出的上界内单调二分，保留通过内层检验的最大正下界。未找到正下界时沿用原方向与区间；更新后交集全空时仅当前时刻取零补偿。

""" + s[end:]
s=s.replace("多模型加权似然基准采用","多模型加权似然基准采用")
s=s.replace("参考似然比","多模型加权似然基准").replace("构造在线参考基准","构造多模型比较基准")
assert not any(x in s for x in ["数值实现说明","0.00025","Intel Core","MSVC","每档 50","归档未保存","L_{\\mathrm{cum}}","新建一个序号","标记当前时刻","标记成立"])
assert len(re.findall(r"\\tag\{",s))==20
(HERE/"manuscript.md").write_text(re.sub(r"\n{3,}","\n\n",s),encoding="utf8",newline="\n")
# Store the exact rounding sources and the intentional rate wording for review.
report=dict(
    base_source_sha256=hashlib.sha256((BASE/"manuscript.md").read_bytes()).hexdigest(),
    source_metrics_sha256=hashlib.sha256((BASE/"data/per_trial.csv.gz").read_bytes()).hexdigest(),
    table1=t1,table2=t2,table3=t3,
    random_onset_pre_attack_false_activation_rates=[2/6000,3/6000],
    small_bias_harm_reductions=[1-1/58,1-1/30],
    rounding_note="The all-amplitude Z=2 interval reduction is 9.747926486738102%; rounding its exact archived value to one decimal gives 9.7%.",
    timing_note="The archived observed maximum is about 0.387 s, stated as below the 1 s sampling period.")
(HERE/"rounding_sources.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
