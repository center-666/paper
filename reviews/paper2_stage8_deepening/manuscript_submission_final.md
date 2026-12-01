# 基于幅值区间的事件触发偏置补偿方法

**摘要：**　针对单传感器随机事件触发远程状态估计中量测数据触发发送后遭受未知起点与未知幅值恒定偏置攻击的问题，提出一种非侵入式输出端幅值区间安全补偿方法。首先，基于发送量测与静默事件的混合条件分布建立线性偏置解耦模型，并借助因果参考预测似然比构造满足全更新时刻覆盖的相容参数集，利用对数似然的分段严格凹性求解线性方向误差约束。其次，将方向约束反演为逐起点的恒定偏置幅值区间以保留跨发送步的幅值相关性，证明了传统半空间传播失效后固定幅值区间传播仍保持正误差投影下界的充分条件，揭示了同向发送强化与静默期衰减的演化特性，进而设计了满足输出限幅的单步安全补偿律。最后，在双容液位过程与弱不稳定二维系统上的蒙特卡洛仿真表明：所提方法无需离线正常样本阈值标定，在相容集同时覆盖事件上可保证逐时刻条件均方误差非恶化；大偏置工况下，其有效补偿步数较半空间法分别提升近4倍与20倍以上，单次608步仿真平均耗时仅29.75 ms，且在偏置缓慢衰减下引入漂移松弛可有效消除低于标称下界的越界现象。

**关键词：**　随机事件触发；远程状态估计；恒定偏置；幅值区间；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

随着化工过程监控、智能电网与无人系统等工业信息物理系统（CPS）的广泛应用，现场传感器通常以固定周期采集过程状态，但多节点共享的受限无线信道难以承载全部量测数据的实时上传。事件触发状态估计通过依据量测新息或估计偏差按需触发传输，成为缓解通信带宽瓶颈的有效途径。在确定性阈值触发机制下，传感端静默意味着新息落入特定有界区间，导致后验状态分布呈现非高斯截断特性，往往需要借助近似滤波处理。为此，Han 等[1]提出了基于高斯型触发概率的随机事件触发调度机制，使静默事件等价于以共享预测中心为虚拟量测、等效量测噪声方差增大的高斯更新，从而在削减发送率的同时严格保持条件高斯结构。围绕该框架，吴寒等[2]进一步结合新息统计特性设计了反馈量化编码通信方法以平衡精度与带宽；后续研究亦将其拓展至多传感器顺序随机触发[3]、带量化新息的非线性事件触发估计[4]以及基于后验信息的随机触发调度[5]。然而，在采集与转发分离的工业无线链路中，即便传感端依据本地干净量测完成事件触发检验，并通过链路层认证帧头保护事件位、时序与共享预测中心，触发发送后的上行量测数据仍可能在转发环节遭受恒定偏置形式的虚假数据注入（FDI）攻击。此时，单传感器接收端既须利用静默与发送事件更新状态，又须在攻击起点与幅值未知的条件下确定输出端状态估计应施加的补偿量；由于历次发送与静默序列直接决定了滤波增益及偏差传播路径，安全补偿设计必须严格依据接收端实际观测到的事件与量测历史。

针对网络化状态估计中的数据篡改威胁，已有研究首先分析攻击的隐蔽条件与检测方法。王彩云和李芳菲[6]在 KL 散度约束下研究最优线性欺诈攻击，陈佳玲和杨文[7]将物理水印与残差检验用于参数不确定电力系统。针对随机事件触发调度，Shang 等[8]、Guo 等[9]和 Song 等[10]分别分析隐蔽攻击及其对估计性能的影响；Deng 等[11]与 Xu 等[12]研究了非高斯调度器攻击和调度器指向型虚假数据注入。Zhang 等[13]进一步讨论随机隐蔽攻击下的短期优化与长期收敛，Shang 等[14]则利用单维加密增强主动辨识能力。

当偏置已进入滤波器并造成估计偏差累积时，仅检测异常不能消除既有误差。Friedland[15]通过两级递归滤波分离状态动态与恒定偏置响应；Li 等[16–19]围绕二值新息、量化观测、传输调度及马尔可夫篡改攻击研究辨识与补偿，Liu 等[20]则面向二值切换传感器提出一体化估计方法。分布式偏置抑制[21]、时空信息完整性估计[22]、间歇认证[23]、受约束估计[24]、分布式集合成员融合[25]和残差交换[26]利用多节点观测、可信认证或集合约束提供安全估计。上述方法分别从检测、辨识和空间冗余出发，但单传感器稀疏触发条件下可直接利用的独立观测较少，攻击起点和幅值又未知，补偿决策仍需面对逐时刻风险约束。

在单传感器场景中，报警只能说明数据偏离标称模型。由于事件触发使可信发送稀疏，不同攻击起点与偏置幅值可能与现有观测历史相容，却对应不同的当前状态偏差。直接按最大似然参数补偿，可能对其他仍相容的真实参数过补偿；依赖正常样本离线标定阈值，也不能给出单次补偿后的条件MSE非恶化保证。

另一困难来自方向约束的跨时刻传播。时间一致置信序列[27]可控制预设更新时刻上的参数遗漏概率，并据此给出名义估计偏差的线性方向约束。但常规半空间法（Half-Space Propagation, HS）在每次新发送后都从先验幅值区间独立选择最坏情形，允许相邻发送分别取相反符号。恒定偏置模型不允许这种组合；状态空间外包却会把它纳入，令方向下界可能过早降至零。

针对上述问题，本文提出固定幅值区间传播方法（Fixed-Interval Propagation, FI），作为不回写名义滤波器与事件触发闭环的输出端补偿器。方法将可信历史导出的方向约束反演为逐攻击起点的恒定幅值区间，并在后续发送中沿用同一区间。由此保留恒定偏置跨发送时刻的相关性，再依据正投影下界计算满足输出限幅的补偿量。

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
两种估计具有相同的后验误差协方差，风险差只由均值偏差与补偿量决定。相减并消去公共协方差项，得到条件MSE改善量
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

第1.2节给出条件MSE目标；本节推导偏置响应的线性递推。

**引理1**　在给定历史观测信息 $\mathcal H_{t-1}$ 和当前时刻已知参考偏移 $r_t$ 的条件下，固定真参数 $\theta=(k,b)$。其中 $\boldsymbol{\mu}_t^{\theta,-}$ 为先验条件状态均值。令 $\xi_t^\theta=\boldsymbol{C}(\boldsymbol{\mu}_t^{\theta,-}-\boldsymbol{m}_t^-)$、$\beta_{k,t}=b\mathbf{1}_{\{t\geqslant k\}}$，并记
$$
S_t=\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R,\qquad \nu_t=z_t-\boldsymbol{C}\boldsymbol{m}_t^-.
$$
$\nu_t$ 为名义新息，仅在发送时定义。相对于发送量测与静默事件构成的混合条件分布，发送量测的联合密度与静默事件概率分别为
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
令 $\boldsymbol{H}_{k,-1}=\boldsymbol{0}$。式（6）表明，攻击幅值只作为单位响应的比例因子；触发历史与系统动态均包含在 $\boldsymbol{H}_{k,t}$ 中。单位偏置响应满足
$$
\begin{aligned}
\boldsymbol{H}_{k,t}&=\boldsymbol{F}_t\boldsymbol{H}_{k,t-1}+\gamma_t\boldsymbol{K}_{1,t}\mathbf{1}_{\{t\geqslant k\}},\\
\boldsymbol{\delta}_t^+&=b\boldsymbol{H}_{k,t}.
\end{aligned}\tag{6}
$$

式（4）描述接收端记录的条件分布，式（6）描述同一记录下偏置如何传入估计；前者用于检验参数，后者用于传播风险约束。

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

式（6）给出线性偏置响应；本节据观测历史筛选参数并提取方向约束。

令 $O_t$ 表示第 $t$ 时刻的观测记录，即静默分支的事件位，或发送分支的事件位与接收量测。给定参数 $\theta=(k,b)$，由式（4）得到条件密度 $p_{\theta,t}(O_t\mid\mathcal H_{t-1},r_t)$，并设 $\Theta=\{0,1,\ldots\}\times[l,u]$。历史观测序列的联合密度为
$$
p_\theta^{(t)}(O_{0:t})=\prod_{s=0}^t p_{\theta,s}(O_s\mid\mathcal H_{s-1},r_s).
$$
取任意因果参考预测密度 $q_t(O_t\mid\mathcal H_{t-1},r_t)$，要求其对每个历史满足条件归一化，即静默概率与发送条件密度积分之和为1。记 $q^{(t)}=\prod_{s=0}^t q_s$，并定义相容参数集
$$
\mathcal C_t(\varepsilon)=\left\{\theta\in\Theta:
p_\theta^{(t)}\geqslant\varepsilon q^{(t)}\right\}.\tag{7}
$$
在无攻击标称模型联合密度 $p_0^{(t)}>0$ 时，定义对数似然比 $\ell_t(\theta)=\ln(p_\theta^{(t)}/p_0^{(t)})$，则式（7）等价于
$$
\mathcal C_t(\varepsilon)=\left\{\theta:\ell_t(\theta)\geqslant
\ln\frac{q^{(t)}}{p_0^{(t)}}+\ln\varepsilon\right\}.
$$

**引理2（相容参数集的同时覆盖性）**　对固定真参数 $\theta$，任意有限预设更新时刻集合 $\mathcal T_q$ 均满足
$$
\Pr_\theta\{\exists t\in\mathcal T_q:\theta\notin\mathcal C_t(\varepsilon)\}\leqslant\varepsilon.\tag{8}
$$
**证明**　令 $A_t$ 表示真参数首次于预设更新时刻 $t$ 被排除的事件。这些事件两两互斥，且在 $A_t$ 上有 $p_\theta^{(t)}<\varepsilon q^{(t)}$，故
$$
\begin{aligned}
\Pr_\theta\left(\bigcup_{t\in\mathcal T_q}A_t\right)
&=\sum_{t\in\mathcal T_q}\Pr_\theta(A_t)\\
&\leqslant\varepsilon\sum_{t\in\mathcal T_q}\mathbb Q(A_t)
\leqslant\varepsilon.
\end{aligned}
$$
其中 $\mathbb Q$ 由因果参考预测密度 $q_t$ 生成。证毕。

引理2控制预设更新时刻集合上的联合遗漏概率，因果参考预测分布 $q_t$ 则为似然比较提供逐时刻归一化基准。

**性质1（对数似然的分段严格凹性）**　固定起点 $k$ 后，候选滤波均值和量测偏移关于标量 $b$ 呈仿射关系，发送与静默高斯项的对数似然均为凹二次函数。当 $k$ 后至少有一次发送时，每个受攻击发送时刻还含触发项
$$
\ln\left[1-\exp\left(-\frac Z2(\nu_s-r_s-b)^2\right)\right].
$$
该项在 $b=\nu_s-r_s$ 处趋于 $-\infty$。令 $\chi_s=Z(\nu_s-r_s-b)^2/2>0$。由 $\chi_s''=Z$、$(\chi_s')^2=2Z\chi_s$，对触发项关于 $b$ 求二阶导得
$$
Z\,\frac{e^{\chi_s}(1-2\chi_s)-1}{(e^{\chi_s}-1)^2}<0.
$$
这是因为 $\psi(\chi)=e^\chi(1-2\chi)-1$ 满足 $\psi(0)=0$ 且 $\psi'(\chi)=-e^\chi(1+2\chi)<0$（$\chi>0$）。因此，将幅值区间按触发似然奇异点切分后，累计对数似然在每个开子区间上严格凹；求上确界只需比较端点的单侧极限与子区间内部可能存在的唯一驻点。若起点之后没有发送，则似然与 $b$ 无关，且该起点的单位响应为零。

相容集边界含触发概率产生的非凸对数项，不能直接代入状态递推。为得到可传播的线性条件，在更新时刻 $\tau\in\mathcal T_q$，先由最大似然参数估计 $(\hat k,\hat b)$ 计算 $\hat{\boldsymbol\delta}_\tau=\hat b\boldsymbol H_{\hat k,\tau}$，再按 $\|\hat{\boldsymbol\delta}_\tau\|_\infty$ 归一化得到候选方向 $\boldsymbol d_\tau$。若该偏差向量为零，则跳过本次方向提取。对非零方向依次检验
$$
\zeta_\tau\in\{0.025,\,0.05,\,0.10\}\|\boldsymbol d_\tau\|_1,
$$
并保留通过检验的最大阈值。

给定候选阈值，记起点 $k$ 的方向响应投影为 $s_{k,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol H_{k,\tau}$，并定义低投影危险参数集
$$
\mathcal B_\tau(\boldsymbol d_\tau,\zeta_\tau)=
\left\{\theta=(k,b)\in\Theta: b s_{k,\tau}<\zeta_\tau\right\}.
$$

该集合也包含无攻击参数及未来起点 $k>\tau$，因为这些参数在时刻 $\tau$ 的响应为零。对每个起点，性质1将幅值先验分成若干开子区间。若低投影集合内每个区间的对数似然上确界均低于下列相容集阈值，则这些参数不属于相容集：
$$
\ln\frac{q^{(\tau)}}{p_0^{(\tau)}}+\ln\varepsilon.
$$

当相容集非空且检验通过时，得到

$$
\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\delta_\tau^+\geqslant\zeta_\tau.
$$
三个阈值只是对同一相容集作确定性投影，在引理2的同时覆盖条件下成立，不增加遗漏概率预算。若检验未能排除全部低投影参数，则当前时刻不更新方向约束，继续沿用已有约束传播。

**注1（参考预测密度的递推构造）**　类似于多模型滤波的混合预测思想，将若干固定偏置参考模型按递减权重因果混合，可用逐步递推保证每步条件归一化。本文采用起点为 $k=0$ 的固定幅值条件模型作为基础参考模型，并按下式因果加权。令 $\omega_t=1/[(t+1)(t+2)]$、$\alpha_t=1/(t+2)$，对 $N_b$ 个参考幅值 $\{b_j\}_{j=1}^{N_b}$ 定义参考单步密度比
$$
\Lambda_{j,t}=\frac{p_{(0,b_j),t}(O_t\mid\mathcal H_{t-1},r_t)}
{p_{0,t}(O_t\mid\mathcal H_{t-1},r_t)},
$$
并递推
$$
\begin{aligned}
M_{j,t}&=(M_{j,t-1}+\omega_t)\Lambda_{j,t},\\
E_t&=\frac1{N_b}\sum_{j=1}^{N_b}M_{j,t}+\alpha_t,
\qquad M_{j,-1}=0.
\end{aligned}
$$
令 $q_t=p_{0,t}E_t/E_{t-1}$，其中 $E_{-1}=1$、$\alpha_{-1}=1$。各参考条件密度均满足条件归一化，且 $\alpha_{t-1}-\alpha_t=\omega_t$，因此该递推定义逐时刻归一化的因果预测分布。参考幅值网格见第4节。

## 3　幅值区间传播与单步安全补偿律

### 3.1　伴随方向与幅值区间传播

第2.2节给出方向下界；本节说明其传播并比较两种传播方式。

取集合更新时刻 $\tau\in\mathcal T_q$ 及其方向约束 $\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\delta_\tau^+\geqslant\zeta_\tau$。为把这一约束沿系统动态传到后续时刻，先定义状态转移乘积：对 $j>i$，令 $\boldsymbol\Phi_{j,i}=\boldsymbol F_j\cdots\boldsymbol F_{i+1}$，并令 $\boldsymbol\Phi_{i,i}=\boldsymbol I$。当 $\boldsymbol F_j$ 非奇异时，对 $j\geqslant i\geqslant\tau$ 定义伴随传播方向
$$
\boldsymbol d_j=\boldsymbol W^{-1}\boldsymbol\Phi_{j,\tau}^{-\mathsf T}\boldsymbol W\boldsymbol d_\tau,
$$
从而 $\boldsymbol d_j^{\mathsf T}\boldsymbol W\boldsymbol\Phi_{j,i}=\boldsymbol d_i^{\mathsf T}\boldsymbol W$。这个定义使状态响应沿系统正向传播时，对应的投影方向反向调整，原约束因此可以在后续时刻继续使用。

**注2（伴随传播的可逆条件）**　由矩阵行列式引理，
$$
\det(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)
=\frac{R_{\gamma_t}}{\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R_{\gamma_t}}>0.
$$
因此 $\boldsymbol F_t=(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)\boldsymbol A$ 可逆当且仅当 $\boldsymbol A$ 可逆。第4节两个算例的离散状态矩阵均非奇异，满足这一条件。式（6）的单位响应仍按系统动态正向递推，不需要求逆；求逆只用于传播投影方向。

沿用第2.2节定义的方向响应投影 $s_{k,\tau}$，以下固定候选起点 $k\leqslant\tau$ 传播其幅值区间。
首次方向检验前，各起点的偏置幅值区间取先验 $I_{k,\tau^-}=[l,u]$；若已有区间，则沿用此前的收紧结果。由第2.2节得到的方向约束，对该起点只需保留满足 $b s_{k,\tau}\geqslant\zeta_\tau$ 的幅值：
$$
I_{k,\tau}=\{b\in I_{k,\tau^-}:b s_{k,\tau}\geqslant\zeta_\tau\}.\tag{9}
$$
若 $s_{k,\tau}>0$，约束提高区间下端；若 $s_{k,\tau}<0$，约束降低区间上端；若 $s_{k,\tau}=0$，该起点不满足正投影约束。记非空区间对应的起点集合为 $\mathcal K_\tau$。

先看状态空间半空间法（HS）。令
$$
h_i=\gamma_i\boldsymbol d_i^{\mathsf T}\boldsymbol W\boldsymbol K_{1,i}.
$$
若每次新发送都允许在原先验 $[l,u]$ 中独立选取最不利偏置幅值，则旧方向的保证下界为
$$
\underline\zeta_t^{\mathrm{HS}}=\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}.
$$
这种逐次放宽会把恒定偏置下不可能同时出现的反号幅值组合也纳入最坏情形，因而可能使下界过早降至零。

固定幅值区间法（FI）保留同一攻击起点对应的幅值区间，不在每次发送时重新选择幅值。对 $k\in\mathcal K_\tau$，记 $q_{k,t}=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol H_{k,t}$。在时刻 $t$，由各保留区间端点直接得到投影下界
$$
\underline\zeta_t(\boldsymbol d_t)=
\min_{k\in\mathcal K_\tau}\min\{L_{k,\tau}q_{k,t},U_{k,\tau}q_{k,t}\}.\tag{10}
$$
这是因为固定起点下 $bq_{k,t}$ 关于 $b$ 为线性函数，区间内最小值必在端点取得。两次集合更新之间各起点区间保持不变，单位响应按式（6）正向递推，伴随方向按上式传播；因此静默时刻也可计算沿用约束的投影下界。到新的集合更新时刻，再利用新方向收紧幅值区间。

### 3.2　严格性能分离条件与动力学演化特性

定理1比较同一可信观测历史在时刻 $\tau$ 得到的同一方向约束，之后只考察这条旧约束的传播。记每次发送在伴随方向上的新增投影为 $h_i$，并定义
$$
\begin{aligned}
A_{\tau,t}&=\sum_{i=\tau+1}^t|h_i|,\\
G_{\tau,t}&=\sum_{i=\tau+1}^th_i.
\end{aligned}\tag{11}
$$
若方向按正数缩放，相关投影和下界须同步缩放。

**定理1**　设时刻 $\tau$ 的相容起点集合 $\mathcal K_\tau$ 非空，且各保留区间内的参数满足 $bs_{k,\tau}\geqslant\zeta_\tau>0$。若
$$
\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}\leqslant0,\tag{12}
$$
且
$$
\rho_{\tau,t}=
\min_{k\in\mathcal K_\tau}\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right)>0,\tag{13}
$$
则半空间法（HS）对该旧方向已不能保证正投影下界，而固定幅值区间法（FI）的投影下界仍不小于 $\zeta_\tau\rho_{\tau,t}>0$。结论针对既有约束的传播；新的集合更新可能使任一方法重新获得正方向约束。

**证明**　HS允许每次发送单独选择 $b_i\in[l,u]$，故逐项取最小值所得下界正是式（12）左端。双侧对称先验 $[-b_{\max},b_{\max}]$ 时，该下界为 $\zeta_\tau-b_{\max}A_{\tau,t}$；单侧先验 $[0,b_{\max}]$ 时，仅 $h_i<0$ 的项产生扣减。

FI则在固定起点 $k$ 下始终使用同一个幅值 $b$。由式（6）展开单位响应，
$$
\boldsymbol H_{k,t}=\boldsymbol\Phi_{t,\tau}\boldsymbol H_{k,\tau}
+\sum_{i=\tau+1}^t\gamma_i\boldsymbol\Phi_{t,i}\boldsymbol K_{1,i}.
$$
左乘伴随方向后，
$$
\begin{aligned}
\boldsymbol d_t^{\mathsf T}\boldsymbol W(b\boldsymbol H_{k,t})
&=b(s_{k,\tau}+G_{\tau,t})\\
&=(bs_{k,\tau})\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right).
\end{aligned}
$$
根据 $bs_{k,\tau}\geqslant\zeta_\tau$ 和式（13）的正比例因子条件，对全部保留起点取最小值即可得到结论。证毕。

定理1说明两种传播方法保留的信息不同：HS逐拍放宽幅值，可能组合出与恒定偏置模型不相容的最坏情形；FI保留相同起点下的幅值区间。当新发送在伴随方向上的投影满足式（13）时，FI仍保有正下界。

**推论1（同向发送）**　若 $G_{\tau,t}$ 与所有 $s_{k,\tau}$ 同号，则 $\rho_{\tau,t}\geqslant1$，FI下界不低于 $\zeta_\tau$。若对所有 $k\in\mathcal K_\tau$ 均有 $G_{\tau,t}/s_{k,\tau}>0$，则下界严格增加。补偿幅值仍须满足定理2的输出限幅。

**推论2（静默期下界演化）**　若 $(\tau,t]$ 内没有新数据包，所有 $h_i=0$，于是 $G_{\tau,t}=0$、$\rho_{\tau,t}=1$，FI的投影下界保持不小于 $\zeta_\tau$。若方向未归一化，且沿用该方向，记 $D_t=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol d_t$。由伴随传播关系和定理2，
$$
\begin{aligned}
D_t&=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\Phi_{t,\tau}^{-1}\boldsymbol W^{-1}\boldsymbol\Phi_{t,\tau}^{-\mathsf T}\boldsymbol W\boldsymbol d_\tau,\\
\underline\Delta_t&=\frac{\underline\zeta_t(\boldsymbol d_t)^2}{D_t}
\geqslant\frac{\zeta_\tau^2}{D_t}.
\end{aligned}
$$
因此，静默期间偏差投影可沿伴随方向保持，而条件MSE改善下界还受方向加权范数 $D_t$ 影响；$D_t$ 增大时，该保证按其倒数减小。

**例1**　考虑标量系统（$n=1$），取 $A=C=W=1$、$R=1$、$Q=0.5$、$P_0=1$，连续两个时刻均发送，增益为0.5。第一个时刻 $H_{0,0}=0.5$。令已有方向约束为 $d_0=1$、$\zeta_0=0.25$，幅值先验为 $[-1,1]$，则式（9）给出 $b\in[0.5,1]$。第二个时刻 $F_1=0.5$、$H_{0,1}=0.75$、$d_1=2$，新增投影 $h_1=1$。同一情形下，HS下界为 $-0.75$，FI下界为 $+0.75$。取 $a_1=0.375$（$\lambda=0.1875$），满足 $|a_1|\leqslant1$，由式（3）可知条件MSE改善至少为 $0.140625$。

### 3.3　单步安全补偿律与复杂度分析

第3.1–3.2节建立了可传播的正投影下界；本节据此证明单步补偿安全。

式（3）把补偿带来的风险变化分成两项：沿估计偏差方向移动可降低误差，补偿幅值过大则会增加误差。下面选择补偿方向与已认证方向一致，并用投影下界与输出幅值上限共同确定步长。

**定理2**　若方向 $\boldsymbol d_t$ 对所有相容参数均满足 $\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol\delta_t^+\geqslant\underline\zeta_t(\boldsymbol d_t)>0$，取补偿量 $\boldsymbol a_t=\lambda\boldsymbol d_t$，其中
$$
\begin{aligned}
D_t&=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol d_t,\\
\lambda&=\min\left\{
\frac{\underline\zeta_t(\boldsymbol d_t)}{D_t},
\frac{a_{\max}}{\|\boldsymbol d_t\|_1}
\right\},\qquad a_{\max}>0.
\end{aligned}\tag{14}
$$
则 $\|\boldsymbol a_t\|_1\leqslant a_{\max}$，且在真参数属于相容集时，当前时刻条件均方误差严格下降。

**证明**　由式（3）和方向约束，
$$
\Delta_t(\boldsymbol a_t\mid\theta)\geqslant
2\lambda\underline\zeta_t(\boldsymbol d_t)-\lambda^2D_t.
$$
令 $\lambda^*=\underline\zeta_t(\boldsymbol d_t)/D_t$，并写成 $\lambda=\kappa\lambda^*$，其中 $0<\kappa\leqslant1$。则
$$
\begin{aligned}
\Delta_t(\boldsymbol a_t\mid\theta)
&\geqslant(2\kappa-\kappa^2)\frac{\underline\zeta_t(\boldsymbol d_t)^2}{D_t}\\
&\geqslant\kappa^2\frac{\underline\zeta_t(\boldsymbol d_t)^2}{D_t}
=\boldsymbol a_t^{\mathsf T}\boldsymbol W\boldsymbol a_t>0.
\end{aligned}
$$
第二个不等式来自 $2\kappa(1-\kappa)\geqslant0$。方向保形的 $\ell_1$ 限幅只会减小步长，因此 $\lambda$ 仍处于二次下界单调增加的区间 $[0,\lambda^*]$ 内。证毕。

算法1按“更新名义滤波—传播历史约束—在更新时刻检验新方向—计算安全补偿”的顺序执行。集合更新只在预设时刻进行，其余量按每个采样时刻递推。

**算法1　固定幅值区间补偿**
**Algorithm 1　Fixed-interval bias compensation**

**输入**　可信历史观测信息、偏置先验区间、显著性水平 $\varepsilon\in(0,1)$ 及输出幅值上限 $a_{\max}$。

1. 对 $t=0,1,\ldots$，按第1.1节及式（5）、（6）更新名义估计、协方差和各起点单位响应。
2. 传播已有方向：$\boldsymbol d_t^{\mathsf T}\boldsymbol W=\boldsymbol d_{t-1}^{\mathsf T}\boldsymbol W\boldsymbol F_t^{-1}$。若按正标量重标方向，则同步缩放投影约束。
3. 若 $t\in\mathcal T_q$，检验新方向。仅当相容参数集中所有低投影参数均被排除时，才收紧各起点区间并保留该方向。
4. 按式（10）计算各方向下界。对下界为正的方向，按式（14）生成限幅补偿，并用定理2的二次下界计算条件MSE改善下界；选择下界最大的FI补偿量，否则令 $\boldsymbol a_t=\boldsymbol 0$。
5. 比较FI与HS可行方案的条件MSE改善下界，采用下界较大方案对应的补偿量，并计算输出端估计 $\boldsymbol m_t^R=\boldsymbol m_t^M-\boldsymbol a_t$。

**输出**　输出端补偿估计 $\boldsymbol m_t^R$。

**在线计算复杂度**　非集合更新时刻主要涉及单位响应递推、方向传播和各起点区间端点的最小值，稠密矩阵实现每步计算量为 $O(|\mathcal K_t|n^2+n^3)$。周期更新时刻固定起点后，$N_{\mathrm{tx}}$ 次发送至多将先验幅值区间分为 $N_{\mathrm{tx}}+1$ 个开区间；由性质1在各段比较端点与唯一驻点，搜索规模随发送次数线性增长。

## 4　仿真实验与分析

### 4.1　算例1　双容液位过程

双容液位偏差模型的状态矩阵和输入矩阵为
$$
\begin{aligned}
\boldsymbol A&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\\
\boldsymbol B&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
\end{aligned}
$$

其余参数为 $\boldsymbol C=[1,0]$、$\boldsymbol Q=0.0025\boldsymbol I$、$R=0.02$、$Z=2$、$\boldsymbol P_0=0.25\boldsymbol I$、$\boldsymbol W=\boldsymbol I$。两组控制输入 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 每60步切换；状态为上下水箱液位相对工作点的偏差，单位为cm。

共进行116次独立蒙特卡洛仿真，每次608步。其中36次为正常工况，40次为正、负向大偏置，24次为正、负向中偏置，16次为微弱偏置。攻击从第50时刻开始，评估窗口为第50至561步；相容集在第127、255、383和511时刻更新，显著性水平 $\varepsilon=0.001$。双侧偏置先验为 $[-0.35,0.35]$ cm，参考幅值为 $\{\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}\}$。补偿幅值上限为 $a_{\max}=1$ cm，有效步阈值为 $\eta=6.25\times10^{-4}$ cm$^2$，已知参考微扰满足 $|r_t|<0.012$ cm。

对比方法为名义估计器NOM、点补偿PC-0/PC-95/PC-99.5、半空间法HS和区间法FI。PC方法按最大似然参数生成点补偿，并通过 $\mathrm{sat}_{a_{\max}}(\cdot)$ 限制补偿幅值；PC-95与PC-99.5的阈值由200条正常开发轨迹标定，分别为4.12和5.46。有效补偿步数是评估窗口内条件MSE改善下界不低于 $\eta$ 的时刻数。表1的“累计条件MSE恶化”统计累计条件改善量为负的轨迹数；实际累计改善量 $J$ 则按真实状态轨迹计算：
$$
J=\sum_{t\in\mathcal W}\left(\|\boldsymbol x_t-\boldsymbol m_t^M\|_{\boldsymbol W}^2-
\|\boldsymbol x_t-\boldsymbol m_t^R\|_{\boldsymbol W}^2\right),
$$
其中 $\mathcal W$ 为评估窗口。因此，条件MSE保证统计与样本实际误差改善是两项不同指标。

图2对齐展示一条正向大偏置代表轨迹。图2(a)为输出残余偏差，图2(b)为同一轨迹的条件MSE改善下界，竖虚线对应真实发送时刻。第511时刻更新方向约束后，下一次发送发生在第515时刻；HS下界在该次发送后归零，FI仍超过有效阈值并连续保持44步。正向样本的发送累积作用可从图2(b)直接辨认。负向大偏置代表轨迹在第386时刻发送后，FI连续有效15步，HS则在该次发送后归零。

图3汇总20次正向大偏置仿真。对每条轨迹先累计各时刻非负的条件MSE改善下界，再逐时刻对20条轨迹求平均。图中标出第255、383和511时刻的集合更新；第255时刻之前两法均未启动。多轮更新后的曲线显示，FI相对HS的累计保证随时间扩大，单轨迹上的持续优势也出现在批量平均中。

![](submission_evidence/final_figures/two_tank_dynamics.png){width="6.3in"}

**图2　代表轨迹的残余偏差与条件MSE改善下界**
**Fig. 2　Residual bias and conditional MSE-improvement bounds for a representative trajectory**

![](submission_evidence/final_figures/mean_cumulative_gain.png){width="6.3in"}

**图3　20次正向大偏置仿真的平均累计条件MSE改善下界**
**Fig. 3　Mean cumulative conditional MSE-improvement lower bounds over 20 positive large-bias runs**

**表1　双容液位过程各补偿方法的蒙特卡洛综合性能对比**
**Table 1　Monte Carlo performance comparison of compensation methods in the two-tank process**

| 补偿方法 | 离线正常标定 | 正常误补偿（36次） | 累计条件MSE恶化（64次） | 有效步数（正/负大偏置） | 累计实际改善 $J$（正/负大偏置）/ cm$^2$ |
|---|---:|---:|---:|---:|---:|
| PC-0 | 否 | 36/36 | 5/64 | 不适用 | 5.269 / 8.287 |
| PC-95 | 是（200次） | 3/36 | 5/64 | 不适用 | 4.863 / 7.234 |
| PC-99.5 | 是（200次） | 0/36 | 4/64 | 不适用 | 5.296 / 7.120 |
| HS | 否 | 0/36 | 0/64 | 9.2 / 7.3 | 0.055 / 0.147 |
| **FI（本文方法）** | **否** | **0/36** | **0/64** | **34.9 / 28.4** | **0.380 / 0.509** |

注：64条攻击轨迹由大偏置40条和中偏置24条组成。FI相对HS的配对实际累计改善增量95%区间，正、负大偏置分别为0.326 [0.179, 0.473] cm$^2$和0.362 [0.211, 0.513] cm$^2$。

FI在36条正常轨迹上没有误补偿，64条攻击轨迹均未出现累计条件MSE恶化，且无需正常样本离线标定。大偏置下，FI的平均有效步数约为HS的3.8倍和3.9倍。点补偿方法的累计实际改善均值较大，但攻击样本中出现过累计条件改善为负的轨迹；PC-95和PC-99.5还依赖离线阈值标定。另有16条微弱偏置轨迹中两种方向方法均未启动，正向中偏置的平均有效步数由HS的5.5步增至FI的11.9步，负向中偏置在本组中未达到有效阈值。双精度实现的单次608步仿真平均耗时为29.75 ms，每次集合更新约1.08 ms。

### 4.2　算例2　弱不稳定二维系统

第二个算例用于检验当系统存在弱不稳定模态时，保留幅值相关性是否仍能延长有效补偿。系统为无量纲自治模型，状态矩阵为
$$
\boldsymbol A=\begin{bmatrix}1.02&0.10\\0&0.97\end{bmatrix},
$$
谱半径为 $\rho(\boldsymbol A)=1.02$。其余参数为 $\boldsymbol C=[1,0]$、$\boldsymbol Q=0.05\boldsymbol I$、$R=0.20$、$Z=2$、$\boldsymbol P_0=0.8\boldsymbol I$。偏置先验为 $[0,0.25]$，参考幅值网格为 $\{0.05,0.10,0.25\}$。

共进行130次独立仿真，每次608步。大偏置组有66次，其中56次攻击从 $k=50$ 开始，10次从 $k=96$ 开始；另外16次为幅值0.10的微弱偏置，早、晚起点各8次；48次为正常工况。攻击组评估窗口为 $[k,k+511]$，正常组为 $[50,561]$。相容集更新时刻、$\varepsilon$、$a_{\max}$及$\eta$沿用算例1，参考偏移满足 $r_0=0$、$|r_t|<0.012$。

表2只列出大偏置组。有效补偿次数表示至少有一个评估时刻达到有效阈值的仿真条数；平均有效步数是每条轨迹有效时刻数的组内平均；末期有效占比表示评估窗口最后时刻仍达到阈值的轨迹比例。配对改善差按同一轨迹的累计实际误差改善量计算。

**表2　弱不稳定二维系统下FI与HS的蒙特卡洛配对比较**
**Table 2　Paired Monte Carlo comparison of FI and HS in the weakly unstable system**

| 工况 | 仿真次数 | 有效补偿次数（HS/FI） | 平均有效步数（HS/FI） | FI−HS配对改善差[95%区间] | 末期有效占比（FI） |
|---|---:|---:|---:|---:|---:|
| 早期大偏置（$k=50$） | 56 | 43/43 | 3.9 / **97.1** | **1.351** [0.975, 1.726] | **33/56** |
| 晚期大偏置（$k=96$） | 10 | 7/7 | 2.7 / **89.2** | **1.078** [0.480, 1.675] | **4/10** |

注：状态及累计误差为无量纲量。另有16次微弱偏置和48次正常工况仿真，HS与FI均未触发补偿。两类大偏置共66次仿真中，HS与FI均未出现累计条件MSE恶化（0/66）。

即使利用单侧先验，HS仍会在每次发送时重新取最不利幅值。对同向发送 $h_i>0$，HS从 $[0,0.25]$ 得到的最坏增量为零，无法抵消静默期方向范数增大造成的改善下界衰减。FI则将当前方向约束反演为 $L_{k,\tau}>0$ 的幅值区间下端，每次同向发送可增加至少 $L_{k,\tau}h_i$ 的投影下界。与此机制一致，早、晚期大偏置的平均有效步数分别由HS的3.9和2.7步提高至FI的97.1和89.2步；早期组有33/56条轨迹在评估窗口结束时仍有效。配对改善差的95%置信区间均为正，说明该差异也反映在逐轨迹实际误差改善中。

### 4.3　偏置缓慢衰减下的适应性讨论

从双容正向大偏置工况中选取前12次独立蒙特卡洛仿真，考察偏置在评估窗口内线性衰减至初值50%的情形。图4(a)显示，偏置衰减比例增大时静态FI的平均有效补偿步数下降；最大衰减下虽有单步条件MSE改善低于标称下界，累计条件改善仍非负。

![](submission_evidence/final_figures/decay_2panel.png){width="6.3in"}

**图4　偏置衰减下有效补偿步数与下界越界次数**
**Fig. 4　Effective compensation steps and lower-bound exceedances under bias decay**
注：(b)静态FI与FI-d各核验1202个非零补偿步，越界分别为28/1202（2.3%）和0/1202。

令 $\kappa_b$ 为单步偏置漂移幅值上界。50%衰减时取 $\kappa_b=0.175/511\approx3.42\times10^{-4}$ cm/步，并在下游投影下界中扣除漂移余量 $\kappa_b\sum_{s=\tau+1}^t(s-\tau)|h_s|$。12条轨迹的评估窗口内，静态FI与FI-d各自对1202个非零补偿步进行下界核验；静态FI有28次低于标称下界（28/1202，2.3%），FI-d为0/1202，见图4(b)。平均有效补偿步数由18.1步变为16.5步。该余量只处理集合更新后的漂移，尚未纳入更新前历史漂移对上游相容集覆盖的影响，因此这一试验说明的是下游松弛的经验效果，不构成时变偏置下的同时覆盖证明。

## 5　结束语

本文针对随机事件触发远程估计中的触发后恒定偏置，提出输出端固定幅值区间补偿方法。该方法将可信历史所得方向约束反演为逐起点幅值区间，保留恒定偏置跨发送时刻的相关性，并据正投影下界构造单步条件MSE非恶化补偿。

双容与弱不稳定系统仿真中，大偏置下FI有效补偿步数约为HS的4倍和20倍以上，正常工况无误补偿，攻击轨迹未见累计条件恶化；608步计算平均耗时29.75 ms。50%衰减试验中，FI-d将下游下界越界由28/1202降至0/1202。后续将研究时变偏置的上游覆盖，以及触发前攻击与闭环反馈耦合。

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

**Abstract:**　An output-end compensation method based on fixed bias-magnitude intervals is proposed for single-sensor remote state estimation with stochastic event-triggered transmission and post-trigger constant-bias attacks of unknown onset and magnitude. The event-triggered measurement and silence distributions are first combined to derive a linear relation between the conditional estimation error and the unknown bias. A causal predictive likelihood ratio then defines a compatible parameter set with a finite-horizon simultaneous coverage guarantee at all prescribed update times. The log-likelihood is strictly concave on each interval separated by its trigger singularities, which permits the exclusion of low-projection parameter values and yields a linear error-direction constraint. Inverting this constraint gives an onset-specific interval for the constant bias. Because the same bias magnitude is retained across successive transmissions, the resulting fixed-interval propagation avoids the incompatible sign changes that can make half-space propagation lose its positive lower bound. An output-limited compensation law is derived from this bound and guarantees non-increasing conditional mean-square error whenever the true parameter belongs to the compatible set. In Monte Carlo studies of a two-tank process and a weakly unstable two-dimensional system, the method requires no threshold calibration from attack-free samples. For large biases, its mean effective duration increases from 9.2 to 34.9 steps and from 7.3 to 28.4 steps in the two-tank case. In the weakly unstable case, the corresponding increase is from 3.9 to 97.1 steps for early-onset attacks and from 2.7 to 89.2 steps for later-onset attacks. No cumulative conditional-risk degradation was observed in the 64 large- and medium-bias runs, and the method produced no false compensation in 36 nominal runs. A double-precision implementation requires an average of 29.75 ms for a 608-step run. In a separate 12-trajectory study with a 50% linearly decaying bias, downstream drift relaxation reduced lower-bound exceedances from 28/1,202 to zero; this result concerns the tested downstream interval and does not establish simultaneous coverage for time-varying bias.

**Key words:**　stochastic event triggering; remote state estimation; constant bias; magnitude interval; conditional mean-square error
