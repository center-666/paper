# 随机事件触发远程状态估计中的恒定偏置攻击补偿

**摘要**　随机事件触发远程状态估计中，上行量测间歇到达，恒定偏置攻击的起始时刻与幅值难以同时确定。本文提出安全区间偏置补偿方法（SIBC）。接收端递推单位偏置响应，利用可信触发标志和接收量测的联合似然在线检验补偿方向，更新各候选起点的攻击幅值区间，无需无攻击样本离线标定门限。估计偏差沿给定方向的最小投影给出可补偿的充要条件，并确定使最坏情形改善量最大的限幅补偿幅值。在模型准确、触发标志与下行预测可信且连续幅值检验有效时，对任一固定真实攻击参数，以至少 $1-\varepsilon$ 的概率保证有限时域内各时刻的条件均方误差（MSE）不高于标称估计，且每次非零补偿均使其严格降低。双容液位仿真中，$\varepsilon=0.01$ 时，在 $Z=2$ 和 $4\,\mathrm{cm}^{-2}$ 下，SIBC 使攻击后 512 s 的平均 MSE 分别降低 15.3% 和 26.5%。每档 8 000 次固定起点仿真的 2 000 s 全程均未观察到瞬时条件 MSE 增大；随机起点对照中，区间补偿减轻了小幅值攻击下的过量修正。

**关键词**　随机事件触发；远程状态估计；虚假数据注入攻击；区间补偿；条件均方误差

**中图分类号**　TP273　　　　　**文献标志码**　A

## 0　引言

在化工过程监测和智能电网中，无线传感器需在带宽与能耗约束下向远端估计器传输量测。当量测接近预测值时，上传量测带来的估计修正通常较小。高斯型随机事件触发机制使发送概率随新息幅值增大，同时允许接收端利用未触发信息，在线性高斯条件下保持卡尔曼滤波递推结构[1]。相关研究还考察了新息量化、多传感器调度、非线性估计和后验信息的利用[2–5]。

开放的通信网络使远程状态估计面临虚假数据注入等安全威胁。已有研究分别考虑了统计隐蔽性约束下的欺诈攻击[6]和基于水印的攻击检测方法[7]，并针对随机事件触发机制研究了攻击策略、估计误差演化及相应的防护措施[8–14]。检测到异常后，接收端仍需确定如何修正当前的状态估计。以恒定偏置攻击为例，攻击者自某一时刻起，在量测传输过程中持续注入恒定偏置。受攻击量测参与滤波更新后，会通过滤波增益引入状态估计偏差，即使后续时刻没有新的量测到达，已有的估计偏差仍会随滤波过程发生变化。因此，即使攻击幅值保持恒定，各时刻所需的补偿量也可能不同。

在传感器依据原始量测作出触发决定、攻击者仅能篡改上行量测的情况下，当次触发标志仍反映原始量测与预测值之间的关系，接收端可结合可信触发标志和接收量测，判断候选攻击参数与历史观测序列是否相符。此外，受攻击量测更新远端估计后，还可能使反馈给传感器的先验量测预测值发生偏移，进而改变后续时刻的触发概率。后续未触发信息同样可为攻击幅值的辨识提供依据。

递推偏置滤波可在线估计未知偏置[15]，广义似然比方法可检测突变并估计突变参数[16]。在量化通信和切换观测下，编码信息及篡改过程的转移规律可用于攻击辨识与补偿[17–21]。多源时空关联[22–23]、间歇认证[24]和状态约束[25]可还约束估计误差，集员融合给出误差的概率椭球界[26]，节点间残差交换则利用邻居信息修正估计[27]。单传感器缺少空间冗余，当间歇观测仍与多组攻击参数相符时，按一组参数修正可能增大其余参数下的估计误差。

在随机事件触发机制下，相邻两次量测传输可能相隔多个采样周期，有限的历史观测序列往往难以唯一确定攻击起始时刻及幅值。然而，攻击参数的唯一辨识并非实施有效补偿的必要条件。例如，当攻击始于相邻两次量测传输之间时，对于相同的攻击幅值，不同的攻击起始时刻可能产生相同的状态估计偏差，即使不同攻击参数对应的估计偏差存在差异，只要能够确定一个共同的补偿方向并合理限制补偿量，仍有可能改善各候选攻击参数下的估计性能。因此，在攻击参数尚未唯一确定时，如何利用可信触发信息判断补偿的可行性，并确定具有估计性能保证的补偿量，是本文研究的主要问题。

本文从两个方面研究这一问题。（1）按首个受攻击量测的发送序号合并候选起点，建立状态估计偏差的递推关系，利用可信触发信息与接收量测在线检验方向、更新攻击幅值区间。（2）根据给定方向上的最小投影确定可补偿条件和最优限幅补偿幅值，结合参数保留概率界[28,29]，建立有限时域条件均方误差的概率保证。

## 1　系统模型与问题描述

### 1.1　随机事件触发系统与攻击模型

考虑离散时间线性系统

$$
\begin{matrix}
\mathbf{x}_{t + 1} & = \mathbf{A}\mathbf{x}_{t} + \mathbf{B}\mathbf{u}_{t} + \mathbf{w}_{t}, \\
y_{t} & = \mathbf{C}\mathbf{x}_{t} + v_{t}.
\end{matrix}\tag{1}
$$

其中，$\mathbf{x}_{t} \in \mathbb{R}^{n}$ 为系统状态，$\mathbf{u}_{t}$ 为预先给定或由历史观测信息确定的已知控制输入，$y_{t}$ 为标量量测。系统矩阵已知，$\left( \mathbf{A},\mathbf{C} \right)$ 可观。

**假设 1**　$\mathbf{x}_{0} \sim \mathcal{N}\left( \mathbf{m}_{0},\mathbf{P}_{0} \right)$。过程噪声 $\mathbf{w}_{t}$ 与量测噪声 $v_{t}$ 为相互独立的零均值高斯白噪声，均与初态独立。协方差分别为 $\mathbf{Q}$ 和 $R$，其中 $\mathbf{P}_{0} \succ 0$，$\mathbf{Q}\succeq\mathbf{0}$，$R > 0$。

在时刻 $t$，接收端将先验量测预测值 ${\widehat{y}}_{t}^{-} = \mathbf{C}{\widehat{\mathbf{x}}}_{t}^{-}$ 反馈给传感器。传感器以概率 [1]

$$
g\left( y_{t} - {\widehat{y}}_{t}^{-} \right) = 1 - \exp\left\lbrack - Z\left( y_{t} - {\widehat{y}}_{t}^{-} \right)^{2}/2 \right\rbrack\tag{2}
$$

发送量测。这里 $Z > 0$ 为触发参数。记发送为 $\gamma_{t} = 1$，未触发为 $\gamma_{t} = 0$。各时刻触发所用的随机数相互独立，并与初态及噪声独立。

**假设 2**　收发端采用同一时钟基准，触发标志、时间戳和下行预测值可信，已发送的量测均能到达。攻击者只能在发送决定作出后改写上行量测值。

本文针对既有过程监测系统中触发模块、时隙记录与下行预测具备基础完整性保护，而触发后上行量测转发或处理环节易遭偏置篡改的场景。所提方法作为远端监测输出的附加保护层，不替代底层通信认证机制。

设攻击从未知时刻 $k$ 开始，持续至观测结束。对每次发送的量测，接收端在 $t < k$ 时收到 $z_{t} = y_{t}$，在 $t \geq k$ 时收到 $z_{t} = y_{t} + b$。未知常数 $b$ 满足 $|b| \leq b_{\max}$，其中 $b_{\max} > 0$ 已知。取 $b = 0$ 表示无攻击。

![](figures/fig1_system.png)

**图 1　事件触发下的量测传输、标称滤波与输出补偿**\
Fig. 1 Measurement transmission, nominal filtering and output compensation

### 1.2　标称滤波器与输出补偿结构

标称滤波器（NOM）按无攻击模型估计。观测信息集 $\mathcal{H}_t$ 包含截至时刻 $t$ 的先验量测预测值、可信触发标志及已接收量测。

取 $\left( {\widehat{\mathbf{x}}}_{0}^{-},\mathbf{P}_{0}^{-} \right) = \left( \mathbf{m}_{0},\mathbf{P}_{0} \right)$。当 $t \geq 1$ 时，标称滤波器按下式预测

$$\begin{matrix}
{\widehat{\mathbf{x}}}_{t}^{-} & = \mathbf{A}{\widehat{\mathbf{x}}}_{t - 1} + \mathbf{B}\mathbf{u}_{t - 1}, \\
\mathbf{P}_{t}^{-} & = \mathbf{A}\mathbf{P}_{t - 1}\mathbf{A}^{\mathsf{T}} + \mathbf{Q}.
\end{matrix}$$

收到量测时取 $R_1=R$，未触发时以共享预测值作等效量测，取 $R_0=R+1/Z$ [1]。更新式中仅在 $\gamma_t=1$ 时计算接收新息，$\gamma_t=0$ 时修正项取零。

$$\begin{matrix}
\mathbf{K}_{t} & = \frac{\mathbf{P}_{t}^{-}\mathbf{C}^{\mathsf{T}}}{\mathbf{C}\mathbf{P}_{t}^{-}\mathbf{C}^{\mathsf{T}} + R_{\gamma_{t}}}, \\
{\widehat{\mathbf{x}}}_{t} & = {\widehat{\mathbf{x}}}_{t}^{-} + \gamma_t\mathbf{K}_{t}\left( z_t - {\widehat{y}}_{t}^{-} \right), \\
\mathbf{P}_{t} & = \left( \mathbf{I} - \mathbf{K}_{t}\mathbf{C} \right)\mathbf{P}_{t}^{-}.
\end{matrix}$$

未触发时，标称新息为零，${\widehat{\mathbf{x}}}_{t} = {\widehat{\mathbf{x}}}_{t}^{-}$，但估计误差协方差仍需更新。记标称量测预测方差为 $S_t=\mathbf{C}\mathbf{P}_t^-\mathbf{C}^{\mathsf T}+R$。

输出补偿器根据 $\mathcal{H}_t$ 计算补偿量 $\mathbf{a}_t$，远端估计输出为

$$
\begin{gathered}\hat{\mathbf{x}}_t^c=\hat{\mathbf{x}}_t-\mathbf{a}_t,\\ \|\mathbf{a}_t\|_1\le a_{\max}.\end{gathered}\tag{3}
$$

式（3）中 $a_{\max}>0$ 为输出限幅，标称滤波器与补偿器并行使用同一观测信息集（图 1）。补偿结果仅用于监测，状态预测和传感器触发仍由标称估计决定。

### 1.3　状态估计补偿问题

接收端只能根据当前及历史观测信息 $\mathcal{H}_t$ 决定是否补偿。条件均方误差对给定观测信息下的状态后验分布取平均，可将补偿决策本身的影响与单次噪声实现引起的波动区分开来。设真实攻击参数为 $\theta = (k,b)$，用条件均方误差衡量估计值 $\boldsymbol{\xi}$ 的精度，

$$J_{t}\left( \boldsymbol{\xi} \right) = \mathbb{E}_{\theta}\left\lbrack \Vert \boldsymbol{\xi} - \mathbf{x}_{t} \Vert_{2}^{2} \mid \mathcal{H}_{t} \right\rbrack.$$

定义 $\Delta_t=J_t(\hat{\mathbf x}_t)-J_t(\hat{\mathbf x}_t^{\mathrm c})$。$\Delta_t>0$ 表示补偿改善估计性能，$\Delta_t<0$ 表示补偿后性能退化。本文要求在预设概率 $1-\varepsilon$ 下，有限时域内各采样时刻均有 $\Delta_t\geq0$，且非零补偿满足 $\Delta_t>0$。

## 2　估计偏差分析与输出补偿律设计

### 2.1　输出补偿对估计性能的影响

定义标称估计误差与补偿后估计误差为 $\boldsymbol{e}_t=\hat{\boldsymbol{x}}_t-\boldsymbol{x}_t$ 和 $\boldsymbol{e}_t^{\mathrm c}=\boldsymbol{e}_t-\boldsymbol{a}_t$。由于补偿量 $\boldsymbol{a}_t$ 由观测信息集 $\mathcal{H}_t$ 确定，给定 $\mathcal{H}_t$ 后它是已知量。因而条件均方误差改善量可写为

$$
\begin{aligned}
\Delta_t &= J_t(\hat{\boldsymbol{x}}_t)-J_t(\hat{\boldsymbol{x}}_t^{\mathrm c})\\
&=\mathbb{E}_\theta[\|\boldsymbol{e}_t\|_2^2-\|\boldsymbol{e}_t-\boldsymbol{a}_t\|_2^2\mid\mathcal{H}_t]\\
&=2\boldsymbol{a}_t^{\mathsf T}\mathbb{E}_\theta[\boldsymbol{e}_t\mid\mathcal{H}_t]-\|\boldsymbol{a}_t\|_2^2\\
&=2\boldsymbol{a}_t^{\mathsf T}\boldsymbol{\delta}_t-\|\boldsymbol{a}_t\|_2^2.
\end{aligned}\tag{4}
$$

记条件估计偏差为 $\boldsymbol{\delta}_t=\mathbb{E}_\theta[\boldsymbol{e}_t\mid\mathcal{H}_t]=\hat{\boldsymbol{x}}_t-\hat{\boldsymbol{x}}_t^\theta$。取单位补偿方向 $\|\boldsymbol{d}\|_2=1$，令 $\boldsymbol{a}_t=\lambda\boldsymbol{d}$，其中 $\lambda\geq0$。式（4）可化为

$$\Delta_t=\lambda(2\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t-\lambda).$$

其中 $2\lambda\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t$ 表示补偿方向上的估计偏差收益，$\lambda^2$ 表示修正量自身带来的误差代价。若 $\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t\leq0$，沿该方向补偿不能改善条件均方误差；补偿幅值超过 $2\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t$ 也会造成过量修正。因此，只需确定估计偏差沿给定方向的正投影下界，即可设计具有性能改善保证的补偿幅值。

### 2.2　恒定偏置攻击下的估计偏差递推

若采样时刻 $t=10,11,12$ 均未触发且 $t=13$ 发送，则在 $t=10$ 与 $t=12$ 开始的同幅值攻击影响同一首个量测，具有相同的估计偏差与观测似然，故可合并这两个候选起点。

记截至当前时刻共发送 $n_{t}$ 次，用 $j$ 表示首个受攻击量测的发送序号，$t_{j}$ 表示其发送时刻。每当新量测到达，接收端就增加一个候选序号。对尚未影响任何一次发送的攻击，当前偏差为零。

**引理 1（恒定偏置攻击下的估计偏差递推关系）**　在假设 1、2 下，令 $\mathbf F_t=(\mathbf I-\mathbf K_t\mathbf C)\mathbf A$。自首个受攻击量测到达时刻 $t_j$ 起，估计偏差和单位偏置响应满足

$$
\begin{aligned}
\boldsymbol{\delta}_t &= \mathbf F_t\boldsymbol{\delta}_{t-1}+\gamma_t\mathbf K_t b,\\
\mathbf G_{j,t} &= \mathbf F_t\mathbf G_{j,t-1}+\gamma_t\mathbf K_t,\\
\boldsymbol{\delta}_t &= b\mathbf G_{j,t}.
\end{aligned}\tag{5}
$$

初值为 $\boldsymbol{\delta}_{t_j-1}=\mathbf G_{j,t_j-1}=\mathbf 0$。

**证明**　将标称滤波与已知真实参数时的滤波进行比较。两者依据同一历史观测序列作预测，使用相同的输入。记两者的先验估计之差为 $\boldsymbol{\delta}_{t}^{-}$，则 $\boldsymbol{\delta}_{0}^{-} = \mathbf{0}$，此后 $\boldsymbol{\delta}_{t}^{-} = \mathbf{A}\boldsymbol{\delta}_{t - 1}$。

若收到量测，已知参数时可由 $z_{t} - b$ 还原原始量测。给定原始量测后，发送决定不再提供额外的状态信息。两种滤波的量测更新相减，得

$$\boldsymbol{\delta}_{t} = \left( \mathbf{I} - \mathbf{K}_{t}\mathbf{C} \right)\boldsymbol{\delta}_{t}^{-} + \mathbf{K}_{t}b.$$

若未触发，两者均以共享预测值作等效量测。标称滤波的新息为零，已知参数时的等效新息为 $\mathbf{C}\boldsymbol{\delta}_{t}^{-}$，故

$$\boldsymbol{\delta}_{t} = \boldsymbol{\delta}_{t}^{-} - \mathbf{K}_{t}\mathbf{C}\boldsymbol{\delta}_{t}^{-}.$$

给定同一触发标志，两种滤波器采用相同的量测或等效量测噪声方差，故协方差递推和滤波增益相同。合并两式得到偏差递推关系；令 $b=1$ 并由零初值归纳，即得式（5）。

未触发时，已有偏差随 $\mathbf F_t$ 传播。收到量测时，当前偏置还通过 $\mathbf K_t b$ 进入估计，故恒定偏置所需的补偿量随时间变化。

### 2.3　不确定攻击参数下的可补偿条件与补偿律

设补偿方向为 $\mathbf{d}$，保留的发送序号组成集合 $\mathcal{J}$。每个序号 $j$ 对应一个攻击幅值区间 $\left\lbrack L_{j},U_{j} \right\rbrack$。

给定补偿方向后，需在输出限幅内选择补偿幅值，使所有保留攻击参数下的最小条件均方误差改善量最大。记 $\lambda_{\max}=a_{\max}/\|\mathbf d\|_1$，需求解

$$\max_{0\leq\lambda\leq\lambda_{\max}}\min_{\substack{j\in\mathcal J\\b\in[L_j,U_j]}}\{2\lambda b\mathbf d^{\mathsf T}\mathbf G_{j,t}-\lambda^2\}.\tag{6}
$$

令 $q_{j,t} = \mathbf{d}^{\mathsf{T}}\mathbf{G}_{j,t}$。固定序号 $j$ 后，偏差在该方向上的投影为 $bq_{j,t}$。它是幅值 $b$ 的线性函数，最小值必在区间端点取得。再对所有保留序号取最小值，得

$$
s_{t} = \min_{j \in \mathcal{J}}\min\{ L_{j}q_{j,t},U_{j}q_{j,t}\}.\tag{7}
$$

由区间端点计算的最小投影可将式（6）的目标函数化为 $2\lambda s_t-\lambda^2$。

未触发时，方向和幅值区间不变，但 $\mathbf{G}_{j,t} = \mathbf{F}_{t}\mathbf{G}_{j,t - 1}$。因此，未收到量测也要重算 $s_{t}$。

**命题 1（可补偿条件与最优限幅补偿律）**　给定单位方向 $\mathbf{d}$ 和非空的保留区间集合。存在使各区间内所有参数对应的条件均方误差均严格减小的正补偿幅值，当且仅当 $s_{t} > 0$。此时满足限幅约束的有效补偿幅值为

$$0 < \lambda < 2s_{t},\quad\quad\lambda \leq \lambda_{\max} = \frac{a_{\max}}{\Vert \mathbf{d} \Vert_{1}}.$$

在这些补偿幅值中，使最坏情形下的条件均方误差下降最多的补偿幅值为

$$
\lambda_{t} = \min\{ s_{t},\lambda_{\max}\}.\tag{8}
$$

据此，$s_t>0$ 时取 $\mathbf a_t=\min\{s_t,\lambda_{\max}\}\mathbf d$；$s_t\leq0$ 时取 $\mathbf a_t=\mathbf 0$。式（8）的最优性针对给定方向与当前保留区间，不表示它是对所有补偿方向的全局最优解。

**证明**　由式（4）和（7），对任意 $\lambda \geq 0$，所有保留区间上条件均方误差的最小改善量为

$$
\lambda\left( 2s_{t} - \lambda \right) = s_{t}^{2} - \left( \lambda - s_{t} \right)^{2}.\tag{9}
$$

当且仅当 $0 < \lambda < 2s_{t}$ 时，上式为正。再由式（3）得到限幅条件。由等号右端可知，补偿幅值越接近 $s_{t}$，最小改善量越大，故得式（8）。

若限幅不起作用，接收端沿给定方向恰好减去各候选偏差共有的最小分量。此时，投影最小的偏差在该方向上的分量被抵消，其余偏差在该方向上的分量仍为非负。

## 3　基于事件触发信息的补偿器设计与性能分析

第 2.3 节已说明，给定方向和幅值区间即可计算限幅补偿量。本节根据可信触发标志和接收量测更新这些信息。联合似然用于约束候选攻击参数。

### 3.1　基于事件触发信息的攻击参数约束

若收到的量测 $z_t$ 已叠加偏置 $b$，原始量测为 $z_t-b$。当 $z_t-b=\hat y_t^-$ 时，式（2）的发送概率为零，与本次已发生发送矛盾，因此发送量测可排除相应候选幅值。

记 $\ell_{j,t}(b)$ 为候选参数 $(j,b)$ 相对无攻击模型的观测对数似然比。发送时计入触发与接收量测的联合密度；未触发时，令 $r_{j,t}=\mathbf C\mathbf A\mathbf G_{j,t-1}$，对数似然比增量为 $-b^2r_{j,t}^2/[2(S_t+1/Z)]$。预测偏移 $br_{j,t}$ 的绝对值越大，未触发的概率越低。因此连续未触发信息可约束攻击幅值大小，但仅凭该项无法区分正负。推导见附录 A。

为在连续监测中控制多次检验的总误排除概率，观测开始前在 $[-b_{\max},b_{\max}]$ 上选定 $M$ 个参考幅值节点 $b_r$ 与归一化非负权重 $w_r$，其中 $\sum_{r=1}^{M}w_r=1$。对发送序号 $j\geq1$ 取 $\pi_j=4/[(j+3)(j+4)]$，据此计算在线参考似然比及动态门限

$$
\begin{aligned}
E_t &= \frac{4}{n_t+4} + \sum_{j=1}^{n_t}\pi_j \\
&\qquad \times \sum_{r=1}^{M} w_r \exp[\ell_{j,t}(b_r)],\\
h_t &= \ln(\varepsilon E_t), \qquad 0<\varepsilon<1.
\end{aligned}\tag{10}
$$

其中首项 $4/(n_t+4)=\sum_{j>n_t}\pi_j$ 对应首个受攻击量测尚未到达的参考权重，后一项为已到达发送序号的加权似然和。权重按 $O(j^{-2})$ 衰减，以兼顾早发攻击响应与晚发攻击的对数级权重代价；它只用于构造在线参考基准，不表示真实攻击服从该分布。称满足

$$
\ell_{j,t}(b) \geq h_{t}\tag{11}
$$

的参数在当前时刻可行。门限随观测信息在线更新，真实参数的有限时域保留概率见附录 A。无攻击时对应的对数似然比恒为零，故 $h_{t} \leq 0$ 时，现有观测信息尚不能排除估计偏差为零的情形。

### 3.2　补偿方向的确定与攻击幅值区间更新

**确定候选补偿方向。**　量测到达且 $h_t>0$ 时，在已到达的发送序号和预设幅值中选取对数似然比最大者 $(\widehat j,\widehat b)$。最大似然估计给出候选偏差，但其方向能否改善其余可行攻击参数下的估计性能仍需检验。令 $\widehat{\boldsymbol{\delta}}_t=\widehat b\boldsymbol{G}_{\widehat j,t}$。当网格最大对数似然比超过门限且候选偏差非零时，取

$$
\tilde{\boldsymbol{d}} = \widehat{\boldsymbol{\delta}}_t/\|\widehat{\boldsymbol{\delta}}_t\|_2.\tag{12}
$$

**检验补偿方向的有效性。**　令 $q_j=\tilde{\boldsymbol{d}}^{\mathsf T}\boldsymbol G_{j,t}$。方向检验要求所有可行候选参数均满足 $bq_j>\zeta>0$。直接求解全部可行参数的连续边界计算复杂，因此只检查投影不超过 $\zeta$ 的候选幅值，判断它们是否均不满足似然门限。这些幅值若都不满足似然门限，就能确认所有可行参数的投影均大于 $\zeta$。对每个已到达的发送序号检验

$$
\max_{\substack{|b|\le b_{\max}\\bq_j\le\zeta}}\ell_{j,t}(b)<h_t,\quad j=1,\ldots,n_t.\tag{13}
$$

式（13）成立时，任何投影不超过 $\zeta$ 的参数都不满足式（11）。若某序号的待检幅值集合为空，该序号自动满足检验。因此，只需检验各序号下的一段连续幅值，无需求出全部可行参数。随着 $\zeta$ 增大，待检区间不会缩小，故可用二分法求取通过检验的正下界，见附录 B。

**更新攻击幅值区间。**　首次确认正下界时，令各候选序号的初始区间为 $I_{j} = \left\lbrack - b_{\max},b_{\max} \right\rbrack$。为便于保存端点，将已确认的严格不等式放宽为非严格不等式，取

$$
I_j \leftarrow I_j \cap \{ b:bq_{j} \geq \zeta\}.\tag{14}
$$

若 $q_{j} > 0$，将下限改为 $\max\{ L_{j},\zeta/q_{j}\}$。若 $q_{j} < 0$，将上限改为 $\min\{ U_{j},\zeta/q_{j}\}$。若 $q_{j} = 0$ 或新下限大于新上限，交集为空。

首次确认正下界时，因 $h_{t} > 0$，已排除尚无量测受攻击的情形。此后式（14）只收紧已有区间，式（13）仍检验所有已到达的序号。恒定攻击幅值须满足历次确认的约束，故端点在后续采样时刻持续沿用。量测到达时用正下界 $\zeta$ 检验方向，每个采样时刻用保存的区间和当前单位响应重算 $s_t$。

### 3.3　补偿器的递推实现

**算法 1　安全区间偏置补偿器（SIBC）**

**初始化**　标称滤波器按第 1 节初始化。初始时无补偿方向和幅值区间。

**1）　标称滤波与偏差响应递推（各采样时刻）。**　更新标称估计。若收到量测，增加一个候选发送序号，其前一时刻的响应和对数似然比置零。对各序号，先用前一时刻的响应累加对数似然比，再按式（5）更新单位偏置响应。

**2）　方向与区间更新（量测到达时）。**　若 $h_{t} > 0$，按式（12）选方向，用式（13）检验投影下界。检验通过且式（14）有非空交集时，保存新方向和全部非空区间，当前时刻即可使用。

**3）　输出补偿（各采样时刻）。**　有可用区间时，按式（7）、（8）求补偿幅值，取 $\mathbf{a}_{t} = \lambda_{t}\mathbf{d}$，否则取零。输出 ${\widehat{\mathbf{x}}}_{t} - \mathbf{a}_{t}$。下一时刻的预测仍使用标称估计 ${\widehat{\mathbf{x}}}_{t}$。

**注**　未触发或未确认新下界时，沿用已有方向和区间。若式（14）中的交集全部为空，保留原方向和区间，仅当前时刻暂停补偿。

### 3.4　补偿性能分析

命题 1 对保留区间内的参数成立。为将这一结论用于真实攻击，需要说明经过多次更新后，真实幅值仍在相应的区间内。

**定理 1（有限时域补偿性能）**　在假设 1、2 下，采用式（10）的在线门限，且每次更新时式（13）均在连续幅值范围内成立。对任一固定攻击参数及给定的有限时域，有

$$
\Pr_{\theta}\!\left\{\Delta_t\geq\|\mathbf a_t\|_2^2,\ \forall\,0\leq t<T\right\}\geq1-\varepsilon.\tag{15}
$$

因此，在同一事件上，每次非零补偿均使条件均方误差严格减小。无攻击时，全程发生非零补偿的概率不超过 $\varepsilon$。

**证明**　给定真实攻击参数仍被保留的观测序列。若当前保留区间包含真实攻击参数，则由式（7）可得 $\boldsymbol d^{\mathsf T}\boldsymbol\delta_t\geq s_t$。当补偿幅值非零时，式（8）保证 $0<\lambda_t\leq s_t$，代入式（4）得 $\Delta_t\geq2\lambda_t s_t-\lambda_t^2\geq\lambda_t^2=\|\boldsymbol a_t\|_2^2>0$。未补偿时 $\boldsymbol a_t=\mathbf0$，故 $\Delta_t=0$。

由附录 A，在概率至少 $1-\varepsilon$ 的事件上，真实参数始终满足式（11）。无攻击或首个受攻击量测尚未到达时，真实参数对应的对数似然比为零，因此 $h_t\leq0$，补偿器不启动。首次通过正投影检验后，真实序号及幅值满足式（11）和式（13），故式（14）保留该幅值。此后每次更新都检验所有已到达序号，归纳可知真实幅值持续保留，不会触发交集全空并暂停补偿的分支。因此式（15）在该事件上成立。当 $b=0$ 时，在该事件上全程无非零补偿，故无攻击时误补偿概率不超过 $\varepsilon$。

定理比较的是同一观测信息集 $\mathcal H_t$ 下的条件均方误差，不排除单次含噪仿真的实际误差波动，也未保证低概率误排除后的自动恢复。无攻击时由输出限幅可得附加条件均方误差的期望上界

$$\mathbb{E}_0\left[\max_{0\leq t<T}\|\mathbf a_t\|_2^2\right]\leq\varepsilon a_{\max}^2.
$$

## 4　双容液位仿真

### 4.1　模型、对照方法与评价指标

以两容器相对工作点的液位偏差为状态，仅测量第一容器液位。采样周期 $T_s=1\,\mathrm{s}$，离散系统矩阵为

$$
\mathbf{A}=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\quad
\mathbf{B}=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
$$

取 $\mathbf C=[1,0]$、$\mathbf m_0=\mathbf 0$、$\mathbf P_0=0.25\mathbf I$、$\mathbf Q=0.0025\mathbf I$、$R=0.02$，方差单位为 cm²。泵输入从 $[0.15,0.05]^{\mathsf T}$ 开始，每 60 s与 $[0.08,0.05]^{\mathsf T}$ 交替。取 $Z=2,4\text{ cm}^{-2}$、$|b|\leq0.35\text{ cm}$、$a_{\max}=1\text{ cm}$ 和 $\varepsilon=0.01$。参考似然比取 41 个等距幅值节点，权重正比于 $b_r^2$，两端减半后归一化。候选方向采用 $\pm0.07l\text{ cm}$（$l=1,\ldots,5$），连续幅值检验的计算见附录 B。

各方法共用标称滤波器（NOM）的预测值、观测信息集和输出限幅。点补偿（PC）在量测到达时对连续幅值求最大似然估计，超过门限后修正输出，未触发时递推已有修正量。两档 PC 门限分别取每组 20 000 次独立无攻击仿真全程最大统计量的 99% 和 99.95% 分位数。增广偏置滤波（AF）将偏置建模为随机游走，初始方差为 $10^{-4}\text{ cm}^2$，增量方差经预先灵敏度对比取为同一数值；发送时匹配后验前两阶矩，未触发时按等效量测更新。

仿真时长为 2 000 s。固定起点试验在 $t=50\,\mathrm{s}$ 注入偏置，每档对 $\pm0.25$、$\pm0.35\text{ cm}$ 各进行 2 000 次蒙特卡洛仿真，另进行 10 000 次无攻击仿真。窗口 MSE 为两液位平方误差之和在攻击后 512 s 评价时段及全部仿真中的均值。全程条件恶化指仿真期间至少一次瞬时条件 MSE 高于标称估计，实际窗口恶化指该次仿真的窗口 MSE 高于标称值，比较余量为 $10^{-10}\text{ cm}^2$。窗口内未补偿时，补偿延迟按 512 s 计入中位数。

### 4.2　单次仿真中的动态补偿

图 2 给出 $Z=2\,\mathrm{cm}^{-2}$、$b=+0.35\,\mathrm{cm}$ 时补偿延迟等于组内中位数的一次仿真。接收端在 $t=231\,\mathrm{s}$ 确认方向，随后连续 16 个采样时刻未收到量测，单位响应衰减，补偿幅值随之回落。$t=248\,\mathrm{s}$ 量测再次到达后，补偿幅值回升。图 2（d）中条件 MSE 改善量始终不低于在线下界，非零补偿时下界为正。

![](figures/fig2_mechanism.png)

**图 2　单次仿真的估计误差、补偿幅值及条件改善量**

**Fig. 2　Estimation errors, correction magnitude and conditional improvement**

注　估计误差为估计值减真实值。灰带表示首次补偿前的等待期，图 2（c）底部短线表示量测到达。

### 4.3　固定起点攻击下的估计性能

SIBC 无需用无攻击样本离线标定门限。两档固定起点试验中，攻击后 512 s 的平均 MSE 较标称估计分别降低 15.3% 和 26.5%，每档 8 000 次蒙特卡洛仿真在 2 000 s 内均未观察到瞬时条件 MSE 增大（表 1）。少数试验的实际窗口误差仍高于标称滤波，因为单次后验残差会使平方误差围绕条件均值波动。

**表 1　固定起点攻击下的精度、等待时间与误差恶化次数**

**Table 1　Accuracy, waiting time and error increases for fixed-onset attacks**

| Z / (cm⁻²) | 方法 | 窗口 MSE / cm² (降幅) | 中位补偿延迟 / s | 全程条件恶化 / 次 | 实际窗口恶化 / 次 |
| --- | --- | --- | --- | --- | --- |
| 2 | NOM | 0.05324 (0.0%) | — | 0 | 0 |
|  | PC (99%) | 0.04046 (24.0%) | 110 | 810 | 521 |
|  | PC (99.95%) | 0.04126 (22.5%) | 144 | 570 | 542 |
|  | AF | 0.04217 (20.8%) | — | 7766 | 675 |
|  | SIBC | 0.04510 (15.3%) | 197 | 0 | 165 |
| 4 | NOM | 0.05155 (0.0%) | — | 0 | 0 |
|  | PC (99%) | 0.03361 (34.8%) | 63 | 980 | 171 |
|  | PC (99.95%) | 0.03411 (33.8%) | 82 | 720 | 164 |
|  | AF | 0.03919 (24.0%) | — | 7957 | 693 |
|  | SIBC | 0.03791 (26.5%) | 124 | 0 | 30 |

注　每档 8 000 次仿真，评价时段为攻击后 512 s，全程为 2 000 s。括号内为相对 NOM 的降幅，AF 持续修正。

![](figures/fig3_mean_mse.png)

**图 3　固定起点攻击后前 800 s的平均 MSE**

**Fig. 3　Mean MSE over the first 800 s after attack onset**

注　每档 8 000 次蒙特卡洛仿真。细线为逐时刻均值，主线为 15 s 居中滑动均值，PC 曲线采用 99% 分位数门限。

图 3 中，SIBC 在方向确认前保持标称输出，初期误差下降慢于 PC；当 $Z=4\,\mathrm{cm}^{-2}$ 时，其后段平均 MSE 低于 AF。将 PC 门限提高至 99.95% 分位数后，无攻击误补偿频次与 SIBC 接近，但两档固定攻击试验中仍分别有 570 次和 720 次仿真出现瞬时条件 MSE 增大。提高门限可以推迟启动，却不能限制辨识不足时按单点估计选取的补偿幅值。

两档上行量测发送率分别为 5.1% 和 9.4%（仅计上行量测），从注入偏置至首次补偿（含该时刻）平均接收约 11–13 个受攻击量测。在每档 50 次固定起点攻击仿真中，单线程实现每个采样时刻的平均计算耗时分别为 0.25 和 2.99 ms，实测最大耗时低于 0.39 s，均满足 1 s 采样周期要求。

### 4.4　攻击幅值不确定时的补偿幅值对照

攻击起始时间从 $0,1,\ldots,224\,\mathrm{s}$ 中等概率抽取。攻击幅值的绝对值在 0.10–0.20、0.20–0.30 和 0.30–0.35 cm 内分别均匀抽取，各组正负偏置各进行 1 000 次仿真。对照方法沿用 SIBC 的补偿时刻、方向与限幅，以最近一次通过检验的点估计偏差递推至当前时刻后的非负投影确定补偿幅值。

**表 2　随机起点下区间与点估计补偿幅值的比较**

**Table 2　Interval and point-estimate steps for random-onset attacks**

| Z / (cm⁻²) | 攻击幅值 / cm | 幅值策略 | 窗口 MSE 降幅 / % | 全程条件恶化 / 次 | 实际窗口恶化 / 次 |
| --- | --- | --- | --- | --- | --- |
| 2 | 全部 (0.10–0.35) | 点估计 | 13.29 | 59 | 668 |
|  |  | 区间 (SIBC) | 9.75 | 2 | 268 |
|  | 小幅值 (0.10–0.20) | 点估计 | 2.54 | 58 | 361 |
|  |  | 区间 (SIBC) | 1.41 | 1 | 172 |
| 4 | 全部 (0.10–0.35) | 点估计 | 21.98 | 32 | 412 |
|  |  | 区间 (SIBC) | 18.09 | 3 | 149 |
|  | 小幅值 (0.10–0.20) | 点估计 | 6.40 | 30 | 322 |
|  |  | 区间 (SIBC) | 3.90 | 1 | 132 |

注　每档共 6 000 次仿真，小幅值组占 2 000 次；指标同表 1。中、大幅值组中，两种策略的全程条件恶化次数相同。

小幅值攻击下，可行幅值范围较宽，按点估计容易高估偏差。区间策略仅修正各候选偏差沿给定方向共有的分量，使两档小幅值组中发生瞬时条件 MSE 增大的试验分别由 58 次和 30 次减至各 1 次，均减少逾 90%（表 2）。合计全部幅值，区间策略的窗口 MSE 降幅分别少 3.54 和 3.88 个百分点，实际窗口恶化的试验次数均减少逾半。

无攻击时，区间策略的最大瞬时条件损失降低约一至两个数量级，两档分别降至点估计策略的 1% 和 10% 左右。随机起点试验中，两档分别有 2 次和 3 次仿真在攻击前误启动，随后多次出现瞬时条件 MSE 增大。定理 1 给出误启动概率上界，误选方向的持续时间仍需约束。

## 5　结论

攻击参数尚未唯一确定时，仍可依据估计偏差递推关系计算各候选起始时刻的偏置响应。安全区间偏置补偿方法（SIBC）利用可信触发标志与接收量测的联合似然在线检验补偿方向并更新幅值区间。对给定补偿方向，区间最小投影给出可补偿的充要条件；在输出限幅约束下，补偿幅值 $\lambda_t=\min\{s_t,\lambda_{\max}\}$ 最大化最坏情形下的条件 MSE 改善量。在模型、触发信息与连续幅值检验满足定理条件时，对任一固定真实参数，以至少 $1-\varepsilon$ 的概率，有限时域内各采样时刻的条件 MSE 不高于标称估计，非零补偿的改善量不小于补偿量二范数的平方。

在 2 000 s 固定起点仿真中，$Z=2$ 和 $4\,\mathrm{cm}^{-2}$ 时，评价时段平均 MSE 分别下降 15.3% 和 26.5%，两档均未观察到瞬时条件 MSE 增大。随机起点对照中，采用区间补偿使全程发生瞬时条件 MSE 增大的试验分别由 59 次减至 2 次、由 32 次减至 3 次。本文方法适用于标量量测、恒定偏置与开环监测输出。误启动后的方向停用、多维量测及闭环反馈下的补偿仍需研究。

## 附录 A　观测似然与概率界证明

**当前观测的似然。**　给定 $\mathcal H_{t-1}$，设第 $j$ 次发送起上行量测含偏置 $b$。对 $t\ge t_j$，由式（5），已知候选参数时的先验状态均值为 $\hat{\mathbf x}_t^- -b\mathbf A\mathbf G_{j,t-1}$。左乘 $\mathbf C$，得到原始量测的预测均值

$$
\mathbf C(\hat{\mathbf x}_t^- -b\mathbf A\mathbf G_{j,t-1})
=\hat y_t^- -br_{j,t},\quad r_{j,t}=\mathbf C\mathbf A\mathbf G_{j,t-1}.
\tag{A1}
$$

发送时记 $\tilde y_t=z_t-\hat y_t^-$、$\mu_{j,t}=b(1-r_{j,t})$。扣除偏置后，原始量测相对于式（A1）预测均值的新息为

$$
(z_t-b)-(\hat y_t^- -br_{j,t})
=\tilde y_t-\mu_{j,t}.
\tag{A2}
$$

传感器以共享预测值为中心作触发判断，故式（2）的自变量为 $\tilde y_t-b$。以 $\varphi_{S_t}$ 表示零均值、方差为 $S_t$ 的高斯密度，发送并收到 $z_t$ 的联合密度为 $\varphi_{S_t}(\tilde y_t-\mu_{j,t})g(\tilde y_t-b)$。未触发时，对原始量测积分，得到未触发概率 $\exp\{-b^2r_{j,t}^2/[2(S_t+1/Z)]\}/\sqrt{1+ZS_t}$。

发送和未触发分支分别与 $b=0$ 下的密度或概率相比，得到当前时刻的对数似然比增量。

$$
\begin{aligned}
&\ell_{j,t}(b)-\ell_{j,t-1}(b)\\
&=\begin{cases}
\dfrac{2\tilde y_t\mu_{j,t}-\mu_{j,t}^2}{2S_t}+\ln\dfrac{g(\tilde y_t-b)}{g(\tilde y_t)}, & \gamma_t=1,\\
-\dfrac{b^2r_{j,t}^2}{2(S_t+1/Z)}, & \gamma_t=0.
\end{cases}\end{aligned}\tag{A3}
$$

第 $j$ 次发送前，两种模型产生相同的观测似然，该候选的对数似然比为零。从第 $j$ 次发送起按式（A3）累加。

**有限时域参数保留概率。**　在观测开始前，独立于初态、噪声和触发随机数，以概率 $\pi_j w_r$ 选定发送序号与参考幅值节点 $(j,r)$。各采样时刻先依历史观测生成下行预测值，再用原始量测判断是否发送；仅当发送序号达到 $j$ 时，才从该次发送起在上行量测中叠加 $b_r$。给定 $(j,r)$，各时刻的发送、未触发分支来自同一个高斯量测与触发试验，发送后对量测作平移保持总概率。因此该试验给出了归一化的观测序列联合概率分布，各时刻观测分布均为其边缘分布。按预先给定的权重混合，将所得观测序列的联合概率分布记为 $\mathbb Q$。

记 $p_0^{(t)}$、$p_\theta^{(t)}$ 和 $q^{(t)}$ 分别为无攻击模型、固定真实参数 $\theta$ 和参考分布 $\mathbb Q$ 在截至 $t$ 的同一历史上的观测联合概率密度。若 $j>n_t$，该分支的似然比为 1；若 $j\le n_t$，似然比为 $\exp[\ell_{j,t}(b_r)]$。逐分支加权即得 $q^{(t)}=p_0^{(t)}E_t$，其中 $E_t$ 由式（10）给出。

令 $A_t$ 为真实参数首次在时刻 $t$不满足式（11）的事件。在 $A_t$ 上，有 $p_\theta^{(t)}<\varepsilon E_t p_0^{(t)}=\varepsilon q^{(t)}$。对离散触发标志求和、对已接收量测积分，得 $\Pr_\theta(A_t)\le\varepsilon\mathbb Q(A_t)$。各首次越界事件 $A_t$ 两两互斥，由概率有限可加性得

$$
\Pr_\theta\!\left(\bigcup_{t=0}^{T-1}A_t\right)
\le\varepsilon\sum_{t=0}^{T-1}\mathbb Q(A_t)
\le\varepsilon.
\tag{A4}
$$

故对任一固定真实参数，其在有限时域内始终满足式（11）的概率至少为 $1-\varepsilon$。该结论同样适用于参考节点之外的真实幅值。使无攻击发送密度为零的孤立量测值在任一固定参数下均为零概率事件。

## 附录 B　连续幅值检验的计算

**内层检验：用切线上界排除幅值区间。**　固定候选序号 $j$ 与时刻 $t$，记 $f(b)=\ell_{j,t}(b)$。式（A3）中由高斯密度产生的项为关于 $b$ 的凹二次函数或常数。对第 $j$ 次及以后的各次发送，在 $b=\tilde y_s$ 处分割待检区间。这些点的发送概率为零，此处 $f(b)=-\infty$。

令 $\psi(x)=\ln g(x)$，$u=Zx^2/2$。对 $x\ne0$，由式（2）有

$$
\psi''(x)=Z\frac{\mathrm e^u(1-2u)-1}{(\mathrm e^u-1)^2}.
\tag{B1}
$$

分子在 $u=0$ 时为零，其导数为 $-\mathrm e^u(1+2u)<0$（$u>0$），故 $\psi''(x)<0$。每个已到达的候选序号至少含一个发送项，因此 $f$ 在各分段内部严格凹。

在每个分段上，设当前搜索区间为 $[l,r]$，中点为 $m$。凹函数在中点的切线给出上界[30]，

$$
\max_{b\in[l,r]} f(b)
\le f(m)+\tfrac12(r-l)|f'(m)|.
\tag{B2}
$$

若上界低于 $h_t$，整段满足式（13）；若 $f(m)\ge h_t$，该投影下界不通过检验。其余情况下，$f'(m)>0$ 时保留右半段，$f'(m)<0$ 时保留左半段。导数为零时直接比较中点的极大值，单点区间直接比较该点函数值。遇到数值未决的分段，不接受该下界。

**外层搜索：利用单调性选择正下界。**　给定方向，对每个已到达序号，在先验幅值区间内检验 $bq_j\le\zeta$ 的部分；空集自动通过。增大 $\zeta$ 只会扩大待检范围，因此某个正下界通过时，所有更小的正下界也满足式（13）。在候选幅值给出的搜索上界内二分，保留已通过连续检验的最大正下界，据式（14）更新区间。若未找到这样的下界，则沿用已确认的方向与区间。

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

[16] WILLSKY A S, JONES H L. A generalized likelihood ratio approach to the detection and estimation of jumps in linear systems[J]. IEEE Transactions on Automatic Control, 1976, 21(1): 108–112. DOI: 10.1109/TAC.1976.1101146.

[17] LI M, HU Y, GUO J. State estimation for linear discrete-time systems with binary-valued quantized innovations against data tampering attacks[J]. Journal of the Franklin Institute, 2024, 361(8): 106817. DOI: 10.1016/j.jfranklin.2024.106817.

[18] LI M, HU Y, GUO J. Fusion state estimation of CPS under quantized observations and tampering attacks[J]. IEEE Sensors Journal, 2024, 24(11): 18232–18243. DOI: 10.1109/JSEN.2024.3393725.

[19] LI M, HU Y, GUO J. Transmission scheduling for remote state estimation with quantized communication against tampering attacks[J]. Ad Hoc Networks, 2025, 178: 103997. DOI: 10.1016/j.adhoc.2025.103997.

[20] LI M, XUE W, ZHAO Y, et al. Remote state estimation with quantized communication against Markov tampering attack[J]. IEEE Transactions on Signal and Information Processing over Networks, 2026, 12: 452–463. DOI: 10.1109/TSIPN.2026.3672342.

[21] LIU J, LI M, GUO J. Remote estimation with binary-switching sensors under tampering attack: Identification-compensated method using quantized communication[J]. Ad Hoc Networks, 2026, 190: 104269. DOI: 10.1016/j.adhoc.2026.104269.

[22] DEGHAT M, UGRINOVSKII V, SHAMES I, et al. Detection and mitigation of biasing attacks on distributed estimation networks[J]. Automatica, 2019, 99: 369–381. DOI: 10.1016/j.automatica.2018.10.052.

[23] XU H, YANG Y, SHANG J, et al. Integrity attacks on remote estimation with spatial-temporal information sources[J]. Automatica, 2023, 155: 111172. DOI: 10.1016/j.automatica.2023.111172.

[24] KHAZRAEI A, PAJIĆ M. Attack-resilient state estimation with intermittent data authentication[J]. Automatica, 2022, 138: 110035. DOI: 10.1016/j.automatica.2021.110035.

[25] XU W Y, WANG Z D, HU L, et al. State estimation under joint false data injection attacks: Dealing with constraints and insecurity[J]. IEEE Transactions on Automatic Control, 2022, 67(12): 6745–6753. DOI: 10.1109/TAC.2021.3131145.

[26] CHEN K, SONG H, SHI P, et al. Probability-guaranteed distributed set-membership secure fusion estimation against nonlinear hybrid attacks[J]. IEEE Transactions on Automation Science and Engineering, 2025, 22: 5539–5550. DOI: 10.1109/TASE.2024.3424190.

[27] ZHANG X Y, YANG G H. Distributed secure state estimation for cyber-physical systems: A residual-exchanging approach under FDI attacks[J]. Journal of the Franklin Institute, 2026, 363(13): 108914. DOI: 10.1016/j.jfranklin.2026.108914.

[28] HOWARD S R, RAMDAS A, MCAULIFFE J, et al. Time-uniform, nonparametric, nonasymptotic confidence sequences[J]. The Annals of Statistics, 2021, 49(2): 1055–1080. DOI: 10.1214/20-AOS1991.

[29] WASSERMAN L, RAMDAS A, BALAKRISHNAN S. Universal inference[J]. Proceedings of the National Academy of Sciences, 2020, 117(29): 16880–16890. DOI: 10.1073/pnas.1922664117.

[30] BOYD S, VANDENBERGHE L. Convex Optimization[M]. Cambridge: Cambridge University Press, 2004.

## Compensation for Constant Bias Attacks in Stochastic Event-Triggered Remote State Estimation

**Abstract**　Intermittent uplink measurements make the onset and amplitude of a constant bias attack difficult to identify jointly in stochastic event-triggered remote state estimation. We propose safe interval bias compensation (SIBC). The receiver propagates a unit bias response and uses the joint likelihood of trusted trigger indicators and received measurements to test a correction direction and update the bias intervals for candidate onset times. The test threshold is computed online without attack-free calibration. The minimum projection of the estimation bias gives a necessary and sufficient condition for correction along the chosen direction and determines the bounded correction magnitude that maximizes the worst-case improvement. Given an accurate model, trusted trigger indicators and downlink predictions, and valid continuous-amplitude tests, the conditional mean-square error (MSE) never exceeds that of the nominal estimate over a finite horizon with probability at least $1-\varepsilon$ for each fixed true attack parameter. On this event, every nonzero correction strictly reduces the conditional MSE. In two-tank simulations at $\varepsilon=0.01$, SIBC reduced the mean MSE over the first 512 s after attack onset by 15.3% and 26.5% relative to the nominal estimate at $Z=2$ and $4\,\mathrm{cm}^{-2}$, respectively. No instantaneous conditional MSE increase was observed over 2000 s in the 8000 fixed-onset simulations per setting. Under random onsets, interval-based correction mitigated overcompensation at small attack amplitudes.

**Key words**　stochastic event triggering; remote state estimation; false data injection attack; interval compensation; conditional mean-square error
