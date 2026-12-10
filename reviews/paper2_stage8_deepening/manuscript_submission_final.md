# 随机事件触发远程估计的区间偏置补偿

**摘要：**　针对单传感器随机事件触发远程估计中已发送量测受到发生时刻和幅值未知的恒定偏置攻击问题，提出一种输出端安全区间偏置补偿方法（SIBC）。接收端联合利用触发量测与未触发记录，将标称滤波偏差分解为偏置幅值与单位偏置响应的乘积，使每个候选发生时刻只需估计一个标量幅值区间。量测到达时，利用序贯似然比与对数似然的分段严格凹性验证补偿方向并收紧区间，无须用无攻击样本离线整定检测阈值。两次成功更新之间保持补偿方向，依据当前单位偏置响应将区间映射为状态偏差线段；最大化沿该方向的最坏情况条件均方误差改善量，可由线段端点直接得到闭式 $\ell_1$ 限幅补偿律。对任一固定真实参数，若接受的方向和下界满足连续幅值判据，则以至少 $1-\varepsilon$ 的概率，有限时域内补偿后的条件均方误差始终不高于标称估计，且每次非零补偿均使其严格下降。双容液位系统 5000 次仿真中，$\varepsilon=0.01$ 时正、负 0.35 cm 偏置下的窗口平均均方误差分别降低 18.41% 和 19.05%。点补偿与增广偏置滤波均出现单步条件均方误差恶化；SIBC 在 2000 次偏置仿真的评价窗口内未出现单步或累计增大，在 3000 次全时域无攻击仿真中有 5 次发生误补偿。

**关键词：**　随机事件触发；远程状态估计；恒定偏置；区间补偿；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

## 0　引言

工业现场常需通过低功耗无线链路估计连续变化的过程状态。提高采样频率有利于捕捉瞬态变化，但将每次量测都上传会增加通信负荷与传感器能耗。事件触发使通信资源优先用于与预测偏差较大的量测，也改变了接收端的观测模型。采用确定性阈值时，一次未触发将量测限制在阈值区间内，条件后验一般失去高斯形式。高斯型随机触发[1]使未发送概率随量测偏离先验量测预测值的程度衰减，由此可将未触发信息作为一次等效量测更新，保留卡尔曼递推结构。新息量化关注单次传输的比特数，多传感器调度、非线性量化估计及后验调度则从观测配置和发送时机改善通信效率[2–5]。对于仅上传一路连续量测的系统，相邻上传之间缺少直接观测，一次受篡改量测造成的估计偏差可能持续多个采样周期。

在本地判断是否触发、再由网关转发的链路中，触发指示变量与上传数值具有不同的保护要求。本文假定收发双方能够核对数据包时序、触发指示变量和先验量测预测值，而触发后进入传输链路的量测可能从未知时刻起叠加恒定偏置。未触发仍反映原始量测接近预测值；受污染量测一旦进入标称滤波器，则经增益改变当前估计，再经状态预测改变下一时刻的先验量测预测值 $\hat y_t^-$，从而间接影响后续触发概率。已有研究分别从统计隐蔽约束与水印残差出发，刻画欺诈攻击的影响和可检测性[6–7]；对随机调度的分析进一步揭示了调度器受扰时的估计误差演化、隐蔽条件及加密防护作用[8–14]。即使接收端已经报警，偏差仍保存在滤波状态中。如何利用报警前后的有限观测确定可安全施加的修正量，是检测之后仍需解决的问题。

偏置辨识和状态补偿为这一问题提供了两类思路。一类直接估计偏置：经典两级滤波分离状态和偏置的估计过程[15]，广义似然比方法通过比较不同突变时刻和幅值对观测的解释能力，联合处理突变检测与估计[28]。针对二值或量化观测、切换传感器及网络化篡改，辨识与补偿方法还可利用已知的编码、调度或攻击转移规律恢复状态信息[16–20]。另一类借助分布式节点之间的时空关联、间歇数据认证、状态约束、概率集员融合或残差交换，缩小被篡改观测容许的状态范围[21–26]。单传感器随机触发系统缺少这类空间冗余：接收端既不能用另一通道复核上传值，又面临未触发期间估计偏差随滤波动态持续演化的困难。此时需回答的性能问题是，在偏置尚未精确辨识时，当前修正能否同时改善各个可行解释下的条件均方误差。

这一要求带来两重困难。首先，同一段稀疏观测可能同时支持较早发生的小偏置和较晚发生的大偏置，两者在当前状态空间中对应的偏差长度乃至方向均可能不同。点补偿（PC）用无攻击样本离线整定检测阈值，通过阈值后按单一最可能解释实施修正。该阈值控制无攻击时的经验误报频次，却未约束另一可行解释下的修正幅值。增广偏置滤波（AF）连续更新偏置估计，在无攻击时也可能偏离标称条件均值，攻击发生后同样缺乏逐时刻的条件风险保证。其次，两次量测到达之间虽无新的偏置注入，已有偏差仍受状态转移和未触发增益共同作用。因此，一次收包所确定的幅值区间可以保留，但直接沿用当时的输出修正量可能导致过补偿；补偿器需依据当前滤波动态重新评估可用幅值。

本文提出输出端安全区间偏置补偿方法（SIBC），利用同一恒定偏置在不同时刻对估计产生的关联作用设计补偿。第一，将标称估计偏差分解为未知幅值与可递推单位偏置响应的乘积，利用多时刻联合概率界[27]构造随历史观测更新的似然比阈值；在量测到达时验证共同方向并收紧各候选发生时刻的幅值区间，从而在无须离线整定检测阈值的条件下控制误排除概率。第二，在相邻两次成功更新之间固定方向，逐时刻将各幅值区间映射为偏差线段，求解沿该方向的最坏情况改善最大化问题，由端点投影给出闭式限幅修正量及有限时域条件风险保证。第1、2节建立系统模型并推导区间辨识方法。第3节给出补偿律与在线算法，第4、5节分别报告双容液位仿真结果及结论。

## 1　问题描述与标称随机事件触发滤波

### 1.1　系统模型与随机事件触发

记 $\|\cdot\|_2$ 和 $\|\cdot\|_1$ 分别为欧氏范数和 $\ell_1$ 范数，$\mathbf{1}_{\{\cdot\}}$ 为指示函数。

考虑线性离散系统
$$
\begin{aligned}
\boldsymbol{x}_{t+1}&=\boldsymbol{A}\boldsymbol{x}_t+\boldsymbol{B}\boldsymbol{u}_t+\boldsymbol{w}_t,\\
y_t&=\boldsymbol{C}\boldsymbol{x}_t+v_t.
\end{aligned} \tag{1}
$$
其中状态 $\boldsymbol{x}_t\in\mathbb{R}^n$，已知控制输入 $\boldsymbol{u}_t\in\mathbb{R}^p$，标量量测 $y_t\in\mathbb{R}$，$\boldsymbol{A}$、$\boldsymbol{B}$、$\boldsymbol{C}$ 为相应维数的已知实矩阵，$(\boldsymbol{A},\boldsymbol{C})$ 可观。

**假设1**　以 $\hat{\boldsymbol{x}}_0$ 记给定的初始均值，初态 $\boldsymbol{x}_0\sim\mathcal N(\hat{\boldsymbol{x}}_0,\boldsymbol{P}_0)$。过程噪声 $\boldsymbol{w}_t\sim\mathcal N(0,\boldsymbol{Q})$ 与量测噪声 $v_t\sim\mathcal N(0,R)$ 为相互独立的零均值高斯白噪声序列，且均独立于初态及触发随机数。设 $\boldsymbol{P}_0\succ\boldsymbol{0}$、$\boldsymbol{Q}\succeq\boldsymbol{0}$、$R>0$。

传感端将量测与标称先验量测预测值 $\hat{y}_t^-=\boldsymbol{C}\hat{\boldsymbol{x}}_t^-$ 比较。采用高斯型随机触发机制[1]，给定原始量测的发送概率为
$$
g(y_t-\hat{y}_t^-)=1-\exp[-Z(y_t-\hat{y}_t^-)^2/2],\quad Z>0. \tag{2}
$$
触发随机数独立于状态、过程噪声和量测噪声。

### 1.2　触发后恒定偏置与标称滤波

**假设2**　触发指示变量 $\gamma_t$ 由未受污染的量测依据式（2）产生。触发指示变量与先验量测预测值未受篡改，时钟同步，数据包时序可核对，已发送量测可靠到达，接收端可以区分真实未触发与丢包。先验量测预测值由标称卡尔曼滤波器递推产生，可能受到此前污染量测的间接影响；“未受篡改”指收发两端同步记录并使用同一数值。

攻击自未知时刻 $k$ 开始，仅在触发发送时叠加恒定偏置 $b\in[-b_{\max},b_{\max}]$。令 $\beta_{k,t}=b\mathbf{1}_{\{t\ge k\}}$，则 $\gamma_t=1$ 时的接收量测为 $z_t=y_t+\beta_{k,t}$。接收端使用可靠的事件记录及上传量测，历史观测信息集记为 $\mathcal H_t=\{(\hat{y}_s^-,\gamma_s,\gamma_sz_s):0\le s\le t\}$，未触发时第三项记为零。

接收端输出 $\hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\boldsymbol{\delta}_t^{\mathrm{c}}$。图1中两支路读取同一记录，补偿量仅作用于估计输出，下一时刻的先验量测预测值仍由标称预测产生。

![](submission_evidence/packet_rt0_final/figures/system.png){width="6.10in"}

**图1　随机事件触发远程估计与区间偏置补偿结构**
**Fig. 1　Architecture of stochastic event-triggered remote estimation with interval bias compensation**
注：触发指示变量 $\gamma_t$ 由未受污染的量测生成，恒定偏置在事件触发后注入。触发指示变量、先验量测预测值与数据包时序未受篡改。先验量测预测值由标称估计支路产生。

标称卡尔曼滤波器 NOM[1] 从 $(\hat{\boldsymbol{x}}_0^-,\boldsymbol{P}_0^-)=(\hat{\boldsymbol{x}}_0,\boldsymbol{P}_0)$ 出发。读入本步观测后，无上标的 $\hat{\boldsymbol{x}}_t$ 表示标称后验估计。发送与未触发的等效方差分别为 $R_1=R$、$R_0=R+1/Z$。记 $\bar z_t$ 为当前的等效量测，状态与协方差的预测为
$$
\begin{aligned}
\hat{\boldsymbol{x}}_t^-&=\boldsymbol{A}\hat{\boldsymbol{x}}_{t-1}+\boldsymbol{B}\boldsymbol{u}_{t-1}\quad(t\geqslant1),\\
\boldsymbol{P}_t^-&=\boldsymbol{A}\boldsymbol{P}_{t-1}^+\boldsymbol{A}^{\mathsf T}+\boldsymbol{Q}\quad(t\geqslant1).
\end{aligned}
$$
读入本时刻的触发指示变量后，以相应的等效量测更新预测：
$$
\begin{aligned}
\bar z_t&=\begin{cases}z_t,&\gamma_t=1,\\\hat{y}_t^-,&\gamma_t=0.\end{cases}\\
\boldsymbol{K}_{\gamma_t,t}&=\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}(\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R_{\gamma_t})^{-1},\\
\hat{\boldsymbol{x}}_t&=\hat{\boldsymbol{x}}_t^-+\boldsymbol{K}_{\gamma_t,t}(\bar z_t-\boldsymbol{C}\hat{\boldsymbol{x}}_t^-),\\
\boldsymbol{P}_t^+&=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{P}_t^-.
\end{aligned}
$$

未触发时，虚拟量测等于标称先验量测预测值，新息为零，故 $\hat{\boldsymbol{x}}_t=\hat{\boldsymbol{x}}_t^-$。此时未触发信息仍通过增益更新协方差；对假设攻击模型，预测均值与标称值可以不同。

**注1**　输出补偿仅用于远程估计。收发双方以同一标称预测确定触发概率，各候选滤波使用相同的历史观测序列，因而均值作差时预测输入和未触发虚拟量测可相互抵消。

### 1.3　条件均方误差与补偿目标

对固定的真实攻击参数 $\theta=(k,b)$，记 $\hat{\boldsymbol{x}}_t^\theta=E_\theta[\boldsymbol{x}_t\mid\mathcal H_t]$，$\boldsymbol{\delta}_t=\hat{\boldsymbol{x}}_t-\hat{\boldsymbol{x}}_t^\theta$。真实参数对应的条件均值仅用于推导和离线评价。令 $J_t(\boldsymbol{\xi})=E_\theta[\|\boldsymbol{\xi}-\boldsymbol{x}_t\|_2^2\mid\mathcal H_t]$。后验残差的条件均值为零，平方项展开后有
$$
\begin{aligned}
J_t(\hat{\boldsymbol{x}}_t^{\mathrm{c}})&=\operatorname{tr}(\boldsymbol{P}_t^+)+\|\boldsymbol{\delta}_t-\boldsymbol{\delta}_t^{\mathrm{c}}\|_2^2,\\
J_t(\hat{\boldsymbol{x}}_t)&=\operatorname{tr}(\boldsymbol{P}_t^+)+\|\boldsymbol{\delta}_t\|_2^2 .
\end{aligned}
$$
相减并消去公共协方差项，得
$$
\begin{aligned}
\Delta_t&=J_t(\hat{\boldsymbol{x}}_t)-J_t(\hat{\boldsymbol{x}}_t^{\mathrm{c}})\\
&=2\boldsymbol{\delta}_t^{\mathsf T}\boldsymbol{\delta}_t^{\mathrm{c}}-\|\boldsymbol{\delta}_t^{\mathrm{c}}\|_2^2 .\end{aligned}\tag{3}
$$

固定非零补偿方向 $\boldsymbol{d}$ 并令 $\boldsymbol{\delta}_t^{\mathrm{c}}=\lambda_t \boldsymbol{d}$ 后，式（3）仅取决于方向上偏差的投影 $\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t$ 与补偿幅值 $\lambda_t$。因此，只需对所有可行偏置候选建立共同的偏差投影下界，即可决定沿该方向可用的补偿幅值。

## 2　偏差线性解耦与概率偏置区间估计

### 2.1　单位偏置响应

为在幅值未知时计算补偿量，借鉴状态与偏置分离的思路[15]，先考察单位偏置如何随滤波递推传递至当前估计。

**引理1（标称滤波偏差的线性解耦）**　在假设1和假设2下，对任意固定攻击参数 $\theta=(k,b)$，给定相同的历史观测信息集 $\mathcal H_t$ 及触发状态，条件后验为高斯分布。其协方差 $\boldsymbol P_t^+$ 和增益 $\boldsymbol K_{\gamma_t,t}$ 均与标称卡尔曼滤波器相同。令 $\boldsymbol{F}_t=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{A}$，从 $\boldsymbol{H}_{k,-1}=\boldsymbol{0}$ 正向递推
$$
\boldsymbol{H}_{k,t}=\boldsymbol{F}_t\boldsymbol{H}_{k,t-1}+\gamma_t\boldsymbol{K}_{1,t}\mathbf{1}_{\{t\ge k\}} .\tag{4}
$$
则 $\boldsymbol{\delta}_t\triangleq\hat{\boldsymbol{x}}_t-\hat{\boldsymbol{x}}_t^\theta$ 满足  $\boldsymbol{\delta}_t=b\boldsymbol{H}_{k,t}$。

证明　在触发发送情形下，给定参数和接收量测即可还原原始量测 $z_t-\beta_{k,t}$。触发概率在给定该值后为常数，可以采用通常的高斯量测更新。未触发时，对未发送量测积分，等价于以 $\hat{y}_t^-$ 为虚拟量测、以 $R+1/Z$ 为等效方差的高斯更新[1]。因此，对同一记录，候选与标称滤波具有相同的协方差递推和增益。两者预测均值作差，共同的控制输入抵消；发送时所用量测相差 $\beta_{k,t}$，未触发时使用同一先验量测预测值。于是 $\boldsymbol{\delta}_t=\boldsymbol{F}_t\boldsymbol{\delta}_{t-1}+\gamma_t\boldsymbol{K}_{1,t}\beta_{k,t}$。由零初始差与式（4）归纳即得结论。

正向递推将未知幅值 $b$ 从误差动态中分离出来，无需为每个幅值并行运行卡尔曼滤波器，也不要求 $\boldsymbol{F}_t$ 或 $\boldsymbol{A}$ 可逆。对应同一首次受偏置污染的发送时刻的候选发生时刻具有相同的响应与似然，可合并计算。

### 2.2　混合观测似然与概率可行参数集

为判断候选攻击能否解释历史记录，需要同时计算未触发的概率和接收特定量测的概率密度。对 $\theta=(k,b)$，记候选预测均值为 $\hat{\boldsymbol{x}}_t^{\theta,-}$。给定过去的历史观测序列，令
$$
\begin{aligned}
\nu_{\theta,t}&=\hat{y}_t^--\boldsymbol{C}\hat{\boldsymbol{x}}_t^{\theta,-},\\
\tilde y_{\theta,t}&=z_t-\beta_{k,t}-\boldsymbol{C}\hat{\boldsymbol{x}}_t^{\theta,-},\quad S_t=\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R .
\end{aligned}
$$

以 $\varphi_S$ 表示方差为 $S$ 的零均值高斯密度。触发指示变量与接收量测的混合条件分布为
$$
\begin{aligned}
p_{\theta,t}(0)&=\frac{\exp[-\nu_{\theta,t}^2/(2(S_t+1/Z))]}{\sqrt{1+ZS_t}},\\
p_{\theta,t}(1,z_t)&=\varphi_{S_t}(\tilde y_{\theta,t})g(\tilde y_{\theta,t}-\nu_{\theta,t}).
\end{aligned}\tag{5}
$$

这里 $p_{\theta,t}(1,z)$ 是发生发送且收到量测 $z$ 的联合密度。未触发概率与该密度在量测域上的积分之和为 1。令 $p_\theta^{(\tau)}$ 为截至 $\tau$ 的记录似然，$p_0^{(\tau)}$ 为无攻击似然。附录 A 构造归一化多模型加权参考分布 $q^{(\tau)}=p_0^{(\tau)}E_\tau$。给定 $0<\varepsilon<1$，在有限时域 $[0,T]$ 内各采样时刻 $\tau$ 保留满足 $p_\theta^{(\tau)}\ge\varepsilon q^{(\tau)}$ 的候选，等价于对数似然比 $\ln(p_\theta^{(\tau)}/p_0^{(\tau)})\ge h_\tau$，其中 $h_\tau=\ln(\varepsilon E_\tau)$。

记 $\ell_{k,t}(b)=\ln(p_{k,b}^{(t)}/p_0^{(t)})$，定义概率可行参数集 $\mathcal F_t=\{(k,b):\ell_{k,t}(b)\ge h_t\}$。这里以似然比衡量候选突变对观测的解释能力[28]，并利用跨时刻概率界[27]控制反复比较的误排除概率。

**引理2（有限时域概率可行参数集的覆盖保证）**　对每个固定真实参数 $\theta$ 及有限时域 $[0,T]$，定义同时覆盖事件 $\mathcal E_\theta$，则
$$
\mathcal E_\theta=\left\{\theta\in\bigcap_{\tau=0}^{T}\mathcal F_\tau\right\},\qquad
\Pr_\theta(\mathcal E_\theta)\ge 1-\varepsilon .
$$

证明　记 $D_\tau$ 为首次误排除发生在 $\tau$ 的事件。其上有 $p_\theta^{(\tau)}<\varepsilon q^{(\tau)}$。在 $D_\tau$ 上积分得 $P_\theta(D_\tau)\le\varepsilon Q_{\mathrm{ref}}(D_\tau)$。各时刻的参考分布来自同一归一化递推，首次排除事件两两互斥，对各 $\tau$ 求和即得 $\sum_\tau P_\theta(D_\tau)\le\varepsilon$。

这一多时刻联合概率界[27]控制反复更新过程中至少一次误排除真实参数的总概率，量测到达时刻集 $\mathcal{T}_{\mathrm{u}}=\{t\le T:\gamma_t=1\}$ 是全部采样时刻的观测自适应子集，因而各次收包更新共用同一个 $\varepsilon$。

**注2**　门限 $h_\tau=\ln(\varepsilon E_\tau)$ 由归一化多模型参考分布解析确定。参考分布随历史观测递推，因此无需以无攻击样本离线整定检测阈值。

### 2.3　补偿方向验证与偏置区间收紧

在量测到达时刻 $\tau$，考察 $k=0,\ldots,\tau$，偏置注入后首次发送时刻相同的假设具有相同似然与单位偏置响应。零偏差假设集合（包括未来发生的攻击）与无攻击情形一同考察。连续搜索对每个发生时刻覆盖完整先验 $[-b_{\max},b_{\max}]$，历史区间仅用于累积方向约束。首先，在发生时刻与幅值的离散网格上取最大对数似然比候选，将其非零估计偏差归一化，构造候选补偿方向 $\tilde{\boldsymbol{d}}$。对给定 $\zeta>0$，须在连续幅值区间上考察沿该方向偏差投影不足的候选参数
$$
\mathcal B_\tau(\tilde{\boldsymbol{d}},\zeta)
=\{(k,b):b\tilde{\boldsymbol{d}}^{\mathsf T}\boldsymbol{H}_{k,\tau}\le\zeta\}.
$$
连续判别覆盖了相邻网格点之间可能引起过补偿的幅值。无攻击以及攻击发生后尚无发送的候选具有零响应，亦计入判别。

其次，对固定 $k$，在假定偏置发生后的每个发送时刻 $s$，$b=z_s-\hat{y}_s^-$ 意味着候选原始量测等于先验量测预测值，发送概率 $g(0)=0$，与观测到的发送矛盾。趋近该幅值时，对数似然比趋于 $-\infty$。这些触发函数零点将幅值轴分成严格凹的光滑段（附录 A.2）。依据凹函数的一阶最优性条件[29]，比较端点值及子区间内唯一驻点的函数值（若该驻点存在）即可确定上界，判别只需其保守上界。若各段在 $\mathcal B_\tau$ 内的上界均严格低于 $h_\tau$，并且存在对数似然比高于 $h_\tau$ 的可行候选，则接受该方向与下界。

上述判据保证：概率可行参数在偏差空间中的像全部位于超平面 $\tilde{\boldsymbol d}^{\mathsf T}\boldsymbol{\delta}=\zeta$ 的正侧，且与原点分离。随着 $\zeta$ 增大，需要排除的候选只会增加。因此可在零与满足阈值的网格候选的最小投影之间二分搜索，采用搜索精度内已验证的最大安全投影下界。沿该方向更新幅值区间
$$
I_{k,\tau}=I_{k,\tau^-}\cap
\{b:b\tilde{\boldsymbol{d}}^{\mathsf T}\boldsymbol{H}_{k,\tau}\ge\zeta\} .\tag{6}
$$
剔除空区间后，将剩余发生时刻记入 $\mathcal K$。这些闭区间保存历次通过的线性约束，构成累计偏置幅值的可行幅值闭区间。

## 3　基于偏差不确定集的鲁棒补偿律与在线算法

### 3.1　偏差不确定集与极小极大限幅补偿

在历次更新均保留真实参数时，引理1将各个幅值区间映射为一条偏差线段。所有保留线段之并构成当前偏差不确定集
$$
\mathcal D_t=\bigcup_{k\in\mathcal K}\{b\boldsymbol H_{k,t}:L_k\le b\le U_k\}.
$$
固定最近一次通过验证的方向 $\boldsymbol d\ne\boldsymbol 0$，在输出限幅内选择补偿幅值，使最不利偏差下的条件均方误差改善量最大。由式（3）得
$$
\max_{0\le\lambda\le\delta_{\max}/\|\boldsymbol d\|_1}
\ \min_{\boldsymbol{\delta}\in\mathcal D_t}
\left(2\lambda\boldsymbol d^{\mathsf T}\boldsymbol{\delta}
-\lambda^2\|\boldsymbol d\|_2^2\right).
$$
因 $\lambda\ge0$，内层只需最小化偏差沿该方向的投影。投影对每条线段上的幅值为线性函数，由仿射目标在线段上的端点极值性[29]，最小值必在端点取得，即
$$
\begin{aligned}
q_{k,t}&=\boldsymbol{d}^{\mathsf T}\boldsymbol{H}_{k,t},\\
s_t&=\min_{k\in\mathcal K}\min\{L_kq_{k,t},U_kq_{k,t}\} .\end{aligned}\tag{7}
$$
在相邻两次成功更新之间，接收端保持方向 $\boldsymbol{d}$ 与各发生时刻的幅值区间。即使当前未触发，式（4）仍给出 $\boldsymbol{H}_{k,t}=\boldsymbol{F}_t\boldsymbol{H}_{k,t-1}$，偏差线段的端点随滤波动态移动。因此，接收端在每个采样时刻重算 $q_{k,t}$ 与 $s_t$。

取 $\boldsymbol{\delta}_t^{\mathrm{c}}=\lambda_t \boldsymbol{d}$。当 $s_t>0$，方向上的最坏条件均方误差改善下界为 $2\lambda_t s_t-\lambda_t^2\|\boldsymbol{d}\|_2^2$。在 $\|\boldsymbol{\delta}_t^{\mathrm{c}}\|_1\le \delta_{\max}$ 的限制下，补偿律为
$$
\lambda_t=\min\!\left\{\frac{s_t}{\|\boldsymbol{d}\|_2^2},\frac{\delta_{\max}}{\|\boldsymbol{d}\|_1}\right\},\qquad \hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\lambda_t \boldsymbol{d} .\tag{8}
$$

该下界是关于 $\lambda_t$ 的开口向下抛物线，在 $\lambda_t^*=s_t/\|\boldsymbol{d}\|_2^2$ 处达到峰值。等比例 $\ell_1$ 限幅使 $\lambda_t$ 留在单调递增区间 $(0,\lambda_t^*]$，保持补偿方向，并在真实偏差属于不确定集时保证当前条件均方误差严格下降。没有有效方向、候选区间为空或投影下界非正时，取 $\boldsymbol{\delta}_t^{\mathrm{c}}=\boldsymbol{0}$。

### 3.2　有限时域条件均方误差保证

下述结论将真实参数同时保留概率转化为逐时刻输出补偿的条件风险保证。

**定理1（有限时域条件均方误差安全保证）**　在假设1和假设2下，若接受的方向和下界满足第2.3节连续幅值判据，按算法1计算补偿，则对任意固定真实参数 $\theta$ 有以下结论。

（1）在有限时域 $[0,T]$ 内，
$$
\Pr_\theta\!\left\{J_t(\hat{\boldsymbol{x}}_t^{\mathrm{c}})\le J_t(\hat{\boldsymbol{x}}_t),\
\forall t\in\{0,\ldots,T\}\right\}\ge 1-\varepsilon .
$$

（2）在事件 $\mathcal E_\theta$ 上，每次非零补偿均严格改善当前条件均方误差，且
$$
\Delta_t\ge 2\lambda_t s_t-\lambda_t^2\|\boldsymbol d\|_2^2
\ge\lambda_t^2\|\boldsymbol d\|_2^2>0 .
$$

（3）无攻击（$b=0$）时，全时域内至少一次误补偿的概率至多为 $\varepsilon$。

证明　由引理2，$\Pr_\theta(\mathcal E_\theta)\ge1-\varepsilon$。在该事件上，真实幅值满足历次接受的约束，式（6）保留真实幅值。由引理1和式（7），$\boldsymbol d^{\mathsf T}\boldsymbol{\delta}_t\ge s_t$。非零补偿时将式（8）的 $\lambda_t\|\boldsymbol d\|_2^2\le s_t$ 代入式（3），得（2）。零补偿时两输出相同，故（1）成立。若 $b=0$，真实偏差为零，$\mathcal E_\theta$ 上不能取得正投影下界，故误补偿概率至多为 $\varepsilon$。

**注3**　上述保证针对给定历史观测序列的条件均方误差；一次仿真中的瞬时平方误差仍随随机后验残差波动。若状态分量量纲不同，可用预先确定的正对角尺度矩阵归一化状态与补偿量，再在归一化坐标下定义风险与限幅。

### 3.3　在线实现流程

**算法1　固定方向安全区间偏置补偿（SIBC）**

| 行 | 接收端运算 |
| --- | --- |
| 输入 | 系统与触发参数，偏置先验，风险概率上限 $\varepsilon$，限幅 $\delta_{\max}$ |
| 输出 | 补偿估计 $\hat{\boldsymbol{x}}_t^{\mathrm{c}}$ |
| 初始化 | 标称滤波初值，$E_{-1}=1$，$\boldsymbol H_{k,-1}=\boldsymbol 0$，$\boldsymbol d=\boldsymbol 0$，$\mathcal K=\varnothing$ |
| 1 | **for** $t=0,\ldots,T$ **do** |
| 2 | 　**阶段一　标称滤波与单位偏置响应递推** |
| 3 | 　读取 $(\hat y_t^-,\gamma_t,\gamma_t z_t)$，更新 $\hat{\boldsymbol{x}}_t$、增益和 $\boldsymbol F_t$ |
| 4 | 　首次启用前纳入 $k=t$；按式（4）更新 $\boldsymbol H_{k,t}$，递推 $\ell_{k,t}(b)$ 和 $E_t$ |
| 5 | 　**阶段二　量测到达时验证方向并收紧区间** |
| 6 | 　**if** $\gamma_t=1$ **then** |
| 7 | 　　计算 $h_t=\ln(\varepsilon E_t)$，由网格最大似然比候选构造方向 $\tilde{\boldsymbol d}$ |
| 8 | 　　按第2.3节连续幅值判据二分搜索安全投影下界 $\zeta>0$ |
| 9 | 　　**if** 判据通过 **then** 按式（6）计算各区间交集 |
| 10 | 　　　存在非空区间时，更新 $\boldsymbol d\leftarrow\tilde{\boldsymbol d}$、区间及 $\mathcal K$ |
| 11 | 　**阶段三　偏差不确定集端点投影与限幅补偿** |
| 12 | 　置 $\boldsymbol{\delta}_t^{\mathrm{c}}=\boldsymbol 0$ |
| 13 | 　**if** 方向有效、$\mathcal K\ne\varnothing$ 且本次交集未全空 **then** |
| 14 | 　　按式（7）计算 $s_t$；若 $s_t>0$，按式（8）取 $\boldsymbol{\delta}_t^{\mathrm{c}}=\lambda_t\boldsymbol d$ |
| 15 | 　**else** 保持零补偿 |
| 16 | 　输出 $\hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\boldsymbol{\delta}_t^{\mathrm{c}}$，计算下一时刻先验量测预测值 |
| 17 | **end for** |

注：缩进表示条件作用范围。未搜得新正下界时沿用既有方向与区间；若新交集全部为空，则本时刻输出标称估计，原约束留供后续使用。

按偏置发生后的首次发送时刻分组，已收到 $N_t$ 个数据包时，最多跟踪 $N_t$ 个受偏置影响的响应组及一个零偏差组。给定公共滤波增益，每个有效组的单位偏置响应递推需要 $O(n^2)$ 次运算，各组共用标称滤波；连续幅值搜索开销另计。

## 4　仿真验证与结果分析

### 4.1　仿真模型与对比方案

采用双容液位背景下的二维线性数值模型。两个状态分别表示相对于工作点的液位偏差，单位为 cm。传感器仅量测第一维液位，第二维通过动态耦合参与估计。采样周期 $T_s=1\text{ s}$，参数取
$$
\begin{aligned}
\boldsymbol{A}&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},&
\boldsymbol{B}&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix},\\
\boldsymbol{C}&=[1,0],&\boldsymbol{Q}&=0.0025\boldsymbol{I} .
\end{aligned}
$$

系统渐近稳定且可观。取 $R=0.02$、$Z=2$、$\hat{\boldsymbol{x}}_0^-=\boldsymbol{0}$ 和 $\boldsymbol{P}_0=0.25\boldsymbol{I}$。已知输入每 60 步在 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 之间切换。触发器以第一维液位的先验量测预测值为中心。

针对无攻击及四组恒定偏置开展 5000 次独立蒙特卡洛仿真。每次仿真运行 608 步，无攻击组 3000 次，偏置为 $+0.35,-0.35,+0.25,-0.25$ cm 的各组分别为 500 次。攻击自 $k=50$ 起叠加于已发送量测，双侧幅值先验为 $[-0.35,0.35]$ cm。无攻击及正、负大偏置组的平均发送率分别为 4.10%、5.52% 和 5.55%。

各方法读取同一历史观测。NOM[1] 给出无补偿基准。同频点补偿 PC[28] 借鉴广义似然比突变估计，在本实验中在每次收包时从所有候选发生时刻及 $\{\pm0.07,\pm0.14,\pm0.21,\pm0.28,\pm0.35\}$ cm 中选择对数似然比最大者。超过阈值则按所选偏置修正输出，否则归零；未触发时递推已有响应。阈值 9.9513 由另行生成的 10000 次无攻击仿真按 0.1% 经验误报率整定。AF[15] 借鉴状态与偏置联合估计，以零均值随机游走跟踪发生时刻未知的偏置，初始偏置方差和增量方差均为 $10^{-4}$。未触发时采用无偏置虚拟量测，发送时利用触发概率修正后验前两矩并作高斯近似。

SIBC 分别取 $\varepsilon=0.001$ 和 0.01，与 PC 同频更新。各方法均对输出修正量施加 $\ell_1$ 限幅，$\delta_{\max}=1$ cm。令 $\mathcal W=\{50,\ldots,561\}$，方法 $j$ 的单次窗口误差为
$$
\mathrm{MSE}_j=|\mathcal W|^{-1}\sum_{t\in\mathcal W}
\|\hat{\boldsymbol x}_{j,t}-\boldsymbol x_t\|_2^2 .
$$
估计精度以组内平均 MSE 及其相对 NOM 的降幅衡量；常态保真度以无攻击仿真中发生输出修正的比例衡量。攻击期安全性结合启用率与条件风险评价。用式（3）离线计算 $\Delta_t$，分别统计出现非零修正、至少一次 $\Delta_t<0$ 和 $\sum_{t\in\mathcal W}\Delta_t<0$ 的仿真次数。最大单步条件均方误差增量 $B_{\max}$ 为该组所有仿真及窗口时刻上 $[-\Delta_t]_+$ 的最大值。首次补偿等待时间只对已启用的仿真统计，从 $t=50$ 起计。

### 4.2　仿真结果与对比分析

正向大偏置下的一次仿真显示了取得可用补偿方向前的等待过程（图2）。偏置自 $t=50$ 开始叠加。观测不足以排除零偏差解释时，SIBC 保持标称输出；至 $t=241$ 首次获得严格为正的安全投影下界，并在当步施加补偿。

![](submission_evidence/packet_rt0_final/figures/errors.png){width="6.10in"}

**图2　正向大偏置下的液位估计误差、输出补偿与条件风险改善**
**Fig. 2　Level estimation errors, output correction and conditional risk reduction under positive bias**
注：(a)、(b) 分别给出两个液位分量的估计误差（估计值减真实值），蓝色阴影表示首次补偿后两种误差之差。(c) 底部短线表示触发发送。(d) 的 $\Delta_t$ 利用真实参数离线计算，理论改善下界为 $\underline{\Delta}_t=2\lambda_t s_t-\lambda_t^2\|\boldsymbol{d}\|_2^2$；零补偿时下界记为零。

在图2(d)的 367 个非零补偿时刻，真实条件改善量均超过正的理论改善下界。图2(a)、(b)的瞬时误差还受到后验残差影响。图3给出正、负大偏置下逐时刻的组平均误差。每组全部 500 次仿真均计入，曲线同时反映启动前的等待与启动后的补偿。以 $t=350$ 分段，后段（$351\le t\le561$）正、负组 SIBC 与 AF 的平均 MSE 分别相差 0.0006、0.0021 cm²，均明显小于 SIBC 相对 NOM 的改善。两法的全窗口精度差距主要形成于前段，与 SIBC 等待可验证方向后才启动补偿的机制一致。

**表1　窗口平均 MSE 及相对标称估计的降幅**
**Table 1　Window MSE and reduction relative to the nominal estimate**

| 偏置幅值 / cm | NOM [1] | PC [28] | AF [15] | SIBC ($\varepsilon=0.001$) | SIBC ($\varepsilon=0.01$) |
| --- | --- | --- | --- | --- | --- |
| 0 | 3.71 (0.00%) | 3.71 (0.00%) | 3.75 (−1.27%) | **3.71 (0.00%)** | 3.71 (0.00%*) |
| +0.35 | 5.99 (0.00%) | 4.17 (30.41%) | 4.53 (24.37%) | 5.06 (15.59%) | **4.89 (18.41%)** |
| −0.35 | 5.96 (0.00%) | 4.13 (30.63%) | 4.42 (25.82%) | 5.00 (16.03%) | **4.82 (19.05%)** |
| +0.25 | 4.67 (0.00%) | 4.02 (13.89%) | 3.87 (17.25%) | 4.45 (4.80%) | **4.36 (6.63%)** |
| −0.25 | 4.73 (0.00%) | 4.06 (14.16%) | 3.92 (17.16%) | 4.49 (5.15%) | **4.41 (6.89%)** |

注：各格依次列出窗口平均 MSE（单位 $10^{-2}$ cm²）及相对 NOM 的降幅。浅色列为 SIBC，粗体标出无攻击窗口零修正对应的结果及偏置组两档设置中降幅较大者。* 表示降幅绝对值小于 0.001%。

![](submission_evidence/packet_rt0_final/figures/means.png){width="6.10in"}

**图3　正、负大偏置下逐时刻平均平方估计误差**
**Fig. 3　Mean squared estimation error under positive and negative large biases**
注：每组含全部 500 次仿真。浅色细线为逐时刻均值，深色主线为 15 步居中滑动均值（窗口边缘取可用点），仅用于显示趋势；表1使用原始数据。

表1表明，同频 PC [28] 在大偏置下的平均精度最高，AF [15] 在中等偏置下的平均精度最高。PC 的阈值经无攻击样本整定，对攻击发生后的逐时刻条件风险缺少约束。AF 在无攻击时仍估计随机游走偏置，输出偏离标称条件均值。图4与表2表明，两种方法均可能产生单步条件均方误差恶化，而两档 SIBC 在偏置组的评价窗口内均未观察到此类增量。

放宽风险上限使 SIBC 更早获得共同有效的方向。$\varepsilon$ 从 0.001 增至 0.01 时，正、负大偏置组已启用仿真的首次补偿等待中位数分别由 235、231 步降至 200、190 步，平均精度收益约达 AF 的四分之三。两档设置在 2000 次偏置仿真的评价窗口内均未出现单步或累计条件均方误差增大。无攻击组按完整 608 步统计，两档设置分别有 1 次和 5 次误补偿；评价窗口与全时域的区别见表2注。

**表2　无攻击误补偿与攻击期条件风险对比**
**Table 2　False corrections without attacks and conditional risk under bias attacks**

| 方法 | 免离线整定 | 无攻击误补偿率 | 攻击启用率 | 攻击单步恶化率 | 攻击累计恶化率 | $B_{\max}$ / cm² |
| --- | --- | --- | --- | --- | --- | --- |
| PC [28] | × | 0.00% | 99.6% | 8.7% | 1.7% | 0.3479 |
| AF [15] | ✓ | 100.0% | 100.0% | 91.9% | 4.6% | 1.1000 |
| SIBC ($\varepsilon=0.001$) | **✓** | **0.00%** | 92.0% | **0.0%** | **0.0%** | **0.0000** |
| SIBC ($\varepsilon=0.01$) | **✓** | 0.17% | 96.1% | **0.0%** | **0.0%** | **0.0000** |

注：统计窗口为 $t=50,\ldots,561$；无攻击组 3000 次，偏置组合计 2000 次。$B_{\max}$ 为偏置组最大单步增量。浅色行为 SIBC，粗体标出免整定和实测零值。$\varepsilon=0.001$ 时，全时域 608 步内仅有 1/3000 次误补偿，始于 $t=600$。

![](submission_evidence/packet_rt0_final/figures/risk.png){width="6.10in"}

**图4　无攻击误补偿率与攻击期单步条件均方误差恶化**
**Fig. 4　False corrections without attacks and single-step conditional MSE increases under attacks**
注：(a) 两项比例的分母分别为 3000 和 2000。(b) 显示偏置组的最坏单步条件增量，水平线为正、负大偏置组 NOM 窗口平均 MSE 的均值，仅作量级参照。

$\varepsilon=0.01$ 时，未触发时刻与收包更新时刻的平均在线耗时分别为 0.021 和 0.226 ms。两者均低于本模型的 1 s 采样周期。

## 5　结论

对触发后注入的未知恒定偏置，SIBC 在量测到达时辨识各候选发生时刻的幅值区间，随后沿最近验证的方向计算最坏情况下的最优限幅补偿。对任一固定真实参数，满足第 2.3 节连续幅值判据时，以至少 $1-\varepsilon$ 的概率，有限时域 $[0,T]$ 内各次非零补偿均严格降低当前条件均方误差。双容液位仿真中，放宽风险上限缩短了首次补偿等待时间，提升了大偏置下的窗口平均精度，同时增加了无攻击时的误补偿次数。时变偏置、触发前量测篡改及估计输出参与闭环控制时的性能仍有待研究。

### 附录 A.1　多模型参考预测分布的构造与归一化

记当前记录为 $O_t$。将无攻击条件分布 $p_{0,t}$ 与六个自初始时刻起持续施加固定偏置的条件分布 $p_{j,t}$ 作依赖历史观测的加权混合，参考幅值取 $\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}$。令 $\omega_{-1}=1$、$\omega_t=1/(t+2)$ 为无攻击模型保留的基础权重。每步新分配给参考模型的权重为 $\eta_t=\omega_{t-1}-\omega_t=1/[(t+1)(t+2)]$。取 $M_{j,-1}=0$、$E_{-1}=1$，按下式递推：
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
各系数非负，且每个模型的未触发概率与发送密度积分之和为 1。故该混合分布的总概率等于权重之和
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

固定候选发生时刻 $k$。由引理1，式（5）的预测偏移 $\nu_{\theta,s}$ 与候选新息 $\tilde y_{\theta,s}$ 均为幅值 $b$ 的仿射函数。记 $\mathcal S=\{s:k\le s\le\tau,\ \gamma_s=1\}$。取对数并减去无攻击对数似然，将高斯平方项展开，有
$$
\begin{aligned}
\ell_{k,\tau}(b)={}&\alpha_{k,\tau}b-\tfrac12\kappa_{k,\tau}b^2\\
&+\sum_{s\in\mathcal S}\ln\frac{g(z_s-\hat{y}_s^--b)}{g(z_s-\hat{y}_s^-)} .
\end{aligned}
$$
常数项因 $\ell_{k,\tau}(0)=0$ 抵消。$\kappa_{k,\tau}$ 为各仿射项斜率平方除以相应方差之和，故高斯项的二阶导数为 $-\kappa_{k,\tau}\le0$。

对 $s\in\mathcal S$，令 $r=z_s-\hat{y}_s^--b\ne0$、$h=Zr^2/2>0$。对 $r$ 求导有 $h'=Zr$、$h''=Z$。由链式法则与商法则，
$$
\begin{aligned}
(\ln g)'(r)&=\frac{e^{-h}h'}{1-e^{-h}}=\frac{Zr}{e^h-1},\\
(\ln g)''(r)&=\frac{Z(e^h-1)-(Zr)^2 e^h}{(e^h-1)^2}\\
&=Z\frac{e^h(1-2h)-1}{(e^h-1)^2}.
\end{aligned}
$$
记 $\psi(h)=e^h(1-2h)-1$，则 $\psi(0)=0$ 且 $\psi'(h)=-e^h(1+2h)<0$，故 $(\ln g)''(r)<0$。又因 $\mathrm{d}r/\mathrm{d}b=-1$、$\mathrm d^2r/\mathrm db^2=0$，关于 $b$ 的二阶导数同样严格为负。若攻击发生后至少发送一次，叠加高斯项的非正曲率，即得相邻零点之间的对数似然严格凹。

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

[28]	WILLSKY A S, JONES H L. A generalized likelihood ratio approach to the detection and estimation of jumps in linear systems[J]. IEEE Transactions on Automatic Control, 1976, 21(1): 108–112. DOI: 10.1109/TAC.1976.1101146.

[29]	BOYD S, VANDENBERGHE L. Convex Optimization[M]. Cambridge: Cambridge University Press, 2004.

## Interval Bias Compensation for Stochastic Event-Triggered Remote Estimation

**Abstract:**　Safe interval bias compensation (SIBC) addresses constant measurement bias of unknown onset and magnitude after stochastic event triggering. The nominal estimation bias equals the bias magnitude times a recursively updated unit response. At packet arrivals, a sequential likelihood ratio and piecewise concavity of the log likelihood certify a direction and tighten a magnitude interval for each candidate onset without offline threshold tuning. Between successful updates, the direction stays fixed. The interval endpoints yield a closed-form $\ell_1$-bounded correction maximizing the worst-case conditional mean-square error (MSE) improvement along this direction. For each fixed true parameter, if the accepted bounds satisfy the continuous-magnitude criterion, every nonzero correction strictly reduces the current conditional MSE with probability at least $1-\varepsilon$ jointly over $[0,T]$. In 5,000 two-tank simulations, SIBC at $\varepsilon=0.01$ reduced window MSE by 18.41% and 19.05% for biases of +0.35 and −0.35 cm. Point compensation and augmented filtering both produced single-step conditional MSE increases. SIBC produced no single-step or cumulative increases within the evaluation windows of the 2,000 biased runs and applied false corrections in five of the 3,000 full-length attack-free runs.

**Key words:**　stochastic event triggering; remote state estimation; constant bias; interval compensation; conditional mean-square error
