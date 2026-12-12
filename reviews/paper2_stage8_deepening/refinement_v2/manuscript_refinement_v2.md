# 随机事件触发远程估计中的恒定偏置攻击补偿

**摘要：**　针对随机事件触发远程状态估计中攻击起始时刻与幅值均未知的恒定偏置攻击，提出一种基于攻击幅值区间的估计补偿方法（SIBC）。首先，推导攻击作用下状态估计偏差的递推关系，利用可信触发记录与接收量测的联合似然检验补偿方向，并确定各候选攻击起始时刻对应的攻击幅值区间。其次，根据状态估计偏差在给定方向上的最小投影，建立可补偿的充要条件，求得输出限幅约束下的最优补偿步长。在此基础上，分析有限时域内补偿前后的条件均方误差。理论分析表明，在模型准确、触发记录可信且连续幅值检验有效的条件下，对任一固定的真实攻击参数，以至少 $1-\varepsilon$ 的概率，补偿后的条件均方误差在给定时段内始终不高于标称估计的相应值。双容液位数值仿真表明，当 $\varepsilon=0.01$ 时，在攻击幅值分别为 $+0.35\text{ cm}$ 和 $-0.35\text{ cm}$ 的情况下，评价时段内的平均均方误差较标称估计分别降低 18.71% 和 19.70%。

**关键词：**　随机事件触发；远程状态估计；虚假数据注入攻击；偏置补偿；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

## 0　引言

在化工过程监测、智能电网等网络化控制系统中，现场传感器通常通过通信网络将采集的量测数据传输至远端估计器。受通信带宽和节点能耗限制，如何在保证状态估计精度的同时减少量测传输次数，是远程状态估计中的重要问题。当量测值接近其预测值时，新息较小，相应的状态估计修正量也较小，但逐周期传输仍会占用通信资源。为减少不必要的传输，可采用事件触发机制，根据量测与预测值之间的偏差决定是否发送量测。其中，高斯型随机事件触发机制使量测的发送概率随新息幅值的增大而增大，接收端可利用未触发信息进行状态估计，并在线性高斯条件下保持卡尔曼滤波的递推结构[1]。围绕通信受限条件下的远程状态估计，已有研究进一步考虑了新息量化、多传感器调度、非线性状态估计及后验信息的利用等问题[2–5]。

开放的通信网络使远程状态估计面临虚假数据注入等安全威胁。已有研究分别考虑了统计隐蔽性约束下的欺诈攻击[6]和基于水印的攻击检测方法[7]，并针对随机事件触发机制研究了攻击策略、估计误差演化及相应的防护措施[8–14]。检测到异常后，接收端仍需确定如何修正当前的状态估计。以恒定偏置攻击为例，攻击者自某一时刻起，在量测传输过程中持续注入恒定偏置。受攻击量测参与滤波更新后，会通过滤波增益引入状态估计偏差；即使后续时刻没有新的量测到达，已有的估计偏差仍会随滤波过程发生变化。因此，即使攻击幅值保持恒定，各时刻所需的补偿量也可能不同。

在传感器依据原始量测作出触发决定、攻击者仅能篡改上行量测的情况下，当次触发标志仍反映原始量测与预测值之间的关系，接收端可结合可信的触发记录和接收量测，判断候选攻击参数与观测记录是否相符。此外，受攻击量测更新远端估计后，还可能使反馈给传感器的先验量测预测值发生偏移，进而改变后续时刻的触发概率；因此，后续未触发记录同样可为攻击幅值的辨识提供依据。

针对未知偏置及数据篡改下的状态估计问题，递推滤波方法可用于未知偏置的在线估计[15]，广义似然比方法可用于突变检测及突变参数估计[16]。在量化通信和切换观测条件下，相关研究进一步利用编码信息或篡改过程的转移规律实现攻击辨识与补偿[17–21]。此外，多源观测的时空关联[22–23]、间歇数据认证[24]、状态约束[25]、集员融合[26]及节点间残差交换[27]也为攻击条件下的状态估计提供了有效途径。然而，当攻击参数的辨识结果仍存在较大不确定性时，依据单一参数估计所确定的补偿量，未必能够改善其他可能攻击参数下的估计性能；对于缺乏冗余观测的单传感器系统，这一问题在量测间歇传输的情况下尤为突出。

在随机事件触发机制下，相邻两次量测传输可能相隔多个采样周期，有限的观测记录往往难以唯一确定攻击起始时刻及幅值。然而，攻击参数的唯一辨识并非实施有效补偿的必要条件。例如，当攻击始于相邻两次量测传输之间时，对于相同的攻击幅值，不同的攻击起始时刻可能产生相同的状态估计偏差；即使不同攻击参数对应的估计偏差存在差异，只要能够确定一个共同的补偿方向并合理限制补偿量，仍有可能改善各候选攻击参数下的估计性能。因此，在攻击参数尚未唯一确定时，如何利用可信事件记录判断补偿的可行性，并确定具有估计性能保证的补偿量，是本文研究的主要问题。

针对上述问题，本文提出一种基于攻击幅值区间的状态估计补偿方法（SIBC）。首先，推导恒定偏置攻击下状态估计偏差的递推关系，利用触发记录与接收量测的联合似然检验补偿方向，并确定各候选攻击起始时刻对应的攻击幅值区间；其中，似然检验门限根据系统模型、观测记录及给定的风险参数在线确定，无需利用无攻击样本进行离线标定。其次，针对给定的补偿方向及当前估计偏差范围，建立可补偿的充要条件，并以条件均方误差的最小改善量为性能指标，求得输出限幅约束下的最优补偿步长，进而给出有限时域内补偿前后的条件均方误差界[28]。所提方法仅对远端状态估计输出进行补偿，不改变原有标称滤波递推及传感器触发机制。最后，通过双容液位数值仿真验证所提方法的有效性。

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
量测越偏离预测值，传感端越可能上传该量测。触发随机数独立于初态及各噪声序列。

### 1.2　触发后恒定偏置与标称滤波

**假设2**　传感端根据未受污染的当前量测按式（2）产生触发指示变量 $\gamma_t$。两端时钟同步，触发指示变量及量测时序可核验，已发送量测可靠到达。接收端可以区分未触发与传输丢失。下行反馈保证两端在当前时刻使用同一标称先验量测预测值，该预测值仍可能受到以往污染量测的影响。

攻击自未知时刻 $k$ 开始，仅在触发发送时叠加恒定偏置 $b\in[-b_{\max},b_{\max}]$。令 $\beta_{k,t}=b\mathbf{1}_{\{t\ge k\}}$，则 $\gamma_t=1$ 时的接收量测为 $z_t=y_t+\beta_{k,t}$。接收端使用可靠的事件记录及上传量测，历史观测信息集记为 $\mathcal H_t=\{(\hat{y}_s^-,\gamma_s,\gamma_sz_s):0\le s\le t\}$，未触发时第三项记为零。

接收端输出 $\hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\boldsymbol{a}_t$。图1中两支路读取同一记录，补偿量仅作用于估计输出，下一时刻的先验量测预测值仍由标称预测产生。

![](figures/system.png){width="6.10in"}

**图1　随机事件触发远程估计与区间偏置补偿结构**
**Fig. 1　Architecture of stochastic event-triggered remote estimation with interval bias compensation**
注：触发指示变量 $\gamma_t$ 由未受污染的量测生成，恒定偏置在事件触发后注入。接收端反馈标称预测中心；共享中心本身可能受以往受污染量测影响。

标称卡尔曼滤波器 NOM[1] 从 $(\hat{\boldsymbol{x}}_0^-,\boldsymbol{P}_0^-)=(\hat{\boldsymbol{x}}_0,\boldsymbol{P}_0)$ 出发。读入当前观测后，无上标的 $\hat{\boldsymbol{x}}_t$ 表示标称后验估计。发送与未触发的等效方差分别为 $R_1=R$、$R_0=R+1/Z$。记 $\bar z_t$ 为当前的等效量测，状态与协方差的预测为
$$
\begin{aligned}
\hat{\boldsymbol{x}}_t^-&=\boldsymbol{A}\hat{\boldsymbol{x}}_{t-1}+\boldsymbol{B}\boldsymbol{u}_{t-1}\quad(t\geqslant1),\\
\boldsymbol{P}_t^-&=\boldsymbol{A}\boldsymbol{P}_{t-1}^+\boldsymbol{A}^{\mathsf T}+\boldsymbol{Q}\quad(t\geqslant1).
\end{aligned}
$$
读入当前时刻的触发指示变量后，以相应的等效量测更新预测：
$$
\begin{aligned}
\bar z_t&=\begin{cases}z_t,&\gamma_t=1,\\\hat{y}_t^-,&\gamma_t=0.\end{cases}\\
\boldsymbol{K}_{\gamma_t,t}&=\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}(\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R_{\gamma_t})^{-1},\\
\hat{\boldsymbol{x}}_t&=\hat{\boldsymbol{x}}_t^-+\boldsymbol{K}_{\gamma_t,t}(\bar z_t-\boldsymbol{C}\hat{\boldsymbol{x}}_t^-),\\
\boldsymbol{P}_t^+&=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{P}_t^-.
\end{aligned}
$$

未触发时，虚拟量测等于标称先验量测预测值，新息为零，故 $\hat{\boldsymbol{x}}_t=\hat{\boldsymbol{x}}_t^-$。此时未触发信息仍通过增益更新协方差；对候选攻击参数模型，预测均值与标称值可以不同。

**注1**　输出补偿仅用于远程估计。收发双方以同一标称预测确定触发概率，各候选滤波使用相同的历史观测序列，因而均值作差时预测输入和未触发虚拟量测可相互抵消。

### 1.3　条件均方误差与补偿目标

修正仅作用于远程估计输出。标称滤波、传感端触发及已知物理控制输入均按原有规则运行。接收端须先判断修正能否降低当前估计误差，再在输出限幅内选择步长。比较时，两种输出使用同一通信记录。对固定的真实攻击参数 $\theta=(k,b)$，记 $\hat{\boldsymbol{x}}_t^\theta=E_\theta[\boldsymbol{x}_t\mid\mathcal H_t]$，$\boldsymbol{\delta}_t=\hat{\boldsymbol{x}}_t-\hat{\boldsymbol{x}}_t^\theta$。真实参数对应的条件均值仅用于推导和离线评价。令 $J_t(\boldsymbol{\xi})=E_\theta[\|\boldsymbol{\xi}-\boldsymbol{x}_t\|_2^2\mid\mathcal H_t]$。后验残差的条件均值为零，平方项展开后有
$$
\begin{aligned}
J_t(\hat{\boldsymbol{x}}_t^{\mathrm{c}})&=\operatorname{tr}(\boldsymbol{P}_t^+)+\|\boldsymbol{\delta}_t-\boldsymbol{a}_t\|_2^2,\\
J_t(\hat{\boldsymbol{x}}_t)&=\operatorname{tr}(\boldsymbol{P}_t^+)+\|\boldsymbol{\delta}_t\|_2^2 .
\end{aligned}
$$
相减并消去公共协方差项，得
$$
\begin{aligned}
\Delta_t&=J_t(\hat{\boldsymbol{x}}_t)-J_t(\hat{\boldsymbol{x}}_t^{\mathrm{c}})\\
&=2\boldsymbol{\delta}_t^{\mathsf T}\boldsymbol{a}_t-\|\boldsymbol{a}_t\|_2^2 .\end{aligned}\tag{3}
$$

补偿是否有益取决于真实估计偏差在修正方向上的投影。下一节利用可信观测记录约束未知偏置幅值，并给出该投影的下界。第 3 节仅在该下界为正时施加限幅补偿。

## 2　偏置响应与幅值区间估计

本节推导偏置响应并收紧幅值区间，第3节据此确定补偿量。先将滤波偏差表示为未知幅值与已知单位响应的乘积，再在量测到达时筛选偏置幅值区间，最后由区间端点计算安全补偿量。

### 2.1　单位偏置响应

为在偏置幅值未知时确定修正依据，借鉴状态与偏置分离的思路[15]，先考察单位偏置如何随滤波递推传递至当前估计。

**引理1（标称滤波偏差的线性解耦）**　在假设1和假设2下，对任意固定攻击参数 $\theta=(k,b)$，给定相同的历史观测信息集 $\mathcal H_t$ 及触发状态，条件后验为高斯分布。其协方差 $\boldsymbol P_t^+$ 和增益 $\boldsymbol K_{\gamma_t,t}$ 均与标称卡尔曼滤波器相同。令 $\boldsymbol{F}_t=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{A}$，从 $\boldsymbol{H}_{k,-1}=\boldsymbol{0}$ 正向递推
$$
\boldsymbol{H}_{k,t}=\boldsymbol{F}_t\boldsymbol{H}_{k,t-1}+\gamma_t\boldsymbol{K}_{1,t}\mathbf{1}_{\{t\ge k\}} .\tag{4}
$$
则 $\boldsymbol{\delta}_t\triangleq\hat{\boldsymbol{x}}_t-\hat{\boldsymbol{x}}_t^\theta$ 满足  $\boldsymbol{\delta}_t=b\boldsymbol{H}_{k,t}$。

证明　在触发发送情形下，给定参数和接收量测即可还原原始量测 $z_t-\beta_{k,t}$。触发概率在给定该值后为常数，可以采用通常的高斯量测更新。未触发时，对未发送量测积分，等价于以 $\hat{y}_t^-$ 为虚拟量测、以 $R+1/Z$ 为等效方差的高斯更新[1]。因此，对同一记录，候选参数滤波器与标称滤波器具有相同的协方差递推和增益。两者预测均值作差，共同的控制输入抵消；发送时所用量测相差 $\beta_{k,t}$，未触发时使用同一先验量测预测值。于是 $\boldsymbol{\delta}_t=\boldsymbol{F}_t\boldsymbol{\delta}_{t-1}+\gamma_t\boldsymbol{K}_{1,t}\beta_{k,t}$。由零初始差与式（4）归纳即得结论。

$\boldsymbol H_{k,t}$ 表示从候选起点 $k$ 注入单位偏置对当前估计的影响。真实幅值 $b$ 对这个响应作比例缩放。正向递推将未知幅值 $b$ 从误差动态中分离出来，无需为每个幅值并行运行卡尔曼滤波器，也不要求 $\boldsymbol{F}_t$ 或 $\boldsymbol{A}$ 可逆。首次受偏置影响的触发量测相同的候选攻击起点具有相同的响应与似然，可合并计算。

### 2.2　触发与未触发联合似然及参数可行集

接收端先保留当前记录尚不能排除的候选，无需立即确定唯一的攻击参数。为判断候选攻击能否解释历史记录，需要同时计算未触发的概率和接收特定量测的概率密度。对 $\theta=(k,b)$，记候选预测均值为 $\hat{\boldsymbol{x}}_t^{\theta,-}$。给定过去的历史观测序列，令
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

这里 $p_{\theta,t}(1,z)$ 是发生发送且收到量测 $z$ 的联合密度。未触发概率与该密度在量测域上的积分之和为 1。令 $p_\theta^{(\tau)}$ 为截至 $\tau$ 的历史观测似然，$p_0^{(\tau)}$ 为无攻击似然。附录 A 构造归一化多模型加权参考分布 $q^{(\tau)}=p_0^{(\tau)}E_\tau$。给定 $0<\varepsilon<1$，在有限时域 $[0,T]$ 内各采样时刻 $\tau$ 保留满足 $p_\theta^{(\tau)}\ge\varepsilon q^{(\tau)}$ 的候选，等价于对数似然比 $\ln(p_\theta^{(\tau)}/p_0^{(\tau)})\ge h_\tau$，其中 $h_\tau=\ln(\varepsilon E_\tau)$。

记 $\ell_{k,t}(b)=\ln(p_{k,b}^{(t)}/p_0^{(t)})$，定义参数可行集 $\mathcal F_t=\{(k,b):\ell_{k,t}(b)\ge h_t\}$。这里以似然比衡量候选突变对观测的解释能力[16]，并利用跨时刻概率界[28]控制反复比较的误排除概率。

**引理2（有限时域参数可行集的覆盖保证）**　对每个固定真实参数 $\theta$ 及有限时域 $[0,T]$，定义同时覆盖事件 $\mathcal E_\theta$，则
$$
\mathcal E_\theta=\left\{\theta\in\bigcap_{\tau=0}^{T}\mathcal F_\tau\right\},\qquad
\Pr_\theta(\mathcal E_\theta)\ge 1-\varepsilon .
$$

证明　记 $D_\tau$ 为首次误排除发生在 $\tau$ 的事件。在该事件上有 $p_\theta^{(\tau)}<\varepsilon q^{(\tau)}$。在 $D_\tau$ 上积分得 $P_\theta(D_\tau)\le\varepsilon Q_{\mathrm{ref}}(D_\tau)$。各时刻的参考分布来自同一归一化递推，首次排除事件两两互斥，对各 $\tau$ 求和即得 $\sum_\tau P_\theta(D_\tau)\le\varepsilon$。

这一多时刻联合概率界[28]控制反复更新过程中至少一次误排除真实参数的总概率。该界同时适用于所有采样时刻，自然也适用于随观测产生的量测到达时刻集合 $\mathcal{T}_{\mathrm{u}}=\{t\le T:\gamma_t=1\}$。因此，各次更新共用同一个 $\varepsilon$。

**注2**　$E_t$ 是多模型加权预测似然相对无攻击模型的累计似然比。它给出多模型加权似然基准，用于解析计算参数保留门限 $h_t=\ln(\varepsilon E_t)$。它衡量不同模型对历史观测的解释能力，本身不表示偏置的后验概率。

### 2.3　补偿方向验证与偏置区间收紧

**提出方向。** 首次受影响量测相同的候选起点共用单位响应。量测到达时，以历史观测似然最大的幅值网格候选提出方向 $\tilde{\boldsymbol d}$；尚未影响量测的起点与无偏置情形具有相同的当前偏差。

**检验方向。** 给定正数 $\zeta$，将投影不超过它的候选记为 $\mathcal B_\tau=\{(k,b): b\tilde{\boldsymbol d}^{\mathsf T}\boldsymbol H_{k,\tau}\le\zeta\}$。先排除无偏差情形，并确认至少一个候选仍与记录相容。正投影下界的接受条件为
$$
\sup_{(k,b)\in\mathcal B_\tau}\ell_{k,\tau}(b)<h_\tau .
$$
只有所有不支持该下界的候选均可排除时才接受；数值未决时保留候选。检验遍及所有历史起点和完整连续幅值先验。分段上界的计算见附录 A.2 [29]。

**更新区间。** 首次检验通过时，各历史起点从完整先验按式（6）收紧。此后仅收紧此前保留起点的区间：
$$
I_{k,\tau}=I_{k,\tau^-}\cap\{b:b\tilde{\boldsymbol d}^{\mathsf T}\boldsymbol H_{k,\tau}\ge\zeta\}.\tag{6}
$$
以 $\mathcal K$ 表示仍有可取幅值的候选起点。新出现的起点继续参与方向检验。式（6）只记录已验证的投影约束，其中的幅值可以多于满足全部似然条件的幅值。

## 3　输出补偿律及条件均方误差保证

### 3.1　状态估计偏差范围与限幅补偿

当历次区间更新均保留真实攻击参数时，由引理1可知，每个保留起点 $k\in\mathcal K$ 对应的偏置幅值区间 $[L_k,U_k]$ 映射为状态空间中的一条估计偏差线段 $\{b\boldsymbol H_{k,t}:L_k\le b\le U_k\}$。所有这些线段合起来，给出当前时刻可能的状态估计偏差范围：
$$
\mathcal D_t=\bigcup_{k\in\mathcal K}\{b\boldsymbol H_{k,t}:L_k\le b\le U_k\}.
$$

固定最近一次通过检验的补偿方向 $\boldsymbol d\ne\boldsymbol 0$。在输出限幅范围内选择补偿步长 $\lambda_t\ge0$，使当前偏差范围内最不利情形的条件 MSE 改善量最大。令 $\boldsymbol{a}_t=\lambda_t\boldsymbol d$，由式（3）得到
$$
\max_{0\le\lambda\le a_{\max}/\|\boldsymbol d\|_1}
\ \min_{\boldsymbol{\delta}\in\mathcal D_t}
\left(2\lambda\boldsymbol d^{\mathsf T}\boldsymbol{\delta}
-\lambda^2\|\boldsymbol d\|_2^2\right).
$$
因为 $\lambda\ge0$，补偿改善量的最小值由偏差在 $\boldsymbol d$ 方向上的最小投影决定。对起点 $k$，投影为幅值 $b$ 的线性函数 $b(\boldsymbol d^{\mathsf T}\boldsymbol H_{k,t})$，所以只需比较区间两端 $L_k$ 和 $U_k$ 的投影，再在所有保留起点中取最小值。记
$$
\begin{aligned}
q_{k,t}&=\boldsymbol{d}^{\mathsf T}\boldsymbol{H}_{k,t},\\
s_t&=\min_{k\in\mathcal K}\min\{L_kq_{k,t},U_kq_{k,t}\} .\end{aligned}\tag{7}
$$
相邻两次区间成功收紧之间，接收端保持已验证的方向和各候选起点的偏置幅值区间。即使当前没有量测到达，单位偏置响应仍按式（4）满足 $\boldsymbol H_{k,t}=\boldsymbol F_t\boldsymbol H_{k,t-1}$，因此估计偏差线段会随滤波动态变化。接收端据此在每个采样时刻重新计算 $q_{k,t}$ 和 $s_t$。

**命题1（给定方向的可补偿性与最优步长）**　设 $\mathcal D_t$ 是有限个非空闭幅值区间映射所得的非空紧集，$\boldsymbol d\ne0$ 且 $a_{\max}>0$。记 $D=\|\boldsymbol d\|_2^2$、$c=a_{\max}/\|\boldsymbol d\|_1$。沿该方向存在正步长，使所有保留偏差的条件 MSE 严格降低，当且仅当 $s_t>0$。可用的全部严格改善步长满足 $0<\lambda<2s_t/D$ 且 $\lambda\le c$。在闭区间 $[0,c]$ 上，最坏改善量的唯一最优步长及相应输出为
$$
\begin{aligned}
\lambda_t^*&=\min\{c,\max(0,s_t/D)\},\\
\boldsymbol a_t&=\lambda_t^*\boldsymbol d,\qquad
\hat{\boldsymbol x}_t^{\mathrm c}=\hat{\boldsymbol x}_t-\boldsymbol a_t .
\end{aligned}\tag{8}
$$

证明　紧性保证式（7）的最小值可取到。对 $\lambda\ge0$，式（3）在 $\mathcal D_t$ 上的最小改善量恰为 $G_t(\lambda)=2\lambda s_t-\lambda^2D$。当 $s_t\le0$ 时，任意正步长均有 $G_t<0$。当 $s_t>0$ 时，$G_t>0$ 等价于上述步长范围，因 $c>0$ 该范围非空。若边界 $\lambda=2s_t/D$ 可行，最小改善量为零。因 $D>0$，$G_t$ 严格凹，将其驻点 $s_t/D$ 截至 $[0,c]$ 即得式（8）。

下文记实际采用的步长为 $\lambda_t$。方向无效或所有区间皆空时取零补偿。命题针对该方向和已保存区间，保证的是当前时刻的最小改善量。

### 3.2　有限时域条件均方误差保证

要在整个估计过程中使用同一风险上限，还需说明连续区间检验在每次更新中保留真实攻击参数。下面将引理2的概率界用于式（8）的输出补偿。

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

（3）无攻击（$b=0$）时，全时域内至少一次非零补偿的概率至多为 $\varepsilon$。

证明　由引理2，$\Pr_\theta(\mathcal E_\theta)\ge1-\varepsilon$。首次接受正下界时，无偏差情形已被排除。在 $\mathcal E_\theta$ 上，真实偏置必已影响至少一次触发量测，真实起点及其幅值因而进入首次初始化的候选范围。假设一次区间更新后真实参数仍被保留；下一次方向检验覆盖全部历史候选起点，所以真实参数仍满足新接受的约束，并在按式（6）更新后继续处于该起点的偏置幅值区间内。若没有接受新约束，则沿用原区间。由此归纳可知，在 $\mathcal E_\theta$ 上，每次补偿时真实状态估计偏差均属于当前偏差范围 $\mathcal D_t$。根据式（7），真实偏差在方向 $\boldsymbol d$ 上的投影不小于 $s_t$。又因式（8）给出 $\lambda_t\|\boldsymbol d\|_2^2\le s_t$，代入式（3）即得结论（2）。本时刻取零补偿时，补偿估计与标称估计相同，故结论（1）成立。若 $b=0$，真实偏差为零，事件 $\mathcal E_\theta$ 上不可能通过正下界检验，因此全时域内至少一次非零补偿的概率至多为 $\varepsilon$。

**注3**　无攻击时，以至少 $1-\varepsilon$ 的概率全程保持标称输出。有攻击时，比较基准是同一受攻击记录下的标称估计。该保证针对给定历史观测序列的条件均方误差；一次仿真中的瞬时平方误差仍随随机后验残差波动。在正确正常模型下，额外条件 MSE 等于 $\|\boldsymbol a_t\|_2^2$。由输出限幅和结论（3），有 $E_0[\max_{0\le t\le T}\|\boldsymbol a_t\|_2^2]\le\varepsilon a_{\max}^2$。该界针对估计输出，物理闭环性能需另行分析。

### 3.3　在线实现流程

**算法1　在线安全区间偏置补偿（SIBC）**

| 行 | 接收端运算 |
| --- | --- |
| 输入 | 当前时刻 $t$、触发指示 $\gamma_t$、先验量测预测 $\hat y_t^-$、触发时的接收量测 $z_t$、控制输入 $\boldsymbol u_t$、系统与触发参数、偏置先验范围、风险参数 $\varepsilon$、输出限幅 $a_{\max}$ |
| 输出 | 补偿估计 $\hat{\boldsymbol{x}}_t^{\mathrm{c}}$ |
| 初始化 | 给定标称初值，$E_{-1}=1$，$\boldsymbol H_{k,-1}=\boldsymbol 0$，$\boldsymbol d=\boldsymbol 0$，$\mathcal K=\varnothing$ |
| 1 | **for** $t=0,1,\ldots,T$ **do** |
| 2 | 　由标称滤波器读入当前观测，更新状态估计 $\hat{\boldsymbol x}_t$、滤波增益及 $\boldsymbol F_t$，允许本步补偿，初始化补偿量为零 |
| 3 | 　**if** $\gamma_t=1$ **then** 建立当前时刻对应的候选攻击起点 |
| 4 | 　按式（4）递推各候选起点的单位偏置响应 $\boldsymbol H_{k,t}$，更新历史观测似然与 $E_t$ |
| 5 | 　**if** $\gamma_t=1$ **then** |
| 6 | 　　由幅值网格上最大似然候选的非零偏差归一化得到 $\tilde{\boldsymbol d}$，并在完整偏置先验范围内检验正投影下界 $\zeta$ |
| 7 | 　　**if** 存在通过检验的正下界 $\zeta$，已排除无偏差情形且存在相容候选 **then** |
| 8 | 　　　首次由全部历史起点的先验按式（6）更新；此后仅对 $\mathcal K$ 中的起点按式（6）更新区间 |
| 9 | 　　　若有可取幅值，保留这些起点和幅值，并令 $\boldsymbol d=\tilde{\boldsymbol d}$；否则保留原区间与方向，禁止本步补偿 |
| 10 | 　　**end if** |
| 11 | 　**end if** |
| 12 | 　保留当前时刻的初始补偿量 $\boldsymbol{a}_t=\boldsymbol 0$ |
| 13 | 　**if** 本步允许补偿、$\boldsymbol d\ne\boldsymbol 0$ 且 $\mathcal K\ne\varnothing$ **then** |
| 14 | 　　按式（7）计算当前估计偏差在补偿方向上的下界 $s_t$ |
| 15 | 　　**if** $s_t>0$ **then** |
| 16 | 　　　按式（8）计算限幅补偿量 $\boldsymbol{a}_t=\lambda_t\boldsymbol d$ |
| 17 | 　　**end if** |
| 18 | 　**end if** |
| 19 | 　输出补偿估计 $\hat{\boldsymbol x}_t^{\mathrm c}=\hat{\boldsymbol x}_t-\boldsymbol{a}_t$，并由标称估计计算下一时刻的先验量测预测 $\hat y_{t+1}^-$ |
| 20 | **end for** |

注：未得到新的有效正下界时，沿用已确认的补偿方向和偏置幅值区间。所有候选区间均与新约束无公共幅值时，仅当前时刻取零补偿。下步重新允许补偿，再用当前单位响应检查原区间。实际输出位移按标称估计减去已发布估计计算。

同一首次受影响量测对应的候选起点可合并计算，各起点共用标称滤波增益。检验间隔内只需递推单位响应并更新步长。

## 4　仿真验证与结果分析

### 4.1　仿真模型与比较方法

取受双容液位耦合特性启发的二维线性数值模型。矩阵取值用于数值验证，未经实物辨识。两个状态分别表示相对于工作点的液位偏差，单位为 cm。传感器仅量测第一维液位，第二维通过动态耦合参与估计。采样周期 $T_s=1\text{ s}$，参数取
$$
\begin{aligned}
\boldsymbol{A}&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},&
\boldsymbol{B}&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix},\\
\boldsymbol{C}&=[1,0],&\boldsymbol{Q}&=0.0025\boldsymbol{I} .
\end{aligned}
$$

系统渐近稳定且可观。泵输入为归一化指令，每60步在 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 之间切换。$\boldsymbol A$ 和 $\boldsymbol C$ 无量纲，$\boldsymbol B$ 表示单位输入引起的液位变化（cm）。过程噪声协方差 $\boldsymbol Q$、量测噪声方差 $R=0.02$ 及初始协方差 $\boldsymbol P_0=0.25\boldsymbol I$ 的单位均为 $\mathrm{cm}^2$。初始均值为零，$Z=2\,\mathrm{cm}^{-2}$。

主确认集含正常仿真3000次，四种偏置设置各500次。每次608步，攻击起点为50，实际 MSE 取第50至561步两状态平方误差之和的时间均值，再对全组平均。风险统计另用全程第0至607步，条件 MSE 增大按 $10^{-10}\,\mathrm{cm}^2$ 容差判断。偏置先验为 $\pm0.35$ cm，输出限幅 $a_{\max}=1$ cm。SIBC 以幅值网格提出方向，连续检验后按式（8）取步长。理论结果以连续上界有效为条件，实验使用双精度数值检验。

各方法使用相同的通信记录。NOM 为标称滤波。PC 将广义似然比与连续幅值最大似然点估计结合，在量测到达时重新判断是否补偿。用10000次独立正常仿真各自的全程最大统计量，分别标定 0.1% 与 1% 目标的门限 10.0020、7.1737。AF 联合估计状态与随机游走偏置，初始偏置均值和交叉协方差为零，初始偏置方差与增量方差均为 $10^{-4}\,\mathrm{cm}^2$。在900次独立开发仿真中比较四个候选值后确定增量方差。未触发时用 $[\boldsymbol C,0]$ 更新，触发时根据发送概率更新后验前两阶矩并作高斯矩匹配。PC 与 AF 均采用上述输出限幅。当前 PC 也仅修正输出。经验门限是本文所用连续 PC 的配置；其他点补偿可采用模型给定的阈值。PC 与 SIBC 名称后的百分数分别表示经验误报目标和理论风险参数。

### 4.2　输出补偿过程与正常情形的影响

图2沿用已存档的正向大偏置首例（编号0，$\varepsilon=0.01$），用作机理示例，与独立确认集分开。等待期间接收端发布标称估计。首次确认方向后，即使未触发，偏置响应也会改变，补偿量随之调整。图2(d)将接收端依据区间算出的下界与离线利用真实参数计算的条件 MSE 改善量并列；(a)、(b)中的样本误差仍可波动。

![](figures/errors.png){width="6.10in"}

**图2　输出端偏置补偿过程及条件均方误差改善**
**Fig. 2　Output correction and conditional MSE improvement**
注：灰色背景为等待期，两条误差曲线间的填充为输出修正造成的差值。(c) 底部短线表示量测到达。

无攻击时标称估计等于条件均值。表2按全程统计曾经调整输出的仿真数、实际 MSE 相对 NOM 的变化以及每步额外条件损失。AF 的正常调整来自其增广状态更新。PC 与 SIBC 在严格档的正常调整数相同。

### 4.3　攻击期条件风险与实际估计误差

在图3的大偏置设置中，PC 较早利用连续幅值估计，窗口平均误差最低。中等偏置下 AF 的窗口平均误差更低（表1）。SIBC 在方向通过检验前保持标称输出，这段等待限制了平均精度收益。

![](figures/means.png){width="6.10in"}

**图3　大偏置下逐时刻平均平方估计误差**
**Fig. 3　Mean squared estimation error under large biases**
注：各组含全部500次仿真，PC 与 SIBC 均取1%档。细线为原始逐步均值，主线为15步居中滑动均值，两端按可用点计算。表1使用原始数据。

**表1　窗口实际 MSE 与攻击样本的误差增大情况**
**Table 1　Window MSE and increases in error under bias**

| 偏置或指标 | NOM | PC 0.1% | PC 1% | AF | SIBC 0.1% | SIBC 1% |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 3.721 | 3.721 (-0.0017%) | 3.722 (-0.05%) | 3.767 (-1.25%) | 3.721 (-1.6e-05%) | 3.721 (-0.00052%) |
| +0.35 | 5.795 | 4.089 (29.44%) | 4.014 (30.73%) | 4.394 (24.17%) | 4.884 (15.73%) | 4.711 (18.71%) |
| −0.35 | 6.064 | 4.152 (31.53%) | 4.059 (33.07%) | 4.640 (23.49%) | 5.063 (16.50%) | 4.869 (19.70%) |
| +0.25 | 4.624 | 4.023 (13.00%) | 3.969 (14.17%) | 3.885 (15.98%) | 4.422 (4.37%) | 4.346 (6.02%) |
| −0.25 | 4.631 | 4.000 (13.63%) | 3.937 (14.98%) | 3.866 (16.52%) | 4.418 (4.61%) | 4.343 (6.22%) |
| 窗口单步增大数 | 0 | 191 | 289 | 1849 | 0 | 0 |
| 窗口累计增大数 | 0 | 28 | 35 | 107 | 0 | 0 |
| 实际增大数(%) | 0 (0.00%) | 147 (7.35%) | 147 (7.35%) | 183 (9.15%) | 51 (2.55%) | 34 (1.70%) |
| 增大者平均增量 | — | 0.003109 | 0.004118 | 0.020060 | 0.000471 | 0.000633 |
| 最大窗口增量 | 0.000000 | 0.027182 | 0.031930 | 0.156365 | 0.002361 | 0.002595 |

注：上五行为偏置幅值（cm）对应的 MSE（单位为 $10^{-2}$ cm²）及相对 NOM 降幅。下五行合并全部2000次攻击仿真，均取第50至561步。前两行计条件 MSE 增大，后三行比较实际窗口 MSE 与 NOM。增量单位为 cm²，平均增量仅计实际增大的仿真，最大增量按全组计算。

同一通信记录下，实际平方误差还含有随机后验残差。在1%档的2000次攻击仿真中，SIBC 在评价窗口内未观察到单步或累计条件 MSE 增大，仍有 34 次实际窗口 MSE 高于 NOM。表1的增量均值仅在实际误差增大的仿真中计算。全组分母包含未启用者；只比较已启用样本时，各方法对应的样本构成也会不同。

**表2　正常输出调整与攻击期条件损失（全程）**
**Table 2　Normal adjustments and conditional losses over steps 0–607**

| 指标 | PC 0.1% | PC 1% | AF | SIBC 0.1% | SIBC 1% |
| --- | --- | --- | --- | --- | --- |
| 正常：调整数 | 1 | 33 | 3000 | 1 | 7 |
| 实际 MSE 差 | +5.35e-07 | +1.61e-05 | +0.000438 | +5.4e-09 | +1.2e-07 |
| 平均额外条件 MSE | 3.9e-07 | 1.11e-05 | 0.000425 | 7.6e-11 | 3.43e-08 |
| 最大单步额外损失 | 0.0348816 | 0.098203 | 0.236371 | 2.18266e-06 | 0.000444275 |
| 攻击：单步增大数 | 191 | 289 | 1931 | 0 | 0 |
| 累计增大数 | 22 | 32 | 100 | 0 | 0 |
| 最大单步损失 | 0.355178 | 0.355178 | 1.081534 | 0.000000 | 0.000000 |
| 平均累计负改善量 | 0.304548 | 0.431398 | 1.187854 | 0.000000 | 0.000000 |

注：前四行取3000次正常仿真，后四行取2000次攻击仿真，均使用第0至607步。实际 MSE 差为方法减 NOM。单步与净累计增大按每次仿真计数；最后一行为每次仿真对单步负改善取绝对值求和后的组均值。损失单位均为 cm²。

表2使用完整608步。同一方法的全程净损失次数可以少于窗口内的次数，因为后续的正改善可抵消早期损失。两档 SIBC 在全程均未观察到条件损失。按独立二元样本计，零计数的双侧95%精确区间上限在合并2000次时为 0.184%，各固定偏置500次时为 0.735%。这两个分母分别描述合并样本和单个设置；定理1始终针对固定真实参数。

### 4.4　启用等待、通信与实现代价

以攻击起点50为等待零点，图4统计第50至561步内第一次非零输出修正。绝对时刻减去50为等待步数，未在窗口内启用者始终计入500次仿真的分母。正向大偏置、1%档的 PC 与 SIBC 累计比例首次达到50%分别在 75 和 198 步；SIBC 仅计已启用的 493 次时中位等待为 196 步。攻击前的非零调整单列于补充资料，AF 持续调整的时刻不作攻击检测延迟解释。

![](figures/wait.png){width="6.10in"}

**图4　攻击后评价窗口内首次启用的累计比例**
**Fig. 4　Cumulative first activation within the post-onset window**
注：每条曲线均以所属偏置设置的全部500次仿真为分母。横虚线为50%，未达该线时中位等待记为未达到。

表3列出完整在线入口的耗时和开发样本数。充分标定的 PC 使用10000次独立正常仿真。在同一标定池中重复抽取100、500、1000、5000和10000条记录各100次，严格档仅用100条标定记录时，正常全程调整比例的子集均值为 0.96%。这些子集共用标定池和确认集。SIBC 的检验门限由模型和风险参数确定，仍需给定偏置先验与限幅。

**表3　标定需求与单线程在线计算耗时**
**Table 3　Calibration sizes and single-thread online costs**

| 方法 | 标定数 | 选参数 | 全程均值 | 单步均值 | 95%分位 | 单步最大 |
| --- | --- | --- | --- | --- | --- | --- |
| NOM | 0 | 0 | 8.261 | 0.014 | 0.016 | 0.500 |
| AF | 0 | 900 | 24.133 | 0.040 | 0.052 | 1.403 |
| PC 0.1% | 10000 | 0 | 17.139 | 0.028 | 0.042 | 1.190 |
| SIBC 0.1% | 0 | 0 | 27.692 | 0.046 | 0.069 | 18.745 |
| PC 1% | 10000 | 0 | 14.557 | 0.024 | 0.036 | 1.132 |
| SIBC 1% | 0 | 0 | 21.336 | 0.035 | 0.052 | 1.542 |

注：耗时单位为 ms。全程指608步，单步统计含标称更新、检验和补偿。每种方法各50次单线程回放。标定记录的原始生成耗时未记录。

在独立的通信敏感性比较中，$Z=1,2,4$ 时四种攻击的平均量测上行率分别为 2.73%、5.02%、9.16%。每个 $Z$ 内各方法共用同一记录，各 $Z$ 对应的触发历史不同。$Z=4$ 时，SIBC 1% 档的平均 MSE 降幅为 23.80%，AF 为 21.36%，PC 两档分别为 34.94% 和 35.90%。在正向大偏置、严格档的已启用仿真中，$Z=1$ 和 $4$ 的中位等待分别为 317 和 175 步。单线程回放的样本最大耗时低于本模型的1 s采样周期，其数值只反映所测入口与计算环境。

## 5　结论

SIBC 利用已有通信记录确定附加修正的方向和幅值，保留标称滤波、触发规则及预测中心反馈。对固定方向和当前保留的偏差范围，最小投影为正是存在严格改善步长的充要条件。模型准确、事件可信且连续检验有效时，有限时域内真实参数共同保留的概率至少为 $1-\varepsilon$。在此事件上，正常输出维持标称值，攻击情形下非零补偿严格降低当前条件 MSE。仿真中 SIBC 降低了相对标称估计的平均误差，有害修正较少，但确认方向较迟，实际样本误差仍可能增大。其适用范围为可信事件记录下触发后注入的恒定偏置及同一记录下的估计输出。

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

固定候选攻击起点 $k$。由引理1，式（5）的预测偏移 $\nu_{\theta,s}$ 与候选新息 $\tilde y_{\theta,s}$ 均为幅值 $b$ 的仿射函数。记 $\mathcal S=\{s:k\le s\le\tau,\ \gamma_s=1\}$。取对数并减去无攻击对数似然，将高斯平方项展开，有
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

实现所用主要参数如下。$u$ 是沿候选方向的搜索步距，$\eta$ 是对数似然比较余量。
$$
\begin{array}{ll}
\text{候选幅值/cm} & \pm(0.07,0.14,0.21,0.28,0.35)\\
u/\|\tilde{\boldsymbol d}\|_1 & 0.00025\,\mathrm{cm}\\
\eta & 10^{-9}\\
\text{每段最多二分次数} & 58
\end{array}
$$
对每个起点，以发送概率为零的幅值 $z_s-\hat y_s^-$ 分割待排除区间。正式入口按以下数值设置检验。

（1）从网格最大似然候选取方向，先除以最大绝对分量，再保留六位小数。候选得分非正或该分量小于 $10^{-14}$ 时不提出方向。记 $\eta=10^{-9}$，仅在 $h_\tau>\eta$ 且有网格候选得分高于 $h_\tau+\eta$ 时继续。

（2）各光滑段以中点函数值及导数构造切线，两端切线值之大者为整段上界[29]。上界严格小于 $h_\tau-\eta$ 才排除。中点函数值已达到门限时保留该段，否则按导数符号缩短搜索段。每段至多58次；遇非有限函数值或导数、不能继续细分或未能排除时保留候选。触发零点的单点段按对数似然负无穷处理。

（3）采用上列步距 $u$。由超过门限的网格候选最小投影 $p$ 给出整数上限 $\max(0,\lfloor p/u\rfloor+1)$，逐起点收紧上限，用整数二分至相邻格点。正式入口采用双精度切线上界。另行核验入口可求导数零点（绝对容差 $10^{-14}$），迭代上限为求解库默认的100次。核验异常会中止该次核查。数值余量用于工程计算，解析覆盖结论依赖连续排除判据有效。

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

[16]	WILLSKY A S, JONES H L. A generalized likelihood ratio approach to the detection and estimation of jumps in linear systems[J]. IEEE Transactions on Automatic Control, 1976, 21(1): 108–112. DOI: 10.1109/TAC.1976.1101146.

[17]	LI M, HU Y, GUO J. State estimation for linear discrete-time systems with binary-valued quantized innovations against data tampering attacks[J]. Journal of the Franklin Institute, 2024, 361(8): 106817. DOI: 10.1016/j.jfranklin.2024.106817.

[18]	LI M, HU Y, GUO J. Fusion state estimation of CPS under quantized observations and tampering attacks[J]. IEEE Sensors Journal, 2024, 24(11): 18232–18243. DOI: 10.1109/JSEN.2024.3393725.

[19]	LI M, HU Y, GUO J. Transmission scheduling for remote state estimation with quantized communication against tampering attacks[J]. Ad Hoc Networks, 2025, 178: 103997. DOI: 10.1016/j.adhoc.2025.103997.

[20]	LI M, XUE W, ZHAO Y, et al. Remote state estimation with quantized communication against Markov tampering attack[J]. IEEE Transactions on Signal and Information Processing over Networks, 2026, 12: 452–463. DOI: 10.1109/TSIPN.2026.3672342.

[21]	LIU J, LI M, GUO J. Remote estimation with binary-switching sensors under tampering attack: Identification-compensated method using quantized communication[J]. Ad Hoc Networks, 2026, 190: 104269. DOI: 10.1016/j.adhoc.2026.104269.

[22]	DEGHAT M, UGRINOVSKII V, SHAMES I, et al. Detection and mitigation of biasing attacks on distributed estimation networks[J]. Automatica, 2019, 99: 369–381. DOI: 10.1016/j.automatica.2018.10.052.

[23]	XU H, YANG Y, SHANG J, et al. Integrity attacks on remote estimation with spatial-temporal information sources[J]. Automatica, 2023, 155: 111172. DOI: 10.1016/j.automatica.2023.111172.

[24]	KHAZRAEI A, PAJIĆ M. Attack-resilient state estimation with intermittent data authentication[J]. Automatica, 2022, 138: 110035. DOI: 10.1016/j.automatica.2021.110035.

[25]	XU W Y, WANG Z D, HU L, et al. State estimation under joint false data injection attacks: Dealing with constraints and insecurity[J]. IEEE Transactions on Automatic Control, 2022, 67(12): 6745–6753. DOI: 10.1109/TAC.2021.3131145.

[26]	CHEN K, SONG H, SHI P, et al. Probability-guaranteed distributed set-membership secure fusion estimation against nonlinear hybrid attacks[J]. IEEE Transactions on Automation Science and Engineering, 2025, 22: 5539–5550. DOI: 10.1109/TASE.2024.3424190.

[27]	ZHANG X Y, YANG G H. Distributed secure state estimation for cyber-physical systems: A residual-exchanging approach under FDI attacks[J]. Journal of the Franklin Institute, 2026, 363(13): 108914. DOI: 10.1016/j.jfranklin.2026.108914.

[28]	HOWARD S R, RAMDAS A, MCAULIFFE J, et al. Time-uniform, nonparametric, nonasymptotic confidence sequences[J]. The Annals of Statistics, 2021, 49(2): 1055–1080. DOI: 10.1214/20-AOS1991.

[29]	BOYD S, VANDENBERGHE L. Convex Optimization[M]. Cambridge: Cambridge University Press, 2004.

## Constant Bias Attack Compensation for Stochastic Event-Triggered Remote State Estimation

**Abstract:**　To address constant bias attacks with unknown onset time and amplitude in stochastic event-triggered remote state estimation, a safe interval bias compensation (SIBC) method based on attack amplitude intervals is proposed. First, the recursion of the state estimation bias induced by the attack is derived; using the joint likelihood of trusted triggering records and received measurements, candidate compensation directions are tested and the corresponding attack amplitude intervals are updated for each candidate onset time. Second, based on the minimum projection of the state estimation bias along a given direction, a necessary and sufficient condition for compensability is established, and the optimal compensation step under an output magnitude bound is derived. On this basis, the conditional mean-square error (MSE) before and after compensation is analyzed over a finite horizon. Theoretical analysis shows that under an accurate model, trusted triggering records, and valid continuous-amplitude tests, for any fixed true attack parameter, the conditional MSE after compensation does not exceed that of the nominal estimate simultaneously over the given horizon with probability at least $1-\varepsilon$. Numerical simulations on a two-tank model demonstrate that at $\varepsilon=0.01$, the window-averaged MSE decreases by 18.71% and 19.70% relative to the nominal estimate under attack amplitudes of $+0.35\text{ cm}$ and $-0.35\text{ cm}$, respectively.

**Key words:**　stochastic event triggering; remote state estimation; false data injection attack; bias compensation; conditional mean-square error
