# 随机事件触发远程状态估计中的恒定偏置攻击补偿

**摘要**　针对随机事件触发远程状态估计中恒定偏置攻击的起始时刻与幅值难以同时确定的问题，提出一种安全区间偏置补偿方法（SIBC）。接收端利用滤波误差递推关系，将状态估计偏差表示为未知攻击幅值与单位偏置响应的乘积，结合可信触发标志与接收量测的联合似然在线确定检验门限，无需无攻击样本离线标定，并检验候选补偿方向、更新各候选起始时刻的攻击幅值区间。各采样时刻依据状态估计偏差沿给定方向的最小投影建立可补偿的充要条件，求得输出限幅约束下使最坏情形条件均方误差改善量最大的补偿步长。理论分析表明，在系统模型准确、触发标志与下行预测可信且连续幅值检验有效的条件下，对任一固定真实攻击参数，以至少 $1-\varepsilon$ 的概率保证有限时域内各采样时刻的条件均方误差均不高于标称估计，非零补偿使条件均方误差至少降低补偿量二范数的平方。双容液位仿真表明，当 $\varepsilon=0.01$ 时，在两档触发参数（$Z=2,4\text{ cm}^{-2}$）下，固定起点攻击的评价窗口平均均方误差较标称估计分别降低 15.3% 和 26.5%，2 000 步仿真时域内均未观察到单步条件均方误差增大；随机起点对照中，区间步长减轻了小幅值攻击下的过量补偿。在每档 100 条配对轨迹上，自攻击起连续评价 1 000、2 000 和 3 000 步，SIBC 在 3 000 步窗口的平均 MSE 最低，两档分别为 0.03819 和 0.03206 cm²。

**关键词**　随机事件触发；远程状态估计；虚假数据注入攻击；区间补偿；条件均方误差

**中图分类号**　TP273　　　　　**文献标志码**　A

## 0　引言

在化工过程监测、智能电网等网络化控制系统中，现场传感器通常通过通信网络将采集的量测数据传输至远端估计器。受通信带宽和节点能耗限制，如何在保证状态估计精度的同时减少量测传输次数，是远程状态估计中的重要问题。当量测值接近其预测值时，新息较小，相应的状态估计修正量也较小，但逐周期传输仍会占用通信资源。为减少不必要的传输，可采用事件触发机制，根据量测与预测值之间的偏差决定是否发送量测。其中，高斯型随机事件触发机制使量测的发送概率随新息幅值的增大而增大，接收端可利用未触发信息进行状态估计，并在线性高斯条件下保持卡尔曼滤波的递推结构[1]。围绕通信受限条件下的远程状态估计，已有研究进一步考虑了新息量化、多传感器调度、非线性状态估计及后验信息的利用等问题[2–5]。

开放的通信网络使远程状态估计面临虚假数据注入等安全威胁。已有研究分别考虑了统计隐蔽性约束下的欺诈攻击[6]和基于水印的攻击检测方法[7]，并针对随机事件触发机制研究了攻击策略、估计误差演化及相应的防护措施[8–14]。检测到异常后，接收端仍需确定如何修正当前的状态估计。以恒定偏置攻击为例，攻击者自某一时刻起，在量测传输过程中持续注入恒定偏置。受攻击量测参与滤波更新后，会通过滤波增益引入状态估计偏差，即使后续时刻没有新的量测到达，已有的估计偏差仍会随滤波过程发生变化。因此，即使攻击幅值保持恒定，各时刻所需的补偿量也可能不同。

在传感器依据原始量测作出触发决定、攻击者仅能篡改上行量测的情况下，当次触发标志仍反映原始量测与预测值之间的关系，接收端可结合可信触发标志和接收量测，判断候选攻击参数与历史观测序列是否相符。此外，受攻击量测更新远端估计后，还可能使反馈给传感器的先验量测预测值发生偏移，进而改变后续时刻的触发概率。后续未触发信息同样可为攻击幅值的辨识提供依据。

针对未知偏置及数据篡改下的状态估计问题，递推滤波方法可用于未知偏置的在线估计[15]，广义似然比方法可用于突变检测及突变参数估计[16]。在量化通信和切换观测条件下，相关研究进一步利用编码信息或篡改过程的转移规律实现攻击辨识与补偿[17–21]。此外，多源观测的时空关联[22–23]、间歇数据认证[24]、状态约束[25]、集员融合[26]及节点间残差交换[27]也为攻击条件下的状态估计提供了有效途径。现有递推偏置滤波与量化攻击辨识补偿研究[15,17–21]侧重提高未知攻击参数的在线辨识精度，集员安全估计[26]则侧重构造状态估计误差的概率椭球界。然而，当单传感器系统缺乏空间冗余且量测间歇上传时，攻击参数往往难以在短时间内唯一辨识；此时直接按单一参数估计实施修正未必能改善其余候选参数下的估计精度，如何相对于标称估计建立不确定参数下的可补偿条件与性能改善保证仍需进一步研究。

在随机事件触发机制下，相邻两次量测传输可能相隔多个采样周期，有限的历史观测序列往往难以唯一确定攻击起始时刻及幅值。然而，攻击参数的唯一辨识并非实施有效补偿的必要条件。例如，当攻击始于相邻两次量测传输之间时，对于相同的攻击幅值，不同的攻击起始时刻可能产生相同的状态估计偏差，即使不同攻击参数对应的估计偏差存在差异，只要能够确定一个共同的补偿方向并合理限制补偿量，仍有可能改善各候选攻击参数下的估计性能。因此，在攻击参数尚未唯一确定时，如何利用可信触发信息判断补偿的可行性，并确定具有估计性能保证的补偿量，是本文研究的主要问题。

针对上述问题，本文提出安全区间偏置补偿方法（SIBC），主要开展以下两方面工作：（1）针对随机事件触发下攻击起始时刻与幅值难以唯一辨识的问题，建立恒定偏置攻击下的状态估计偏差递推关系，按首个受攻击量测的发送序号合并候选起点，利用可信触发标志与接收量测的联合似然在线构造动态检验门限，在连续幅值范围内直接检验补偿方向并更新攻击幅值区间，无需利用无攻击样本进行离线标定；（2）针对攻击参数辨识不充分时的过量补偿风险，建立给定补偿方向下条件均方误差严格降低的充要条件，推导最坏情形下改善量最大的限幅输出补偿律，并结合有限样本概率保证理论[28,29]，将全时域参数保留概率界转化为有限时域条件均方误差保证。所提补偿器仅作用于远端监测输出，不改变标称滤波递推与传感器触发机制。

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

**假设 2**　收发时钟同步，触发标志、时间戳和下行预测值可信，已发送的量测均能到达。攻击者只能在发送决定作出后改写上行量测值。

本文针对既有过程监测系统中触发模块、时隙记录与下行预测具备基础完整性保护，而触发后上行量测转发或处理环节易遭偏置篡改的场景。所提方法作为远端监测输出的附加保护层，不替代底层通信认证机制。

传感器接收的下行预测值与远端发送值一致。先前受攻击的量测仍可能改变该预测值。

设攻击从未知时刻 $k$ 开始，持续至观测结束。对每次发送的量测，接收端在 $t < k$ 时收到 $z_{t} = y_{t}$，在 $t \geq k$ 时收到 $z_{t} = y_{t} + b$。未知常数 $b$ 满足 $|b| \leq b_{\max}$，其中 $b_{\max} > 0$ 已知。取 $b = 0$ 表示无攻击。

![](figures/fig1_system.png)

**图 1　事件触发下的量测传输、标称滤波与输出补偿**\
Fig. 1 Measurement transmission, nominal filtering and output compensation

### 1.2　标称滤波器与输出补偿结构

标称滤波器（NOM）按无攻击模型估计。观测信息集 $\mathcal{H}_t$ 包含截至时刻 $t$ 的先验量测预测值、可信触发标志及已接收量测。标称滤波器和输出补偿器共用 $\mathcal{H}_t$（图 1）。

取 $\left( {\widehat{\mathbf{x}}}_{0}^{-},\mathbf{P}_{0}^{-} \right) = \left( \mathbf{m}_{0},\mathbf{P}_{0} \right)$。当 $t \geq 1$ 时，标称滤波器按下式预测

$$\begin{matrix}
{\widehat{\mathbf{x}}}_{t}^{-} & = \mathbf{A}{\widehat{\mathbf{x}}}_{t - 1} + \mathbf{B}\mathbf{u}_{t - 1}, \\
\mathbf{P}_{t}^{-} & = \mathbf{A}\mathbf{P}_{t - 1}^{+}\mathbf{A}^{\mathsf{T}} + \mathbf{Q}.
\end{matrix}$$

收到量测时取 ${\bar{z}}_{t} = z_{t}$，$R_{1} = R$。未触发时，以共享预测值 ${\bar{z}}_{t} = {\widehat{y}}_{t}^{-}$ 为等效量测，取 $R_{0} = R + 1/Z$ [1]。记本步滤波增益为 $\mathbf{K}_{t}$，则

$$\begin{matrix}
\mathbf{K}_{t} & = \frac{\mathbf{P}_{t}^{-}\mathbf{C}^{\mathsf{T}}}{\mathbf{C}\mathbf{P}_{t}^{-}\mathbf{C}^{\mathsf{T}} + R_{\gamma_{t}}}, \\
{\widehat{\mathbf{x}}}_{t} & = {\widehat{\mathbf{x}}}_{t}^{-} + \mathbf{K}_{t}\left( {\bar{z}}_{t} - {\widehat{y}}_{t}^{-} \right), \\
\mathbf{P}_{t}^{+} & = \left( \mathbf{I} - \mathbf{K}_{t}\mathbf{C} \right)\mathbf{P}_{t}^{-}.
\end{matrix}$$

未触发时，标称新息为零，${\widehat{\mathbf{x}}}_{t} = {\widehat{\mathbf{x}}}_{t}^{-}$，但估计误差协方差仍需更新。记标称量测预测方差为 $S_t=\mathbf{C}\mathbf{P}_t^-\mathbf{C}^{\mathsf T}+R$。

输出补偿器根据 $\mathcal{H}_t$ 计算补偿量 $\mathbf{a}_t$，远端估计输出为


$$
\begin{gathered}\hat{\mathbf{x}}_t^c=\hat{\mathbf{x}}_t-\mathbf{a}_t,\\ \|\mathbf{a}_t\|_1\le a_{\max}.\end{gathered}\tag{3}
$$

其中，$a_{\max} > 0$ 为补偿量上限。下一步预测仍使用 ${\widehat{\mathbf{x}}}_{t}$。补偿后的估计仅供监测使用，不反馈给传感器，也不参与控制输入的计算。所提补偿器与标称滤波器并行运行，共用观测信息集 $\mathcal{H}_t$。补偿器只修正标称输出，下一时刻状态预测仍由标称滤波器完成，因此不改变原有滤波递推与传感器触发过程。

### 1.3　状态估计补偿问题

接收端只能根据当前及历史观测信息 $\mathcal{H}_t$ 决定是否补偿。条件均方误差对给定观测信息下的状态后验分布取平均，可将补偿决策本身的影响与单次噪声实现引起的波动区分开来。设真实攻击参数为 $\theta = (k,b)$，用条件均方误差衡量估计值 $\boldsymbol{\xi}$ 的精度，

$$J_{t}\left( \boldsymbol{\xi} \right) = \mathbb{E}_{\theta}\left\lbrack \Vert \boldsymbol{\xi} - \mathbf{x}_{t} \Vert_{2}^{2} \mid \mathcal{H}_{t} \right\rbrack.$$

定义 $\Delta_t=J_t(\hat{\mathbf x}_t)-J_t(\hat{\mathbf x}_t^{\mathrm c})$。$\Delta_t>0$ 表示补偿改善估计性能，$\Delta_t<0$ 表示补偿后性能退化。本文要求在预设概率 $1-\varepsilon$ 下，有限时域内各步均有 $\Delta_t\geq0$，且非零补偿满足 $\Delta_t>0$。


## 2　估计偏差分析与输出补偿律设计

### 2.1　输出补偿对估计性能的影响

定义标称估计误差与补偿后估计误差为 $\boldsymbol{e}_t=\hat{\boldsymbol{x}}_t-\boldsymbol{x}_t$ 和 $\boldsymbol{e}_t^{\mathrm c}=\boldsymbol{e}_t-\boldsymbol{a}_t$。由于补偿量 $\boldsymbol{a}_t$ 由观测信息集 $\mathcal{H}_t$ 确定，给定 $\mathcal{H}_t$ 后它是已知量。因而条件均方误差改善量可写为

$$
\begin{aligned}
\Delta_t &= J_t(\hat{\boldsymbol{x}}_t)-J_t(\hat{\boldsymbol{x}}_t^{\mathrm c})\\
&=\mathbb{E}_\theta[\|\boldsymbol{e}_t\|_2^2-\|\boldsymbol{e}_t^{\mathrm c}\|_2^2\mid\mathcal{H}_t]\\
&=2\boldsymbol{a}_t^{\mathsf T}\mathbb{E}_\theta[\boldsymbol{e}_t\mid\mathcal{H}_t]-\|\boldsymbol{a}_t\|_2^2\\
&=2\boldsymbol{a}_t^{\mathsf T}\boldsymbol{\delta}_t-\|\boldsymbol{a}_t\|_2^2.
\end{aligned}\tag{4}
$$

记条件估计偏差为 $\boldsymbol{\delta}_t=\mathbb{E}_\theta[\boldsymbol{e}_t\mid\mathcal{H}_t]=\hat{\boldsymbol{x}}_t-\hat{\boldsymbol{x}}_t^\theta$。取单位补偿方向 $\|\boldsymbol{d}\|_2=1$，令 $\boldsymbol{a}_t=\lambda\boldsymbol{d}$，其中 $\lambda\geq0$。式（4）可化为

$$\Delta_t=\lambda(2\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t-\lambda).$$

其中 $2\lambda\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t$ 表示补偿方向上的估计偏差收益，$\lambda^2$ 表示修正量自身带来的误差代价。若 $\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t\leq0$，沿该方向补偿不能改善条件均方误差；步长超过 $2\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t$ 也会造成过量修正。因此，只需确定估计偏差沿给定方向的正投影下界，即可设计具有性能改善保证的补偿步长。

### 2.2　恒定偏置攻击下的估计偏差递推

当步偏置通过量测更新的滤波增益进入估计，历史偏差随预测与条件更新传播。

首个受攻击量测相同的起点可合并。若第 10 至 12 步未触发、第 13 步发送，则第 10 步和第 12 步开始的同幅值攻击对应同一首个受攻击量测，估计偏差和历史观测序列的似然相同。

记截至本步共发送 $n_{t}$ 次，用 $j$ 表示首个受攻击量测的发送序号，$t_{j}$ 表示其发送时刻。每当新量测到达，接收端就增加一个候选序号。对尚未影响任何一次发送的攻击，当前偏差为零。

令 $\mathbf F_t=(\mathbf I-\mathbf K_t\mathbf C)\mathbf A$。从首个受攻击量测到达时刻 $t_j$ 起，估计偏差以 $\boldsymbol{\delta}_{t_j-1}=\mathbf 0$ 为初值，满足

$$\boldsymbol{\delta}_t=\mathbf F_t\boldsymbol{\delta}_{t-1}+\gamma_t\mathbf K_t b.$$

收到量测时，滤波增益将当步偏置引入估计。未触发时，已有偏差按 $\mathbf F_t$ 传播。因此只需递推单位幅值的响应，各候选幅值共用同一滤波增益。

**引理 1（恒定偏置攻击下的估计偏差递推关系）**　设首个受攻击量测是第 $j$ 次发送的量测。在假设 1、2 下，当 $t \geq t_{j}$ 时，


$$
\begin{matrix}
\boldsymbol{\delta}_{t} & = b\mathbf{G}_{j,t}, \\
\mathbf{G}_{j,t} & = \mathbf{F}_{t}\mathbf{G}_{j,t - 1} + \gamma_{t}\mathbf{K}_{t},
\end{matrix}\tag{5}
$$

其中，$\mathbf{G}_{j,t_{j} - 1} = \mathbf{0}$。向量 $\mathbf{G}_{j,t}$ 称为单位偏置响应，表示从第 $j$ 次发送起，每个上传量测均叠加单位偏置所引起的估计偏差。

**证明**　将标称滤波与已知真实参数时的滤波进行比较。两者依据同一历史观测序列作预测，使用相同的输入。记两者的先验估计之差为 $\boldsymbol{\delta}_{t}^{-}$，则 $\boldsymbol{\delta}_{0}^{-} = \mathbf{0}$，此后 $\boldsymbol{\delta}_{t}^{-} = \mathbf{A}\boldsymbol{\delta}_{t - 1}$。

若收到量测，已知参数时可由 $z_{t} - b$ 还原原始量测。给定原始量测后，发送决定不再提供额外的状态信息。两种滤波的量测更新相减，得

$$\boldsymbol{\delta}_{t} = \left( \mathbf{I} - \mathbf{K}_{t}\mathbf{C} \right)\boldsymbol{\delta}_{t}^{-} + \mathbf{K}_{t}b.$$

若未触发，两者均以共享预测值作等效量测。标称滤波的新息为零，已知参数时的等效新息为 $\mathbf{C}\boldsymbol{\delta}_{t}^{-}$，故

$$\boldsymbol{\delta}_{t} = \boldsymbol{\delta}_{t}^{-} - \mathbf{K}_{t}\mathbf{C}\boldsymbol{\delta}_{t}^{-}.$$

收到量测时，已知真实参数可还原原始量测；未触发时，两者采用同一等效量测及噪声方差 $R+1/Z$，因此两种滤波器在相同观测信息集下具有相同的后验协方差递推和滤波增益。由首次受攻击量测到达前偏差为零，合并上两式即得式（5）。

### 2.3　不确定攻击参数下的可补偿条件与补偿律

设补偿方向为 $\mathbf{d}$，保留的发送序号组成集合 $\mathcal{J}$。每个序号 $j$ 对应一个攻击幅值区间 $\left\lbrack L_{j},U_{j} \right\rbrack$。

给定补偿方向后，需在输出限幅内选择步长，使所有保留攻击参数下的最小条件均方误差改善量最大。记 $\bar{\lambda}=a_{\max}/\|\mathbf d\|_1$，需求解

$$\max_{0\leq\lambda\leq\bar{\lambda}}\min_{j\in\mathcal{J},\,b\in[L_j,U_j]}\{2\lambda b\mathbf d^{\mathsf T}\mathbf G_{j,t}-\lambda^2\}.\tag{6}
$$

令 $q_{j,t} = \mathbf{d}^{\mathsf{T}}\mathbf{G}_{j,t}$。固定序号 $j$ 后，偏差在该方向上的投影为 $bq_{j,t}$。它是幅值 $b$ 的线性函数，最小值必在区间端点取得。再对所有保留序号取最小值，得


$$
s_{t} = \min_{j \in \mathcal{J}}\min\{ L_{j}q_{j,t},U_{j}q_{j,t}\}.\tag{7}
$$

由区间端点计算的最小投影可将式（6）的目标函数化为 $2\lambda s_t-\lambda^2$。

未触发时，方向和幅值区间不变，但 $\mathbf{G}_{j,t} = \mathbf{F}_{t}\mathbf{G}_{j,t - 1}$。因此，未收到量测也要重算 $s_{t}$。

**命题 1（可补偿条件与最优限幅补偿律）**　给定单位方向 $\mathbf{d}$ 和非空的保留区间集合。存在使各区间内所有参数对应的条件均方误差均严格减小的正步长，当且仅当 $s_{t} > 0$。此时满足限幅约束的有效步长为

$$0 < \lambda < 2s_{t},\quad\quad\lambda \leq \bar{\lambda} = \frac{a_{\max}}{\Vert \mathbf{d} \Vert_{1}}.$$

在这些步长中，使最坏情形下的条件均方误差下降最多的步长为


$$
\lambda_{t} = \min\{ s_{t},\bar{\lambda}\}.\tag{8}
$$

据此，$s_t>0$ 时取 $\mathbf a_t=\min\{s_t,\bar{\lambda}\}\mathbf d$；$s_t\leq0$ 时取 $\mathbf a_t=\mathbf 0$。式（8）的最优性针对给定方向与当前保留区间，不表示它是对所有补偿方向的全局最优解。

**证明**　由式（4）和（7），对任意 $\lambda \geq 0$，所有保留区间上条件均方误差的最小改善量为


$$
\lambda\left( 2s_{t} - \lambda \right) = s_{t}^{2} - \left( \lambda - s_{t} \right)^{2}.\tag{9}
$$

当且仅当 $0 < \lambda < 2s_{t}$ 时，上式为正。再由式（3）得到限幅条件。由等号右端可知，步长越接近 $s_{t}$，最小改善量越大，故得式（8）。

若限幅不起作用，接收端沿给定方向恰好减去各候选偏差共有的最小分量。此时，投影最小的偏差在该方向上的分量被抵消，其余偏差在该方向上的分量仍为非负。

## 3　基于事件触发信息的补偿器设计与性能分析

第 2.3 节已说明，给定方向和幅值区间即可计算限幅补偿量。本节根据可信触发标志和接收量测更新这些信息。联合似然用于约束候选攻击参数。

### 3.1　基于事件触发信息的攻击参数约束

若收到的量测 $z_t$ 已叠加偏置 $b$，原始量测为 $z_t-b$。当 $z_t-b=\hat y_t^-$ 时，式（2）的发送概率为零，与本次已发生发送矛盾，因此发送量测可排除相应候选幅值。

未触发信息也能约束攻击幅值。先前受攻击量测会影响反馈给传感器的预测值。预测偏差越大，连续未触发的概率越低，因此未触发序列可约束幅值大小，但单凭该项不能区分偏置正负。

记 $\ell_{j,t}(b)$ 为截至时刻 $t$ 的历史观测序列在候选参数 $(j,b)$ 与无攻击情形下的对数似然比。收到量测时，计入发送与接收量测的联合密度。未触发时，计入未触发概率。各步增量及其累加方法见附录 A。未触发时，候选偏置引起的预测均值偏移为 $b r_{j,t}$，其中 $r_{j,t}=\mathbf{C}\mathbf{A}\mathbf{G}_{j,t-1}$。对应的单步对数似然比增量为 $-b^2r_{j,t}^2/[2(S_t+1/Z)]$，该项说明预测偏差越大，连续未触发的概率越低。

为在连续监测中控制多次检验的整体误排概率，观测开始前在 $[-b_{\max},b_{\max}]$ 上选定 $M$ 个参考幅值节点 $b_r$ 与归一化非负权重 $w_r$，其中 $\sum_{r=1}^{M}w_r=1$。对发送序号 $j\geq1$ 取 $\pi_j=4/[(j+3)(j+4)]$，据此计算在线参考似然比及动态门限


$$
\begin{aligned}
E_t &= \frac{4}{n_t+4} + \sum_{j=1}^{n_t}\pi_j \\
&\qquad \times \sum_{r=1}^{M} w_r \exp[\ell_{j,t}(b_r)],\\
h_t &= \ln(\varepsilon E_t), \qquad 0<\varepsilon<1.
\end{aligned}\tag{10}
$$

其中首项 $4/(n_t+4)=\sum_{j>n_t}\pi_j$ 对应首个受攻击量测尚未到达的参考权重，后一项为已到达发送序号的加权似然和。权重按 $O(j^{-2})$ 衰减，以兼顾早发攻击响应与晚发攻击的对数级权重代价；它只用于构造参考过程，不表示真实攻击服从该分布。称满足

$$
\ell_{j,t}(b) \geq h_{t}\tag{11}
$$

的参数在本步可行。门限随观测信息在线更新，真实参数的有限时域保留概率见附录 A。无攻击时对应的对数似然比恒为零，故 $h_{t} \leq 0$ 时，现有观测信息尚不能排除估计偏差为零的情形。

### 3.2　补偿方向的确定与攻击幅值区间更新

**确定候选补偿方向。**　量测到达且 $h_t>0$ 时，在已到达的发送序号和预设幅值中选取对数似然比最大者 $(\widehat j,\widehat b)$。最大似然估计给出候选偏差，但其方向能否改善其余可行攻击参数下的估计性能仍需检验。令 $\widehat{\boldsymbol{\delta}}_t=\widehat b\boldsymbol{G}_{\widehat j,t}$。当网格最大对数似然比超过门限且候选偏差非零时，取


$$
\mathbf{d}_{\mathrm{new}} = \widehat{\boldsymbol{\delta}}_t/\|\widehat{\boldsymbol{\delta}}_t\|_2.\tag{12}
$$

**检验补偿方向的有效性。**　令 $q_j=\boldsymbol d_{\mathrm{new}}^{\mathsf T}\boldsymbol G_{j,t}$。方向检验要求所有可行候选参数均满足 $bq_j>\zeta>0$。直接求解全部可行参数的连续边界计算复杂，因此只检查投影不超过 $\zeta$ 的候选幅值，判断它们是否均不满足似然门限。这些幅值若都不满足似然门限，就能确认所有可行参数的投影均大于 $\zeta$。对每个已到达的发送序号检验


$$
\max_{\substack{|b|\le b_{\max}\\bq_j\le\zeta}}\ell_{j,t}(b)<h_t,\quad j=1,\ldots,n_t.\tag{13}
$$

式（13）成立时，任何投影不超过 $\zeta$ 的参数都不满足式（11）。若某序号的待检幅值集合为空，该序号自动满足检验。因此，只需检验各序号下的一段连续幅值，无需求出全部可行参数。随着 $\zeta$ 增大，待检区间不会缩小，故可用二分法求取通过检验的正下界，见附录 B。

**更新攻击幅值区间。**　首次确认正下界时，令各候选序号的初始区间为 $I_{j} = \left\lbrack - b_{\max},b_{\max} \right\rbrack$。为便于保存端点，将已确认的严格不等式放宽为非严格不等式，取


$$
I_{j}^{+} = I_{j} \cap \{ b:bq_{j} \geq \zeta\}.\tag{14}
$$

若 $q_{j} > 0$，将下限改为 $\max\{ L_{j},\zeta/q_{j}\}$。若 $q_{j} < 0$，将上限改为 $\min\{ U_{j},\zeta/q_{j}\}$。若 $q_{j} = 0$ 或新下限大于新上限，交集为空。

首次确认正下界时，因 $h_{t} > 0$，已排除尚无量测受攻击的情形。此后式（14）只收紧已有区间，式（13）仍检验所有已到达的序号。恒定攻击幅值须满足历次确认的约束，故端点可跨步保存。量测到达时用正下界 $\zeta$ 检验方向，每个采样时刻用保存的区间和当前单位响应重算 $s_t$。

### 3.3　补偿器的递推实现

**算法 1　安全区间偏置补偿器（SIBC）**

**初始化**　标称滤波器按第 1 节初始化。初始时无补偿方向和幅值区间。

**步骤 1　标称滤波与偏差响应递推（每步）。**　更新标称估计。若收到量测，增加一个候选发送序号，其上一步响应和对数似然比置零。对各序号，先用上一步响应累加对数似然比，再按式（5）更新单位偏置响应。

**步骤 2　方向与区间更新（量测到达时）。**　若 $h_{t} > 0$，按式（12）选方向，用式（13）检验投影下界。检验通过且式（14）有非空交集时，保存新方向和全部非空区间，本步即可使用。

**步骤 3　输出补偿（每步）。**　有可用区间时，按式（7）、（8）求步长，取 $\mathbf{a}_{t} = \lambda_{t}\mathbf{d}$，否则取零。输出 ${\widehat{\mathbf{x}}}_{t} - \mathbf{a}_{t}$。下一步预测仍使用标称估计 ${\widehat{\mathbf{x}}}_{t}$。

**注**　未触发或未确认新下界时，沿用已有方向和区间。若式（14）中的交集全部为空，保留原方向和区间，仅本步暂停补偿。

### 3.4　补偿性能分析

命题 1 对保留区间内的参数成立。为将这一结论用于真实攻击，需要说明经过多次更新后，真实幅值仍在相应的区间内。

**定理 1（有限时域补偿性能）**　在假设 1、2 下，采用式（10）的在线门限，且每次更新时式（13）均在连续幅值范围内成立。对任一固定攻击参数及给定的有限时域，有


$$
\Pr_{\theta}\!\left\{\Delta_t\geq\|\mathbf a_t\|_2^2,\ \forall\,0\leq t<T\right\}\geq1-\varepsilon.\tag{15}
$$

因此，在同一事件上，每次非零补偿均使条件均方误差严格减小。无攻击时，全程发生非零补偿的概率不超过 $\varepsilon$。

**证明**　给定真实攻击参数仍被保留的观测序列。若当前保留区间包含真实攻击参数，则由式（7）可得 $\boldsymbol d^{\mathsf T}\boldsymbol\delta_t\geq s_t$。当补偿步长非零时，式（8）保证 $0<\lambda_t\leq s_t$，代入式（4）得 $\Delta_t\geq2\lambda_t s_t-\lambda_t^2\geq\lambda_t^2=\|\boldsymbol a_t\|_2^2>0$。未补偿时 $\boldsymbol a_t=\mathbf0$，故 $\Delta_t=0$。

由附录 A，在概率至少 $1-\varepsilon$ 的事件上，真实参数始终满足式（11）。无攻击或首个受攻击量测尚未到达时，真实参数对应的对数似然比为零，因此 $h_t\leq0$，补偿器不启动。首次通过正投影检验后，真实序号及幅值满足式（11）和式（13），故式（14）保留该幅值。此后每次更新都检验所有已到达序号，归纳可知真实幅值持续保留，不会触发交集全空并暂停补偿的分支。因此式（15）在该事件上成立。当 $b=0$ 时，在该事件上全程无非零补偿，故无攻击时误补偿概率不超过 $\varepsilon$。

定理比较的是同一观测信息集 $\mathcal H_t$ 下的条件均方误差，不排除单条含噪轨迹的实际误差波动，也未保证低概率误排除后的自动恢复。无攻击时由输出限幅可得附加条件均方误差的期望上界

$$\mathbb{E}_0\left[\max_{0\leq t<T}\|\mathbf a_t\|_2^2\right]\leq\varepsilon a_{\max}^2.
$$

## 4　双容液位仿真

### 4.1　仿真模型与参数设置

以两个容器相对于工作点的液位偏差为状态，传感器仅测量第一容器液位。采样周期为 $1\text{ s}$，采用离散模型

$$
\mathbf{A}=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\quad
\mathbf{B}=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
$$

取 $\mathbf{C}=[1,0]$、$\mathbf{m}_0=\mathbf{0}$、$\mathbf{P}_0=0.25\mathbf{I}$、$\mathbf{Q}=0.0025\mathbf{I}$、$R=0.02$，方差单位为 $\text{cm}^2$。归一化泵输入从 $[0.15,0.05]^{\mathsf T}$ 开始，每 60 步与 $[0.08,0.05]^{\mathsf T}$ 交替切换。取 $Z=2,4\text{ cm}^{-2}$，偏置先验为 $|b|\le0.35\text{ cm}$，输出限幅为 $1\text{ cm}$，风险参数 $\varepsilon=0.01$。

参考似然比在先验区间上取 41 个等距节点，权重正比于 $b_r^2$，两端权重减半后归一化。式（12）选取候选方向时使用 $\pm0.07l\text{ cm}$（$l=1,\ldots,5$）共 10 个非零幅值，连续幅值检验的数值设置见附录 B。

比较标称滤波（NOM）、点补偿（PC）和增广偏置滤波（AF）。PC 在连续幅值区间内最大化对数似然比，超过门限后按估计偏差补偿；未触发时递推已有补偿量。每档以 20 000 条独立无攻击轨迹的全程最大统计量的 99% 经验分位数标定门限，两档分别为 8.7052 和 9.4180。AF 将偏置建模为随机游走，初始方差与增量方差均为 $10^{-4}\text{ cm}^2$；增量方差沿用独立开发试验从四个候选值中选定的取值。AF 在发送时结合触发概率匹配后验前两阶矩，未触发时按共享预测值作等效量测更新。各方法共用同一标称下行预测中心、原始观测信息集 $\mathcal{H}_t$ 及输出限幅。

固定起点试验从第 50 步施加偏置，$\pm0.25$、$\pm0.35$ cm 每档幅值各仿真 2 000 次，各触发参数另设 10 000 条无攻击轨迹。每条仿真轨迹含 2 000 个采样步。评价窗口为攻击开始后的 512 个采样点，即 $t=50,\ldots,561$。两液位平方误差之和在窗口与轨迹上取平均，得到平均 MSE。相对降幅以 NOM 为基准，窗口内未补偿者的等待时间记为 512 步。

### 4.2　典型轨迹中的动态补偿

图 2 给出 $Z=2\text{ cm}^{-2}$、$b=+0.35\text{ cm}$ 的一条仿真轨迹。第 50 步注入偏置后，接收端保持标称输出，直至第 231 步确认共同补偿方向。此后连续 16 步未触发，单位偏置响应随滤波递推衰减，补偿步长平滑回落。第 248 步量测到达后步长再次上升。可见，即使攻击幅值恒定，补偿量也需随当前估计偏差调整。图 2（d）中，逐步计算的条件均方误差改善量均不低于在线下界，非零补偿时下界为正，与定理 1 一致。

![](figures/fig2_mechanism.png)

**图 2　典型轨迹的估计误差、补偿步长及条件改善量**

**Fig. 2　Estimation errors, compensation step and conditional improvement**

注　纵轴估计误差定义为 $\hat{\mathbf{x}}_t-\mathbf{x}_t$。灰带表示首次补偿前等待期；代表轨迹的首次等待为该组中位数，中位数分母包含评价窗口内未启用样本；图 2（c）底部短线表示量测到达。

### 4.3　估计精度与条件误差

SIBC 的检验门限由系统模型和观测信息在线确定，无需无攻击样本离线标定。在两档固定起点攻击试验中，攻击后 512 步的平均 MSE 较标称滤波分别降低 15.3% 和 26.5%。每档 8 000 条仿真轨迹在 2 000 步内均未观察到单步条件均方误差增大。表 1 分别统计窗口内及全程至少发生一次单步条件均方误差增大的仿真轨迹数。实际窗口误差按两液位的平方误差之和计算，两类误差比较的数值余量均为 $10^{-10}\text{ cm}^2$。

**表 1　固定攻击起点下的估计性能**

**Table 1　Estimation performance for a fixed attack onset**

| $Z$ | 方法 | 512 步 | 1 000 步 | 1 950 步 | 降幅 / % | 等待 / 步 | 窗口未启用 / 条（%） | 窗口单步增大 / 条 | 全程单步增大 / 条 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | NOM | 0.05324 | 0.05331 | 0.05338 | — | — | 8000 (100.00%) | 0 | 0 |
|  | PC | 0.04046 | 0.03851 | 0.03751 | 24.0 | 110 | 26 (0.33%) | 810 | 810 |
|  | AF | 0.04217 | 0.04005 | 0.03864 | 20.8 | — | 0 (0.00%) | 7373 | 7766 |
|  | SIBC | 0.04510 | 0.04170 | 0.03954 | 15.3 | 197 | 193 (2.41%) | 0 | 0 |
| 4 | NOM | 0.05155 | 0.05169 | 0.05172 | — | — | 8000 (100.00%) | 0 | 0 |
|  | PC | 0.03361 | 0.03218 | 0.03145 | 34.8 | 63 | 0 (0.00%) | 980 | 980 |
|  | AF | 0.03919 | 0.03651 | 0.03425 | 24.0 | — | 0 (0.00%) | 7548 | 7957 |
|  | SIBC | 0.03791 | 0.03488 | 0.03309 | 26.5 | 124 | 2 (0.03%) | 0 | 0 |

注　三列步数均从攻击起点计，数值为相应时段平均 MSE（cm²）。降幅、等待与窗口统计按攻击后 512 步计算。$Z$ 单位为 $\text{cm}^{-2}$。表中固定起点攻击每档 $8\,000$ 条轨迹，窗口为攻击后的 512 步；窗口未启用比例以该分母计算，窗口列和全程列分别统计至少一次单步条件 MSE 增大的轨迹数，全程为 2 000 步。窗口内实际估计误差高于标称滤波的轨迹数（NOM/PC/AF/SIBC）在 $Z=2$ 时为 0/521/675/165 条，在 $Z=4$ 时为 0/171/693/30 条。等待为中位步数，AF 连续修正。

![](figures/fig3_mean_mse.png)

**图 3　固定起点攻击后 1 950 步的平均 MSE**

**Fig. 3　Mean MSE over 1950 post-onset samples**

注　每档 8 000 条固定起点攻击轨迹。细线为逐时刻均值，主线为 15 步居中滑动均值。

图 3 中，SIBC 在方向确认前保持标称输出，故早期误差下降慢于 PC。在 $Z=4\text{ cm}^{-2}$ 下，SIBC 后期逐渐接近 PC，窗口平均 MSE 低于 AF。两档试验中，SIBC 的实际窗口误差高于标称滤波的轨迹比例也低于 PC 和 AF。少数轨迹的实际误差仍随当次后验残差波动，条件均方误差则衡量给定观测信息下补偿的期望改善量。

将 PC 门限提高至 99.95% 经验分位数（两档分别为 11.4572 和 12.4140）后，$Z=2,4\text{ cm}^{-2}$ 下的无攻击误补偿分别为 9/10 000 和 6/10 000 条，与 SIBC 的 9/10 000 和 11/10 000 条可直接对照。对应攻击试验的窗口平均 MSE 降幅为 22.50% 和 33.84%，首次补偿中位等待为 144 步和 82 步；每档 8 000 条攻击轨迹中，出现单步条件均方误差增大的轨迹数（窗口内／全程）分别为 570/570 和 720/720 条。该对照表明，仅提高点补偿门限仍不能消除参数辨识不足时的过量补偿。

在线计算在 Intel Core Ultra 9 285H 处理器上完成，接收端采用 MSVC 编译的 C++17 单线程双精度实现。对并行批次中每档前 50 条正向大偏置轨迹的接收端单线程耗时作统计，两档平均单步耗时为 0.247、2.992 ms，量测到达步平均耗时为 4.472、29.157 ms，P99 为 8.937、82.243 ms，最大值为 44.889、386.971 ms，各样本的实测耗时均低于 1 s 采样周期。每档 8 000 条固定起点攻击轨迹的上行发送率为 5.13% 和 9.36%；评价窗口内平均接收量测数为 26.2 和 48.0 包。在全程发生非零补偿的轨迹中，从注入偏置至首次补偿（含当步）平均收到受攻击量测 10.8 和 12.5 包。发送率仅计上行量测，不含下行预测反馈与触发标志同步开销。候选序号数随发送次数线性增加。

从第 50 步施加偏置起计数，主试验覆盖 1 950 步。延长评价窗口后，等待期占比下降，SIBC 与 PC 的平均 MSE 差距缩小（表 1）。为比较完整的攻击后 2 000 和 3 000 步，每档从四个固定幅值组各取编号最小的 25 条仿真轨迹，将总长度延至 3 050 步，四种方法共用量测与噪声，PC 沿用主试验门限。攻击后 2 000 步内，$Z=2$ 时 SIBC、AF、PC 的平均 MSE 分别为 0.03859、0.03811、0.03647 cm²，$Z=4$ 时分别为 0.03248、0.03302、0.03102 cm²。对这组配对轨迹，攻击后 3 000 步的 SIBC 平均 MSE 在三个长窗口中最低。此时其样本均值在较高触发频率下低于 AF，两档均高于 PC。各档 100 条配对轨迹给出的 SIBC 与 AF 差值的 95% 分层自助区间在 2 000 步窗口均包含零。

### 4.4　幅值区间对过量补偿的影响

随机攻击仿真轨迹长 2 000 步，攻击起点在第 0 至 224 步间等概率抽取。偏置幅值在 $0.10$–$0.20$、$0.20$–$0.30$、$0.30$–$0.35\text{ cm}$ 三组内均匀抽取，各组正负幅值各 1 000 条。对照方法沿用 SIBC 的补偿时刻、方向和限幅，递推最近一次通过检验时的点估计偏差，以其在该方向上的非负投影计算步长。

**表 2　相同补偿时刻与方向下两种步长的比较**

**Table 2　Step sizes compared at matched compensation times and directions**

| $Z$ | 幅值 / cm | 步长 | MSE 降幅 / % | 窗口 / 全程¹ | 窗口误差² | 启用率 / % |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | 全部 | 点估计 | 13.29 | 46 / 59 | 668 | 86.50 |
|  |  | 区间 | 9.75 | 2 / 2 | 268 | 86.50 |
|  | 0.10–0.20 | 点估计 | 2.54 | 45 / 58 | 361 | 65.10 |
|  |  | 区间 | 1.41 | 1 / 1 | 172 | 65.10 |
|  | 0.20–0.30 | 点估计 | 12.42 | 0 / 0 | 227 | 96.30 |
|  |  | 区间 | 8.64 | 0 / 0 | 76 | 96.30 |
|  | 0.30–0.35 | 点估计 | 21.84 | 1 / 1 | 80 | 98.10 |
|  |  | 区间 | 16.74 | 1 / 1 | 20 | 98.10 |
| 4 | 全部 | 点估计 | 21.98 | 31 / 32 | 412 | 97.17 |
|  |  | 区间 | 18.09 | 3 / 3 | 149 | 97.17 |
|  | 0.10–0.20 | 点估计 | 6.40 | 29 / 30 | 322 | 91.60 |
|  |  | 区间 | 3.90 | 1 / 1 | 132 | 91.60 |
|  | 0.20–0.30 | 点估计 | 20.81 | 1 / 1 | 77 | 99.95 |
|  |  | 区间 | 16.60 | 1 / 1 | 14 | 99.95 |
|  | 0.30–0.35 | 点估计 | 32.97 | 1 / 1 | 13 | 99.95 |
|  |  | 区间 | 28.45 | 1 / 1 | 3 | 99.95 |

注　每档 6 000 条随机起点仿真轨迹，各幅值组含 2 000 条。¹ 在 512 步窗口和 2 000 步全程内至少出现一次单步条件均方误差增大的轨迹数。² 实际窗口估计误差高于标称滤波的轨迹数。启用率为窗口内出现非零补偿的比例。

在相同补偿时刻和方向下，采用区间步长使两档试验的平均 MSE 降幅分别减少 3.54 和 3.88 个百分点，窗口内发生单步条件均方误差增大的轨迹数则分别减少 95.7% 和 90.3%。实际窗口估计误差高于标称滤波的轨迹数均减少一半以上。两种步长的差异主要出现在小幅值组。该组在窗口内的启用率最低，反映了微弱偏置下确认方向所需的等待。当观测仍与较宽的幅值范围相符时，点估计可能高估偏差，区间步长只修正各候选偏差沿给定方向共有的分量。

在每档 10 000 条无攻击仿真轨迹中，两种步长在相同轨迹上误启动。在 $Z=2$ 下，区间步长和点估计步长的最大单步条件损失分别为 0.93 和 96.54 $\times10^{-3}\text{ cm}^2$。在 $Z=4$ 下，区间步长和点估计步长的最大单步条件损失分别为 10.70 和 102.61 $\times10^{-3}\text{ cm}^2$。

随机起点试验也揭示了误选方向的代价。$Z=2$ 时有 2 条仿真轨迹在攻击前误启动，各轨迹全程出现单步条件均方误差增大的累计步数为 1739–1823 步，单步损失峰值为 6.270–9.020 $\times10^{-3}\text{ cm}^2$。$Z=4$ 时有 3 条仿真轨迹在攻击前误启动，各轨迹全程出现单步条件均方误差增大的累计步数为 44–1839 步，单步损失峰值为 0.037–0.094 $\times10^{-3}\text{ cm}^2$。定理 1 约束误启动的概率，误启动后的持续时间仍需单独考察。

## 5　结论

攻击参数尚未唯一确定时，仍可依据估计偏差递推关系计算各候选起始时刻的偏置响应。安全区间偏置补偿方法（SIBC）利用可信触发标志与接收量测的联合似然在线检验补偿方向并更新幅值区间。对给定补偿方向，区间最小投影给出可补偿的充要条件；在输出限幅约束下，步长 $\lambda_t=\min\{s_t,\bar{\lambda}\}$ 最大化最坏情形下的条件 MSE 改善量。在模型、触发信息与连续幅值检验满足定理条件时，对任一固定真实参数，以至少 $1-\varepsilon$ 的概率，有限时域内各步条件 MSE 不高于标称估计，非零补偿的改善量不小于补偿量二范数的平方。

在 2 000 步固定起点仿真中，$Z=2,4\text{ cm}^{-2}$ 时评价窗口平均 MSE 分别下降 15.3% 和 26.5%，且 SIBC 在全部固定起点攻击轨迹中均未出现单步条件 MSE 增大。随机起点同补偿时刻与方向的对照中，SIBC 将 2 000 步内出现单步条件 MSE 增大的轨迹数从 59 条减至 2 条，从 32 条减至 3 条，减少主要来自小幅值组。随机起点仿真仍出现攻击前误启动并持续发生条件均方误差增大的轨迹，表明低概率误启动后的方向停用仍需研究。本文方法面向标量量测、恒定偏置攻击和开环监测输出；后续将考察新到达量测触发的误选方向停用机制，并拓展到多维量测、闭环反馈和更长估计时域。

## 附录 A　观测似然与概率界证明

**单步似然。**　记 $\varphi_{S}$ 为均值为零、方差为 $S$ 的高斯密度。对每个已到达的序号 $j$，令

$$S_{t} = \mathbf{C}\mathbf{P}_{t}^{-}\mathbf{C}^{\mathsf{T}} + R,\quad\quad r_{j,t} = \mathbf{CA}\mathbf{G}_{j,t - 1}.$$

由式（5），在候选参数 $(j,b)$ 下，原始量测的预测均值为 ${\widehat{y}}_{t}^{-} - br_{j,t}$。收到量测时，记 $\tilde{y}_{t} = z_{t} - {\widehat{y}}_{t}^{-}$，$\mu_{j,t} = b\left( 1 - r_{j,t} \right)$。还原后的原始量测相对于其预测均值的新息为 $\tilde{y}_{t} - \mu_{j,t}$，而传感器作出发送决定时使用的新息为 $\tilde{y}_{t} - b$。故发送并收到 $z_{t}$ 的联合密度为

$$p_{j,b,t}\left( 1,z_{t} \right) = \varphi_{S_{t}}\left( \tilde{y}_{t} - \mu_{j,t} \right)\, g\left( \tilde{y}_{t} - b \right).$$

未触发时，将原始量测的预测密度与未触发概率相乘，对量测积分得

$$p_{j,b,t}(0) = \frac{\exp\left\lbrack - b^{2}r_{j,t}^{2}/\left( 2\left( S_{t} + 1/Z \right) \right) \right\rbrack}{\sqrt{1 + ZS_{t}}}.$$

以上均以先前观测信息为条件。取 $b = 0$ 可得无攻击时的相应密度或概率。将两者之比取自然对数，得到本步对 $\ell_{j,t}(b)$ 的增量。发送时增量为

$$\frac{2\tilde{y}_{t}\mu_{j,t} - \mu_{j,t}^{2}}{2S_{t}} + \ln\frac{g\left( \tilde{y}_{t} - b \right)}{g\left( \tilde{y}_{t} \right)}.$$

未触发时增量为 $- b^{2}r_{j,t}^{2}/\left\lbrack 2\left( S_{t} + 1/Z \right) \right\rbrack$，仅凭该项无法分辨偏置的正负。第 $j$ 次发送以前该候选的对数似然比为零，从第 $j$ 次发送起逐步累加。

**多次检验的概率界。**　为说明重复检验为何可以共用一个风险上限 [28]，考虑如下辅助试验。观测开始前独立于初态、噪声及触发随机数，以概率 $\pi_{j}w_{r}$ 选定 $(j,r)$。从第 $j$ 次发送起，每次发送均在量测上叠加 $b_{r}$。每步先由此前观测信息计算共享预测值，传感器依据原始量测作出发送决定，再按已有发送次数处理量测。该试验无需预知将来的发送时刻。

记这一试验的概率分布为 $\mathbb{Q}$。给定截至时刻 $t$ 的历史观测序列，若 $j > n_{t}$，其似然与无攻击时相同。若 $j \leq n_{t}$，其似然为无攻击时的似然乘以 $\exp\left\lbrack \ell_{j,t}\left( b_{r} \right) \right\rbrack$。对预先选取的各个分支加权求和，得辅助试验的观测联合概率密度 $q^{(t)} = p_{0}^{(t)}E_{t}$，其中 $p_{0}^{(t)}$ 为无攻击时的观测联合概率密度。

将尚未受攻击时的对数似然比记为零。对任一固定的真实参数 $\theta$，令 $A_{t}$ 表示真实参数在第 $t$ 步首次不满足式（11）。此时

$$p_{\theta}^{(t)} < \varepsilon E_{t}p_{0}^{(t)} = \varepsilon q^{(t)}.$$

在 $A_{t}$ 上对触发标志求和并对收到的量测积分，得 $\Pr_{\theta}\left( A_{t} \right) \leq \varepsilon\mathbb{Q}\left( A_{t} \right)$。一条观测序列至多有一个首次不满足条件的时刻，所以

$$\Pr_{\theta}\left( \underset{t = 0}{\bigcup^{T - 1}}A_{t} \right) \leq \varepsilon\sum_{t = 0}^{T - 1}\mathbb{Q}\left( A_{t} \right) \leq \varepsilon.$$

以上比较在相同观测序列上逐步进行。恰使无攻击发送密度为零的单个量测值在任一固定参数下出现的概率均为零。真实幅值无需落在参考节点上。

## 附录 B　连续幅值检验的计算

对固定的 $j,t$，记 $f(b) = \ell_{j,t}(b)$。附录 A 中高斯密度产生的项为关于 $b$ 的凹二次函数或常数。对第 $j$ 次发送及以后各次发送，用 $b = \tilde{y}_{s}$ 分割待检区间。这些点的发送概率为零，$f(b) = - \infty$。

令 $\psi(x) = \ln g(x)$，$u = Zx^{2}/2 > 0$。由式（2）有

$$\psi''(x) = Z\frac{\exp(u)(1 - 2u) - 1}{\left\lbrack \exp(u) - 1 \right\rbrack^{2}} < 0.$$

因 $\exp(u)(1 - 2u)$ 在零处为 1，此后严格递减，上式成立。每个序号至少有一个发送项，故各段内部的 $f$ 严格凹。设可能取得最大值的区间为 $\lbrack l,r\rbrack$，中点为 $m$。由切线上界 [30]，

$$\max_{b \in \lbrack l,r\rbrack}f(b) \leq f(m) + \frac{1}{2}(r - l)\left| f'(m) \right|.$$

若上界低于 $h_{t}$，即可排除整段。若 $f(m) \geq h_{t}$，则投影下界不成立。其余情形根据导数符号保留可能取得最大值的半段。导数为零时中点即为极大点，仅余一点时直接比较该点的函数值。任一分段无法判定时，均不接受该下界。

对固定方向，随着 $\zeta$ 减小，式（13）的待检区间逐渐缩小。若某个正下界通过检验，则所有更小的正下界也通过。故可在给定精度内二分选取已通过检验的下界。二分过程中只需保留已通过检验的最大值，无需求出使式（13）成立的精确上确界。

**数值设置。**　搜索步距为 $0.00025\|\mathbf d_{\mathrm{new}}\|_1\text{ cm}$，搜索上界由本步超过门限的候选网格参数的最小投影给出。每段最多二分 58 次，对数似然比较余量为 $10^{-9}$。检验失败或数值未决时不接受新下界。双精度比较余量用于工程计算，不构成对全部浮点舍入误差的形式化证明。在两档各 50 条仿真轨迹的 2 000 个采样步上复核正式实现，独立导数检验核查了 14,166 个通过的投影下界，未发现被排除区间中仍满足似然门限的幅值。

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

**Abstract**　A safe interval bias compensation (SIBC) method is proposed for stochastic event-triggered remote state estimation under constant bias attacks whose onset time and amplitude are not known. The receiver uses the filter-error dynamics to separate the unknown attack amplitude from the unit bias response. A joint likelihood of trusted triggering indicators and received measurements sets an online threshold without attack-free calibration, tests candidate correction directions, and updates attack-amplitude intervals for candidate onset times. At each sample, the minimum projection of the state-estimation bias gives a necessary and sufficient compensability condition and the step that maximizes the worst-case conditional mean-square error (MSE) reduction subject to an output bound. Under an accurate model, trusted triggering indicators and downlink predictions, and valid continuous-amplitude tests, for any fixed true attack parameter the conditional MSE is no greater than that of the nominal estimate at every time in a finite horizon with probability at least $1-\varepsilon$. On the same event, every nonzero correction reduces the conditional MSE by at least the squared Euclidean norm of the correction. In two-tank simulations at $\varepsilon=0.01$, the window-averaged MSE for fixed-onset attacks decreases by 15.3% and 26.5% relative to the nominal estimate at $Z=2$ and $4\text{ cm}^{-2}$, respectively, with no observed single-step conditional MSE increase over the 2000-step horizon. Matched random-onset comparisons show that interval-based steps mitigate overcompensation under small biases. On 100 paired trajectories per setting, SIBC attained its lowest mean MSE among post-onset windows of 1000, 2000, and 3000 samples at 3000 samples (0.03819 and 0.03206 cm², respectively).

**Key words**　stochastic event triggering; remote state estimation; false data injection attack; interval compensation; conditional mean-square error
