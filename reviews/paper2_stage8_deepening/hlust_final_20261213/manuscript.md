# 随机事件触发远程状态估计中的恒定偏置攻击补偿

**摘要**　随机事件触发远程状态估计中，上行量测间歇到达。恒定偏置的起点与幅值尚未辨明时，按单一参数估计修正可能增大估计误差。本文设计攻击幅值区间补偿器（SIBC）。接收端递推单位偏置响应，根据可信触发标志与接收量测的联合似然检验补偿方向并收紧攻击幅值区间，检验门限在线确定。各采样时刻按估计偏差在给定方向上的最小投影计算限幅步长。在模型准确、触发标志可信且连续幅值检验有效的条件下，对任一固定真实攻击参数，以至少 $1-\varepsilon$ 的概率保证有限时域各时刻的条件均方误差不高于标称估计，非零补偿的改善量至少为补偿量二范数的平方。双容液位仿真中，$\varepsilon=0.01$ 时，两档触发参数下固定起点试验的窗口平均均方误差较标称估计分别降低 15.3% 和 26.5%，评价窗口内均未观察到单步条件均方误差增大。随机起点试验表明，区间步长可减轻小幅值攻击下的过量补偿。

**关键词**　随机事件触发；远程状态估计；虚假数据注入攻击；区间补偿；条件均方误差

**中图分类号**　TP273　　　　　**文献标志码**　A

## 0　引言

在化工过程监测、智能电网等网络化控制系统中，现场传感器通常通过通信网络将采集的量测数据传输至远端估计器。受通信带宽和节点能耗限制，如何在保证状态估计精度的同时减少量测传输次数，是远程状态估计中的重要问题。当量测值接近其预测值时，新息较小，相应的状态估计修正量也较小，但逐周期传输仍会占用通信资源。为减少不必要的传输，可采用事件触发机制，根据量测与预测值之间的偏差决定是否发送量测。其中，高斯型随机事件触发机制使量测的发送概率随新息幅值的增大而增大，接收端可利用未触发信息进行状态估计，并在线性高斯条件下保持卡尔曼滤波的递推结构[1]。围绕通信受限条件下的远程状态估计，已有研究进一步考虑了新息量化、多传感器调度、非线性状态估计及后验信息的利用等问题[2–5]。

开放的通信网络使远程状态估计面临虚假数据注入等安全威胁。已有研究分别考虑了统计隐蔽性约束下的欺诈攻击[6]和基于水印的攻击检测方法[7]，并针对随机事件触发机制研究了攻击策略、估计误差演化及相应的防护措施[8–14]。检测到异常后，接收端仍需确定如何修正当前的状态估计。以恒定偏置攻击为例，攻击者自某一时刻起，在量测传输过程中持续注入恒定偏置。受攻击量测参与滤波更新后，会通过滤波增益引入状态估计偏差，即使后续时刻没有新的量测到达，已有的估计偏差仍会随滤波过程发生变化。因此，即使攻击幅值保持恒定，各时刻所需的补偿量也可能不同。

在传感器依据原始量测作出触发决定、攻击者仅能篡改上行量测的情况下，当次触发标志仍反映原始量测与预测值之间的关系，接收端可结合可信触发标志和接收量测，判断候选攻击参数与历史观测序列是否相符。此外，受攻击量测更新远端估计后，还可能使反馈给传感器的先验量测预测值发生偏移，进而改变后续时刻的触发概率，因此，后续未触发信息同样可为攻击幅值的辨识提供依据。

针对未知偏置及数据篡改下的状态估计问题，递推滤波方法可用于未知偏置的在线估计[15]，广义似然比方法可用于突变检测及突变参数估计[16]。在量化通信和切换观测条件下，相关研究进一步利用编码信息或篡改过程的转移规律实现攻击辨识与补偿[17–21]。此外，多源观测的时空关联[22–23]、间歇数据认证[24]、状态约束[25]、集员融合[26]及节点间残差交换[27]也为攻击条件下的状态估计提供了有效途径。然而，当攻击参数的辨识结果仍存在较大不确定性时，依据单一参数估计所确定的补偿量，未必能够改善其他可能攻击参数下的估计性能，对于缺乏冗余观测的单传感器系统，这一问题在量测间歇传输的情况下尤为突出。

在随机事件触发机制下，相邻两次量测传输可能相隔多个采样周期，有限的历史观测序列往往难以唯一确定攻击起始时刻及幅值。然而，攻击参数的唯一辨识并非实施有效补偿的必要条件。例如，当攻击始于相邻两次量测传输之间时，对于相同的攻击幅值，不同的攻击起始时刻可能产生相同的状态估计偏差，即使不同攻击参数对应的估计偏差存在差异，只要能够确定一个共同的补偿方向并合理限制补偿量，仍有可能改善各候选攻击参数下的估计性能。因此，在攻击参数尚未唯一确定时，如何利用可信触发信息判断补偿的可行性，并确定具有估计性能保证的补偿量，是本文研究的主要问题。

本文设计攻击幅值区间补偿器（SIBC）。可信触发标志与接收量测的联合似然用于检验补偿方向和更新各候选起点的幅值区间，检验门限由模型、观测信息与风险参数在线确定。各候选偏差沿给定方向的最小投影决定可补偿性和限幅步长，参数保留概率界可进一步转化为有限时域条件均方误差保证[28]。补偿量作用于远端估计输出。

## 1　系统模型与补偿目标

### 1.1　随机事件触发与量测攻击

考虑离散时间线性系统


$$
\begin{matrix}
\mathbf{x}_{t + 1} & = \mathbf{A}\mathbf{x}_{t} + \mathbf{B}\mathbf{u}_{t} + \mathbf{w}_{t}, \\
y_{t} & = \mathbf{C}\mathbf{x}_{t} + v_{t}.
\end{matrix}\tag{1}
$$

其中，$\mathbf{x}_{t} \in \mathbb{R}^{n}$ 为系统状态，$\mathbf{u}_{t}$ 为已知输入，$y_{t}$ 为标量量测。系统矩阵已知，$\left( \mathbf{A},\mathbf{C} \right)$ 可观。

**假设 1**　$\mathbf{x}_{0} \sim \mathcal{N}\left( \mathbf{m}_{0},\mathbf{P}_{0} \right)$。过程噪声 $\mathbf{w}_{t}$ 与量测噪声 $v_{t}$ 为相互独立的零均值高斯白噪声，均与初态独立。协方差分别为 $\mathbf{Q}$ 和 $R$，其中 $\mathbf{P}_{0} \succ 0$，$\mathbf{Q} \succcurlyeq 0$，$R > 0$。

在时刻 $t$，接收端将先验量测预测值 ${\widehat{y}}_{t}^{-} = \mathbf{C}{\widehat{\mathbf{x}}}_{t}^{-}$ 反馈给传感器。传感器以概率 [1]


$$
g\left( y_{t} - {\widehat{y}}_{t}^{-} \right) = 1 - \exp\left\lbrack - Z\left( y_{t} - {\widehat{y}}_{t}^{-} \right)^{2}/2 \right\rbrack\tag{2}
$$

发送量测。这里 $Z > 0$ 为触发参数。记发送为 $\gamma_{t} = 1$，未触发为 $\gamma_{t} = 0$。各时刻触发所用的随机数相互独立，并与初态及噪声独立。

**假设 2**　收发时钟同步，触发标志、时间戳和下行预测值可信，已发送的量测均能到达。攻击者只能在发送决定作出后改写上行量测值。

传感器接收的下行预测值与远端发送值一致。该预测值仍可能受先前受攻击量测影响。

设攻击从未知时刻 $k$ 开始，持续至观测结束。对每次发送的量测，接收端在 $t < k$ 时收到 $z_{t} = y_{t}$，在 $t \geq k$ 时收到 $z_{t} = y_{t} + b$。未知常数 $b$ 满足 $|b| \leq b_{\max}$，其中 $b_{\max} > 0$ 已知。取 $b = 0$ 表示无攻击。

![](figures/fig1_system.png)

**图 1　事件触发下的量测传输、标称滤波与输出补偿**\
Fig. 1 Measurement transmission, nominal filtering and output compensation

### 1.2　标称估计与补偿输出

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

未触发时，标称新息为零，${\widehat{\mathbf{x}}}_{t} = {\widehat{\mathbf{x}}}_{t}^{-}$，但估计误差协方差仍需更新。

输出补偿器根据 $\mathcal{H}_t$ 计算补偿量 $\mathbf{a}_t$，远端估计输出为


$$
\begin{gathered}\hat{\mathbf{x}}_t^c=\hat{\mathbf{x}}_t-\mathbf{a}_t,\\ \|\mathbf{a}_t\|_1\le a_{\max}.\end{gathered}\tag{3}
$$

其中，$a_{\max} > 0$ 为补偿量上限。下一步预测仍使用 ${\widehat{\mathbf{x}}}_{t}$。补偿后的估计仅供监测使用，不反馈给传感器，也不参与控制输入的计算。

### 1.3　补偿目标

设真实攻击参数为 $\theta = (k,b)$。给定观测信息集 $\mathcal{H}_{t}$，用条件均方误差衡量估计值 $\boldsymbol{\xi}$ 的精度，

$$J_{t}\left( \boldsymbol{\xi} \right) = \mathbb{E}_{\theta}\left\lbrack \Vert \boldsymbol{\xi} - \mathbf{x}_{t} \Vert_{2}^{2} \mid \mathcal{H}_{t} \right\rbrack.$$

补偿前后的条件均方误差之差记为 $\Delta_t$。本文在预设概率 $1-\varepsilon$ 下要求有限时域内各步 $\Delta_t\geq0$，且非零补偿满足 $\Delta_t>0$。


## 2　补偿方向与步长

### 2.1　沿给定方向补偿的条件

记条件均值为 $\hat{\mathbf{x}}_t^\theta=\mathbb{E}_\theta[\mathbf{x}_t\mid\mathcal{H}_t]$，标称估计的条件偏差为

$$\boldsymbol{\delta}_{t} = {\widehat{\mathbf{x}}}_{t} - {\widehat{\mathbf{x}}}_{t}^{\theta}.$$

取 $\|\mathbf{d}\|_2=1$，令 $\mathbf{a}_t=\lambda\mathbf{d}$，其中 $\lambda\geq0$。展开条件均方误差差得


$$
\begin{aligned}\Delta_t&=J_t(\hat{\mathbf{x}}_t)-J_t(\hat{\mathbf{x}}_t^{\mathrm c})\\&=2\mathbf{a}_t^{\mathsf T}\boldsymbol{\delta}_t-\|\mathbf{a}_t\|_2^2\\&=\lambda(2\mathbf{d}^{\mathsf T}\boldsymbol{\delta}_t-\lambda).\end{aligned}\tag{4}
$$

沿给定方向存在严格改善的正步长，当且仅当 $\mathbf{d}^{\mathsf T}\boldsymbol{\delta}_t>0$。此时严格改善的范围为 $0<\lambda<2\mathbf{d}^{\mathsf T}\boldsymbol{\delta}_t$，再由式（3）限制补偿幅值。

### 2.2　由攻击幅值求估计偏差

当步偏置通过量测更新的滤波增益进入估计，历史偏差随预测与条件更新传播。两项作用均与恒定攻击幅值线性相关。

首个受攻击量测相同的起点可合并。若第 10 至 12 步未触发、第 13 步发送，则第 10 步和第 12 步开始的同幅值攻击对应同一首个受攻击量测，估计偏差和历史观测序列的似然相同。

记截至本步共发送 $n_{t}$ 次，用 $j$ 表示首个受攻击量测的发送序号，$t_{j}$ 表示其发送时刻。每当新量测到达，接收端就增加一个候选序号。对尚未影响任何一次发送的攻击，当前偏差为零。

**引理 1**　设首个受攻击量测是第 $j$ 次发送的量测。在假设 1、2 下，当 $t \geq t_{j}$ 时，


$$
\begin{matrix}
\boldsymbol{\delta}_{t} & = b\mathbf{G}_{j,t}, \\
\mathbf{G}_{j,t} & = \mathbf{F}_{t}\mathbf{G}_{j,t - 1} + \gamma_{t}\mathbf{K}_{t},
\end{matrix}\tag{5}
$$

其中，$\mathbf{F}_{t} = \left( \mathbf{I} - \mathbf{K}_{t}\mathbf{C} \right)\mathbf{A}$，$\mathbf{G}_{j,t_{j} - 1} = \mathbf{0}$。向量 $\mathbf{G}_{j,t}$ 称为单位偏置响应，表示从第 $j$ 次发送起，每个上传量测均叠加单位偏置所引起的估计偏差。

**证明**　将标称滤波与已知真实参数时的滤波进行比较。两者依据同一历史观测序列作预测，使用相同的输入。记两者的先验估计之差为 $\boldsymbol{\delta}_{t}^{-}$，则 $\boldsymbol{\delta}_{0}^{-} = \mathbf{0}$，此后 $\boldsymbol{\delta}_{t}^{-} = \mathbf{A}\boldsymbol{\delta}_{t - 1}$。

若收到量测，已知参数时可由 $z_{t} - b$ 还原原始量测。给定原始量测后，发送决定不再提供额外的状态信息。两种滤波的量测更新相减，得

$$\boldsymbol{\delta}_{t} = \left( \mathbf{I} - \mathbf{K}_{t}\mathbf{C} \right)\boldsymbol{\delta}_{t}^{-} + \mathbf{K}_{t}b.$$

若未触发，两者均以共享预测值作等效量测。标称滤波的新息为零，已知参数时的等效新息为 $\mathbf{C}\boldsymbol{\delta}_{t}^{-}$，故

$$\boldsymbol{\delta}_{t} = \boldsymbol{\delta}_{t}^{-} - \mathbf{K}_{t}\mathbf{C}\boldsymbol{\delta}_{t}^{-}.$$

两种滤波在相同触发标志下的协方差递推相同，因而增益相同。由首次受攻击量测到达前偏差为零，合并上两式即得式（5）。

### 2.3　根据幅值区间计算补偿步长

设补偿方向为 $\mathbf{d}$，保留的发送序号组成集合 $\mathcal{J}$。每个序号 $j$ 对应一个攻击幅值区间 $\left\lbrack L_{j},U_{j} \right\rbrack$。

令 $q_{j,t} = \mathbf{d}^{\mathsf{T}}\mathbf{G}_{j,t}$。固定序号 $j$ 后，偏差在该方向上的投影为 $bq_{j,t}$。它是幅值 $b$ 的线性函数，最小值必在区间端点取得。再对所有保留序号取最小值，得


$$
s_{t} = \min_{j \in \mathcal{J}}\min\{ L_{j}q_{j,t},U_{j}q_{j,t}\}.\tag{6}
$$

未触发时，方向和幅值区间不变，但 $\mathbf{G}_{j,t} = \mathbf{F}_{t}\mathbf{G}_{j,t - 1}$。因此，未收到量测也要重算 $s_{t}$。

**命题 1**　给定单位方向 $\mathbf{d}$ 和非空的保留区间集合。存在使各区间内所有参数对应的条件均方误差均严格减小的正步长，当且仅当 $s_{t} > 0$。此时满足限幅约束的有效步长为

$$0 < \lambda < 2s_{t},\quad\quad\lambda \leq \bar{\lambda} = \frac{a_{\max}}{\Vert \mathbf{d} \Vert_{1}}.$$

在这些步长中，使最坏情形下的条件均方误差下降最多的步长为


$$
\lambda_{t} = \min\{ s_{t},\bar{\lambda}\}.\tag{7}
$$

当 $s_{t} \leq 0$ 时，取 $\lambda_{t} = 0$。

**证明**　由式（4）和（6），对任意 $\lambda \geq 0$，所有保留区间上条件均方误差的最小改善量为


$$
\lambda\left( 2s_{t} - \lambda \right) = s_{t}^{2} - \left( \lambda - s_{t} \right)^{2}.\tag{8}
$$

当且仅当 $0 < \lambda < 2s_{t}$ 时，上式为正。再由式（3）得到限幅条件。由等号右端可知，步长越接近 $s_{t}$，最小改善量越大，故得式（7）。

若限幅不起作用，接收端沿给定方向恰好减去各候选偏差共有的最小分量。此时，投影最小的偏差在该方向上的分量被抵消，其余偏差在该方向上的分量仍为非负。

## 3　补偿方向与幅值区间的确定

幅值区间和补偿方向由量测到达时的联合似然检验确定。

### 3.1　触发信息与接收量测的联合似然

若收到的量测 $z_t$ 已叠加偏置 $b$，则原始量测为 $z_t-b$。发送概率取决于该量测与先验量测预测值的差，因此触发标志也约束候选幅值。

未触发同样提供信息。先前被篡改的量测会影响反馈给传感器的预测值。若按某组参数推算，原始量测的预测均值与反馈值相差较大，则连续多步未触发的可能性较小。

记 $\ell_{j,t}(b)$ 为截至时刻 $t$ 的历史观测序列在候选参数 $(j,b)$ 与无攻击情形下的对数似然比。收到量测时，计入发送与接收量测的联合密度。未触发时，计入未触发概率。各步增量及其累加方法见附录 A。

给定风险参数 $0 < \varepsilon < 1$，按附录 A 计算参考似然比 $E_{t}$，取 $h_{t} = \ln\left( \varepsilon E_{t} \right)$ 为检验门限。称满足


$$
\ell_{j,t}(b) \geq h_{t}\tag{9}
$$

的参数在本步可行。门限随观测信息更新，无需用无攻击样本离线标定。无攻击时对应的对数似然比恒为零，故 $h_{t} \leq 0$ 时，现有观测信息尚不能排除估计偏差为零的情形。

### 3.2　方向检验与区间更新

**选择候选方向。**　量测到达且 $h_{t} > 0$ 时，在已到达的发送序号和预设的若干幅值中，选出对数似然比最大的一组参数 $\left( \widehat{j},\widehat{b} \right)$。若最大值超过门限且相应的估计偏差 $\mathbf{p} = \widehat{b}\mathbf{G}_{\widehat{j},t}$ 非零，取


$$
\mathbf{d}_{\mathrm{new}} = \mathbf{p}/ \Vert \mathbf{p} \Vert_{2}.\tag{10}
$$

**检验投影下界。**　令 $q_{j} = \mathbf{d}_{\mathrm{new}}^{\mathsf{T}}\mathbf{G}_{j,t}$。给定投影下界 $\zeta > 0$，要判断所有可行参数是否都满足 $bq_{j} > \zeta$，只需考察投影不超过 $\zeta$ 的幅值。

因此，对每个已到达的发送序号检验


$$
\max_{\substack{|b|\le b_{\max}\\bq_j\le\zeta}}\ell_{j,t}(b)<h_t,\quad j=1,\ldots,n_t.\tag{11}
$$

式（11）成立时，任何投影不超过 $\zeta$ 的参数都不满足式（9）。因此，只需检验各序号下的一段连续幅值，无需求出全部可行参数。随着 $\zeta$ 增大，待检区间不会缩小，故可用二分法求取通过检验的正下界，见附录 B。

**收紧幅值区间。**　首次确认正下界时，令各候选序号的初始区间为 $I_{j} = \left\lbrack - b_{\max},b_{\max} \right\rbrack$。为便于保存端点，将已确认的严格不等式放宽为非严格不等式，取


$$
I'_{j} = I_{j} \cap \{ b:bq_{j} \geq \zeta\}.\tag{12}
$$

若 $q_{j} > 0$，将下限改为 $\max\{ L_{j},\zeta/q_{j}\}$。若 $q_{j} < 0$，将上限改为 $\min\{ U_{j},\zeta/q_{j}\}$。若 $q_{j} = 0$ 或新下限大于新上限，交集为空。

首次确认正下界时，因 $h_{t} > 0$，已排除尚无量测受攻击的情形。此后式（12）只收紧已有区间，式（11）仍检验所有已到达的序号。保存的区间仅反映历次确认的投影约束，区间内的幅值未必都满足本步的似然条件。

### 3.3　接收端补偿算法

**算法 1　攻击幅值区间补偿器（SIBC）**

**初始化**　标称滤波器按第 1 节初始化。初始时无补偿方向和幅值区间。

**步骤 1　每步递推。**　更新标称估计。若收到量测，增加一个候选发送序号，其上一步响应和对数似然比置零。对各序号，先用上一步响应累加对数似然比，再按式（5）更新单位偏置响应。

**步骤 2　收到量测时更新方向和区间。**　若 $h_{t} > 0$，按式（10）选方向，用式（11）检验投影下界。检验通过且式（12）有非空交集时，保存新方向和全部非空区间，本步即可使用。

**步骤 3　每步计算补偿量。**　有可用区间时，按式（6）、（7）求步长，取 $\mathbf{a}_{t} = \lambda_{t}\mathbf{d}$，否则取零。输出 ${\widehat{\mathbf{x}}}_{t} - \mathbf{a}_{t}$。下一步预测仍使用标称估计 ${\widehat{\mathbf{x}}}_{t}$。

**注**　未触发或未确认新下界时，沿用已有方向和区间。若式（12）中的交集全部为空，保留原方向和区间，仅本步暂停补偿。

### 3.4　补偿后的条件均方误差

命题 1 对保留区间内的参数成立。为将这一结论用于真实攻击，需要说明经过多次更新后，真实幅值仍在相应的区间内。

**定理 1**　在假设 1、2 下，采用附录 A 的门限，且每次更新时式（11）均在连续幅值范围内成立。对任一固定攻击参数及给定的有限时域，以至少 $1 - \varepsilon$ 的概率，各时刻同时满足


$$
\Delta_{t} \geq \Vert \mathbf{a}_{t} \Vert_{2}^{2},\quad 0 \leq t < T.\tag{13}
$$

因此，在同一事件上，每次非零补偿均使条件均方误差严格减小。无攻击时，全程发生非零补偿的概率不超过 $\varepsilon$。

**证明**　由附录 A，以至少 $1 - \varepsilon$ 的概率，真实参数在给定时域内始终满足式（9）。以下在这一事件上讨论。

无攻击或首个受攻击量测尚未到达时，真实参数对应的对数似然比为零，故 $h_{t} \leq 0$。此时尚无可用区间，补偿量为零。

首次确认正下界时，首个受攻击量测必已到达，记其发送序号为 $j$。由式（9）、（11），真实幅值满足 $bq_{j} > \zeta$，故式（12）保留该幅值。此后每次更新均保留真实幅值，未更新时区间不变。因此，真实序号对应的区间始终非空，不会触发交集全空而暂停补偿的分支。

补偿时，由式（5）至（7）得

$$\mathbf{d}^{\mathsf{T}}\boldsymbol{\delta}_{t} \geq s_{t} \geq \lambda_{t} > 0.$$

代入式（4），有 $\Delta_{t} \geq \lambda_{t}\left( 2\lambda_{t} - \lambda_{t} \right) = \Vert \mathbf{a}_{t} \Vert_{2}^{2}$。未补偿时式（13）两端均为零，故式（13）成立。当 $b=0$ 时，在上述事件上全程无非零补偿，故无攻击时全时域内发生非零补偿的概率不超过 $\varepsilon$。

定理的比较以同一 $\mathcal{H}_t$ 为条件。单条轨迹的实际平方误差仍受后验残差影响。

## 4　双容液位仿真

### 4.1　仿真模型与参数设置

以两个容器相对于工作点的液位偏差为状态，传感器仅测量第一容器液位。采样周期为 $1\text{ s}$，采用离散模型

$$
\mathbf{A}=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\quad
\mathbf{B}=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
$$

取 $\mathbf{C}=[1,0]$、$\mathbf{m}_0=\mathbf{0}$、$\mathbf{P}_0=0.25\mathbf{I}$、$\mathbf{Q}=0.0025\mathbf{I}$、$R=0.02$，方差单位为 $\text{cm}^2$。归一化泵输入从 $[0.15,0.05]^{\mathsf T}$ 开始，每 60 步与 $[0.08,0.05]^{\mathsf T}$ 交替切换。取 $Z=2,4\text{ cm}^{-2}$，偏置先验为 $|b|\le0.35\text{ cm}$，输出限幅为 $1\text{ cm}$，风险参数 $\varepsilon=0.01$。

参考似然比在先验区间上取 41 个等距节点，权重正比于 $b_r^2$，两端权重减半后归一化。式（10）选取候选方向时使用 $\pm0.07l\text{ cm}$（$l=1,\ldots,5$）共 10 个非零幅值，连续幅值检验的数值设置见附录 B。

比较标称滤波（NOM）、点补偿（PC）和增广偏置滤波（AF）。PC 在量测到达时最大化候选参数的似然，超过门限后按估计偏差补偿。每档以 20 000 条独立无攻击轨迹的全程最大统计量的 99% 经验分位数标定门限，两档分别为 7.8489 和 8.4186。AF 将偏置建模为随机游走，初始方差与增量方差均为 $10^{-4}\text{ cm}^2$。AF 在发送时结合触发概率匹配后验前两阶矩，未触发时按共享预测值作等效量测更新。各方法共用观测信息集和输出限幅。

固定起点试验从第 50 步施加偏置，$\pm0.25$、$\pm0.35$ cm 每档幅值各仿真 2 000 次，各触发参数另设 10 000 条无攻击轨迹。每条轨迹含 1 000 个采样步。评价窗口为攻击开始后的 512 个采样点，即 $t=50,\ldots,561$。两液位平方误差之和在窗口与轨迹上取平均，得到平均 MSE。相对降幅以 NOM 为基准，窗口内未补偿者的等待时间记为 512 步。

### 4.2　典型轨迹中的动态补偿

图 2 取 $Z=2\text{ cm}^{-2}$、$b=+0.35\text{ cm}$ 下首次补偿等待时间等于组内中位数的一条轨迹。接收端在第 231 步确认补偿方向，此前保持标称输出。随后的 16 步未触发，单位偏置响应依滤波递推衰减，最小投影步长随之回落。第 248 步量测到达后，步长随偏差和幅值区间更新而变化。图 2（d）中，离线条件改善量包络式（13）的在线下界。

![](figures/fig2_mechanism.png)

**图 2　典型轨迹的估计误差、补偿步长及条件改善量**

**Fig. 2　Estimation errors, compensation step and conditional improvement**

注　灰带表示补偿前等待期，图 2（c）底部短线表示量测到达。

### 4.3　估计精度与条件误差

“条件增大”统计窗口内至少一步的条件 MSE 高于 NOM 的轨迹数，“实际增大”统计窗口 MSE 高于同轨迹 NOM 的轨迹数，比较余量均为 $10^{-10}\text{ cm}^2$。

**表 1　固定攻击起点下的估计性能**

**Table 1　Estimation performance for a fixed attack onset**

| $Z$ | 方法 | MSE / cm² | 降幅 / % | 等待 / 步 | 条件增大 / 次 | 实际增大 / 次 |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | NOM | 0.05324 | — | — | — | — |
| 2 | PC | 0.04023 | 24.4 | 100 | 913 | 509 |
| 2 | AF | 0.04217 | 20.8 | — | 7373 | 675 |
| 2 | SIBC | 0.04510 | 15.3 | 197 | 0 | 165 |
| 4 | NOM | 0.05155 | — | — | — | — |
| 4 | PC | 0.03344 | 35.1 | 57 | 1085 | 174 |
| 4 | AF | 0.03919 | 24.0 | — | 7548 | 693 |
| 4 | SIBC | 0.03791 | 26.5 | 124 | 0 | 30 |

注　$Z$ 单位为 $\text{cm}^{-2}$。等待为中位步数，AF 连续修正。

![](figures/fig3_mean_mse.png)

**图 3　固定起点下评价窗口内的平均 MSE**

**Fig. 3　Mean MSE within the evaluation window for a fixed attack onset**

注　细线为逐时刻均值，主线为 15 步居中滑动均值。

SIBC 在两档触发参数下均降低了平均 MSE，固定起点试验的评价窗口内未观察到单步条件 MSE 增大。等待方向确认使初期误差下降慢于 PC。$Z=4\text{ cm}^{-2}$ 时，SIBC 的窗口平均 MSE 低于 AF。实际平方误差改善量还包含 $2\mathbf{a}_t^{\mathsf T}(\hat{\mathbf{x}}_t^\theta-\mathbf{x}_t)$，该项的条件均值为零，单条轨迹上可正可负。

无攻击时，两档 SIBC 分别有 7 条和 11 条轨迹出现非零补偿。将 PC 标定分位数提高到 99.95% 后，无攻击误补偿次数与 SIBC 接近，攻击窗口内仍分别有 589 条和 806 条轨迹出现单步条件 MSE 增大。

在线计算在 Intel Core Ultra 9 285H 处理器上完成，接收端采用 MSVC 编译的 C++17 单线程双精度实现。100 条固定起点轨迹中，两档平均单步耗时分别为 0.017、0.178 ms，量测到达步均值为 0.305、1.747 ms，均低于 1 s 采样周期。候选序号数随发送次数线性增加。

### 4.4　幅值区间对过量补偿的影响

随机攻击仿真轨迹长 1 000 步，攻击起点在第 0 至 224 步间等概率抽取。偏置幅值在 $0.10$–$0.20$、$0.20$–$0.30$、$0.30$–$0.35\text{ cm}$ 三组内均匀抽取，各组正负幅值各 1 000 条。对照方法沿用 SIBC 的补偿时刻、方向和限幅，递推最近一次通过检验时的点估计偏差，以其在该方向上的非负投影计算步长。

**表 2　相同补偿时刻与方向下两种步长的比较**

**Table 2　Step sizes compared at matched compensation times and directions**

| $Z$ | 步长 | 降幅 / % | 条件增大 / 次 | 实际增大 / 次 |
| --- | --- | --- | --- | --- |
| 2 | 点估计 | 13.29 | 46 | 668 |
| 2 | 区间 | 9.75 | 2 | 268 |
| 4 | 点估计 | 21.98 | 31 | 412 |
| 4 | 区间 | 18.09 | 3 | 149 |

注　每档 6 000 条随机攻击轨迹，评价窗口为攻击后的 512 步。

区间步长下平均 MSE 降幅有所减小，发生条件误差增大的轨迹明显减少。仅在点估计步长下增大的轨迹均来自最小幅值组。小幅值下偏置辨识信息较弱，估计偏差容易被高估。区间步长由最小投影确定，可减轻过量补偿。两档分别有 2 条和 3 条轨迹在攻击前误启动，随后出现持续条件误差增大。

在同批无攻击试验的相同误启动轨迹上，两档区间步长的最大单步条件损失为 $(0.83,10.20)\times10^{-3}\text{ cm}^2$，点估计步长对应为 $(96.51,91.37)\times10^{-3}\text{ cm}^2$。

## 5　结论

攻击幅值区间补偿器（SIBC）利用触发标志与接收量测约束候选攻击参数，按估计偏差的最小投影实施限幅补偿。在模型、观测可信性及连续检验条件成立时，对任一固定真实参数，以至少 $1-\varepsilon$ 的概率保证有限时域内各步条件 MSE 不高于标称估计。

双容液位仿真中，区间步长减少了参数辨识不足时的过量补偿，但方向确认需要积累量测。误启动后的补偿持续时间仍缺少约束。本文方法适用于标量量测与开环输出补偿。误选方向的停用与闭环补偿尚需进一步研究。

## 附录 A　观测似然与在线门限

**单步似然。**　记 $\varphi_{S}$ 为均值为零、方差为 $S$ 的高斯密度。对每个已到达的序号 $j$，令

$$S_{t} = \mathbf{C}\mathbf{P}_{t}^{-}\mathbf{C}^{\mathsf{T}} + R,\quad\quad r_{j,t} = \mathbf{CA}\mathbf{G}_{j,t - 1}.$$

由式（5），在候选参数 $(j,b)$ 下，原始量测的预测均值为 ${\widehat{y}}_{t}^{-} - br_{j,t}$。收到量测时，记 $e_{t} = z_{t} - {\widehat{y}}_{t}^{-}$，$\mu_{j,t} = b\left( 1 - r_{j,t} \right)$。还原后的原始量测相对于其预测均值的新息为 $e_{t} - \mu_{j,t}$，而传感器作出发送决定时使用的新息为 $e_{t} - b$。故发送并收到 $z_{t}$ 的联合密度为

$$p_{j,b,t}\left( 1,z_{t} \right) = \varphi_{S_{t}}\left( e_{t} - \mu_{j,t} \right)\, g\left( e_{t} - b \right).$$

未触发时，将原始量测的预测密度与未触发概率相乘，对量测积分得

$$p_{j,b,t}(0) = \frac{\exp\left\lbrack - b^{2}r_{j,t}^{2}/\left( 2\left( S_{t} + 1/Z \right) \right) \right\rbrack}{\sqrt{1 + ZS_{t}}}.$$

以上均以先前观测信息为条件。取 $b = 0$ 可得无攻击时的相应密度或概率。将两者之比取自然对数，得到本步对 $\ell_{j,t}(b)$ 的增量。发送时增量为

$$\frac{2e_{t}\mu_{j,t} - \mu_{j,t}^{2}}{2S_{t}} + \ln\frac{g\left( e_{t} - b \right)}{g\left( e_{t} \right)}.$$

未触发时增量为 $- b^{2}r_{j,t}^{2}/\left\lbrack 2\left( S_{t} + 1/Z \right) \right\rbrack$，仅凭该项无法分辨偏置的正负。第 $j$ 次发送以前该候选的对数似然比为零，从第 $j$ 次发送起逐步累加。

**在线门限。**　观测前给定幅值节点 $b_{r}$ 及非负权重 $w_{r}$，$\sum_{r = 1}^{M}w_{r} = 1$。对发送序号 $j \geq 1$ 取 $\pi_{j} = 4/\left\lbrack (j + 3)(j + 4) \right\rbrack$。参考似然比与门限为

$$\begin{matrix}
E_{t} & = \frac{4}{n_{t} + 4} + \sum_{j = 1}^{n_{t}}\pi_{j}\sum_{r = 1}^{M}w_{r}\exp\left\lbrack \ell_{j,t}\left( b_{r} \right) \right\rbrack, \\
h_{t} & = \ln\left( \varepsilon E_{t} \right),\quad\quad 0 < \varepsilon < 1.
\end{matrix}$$

首项为 $\sum_{j > n_{t}}^{}\pi_{j}$，对应首个受攻击量测尚未到达。前 4 个序号的权重之和为 1/2，较晚起始的候选所占权重较小。权重只用于构造比较值，无需假定真实攻击服从这一分布。权重 $\pi_j$ 按 $O(j^{-2})$ 衰减，晚发攻击的对数权重代价仅随发送序号对数增长，兼顾早发与晚发情形。

**多次检验的概率界。**　为说明重复检验为何可以共用一个风险上限 [28]，考虑如下辅助试验。观测开始前独立于初态、噪声及触发随机数，以概率 $\pi_{j}w_{r}$ 选定 $(j,r)$。从第 $j$ 次发送起，每次发送均在量测上叠加 $b_{r}$。每步先由此前观测信息计算共享预测值，传感器依据原始量测作出发送决定，再按已有发送次数处理量测。该试验无需预知将来的发送时刻。

记这一试验的概率分布为 $\mathbb{Q}$。给定截至时刻 $t$ 的历史观测序列，若 $j > n_{t}$，其似然与无攻击时相同。若 $j \leq n_{t}$，其似然为无攻击时的似然乘以 $\exp\left\lbrack \ell_{j,t}\left( b_{r} \right) \right\rbrack$。对预先选取的各个分支加权求和，得辅助试验的观测联合概率密度 $q^{(t)} = p_{0}^{(t)}E_{t}$，其中 $p_{0}^{(t)}$ 为无攻击时的观测联合概率密度。

将尚未受攻击时的对数似然比记为零。对任一固定的真实参数 $\theta$，令 $A_{t}$ 表示真实参数在第 $t$ 步首次不满足式（9）。此时

$$p_{\theta}^{(t)} < \varepsilon E_{t}p_{0}^{(t)} = \varepsilon q^{(t)}.$$

在 $A_{t}$ 上对触发标志求和并对收到的量测积分，得 $\Pr_{\theta}\left( A_{t} \right) \leq \varepsilon\mathbb{Q}\left( A_{t} \right)$。一条观测序列至多有一个首次不满足条件的时刻，所以

$$\Pr_{\theta}\left( \underset{t = 0}{\bigcup^{T - 1}}A_{t} \right) \leq \varepsilon\sum_{t = 0}^{T - 1}\mathbb{Q}\left( A_{t} \right) \leq \varepsilon.$$

以上比较在相同观测序列上逐步进行。恰使无攻击发送密度为零的单个量测值在任一固定参数下出现的概率均为零。真实幅值无需落在参考节点上。

## 附录 B　连续幅值检验的计算

对固定的 $j,t$，记 $f(b) = \ell_{j,t}(b)$。附录 A 中高斯密度产生的项为关于 $b$ 的凹二次函数或常数。对第 $j$ 次发送及以后各次发送，用 $b = e_{s}$ 分割待检区间。这些点的发送概率为零，$f(b) = - \infty$。

令 $\psi(x) = \ln g(x)$，$u = Zx^{2}/2 > 0$。由式（2）有

$$\psi''(x) = Z\frac{\exp(u)(1 - 2u) - 1}{\left\lbrack \exp(u) - 1 \right\rbrack^{2}} < 0.$$

因 $\exp(u)(1 - 2u)$ 在零处为 1，此后严格递减，上式成立。每个序号至少有一个发送项，故各段内部的 $f$ 严格凹。设可能取得最大值的区间为 $\lbrack l,r\rbrack$，中点为 $m$。由切线上界 [29]，

$$\max_{b \in \lbrack l,r\rbrack}f(b) \leq f(m) + \frac{1}{2}(r - l)\left| f'(m) \right|.$$

若上界低于 $h_{t}$，即可排除整段。若 $f(m) \geq h_{t}$，则投影下界不成立。其余情形根据导数符号保留可能取得最大值的半段。导数为零时中点即为极大点，仅余一点时直接比较该点的函数值。任一分段无法判定时，均不接受该下界。

对固定方向，随着 $\zeta$ 减小，式（11）的待检区间逐渐缩小。若某个正下界通过检验，则所有更小的正下界也通过。故可在给定精度内二分选取已通过检验的下界。二分过程中只需保留已通过检验的最大值，无需求出使式（11）成立的精确上确界。

**数值设置。**　搜索步距为 $0.00025\|\mathbf d_{\mathrm{new}}\|_1\text{ cm}$，搜索上界由本步超过门限的候选网格参数的最小投影给出。每段最多二分 58 次，对数似然比较余量为 $10^{-9}$。检验失败或数值未决时不接受新下界。双精度比较余量用于工程计算，不构成对全部浮点舍入误差的形式化证明。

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

[29] BOYD S, VANDENBERGHE L. Convex Optimization[M]. Cambridge: Cambridge University Press, 2004.


## Compensation for Constant Bias Attacks in Stochastic Event-Triggered Remote State Estimation

**Abstract**　Uplink measurements arrive intermittently in stochastic event-triggered remote state estimation. When the onset and amplitude of a constant bias remain uncertain, correction based on a single parameter estimate can increase estimation error. An attack amplitude interval compensator (SIBC) is developed. The receiver propagates the unit bias response and uses the joint likelihood of trusted triggering indicators and received measurements to test compensation directions and tighten attack amplitude intervals, with an online test threshold. At each sample, the minimum projection of the estimation bias along the given direction determines the bounded step size. Under an accurate model, trusted triggering indicators, and valid tests over the continuous amplitude range, for any fixed true attack parameter the conditional mean-square error (MSE) is no greater than that of the nominal estimate at every step of a finite horizon with probability at least $1-\varepsilon$. On the same event, each nonzero correction reduces the conditional MSE by at least the squared Euclidean norm of the correction. At $\varepsilon=0.01$, in two-tank simulations with a fixed attack onset, the window-averaged MSE decreases by 15.3% and 26.5% relative to the nominal estimate under the two trigger settings, with no observed single-step increase in conditional MSE within the evaluation window. Random-onset simulations show that the interval step size mitigates overcompensation under small-amplitude attacks.

**Key words**　stochastic event triggering; remote state estimation; false data injection attack; interval compensation; conditional mean-square error
