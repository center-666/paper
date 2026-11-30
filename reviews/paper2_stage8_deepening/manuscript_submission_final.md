# 基于幅值区间的事件触发偏置补偿方法

**摘要：**　针对单传感器随机事件触发远程状态估计中量测数据触发发送后遭受未知起点与未知幅值恒定偏置攻击的问题，提出一种非侵入式输出端幅值区间安全补偿方法。首先，基于发送量测与静默事件的混合条件分布建立线性偏置解耦模型，并借助因果参考预测似然比构造满足全更新时刻覆盖的相容参数集，利用对数似然的分段严格凹性求解线性方向误差约束。其次，将方向约束反演为逐起点的恒定偏置幅值区间以保留跨发送步的幅值相关性，证明了传统半空间传播失效后固定幅值区间传播仍保持正误差投影下界的充分条件，揭示了同向发送强化与静默期衰减的演化特性，进而设计了满足输出限幅的单步安全补偿律。最后，在双容液位过程与弱不稳定二维系统上的蒙特卡洛仿真表明：所提方法无需离线正常样本阈值标定，在相容集同时覆盖事件上可保证逐时刻条件均方误差非恶化；大偏置工况下，其有效补偿步数较半空间法分别提升近4倍与20倍以上，单次608步仿真平均耗时仅29.75 ms，且在偏置缓慢衰减下引入漂移松弛可有效消除低于标称下界的越界现象。

**关键词：**　随机事件触发；远程状态估计；恒定偏置；幅值区间；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

随着化工过程监控、智能电网与无人系统等工业信息物理系统（CPS）的广泛应用，现场传感器通常以固定周期采集过程状态，但多节点共享的受限无线信道难以承载全部量测数据的实时上传。事件触发状态估计通过依据量测新息或估计偏差按需触发传输，成为缓解通信带宽瓶颈的有效途径。在确定性阈值触发机制下，传感端静默意味着新息落入特定有界区间，导致后验状态分布呈现非高斯截断特性，往往需要借助近似滤波处理。为此，Han 等[1]提出了基于高斯型触发概率的随机事件触发调度机制，使静默事件等价于以共享预测中心为虚拟量测、等效量测噪声方差增大的高斯更新，从而在削减发送率的同时严格保持条件高斯结构。围绕该框架，吴寒等[2]进一步结合新息统计特性设计了反馈量化编码通信方法以平衡精度与带宽；后续研究亦将其拓展至多传感器顺序随机触发[3]、带量化新息的非线性事件触发估计[4]以及基于后验信息的随机触发调度[5]。然而，在采集与转发分离的工业无线链路中，即便传感端依据本地干净量测完成事件触发检验，并通过链路层认证帧头保护事件位、时序与共享预测中心，触发发送后的上行量测数据仍可能在转发环节遭受恒定偏置形式的虚假数据注入（FDI）攻击。此时，单传感器接收端既须利用静默与发送事件更新状态，又须在攻击起点与幅值未知的条件下确定输出端状态估计应施加的补偿量；由于历次发送与静默序列直接决定了滤波增益及偏差传播路径，安全补偿设计必须严格依据接收端实际观测到的事件与量测历史。

针对网络化状态估计中的数据篡改威胁，现有研究已从攻击隐蔽性分析、异常检测以及偏置辨识补偿等角度展开深入探讨。在攻击构造与异常检测方面，王彩云和李芳菲[6]在 KL 散度检测约束下刻画了最优线性欺诈攻击，陈佳玲和杨文[7]在参数不确定电力系统中引入物理水印并结合残差检验提升异常检出能力；面向随机事件触发调度机制，Shang 等[8]、Guo 等[9]与 Song 等[10]系统揭示了隐蔽约束下最坏攻击与最优随机触发攻击对估计性能的退化机理，Deng 等[11]与 Xu 等[12]分别研究了调度器内部非高斯攻击与调度器指向型虚假数据注入，Zhang 等[13]分析了随机隐蔽攻击下远程估计的短期优化与长期收敛特性，Shang 等[14]则利用单维加密增强了事件触发估计的主动辨识与防护能力。当偏置已进入滤波器并导致状态偏差累积时，仅实施异常检测无法消除既有误差；对此，Friedland[15]通过经典的两级递归滤波实现了状态动态与恒定偏置响应的线性解耦，Li 等[16–19]围绕二值新息、量化观测融合、传输调度与马尔可夫篡改攻击，系统发展了攻击辨识与补偿方法，Liu 等[20]进一步针对二值切换传感器设计了辨识与补偿一体化估计框架。另一方面，针对具备多源观测冗余的系统，分布式偏置抑制[21]、时空相关信息完整性分析[22]、间歇数据认证[23]、联合 FDI 约束估计[24]以及具有概率保证的分布式集合成员融合[25]与残差交换安全估计[26]，分别依托多节点空间冗余、可信认证时段或分布级集合约束抑制了攻击误差。

尽管上述研究取得了重要进展，但在缺乏空间冗余的单传感器事件触发远程估计场景下，面对触发发送后的恒定偏置攻击，现有方法仍面临两方面核心难点：（1）**有限过渡期内的条件安全补偿缺失**。异常报警仅能表明观测偏离标称模型，而在稀疏发送形成的有限过渡窗口内，不同攻击起点与偏置幅值往往对应相近的观测似然却产生截然不同的当前状态偏差。若直接扣除最大似然点估计对应的偏置，其余与历史相容的参数极易引发过补偿而使估计性能恶化；即便借助大量离线正常样本标定检测阈值以抑制误启动，仍难以对单次补偿后的条件均方误差（MSE）提供严格非恶化保证。（2）**状态空间方向约束跨步传播的保守退化**。单传感器可信历史虽可借助时间一致置信序列[27]控制跨更新时刻的参数遗漏概率并导出名义估计偏差的线性方向约束，但若沿用常规状态空间半空间传播方式（Half-Space Propagation, HS）向后续时刻递推，每逢新数据包到达均须在先验区间内独立选取最不利幅值进行扣减，致使相邻两次发送在最坏情形下可能取符号相反的偏置。这种组合在恒定偏置模型中本不可能发生，却因状态空间放宽产生的集合膨胀而被包含，从而导致方向改善下界过早归零失效。

针对上述挑战，本文提出一种基于固定幅值区间传播的非侵入式输出端安全补偿方法（Fixed-Interval Propagation, FI）。该方法将可信观测历史导出的线性方向约束反演至偏置参数空间，为每个候选攻击起点维护相容的恒定偏置幅值区间，确保跨发送步的偏置响应始终受同一幅值区间约束；进而在保持原有名义滤波器与事件触发闭环不变的前提下，沿已验证方向施加输出限幅补偿。

## 1　问题描述与系统建模

### 1.1　符号约定与系统模型

记 $\mathbb R^n$ 为 $n$ 维实向量空间，$\boldsymbol{I}_n$ 为 $n$ 阶单位矩阵（不致混淆时简记为 $\boldsymbol{I}$），$\boldsymbol{X}^{\mathsf T}$ 为矩阵转置。对称矩阵 $\boldsymbol{X}\succ0$（$\boldsymbol{X}\succeq0$）表示正定（半正定），分别记 $\|\boldsymbol{x}\|_{\boldsymbol{W}}^2=\boldsymbol{x}^{\mathsf T}\boldsymbol{W}\boldsymbol{x}$（$\boldsymbol{W}=\boldsymbol{W}^{\mathsf T}\succ0$ 为状态误差加权矩阵）和 $\|\boldsymbol{x}\|_1$ 为加权欧氏范数平方与 $\ell_1$ 范数，$\mathrm{E}[\cdot]$ 为数学期望、$\operatorname{tr}(\cdot)$ 为矩阵迹，以及指示函数 $\mathbf{1}_{\{\cdot\}}$。

考虑线性离散系统
$$
\begin{aligned}
\boldsymbol{x}_{t+1}&=\boldsymbol{A}\boldsymbol{x}_t+\boldsymbol{B}\boldsymbol{u}_t+\boldsymbol{w}_t,\\
y_t&=\boldsymbol{C}\boldsymbol{x}_t+v_t.
\end{aligned} \tag{1}
$$
其中 $\boldsymbol{x}_t\in\mathbb R^n$、$y_t\in\mathbb R$，$\boldsymbol{u}_t$ 为收发两端已知的控制输入。

**假设1**　初态 $\boldsymbol{x}_0\sim\mathcal N(\boldsymbol{m}_0,\boldsymbol{P}_0)$，过程噪声 $\boldsymbol{w}_t\sim\mathcal N(\boldsymbol{0},\boldsymbol{Q})$，量测噪声 $v_t\sim\mathcal N(0,R)$；均为相互独立的零均值高斯白噪声序列，且与初态及触发随机数相互独立。设 $\boldsymbol{P}_0\succ0$、$\boldsymbol{Q}\succeq0$、$R>0$、$\boldsymbol{W}=\boldsymbol{W}^{\mathsf T}\succ0$，且系统 $(\boldsymbol{A},\boldsymbol{C})$ 可观。

名义估计器（NOM）从 $(\boldsymbol{m}_0^-,\boldsymbol{P}_0^-)=(\boldsymbol{m}_0,\boldsymbol{P}_0)$ 出发。记发送和静默的等效方差分别为 $R_1=R$ 和 $R_0=R+Z^{-1}$。令 $c_t$ 表示收发两端共享的触发中心（定义见第1.2节），用 $\bar z_t$ 表示当前时刻更新所用的等效量测，有
$$
\begin{aligned}
\boldsymbol{m}_t^-&=\boldsymbol{A}\boldsymbol{m}_{t-1}^M+\boldsymbol{B}\boldsymbol{u}_{t-1}\quad(t\geqslant1),\\
\boldsymbol{P}_t^-&=\boldsymbol{A}\boldsymbol{P}_{t-1}^+\boldsymbol{A}^{\mathsf T}+\boldsymbol{Q}\quad(t\geqslant1),\\
\boldsymbol{K}_{\gamma_t,t}&=\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}(\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R_{\gamma_t})^{-1},\\
\bar z_t&=\gamma_t z_t+(1-\gamma_t)c_t,\\
\boldsymbol{m}_t^M&=\boldsymbol{m}_t^-+\boldsymbol{K}_{\gamma_t,t}(\bar z_t-\boldsymbol{C}\boldsymbol{m}_t^-),\\
\boldsymbol{P}_t^+&=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{P}_t^-.
\end{aligned}
$$
发送时使用接收量测 $z_t$，静默时使用共享中心 $c_t$ 及其等效方差 $R_0$。

### 1.2　触发后恒定偏置攻击与输出端补偿

传感端在触发前取得共享中心
$$c_t=\boldsymbol{C}\boldsymbol{m}_t^-+r_t,$$
其中 $r_t$ 为当前时刻已知的参考偏移，由预设参考值或已知微扰信号产生，并在事件触发检验前为收发两端同步获知。本文在给定该偏移实现值的条件下进行分析。给定量测和中心，发送概率为
$$
g(y_t-c_t)=1-\exp[-Z(y_t-c_t)^2/2],\quad Z>0. \tag{2}
$$
触发随机数独立于状态、过程噪声和量测噪声。

**假设2**　发送事件 $\gamma_t$ 在偏置注入前，由未受攻击的当前量测按式（2）产生。事件位、中心、时钟和记录顺序可由通信接口核验，且上行数据帧无丢包可靠到达。$\gamma_t=0$ 是传感端报告的可信静默事件，不由接收端将缺失数据包推断而来。攻击从未知采样时刻 $k$ 开始，仅在 $\gamma_t=1$ 时向上行量测数据加入同一个未知偏置 $b\in[l,u]$，其中 $l\leqslant0\leqslant u$。双侧对称先验记为 $[-b_{\max},b_{\max}]$，单侧先验记为 $[0,b_{\max}]$。本文不考虑事件触发检验前的量测修改。

补偿器读取历史观测信息
$$\mathcal H_t=\{(c_s,\gamma_s,\gamma_sz_s):0\leqslant s\leqslant t\},$$
并在输出端给出补偿估计 $\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$。补偿量不回写触发中心、名义滤波状态或控制输入，故各方法处理同一观测历史。该结构用于状态监测、故障诊断或监督估计。若输出进入闭环控制，需将补偿引起的控制输入和后续触发变化纳入模型。

给定真参数 $\theta=(k,b)$，记 $\boldsymbol{\mu}_t^{\theta,-}$ 为先验条件状态均值，$\boldsymbol{\mu}_t^{\theta,+}$ 为后验条件状态均值，令 $\boldsymbol{\delta}_t^+=\boldsymbol{m}_t^M-\boldsymbol{\mu}_t^{\theta,+}$。两种输出所对应估计误差的条件协方差同为 $\boldsymbol{P}_t^+$，且 $\mathrm{E}[\boldsymbol{\mu}_t^{\theta,+}-\boldsymbol{x}_t\mid\mathcal H_t,\theta]=0$；$\boldsymbol{\delta}_t^+-\boldsymbol{a}_t$ 由历史观测信息 $\mathcal H_t$ 唯一确定。记 $\mathcal R_t(\boldsymbol{m})=\mathrm{E}[\|\boldsymbol{m}-\boldsymbol{x}_t\|_{\boldsymbol{W}}^2\mid\mathcal H_t,\theta]$。展开平方项，交叉项的条件期望为零，故
$$
\begin{aligned}
\mathcal R_t(\boldsymbol{m}_t^R)&=\operatorname{tr}(\boldsymbol{W}\boldsymbol{P}_t^+)+\|\boldsymbol{\delta}_t^+-\boldsymbol{a}_t\|_{\boldsymbol{W}}^2,\\
\mathcal R_t(\boldsymbol{m}_t^M)&=\operatorname{tr}(\boldsymbol{W}\boldsymbol{P}_t^+)+\|\boldsymbol{\delta}_t^+\|_{\boldsymbol{W}}^2.
\end{aligned}
$$
相减并消去公共协方差项，得到条件MSE改善量
$$
\Delta_t(\boldsymbol{a}_t\mid\theta)=2(\boldsymbol{\delta}_t^+)^{\mathsf T}\boldsymbol{W}\boldsymbol{a}_t-\boldsymbol{a}_t^{\mathsf T}\boldsymbol{W}\boldsymbol{a}_t. \tag{3}
$$
本文的设计目标是仅依据历史观测信息 $\mathcal H_t$ 生成满足 $\|\boldsymbol{a}_t\|_1\leqslant a_{\max}$ 的非侵入式补偿量。在相容参数集同时覆盖真参数的条件下，要求每个非零补偿满足 $\Delta_t(\boldsymbol{a}_t\mid\theta)>0$，并通过保留跨发送时刻的偏置约束延长达到有效改善阈值的时域。


![](submission_evidence/final_figures/architecture.png){width="6.3in"}

**图1　随机事件触发估计与输出端补偿结构**
**Fig. 1　Stochastic event-triggered estimation and output compensation**
注：$\gamma_t=0$ 为传感端报告的静默事件；偏置仅在触发发送后注入；补偿仅作用于估计输出。


## 2　偏置响应解耦与相容参数集构造

### 2.1　事件条件分布与线性偏置响应

**引理1**　在给定历史观测信息 $\mathcal H_{t-1}$ 和当前时刻已知参考偏移 $r_t$ 的条件下，固定真参数 $\theta=(k,b)$。令 $\xi_t^\theta=\boldsymbol{C}(\boldsymbol{\mu}_t^{\theta,-}-\boldsymbol{m}_t^-)$、$\beta_{k,t}=b\mathbf{1}_{\{t\geqslant k\}}$，并记
$$
S_t=\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R,\qquad \nu_t=z_t-\boldsymbol{C}\boldsymbol{m}_t^-.
$$
$\nu_t=z_t-\boldsymbol{C}\boldsymbol{m}_t^-$ 称为名义新息，仅在发送时定义。相对于发送量测条件密度与静默事件概率质量构成的混合条件分布，发送量测联合密度与静默概率分别为
$$
\begin{aligned}
p_{\theta,t}(1,\nu_t)
 &=\phi_{S_t}(\nu_t-\beta_{k,t}-\xi_t^\theta)\\
 &\quad{}\times g(\nu_t-\beta_{k,t}-r_t),\\
p_{\theta,t}(0)
 &=(1+ZS_t)^{-1/2}\\
 &\quad{}\times\exp\!\left[-\frac{(\xi_t^\theta-r_t)^2}{2(S_t+Z^{-1})}\right],
\end{aligned}\tag{4}
$$
其中 $\phi_S$ 为方差 $S$ 的零均值高斯密度。沿用第1.1节定义的增益 $\boldsymbol{K}_{\gamma_t,t}$，记闭环状态转移矩阵
$$
\boldsymbol{F}_t=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{A}.\tag{5}
$$
则名义估计与真参数条件均值之差满足
$$
\boldsymbol{\delta}_t^+=\boldsymbol{F}_t\boldsymbol{\delta}_{t-1}^+
+\gamma_t\boldsymbol{K}_{1,t}b\mathbf{1}_{\{t\geqslant k\}}.
$$
令 $\boldsymbol{H}_{k,-1}=\boldsymbol{0}$，单位偏置响应递推为
$$
\begin{aligned}
\boldsymbol{H}_{k,t}&=\boldsymbol{F}_t\boldsymbol{H}_{k,t-1}+\gamma_t\boldsymbol{K}_{1,t}\mathbf{1}_{\{t\geqslant k\}},\\
\boldsymbol{\delta}_t^+&=b\boldsymbol{H}_{k,t}.
\end{aligned}\tag{6}
$$

**证明**　发送分支中，给定 $\gamma_t=1$、接收量测和候选参数后，触发因子仅依赖已知量测与中心，不依赖隐藏状态，故在贝叶斯后验归一化中消去，发送更新仍是方差 $R$ 的高斯量测更新。静默分支令 $e=y_t-\boldsymbol{C}\boldsymbol{m}_t^-\sim\mathcal N(\xi_t^\theta,S_t)$。配方得
$$
\begin{aligned}
&\frac{(e-\xi_t^\theta)^2}{S_t}+Z(e-r_t)^2\\
&\quad=\frac{(e-\bar e_t)^2}{V_t}
+\frac{(\xi_t^\theta-r_t)^2}{S_t+Z^{-1}}.
\end{aligned}
$$
其中 $V_t=(S_t^{-1}+Z)^{-1}$、$\bar e_t=V_t(\xi_t^\theta/S_t+Zr_t)$。对第一项积分后，归一化常数为 $(1+ZS_t)^{-1/2}$，得到式（4）的静默概率；这等价于在 $c_t$ 处以方差 $R+Z^{-1}$ 作虚拟量测更新[1]。由于两估计共享协方差和同一已知控制输入 $\boldsymbol{B}\boldsymbol{u}_{t-1}$，相减后控制项抵消，按发送与静默两种更新分别代入即可得到式（5）、（6）。证毕。

### 2.2　联合似然相容参数集与分段严格凹性

本节先构造一个逐时归一化的因果参考预测分布，再据此定义相容参数集。随后利用对数似然关于偏置幅值的分段严格凹性，检验低投影候选参数并得到线性方向误差约束。

令 $O_t$ 表示第 $t$ 时刻的观测记录，即静默分支的事件位，或发送分支的事件位与接收量测。给定参数 $\theta=(k,b)$，由式（4）得到条件密度 $p_{\theta,t}(O_t\mid\mathcal H_{t-1},r_t)$，并设 $\Theta=\{0,1,\ldots\}\times[l,u]$。记历史观测序列的联合密度为
$$
p_\theta^{(t)}(O_{0:t})=\prod_{s=0}^t p_{\theta,s}(O_s\mid\mathcal H_{s-1},r_s).
$$
取任意因果参考预测密度 $q_t(O_t\mid\mathcal H_{t-1},r_t)$，其对每个历史均满足条件归一化（静默概率与发送条件密度积分之和为1），并定义 $q^{(t)}=\prod_{s=0}^t q_s$。相容参数集取为
$$
\mathcal C_t(\varepsilon)=\left\{\theta\in\Theta:
p_\theta^{(t)}\geqslant\varepsilon q^{(t)}\right\}.\tag{7}
$$
在无攻击标称模型联合密度 $p_0^{(t)}>0$ 时，定义对数似然比 $\ell_t(\theta)=\ln(p_\theta^{(t)}/p_0^{(t)})$，式（7）等价写作
$$
\mathcal C_t(\varepsilon)=\left\{\theta:\ell_t(\theta)\geqslant
\ln\frac{q^{(t)}}{p_0^{(t)}}+\ln\varepsilon\right\}.
$$

**引理2（相容参数集的全更新时刻覆盖性）**　对固定真参数 $\theta$，任意有限预设更新时刻集合 $\mathcal T_q$ 均满足
$$
\Pr_\theta\{\exists t\in\mathcal T_q:\theta\notin\mathcal C_t(\varepsilon)\}\leqslant\varepsilon.\tag{8}
$$
**证明**　令 $A_t$ 表示真参数在预设时刻中首次于 $t$ 被排除。这些事件两两互斥，且在 $A_t$ 上有 $p_\theta^{(t)}<\varepsilon q^{(t)}$。因此
$$
\begin{aligned}
\Pr_\theta\!\left(\bigcup_{t\in\mathcal T_q}A_t\right)
&=\sum_{t\in\mathcal T_q}\Pr_\theta(A_t)\\
&\leqslant\varepsilon\sum_{t\in\mathcal T_q}\mathbb Q(A_t)\leqslant\varepsilon.
\end{aligned}
$$
其中 $\mathbb Q$ 为由因果参考预测密度 $q_t$ 生成的概率分布。证毕。

引理2给出了有限预设更新集合上的同时覆盖保证，无论集合内包含多少次更新，真参数至少一次被误排除的概率均不超过$\varepsilon$。该性质使方向约束可直接使用当前相容参数集，提供无需正常样本阈值标定的非渐近统计依据。

**注1（参考预测密度的递推构造）**　类似于多模型滤波的混合预测思想，将若干固定偏置参考模型按递减权重因果混合，即可通过初等递推保证每步条件归一化（静默概率与发送条件密度积分之和为1）。本文采用起点为0的固定幅值条件模型作为参考核，并按下式因果加权。令 $\omega_t=1/[(t+1)(t+2)]$、$\alpha_t=1/(t+2)$，对$N_b$个参考幅值$\{b_j\}_{j=1}^{N_b}$，以式（4）的起点为 $k=0$ 的条件模型定义参考单步密度比
$$
\Lambda_{j,t}=\frac{p_{(0,b_j),t}(O_t\mid\mathcal H_{t-1},r_t)}{p_{0,t}(O_t\mid\mathcal H_{t-1},r_t)},
$$
其中参考滤波器从$t=0$起递推，$p_{0,t}$为无攻击条件密度。再定义递推量
$$
\begin{aligned}M_{j,t}=(M_{j,t-1}+\omega_t)\Lambda_{j,t},\\
E_t=\frac1{N_b}\sum_{j=1}^{N_b} M_{j,t}+\alpha_t,\quad M_{j,-1}=0.\end{aligned}
$$
以 $q_t=p_{0,t}E_t/E_{t-1}$ 定义参考单步预测密度，其中$E_{-1}=1$、$\alpha_{-1}=1$。由于各参考条件密度积分为1，且 $\alpha_{t-1}-\alpha_t=\omega_t$，该递推给出归一化的因果预测分布。幅值网格设置见第 4 节。

**性质1（对数似然的分段严格凹性）**　固定起点 $k$ 后，候选滤波均值和量测偏移关于标量 $b$ 呈仿射关系，发送及静默高斯项的对数似然为凹二次函数。当 $k$ 后至少有一次发送时，每个受攻击发送时刻另含触发项
$$
\ln\!\left[1-\exp\!\left(-\frac Z2(\nu_s-r_s-b)^2\right)\right].
$$
该项在触发似然奇异点 $b=\nu_s-r_s$ 处趋于 $-\infty$。令 $\chi_s=Z(\nu_s-r_s-b)^2/2>0$，由 $\chi_s''=Z$ 及 $(\chi_s')^2=2Z\chi_s$，对 $\ln(1-e^{-\chi_s})$ 关于 $b$ 连续求导两次，得
$$
Z\,\frac{e^{\chi_s}(1-2\chi_s)-1}{(e^{\chi_s}-1)^2}<0.
$$
令 $\psi(\chi)=e^\chi(1-2\chi)-1$。由 $\psi(0)=0$ 和 $\psi'(\chi)=-e^\chi(1+2\chi)<0$（$\chi>0$），得 $\psi(\chi)<0$。代入二阶导数表达式即得其严格小于零。
因此，将幅值区间按触发似然奇异点分段后，起点固定时的累计对数似然在每个开子区间上严格凹。若该起点之后没有发送，似然与 $b$ 无关且单位响应为零。数值求解仅需比较各子区间端点的单侧极限以及存在时的唯一内点驻点，即可确定上确界。

给定方向 $\boldsymbol{d}_t$ 和待验证阈值 $\zeta_t>0$，定义低投影参数集合
$$
\mathcal B_t(\boldsymbol{d}_t,\zeta_t)=\{\theta=(k,b)\in\Theta:
\boldsymbol{d}_t^{\mathsf T}\boldsymbol{W}b\boldsymbol{H}_{k,t}<\zeta_t\}.
$$
若对该集合中每个起点及每段幅值区间，其对数似然上界均小于相容集阈值 $\ln(q^{(t)}/p_0^{(t)})+\ln\varepsilon$，且存在满足相容条件的可行参数，则所有低投影候选参数均被排除。于是，在引理2的同时覆盖事件上，
$$
\boldsymbol{d}_t^{\mathsf T}\boldsymbol{W}\boldsymbol{\delta}_t^+\geqslant\zeta_t.
$$
初始参数空间包含无攻击假设及未来起点，这些零响应候选也须通过排除检验。若在规定迭代步数内不能排除低投影候选参数，本次不更新有效方向约束，既有约束仍可继续传播。

周期更新时刻的候选方向由最大似然参数对应的偏差向量构造。先计算 $\hat{\boldsymbol{\delta}}_t=\hat b\boldsymbol{H}_{\hat k,t}$，再按 $\|\hat{\boldsymbol{\delta}}_t\|_\infty$ 归一化；若该向量为零，则不生成候选方向。对生成的方向依次检验 $0.025\|\boldsymbol{d}_t\|_1$、$0.05\|\boldsymbol{d}_t\|_1$ 和 $0.10\|\boldsymbol{d}_t\|_1$ 三个投影阈值，取通过检验的最大阈值作为当前方向约束。方向构造与多档检验均为同一相容参数集$\mathcal C_t(\varepsilon)$的确定性投影，在引理2的同时覆盖事件上同时成立，无需额外增加参数遗漏概率预算。

## 3　幅值区间传播与单步安全补偿律

### 3.1　半空间传播与固定幅值区间传播

在周期更新时刻 $\tau\in\mathcal T_q$，对每个候选起点 $k\leqslant\tau$ 令
$$
\begin{aligned}
s_{k,\tau}&=\boldsymbol{d}_\tau^{\mathsf T}\boldsymbol{W}\boldsymbol{H}_{k,\tau},\\
I_{k,\tau^-}&=[L_{k,\tau-1},U_{k,\tau-1}],\\
I_{k,\tau}&=[L_{k,\tau},U_{k,\tau}].
\end{aligned}
$$
首次检验前，各起点的幅值区间均取先验 $[l,u]$。若求解模块得到方向约束 $\boldsymbol{d}_\tau^{\mathsf T}\boldsymbol{W}\boldsymbol{\delta}_\tau^+\geqslant\zeta_\tau$，则
$$
I_{k,\tau}=\{b\in I_{k,\tau^-}:bs_{k,\tau}\geqslant\zeta_\tau\}. \tag{9}
$$
当 $s_{k,\tau}>0$ 时该约束提高区间下端点；当 $s_{k,\tau}<0$ 时降低上端点；若 $s_{k,\tau}=0$，该起点与正方向约束不相容。只保留非空区间的起点集合 $\mathcal K_\tau$。

令 $\boldsymbol{\Phi}_{j,i}=\boldsymbol{F}_j\cdots \boldsymbol{F}_{i+1}$，$\boldsymbol{\Phi}_{i,i}=\boldsymbol{I}$。当比较区间内 $\boldsymbol{F}_j$ 均非奇异时，定义伴随传播方向
$$\boldsymbol{d}_j=\boldsymbol{W}^{-1}\boldsymbol{\Phi}_{j,\tau}^{-\mathsf T}\boldsymbol{W}\boldsymbol{d}_\tau,$$
从而 $\boldsymbol{d}_j^{\mathsf T}\boldsymbol{W}\boldsymbol{\Phi}_{j,i}=\boldsymbol{d}_i^{\mathsf T}\boldsymbol{W}$。

给定传播方向 $\boldsymbol{d}_t$，令 $q_{k,t}=\boldsymbol{d}_t^{\mathsf T}\boldsymbol{W}\boldsymbol{H}_{k,t}$。所有保留起点和幅值对应的偏差投影下界为
$$
\underline{\zeta}_t(\boldsymbol{d}_t)=
\min_{k\in\mathcal K_t}
\min\{L_{k,t}q_{k,t},U_{k,t}q_{k,t}\}. \tag{10}
$$
区间在每个集合更新时刻由新方向约束收紧；两次更新之间仍按已知系统转移传播，静默时刻也据此计算可用的投影下界。

状态空间半空间法（HS）在每次新发送到达时独立选取先验内最不利幅值。令 $h_i=\gamma_i \boldsymbol{d}_i^{\mathsf T}\boldsymbol{W}\boldsymbol{K}_{1,i}$，其投影下界递推为 $\underline\zeta_t^{\mathrm{HS}}=\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}$。固定幅值区间法（FI）则先按式（9）收紧逐起点幅值区间，再按式（10）对端点线性函数求最小值，因而保留历次发送对应同一恒定偏置的关系。

### 3.2　严格性能分离条件与动力学演化特性

比较同一可信观测历史、同一时刻取得的方向约束及沿用该约束的传播。沿用第3.1节的发送投影 $h_i$，定义累计量
$$
\begin{aligned}
A_{\tau,t}&=\sum_{i=\tau+1}^t|h_i|,\\
G_{\tau,t}&=\sum_{i=\tau+1}^th_i .
\end{aligned}\tag{11}
$$
方向如按正数缩放，所有相应投影和下界必须同步缩放。

**定理1**　设在第 $\tau$ 时刻，相容起点集合 $\mathcal K_\tau$ 非空，且全部区间内参数满足方向约束 $bs_{k,\tau}\geqslant\zeta_\tau>0$。给定幅值先验 $[l,u]$，若
$$
\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}\leqslant0, \tag{12}
$$
且
$$
\rho_{\tau,t}=
\min_{k\in\mathcal K_\tau}
\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right)>0. \tag{13}
$$
则旧约束下半空间法（HS）的可保证投影下界已非正，而固定幅值区间法（FI）的投影下界仍不小于 $\zeta_\tau\rho_{\tau,t}>0$。本结论比较同一旧方向约束的传播；新一轮集合更新可能使任一方法取得新的正向约束。

**证明**　HS在每次发送后独立选取 $b_i\in[l,u]$。在线性投影 $b_i h_i$ 上取最小值，逐次相加即得 $\zeta_\tau+\sum_i\min\{lh_i,uh_i\}$。特别地，双侧对称先验 $[-b_{\max},b_{\max}]$ 给出下界 $\zeta_\tau-b_{\max}A_{\tau,t}$，单侧先验 $[0,b_{\max}]$ 仅扣除 $h_i<0$ 的项。对FI，固定同一个 $b$，由式（6）沿伴随方向展开可得
$$
\boldsymbol{H}_{k,t}=\boldsymbol{\Phi}_{t,\tau}\boldsymbol{H}_{k,\tau}+\sum_{i=\tau+1}^t\gamma_i\boldsymbol{\Phi}_{t,i}\boldsymbol{K}_{1,i}.
$$
左乘 $\boldsymbol{d}_t^{\mathsf T}\boldsymbol{W}$ 后，
$$
\begin{aligned}
\boldsymbol{d}_t^{\mathsf T}\boldsymbol{W}(b\boldsymbol{H}_{k,t})&=b(s_{k,\tau}+G_{\tau,t})\\
&=(bs_{k,\tau})\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right).
\end{aligned}
$$
由 $bs_{k,\tau}\geqslant\zeta_\tau$ 及正比例因子条件，取所有保留起点的最小值即得结论。证毕。

定理1说明，HS独立放宽每次发送幅值，可引入恒定偏置模型中无法同时发生的不利组合，使旧约束失去正下界。FI保留同一起点下前后发送共有的幅值，在满足同向投影条件时获得正增益，从而延长原方向约束的有效时域。

**注2（方向反向传播的条件）**　由矩阵行列式引理，
$$
\det(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})
=\frac{R_{\gamma_t}}{\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R_{\gamma_t}}>0.
$$
因此 $\boldsymbol{F}_t=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{A}$ 非奇异当且仅当 $\boldsymbol{A}$ 非奇异。常规离散化系统状态矩阵 $\boldsymbol{A}$（含第4节两个算例）的行列式均非零，故对应计算满足该条件。单位响应 $\boldsymbol{H}_{k,t}$ 仍由式（6）正向递推，不依赖矩阵求逆。

**推论1（同向发送）**　若截至 $t$ 的有符号累计投影 $G_{\tau,t}$ 与所有保留起点的 $s_{k,\tau}$ 同号，则 $\rho_{\tau,t}\geqslant1$，FI在该方向上的投影下界不小于 $\zeta_\tau$。若所有比值严格为正，所保证的投影严格超过初始阈值。实际输出补偿幅值仍受状态权矩阵及输出限幅约束。

**推论2（静默期下界演化与系统动力学特性）**　若区间 $(\tau,t]$ 内无新数据包发送，则 $h_i=0$、$G_{\tau,t}=0$，故 $\rho_{\tau,t}=1$，FI投影下界保持不小于 $\zeta_\tau$。若方向未经归一化、限幅未激活且沿用该约束，记 $D_t=\boldsymbol{d}_t^{\mathsf T}\boldsymbol{W}\boldsymbol{d}_t$。由逆向传播公式和定理2，
$$
\begin{aligned}
D_t&=\boldsymbol{d}_\tau^{\mathsf T}\boldsymbol{W}\boldsymbol{\Phi}_{t,\tau}^{-1}\boldsymbol{W}^{-1}\boldsymbol{\Phi}_{t,\tau}^{-\mathsf T}\boldsymbol{W}\boldsymbol{d}_\tau,\\
\underline{\Delta}_t
&=\frac{\underline{\zeta}_t(\boldsymbol{d}_t)^2}{D_t}\geqslant\frac{\zeta_\tau^2}{D_t}.
\end{aligned}
$$
静默期间，同一幅值的投影沿上述方向守恒。若方向的加权平方范数增大，原约束给出的改善保证按其倒数衰减。衰减率取决于所选方向及实际转移矩阵。

**例1**　考虑标量系统（$n=1$），取 $\boldsymbol{A}=\boldsymbol{C}=\boldsymbol{W}=1$、$R=1$、$\boldsymbol{Q}=0.5$、$\boldsymbol{P}_0=1$，连续两个时刻触发发送，发送增益均为 $0.5$。第一时刻响应 $\boldsymbol{H}_{0,0}=0.5$。若已有方向约束 $\boldsymbol{d}_0=1$、$\zeta_0=0.25$、幅值先验 $[-1,1]$，式（9）得到 $b\in[0.5,1]$。第二时刻 $\boldsymbol{F}_1=0.5$、$\boldsymbol{H}_{0,1}=0.75$，伴随方向为 $\boldsymbol{d}_1=2$，新增发送投影 $h_1=1$。此时HS的投影下界为 $-0.75$，FI的投影下界为 $0.75$。取 $\boldsymbol{a}_1=0.375$（$\lambda=0.1875$），满足 $|\boldsymbol{a}_1|\leqslant1$，由式（3）得条件均方误差减小量至少为 $0.140625$。

### 3.3　单步安全补偿律与复杂度分析

**定理2**　若方向 $\boldsymbol{d}_t$ 对所有相容参数均满足 $\boldsymbol{d}_t^{\mathsf T}\boldsymbol{W}\boldsymbol{\delta}_t^+\geqslant\underline{\zeta}_t(\boldsymbol{d}_t)>0$，取补偿量 $\boldsymbol{a}_t=\lambda \boldsymbol{d}_t$，其中
$$
\begin{aligned}D_t=\boldsymbol{d}_t^{\mathsf T}\boldsymbol{W}\boldsymbol{d}_t,\\
\lambda=\min\!\left\{
\frac{\underline{\zeta}_t(\boldsymbol{d}_t)}{D_t},
\frac{a_{\max}}{\|\boldsymbol{d}_t\|_1}
\right\},\quad a_{\max}>0.\end{aligned}\tag{14}
$$
则 $\|\boldsymbol{a}_t\|_1\leqslant a_{\max}$，且在真参数受相容集合覆盖时，当前时刻条件均方误差严格下降。

**证明**　由式（3）及方向约束，有 $\Delta_t(\boldsymbol{a}_t\mid\theta)\geqslant2\lambda\underline{\zeta}_t(\boldsymbol{d}_t)-\lambda^2D_t$。令 $\lambda^*=\underline{\zeta}_t(\boldsymbol{d}_t)/D_t$，写作 $\lambda=\kappa\lambda^*$，其中 $0<\kappa\leqslant1$。代入上述二次下界可得
$$
\begin{aligned}
\Delta_t(\boldsymbol{a}_t\mid\theta)
&\geqslant(2\kappa-\kappa^2)\frac{\underline{\zeta}_t(\boldsymbol{d}_t)^2}{D_t}\\
&\geqslant\kappa^2\frac{\underline{\zeta}_t(\boldsymbol{d}_t)^2}{D_t}
=\boldsymbol{a}_t^{\mathsf T}\boldsymbol{W}\boldsymbol{a}_t>0.
\end{aligned}
$$
因为 $2\kappa(1-\kappa)\geqslant0$，第二个不等式成立。二次下界在 $[0,\lambda^*]$ 上单调增加，故方向保形 $\ell_1$ 限幅将补偿量保持在该区间内。证毕。

算法1给出逐时刻计算顺序。相容参数集仅在指定集合更新时刻依据新记录收紧；单位响应、旧方向、区间投影及当前时刻补偿量则逐时刻更新。

**算法1　固定幅值区间补偿**
**Algorithm 1　Fixed-interval bias compensation**

**输入**　可信历史观测信息、偏置先验区间、显著性水平 $\varepsilon\in(0,1)$ 及输出幅值上限 $a_{\max}$。

1. 对 $t=0,1,\ldots$，按第1.1节及式（5）、（6）更新名义估计、协方差及各起点单位响应。
2. 对已保留方向逐时刻按 $\boldsymbol{d}_t^{\mathsf T}\boldsymbol{W}=\boldsymbol{d}_{t-1}^{\mathsf T}\boldsymbol{W}\boldsymbol{F}_t^{-1}$ 传播；正数归一化时同步缩放投影约束。
3. 若 $t\in\mathcal T_q$，检验新方向。仅当相容参数集内所有低投影候选参数均被排除时，收紧各起点区间并保留该方向。
4. 每个时刻对各保留方向按式（10）计算投影下界。对下界为正的方向按式（14）生成限幅补偿，按定理2的二次下界计算对应条件MSE改善下界并选取其中最大者作为区间法可行补偿量；否则取$\boldsymbol{a}_t=0$。
5. ??FI?HS??????????????????????? $\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$?????????????????????????

**输出**　输出端补偿估计 $\boldsymbol{m}_t^R$。

**在线计算复杂度**　非集合更新时刻主要计算单位响应递推、方向传播和各起点区间端点的最小值，稠密矩阵实现每步计算量为 $O(|\mathcal K_t|n^2+n^3)$。周期更新时刻固定起点后，$N_{\mathrm{tx}}$ 次发送至多把先验幅值区间分为 $N_{\mathrm{tx}}+1$ 个开区间；由性质1在各段比较端点及唯一驻点，搜索规模随发送次数线性增长。

## 4　仿真实验与分析

### 4.1　算例1　双容液位过程

双容液位偏差模型的状态矩阵和输入矩阵为
$$
\begin{aligned}
\boldsymbol{A}&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\\
\boldsymbol{B}&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
\end{aligned}
$$

![](submission_evidence/final_figures/two_tank_dynamics.png){width="6.3in"}

**图2　活跃窗口残余偏置与累计条件MSE改善下界**
**Fig. 2　Residual bias in the active window and cumulative conditional MSE-improvement lower bound**


其余参数取 $\boldsymbol{C}=[1,0]$、$\boldsymbol{Q}=0.0025\boldsymbol{I}$、$R=0.02$、$Z=2$、$\boldsymbol{P}_0=0.25\boldsymbol{I}$、$\boldsymbol{W}=\boldsymbol{I}$。控制输入 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 每60步切换，状态为上下水箱液位相对工作点的偏差，单位为cm。

共进行116 次独立蒙特卡洛仿真，每次 608 步，包括正常工况36次、正负向大偏置各20次、正负向中偏置各12次、正负向微弱偏置各8次。攻击起点为第50时刻，评估窗为第50至561步，集合更新时刻为127、255、383和511，$\varepsilon=0.001$。双侧先验为 $[-0.35,0.35]$ cm，参考网格为 $\{\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}\}$；补偿幅值上限为1 cm，有效阈值为 $6.25\times10^{-4}$ cm$^2$，已知微扰满足 $|r_t|<0.012$ cm。

对比方法包括NOM、PC-0、PC-95、PC-99.5、HS与FI。PC方法依据最大似然候选更新输出端补偿向量 $\boldsymbol{a}_t=\mathrm{sat}_{a_{\max}}(\hat b\boldsymbol{H}_{\hat k,t})$，不改变主滤波器状态；PC-95和PC-99.5的检测阈值依据200次正常工况蒙特卡洛仿真的最高得分分位点确定，分别为4.12和5.46。补偿幅值上限为 $a_{\max}=1$ cm，有效补偿阈值为 $\eta=6.25\times10^{-4}$ cm$^2$。PC方法中的 $\mathrm{sat}_{a_{\max}}(\cdot)$ 为方向保形的 $\ell_1$ 范数限幅算子。有效补偿步数统计改善下界达到阈值的时刻数。累计条件MSE改善量按式（3）求和，累计实际误差改善量为 $J=\sum_{t\in\mathcal W}(\|\boldsymbol{x}_t-\boldsymbol{m}_t^M\|_{\boldsymbol{W}}^2-\|\boldsymbol{x}_t-\boldsymbol{m}_t^R\|_{\boldsymbol{W}}^2)$，其中 $\mathcal W$ 为评估窗口。

图2(a)显示第508至560时刻。第511时刻两法同步取得方向约束；第515时刻新发包后，HS下界归零并退回NOM，FI仍利用恒定幅值区间抑制偏置。图2(b)为20次正向大偏置仿真的平均累计条件MSE改善下界。跨多轮更新的统计平均表明，FI优势随更新轮次持续累积。图3中，新发送按推论1增强下界，静默期按推论2演化，正、负向样本分别连续有效44步和15步。

**表1　双容液位过程各补偿方法的蒙特卡洛综合性能对比**
**Table 1　Monte Carlo performance comparison of compensation methods in the two-tank process**

| 补偿方法 | 离线正常标定 | 正常误补偿（36次） | 攻击条件恶化（64次） | 有效步数（正/负大偏置） | 累计改善 $J$（正/负大偏置）/ cm$^2$ |
|---|---:|---:|---:|---:|---:|
| PC-0 | 否 | 36/36 | 5/64 | 不适用 | 5.269 / 8.287 |
| PC-95 | 是（200次） | 3/36 | 5/64 | 不适用 | 4.863 / 7.234 |
| PC-99.5 | 是（200次） | 0/36 | 4/64 | 不适用 | 5.296 / 7.120 |
| HS | 否 | 0/36 | 0/64 | 9.2 / 7.3 | 0.055 / 0.147 |
| **FI（本文方法）** | **否** | **0/36** | **0/64** | **34.9 / 28.4** | **0.380 / 0.509** |

注：攻击工况包括正负向大偏置和中偏置。FI相对HS的同组蒙特卡洛配对改善增量95%区间分别为0.326 [0.179, 0.473] cm$^2$和0.362 [0.211, 0.513] cm$^2$。

表1显示，FI无需离线正常样本标定，在正常工况下无误补偿，攻击样本中未出现累计条件恶化；大偏置下有效补偿步数达到HS的近4倍，配对改善区间均为正。三种点补偿取得较大的平均实际改善，但均出现过累计条件改善为负的样本，其中两种阈值方法还需离线标定，体现了补偿精度与条件安全保证的权衡。微弱偏置及正常工况下HS和FI均未启动，正向中偏置的有效步数由5.5步增至11.9步，负向中偏置在本组样本中未达到阈值。双精度实现平均每次608步仿真耗时29.75 ms，每次集合更新约1.08 ms。

![](submission_evidence/final_figures/separation_bounds.png){width="6.3in"}

**图3　半空间法与固定幅值区间法的条件MSE改善下界**
**Fig. 3　Conditional MSE-improvement bounds under HS and FI**
注：(a)正向大偏置$b=+0.35$ cm，自第515时刻起连续有效44步；(b)负向大偏置$b=-0.35$ cm，自第386时刻起连续有效15步。

### 4.2　算例2　弱不稳定二维系统

算例2为无量纲自治系统，状态矩阵为
$$
\boldsymbol{A}=\begin{bmatrix}1.02&0.10\\0&0.97\end{bmatrix}.
$$
其谱半径为 $\rho(\boldsymbol{A})=1.02$、$\boldsymbol{C}=[1,0]$、$\boldsymbol{Q}=0.05\boldsymbol{I}$、$R=0.20$、$Z=2$、$\boldsymbol{P}_0=0.8\boldsymbol{I}$，采用单侧先验 $[0,0.25]$ 和参考幅值网格 $\{0.05,0.10,0.25\}$，共进行130次独立蒙特卡洛仿真。仿真长度为608步，攻击组的评估窗口为$[k,k+511]$，正常组为$[50,561]$；集合更新时刻、$\varepsilon$、$a_{\max}$和$\eta$沿用算例1的数值（无量纲）。参考偏移为已知独立微扰，$r_0=0$、$|r_t|<0.012$。大偏置与微弱偏置分别为0.25、0.10，微弱偏置在$k=50$和$k=96$各取8次。

**表2　弱不稳定二维系统下FI与HS的蒙特卡洛配对比较**
**Table 2　Paired Monte Carlo comparison of FI and HS in the weakly unstable system**

| 工况 | 仿真次数 | 有效补偿次数（HS/FI） | 平均有效步数（HS/FI） | FI−HS配对改善差[95%区间] | 末期有效占比（FI） |
|---|---:|---:|---:|---:|---:|
| 早期大偏置（$k=50$） | 56 | 43/43 | 3.9 / **97.1** | **1.351** [0.975, 1.726] | **33/56** |
| 晚期大偏置（$k=96$） | 10 | 7/7 | 2.7 / **89.2** | **1.078** [0.480, 1.675] | **4/10** |
| 微弱偏置 | 16 | 0/0 | 0 / 0 | 0 | 0/16 |
| 正常工况 | 48 | 0/0 | 0 / 0 | 0 | 0/48 |

注：状态及累计误差为无量纲量；配对改善差按同组蒙特卡洛样本的实际累计误差改善量计算。

在单侧先验$[0,0.25]$下，若$h_i>0$，HS独立扣减的最小增量为0；FI经式（9）收紧且$L_{k,\tau}>0$时，可增加至少$L_{k,\tau}h_i$的投影。该差异有助于解释两法在后续发送后的持续性差别。早、晚期大偏置的有效步数分别由3.9、2.7步增至97.1、89.2步，配对改善区间均为正，早期组有33/56次持续有效至评估结束。两组共66次大偏置仿真中，HS和FI均未出现累计条件MSE恶化（0/66）；微弱偏置和正常工况均未启动补偿。

![](submission_evidence/final_figures/decay_2panel.png){width="6.3in"}

**图4　偏置衰减下有效补偿步数与下界越界次数**
**Fig. 4　Effective compensation steps and lower-bound exceedances under bias decay**
注：(b)12条轨迹的评估窗口内，静态FI与FI-d各核验1202个非零补偿步；越界次数分别为28/1202（2.3%）和0/1202。

### 4.3　偏置缓慢衰减下的适应性讨论

从双容正向大偏置工况中选取前12次独立蒙特卡洛仿真，考察偏置在评估窗内线性衰减至初值50%的情形。图4(a)显示，偏置衰减加剧时静态FI的有效补偿步数相应减少，最大衰减下偶有单步改善低于标称下界，但累计条件改善仍非负。令 $\kappa_b$ 为单步偏置漂移幅值上界（50%衰减工况下取 $\kappa_b=0.175/511\approx3.42\times10^{-4}$ cm/步），在下游投影下界中扣除漂移余量 $\kappa_b\sum_{s=\tau+1}^t(s-\tau)|h_s|$ 后，在12条轨迹的评估窗口内，静态FI与FI-d各核验1202个非零补偿步。静态FI有28次（28/1202，2.3%）改善低于标称下界，FI-d为0/1202，见图4(b)，平均有效补偿步数由18.1步变为16.5步。该余量仅补偿集合更新后的下游漂移，尚未计入更新前的历史漂移及其对上游覆盖的影响，完整覆盖证明将作为后续研究重点。

## 5　结束语

针对单传感器随机事件触发远程状态估计中触发发送后恒定偏置攻击的安全补偿问题，本文提出非侵入式输出端幅值区间补偿方法。发送量测与静默事件的混合条件分布给出名义估计偏差与偏置幅值的线性解耦关系，因果参考预测似然比据此构造全更新时刻同时覆盖的相容参数集。利用对数似然的分段严格凹性获得方向约束，并将其反演为逐起点幅值区间，保留跨发送步的幅值相关性。本文给出半空间传播失效后固定幅值区间传播仍保持正投影下界的充分条件，分析同向发送增强与静默期传播，并在同时覆盖事件上构造满足输出限幅的条件均方误差非恶化补偿律。

在双容液位过程与弱不稳定二维系统的蒙特卡洛仿真中，大偏置下有效补偿步数达到半空间法的近4倍和20倍以上，且未见正常误补偿与累计条件恶化。方法无需离线正常样本阈值标定，双精度实现每次608步仿真平均耗时29.75 ms。偏置缓慢衰减时，下游漂移松弛基本保留补偿续航并消除了已测样本的低于标称下界的越界现象。后续将研究时变偏置的同时覆盖证明，以及模型摄动、触发检验前攻击和闭环反馈耦合对补偿性能的影响。

## 参考文献


[1] HAN D, MO Y, WU J, et al. Stochastic event-triggered sensor schedule for remote state estimation[J]. IEEE Transactions on Automatic Control, 2015, 60(10): 2661–2675. DOI: 10.1109/TAC.2015.2406975.

[2] 吴寒, 丁文杰, 杨文. 基于新息的网络化系统高效量化编码通信方法[J]. 华东理工大学学报（自然科学版）, 2026, 52(4): 543–552. DOI: 10.14135/j.cnki.1006-3080.20251214001.

[3] HU Z, CHEN B, WANG R, et al. Multi-sensor state estimation with a sequential stochastic event-triggered mechanism[J]. IEEE Transactions on Signal and Information Processing over Networks, 2025, 11: 342–352. DOI: 10.1109/TSIPN.2025.3546477.

[4] SHEN Y, SHUI Y, HU Z, et al. Event-triggered nonlinear state estimation with quantized innovations[J]. Journal of the Franklin Institute, 2025, 362(1): 107339. DOI: 10.1016/j.jfranklin.2024.107339.

[5] HU Z Y, CHEN B, WANG R S, et al. Remote state estimation with posterior-based stochastic event-triggered schedule[J]. IEEE Transactions on Automatic Control, 2024, 69(2): 1194–1201. DOI: 10.1109/TAC.2023.3278943.

[6] 王彩云, 李芳菲. 基于KL散度检测器下的最优线性欺诈攻击[J]. 华东理工大学学报（自然科学版）, 2021, 47(5): 627–634. DOI: 10.14135/j.cnki.1006-3080.20200802001.

[7] 陈佳玲, 杨文. 基于水印的参数不确定性电力系统攻击检测方法[J]. 华东理工大学学报（自然科学版）, 2025, 51(5): 671–680. DOI: 10.14135/j.cnki.1006-3080.20241227001.

[8] SHANG J, YU H, CHEN T. Worst-case stealthy attacks on stochastic event-based state estimation[J]. IEEE Transactions on Automatic Control, 2022, 67(4): 2052–2059. DOI: 10.1109/TAC.2021.3071948.

[9] GUO Z, ZHOU J, CHEN T. Optimal stochastic event-triggered attack on remote state estimation[J]. Automatica, 2025, 179: 112463. DOI: 10.1016/j.automatica.2025.112463.

[10] SONG Y, YE D. Optimal stealthy attack against stochastic event-based scheduling for remote state estimation in cyber-physical systems[J]. International Journal of Robust and Nonlinear Control, 2022, 32(6): 3511–3526. DOI: 10.1002/rnc.5967.

[11] DENG Y H, YU H, LI Y Z. Stealthy insider attack on stochastic event-triggered scheduler: Dealing with non-Gaussian components[J]. IEEE Transactions on Information Forensics and Security, 2024, 19: 6886–6895. DOI: 10.1109/TIFS.2024.3427005.

[12] XU Q, XIONG J. Scheduler-pointed false data injection attack for event-based remote state estimation[J]. Automatica, 2024, 162: 111523. DOI: 10.1016/j.automatica.2024.111523.

[13] ZHANG L B, SHANG J, WANG Z D, et al. Remote state estimation under stochastic stealthy attacks: Short-term optimization and long-term convergence analysis[J]. IEEE Transactions on Automatic Control, 2026, 71(8): 5382–5396. DOI: 10.1109/TAC.2026.3672354.

[14] SHANG J, ZHAO D, ZHANG H, et al. Single-dimensional encryption against stealthy attacks on stochastic event-based estimation[J]. IEEE/CAA Journal of Automatica Sinica, 2026, 13(1): 233–235. DOI: 10.1109/JAS.2025.125381.

[15] FRIEDLAND B. Treatment of bias in recursive filtering[J]. IEEE Transactions on Automatic Control, 1969, 14(4): 359–367. DOI: 10.1109/TAC.1969.1099223.

[16] LI M, HU Y, GUO J. State estimation for linear discrete-time systems with binary-valued quantized innovations against data tampering attacks[J]. Journal of the Franklin Institute, 2024, 361(8): 106817. DOI: 10.1016/j.jfranklin.2024.106817.

[17] LI M, HU Y, GUO J. Fusion state estimation of CPS under quantized observations and tampering attacks[J]. IEEE Sensors Journal, 2024, 24(11): 18232–18243. DOI: 10.1109/JSEN.2024.3393725.

[18] LI M, HU Y, GUO J. Transmission scheduling for remote state estimation with quantized communication against tampering attacks[J]. Ad Hoc Networks, 2025, 178: 103997. DOI: 10.1016/j.adhoc.2025.103997.

[19] LI M, XUE W, ZHAO Y, et al. Remote state estimation with quantized communication against Markov tampering attack[J]. IEEE Transactions on Signal and Information Processing over Networks, 2026, 12: 452–463. DOI: 10.1109/TSIPN.2026.3672342.

[20] LIU J, LI M, GUO J. Remote estimation with binary-switching sensors under tampering attack: Identification-compensated method using quantized communication[J]. Ad Hoc Networks, 2026, 190: 104269. DOI: 10.1016/j.adhoc.2026.104269.

[21] DEGHAT M, UGRINOVSKII V, SHAMES I, et al. Detection and mitigation of biasing attacks on distributed estimation networks[J]. Automatica, 2019, 99: 369–381. DOI: 10.1016/j.automatica.2018.10.052.

[22] XU H, YANG Y, SHANG J, et al. Integrity attacks on remote estimation with spatial-temporal information sources[J]. Automatica, 2023, 155: 111172. DOI: 10.1016/j.automatica.2023.111172.

[23] KHAZRAEI A, PAJIĆ M. Attack-resilient state estimation with intermittent data authentication[J]. Automatica, 2022, 138: 110035. DOI: 10.1016/j.automatica.2021.110035.

[24] XU W Y, WANG Z D, HU L, et al. State estimation under joint false data injection attacks: Dealing with constraints and insecurity[J]. IEEE Transactions on Automatic Control, 2022, 67(12): 6745–6753. DOI: 10.1109/TAC.2021.3131145.

[25] CHEN K, SONG H, SHI P, et al. Probability-guaranteed distributed set-membership secure fusion estimation against nonlinear hybrid attacks[J]. IEEE Transactions on Automation Science and Engineering, 2025, 22: 5539–5550. DOI: 10.1109/TASE.2024.3424190.

[26] ZHANG X Y, YANG G H. Distributed secure state estimation for cyber-physical systems: A residual-exchanging approach under FDI attacks[J]. Journal of the Franklin Institute, 2026, 363(13): 108914. DOI: 10.1016/j.jfranklin.2026.108914.

[27] HOWARD S R, RAMDAS A, MCAULIFFE J, et al. Time-uniform, nonparametric, nonasymptotic confidence sequences[J]. The Annals of Statistics, 2021, 49(2): 1055–1080. DOI: 10.1214/20-AOS1991.

## Interval-Based Compensation for Constant Bias in Stochastic Event-Triggered Remote Estimation

**Author(s):** ____________________

**Affiliation(s):** ____________________

**Abstract:**　A nonintrusive output compensation method is developed for single-sensor stochastic event-triggered remote estimation under constant-bias attacks of unknown onset and magnitude after transmission. The joint conditional distribution of measurements and silent events yields a linear bias-response model. A causal predictive likelihood ratio defines a compatible parameter set with simultaneous coverage at all prescribed update times, and piecewise strict concavity of the log likelihood allows linear directional constraints to be computed. Inverting these constraints into onset-specific bias intervals preserves the common magnitude across transmissions. A sufficient condition is established under which fixed-interval propagation retains a positive error-projection bound after half-space propagation loses its positive bound. Same-direction transmissions and silent-period evolution are analyzed, and an output-limited compensation law guarantees non-increasing conditional mean-square error on the simultaneous coverage event. Monte Carlo simulations of a two-tank process and a weakly unstable two-dimensional system show that the method requires no offline threshold calibration on attack-free data. Under large biases, effective compensation lasts nearly four times and more than twenty times as long as with half-space propagation, respectively. A 608-step simulation takes 29.75 ms on average. Under slowly decaying bias, downstream drift relaxation eliminates observed violations of the nominal lower bound while largely preserving effective compensation duration.

**Key words:**　stochastic event triggering; remote state estimation; constant bias; magnitude interval; conditional mean-square error
