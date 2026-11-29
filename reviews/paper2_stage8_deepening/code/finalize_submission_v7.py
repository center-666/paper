from __future__ import annotations
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "manuscript_submission_v7.md"

INTRO = """工业信息物理系统（CPS）广泛应用于化工过程监控、智能电网及远程工业自动化，传感端与监控中心通常依托带宽受限的无线网络交换信息。在降低通信负载的同时保持估计精度，是网络化远程状态估计的重要问题。Han等[1]提出高斯型随机事件触发调度机制，远程估计器在静默时刻仍可利用事件信息获取量测相对预测中心的位置，并保持条件高斯结构。吴寒等[2]进一步利用新息统计特性设计反馈量化编码通信方法；相关研究拓展至多传感器顺序随机触发[3]、量化新息非线性事件触发估计[4]和基于后验信息的随机触发调度[5]。在采集与转发分离的工业无线链路中，事件位、时钟与共享预测中心可由认证帧头保护，但触发发送后的上行量测数据仍可能遭受恒定偏置攻击。单传感器缺少空间冗余，稀疏发送下仅报警会使估计偏差累积，直接采用点估计补偿则可能因参数误判而过补偿。

针对上述问题，现有研究仍有两方面不足。(1) **有限过渡期内缺少安全补偿。** 王彩云和李芳菲[6]研究KL散度约束下的最优线性欺诈攻击，陈佳玲和杨文[7]利用水印与残差检测识别参数不确定系统中的攻击；随机事件触发下的隐蔽攻击与单维加密研究[8-14]主要分析攻击条件或异常检测。Friedland[15]提出偏置解耦滤波，Li等[16-19]和Liu等[20]研究量化篡改下的攻击辨识与状态补偿。这些方法提供了攻击分析、检测或点补偿机制，但在参数仍有歧义的有限过渡时窗内，缺少对全部相容参数均成立的逐时刻条件MSE非恶化保证。(2) **单传感器置信约束的跨步传播容易过度保守。** 分布式偏置抑制[21]、时空信息源安全分析[22]、间歇数据认证[23]、联合虚假数据注入约束[24]及集合成员融合与残差交换[25-26]利用了多节点拓扑或额外认证信息。单传感器可信历史信息虽可借助时间一致置信序列[27]导出线性方向误差约束，但若直接采用状态空间半空间法（HS）向后传播，每当新数据包到达，因传播过程舍弃历次发送由同一恒定偏置产生的幅值相关性，就须按先验中最不利的反向幅值独立扣减，导致下界迅速减小并使补偿失效。

针对上述不足，本文提出基于固定幅值区间传播的非侵入式输出端补偿方法（FI）。该方法将线性方向约束反演至偏置参数空间，逐起点维护恒定偏置幅值区间，以保留跨发送步的幅值相关性，并结合方向保形限幅构造逐时刻条件MSE安全补偿律。第1章建立系统模型与攻击描述，第2章推导偏置响应及相容参数集，第3章分析幅值区间传播并给出补偿律，第4章通过仿真验证方法性能。"""

def take(s, left, right):
    return s.split(left, 1)[1].split(right, 1)[0].strip()

def main():
    text = PATH.read_text(encoding="utf8")
    source6 = (ROOT / "manuscript_submission_v6.md").read_text(encoding="utf8")
    abstract = re.search(r"\*\*摘　要\*\*　(.*?)\n\n\*\*关键词\*\*", text, re.S).group(1)
    refs = "## 参考文献\n" + text.split("## 参考文献", 1)[1]

    raw_model = take(source6, "## 2　问题描述与系统建模", "## 3　事件条件分布与估计偏差响应")
    raw_model = raw_model.replace("### 2.1　系统与触发后偏置攻击模型", "").strip()
    raw_model = re.sub(r"\n!\[\]\(submission_evidence/v6_figures/architecture\.png\).*?(?=\n\n)", "", raw_model, flags=re.S)
    threat = raw_model[raw_model.index("传感端在触发前取得共享中心"):]
    threat = threat.split("给定真参数", 1)[0].strip()
    threat = threat.replace("发送判决", "事件触发检验").replace("公开历史", "历史观测信息")
    threat = threat.replace("公开记录", "历史观测信息").replace("发布", "输出")
    threat = threat.replace("补偿动作", "补偿量").replace("独立抖动", "已知微扰信号")
    goal = take(raw_model, "本文的设计目标", "![](submission_evidence/v7_figures/architecture.png)")
    goal = goal.replace("公开历史", "历史观测信息").replace("当拍", "当时刻")

    notation = """## 1　问题描述与系统建模

### 1.1　符号约定与系统模型

记 $\\mathbb R^n$ 为 $n$ 维实向量空间，$I_n$ 为 $n$ 阶单位矩阵，$X^{\\mathsf T}$ 为矩阵转置。对称矩阵 $X\\succ0$（$X\\succeq0$）表示正定（半正定），定义 $\\|x\\|_W^2=x^{\\mathsf T}Wx$、$\\|x\\|_1$ 及指示函数 $\\mathbf1_{\\{\\cdot\\}}$。

""" + raw_model[:raw_model.index("名义估计器依据可信事件记录")].strip() + """

名义估计器（NOM）的预测和事件条件混合更新为
$$
\\begin{aligned}
m_t^-&=Am_{t-1}^++Bu_{t-1}, &P_t^-&=AP_{t-1}^+A^{\\mathsf T}+Q,\\\\
R_1&=R, &R_0&=R+Z^{-1},\\\\
K_{\\gamma_t,t}&=P_t^-C^{\\mathsf T}(CP_t^-C^{\\mathsf T}+R_{\\gamma_t})^{-1},\\\\
m_t^M&=m_t^-+K_{\\gamma_t,t}\\bigl(\\gamma_tz_t+(1-\\gamma_t)c_t-Cm_t^-\\bigr),\\\\
P_t^+&=(I-K_{\\gamma_t,t}C)P_t^-.
\\end{aligned}
$$
发送时使用接收量测 $z_t$，静默时使用共享中心 $c_t$ 及其等效方差 $R_0$。

### 1.2　触发后恒定偏置攻击与输出端补偿

""" + threat
    notation += """

给定真参数 $\\theta=(k,b)$，记 $\\mu_t^{\\theta,+}$ 为条件状态均值，令 $\\delta_t^+=m_t^M-\\mu_t^{\\theta,+}$。两估计的条件协方差同为 $P_t^+$，且 $\\mathbb E[\\mu_t^{\\theta,+}-x_t\\mid\\mathcal H_t,\\theta]=0$；$\\delta_t^+-a_t$ 由历史观测信息 $\\mathcal H_t$ 唯一确定。因此，
$$
\\begin{aligned}
\\mathbb E[\\|m_t^R-x_t\\|_W^2\\mid\\mathcal H_t,\\theta]
&=\\operatorname{tr}(WP_t^+)+\\|\\delta_t^+-a_t\\|_W^2,\\\\
\\mathbb E[\\|m_t^M-x_t\\|_W^2\\mid\\mathcal H_t,\\theta]
&=\\operatorname{tr}(WP_t^+)+\\|\\delta_t^+\\|_W^2.
\\end{aligned}
$$
相减并消去公共协方差项，得到条件MSE改善量
$$
\\Delta_t(a_t\\mid\\theta)=2(\\delta_t^+)^{\\mathsf T}Wa_t-a_t^{\\mathsf T}Wa_t. \\tag{3}
$$
""" + goal + """

![](submission_evidence/v7_figures/architecture.png){width="6.3in"}

**图1　随机事件触发估计与输出端补偿结构**\\\\
**Fig. 1　Stochastic event-triggered estimation and output compensation**\\\\
注：$\\gamma_t=0$ 为传感端报告的静默事件；偏置仅在触发发送后注入；补偿仅作用于估计输出。\\\\
"""

    lemma1 = take(source6, "## 3　事件条件分布与估计偏差响应", "## 4　偏置相容参数集与幅值区间传播")
    lemma1 = lemma1.replace("公开历史", "历史观测信息").replace("当拍", "当时刻").replace("接收载荷", "接收量测")

    like = take(source6, "### 4.1　联合似然与相容参数集", "### 4.2　由线性方向约束更新偏置幅值区间")
    like = like.replace("[29]", "[27]")
    like = "### 2.2　联合似然相容参数集与分段严格凹性\n\n" + like
    like = like.replace("有限或可数的预设更新时刻集合", "有限预设更新时刻集合")
    like = like.replace("公开历史", "历史观测信息").replace("公开记录", "历史观测信息")
    like = like.replace("柱事件", "两两互斥的首次排除事件")
    like = like.replace("参考预测密度的递推构造）**　本文计算采用若干固定偏置参考模型的等权混合，并用递减权重引入可能的攻击起点。", "参考预测密度的递推构造）**　类似于多模型滤波的混合预测思想，将若干固定偏置参考模型按递减权重因果混合，即可通过初等递推保证每步条件积分为1。本文据此引入可能的攻击起点。")
    like = like.replace("区间算术包络用于高精度复核，双精度分段一维搜索用于快速计算。", "数值求解仅需比较各开子区间端点与唯一驻点即可获得极大值。")
    like = like.replace("数值求解通过比较端点与驻点确定最大值；", "")
    like = like.replace("参考模型的具体幅值网格见第6节", "幅值网格设置见第4章")
    like = like.replace("数值求解通过比较端点与驻点确定最大值；", "")
    concavity_proof = (
        "令 $\\psi(u)=e^u(1-2u)-1$。则 $\\psi(0)=0$，且 "
        "$\\psi'(u)=-e^u(1+2u)<0$（$u>0$），故 $\\psi(u)<0$。"
        "代入二阶导数表达式即得其严格小于零。"
    )
    like = like.replace(
        "$$\nZ\\,\\frac{e^{\\chi_s}(1-2\\chi_s)-1}{(e^{\\chi_s}-1)^2}<0.\n$$",
        "$$\nZ\\,\\frac{e^{\\chi_s}(1-2\\chi_s)-1}{(e^{\\chi_s}-1)^2}<0.\n$$\n" + concavity_proof,
    )
    oldproof = "令 $A_t$ 为真参数在 $t$ 首次被排除的历史观测事件。将各 $A_t$ 看作完整记录空间中的两两互斥的首次排除事件后，它们两两不交；且在 $A_t$ 上 $p_\\theta^{(t)}<\\varepsilon q^{(t)}$。因此"
    newproof = "令 $A_t$ 表示真参数在时刻 $t$ 首次被排除的事件。这些事件两两互斥，且在 $A_t$ 上有 $p_\\theta^{(t)}<\\varepsilon q^{(t)}$。于是"
    like = like.replace(oldproof, newproof)
    proof_start = like.index("**证明**　令 $A_t$")
    proof_end = like.index("\n\n**注1", proof_start)
    simple_proof = "**证明**　令 $A_t$ 表示真参数在时刻 $t$ 首次被排除的事件。这些事件两两互斥，且在 $A_t$ 上有 $p_\\theta^{(t)}<\\varepsilon q^{(t)}$。于是\n$$\\Pr_\\theta\\!\\left(\\bigcup_{t\\in\\mathcal T_q}A_t\\right)=\\sum_{t\\in\\mathcal T_q}\\Pr_\\theta(A_t)\\le\\varepsilon\\sum_{t\\in\\mathcal T_q}\\mathbb Q(A_t)\\le\\varepsilon. \\quad\\text{证毕。}$$"
    like = like[:proof_start] + simple_proof + like[proof_end:]
    like = like.replace("有限或可数的预设更新时刻集合", "有限预设更新时刻集合")
    like = like.replace("任意有限或可数的预设更新时刻集合", "任意有限预设更新时刻集合")
    like = like.replace("柱事件", "事件")
    like = like.replace("无限序列递增极限", "有限事件的互斥求和")
    like = like.replace(
        "本文计算采用若干固定偏置参考模型的等权混合，并用递减权重引入可能的攻击起点。",
        "类似于多模型滤波的混合预测思想，将若干固定偏置参考模型按递减权重因果混合，即可通过初等递推保证每步条件积分为1。本文据此引入可能的攻击起点。",
    )
    like = like.replace("$$\n\\Pr_\\theta\\!\\left(\\bigcup_{t\\in\\mathcal T_q}A_t\\right)\n=\\sum_t\\int_{A_t}p_\\theta^{(t)}\n\\le\\varepsilon\\sum_t \\mathbb Q(A_t)\\le\\varepsilon,\n$$\n其中 $\\mathbb Q$ 是由归一化因果预测密度 $q_t$ 生成的参考分布。证毕。",
                        "$$\\Pr_\\theta\\!\\left(\\bigcup_{t\\in\\mathcal T_q}A_t\\right)=\\sum_{t\\in\\mathcal T_q}\\Pr_\\theta(A_t)\\le\\varepsilon\\sum_{t\\in\\mathcal T_q}\\mathbb Q(A_t)\\le\\varepsilon. \\quad\\text{证毕。}$$")
    like += "\n\n周期更新时刻的候选方向由最大似然参数对应的偏差向量构造。先计算 $p=bH_{k,t}$，再按 $\\|p\\|_\\infty$ 归一化并将分量保留六位小数；若该向量为零，则不生成候选方向。对生成的方向依次检验 $0.025\\|d_t\\|_1$、$0.05\\|d_t\\|_1$ 和 $0.10\\|d_t\\|_1$ 三个投影阈值，保留通过低投影参数排除检验的候选阈值。"

    interval = take(source6, "### 4.2　由线性方向约束更新偏置幅值区间", "### 4.3　固定幅值区间与半空间传播的分离条件")
    interval = interval.replace("公开历史", "历史观测信息").replace("静默拍", "静默时刻")
    interval = "## 3　幅值区间传播与单步安全补偿律\n\n### 3.1　半空间传播与固定幅值区间传播\n\n" + interval
    interval += "\n\n状态空间半空间法（HS）在每次新发送到达时独立选取先验内最不利幅值。令 $h_i=\\gamma_i d_i^{\\mathsf T}WK_{1,i}$，其投影下界递推为 $\\underline\\zeta_t^{\\rm HS}=\\zeta_\\tau+\\sum_{i=\\tau+1}^t\\min\\{lh_i,uh_i\\}$。固定幅值区间法（FI）则先按式（9）收紧逐起点幅值区间，再按式（10）对端点线性函数求最小值，因而保留历次发送对应同一恒定偏置的关系。"

    separation = take(source6, "### 4.3　固定幅值区间与半空间传播的分离条件", "## 5　单步条件均方误差补偿律")
    separation = separation.replace("### 3.2　固定幅值区间与半空间传播的分离条件", "### 3.2　严格性能分离条件与动力学演化特性")
    separation = "### 3.2　严格性能分离条件与动力学演化特性\n\n" + separation
    separation = separation.replace("逐拍", "逐时刻").replace("每拍", "每个时刻").replace("第 $\\tau$ 拍", "第 $\\tau$ 时刻")
    separation = separation.replace("伴随方向", "逆向传播方向（伴随向量）", 1)
    separation = separation.replace("发布补偿量", "输出补偿量").replace("动作幅值限制", "补偿幅值上限")
    separation = separation.replace("**例1**", "**推论2（静默期下界演化与系统动力学特性）**　若区间 $(\\tau,t]$ 内无新数据包发送，则 $h_i=0$、$G_{\\tau,t}=0$，故 $\\rho_{\\tau,t}=1$，FI投影下界保持不小于 $\\zeta_\\tau$。由定理2，无补偿幅值约束时的单步条件MSE改善下界为\n$$\\underline\\Delta_t=\\frac{\\underline\\zeta_t^{\\rm FI}(d_t)^2}{d_t^{\\mathsf T}Wd_t}=\\frac{\\underline\\zeta_t^{\\rm FI}(d_t)^2}{d_\\tau^{\\mathsf T}W\\Phi_{t,\\tau}^{-1}W^{-1}\\Phi_{t,\\tau}^{-\\mathsf T}Wd_\\tau}.$$ \n+当静默期转移矩阵在相应方向上收缩时，分母增大，改善下界随时间平滑衰减；若弱不稳定模态减缓该收缩，再叠加推论1所述同向发送增强，则有效补偿时域可能延长。\n+\n+**例1**")
    separation = separation.replace("\\n$$", "\\n$$").replace("\\n+当静默", "\\n当静默").replace("\\n+\\n+**例1**", "\\n\\n**例1**")
    separation = separation.replace("连续两拍发送", "连续两个时刻触发发送").replace("第一拍", "第一时刻").replace("第二拍", "第二时刻")
    separation = re.sub(r"(?m)^\+(?=[\u4e00-\u9fff*])", "", separation)

    correction = take(source6, "## 5　单步条件均方误差补偿律", "## 6　仿真实验与分析")
    correction = "### 3.3　单步安全补偿律与复杂度分析\n\n" + correction
    correction = correction.replace("逐拍", "逐时刻").replace("当拍", "当时刻").replace("每拍", "每个时刻")
    correction = correction.replace("发布", "输出").replace("补偿动作", "补偿量").replace("动作幅值", "补偿幅值")
    correction = correction.replace("区间算术包络舍入在临界步造成", "数值舍入在临界时刻造成微小保守退化")
    correction = correction.replace("区间算术包络", "数值外包")
    correction = correction.replace(
        "数值舍入在临界时刻造成微小保守退化微小保守退化",
        "数值舍入在临界时刻造成微小保守退化",
    )
    correction += "\n\n**在线计算复杂度**　非集合更新时刻主要计算单位响应递推、方向传播和各起点区间端点的最小值，稠密矩阵实现每步计算量为 $O(|\\mathcal K_t|n^2+n^3)$。周期更新时刻固定起点后，$N_{\\rm tx}$ 次发送至多把先验幅值区间分为 $N_{\\rm tx}+1$ 个开区间；由性质1在各段比较端点及唯一驻点，搜索规模随发送次数线性增长。"

    exp1 = """### 4.1　算例1：双容液位过程

双容液位偏差模型采用 $A=\\begin{bmatrix}0.94&0.08\\\\0.03&0.91\\end{bmatrix}$、$B=\\begin{bmatrix}0.06&0.01\\\\0.02&0.05\\end{bmatrix}$、$C=[1,0]$、$Q=0.0025I$、$R=0.02$、$Z=2$、$P_0=0.25I$、$W=I$。控制输入 $(0.15,0.05)^{\\mathsf T}$ 与 $(0.08,0.05)^{\\mathsf T}$ 每60步切换，状态为上下水箱液位相对工作点的偏差，单位为cm。

共进行116次独立608步蒙特卡洛仿真，包括正常工况36次、正负向大偏置各20次、正负向中偏置各12次、正负向微弱偏置各8次。攻击起点为第50时刻，评估窗为第50至561步，集合更新时刻为127、255、383和511，$\\varepsilon=0.001$。双侧先验为 $[-0.35,0.35]$ cm，参考网格为 $\\{\\pm0.2b_{\\max},\\pm0.4b_{\\max},\\pm b_{\\max}\\}$；补偿幅值上限为1 cm，有效阈值为 $6.25\\times10^{-4}$ cm$^2$，已知微扰满足 $|r_t|<0.012$ cm。

对比方法包括NOM、PC-0/PC-95/PC-99.5、HS与FI。PC方法依据最大似然候选更新输出端补偿向量 $a_t=\\mathrm{sat}_{a_{\\max}}(\\hat bH_{\\hat k,t})$，不改变主滤波器状态；PC-95和PC-99.5的检测阈值依据200次正常工况蒙特卡洛仿真的最高得分分位点确定，分别为4.12和5.46。评价指标为有效补偿步数、累计条件MSE改善量及实际累计误差改善量 $J=\\sum_{t\\in\\mathcal W}(\\|x_t-m_t^M\\|_W^2-\\|x_t-m_t^R\\|_W^2)$。前者描述条件分布下的改善保证，$J$描述每次仿真的实际误差变化，两者分别统计。

图2(a)放大显示第508至560时刻。第511时刻集合更新后两法同步取得方向约束；第515时刻新数据包到达后，HS下界归零并退回NOM，FI仍利用恒定幅值区间抑制偏置。图2(b)给出20次正向大偏置仿真的平均累计条件MSE改善下界，FI持续增加而HS较早停滞。图3表明，新发送可按推论1提高FI下界，静默期则按推论2平滑变化，代表性样本中的正、负向有效分离时段分别为44步和15步。

**表1　双容液位过程各补偿方法的蒙特卡洛综合性能对比**\\\\
**Table 1　Monte Carlo performance comparison of compensation methods in the two-tank process**

| 补偿方法 | 离线正常标定 | 正常误补偿（36次） | 攻击条件恶化（64次） | 有效步数（正/负大偏置） | 累计改善 $J$（正/负大偏置）/ cm$^2$ |
|---|---:|---:|---:|---:|---:|
| PC-0 | 否 | 36/36 | 5/64 | — | 5.269 / 8.287 |
| PC-95 | 是（200次） | 3/36 | 5/64 | — | 4.863 / 7.234 |
| PC-99.5 | 是（200次） | 0/36 | 4/64 | — | 5.296 / 7.120 |
| HS | 否 | 0/36 | 0/64 | 9.2 / 7.3 | 0.055 / 0.147 |
| **FI（本文方法）** | **否** | **0/36** | **0/64** | **34.9 / 28.4** | **0.380 / 0.509** |

注：攻击工况包括正负向大偏置和中偏置。FI相对HS的同组蒙特卡洛配对改善增量95%区间分别为0.326 [0.179, 0.473] cm$^2$和0.362 [0.211, 0.513] cm$^2$。\\\\

表1显示，FI无需离线正常样本标定，在正常工况无误补偿，在攻击样本中未出现累计条件恶化；大偏置下有效补偿步数较HS提高近4倍，配对改善区间均为正。PC方法取得较大的实际改善，但需离线标定且仍有条件恶化。微弱偏置与正常工况下HS、FI均不补偿；正向中偏置的平均有效步数由5.5步增至11.9步，负向样本在本组仿真中未达到启动阈值。双精度实现平均每次608步仿真耗时29.75 ms，每次集合更新约1.08 ms。

![](submission_evidence/v7_figures/two_tank_dynamics.png){width="6.3in"}

**图2　活跃窗口残余偏置与累计条件MSE改善下界**\\\\
**Fig. 2　Residual bias in the active window and cumulative conditional MSE-improvement lower bound**\\\\

![](submission_evidence/v7_figures/separation_bounds.png){width="6.3in"}

**图3　半空间法与固定幅值区间法的条件MSE改善下界**\\\\
**Fig. 3　Conditional MSE-improvement bounds under HS and FI**\\\\
注：正向样本自第515时刻起连续有效44步；负向样本自第386时刻起连续有效15步。\\\\
"""

    exp2 = """### 4.2　算例2：弱不稳定二维系统

算例2为无量纲自治系统，$A=\\begin{bmatrix}1.02&0.10\\\\0&0.97\\end{bmatrix}$、$\\rho(A)=1.02$、$C=[1,0]$、$Q=0.05I$、$R=0.20$、$Z=2$、$P_0=0.8I$，采用单侧先验 $[0,0.25]$ 和参考幅值网格 $\\{0.05,0.10,0.25\\}$，共进行130次独立蒙特卡洛仿真。

**表2　弱不稳定二维系统下FI与HS的蒙特卡洛配对比较**\\\\
**Table 2　Paired Monte Carlo comparison of FI and HS in the weakly unstable system**

| 工况 | 仿真次数 | 有效补偿次数（HS/FI） | 平均有效步数（HS/FI） | FI−HS配对改善差[95%区间] | 末期有效占比（FI） |
|---|---:|---:|---:|---:|---:|
| 早期大偏置（$k=50$） | 56 | 43/43 | 3.9 / **97.1** | **1.351** [0.975, 1.726] | **33/56** |
| 晚期大偏置（$k=96$） | 10 | 7/7 | 2.7 / **89.2** | **1.078** [0.480, 1.675] | **4/10** |
| 微弱偏置 | 16 | 0/0 | 0 / 0 | 0 | 0/16 |
| 正常工况 | 48 | 0/0 | 0 / 0 | 0 | 0/48 |

注：状态及累计误差为无量纲量；配对改善差按同组蒙特卡洛样本的实际累计误差改善量计算。\\\\

早、晚期大偏置下，即使HS利用单侧先验符号，FI平均有效补偿步数仍提高20倍以上，配对改善差为正；过半早期大偏置样本在仿真末期仍有效。弱不稳定模态减缓静默期改善下界的衰减，同向新息则在新发送后提高投影下界，两者共同延长FI的有效补偿时域。\\\\
"""

    exp3 = """### 4.3　偏置缓慢衰减下的适应性讨论

从双容正向大偏置工况抽取12次独立仿真，考察偏置在评估窗内线性衰减至初值50%的情形。图4显示，偏置衰减加剧时静态FI的有效补偿步数相应减少，最大衰减下偶有单步改善低于标称下界，但累计条件改善仍非负。在下游投影下界中加入松弛余量 $\\rho\\sum_{s=\\tau+1}^t(s-\\tau)|h_s|$ 后，FI-$\\rho$将评估窗内下界越界次数由28次降至0次，平均有效补偿步数由18.1步变为16.5步。该松弛项尚未纳入上游相容参数集的覆盖论证，相关结果用于描述模型失配下的适应性。

![](submission_evidence/v7_figures/decay_dual_axis.png){width="5.6in"}

**图4　偏置衰减下有效补偿步数与下界越界次数**\\\\
**Fig. 4　Effective compensation steps and lower-bound exceedances under bias decay**\\\\
"""

    conclusion = take(text, "## 5　结论", "## Interval-Based Compensation")
    conclusion = conclusion.replace("发送判决", "事件触发检验").replace("当拍", "当时刻").replace("逐拍", "逐时刻")
    refs = refs.replace("## 参考文献\n\n\n", "## 参考文献\n\n")
    english = """A nonintrusive output compensation method based on bias-magnitude intervals is proposed for single-sensor remote state estimation with stochastic event-triggered transmission and post-transmission constant-bias attacks of unknown onset and magnitude. A linear bias-response model is derived from the mixed conditional distribution of transmitted measurements and silent events. A reference predictive likelihood ratio defines a compatible parameter set with simultaneous coverage at finitely many prespecified update times and yields directional error constraints. These constraints are mapped to onset-specific intervals that retain the common bias magnitude across transmission times. A sufficient separation condition is established under which fixed-interval propagation maintains a positive lower bound on conditional mean-square-error improvement after half-space propagation loses its positive bound. The silent-period evolution of this bound is also characterized, and an output-limited one-step compensation law is derived. Monte Carlo simulations of a two-tank process and a weakly unstable two-dimensional system show that the proposed method extends effective compensation under large biases while avoiding offline threshold calibration on attack-free samples. The double-precision implementation requires an average of 29.75 ms per 608-step simulation."""

    title = "# 基于幅值区间的事件触发偏置补偿方法\n\n**摘　要**　" + abstract + "\n\n**关键词**　随机事件触发；远程状态估计；恒定偏置；幅值区间；条件均方误差\n\n**中图分类号**　TP273　　　　　　　　　**文献标志码**　A\n\n"
    result = title + INTRO + "\n\n" + notation + "\n\n## 2　偏置响应解耦与相容参数集构造\n\n### 2.1　事件条件分布与线性偏置响应\n\n" + lemma1 + "\n\n" + like + "\n\n" + interval + "\n\n" + separation + "\n\n" + correction + "\n\n## 4　仿真实验与分析\n\n" + exp1 + "\n\n" + exp2 + "\n\n" + exp3 + "\n\n## 5　结论\n\n" + conclusion + "\n\n## Interval-Based Compensation for Constant Bias in Stochastic Event-Triggered Remote Estimation\n\n**Abstract**　" + english + "\n\n**Key words**　stochastic event triggering; remote state estimation; constant bias; magnitude interval; conditional mean-square error\n\n" + refs

    for old, new in [
        ("发送判决", "事件触发检验"), ("触发判决", "事件触发检验"), ("公开历史", "历史观测信息"),
        ("公开记录", "历史观测信息"), ("可信公开记录", "可信历史观测信息"),
        ("接收载荷", "接收量测"), ("上行连续量测数据", "上行量测数据"),
        ("逐拍", "逐时刻"), ("当拍", "当时刻"), ("静默拍", "静默时刻"), ("每拍", "每个时刻"),
        ("轨迹", "蒙特卡洛样本"), ("轨数", "样本数"), ("发布补偿量", "输出补偿量"), ("发布", "输出"),
        ("补偿动作", "补偿量"), ("动作幅值", "补偿幅值"), ("拒绝阈值", "检测阈值"),
        ("重置补偿状态", "更新输出端补偿向量"), ("区间算术包络", "数值外包"),
        ("柱事件", "两两互斥的首次排除事件"),
    ]:
        result = result.replace(old, new)
    result = result.replace("公开历史", "历史观测信息").replace("无偏置参考模型前缀密度", "无攻击标称模型的联合观测密度")
    result = result.replace("量测量化和偏置衰减试验显示", "偏置衰减试验显示")
    result = result.replace("^{\\rm HS}", "^{\\mathrm{HS}}")
    result = result.replace("^{\\rm FI}", "^{\\mathrm{FI}}")
    result = result.replace("_{\\rm tx}", "_{\\mathrm{tx}}")
    result = "\n".join(line.rstrip() for line in result.splitlines()) + "\n"
    PATH.write_text(result, encoding="utf8")

if __name__ == "__main__":
    main()
