"""Revise the clean edition using only frozen 2000 s data."""
from pathlib import Path
import json,re

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"hlust_clean"
source=(BASE/"manuscript.md").read_text(encoding="utf8")
audit=json.loads((HERE/"data/archive_audit.json").read_text(encoding="utf8"))

def paragraph(prefix,value):
    global source
    source,n=re.subn(r"(?m)^"+re.escape(prefix)+r"[^\n]*",lambda _:value,source,count=1)
    assert n==1,prefix

source=source.replace("可还约束估计误差","还可约束估计误差")
paragraph("本文从两个方面",r"本文开展两项研究。（1）按首个受攻击量测的发送序号合并候选起点，递推攻击引起的估计偏差，利用可信事件信息检验补偿方向并将结果转化为幅值区间约束，从而避免求出完整的连续可行边界；检验门限随观测在线更新。（2）建立给定方向下的可补偿条件与最坏情形最优限幅补偿律，结合参数保留概率界[28,29]，给出有限时域条件 MSE 的概率保证。补偿器只修正监测输出，不改变标称滤波与触发机制。")
# Keep numeric units in figure captions and table headings.
def omit_units(value):
    value=re.sub(r"\\[,;! ]*\\(?:mathrm|text)\{(?:cm| cm)\}(?:\^\{[−-]?\d+\}|\^[−-]?\d+)?","",value)
    value=re.sub(r"(?<=\d)\s*cm(?:²|⁻²)?","",value)
    return value
para_parts=source.split("\n\n")
for i,p in enumerate(para_parts):
    eligible=p.startswith(("**摘要**","**Abstract**"))
    if eligible: para_parts[i]=omit_units(p)
source="\n\n".join(para_parts)
source=source.replace("双容液位仿真中","双容液位数值仿真中")
source=source.replace("随机起点对照中，区间补偿减轻了小幅值攻击下的过量修正。","随机起点小幅值对照中，全程发生瞬时条件 MSE 增大的仿真次数分别由 58 次和 30 次降至各 1 次。",1)
source=source.replace("Under random onsets, interval-based correction mitigated overcompensation at small attack amplitudes.","For small biases with random onsets, the numbers of simulations with an instantaneous conditional MSE increase over the full horizon fell from 58 and 30 to one in each setting.")
source=source.replace("In two-tank simulations","In numerical simulations of a two-tank model")
source=source.replace("未触发时，标称新息为零，","记 $\\mathbf P_t$ 为标称滤波协方差。未触发时，标称新息为零，").replace("但估计误差协方差仍需更新","但标称滤波协方差仍需更新")
paragraph("给定同一触发标志",r"给定同一触发标志，两种滤波采用相同的量测或等效量测噪声方差，协方差递推和增益相同。$\mathbf P_t$ 在已知真实参数时等于条件后验协方差；对含未知攻击的标称估计，它表示滤波器按标称模型递推的协方差。合并两式得到偏差递推，令 $b=1$ 并由零初值归纳即得式（5）。")
paragraph("记条件估计偏差为",r"已知真实参数时的条件状态均值为 $\hat{\boldsymbol{x}}_t^\theta=\mathbb E_\theta[\boldsymbol x_t\mid\mathcal H_t]$，故条件估计偏差为 $\boldsymbol\delta_t=\mathbb E_\theta[\boldsymbol e_t\mid\mathcal H_t]=\hat{\boldsymbol x}_t-\hat{\boldsymbol x}_t^\theta$。取单位补偿方向 $\|\boldsymbol d\|_2=1$、补偿量 $\boldsymbol a_t=\lambda\boldsymbol d$，其中 $\lambda\geq0$，则式（4）化为")
paragraph("其中 $2\\lambda",r"式中 $2\lambda\boldsymbol d^{\mathsf T}\boldsymbol\delta_t$ 反映沿所选方向修正估计偏差带来的条件 MSE 改变量，$\lambda^2$ 是展开误差平方后产生的二次项。当方向投影非正时无法改善条件 MSE；投影为正时，$\lambda$ 过大会造成过量修正。")
source=source.replace(r"\lambda_{t} = \min\{ s_{t},\lambda_{\max}\}",r"\lambda_t=\min\{\lambda_{\max},\max(0,s_t)\}")
source=source.replace(r"补偿幅值 $\lambda_t=\min\{s_t,\lambda_{\max}\}$",r"补偿幅值 $\lambda_t=\min\{\lambda_{\max},\max(0,s_t)\}$")
source=source.replace("为在连续监测中控制多次检验的总误排除概率，","真实参数一旦被误排除，补偿将失去改善保证，因此须控制有限时域内的总误排除概率。")
# Clearly distinguish all historical onset hypotheses from previously stored correction intervals.
source=source.replace("首次确认正下界时，因 $h_{t} > 0$，已排除尚无量测受攻击的情形。","似然检验的候选序号随接收量测持续增加。首次确认正下界后，补偿区间集合只保留并收紧已有序号，不加入新的序号；式（13）仍检验全部已到达的序号。")
source=source.replace("此后式（14）只收紧已有区间，式（13）仍检验所有已到达的序号。","")
paragraph("**1）",r"**1）　标称滤波与偏差递推。**　各采样时刻更新标称估计；收到量测时在似然检验候选池中新建一个序号，其历史响应和对数似然比初值置零。先用前一时刻响应更新全部候选的对数似然比，再按式（5）递推响应，按式（10）更新 $E_t,h_t$。")
paragraph("**2）",r"**2）　方向与区间更新。**　量测到达且 $h_t>0$ 时，按式（12）提议方向，用式（13）检验全部候选序号。通过后，首次初始化补偿区间，此后只对已有补偿区间按式（14）求交；交集非空时保存新方向与区间，否则保留原值并标记当前时刻暂停补偿。")
paragraph("**3）",r"**3）　输出补偿。**　若当前交集全空标记成立、尚无方向或补偿区间，取 $\boldsymbol a_t=\mathbf0$；其余情况按式（7）、（8）求 $\lambda_t$，取 $\boldsymbol a_t=\lambda_t\boldsymbol d$。输出 $\hat{\boldsymbol x}_t-\boldsymbol a_t$，下一时刻预测仍使用标称估计。")
source=source.replace("**注**　未触发或未确认新下界时，沿用已有方向和区间。若式（14）中的交集全部为空，保留原方向和区间，仅当前时刻暂停补偿。","**注**　未触发、方向检验失败或数值未决时，沿用已保存的方向和区间。交集全空时仅当前时刻暂停补偿，后续恢复使用原值。")
# New normal-operation table is Table 2. Existing amplitude comparison is Table 3.
source=source.replace("表 2","表 3").replace("Table 2","Table 3")
normal_index={(v["Z"],v["method"]):v for v in audit["normal"]}
normal_rows=[]
for method in ("NOM","PC","PC_strict","AF","SIBC"):
    values=[normal_index[z,method] for z in (2,4)]
    normal_rows.append([values[0]["label"],
        *[value for v in values for value in (str(v["nonzero"]),f'{v["window_mse"]:.7f}',f'{v["maximum_loss"]:.6f}')]])
def markdown_table(headers,rows):
    return "\n".join("| "+" | ".join(row)+" |" for row in [headers,["---"]*len(headers),*rows])
normal_table=markdown_table(
    ["方法","非零补偿 / 次","平均 MSE / cm²","最大条件损失 / cm²",
     "非零补偿 / 次","平均 MSE / cm²","最大条件损失 / cm²"],normal_rows)
insert=("\n\n**表 2　无攻击时的输出修正与估计误差**\n\n"
        "**Table 2　Output correction and estimation errors without attacks**\n\n"+normal_table+
        "\n\n注　左、右三列分别为 $Z=2$ 和 $Z=4$，每档 10 000 次无攻击仿真。补偿次数与最大损失统计全程 2 000 s，平均 MSE 沿用第 50–561 s 评价时段，AF 持续修正。\n\n")
anchor="![](figures/fig3_mean_mse.png)"
source=source.replace(anchor,insert+anchor,1)
paragraph("两档上行量测发送率","两档上行量测发送率分别为 5.1% 和 9.4%（仅计上行量测），首次补偿前含当前时刻平均收到约 11–13 个受攻击量测。在 Intel Core Ultra 9 285H 处理器上，采用 MSVC C++17 单线程双精度实现。每档 50 次固定起点仿真的平均采样时刻计算耗时分别为 0.25 和 2.99 ms，受检样本最大计算耗时低于 1 s 采样周期。")
source=source.replace("对照方法沿用 SIBC 的补偿时刻、方向与限幅","对照方法采用与 SIBC 相同的补偿启用条件、方向及限幅")
source=source.replace("在相同补偿时刻","在相同补偿启用条件")
# Numerical lower-bound check is restricted to actually saved full-time traces.
source=source.replace("少数试验的实际窗口误差仍高于标称滤波，因为单次后验残差会使平方误差围绕条件均值波动。",
    r"对已保存完整逐时刻数据的 $b=+0.35$ 组核查，两档各 2 000 次仿真均未出现 $\Delta_t<\|\boldsymbol a_t\|_2^2$（沿用 $10^{-10}$ 比较余量）；该核查范围与表 1 的全部固定攻击试验不同。少数试验的实际窗口误差仍受随机后验残差影响。")
source=source.replace("两档分别有 2 次和 3 次仿真在攻击前误启动，随后多次出现瞬时条件 MSE 增大。","两档分别有 2 次和 3 次仿真在攻击前误启动，随后多次出现瞬时条件 MSE 增大。")
append=(r"五次误启动的 $L_{\max}=\max_t(-\Delta_t)_+$ 为 $3.72\times10^{-5}$–$9.02\times10^{-3}$，"
        r"超过判定余量的累计时长为 44–1 839 s。归档未保存累计负改善量 $L_{\mathrm{cum}}=\sum_t(-\Delta_t)_+$ 的精确值；"
        r"由峰值、计数及其余时刻的比较余量可得各次上界，其范围为 $1.64\times10^{-3}$–$1.64\times10^1$，不将上界当作实测累计损失。")
source=source.replace("定理 1 给出误启动概率上界，误选方向的持续时间仍需约束。",append+"定理 1 给出误启动概率上界，误选方向的持续时间仍需约束。")
conclusion="与点估计补偿相比，所提方法需要积累更多观测信息，首次补偿较晚，平均估计精度有所降低，但能有效抑制参数辨识不足引发的有害补偿。"
source=source.replace("本文方法适用于标量量测、恒定偏置与开环监测输出。",conclusion+"本文方法适用于标量量测、恒定偏置与开环监测输出。")
# Unit convention is applied to prose paragraphs only, never to table headers/axes.
section4_start=source.index("## 4　")
section4_end=source.index("## 附录 A")
lead=("本节基于双容液位耦合数值模型开展仿真，采样周期 $T_s=1\\text{ s}$（采样时刻 $t$ 与物理时间数值对应）。"
      "除特别说明外，液位状态、偏置与补偿幅值单位均为 cm，方差与均方误差单位均为 cm²，触发参数 $Z$ 单位为 cm⁻²，下文数值叙述不再重复标注。")
source=source.replace("以两容器相对工作点的液位偏差为状态，仅测量第一容器液位。采样周期 $T_s=1\\,\\mathrm{s}$，离散系统矩阵为",
                      lead+"仅测量第一容器液位，离散系统矩阵为")
def strip_units(p):
    p=re.sub(r"(?:\\(?:,|;|!|quad))?\\(?:text|mathrm)\{\s*cm\s*\}(?:\^\{[−-]?\d+\}|\^[−-]?\d+)?","",p)
    p=re.sub(r"(?<=\d)\s*cm(?:²|⁻²)?","",p)
    return p
blocks=source.split("\n\n")
in_experiments=False
for i,p in enumerate(blocks):
    if p.startswith("## 4　"):in_experiments=True
    if p.startswith("## 附录 A"):in_experiments=False
    if p.startswith(("**摘要**","**Abstract**")) or (in_experiments and not p.startswith(("|","**表","**Table","**图","**Fig","注　","$$")) and "本节基于" not in p):
        blocks[i]=strip_units(p)
source="\n\n".join(blocks)
source=source.replace("，方差单位为 cm²","").replace("每 60 s与","每 60 s 与").replace("800 s的平均","800 s 的平均")
source=source.replace("双容液位仿真中","双容液位数值仿真中")
source=source.replace("随机起点对照中，区间补偿减轻了小幅值攻击下的过量修正。","随机起点小幅值对照中，全程发生瞬时条件 MSE 增大的仿真次数分别由 58 次和 30 次降至各 1 次。")
source=source.replace("For each fixed","For each fixed")
source=source.replace("Under random onsets, interval-based correction mitigated overcompensation at small attack amplitudes.",
    "For small biases with random onsets, the numbers of simulations with an instantaneous conditional MSE increase fell from 58 and 30 to one in each setting.")
source=source.replace("In two-tank simulations","In numerical simulations of a two-tank model")
start=source.index("## 附录 A")
end=source.index("## 参考文献",start)
source=source[:start]+(HERE/"appendices.md").read_text(encoding="utf8").strip()+"\n\n"+source[end:]
source=source.replace("11: 342–352","11: 342-352")
source=re.sub(r"(?m)^(\[\d+\])\s+",r"\1\t",source)
source=source.replace("杨文.  ","杨文. ").replace(" [J]","[J]")
assert source.count(r"\tag{15}")==1
assert not re.search(r"轨迹|步|条(?!件)",source)
(HERE/"manuscript.md").write_text(source,encoding="utf8",newline="\n")
