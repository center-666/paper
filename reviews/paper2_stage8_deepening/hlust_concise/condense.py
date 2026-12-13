"""Assemble the concise edition from the review manuscript and its frozen trial CSV."""
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
import csv, gzip, re

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "hlust_submission_20261213"
source = (BASE/"manuscript.md").read_text(encoding="utf8")
source = re.sub(r"在每档 100 条配对轨迹上，[^\n]*", "", source, count=1)
source = re.sub(r" On 100 paired trajectories per setting,[^\n]*", "", source, count=1)
archive = defaultdict(list)
with gzip.open(BASE/"data/per_trial.csv.gz", "rt", encoding="utf8") as stream:
    for row in csv.DictReader(stream):
        archive[int(row["Z"]), row["group"], row["method"]].append(row)

def number(rows, key):
    return sum(int(r[key]) for r in rows)

def precision(rows):
    mse = mean(float(r["mse"]) for r in rows)
    nominal = mean(float(r["nominal"]) for r in rows)
    return mse, 100*(1-mse/nominal)

def table(headers, rows):
    return "\n".join("| " + " | ".join(map(str,row)) + " |" for row in [headers,["---"]*6,*rows])

fixed = []
random = []
for z in (2,4):
    for method, label in [("NOM","NOM"),("PC","PC (99%)"),("PC_strict","PC (99.95%)"),("AF","AF"),("SIBC","SIBC")]:
        rows = [r for i in range(1,5) for r in archive[z,"fixed"+str(i),method]]
        assert len(rows)==8000
        mse, improvement = precision(rows)
        wait = "—" if method in ("NOM","AF") else str(int(median(int(r["wait"]) for r in rows)))
        fixed.append([z if method=="NOM" else "",label,f"{mse:.5f} ({improvement:.1f}%)",wait,number(rows,"full_single"),number(rows,"actual")])
    for small in (False,True):
        for method,label in [("point_step","点估计"),("SIBC","区间 (SIBC)")]:
            rows = [r for i in range(2 if small else 6) for r in archive[z,"random"+str(i),method]]
            assert len(rows)==(2000 if small else 6000)
            _,improvement=precision(rows)
            random.append([z if not small and method=="point_step" else "",
                           ("小幅值 (0.10–0.20)" if small else "全部 (0.10–0.35)") if method=="point_step" else "",
                           label,f"{improvement:.2f}",number(rows,"full_single"),number(rows,"actual")])

t1=table(["Z / (cm⁻²)","方法","窗口 MSE / cm² (降幅)","中位等待 / 步","全程条件恶化 / 条","实际窗口恶化 / 条"],fixed)
t2=table(["Z / (cm⁻²)","攻击幅值 / cm","步长策略","窗口 MSE 降幅 / %","全程条件恶化 / 条","实际窗口恶化 / 条"],random)
old4=source[source.index("## 4　"):source.index("## 5　")]
model=old4[old4.index("$$"):old4.index("$$",old4.index("$$")+2)+2]
section = r"""## 4　双容液位仿真

### 4.1　模型、对照方法与评价指标

以两容器相对工作点的液位偏差为状态，仅测量第一容器液位。采样周期为 1 s，离散系统矩阵为

MODEL

取 $\mathbf C=[1,0]$、$\mathbf m_0=\mathbf 0$、$\mathbf P_0=0.25\mathbf I$、$\mathbf Q=0.0025\mathbf I$、$R=0.02$，方差单位为 cm²。泵输入从 $[0.15,0.05]^{\mathsf T}$ 开始，每 60 步与 $[0.08,0.05]^{\mathsf T}$ 交替。取 $Z=2,4\text{ cm}^{-2}$、$|b|\leq0.35\text{ cm}$、$a_{\max}=1\text{ cm}$ 和 $\varepsilon=0.01$。参考似然比取 41 个等距幅值节点，权重正比于 $b_r^2$，两端减半后归一化。候选方向采用 $\pm0.07l\text{ cm}$（$l=1,\ldots,5$），连续幅值检验见附录 B。

各方法共用标称滤波器（NOM）的预测值、观测信息集和输出限幅。点补偿（PC）在量测到达时对连续幅值求最大似然估计，超过门限后修正输出，未触发时递推已有修正量。两档 PC 门限分别取每组 20 000 条独立无攻击轨迹全程最大统计量的 99% 和 99.95% 分位数。增广偏置滤波（AF）将偏置建模为随机游走，初始方差为 $10^{-4}\text{ cm}^2$，增量方差经预先灵敏度对比取为同一数值；发送时匹配后验前两阶矩，未触发时按等效量测更新。

每条仿真轨迹长 2 000 步。固定起点试验从第 50 步施加偏置，四种幅值 $\pm0.25$、$\pm0.35\text{ cm}$ 各有 2 000 条轨迹；另设每档 10 000 条无攻击轨迹。窗口 MSE 是两个液位平方误差之和在攻击后 512 步及仿真轨迹上的均值。全程条件恶化统计至少一次单步条件 MSE 高于标称估计的轨迹数，实际窗口恶化统计按真实液位计算的窗口 MSE 高于标称估计的轨迹数；判定余量均为 $10^{-10}\text{ cm}^2$。窗口内未发生补偿的轨迹按等待 512 步计入中位数。

### 4.2　典型轨迹中的动态补偿

图 2 选取 $Z=2\text{ cm}^{-2}$、$b=+0.35\text{ cm}$ 下等待时间为组内中位数的一条轨迹。第 231 步确认方向后，连续 16 步未收到量测，单位响应随滤波动态衰减，补偿步长平滑回落；第 248 步量测到达后步长再次上升。因此，恒定偏置也需要随时间调整补偿量。图 2（d）中，条件 MSE 改善量不低于在线下界，非零补偿时下界为正。

![](figures/fig2_mechanism.png)

**图 2　典型轨迹的估计误差、补偿步长及条件改善量**

**Fig. 2　Estimation errors, compensation step and conditional improvement**

注　估计误差为估计值减真实值。灰带表示首次补偿前的等待期，图 2（c）底部短线表示量测到达。

### 4.3　固定起点攻击下的估计性能

SIBC 无需用无攻击样本离线标定门限。两档固定起点试验中，SIBC 使窗口平均 MSE 较标称估计分别降低 15.3% 和 26.5%，每档 8 000 条轨迹的 2 000 步全程均未观察到单步条件 MSE 增大（表 1）。少数轨迹的实际窗口误差仍高于标称滤波，因为单次后验残差会使实际平方误差围绕条件均值波动。

**表 1　固定起点攻击下的精度、等待时间与恶化轨迹数**

**Table 1　Accuracy, waiting time and error increases for fixed-onset attacks**

TABLE1

注　每档 8 000 条轨迹，窗口为第 50–561 步，全程为 2 000 步。括号内降幅相对 NOM，AF 持续修正。

![](figures/fig3_mean_mse.png)

**图 3　固定起点攻击后前 800 步的平均 MSE**

**Fig. 3　Mean MSE over the first 800 post-onset steps**

注　每档 8 000 条轨迹。细线为逐时刻均值，主线为 15 步居中滑动均值，PC 曲线采用 99% 分位数门限。

图 3 中，SIBC 在方向确认前保持标称输出，故初期误差下降慢于 PC；在 $Z=4\text{ cm}^{-2}$ 下，其后段平均 MSE 低于 AF。按主试验全部 1 950 个攻击后采样点平均，两档 SIBC 与 PC 的差距均缩小，PC 的整段均值仍较低。即使将 PC 门限提高至 99.95% 分位数，使无攻击误补偿频次与 SIBC 接近，PC 在两档攻击试验中仍分别有 570 条和 720 条轨迹出现单步条件 MSE 增大。提高门限能推迟启动，但不能约束辨识不足时的补偿步长。

两档上行量测发送率分别为 5.1% 和 9.4%（不计下行反馈及标志同步），从注入偏置至首次补偿（含当步）平均接收约 11–13 次受攻击量测。在每档 50 条固定起点攻击轨迹上统计单线程在线计算耗时，两档单步均值分别为 0.25 和 2.99 ms，实测最大单步耗时低于 0.39 s，满足 1 s 采样周期要求。

### 4.4　攻击幅值不确定时的步长对照

随机攻击起点从第 0–224 步等概率抽取，幅值绝对值分别在 0.10–0.20、0.20–0.30 和 0.30–0.35 cm 内均匀抽取，每组正负幅值各 1 000 条。在相同补偿时刻、方向和限幅下，对照步长取最近一次通过检验的点估计偏差递推至当前时刻后的非负投影。

**表 2　随机起点下区间步长与点估计步长的比较**

**Table 2　Interval and point-estimate steps for random-onset attacks**

TABLE2

注　每档全部 6 000 条，小幅值组 2 000 条；指标同表 1。其余两组中，两种步长发生单步条件 MSE 增大的轨迹数相同。

小幅值攻击下，可行幅值范围较宽，点估计容易高估当前偏差。区间步长仅修正各候选偏差沿给定方向共有的分量，使两档全程出现单步条件 MSE 增大的小幅值轨迹数分别由 58 和 30 减至各 1 条，均减少逾 90%（表 2）。中、大幅值组的两种步长在该项计数上持平；合计全部幅值，区间步长的窗口 MSE 降幅分别少 3.54 和 3.88 个百分点，实际窗口误差高于标称滤波的轨迹数均减少逾半。

在无攻击试验的误启动轨迹上，区间步长的最大单步条件损失分别为点估计步长的约 1/104 和 1/10。随机起点试验中，两档分别有 2 条和 3 条轨迹在攻击前误启动，随后多次出现单步条件 MSE 增大。定理 1 给出了误启动概率上界，误选方向的持续时间仍需进一步约束。

"""
section=section.replace("MODEL",model).replace("TABLE1",t1).replace("TABLE2",t2)
source=source.replace(old4,section)
source=source.replace("连续幅值检验见附录 B","连续幅值检验的计算见附录 B")
start=source.index("## 附录 A")
end=source.index("## 参考文献",start)
source=source[:start]+(HERE/"appendices.md").read_text(encoding="utf8").strip()+"\n\n"+source[end:]
(HERE/"manuscript.md").write_text(source,encoding="utf8",newline="\n")
