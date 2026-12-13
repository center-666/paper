"""Derive journal text and figure settings from the concise edition."""
from pathlib import Path
import re
base=Path(__file__).resolve().parent
src=base.parent/'hlust_concise'
s=(src/'manuscript.md').read_text(encoding='utf8')
def para(prefix, value):
    global s
    s,n=re.subn('(?m)^'+re.escape(prefix)+'[^\n]*',lambda _:value,s,count=1)
    assert n,prefix
def block(first,last,value):
    global s
    i=s.index(first);j=s.index(last,i)
    s=s[:i]+value.strip()+'\n\n'+s[j:]
para('**摘要**',r"""**摘要**　随机事件触发远程状态估计中，上行量测间歇到达，恒定偏置攻击的起始时刻与幅值难以同时确定。本文提出安全区间偏置补偿方法（SIBC）。接收端递推单位偏置响应，利用可信触发标志和接收量测的联合似然在线检验补偿方向，更新各候选起点的攻击幅值区间，无需无攻击样本离线标定门限。估计偏差沿给定方向的最小投影给出可补偿的充要条件，并确定使最坏情形改善量最大的限幅补偿幅值。在模型准确、触发标志与下行预测可信且连续幅值检验有效时，对任一固定真实攻击参数，以至少 $1-\varepsilon$ 的概率保证有限时域内各时刻的条件均方误差（MSE）不高于标称估计，且每次非零补偿均使其严格降低。双容液位仿真中，$\varepsilon=0.01$ 时，在 $Z=2$ 和 $4\,\mathrm{cm}^{-2}$ 下，SIBC 使攻击后 512 s 的平均 MSE 分别降低 15.3% 和 26.5%。每档 8 000 次固定起点仿真的 2 000 s 全程均未观察到瞬时条件 MSE 增大；随机起点对照中，区间补偿减轻了小幅值攻击下的过量修正。""")
para('**Abstract**',r"""**Abstract**　Intermittent uplink measurements make the onset and amplitude of a constant bias attack difficult to identify jointly in stochastic event-triggered remote state estimation. We propose safe interval bias compensation (SIBC). The receiver propagates a unit bias response and uses the joint likelihood of trusted trigger indicators and received measurements to test a correction direction and update the bias intervals for candidate onset times. The test threshold is computed online without attack-free calibration. The minimum projection of the estimation bias gives a necessary and sufficient condition for correction along the chosen direction and determines the bounded correction magnitude that maximizes the worst-case improvement. Given an accurate model, trusted trigger indicators and downlink predictions, and valid continuous-amplitude tests, the conditional mean-square error (MSE) never exceeds that of the nominal estimate over a finite horizon with probability at least $1-\varepsilon$ for each fixed true attack parameter. On this event, every nonzero correction strictly reduces the conditional MSE. In two-tank simulations at $\varepsilon=0.01$, SIBC reduced the mean MSE over the first 512 s after attack onset by 15.3% and 26.5% relative to the nominal estimate at $Z=2$ and $4\,\mathrm{cm}^{-2}$, respectively. No instantaneous conditional MSE increase was observed over 2000 s in the 8000 fixed-onset simulations per setting. Under random onsets, interval-based correction mitigated overcompensation at small attack amplitudes.""")
para('在化工过程监测','在化工过程监测和智能电网中，无线传感器需在带宽与能耗约束下向远端估计器传输量测。当量测接近预测值时，上传量测带来的估计修正通常较小。高斯型随机事件触发机制使发送概率随新息幅值增大，同时允许接收端利用未触发信息，在线性高斯条件下保持卡尔曼滤波递推结构[1]。相关研究还考察了新息量化、多传感器调度、非线性估计和后验信息的利用[2–5]。')
para('针对未知偏置及数据篡改','递推偏置滤波可在线估计未知偏置[15]，广义似然比方法可检测突变并估计突变参数[16]。在量化通信和切换观测下，编码信息及篡改过程的转移规律可用于攻击辨识与补偿[17–21]。多源时空关联[22–23]、间歇认证[24]和状态约束[25]可进一步约束估计误差，集员融合给出误差的概率椭球界[26]，节点间残差交换则利用邻居信息修正估计[27]。单传感器缺少空间冗余，当间歇观测仍与多组攻击参数相符时，按一组参数修正可能增大其余参数下的估计误差。')
para('针对上述问题','本文从两个方面研究这一问题。（1）按首个受攻击量测的发送序号合并候选起点，建立状态估计偏差的递推关系，利用可信触发信息与接收量测在线检验方向、更新攻击幅值区间。（2）根据给定方向上的最小投影确定可补偿条件和最优限幅补偿幅值，结合参数保留概率界[28,29]，建立有限时域条件均方误差的概率保证。')
para('传感器接收的下行预测值','')
s=s.replace(r'标称滤波器和输出补偿器共用 $\mathcal{H}_t$（图 1）。','')
para('收到量测时取',r'收到量测时取 $R_1=R$，未触发时以共享预测值作等效量测，取 $R_0=R+1/Z$ [1]。更新式中仅在 $\gamma_t=1$ 时计算接收新息，$\gamma_t=0$ 时修正项取零。')
s=s.replace(r'\mathbf{K}_{t}\left( {\bar{z}}_{t} -',r'\gamma_t\mathbf{K}_{t}\left( z_t -').replace('^{+}','^{+}')
s=re.sub(r'(\\mathbf\{P\}_\{[^}]*\})\^\{\+\}',r'\1',s)
para('其中，$a_{\\max}',r'式（3）中 $a_{\max}>0$ 为输出限幅，标称滤波器与补偿器并行使用同一观测信息集（图 1）。补偿结果仅用于监测，状态预测和传感器触发仍由标称估计决定。')
para('当步偏置通过','')
para('首个受攻击量测相同','若采样时刻 $t=10,11,12$ 均未触发且 $t=13$ 发送，则在 $t=10$ 与 $t=12$ 开始的同幅值攻击影响同一首个量测，具有相同的估计偏差与观测似然，故可合并这两个候选起点。')
block('令 $\\mathbf F_t=','**证明**　将标称滤波',r"""**引理 1（恒定偏置攻击下的估计偏差递推关系）**　在假设 1、2 下，令 $\mathbf F_t=(\mathbf I-\mathbf K_t\mathbf C)\mathbf A$。自首个受攻击量测到达时刻 $t_j$ 起，估计偏差和单位偏置响应满足

$$
\begin{aligned}
\boldsymbol{\delta}_t &= \mathbf F_t\boldsymbol{\delta}_{t-1}+\gamma_t\mathbf K_t b,\\
\mathbf G_{j,t} &= \mathbf F_t\mathbf G_{j,t-1}+\gamma_t\mathbf K_t,\\
\boldsymbol{\delta}_t &= b\mathbf G_{j,t}.
\end{aligned}\tag{5}
$$

初值为 $\boldsymbol{\delta}_{t_j-1}=\mathbf G_{j,t_j-1}=\mathbf 0$。""")
para('收到量测时，已知真实参数可还原',r"""给定同一触发标志，两种滤波器采用相同的量测或等效量测噪声方差，故协方差递推和滤波增益相同。合并两式得到偏差递推关系；令 $b=1$ 并由零初值归纳，即得式（5）。

未触发时，已有偏差随 $\mathbf F_t$ 传播。收到量测时，当前偏置还通过 $\mathbf K_t b$ 进入估计，故恒定偏置所需的补偿量随时间变化。""")
block('未触发信息也能','为在连续监测中',r"""记 $\ell_{j,t}(b)$ 为候选参数 $(j,b)$ 相对无攻击模型的观测对数似然比。发送时计入触发与接收量测的联合密度；未触发时，令 $r_{j,t}=\mathbf C\mathbf A\mathbf G_{j,t-1}$，对数似然比增量为 $-b^2r_{j,t}^2/[2(S_t+1/Z)]$。预测偏移 $br_{j,t}$ 的绝对值越大，未触发的概率越低。因此连续未触发信息可约束攻击幅值大小，但仅凭该项无法区分正负。推导见附录 A。""")
s=s.replace(r'\bar{\lambda}',r'\lambda_{\max}').replace(r'\mathbf{d}_{\mathrm{new}}',r'\tilde{\boldsymbol{d}}').replace(r'\boldsymbol d_{\mathrm{new}}',r'\tilde{\boldsymbol{d}}').replace(r"I_{j}^{+} = I_{j}",r"I_j \leftarrow I_j")
s=s.replace(r'\|\boldsymbol{e}_t^{\mathrm c}\|_2^2\mid',r'\|\boldsymbol{e}_t-\boldsymbol{a}_t\|_2^2\mid')
s=s.replace(r'\min_{j\in\mathcal{J},\,b\in[L_j,U_j]}',r'\min_{\substack{j\in\mathcal J\\b\in[L_j,U_j]}}')
s=s.replace('各上限改为','将上限改为')
para('将这两个分支分别',r'发送和未触发分支分别与 $b=0$ 下的密度或概率相比，得到当前时刻的对数似然比增量。')
# Write the difference on the preceding line to keep the case expression within a column.
s=s.replace(r'\ell_{j,t}(b)-\ell_{j,t-1}(b)='+'\n'+r'\begin{cases}',r'\begin{aligned}'+'\n'+r'&\ell_{j,t}(b)-\ell_{j,t-1}(b)\\'+'\n'+r'&=\begin{cases}').replace(r'D_{j,t}+',r'\dfrac{2\tilde y_t\mu_{j,t}-\mu_{j,t}^2}{2S_t}+').replace(r'\end{cases}'+'\n'+r'\tag{A3}',r'\end{cases}\end{aligned}\tag{A3}')
s=s.replace(r"\psi''(x)=Z\frac{\phi(u)}{(\mathrm e^u-1)^2},"+'\n'+r'\quad \phi(u)=\mathrm e^u(1-2u)-1.',r"\psi''(x)=Z\frac{\mathrm e^u(1-2u)-1}{(\mathrm e^u-1)^2}.")
para('由于 $\\phi(0)',r"分子在 $u=0$ 时为零，其导数为 $-\mathrm e^u(1+2u)<0$（$u>0$），故 $\psi''(x)<0$。每个已到达的候选序号至少含一个发送项，因此 $f$ 在各分段内部严格凹。")
para('每条仿真轨迹长',r'仿真时长为 2 000 s。固定起点试验在 $t=50\,\mathrm{s}$ 注入偏置，每档对 $\pm0.25$、$\pm0.35\text{ cm}$ 各进行 2 000 次蒙特卡洛仿真，另进行 10 000 次无攻击仿真。窗口 MSE 为两液位平方误差之和在攻击后 512 s 评价时段及全部仿真中的均值。全程条件恶化指仿真期间至少一次瞬时条件 MSE 高于标称估计，实际窗口恶化指该次仿真的窗口 MSE 高于标称值，比较余量为 $10^{-10}\text{ cm}^2$。窗口内未补偿时，补偿延迟按 512 s 计入中位数。')
para('图 2 选取',r'图 2 给出 $Z=2\,\mathrm{cm}^{-2}$、$b=+0.35\,\mathrm{cm}$ 时补偿延迟等于组内中位数的一次仿真。接收端在 $t=231\,\mathrm{s}$ 确认方向，随后连续 16 个采样时刻未收到量测，单位响应衰减，补偿幅值随之回落。$t=248\,\mathrm{s}$ 量测再次到达后，补偿幅值回升。图 2（d）中条件 MSE 改善量始终不低于在线下界，非零补偿时下界为正。')
para('SIBC 无需用无攻击样本',r'SIBC 无需用无攻击样本离线标定门限。两档固定起点试验中，攻击后 512 s 的平均 MSE 较标称估计分别降低 15.3% 和 26.5%，每档 8 000 次蒙特卡洛仿真在 2 000 s 内均未观察到瞬时条件 MSE 增大（表 1）。少数试验的实际窗口误差仍高于标称滤波，因为单次后验残差会使平方误差围绕条件均值波动。')
para('图 3 中，',r'图 3 中，SIBC 在方向确认前保持标称输出，初期误差下降慢于 PC；当 $Z=4\,\mathrm{cm}^{-2}$ 时，其后段平均 MSE 低于 AF。将 PC 门限提高至 99.95% 分位数后，无攻击误补偿频次与 SIBC 接近，但两档固定攻击试验中仍分别有 570 次和 720 次仿真出现瞬时条件 MSE 增大。提高门限可以推迟启动，却不能限制辨识不足时按单点估计选取的补偿幅值。')
para('两档上行量测发送率','两档上行量测发送率分别为 5.1% 和 9.4%（仅计上行量测），从注入偏置至首次补偿（含该时刻）平均接收约 11–13 个受攻击量测。在每档 50 次固定起点攻击仿真中，单线程实现每个采样时刻的平均计算耗时分别为 0.25 和 2.99 ms，实测最大耗时低于 0.39 s，均满足 1 s 采样周期要求。')
para('随机攻击起点从',r'攻击起始时间从 $0,1,\ldots,224\,\mathrm{s}$ 中等概率抽取。攻击幅值的绝对值在 0.10–0.20、0.20–0.30 和 0.30–0.35 cm 内分别均匀抽取，各组正负偏置各进行 1 000 次仿真。对照方法沿用 SIBC 的补偿时刻、方向与限幅，以最近一次通过检验的点估计偏差递推至当前时刻后的非负投影确定补偿幅值。')
para('小幅值攻击下','小幅值攻击下，可行幅值范围较宽，按点估计容易高估偏差。区间策略仅修正各候选偏差沿给定方向共有的分量，使两档小幅值组中发生瞬时条件 MSE 增大的试验分别由 58 次和 30 次减至各 1 次，均减少逾 90%（表 2）。合计全部幅值，区间策略的窗口 MSE 降幅分别少 3.54 和 3.88 个百分点，实际窗口恶化的试验次数均减少逾半。')
para('在无攻击试验的误启动','无攻击时，区间策略的最大瞬时条件损失降低约一至两个数量级，两档分别降至点估计策略的 1% 和 10% 左右。随机起点试验中，两档分别有 2 次和 3 次仿真在攻击前误启动，随后多次出现瞬时条件 MSE 增大。定理 1 给出误启动概率上界，误选方向的持续时间仍需约束。')
para('在 2 000 步固定起点',r'在 2 000 s 固定起点仿真中，$Z=2$ 和 $4\,\mathrm{cm}^{-2}$ 时，评价时段平均 MSE 分别下降 15.3% 和 26.5%，两档均未观察到瞬时条件 MSE 增大。随机起点对照中，采用区间补偿使全程发生瞬时条件 MSE 增大的试验分别由 59 次减至 2 次、由 32 次减至 3 次。本文方法适用于标量量测、恒定偏置与开环监测输出。误启动后的方向停用、多维量测及闭环反馈下的补偿仍需研究。')
para('注　每档 8 000 条轨迹，窗口','注　每档 8 000 次仿真，评价时段为攻击后 512 s，全程为 2 000 s。括号内为相对 NOM 的降幅，AF 持续修正。')
para('注　每档全部','注　每档共 6 000 次仿真，小幅值组占 2 000 次；指标同表 1。中、大幅值组中，两种策略的全程条件恶化次数相同。')
s=s.replace('采样周期为 1 s',r'采样周期 $T_s=1\,\mathrm{s}$').replace('结合有限样本概率保证理论[28,29]','结合参数保留概率界[28,29]').replace('并结合参数保留概率界[28,29]，将全时域参数保留概率界转化为有限时域条件均方误差保证','并由参数保留概率界[28,29]得到有限时域条件均方误差的概率保证')
for a,b in [
('收发时钟同步','收发端采用同一时钟基准'),('进一步','还'),('典型轨迹中的动态补偿','单次仿真中的动态补偿'),('典型轨迹的估计误差','单次仿真的估计误差'),('compensation step','correction magnitude'),('Step sizes compared','Correction magnitudes compared'),('轨迹数','仿真次数'),('恶化仿真次数','误差恶化次数'),('每档 8 000 条轨迹。','每档 8 000 次蒙特卡洛仿真。'),('20 000 条独立无攻击轨迹','20 000 次独立无攻击仿真'),('单条含噪轨迹','单次含噪仿真'),('中位等待 / 步','中位补偿延迟 / s'),('/ 条','/ 次'),('15 步居中滑动','15 s 居中滑动'),('前 800 步','前 800 s'),('over the first 800 post-onset steps','over the first 800 s after attack onset'),('步长策略','幅值策略'),('区间步长与点估计步长','区间与点估计补偿幅值'),('步长对照','补偿幅值对照'),('补偿步长','补偿幅值'),('步长','补偿幅值'),('各步均有','各采样时刻均有'),('截至本步','截至当前时刻'),('本步可行','当前时刻可行'),('端点可跨步保存','端点在后续采样时刻持续沿用'),('步骤 1','1）'),('步骤 2','2）'),('步骤 3','3）'),('（每步）','（各采样时刻）'),('其上一步响应','其前一时刻的响应'),('先用上一步响应','先用前一时刻的响应'),('本步即可使用','当前时刻即可使用'),('下一步预测','下一时刻的预测'),('仅本步','仅当前时刻'),('各步条件','各采样时刻的条件'),('整体误排概率','总误排除概率'),('构造参考过程','构造在线参考基准'),('路径分布','观测序列的联合概率分布'),('单步观测似然','当前观测的似然'),('各步先依','各采样时刻先依'),('每步的发送','各时刻的发送'),('在第 $t$ 步','在时刻 $t$'),('Mean MSE over the first 800 post-onset samples','Mean MSE over the first 800 s after attack onset')]:
    s=s.replace(a,b)
s=s.replace('因此该试验定义一个归一化的观测序列的联合概率分布','因此该试验给出了归一化的观测序列联合概率分布').replace('记所得观测序列的联合概率分布为','将所得观测序列的联合概率分布记为')
s=s.replace('512步','512 s').replace('每 60 步','每 60 s')
s=re.sub(r'\s+\[J\]', '[J]',s).replace('TSIPΝ','TSIPN')
for key in ('10.1016/j.jfranklin.2024.106817','10.1109/JSEN.2024.3393725','10.1109/TSIPN.2026.3672342'):
    assert key in s
assert not re.search(r'轨迹|步|条(?!件)',s),re.findall(r'.{0,15}(?:轨迹|步|条(?!件)).{0,15}',s)
s=re.sub(r'\n{3,}','\n\n',s)
(base/'manuscript.md').write_text(s,encoding='utf8',newline='\n')
