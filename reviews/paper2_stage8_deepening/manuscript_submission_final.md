# 随机事件触发远程估计的区间偏置补偿

**摘要：**　针对单传感器随机事件触发远程状态估计中，已发送量测在触发后遭受发生时刻与幅值未知恒定偏置攻击的问题，提出一种不改变原有滤波与触发结构的输出端安全区间偏置补偿方法（SIBC）。首先，结合接收量测与未受篡改的发送及静默信息，将标称卡尔曼滤波偏差分解为未知偏置幅值与可在线递推单位偏置响应的乘积，实现未知幅值与已知误差动态的线性解耦。其次，在预设更新时刻利用多模型似然比排除与历史观测矛盾的候选攻击，确定对所有可行偏置候选均一致有效的补偿方向，并在连续幅值上收紧各候选发生时刻的可行偏置区间。随后，在相邻两次成功更新之间沿用该补偿方向，逐时刻依据区间边界评估当前估计偏差沿该方向的保守下界，进而确定满足 $\ell_1$ 幅值限制的输出补偿量。理论分析表明，在给定系统模型与连续幅值判别正确的条件下，对任一固定真实攻击参数，所提方法以不低于给定概率保证有限时域内补偿后的条件均方误差（MSE）不高于标称估计，且每次非零补偿均严格降低当前条件均方误差。双容液位系统仿真结果表明，相较于离线阈值整定点补偿和增广偏置滤波，SIBC 无需使用无攻击数据离线整定检测阈值，所观察的无攻击仿真中未发生误补偿，受攻击仿真中未出现条件均方误差增大；平均精度收益与响应延迟体现了风险抑制的代价，实测计算耗时低于采样周期。

**关键词：**　随机事件触发；远程状态估计；恒定偏置；区间补偿；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

## 0　引言

远程状态估计通过通信网络汇集传感器量测，重构被控对象的内部状态，为流程工业状态监测、故障诊断与网络化控制提供依据。在无线监测系统中，信道带宽和传感器功耗均受到限制，每个采样时刻上传全部量测会占用较多通信资源。事件触发机制根据量测相对预测中心的偏离程度选择发送时刻。采用确定性阈值时，一次静默意味着量测落入阈值限定的区域，状态后验一般不再保持高斯形式。Han 等[1]采用高斯型随机触发机制，使静默时的滤波更新等价于以共享预测中心为虚拟量测的高斯更新，在减少量测传输的同时保留了卡尔曼型递推结构。吴寒等[2]利用新息统计特性设计反馈量化编码，从单次传输的数据量入手协调估计精度与通信负载。相关工作还研究了多传感器顺序随机触发[3]、量化新息下的非线性估计[4]以及利用后验信息的随机发送调度[5]。

在本地采样与网关转发分离的链路中，传感器先依据原始量测完成事件触发判断。收发两端可通过受保护的通信接口核对发送标志、共享预测中心和数据包时序，但触发后进入传输或转换环节的量测仍可能叠加恒定偏置。此时，一次静默仍说明原始量测较有可能接近共享预测中心。发送时，受污染的量测却会进入标称卡尔曼滤波器，经滤波增益改变当前估计；这一偏差还可通过预测递推影响后续的共享中心。攻击发生时刻和幅值均未知时，接收端需要联合利用接收量测与可靠的静默信息，判断已有偏差的方向及大小。

围绕网络化状态估计中的数据篡改问题，已有研究从攻击影响与异常检测两方面展开。王彩云和李芳菲[6]研究了 KL 散度检测约束下的线性欺诈攻击，陈佳玲和杨文[7]结合水印与残差检测识别参数不确定电力系统中的攻击。针对随机事件触发下的观测结构，Shang 等[8]、Guo 等[9]与 Song 等[10]分析了攻击对远程估计误差的影响。Deng 等[11]和 Xu 等[12]进一步考虑调度器受到攻击时的非高斯成分和虚假数据注入问题。Zhang 等[13]研究了随机隐蔽攻击下的短期估计性能与长期收敛性，Shang 等[14]则利用单维加密增强估计系统的防护。这些结果有助于判断估计是否已受攻击。在偏置已经进入滤波递推时，接收端即使获得异常报警，仍需确定应当怎样修正已有的状态估计。

在偏置辨识与补偿方面，Friedland[15]通过两级递归滤波分离状态动态与恒定偏置响应。面向网络化数据篡改，Li 等[16–19]分别研究了二值量化新息下的状态估计、量化观测融合、传输调度及马尔可夫篡改攻击下的远程估计。Liu 等[20]针对二值切换传感器提出了辨识与补偿相结合的方法。分布式偏置抑制[21]、利用时空信息源的完整性分析[22]、间歇数据认证[23]和受约束状态估计[24]从不同角度利用了系统冗余与先验信息。分布式集合估计可给出融合误差落入指定区域的概率保证[25]，残差交换则可为各节点提供其他节点的估计信息[26]。对于只有一个量测通道的随机事件触发系统，接收端无法直接借助其他传感器区分偏置与状态变化，补偿还需考虑辨识尚不充分时的输出风险。

单传感器补偿面临两个相互关联的问题。其一，稀疏上传的量测与静默记录可能同时支持多个攻击发生时刻和偏置幅值，而这些候选对应的当前估计偏差可以有不同的大小甚至相反的方向。若按最大对数似然比对应的单个候选修正输出，对其他可行偏置候选就可能产生过补偿或反向补偿。增广偏置滤波给出的状态估计也需要评价其相对于标称估计的条件均方误差。即使点补偿的检测阈值经过无攻击数据离线整定，无攻击时的误报率仍不能直接给出受攻击时各次补偿的误差保证。其二，在相邻两次区间更新之间，即使没有新量测到达，已有偏差仍随状态转移和静默时的滤波增益而变化。因此，接收端既要判断是否存在一个对所有可行偏置候选均有益的补偿方向，又要根据最新的滤波状态，逐时刻确定该方向上可用的补偿幅值。

借鉴多时刻联合概率界构造方法[27]，本文针对触发后注入的恒定偏置，提出安全区间偏置补偿方法（safe interval bias compensation，SIBC）。补偿仅作用于接收端输出，标称滤波器继续为触发器提供共享预测中心。本文的主要工作包括三个方面。1）建立触发后恒定偏置下的条件高斯滤波与单位偏置响应模型。在同一观测历史和相同发送或静默状态下，假设攻击模型与标称滤波器具有相同的后验协方差递推。两者均值之差可写为未知偏置幅值与可在线正向递推的单位偏置响应之积。 2）在预设更新时刻利用多模型似然比判别候选攻击与历史观测的一致性，并统一控制多次更新中误排除真实攻击的概率。网格用于提出补偿方向，连续幅值判别用于排除该方向上偏差投影不足的候选参数。由通过判别的方向约束，分别收紧各候选发生时刻的可行偏置区间，避免网格离散化导致的参数遗漏，无需用无攻击数据离线整定检测阈值。 3）设计无需对状态转移矩阵求逆的限幅输出补偿律。相邻两次成功更新之间沿用最近确定的有效方向，由区间边界逐时刻计算当前估计偏差在该方向上的保守下界，据此确定满足 $\ell_1$ 限制的输出补偿量，并给出有限时域内条件均方误差不高于标称估计的概率保证。

第 1 节建立系统模型与补偿目标。第 2 节推导单位偏置响应及限幅输出补偿律，第 3 节给出一致性判别、区间更新、性能保证与在线算法。第 4 节通过双容液位系统仿真比较估计精度、误补偿、条件均方误差增大次数、响应延迟与在线计算耗时。第 5 节总结全文并讨论后续研究方向。

## 1　系统与补偿目标

### 1.1　系统模型与随机事件触发

记 $\|\cdot\|_2$ 和 $\|\cdot\|_1$ 分别为欧氏范数和 1 范数，$\mathbf{1}_{\{\cdot\}}$ 为指示函数。

考虑线性离散系统
$$
\begin{aligned}
\boldsymbol{x}_{t+1}&=\boldsymbol{A}\boldsymbol{x}_t+\boldsymbol{B}\boldsymbol{u}_t+\boldsymbol{w}_t,\\
y_t&=\boldsymbol{C}\boldsymbol{x}_t+v_t.
\end{aligned} \tag{1}
$$
其中状态 $\boldsymbol{x}_t\in\mathbb{R}^n$，已知控制输入 $\boldsymbol{u}_t\in\mathbb{R}^p$，标量量测 $y_t\in\mathbb{R}$，$\boldsymbol{A}$、$\boldsymbol{B}$、$\boldsymbol{C}$ 为相应维数的已知实矩阵，$(\boldsymbol{A},\boldsymbol{C})$ 可观。

**假设1**　初态 $\boldsymbol{x}_0\sim\mathcal N(\boldsymbol{m}_0,\boldsymbol{P}_0)$。过程噪声 $\boldsymbol{w}_t\sim\mathcal N(0,\boldsymbol{Q})$ 与量测噪声 $v_t\sim\mathcal N(0,R)$ 为相互独立的零均值高斯白噪声序列，且均独立于初态及触发随机数。设 $\boldsymbol{P}_0\succ\boldsymbol{0}$、$\boldsymbol{Q}\succeq\boldsymbol{0}$、$R>0$。

传感端在事件触发判断前获得共享预测中心 $c_t=\boldsymbol{C}\boldsymbol{m}_t^-+r_t$，其中 $\boldsymbol{m}_t^-$ 为标称状态预测。$r_t=0$ 对应常规预测中心；收发两端同步已知的微小参考偏移 $r_t$ 可表示参考设定点的微调。当偏置已对量测预测产生非零影响时，该偏移可使相反符号的偏置给出不同的静默概率，从而为辨别偏置方向提供信息。给定原始量测与共享中心，发送概率为
$$
g(y_t-c_t)=1-\exp[-Z(y_t-c_t)^2/2],\quad Z>0. \tag{2}
$$
触发随机数独立于状态、过程噪声和量测噪声。

### 1.2　接收记录与标称滤波

**假设2**　发送标志 $\gamma_t$ 由未受污染的量测依据式（2）产生。发送标志与共享预测中心未受篡改，时钟同步，数据包时序可核对，已发送量测可靠到达，接收端可以区分真实静默与丢包。共享预测中心由标称卡尔曼滤波器递推产生，可能受到此前污染量测的间接影响；“未受篡改”指收发两端同步记录并使用同一数值。

攻击自未知时刻 $k$ 开始，仅在触发发送时叠加恒定偏置 $b\in[-b_{\max},b_{\max}]$。令 $\beta_{k,t}=b\mathbf{1}_{\{t\ge k\}}$，则 $\gamma_t=1$ 时的接收量测为 $z_t=y_t+\beta_{k,t}$。接收端使用可靠的事件记录及上传量测，其历史记为 $\mathcal H_t=\{(c_s,\gamma_s,\gamma_sz_s):0\le s\le t\}$，静默时第三项记为零。

接收端输出 $\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$。图1中两支路读取同一记录，补偿量仅作用于估计输出，下一时刻的共享预测中心仍由标称预测产生。

![](submission_evidence/sibc_review/figures/system.png){width="6.1in"}

**图1　随机事件触发远程估计与区间偏置补偿结构**
**Fig. 1　Architecture of stochastic event-triggered remote estimation with interval bias compensation**
注：发送标志 $\gamma_t$ 由未受污染的量测生成，恒定偏置在事件触发后注入。发送标志、共享预测中心与数据包时序未受篡改。共享预测中心由标称估计支路产生。

标称估计器（NOM）从 $(\boldsymbol{m}_0^-,\boldsymbol{P}_0^-)=(\boldsymbol{m}_0,\boldsymbol{P}_0)$ 出发，发送与静默的等效方差分别为 $R_1=R$、$R_0=R+1/Z$。记 $\bar z_t$ 为当前的等效量测，状态与协方差的预测为
$$
\begin{aligned}
\boldsymbol{m}_t^-&=\boldsymbol{A}\boldsymbol{m}_{t-1}^M+\boldsymbol{B}\boldsymbol{u}_{t-1}\quad(t\geqslant1),\\
\boldsymbol{P}_t^-&=\boldsymbol{A}\boldsymbol{P}_{t-1}^+\boldsymbol{A}^{\mathsf T}+\boldsymbol{Q}\quad(t\geqslant1).
\end{aligned}
$$
读入本时刻的发送标志后，以相应的等效量测更新预测：
$$
\begin{aligned}
\boldsymbol{K}_{\gamma_t,t}&=\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}(\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R_{\gamma_t})^{-1},\\
\bar z_t&=\begin{cases}z_t,&\gamma_t=1,\\c_t,&\gamma_t=0.\end{cases}\\
\boldsymbol{m}_t^M&=\boldsymbol{m}_t^-+\boldsymbol{K}_{\gamma_t,t}(\bar z_t-\boldsymbol{C}\boldsymbol{m}_t^-),\\
\boldsymbol{P}_t^+&=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{P}_t^-.
\end{aligned}
$$

### 1.3　条件均方误差与补偿目标

对固定的真实攻击参数 $\theta=(k,b)$，记 $\boldsymbol{\mu}_t^\theta=E_\theta[\boldsymbol{x}_t\mid\mathcal H_t]$，$\boldsymbol{\delta}_t=\boldsymbol{m}_t^M-\boldsymbol{\mu}_t^\theta$。真实参数对应的条件均值仅用于推导和离线评价。令 $R_t(\boldsymbol{m})=E_\theta[\|\boldsymbol{m}-\boldsymbol{x}_t\|_2^2\mid\mathcal H_t]$。后验残差的条件均值为零，平方项展开后有
$$
\begin{aligned}
R_t(\boldsymbol{m}_t^R)&=\operatorname{tr}(\boldsymbol{P}_t^+)+\|\boldsymbol{\delta}_t-\boldsymbol{a}_t\|_2^2,\\
R_t(\boldsymbol{m}_t^M)&=\operatorname{tr}(\boldsymbol{P}_t^+)+\|\boldsymbol{\delta}_t\|_2^2 .
\end{aligned}
$$
相减并消去公共协方差项，得
$$
\begin{aligned}
\Delta_t&=R_t(\boldsymbol{m}_t^M)-R_t(\boldsymbol{m}_t^R)\\
&=2\boldsymbol{\delta}_t^{\mathsf T}\boldsymbol{a}_t-\|\boldsymbol{a}_t\|_2^2 .\end{aligned}\tag{3}
$$

固定非零补偿方向 $\boldsymbol{d}$ 并令 $\boldsymbol{a}_t=\lambda_t \boldsymbol{d}$ 后，式（3）仅取决于方向上偏差的投影 $\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t$ 与补偿幅值 $\lambda_t$。因此，只需对所有可行偏置候选建立共同的偏差投影下界，即可决定沿该方向可用的补偿幅值。单次仿真的实际平方误差还包含随机后验残差。若状态各分量量纲不同，可通过线性归一化统一处理。

## 2　偏置响应与输出补偿律

本节先假设已获得各候选发生时刻的可行偏置区间，推导未知偏置到滤波偏差的线性响应与限幅输出补偿律。第 3 节再说明如何由历史接收记录在线更新方向与区间。

### 2.1　单位偏置响应

为在幅值未知时计算补偿量，先考察单位偏置如何随滤波递推传递至当前估计。

**引理1（单位偏置响应）**　在同一观测历史和相同的发送或静默状态下，假设攻击模型与标称卡尔曼滤波器具有相同的后验协方差递推 $\boldsymbol{P}_t^+$，候选条件后验保持高斯分布。令 $\boldsymbol{F}_t=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{A}$，从 $\boldsymbol{H}_{k,-1}=0$ 正向递推
$$
\boldsymbol{H}_{k,t}=\boldsymbol{F}_t\boldsymbol{H}_{k,t-1}+\gamma_t\boldsymbol{K}_{1,t}\mathbf{1}_{\{t\ge k\}} .\tag{4}
$$
则固定参数下的标称估计偏差为 $\boldsymbol{\delta}_t=b\boldsymbol{H}_{k,t}$。

证明　在触发发送情形下，给定参数和接收量测即可还原原始量测 $z_t-\beta_{k,t}$。触发概率在给定该值后为常数，可以采用通常的高斯量测更新。在未触发静默情形下，对未发送量测积分，等价于以 $c_t$ 为虚拟量测、以 $R+1/Z$ 为等效方差的高斯更新。因此，对同一记录，候选与标称滤波具有相同的协方差递推和增益。两者预测均值作差，共同的控制输入抵消；发送时所用量测相差 $\beta_{k,t}$，静默时使用同一中心。于是 $\boldsymbol{\delta}_t=\boldsymbol{F}_t\boldsymbol{\delta}_{t-1}+\gamma_t\boldsymbol{K}_{1,t}\beta_{k,t}$。由零初始差与式（4）归纳即得结论。

正向递推将未知幅值 $b$ 从误差动态中分离出来，无需为每个幅值并行运行卡尔曼滤波器，也不要求 $\boldsymbol{F}_t$ 或 $\boldsymbol{A}$ 可逆。对应同一首次受偏置污染的发送时刻的候选发生时刻具有相同的响应与似然，可合并计算。

### 2.2　基于区间边界的偏差投影下界

令 $\boldsymbol{d}\ne0$ 为最近一次通过一致性判别的有效补偿方向。各保留的候选发生时刻 $k\in\mathcal K$ 对应可行偏置区间 $[L_k,U_k]$。由引理1，偏差位于以 $L_k\boldsymbol{H}_{k,t}$、$U_k\boldsymbol{H}_{k,t}$ 为端点的线段上。令 $q_{k,t}=\boldsymbol{d}^{\mathsf T}\boldsymbol{H}_{k,t}$，则共同的偏差投影下界为
$$
s_t=\min_{k\in\mathcal K}\min\{L_kq_{k,t},U_kq_{k,t}\} .\tag{5}
$$

两端点中较小的投影处理幅值的不确定性，再对 $k$ 取最小值，使同一修正适用于全部可行偏置候选。在相邻两次成功更新之间，方向 $\boldsymbol{d}$ 保持不变。即使没有新量测上传，静默期间仍有 $\boldsymbol{H}_{k,t}=\boldsymbol{F}_t\boldsymbol{H}_{k,t-1}$，端点位置随系统动态变化，故 $s_t$ 须逐时刻重算。

### 2.3　限幅输出补偿量

取 $\boldsymbol{a}_t=\lambda_t \boldsymbol{d}$。若真实参数仍被保留且 $s_t>0$，方向上的最坏条件均方误差改善下界为 $2\lambda_t s_t-\lambda_t^2\|\boldsymbol{d}\|_2^2$。在 $\|\boldsymbol{a}_t\|_1\le a_{\max}$ 的限制下，补偿律为
$$
\lambda_t=\min\!\left\{\frac{s_t}{\|\boldsymbol{d}\|_2^2},\frac{a_{\max}}{\|\boldsymbol{d}\|_1}\right\},\qquad \boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\lambda_t \boldsymbol{d} .\tag{6}
$$

该下界是关于 $\lambda_t$ 的开口向下抛物线，在 $\lambda_t^*=s_t/\|\boldsymbol{d}\|_2^2$ 处达到峰值。等比例 $\ell_1$ 限幅使 $\lambda_t$ 留在单调递增区间 $(0,\lambda_t^*]$，保持补偿方向，并保证当前条件均方误差严格下降。没有有效方向、候选区间为空或投影下界非正时，取 $\boldsymbol{a}_t=0$。

## 3　一致性判别、区间更新与性能保证

### 3.1　联合似然比与多时刻概率保证

为判断候选攻击能否解释历史记录，需要同时计算未触发静默的概率和接收特定量测的概率密度。对 $\theta=(k,b)$，记候选预测均值为 $\boldsymbol{\mu}_t^{\theta,-}$。给定过去的接收记录及本时刻已知的 $r_t$，令
$$
\begin{aligned}
v_{\theta,t}&=c_t-\boldsymbol{C}\boldsymbol{\mu}_t^{\theta,-},\\
e_{\theta,t}&=z_t-\beta_{k,t}-c_t,\quad S_t=\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R .
\end{aligned}
$$

以 $\varphi_S$ 表示方差为 $S$ 的零均值高斯密度。发送标志与接收量测的混合条件分布为
$$
\begin{aligned}
p_{\theta,t}(0)&=\frac{\exp[-v_{\theta,t}^2/(2(S_t+1/Z))]}{\sqrt{1+ZS_t}},\\
p_{\theta,t}(1,z_t)&=\varphi_{S_t}(e_{\theta,t}+v_{\theta,t})g(e_{\theta,t}).
\end{aligned}\tag{7}
$$

这里 $p_{\theta,t}(1,z)$ 是发生发送且收到量测 $z$ 的联合密度。静默概率与该密度在量测域上的积分之和为 1。令 $p_\theta^{(\tau)}$ 为截至 $\tau$ 的记录似然，$p_0^{(\tau)}$ 为无攻击似然。附录 A 构造归一化多模型参考分布 $q^{(\tau)}=p_0^{(\tau)}E_\tau$。在预设更新时刻保留满足 $p_\theta^{(\tau)}\ge\varepsilon q^{(\tau)}$ 的候选，等价于对数似然比 $\ln(p_\theta^{(\tau)}/p_0^{(\tau)})\ge h_\tau$，其中 $h_\tau=\ln(\varepsilon E_\tau)$。

**引理2（多时刻真实攻击保留概率）**　对任一固定真实参数，在任意有限时域内所有预设更新时刻均保留该参数的概率至少为 $1-\varepsilon$。

证明　记 $D_\tau$ 为首次误排除发生在 $\tau$ 的事件。其上有 $p_\theta^{(\tau)}<\varepsilon q^{(\tau)}$。在 $D_\tau$ 上积分得 $P_\theta(D_\tau)\le\varepsilon Q_{\mathrm{ref}}(D_\tau)$。各时刻的参考分布来自同一归一化递推，首次排除事件两两互斥，对各 $\tau$ 求和即得 $\sum_\tau P_\theta(D_\tau)\le\varepsilon$。

这一多时刻联合概率界[27]控制反复更新过程中至少一次误排除真实攻击的总概率，各次更新共用同一个 $\varepsilon$。

### 3.2　连续幅值判别与可行偏置区间更新

记 $\ell_{k,\tau}(b)=\ln(p_{k,b}^{(\tau)}/p_0^{(\tau)})$。首先，在发生时刻与幅值的离散网格上取最大对数似然比候选，将其非零估计偏差归一化，构造候选补偿方向 $\tilde{\boldsymbol{d}}$。对给定 $\zeta>0$，须在连续幅值区间上考察沿该方向偏差投影不足的候选参数
$$
\mathcal B_\tau(\tilde{\boldsymbol{d}},\zeta)
=\{(k,b):b\tilde{\boldsymbol{d}}^{\mathsf T}\boldsymbol{H}_{k,\tau}\le\zeta\}.
$$
连续判别覆盖了相邻网格点之间可能引起过补偿的幅值。无攻击以及攻击发生后尚无发送的候选具有零响应，亦计入判别。

其次，对固定 $k$，在攻击发生后的每个发送时刻 $s$，$b=z_s-c_s$ 意味着候选原始量测等于共享中心，发送概率 $g(0)=0$，与观测到的发送矛盾。此处对数似然比为 $-\infty$。这些奇异点将幅值轴分成严格凹的光滑段（附录 A.2）。各段最大值可由端点或唯一内驻点确定，判别只需其保守上界。若各段在 $\mathcal B_\tau$ 内的上界均严格低于 $h_\tau$，并且存在对数似然比高于 $h_\tau$ 的可行候选，则接受该方向与下界。

最后，沿接受的方向分别收紧各候选发生时刻的幅值区间：
$$
I_{k,\tau}=I_{k,\tau^-}\cap
\{b:b\tilde{\boldsymbol{d}}^{\mathsf T}\boldsymbol{H}_{k,\tau}\ge\zeta\} .\tag{8}
$$
剔除空区间后，将剩余发生时刻记入 $\mathcal K$。这些闭区间保存历次通过的线性约束，构成累计可行偏置候选的保守外包。

### 3.3　有限时域安全保证与在线算法

下述结论将真实攻击的同时保留概率转化为逐时刻输出补偿的条件风险保证。

**定理1（有限时域条件均方误差安全保证）**　在给定模型且连续幅值判别正确的条件下，对任意固定真实攻击参数 $\theta$ 与有限时域 $[0,T]$，
$$
\begin{gathered}
\Pr_\theta\!\left\{R_t(\boldsymbol{m}_t^R)\le R_t(\boldsymbol{m}_t^M),\ t=0,\ldots,T\right\}
\\
\ge 1-\varepsilon .
\end{gathered}
$$
在共同保留事件下，每次非零补偿均严格降低当前条件均方误差。

证明　由引理2，真实参数以至少 $1-\varepsilon$ 的概率在各预设时刻同时保留。因此真幅值满足各轮通过的线性约束，式（8）始终保留真实参数。由引理1和式（5），$\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t\ge s_t$。在非零补偿时，式（6）给出 $\lambda_t\|\boldsymbol{d}\|_2^2\le s_t$，故
$$
\Delta_t\ge2\lambda_t s_t-\lambda_t^2\|\boldsymbol{d}\|_2^2
\ge\lambda_t^2\|\boldsymbol{d}\|_2^2>0 .
$$
零补偿时两输出相同。无攻击时，$b=0$ 排除了共同保留时取得正投影保证的可能，故整个监测时域内出现误补偿的概率至多为 $\varepsilon$。此结论针对给定接收记录后的条件均方误差，单次仿真的瞬时实际平方误差仍会随噪声波动。

**算法1　固定方向安全区间偏置补偿估计器（SIBC）**

| 项目 | 接收端运算（对 $t=0,\ldots,T$ 顺序执行步骤 1–4） |
| --- | --- |
| 输入 | 系统参数 $(\boldsymbol{A},\boldsymbol{B},\boldsymbol{C},\boldsymbol{Q},R)$，触发参数 $Z$，先验 $[-b_{\max},b_{\max}]$，更新时刻集 $\mathcal T_q$，误排除概率上限 $\varepsilon$，投影下界档位与限幅 $a_{\max}$ |
| 初始化 | $(\boldsymbol{m}_0^-,\boldsymbol{P}_0^-)=(\boldsymbol{m}_0,\boldsymbol{P}_0)$，$E_{-1}=1$，$\boldsymbol{H}_{k,-1}=\boldsymbol{0}$，$I_k=[-b_{\max},b_{\max}]$，$\boldsymbol{d}=\boldsymbol{0}$，$\mathcal K=\varnothing$ |
| 1 | **滤波与响应。** 读取 $(c_t,\gamma_t,\gamma_t z_t)$，更新标称估计与增益，按式（4）递推 $\boldsymbol{H}_{k,t}$，更新 $\ell_{k,t}(b)$ 与 $E_t$ |
| 2 | **方向与区间。** 当 $t\in\mathcal T_q$ 时，以网格最优候选构造 $\tilde{\boldsymbol{d}}$。令 $h_t=\ln(\varepsilon E_t)$，若有可行候选超过该门限，且 $\sup_{\mathcal B_t(\tilde{\boldsymbol{d}},\zeta)}\ell_{k,t}(b)<h_t$，则令 $\boldsymbol{d}=\tilde{\boldsymbol{d}}$，按式（8）收紧 $I_k$ 并更新非空区间对应的 $\mathcal K$ |
| 3 | **端点与限幅。** 若 $\boldsymbol{d}\ne\boldsymbol{0}$ 且 $\mathcal K\ne\varnothing$，由式（5）求 $s_t$。当 $s_t>0$ 时按式（6）取 $\boldsymbol{a}_t=\lambda_t\boldsymbol{d}$；其余情况取 $\boldsymbol{a}_t=\boldsymbol{0}$ |
| 4 | **输出。** 给出 $\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$，由标称估计器生成下一时刻共享预测中心 $c_{t+1}$ |

注：多档下界按升序检验。若某档未通过或跳过连续搜索，本时刻输出标称估计，已通过档位的区间与方向保存至后续采样时刻。

## 4　双容液位系统仿真与结果分析

### 4.1　系统模型、对比方法与评价指标

采用反映双容液位耦合关系的离散线性模型进行数值验证。两个状态分别表示相对于工作点的液位偏差，单位为 cm。传感器仅量测第一维液位，第二维通过动态耦合参与估计。采样周期 $T_s=1$ s，参数取
$$
\begin{aligned}
\boldsymbol{A}&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},&
\boldsymbol{B}&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix},\\
\boldsymbol{C}&=[1,0],&\boldsymbol{Q}&=0.0025I .
\end{aligned}
$$

系统渐近稳定且可观。取 $R=0.02$、$Z=2$、$\boldsymbol{m}_0=0$ 和 $\boldsymbol{P}_0=0.25I$。已知输入每 60 步在 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 之间切换。初始参考偏移为零，随后各时刻采用半宽约为 0.01163 cm 的独立均匀参考偏移。

每次仿真包含 $t=0,\ldots,607$ 共 608 步。无攻击组进行 3000 次独立蒙特卡洛仿真。攻击自 $k=50$ 起，偏置为 $+0.35,-0.35,+0.25,-0.25$ cm 的各组分别进行 500 次，共计 5000 次。各组采用同一双侧先验 $[-0.35,0.35]$ cm。无攻击、正大偏置、负大偏置的实际平均量测发送率分别为 4.11%、5.52%、5.58%。静默期间仍记录发送标志。

标称估计器（NOM）、离线阈值整定点补偿（PC）、增广偏置滤波（AF）和区间偏置补偿（SIBC）读取相同的记录。PC 在 $t=127,255,383,511$ 从网格上选取最大对数似然比候选，超过阈值才按该候选补偿。以另外 10000 次无攻击仿真中各次四个时刻的最大对数似然比离线整定检测阈值，得到 8.5905。AF 将偏置增广为随机游走状态，初始偏置方差与增量方差均取 $10^{-4}$；静默时以无偏置虚拟量测更新，发送时依据触发概率修正后验前两矩。标称估计减去 AF 状态估计得到其限幅前的输出修正量。

SIBC 在相同四个预设时刻更新，取 $\varepsilon=0.001$。若最大对数似然比为正且相应偏差向量的无穷范数至少为 $10^{-14}$，则除以该范数，逐分量保留六位小数得到归一化补偿方向 $\boldsymbol{d}$。数值判别裕度 $u=10^{-9}$，可行见证的对数似然比须高于 $h_t+u$，各段保守上界加 $u$ 后须低于 $h_t$。驻点求根绝对容差为 $10^{-14}$ cm。依次检验 $\{0.025,0.05,0.10\}\|\boldsymbol{d}\|_1$ cm 三档投影下界。三种补偿方法均采用等比例 $\ell_1$ 限幅，上限 $a_{\max}=1$ cm。

评价窗口为 $\mathcal W=\{50,\ldots,561\}$。窗口平均 MSE 先对每次仿真的两维实际误差平方和作时间平均，再在组内平均。各方法相对 NOM 的降幅由未舍入均值计算。单步和累计条件均方误差增大分别指窗口内至少一次 $\Delta_t<-10^{-10}$ 和 $\sum_{t\in\mathcal W}\Delta_t<-10^{-10}$，其中 $\Delta_t$ 按真实参数由式（3）离线计算。启用、单步增大或累计增大的次数均以仿真为单位，每次至多计一次。首次补偿响应延迟定义为窗口内首次非零补偿索引减 50，仅在已启用的仿真中统计。在线耗时另用完整记录测量。

### 4.2　单次仿真曲线与平均误差演化

图2取 $+0.35$ cm 组预选的第 1 个样本作为典型单次仿真。$t=50$ 起偏置作用于已发送量测。此时其他候选仍可能解释同一记录，接收端需要等到某个预设更新时刻取得共同的正投影约束，才有依据修正输出。

![](submission_evidence/sibc_review/figures/errors.png){width="6.3in"}

**图2　单次正向大偏置仿真的液位估计误差与输出补偿量**
**Fig. 2　Signed level errors and output correction in the first positive large-bias simulation**
注：状态估计误差定义为 $\boldsymbol{e}_t=\hat{\boldsymbol{x}}_t-\boldsymbol{x}_t$。主图覆盖全部 608 步，局部图放大首次补偿附近的第一维液位误差。图2(c)下缘短线表示发送时刻。

$t=127$ 时未取得有效方向。$t=255$ 时最低档通过，较高档未通过，按算法1保存最低档约束，本时刻输出标称估计。$t=256$ 为静默，单位偏置响应更新后投影下界为正，首次产生非零补偿。索引从零开始，自偏置注入至首次补偿相隔 206 个采样周期。在此期间实际收到 13 个量测包。正、负大偏置组的发送率分别为 5.52% 和 5.58%，折合平均约每 18 个采样周期收到一个量测包；两次发送之间的静默也参与方向判别。图2局部图中，两条曲线在 $t=255$ 重合；在 $t=256$，第一维误差由 0.23710 降至 0.20897 cm，第二维由 0.27192 降至 0.25888 cm。两维差值分别等于相应补偿分量，$\|\boldsymbol{a}_t\|_1$ 约为 0.04117 cm。此后单次仿真误差仍受过程与量测噪声影响。

图3给出正、负大偏置下四种方法的逐时刻平均均方误差。两组曲线分别纳入全部 500 次仿真，含至窗口末仍未启用 SIBC 的仿真。窗口初期 SIBC 与 NOM 曲线接近，随着更多仿真取得有效补偿方向，两者的平均误差逐渐分开。

![](submission_evidence/sibc_review/figures/means.png){width="6.3in"}

**图3　正、负大偏置下各方法的逐时刻平均均方误差**
**Fig. 3　Mean squared estimation error over time under positive and negative large biases**
注：两面板共用纵轴，窗口为 $t=50,\ldots,561$。每个时刻对全部 500 次仿真的两维误差平方和取均值，竖虚线标示预设更新时刻。

### 4.3　估计精度、风险抑制与响应延迟对比

**表1　各偏置情形的窗口平均 MSE 及相对标称估计的降幅**
**Table 1　Window MSE and reduction relative to the nominal estimate**

| 偏置 / cm | 仿真次数 | 窗口平均 MSE / cm² |  |  |  | 相对 NOM 降幅 / % |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
|  |  | NOM | PC | AF | SIBC | PC | AF | SIBC |
| 0 | 3000 | 0.03706 | 0.03706 | 0.03752 | 0.03706 | −0.001 | −1.25 | 0.00 |
| +0.35 | 500 | 0.05992 | 0.04537 | 0.04527 | 0.05624 | 24.28 | 24.44 | 6.14 |
| −0.35 | 500 | 0.05960 | 0.04475 | 0.04390 | 0.05530 | 24.91 | 26.34 | 7.20 |
| +0.25 | 500 | 0.04670 | 0.04153 | 0.03867 | 0.04608 | 11.09 | 17.21 | 1.34 |
| −0.25 | 500 | 0.04739 | 0.04199 | 0.03923 | 0.04678 | 11.39 | 17.22 | 1.28 |

注：各方法降幅由未舍入的组均值计算。负降幅表示窗口平均 MSE 高于 NOM。

在 $+0.35$ cm 偏置下，SIBC 将窗口平均 MSE 从 0.05992 降至 0.05624 cm²。按仿真配对得到的平均改善为 0.00368 cm²，双侧 95% 置信区间为 [0.00332, 0.00404] cm²。

PC 与 AF 的相对降幅分别为 24.28% 和 24.44%，SIBC 为 6.14%。在同组 500 次仿真中，PC 和 AF 分别有 32 次和 463 次至少出现一次单步条件均方误差增大。SIBC 在 391 次仿真中启用，全组均未观察到此类增大。

**表2　各偏置情形下启用补偿及条件均方误差增大的仿真次数**
**Table 2　Simulations with output corrections or increases in conditional MSE**

| 统计指标 | 方法 | 无攻击 (3000) | +0.35 cm (500) | −0.35 cm (500) | +0.25 cm (500) | −0.25 cm (500) |
| --- | --- | --- | --- | --- | --- | --- |
| 启用补偿次数 | PC | 2 | 500 | 497 | 497 | 493 |
|  | AF | 3000 | 500 | 500 | 500 | 500 |
|  | SIBC | 0 | 391 | 383 | 218 | 199 |
| 至少一次单步条件 MSE 增大次数 | PC | 2 | 32 | 24 | 17 | 12 |
|  | AF | 3000 | 463 | 464 | 447 | 460 |
|  | SIBC | 0 | 0 | 0 | 0 | 0 |
| 累计条件 MSE 增大次数 | PC | 2 | 24 | 18 | 15 | 11 |
|  | AF | 3000 | 42 | 30 | 10 | 10 |
|  | SIBC | 0 | 0 | 0 | 0 | 0 |

注：各项均按评价窗口内的仿真次数计数。NOM 各项为零。AF 的启用表示其输出偏离 NOM，与异常报警含义不同。

偏置幅值由 0.35 cm 降至 0.25 cm 时，正、负组的 SIBC 启用率由 78.2%、76.6% 降至 43.6%、39.8%，窗口平均 MSE 降幅由 6.14%、7.20% 降至 1.34%、1.28%。已启用补偿的正、负大偏置仿真中，SIBC 的首次响应延迟中位数均为 334 步，PC 均为 205 步；中等正、负偏置下 SIBC 分别为 334 和 462 步。取得共同有效方向需要等待，降低了全窗口平均精度收益。

表2中，AF 在全部 3000 次无攻击仿真中均改变了标称输出，窗口平均 MSE 上升 1.25%。在偏置组，AF 有 1834/2000 次（91.7%）出现单步条件均方误差增大，而 SIBC 的 2000 次仿真中该项计数与窗口内最大过冲均为零。图4(a)比较正大偏置组的增大比例与幅度。为度量单步增大的幅度，逐次计算窗口内的最大值 $B_j=\max_{t\in\mathcal W}[-\Delta_{j,t}]_+$。正大偏置组 500 次仿真中，PC 的第 95 百分位与最大值分别为 0.1896、0.3296 cm²，AF 分别为 0.3714、0.6298 cm²。合并五组全部 5000 次仿真，两者的第 95 百分位分别为 0.0000、0.0483 cm²，最大值分别为 0.3296、1.0946 cm²。最大值来自负大偏置组，其数值约为该组 NOM 全窗口平均 MSE（0.05960 cm²）的 18 倍；这一比值仅用于说明峰值量级。对已启用的仿真，从首次补偿至窗口末（含此后的零补偿时刻）分别求 NOM 和 SIBC 的时间均值，再对各次仿真等权平均。正、负大偏置组分别有 391、383 次启用，启用后子窗口的平均 MSE 降幅分别为 25.84% 和 26.43%。在同一批已启用仿真的相同子窗口，正大偏置组 PC、AF、SIBC 的平均 MSE 分别为 0.03524、0.04025、0.04507 cm²，负大偏置组分别为 0.03530、0.03745、0.04427 cm²。等待期和未启用样本减小了 SIBC 的全窗口收益；启用后其主要优势仍在于限制当步条件风险。

图4(b)比较同一组仿真在不同更新频率下的结果。为考察更新间隔，从正大偏置组按生成顺序取前 200 次仿真，在相同接收记录上配对比较。固定误排除概率上限为 0.001，间隔依次取 128、64、32 步，从各间隔末步至 $t=511$ 分别更新 4、8、16 次。窗口平均 MSE 降幅依次为 6.80%、9.48%、11.74%，启用率为 78%、86%、90%，已启用仿真的首次响应延迟中位数为 334、270、270 步。三种间隔下至少一次单步条件均方误差增大的仿真次数依次为 0、0、0。 引理2使增加更新次数后仍可共用同一误排除概率上限。第 4.4 节报告原周期下单次更新的实测开销；缩短间隔会增加单位时间的更新次数。

![](submission_evidence/sibc_review/figures/comparison.png){width="6.3in"}

**图4　单步条件误差增大风险对比及更新间隔对 SIBC 性能的影响**
**Fig. 4　Single-step conditional MSE risk comparison and effect of update interval on SIBC performance**
注：(a) 使用正大偏置组全部 500 次仿真；(b) 使用同组前 200 次配对仿真，三档均取 $\varepsilon=0.001$。

在全部 2000 次偏置仿真中，SIBC 启用 1191 次，窗口内未观察到单步或累计条件均方误差增大。中等正偏置组的离线理论覆盖核验中，有 1/500 次仿真出现真实参数未被保留。有限样本频率可以高于理论概率上限 $\varepsilon=0.001$；真实参数保留是性能保证的充分条件，误排除与输出风险增大分别统计。对无攻击组完整 608 步另行计数：PC 有 2/3000 次出现非零补偿，SIBC 为 0/3000，后者的双侧 95% 精确二项置信区间上限约为 0.123%。

### 4.4　在线计算开销与实时性验证

在 Intel Core Ultra 9 285H 上，用正、负大偏置组各 10 次完整仿真进行单进程、单计算线程的纯双精度回放。计时从读取当前记录至输出补偿估计，物理过程生成和离线评价另计。12080 个常规采样时刻的平均与第 95 百分位耗时分别为 0.020、0.032 ms；80 个预设更新时刻分别为 2.33、11.93 ms。预设更新时刻需搜索多个候选与似然分段，其最大观测耗时为 15.32 ms。在本模型及所测记录上，在线运算均在 1 s 采样周期内完成。

## 5　结论

SIBC 联合接收量测与可靠的静默记录，按候选攻击发生时刻维护可行偏置区间，并沿最近有效方向逐时刻计算限幅输出补偿量。在给定模型与连续幅值判别正确的条件下，对任一固定真实参数，以至少 $1-\varepsilon$ 的概率，有限时域 $[0,T]$ 内各时刻补偿后的条件均方误差均不高于标称估计，且非零补偿使其严格下降。双容液位系统仿真中，SIBC 无需以无攻击数据离线整定阈值，无攻击组未出现误补偿，偏置组未观察到条件均方误差增大，实测耗时低于采样周期，代价是平均精度增益相对较小、首次补偿响应延迟较长。后续将研究时变偏置、事件触发判断前的量测篡改，以及补偿输出进入闭环控制后的稳定性。

### 附录 A.1　多模型参考预测分布的构造与归一化

记当前记录为 $O_t$。将无攻击条件分布 $p_{0,t}$ 与六个自初始时刻起持续施加固定偏置的条件分布 $p_{j,t}$ 因果混合，参考幅值取 $\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}$。令 $\omega_{-1}=1$、$\omega_t=1/(t+2)$ 为无攻击模型保留的基础权重。每步新分配给参考模型的权重为 $\eta_t=\omega_{t-1}-\omega_t=1/[(t+1)(t+2)]$。取 $M_{j,-1}=0$、$E_{-1}=1$，按下式递推：
$$
\begin{aligned}
M_{j,t}&=(M_{j,t-1}+\eta_t)p_{j,t}(O_t)/p_{0,t}(O_t),\\
E_t&=\omega_t+\tfrac16\sum_{j=1}^6M_{j,t},\\
q_t(O_t)&=p_{0,t}(O_t)E_t/E_{t-1}.
\end{aligned}
$$
将前两式代入第三式，得显式凸组合
$$
\begin{aligned}
q_t(O_t)={}&\frac{\omega_t}{E_{t-1}}p_{0,t}(O_t)\\
&+\frac{1}{6E_{t-1}}\sum_{j=1}^6(M_{j,t-1}+\eta_t)p_{j,t}(O_t).
\end{aligned}
$$
各系数非负，且每个模型的静默概率与发送密度积分之和为 1。故该混合分布的总概率等于权重之和
$$
\begin{aligned}
&\frac{\omega_t+\tfrac16\sum_j(M_{j,t-1}+\eta_t)}{E_{t-1}}\\
={}&\frac{\omega_t+\eta_t+\tfrac16\sum_j M_{j,t-1}}{E_{t-1}}\\
={}&\frac{\omega_{t-1}+\tfrac16\sum_j M_{j,t-1}}{E_{t-1}}
=\frac{E_{t-1}}{E_{t-1}}=1 .
\end{aligned}
$$
各时刻连乘时，相邻的 $E_t$ 约去，结合 $E_{-1}=1$ 即得引理2所用的 $q^{(\tau)}=\prod_{t=0}^{\tau}q_t(O_t)=p_0^{(\tau)}E_\tau$。

### 附录 A.2　对数似然比的分段严格凹性

固定候选发生时刻 $k$。由引理1，式（7）的预测偏移 $v_{\theta,s}$ 与量测残差 $e_{\theta,s}$ 均为幅值 $b$ 的仿射函数。记 $\mathcal S=\{s:k\le s\le\tau,\ \gamma_s=1\}$。取对数并减去无攻击对数似然，将高斯平方项展开，有
$$
\begin{aligned}
\ell_{k,\tau}(b)={}&\alpha_{k,\tau}b-\tfrac12\kappa_{k,\tau}b^2\\
&+\sum_{s\in\mathcal S}\ln\frac{g(z_s-c_s-b)}{g(z_s-c_s)} .
\end{aligned}
$$
常数项因 $\ell_{k,\tau}(0)=0$ 抵消。$\kappa_{k,\tau}$ 为各仿射项斜率平方除以相应方差之和，故高斯项的二阶导数为 $-\kappa_{k,\tau}\le0$。

对 $s\in\mathcal S$ 令 $r=z_s-c_s-b\ne0$、$h=Zr^2/2>0$。对 $r$ 求导有 $h'=Zr$、$h''=Z$。由链式法则与商法则，
$$
\begin{aligned}
(\ln g)'(r)&=\frac{e^{-h}h'}{1-e^{-h}}=\frac{Zr}{e^h-1},\\
(\ln g)''(r)&=\frac{Z(e^h-1)-(Zr)^2 e^h}{(e^h-1)^2}\\
&=Z\frac{e^h(1-2h)-1}{(e^h-1)^2}.
\end{aligned}
$$
记 $\psi(h)=e^h(1-2h)-1$，则 $\psi(0)=0$ 且 $\psi'(h)=-e^h(1+2h)<0$，故 $(\ln g)''(r)<0$。又因 $\mathrm dr/\mathrm db=-1$、$\mathrm d^2r/\mathrm db^2=0$，关于 $b$ 的二阶导数同样严格为负。若攻击发生后至少发送一次，叠加非正的高斯曲率即得：相邻零点之间的对数似然严格凹，减去与幅值无关的无攻击对数似然不改变该曲率。

## 参考文献

[1]	HAN D, MO Y, WU J, et al. Stochastic event-triggered sensor schedule for remote state estimation[J]. IEEE Transactions on Automatic Control, 2015, 60(10): 2661–2675. DOI: 10.1109/TAC.2015.2406975.

[2]	吴寒, 丁文杰, 杨文. 基于新息的网络化系统高效量化编码通信方法[J]. 华东理工大学学报（自然科学版）, 2026, 52(4): 543–552. DOI: 10.14135/j.cnki.1006-3080.20251214001.

[3]	HU Z, CHEN B, WANG R, et al. Multi-sensor state estimation with a sequential stochastic event-triggered mechanism[J]. IEEE Transactions on Signal and Information Processing over Networks, 2025, 11: 342–352. DOI: 10.1109/TSIPN.2025.3546477.

[4]	SHEN Y, SHUI Y, HU Z, et al. Event-triggered nonlinear state estimation with quantized innovations[J]. Journal of the Franklin Institute, 2025, 362(1): 107339. DOI: 10.1016/j.jfranklin.2024.107339.

[5]	HU Z Y, CHEN B, WANG R S, et al. Remote state estimation with posterior-based stochastic event-triggered schedule[J]. IEEE Transactions on Automatic Control, 2024, 69(2): 1194–1201. DOI: 10.1109/TAC.2023.3278943.

[6]	王彩云, 李芳菲. 基于KL散度检测器下的最优线性欺诈攻击[J]. 华东理工大学学报（自然科学版）, 2021, 47(5): 627–634. DOI: 10.14135/j.cnki.1006-3080.20200802001.

[7]	陈佳玲, 杨文. 基于水印的参数不确定性电力系统攻击检测方法[J]. 华东理工大学学报（自然科学版）, 2025, 51(5): 671–680. DOI: 10.14135/j.cnki.1006-3080.20241227001.

[8]	SHANG J, YU H, CHEN T. Worst-case stealthy attacks on stochastic event-based state estimation[J]. IEEE Transactions on Automatic Control, 2022, 67(4): 2052–2059. DOI: 10.1109/TAC.2021.3071948.

[9]	GUO Z, ZHOU J, CHEN T. Optimal stochastic event-triggered attack on remote state estimation[J]. Automatica, 2025, 179: 112463. DOI: 10.1016/j.automatica.2025.112463.

[10]	SONG Y, YE D. Optimal stealthy attack against stochastic event-based scheduling for remote state estimation in cyber-physical systems[J]. International Journal of Robust and Nonlinear Control, 2022, 32(6): 3511–3526. DOI: 10.1002/rnc.5967.

[11]	DENG Y H, YU H, LI Y Z. Stealthy insider attack on stochastic event-triggered scheduler: Dealing with non-Gaussian components[J]. IEEE Transactions on Information Forensics and Security, 2024, 19: 6886–6895. DOI: 10.1109/TIFS.2024.3427005.

[12]	XU Q, XIONG J. Scheduler-pointed false data injection attack for event-based remote state estimation[J]. Automatica, 2024, 162: 111523. DOI: 10.1016/j.automatica.2024.111523.

[13]	ZHANG L B, SHANG J, WANG Z D, et al. Remote state estimation under stochastic stealthy attacks: Short-term optimization and long-term convergence analysis[J]. IEEE Transactions on Automatic Control, 2026, 71(8): 5382–5396. DOI: 10.1109/TAC.2026.3672354.

[14]	SHANG J, ZHAO D, ZHANG H, et al. Single-dimensional encryption against stealthy attacks on stochastic event-based estimation[J]. IEEE/CAA Journal of Automatica Sinica, 2026, 13(1): 233–235. DOI: 10.1109/JAS.2025.125381.

[15]	FRIEDLAND B. Treatment of bias in recursive filtering[J]. IEEE Transactions on Automatic Control, 1969, 14(4): 359–367. DOI: 10.1109/TAC.1969.1099223.

[16]	LI M, HU Y, GUO J. State estimation for linear discrete-time systems with binary-valued quantized innovations against data tampering attacks[J]. Journal of the Franklin Institute, 2024, 361(8): 106817. DOI: 10.1016/j.jfranklin.2024.106817.

[17]	LI M, HU Y, GUO J. Fusion state estimation of CPS under quantized observations and tampering attacks[J]. IEEE Sensors Journal, 2024, 24(11): 18232–18243. DOI: 10.1109/JSEN.2024.3393725.

[18]	LI M, HU Y, GUO J. Transmission scheduling for remote state estimation with quantized communication against tampering attacks[J]. Ad Hoc Networks, 2025, 178: 103997. DOI: 10.1016/j.adhoc.2025.103997.

[19]	LI M, XUE W, ZHAO Y, et al. Remote state estimation with quantized communication against Markov tampering attack[J]. IEEE Transactions on Signal and Information Processing over Networks, 2026, 12: 452–463. DOI: 10.1109/TSIPN.2026.3672342.

[20]	LIU J, LI M, GUO J. Remote estimation with binary-switching sensors under tampering attack: Identification-compensated method using quantized communication[J]. Ad Hoc Networks, 2026, 190: 104269. DOI: 10.1016/j.adhoc.2026.104269.

[21]	DEGHAT M, UGRINOVSKII V, SHAMES I, et al. Detection and mitigation of biasing attacks on distributed estimation networks[J]. Automatica, 2019, 99: 369–381. DOI: 10.1016/j.automatica.2018.10.052.

[22]	XU H, YANG Y, SHANG J, et al. Integrity attacks on remote estimation with spatial-temporal information sources[J]. Automatica, 2023, 155: 111172. DOI: 10.1016/j.automatica.2023.111172.

[23]	KHAZRAEI A, PAJIĆ M. Attack-resilient state estimation with intermittent data authentication[J]. Automatica, 2022, 138: 110035. DOI: 10.1016/j.automatica.2021.110035.

[24]	XU W Y, WANG Z D, HU L, et al. State estimation under joint false data injection attacks: Dealing with constraints and insecurity[J]. IEEE Transactions on Automatic Control, 2022, 67(12): 6745–6753. DOI: 10.1109/TAC.2021.3131145.

[25]	CHEN K, SONG H, SHI P, et al. Probability-guaranteed distributed set-membership secure fusion estimation against nonlinear hybrid attacks[J]. IEEE Transactions on Automation Science and Engineering, 2025, 22: 5539–5550. DOI: 10.1109/TASE.2024.3424190.

[26]	ZHANG X Y, YANG G H. Distributed secure state estimation for cyber-physical systems: A residual-exchanging approach under FDI attacks[J]. Journal of the Franklin Institute, 2026, 363(13): 108914. DOI: 10.1016/j.jfranklin.2026.108914.

[27]	HOWARD S R, RAMDAS A, MCAULIFFE J, et al. Time-uniform, nonparametric, nonasymptotic confidence sequences[J]. The Annals of Statistics, 2021, 49(2): 1055–1080. DOI: 10.1214/20-AOS1991.

## Interval Bias Compensation for Stochastic Event-Triggered Remote Estimation

**Abstract:**　To mitigate constant-bias attacks with unknown onset time and magnitude injected into transmitted measurements after event triggering in single-sensor stochastic event-triggered remote state estimation, this paper proposes an output-side safe interval bias compensation (SIBC) method that leaves the nominal Kalman filter and triggering mechanism unchanged. By jointly exploiting received measurements and uncorrupted transmission and silence information, the nominal estimation bias is linearly decoupled into the product of the unknown bias magnitude and a recursively updated unit bias response. At prescribed update instants, a multi-model likelihood ratio is used to eliminate candidate attacks inconsistent with historical observations, determine a compensation direction valid for all retained candidates, and tighten the feasible bias interval for each candidate onset over the continuous magnitude range. Between consecutive successful updates, the receiver retains the accepted direction, evaluates a conservative lower bound on the component of the current estimation bias along this direction from the interval endpoints at each sampling instant, and determines an $\ell_1$-bounded output correction. Under the assumed system model and correct continuous-range decisions, for each fixed true parameter, with at least a prescribed probability the conditional mean-square error (MSE) does not exceed that of the nominal estimator over a finite horizon, and every nonzero correction strictly reduces the current conditional MSE. In coupled two-tank simulations, SIBC required no offline detection-threshold tuning and exhibited no false corrections in attack-free runs or conditional MSE increases under bias attacks. Comparisons with offline-tuned point compensation and augmented bias filtering illustrate the tradeoff among average accuracy, risk suppression and response delay. All measured computation times were below the sampling period.

**Key words:**　stochastic event triggering; remote state estimation; constant bias; interval compensation; conditional mean-square error
