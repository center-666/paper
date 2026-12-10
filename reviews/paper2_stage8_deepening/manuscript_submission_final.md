# 随机事件触发远程估计的区间偏置补偿

**摘要：**　随机事件触发远程估计中，已发送量测可能叠加发生时刻与幅值未知的恒定偏置。为在两次参数更新之间持续利用已有观测约束，提出固定幅值区间传播方法（FI）。接收端在预设时刻按候选发生时刻收紧偏置区间，随后沿滤波动态传播补偿方向，由区间端点计算限幅修正量。在系统矩阵可逆且各次更新满足连续幅值判据时，对任一固定真实参数，以至少 $1-\varepsilon$ 的概率，有限时域内每次非零补偿均降低当时的条件均方误差。双容液位仿真中，正、负 0.35 cm 偏置下窗口平均均方误差较标称估计分别降低 1.32% 和 1.51%。无攻击组未出现误补偿，偏置组未观察到单步或累计条件均方误差增大；等待多个候选均支持同一修正限制了全窗口平均收益。

**关键词：**　随机事件触发；远程状态估计；恒定偏置；区间补偿；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

## 0　引言

单传感器远程状态估计需要在通信负载与估计精度之间折中。在随机事件触发机制下，触发参考值 $c_t=\boldsymbol{C}\hat{\boldsymbol{x}}_t^-+r_t$ 由先验量测预测值与同步已知偏移量组成。量测越接近该值，未触发的概率越高。Han 等[1]利用这项信息建立条件高斯滤波递推。新息反馈量化[2]从每次传输的数据量入手节约通信资源，相关研究还涉及多传感器调度[3]、非线性估计[4]及后验信息调度[5]。本文考虑发送时可获得连续量测、其余时刻仍可观测触发状态的系统。

本文的部署条件是传感器在本地完成事件触发判断，接收端可核对触发指示变量、触发参考值和时序。已发送量测在后续链路叠加的偏置仍会进入滤波器，并经标称预测间接影响以后的触发参考值。稀疏量测可能同时支持多组发生时刻和幅值，按最可能的一组修正输出，会使其他候选下的条件均方误差增大。

已有研究分析了检测约束下的欺诈攻击[6]，也利用水印和残差开展攻击检测[7]。对随机调度与受攻击估计器的研究揭示了误差演化及隐蔽条件[8–13]，单维加密则可用于主动防护[14]。对于已经进入滤波器的偏置，接收端还需判断当前该修正多少。

Friedland[15]利用两级滤波分离状态与偏置。基于量化观测、传输调度及攻击模型的辨识补偿[16–20]，以及分布式估计、时空信息、间歇数据认证、约束与融合方法[21–26]，提供了不同的信息利用方式。单通道系统既缺少空间冗余，又面临未触发期间估计偏差仍随滤波递推变化的问题。

本文的工作有两项。第一，利用触发与未触发记录对各候选发生时刻建立偏置幅值区间，借助多时刻联合概率界[27]控制真实参数被误排除的概率。第二，沿滤波偏差动态传播补偿方向，由同一恒定幅值在不同时刻的端点投影计算限幅修正量，给出有限时域内的条件均方误差保证。双容液位仿真比较各方法的平均精度、条件风险与首次补偿等待时间。

## 1　系统与补偿目标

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

事件触发判断使用触发参考值 $c_t=\boldsymbol{C}\hat{\boldsymbol{x}}_t^-+r_t$。其中 $\boldsymbol{C}\hat{\boldsymbol{x}}_t^-$ 为先验量测预测值，$r_t$ 为收发双方同步已知的偏移量。$r_t=0$ 时直接使用先验量测预测值；若偏置已影响量测预测，非零偏移可使相反符号的偏置产生不同的未触发概率。给定原始量测与触发参考值，发送概率为
$$
g(y_t-c_t)=1-\exp[-Z(y_t-c_t)^2/2],\quad Z>0. \tag{2}
$$
触发随机数独立于状态、过程噪声和量测噪声。

### 1.2　接收记录与标称滤波

**假设2**　触发指示变量 $\gamma_t$ 由未受污染的量测依据式（2）产生。触发指示变量与触发参考值未受篡改，时钟同步，数据包时序可核对，已发送量测可靠到达，接收端可以区分真实未触发与丢包。触发参考值由标称卡尔曼滤波器递推产生，可能受到此前污染量测的间接影响；“未受篡改”指收发两端同步记录并使用同一数值。

攻击自未知时刻 $k$ 开始，仅在触发发送时叠加恒定偏置 $b\in[-b_{\max},b_{\max}]$。令 $\beta_{k,t}=b\mathbf{1}_{\{t\ge k\}}$，则 $\gamma_t=1$ 时的接收量测为 $z_t=y_t+\beta_{k,t}$。接收端使用可靠的事件记录及上传量测，历史观测信息集记为 $\mathcal H_t=\{(c_s,\gamma_s,\gamma_sz_s):0\le s\le t\}$，未触发时第三项记为零。

接收端输出 $\hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\boldsymbol{\delta}_t^{\mathrm{c}}$。图1中两支路读取同一记录，补偿量仅作用于估计输出，下一时刻的触发参考值仍由标称预测产生。

![](submission_evidence/fi_final/figures/system.png){width="6.10in"}

**图1　随机事件触发远程估计与区间偏置补偿结构**
**Fig. 1　Architecture of stochastic event-triggered remote estimation with interval bias compensation**
注：触发指示变量 $\gamma_t$ 由未受污染的量测生成，恒定偏置在事件触发后注入。触发指示变量、触发参考值与数据包时序未受篡改。触发参考值由标称估计支路产生。

标称卡尔曼滤波器（NOM）从 $(\hat{\boldsymbol{x}}_0^-,\boldsymbol{P}_0^-)=(\hat{\boldsymbol{x}}_0,\boldsymbol{P}_0)$ 出发。读入本步观测后，无上标的 $\hat{\boldsymbol{x}}_t$ 表示标称后验估计。发送与未触发的等效方差分别为 $R_1=R$、$R_0=R+1/Z$。记 $\bar z_t$ 为当前的等效量测，状态与协方差的预测为
$$
\begin{aligned}
\hat{\boldsymbol{x}}_t^-&=\boldsymbol{A}\hat{\boldsymbol{x}}_{t-1}+\boldsymbol{B}\boldsymbol{u}_{t-1}\quad(t\geqslant1),\\
\boldsymbol{P}_t^-&=\boldsymbol{A}\boldsymbol{P}_{t-1}^+\boldsymbol{A}^{\mathsf T}+\boldsymbol{Q}\quad(t\geqslant1).
\end{aligned}
$$
读入本时刻的触发指示变量后，以相应的等效量测更新预测：
$$
\begin{aligned}
\boldsymbol{K}_{\gamma_t,t}&=\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}(\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R_{\gamma_t})^{-1},\\
\bar z_t&=\begin{cases}z_t,&\gamma_t=1,\\c_t,&\gamma_t=0.\end{cases}\\
\hat{\boldsymbol{x}}_t&=\hat{\boldsymbol{x}}_t^-+\boldsymbol{K}_{\gamma_t,t}(\bar z_t-\boldsymbol{C}\hat{\boldsymbol{x}}_t^-),\\
\boldsymbol{P}_t^+&=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{P}_t^-.
\end{aligned}
$$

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

固定非零补偿方向 $\boldsymbol{d}$ 并令 $\boldsymbol{\delta}_t^{\mathrm{c}}=\lambda_t \boldsymbol{d}$ 后，式（3）仅取决于方向上偏差的投影 $\boldsymbol{d}^{\mathsf T}\boldsymbol{\delta}_t$ 与补偿幅值 $\lambda_t$。因此，只需对所有可行偏置候选建立共同的偏差投影下界，即可决定沿该方向可用的补偿幅值。单次仿真的实际平方误差还包含随机后验残差。若状态各分量量纲不同，可通过线性归一化统一处理。

## 2　偏置响应与输出补偿律

本节先假设已获得各候选发生时刻的可行偏置区间，推导未知偏置到滤波偏差的线性响应与限幅输出补偿律。第 3 节再说明如何由历史接收记录在线更新方向与区间。

### 2.1　单位偏置响应

为在幅值未知时计算补偿量，先考察单位偏置如何随滤波递推传递至当前估计。

**引理1（单位偏置响应）**　在假设1、2下，对任一候选攻击参数，给定同一观测历史和触发状态，状态后验仍为高斯分布，其协方差递推 $\boldsymbol{P}_t^+$ 与标称滤波器相同。令 $\boldsymbol{F}_t=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{A}$，从 $\boldsymbol{H}_{k,-1}=\boldsymbol{0}$ 正向递推
$$
\boldsymbol{H}_{k,t}=\boldsymbol{F}_t\boldsymbol{H}_{k,t-1}+\gamma_t\boldsymbol{K}_{1,t}\mathbf{1}_{\{t\ge k\}} .\tag{4}
$$
则固定参数下的标称估计偏差为 $\boldsymbol{\delta}_t=b\boldsymbol{H}_{k,t}$。

证明　在触发发送情形下，给定参数和接收量测即可还原原始量测 $z_t-\beta_{k,t}$。触发概率在给定该值后为常数，可以采用通常的高斯量测更新。未触发时，对未发送量测积分，等价于以 $c_t$ 为虚拟量测、以 $R+1/Z$ 为等效方差的高斯更新。因此，对同一记录，候选与标称滤波具有相同的协方差递推和增益。两者预测均值作差，共同的控制输入抵消；发送时所用量测相差 $\beta_{k,t}$，未触发时使用同一触发参考值。于是 $\boldsymbol{\delta}_t=\boldsymbol{F}_t\boldsymbol{\delta}_{t-1}+\gamma_t\boldsymbol{K}_{1,t}\beta_{k,t}$。由零初始差与式（4）归纳即得结论。

正向递推将未知幅值 $b$ 从误差动态中分离出来，无需为每个幅值并行运行卡尔曼滤波器，也不要求 $\boldsymbol{F}_t$ 或 $\boldsymbol{A}$ 可逆。对应同一首次受偏置污染的发送时刻的候选发生时刻具有相同的响应与似然，可合并计算。

### 2.2　伴随方向传播与区间端点投影下界

设候选发生时刻 $k\in\mathcal K$ 的恒定幅值位于 $[L_k,U_k]$。由引理1，偏差位于 $L_k\boldsymbol{H}_{k,t}$ 与 $U_k\boldsymbol{H}_{k,t}$ 之间的线段。沿当前方向 $\boldsymbol{d}_t$ 取两端点中较小的投影，再对发生时刻取最小，得
$$
\begin{aligned}
q_{k,t}&=\boldsymbol{d}_t^{\mathsf T}\boldsymbol{H}_{k,t},\\
s_t&=\min_{k\in\mathcal K}\min\{L_kq_{k,t},U_kq_{k,t}\} .\end{aligned}\tag{5}
$$
在成功更新之间，FI 保持幅值区间，解转置线性方程 $\boldsymbol{F}_t^{\mathsf T}\boldsymbol{d}_t=\boldsymbol{d}_{t-1}$。由引理1，
$$
\begin{aligned}
\boldsymbol{d}_t^{\mathsf T}\boldsymbol{\delta}_t
={}&\boldsymbol{d}_{t-1}^{\mathsf T}\boldsymbol{\delta}_{t-1}\\
&+\gamma_t b\,\boldsymbol{d}_t^{\mathsf T}\boldsymbol{K}_{1,t}\mathbf1_{\{t\ge k\}} .
\end{aligned}
$$
未触发时，未缩放的偏差投影保持不变。触发时，增量仍与同一幅值 $b$ 成正比；若所有可行幅值均产生同向增量，原正下界得以保持。固定方向方法沿用上次方向，两者均按式（5）求下界。

记 $V_t=\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R_{\gamma_t}$。由行列式引理，$\det(\boldsymbol{F}_t)=\det(\boldsymbol{A})R_{\gamma_t}/V_t$，故传播要求 $\boldsymbol{A}$ 可逆。未限幅时改善下界为 $s_t^2/\|\boldsymbol{d}_t\|_2^2$；即使投影保持，方向范数增长仍会减小改善下界。

### 2.3　限幅输出补偿量

取 $\boldsymbol{\delta}_t^{\mathrm{c}}=\lambda_t \boldsymbol{d}_t$。若真实参数仍被保留且 $s_t>0$，方向上的最坏条件均方误差改善下界为 $2\lambda_t s_t-\lambda_t^2\|\boldsymbol{d}_t\|_2^2$。在 $\|\boldsymbol{\delta}_t^{\mathrm{c}}\|_1\le \delta_{\max}$ 的限制下，补偿律为
$$
\lambda_t=\min\!\left\{\frac{s_t}{\|\boldsymbol{d}_t\|_2^2},\frac{\delta_{\max}}{\|\boldsymbol{d}_t\|_1}\right\},\qquad \hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\lambda_t \boldsymbol{d}_t .\tag{6}
$$

该下界是关于 $\lambda_t$ 的开口向下抛物线，在 $\lambda_t^*=s_t/\|\boldsymbol{d}_t\|_2^2$ 处达到峰值。等比例 $\ell_1$ 限幅使 $\lambda_t$ 留在单调递增区间 $(0,\lambda_t^*]$，保持补偿方向，并保证当前条件均方误差严格下降。没有有效方向、候选区间为空或投影下界非正时，取 $\boldsymbol{\delta}_t^{\mathrm{c}}=\boldsymbol{0}$。

## 3　一致性判别、区间更新与性能保证

### 3.1　联合似然比与多时刻概率保证

为判断候选攻击能否解释历史记录，需要同时计算未触发的概率和接收特定量测的概率密度。对 $\theta=(k,b)$，记候选预测均值为 $\hat{\boldsymbol{x}}_t^{\theta,-}$。给定过去的接收记录及本时刻已知的 $r_t$，令
$$
\begin{aligned}
\nu_{\theta,t}&=c_t-\boldsymbol{C}\hat{\boldsymbol{x}}_t^{\theta,-},\\
\tilde{z}_{\theta,t}&=z_t-\beta_{k,t}-c_t,\quad S_t=\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R .
\end{aligned}
$$

以 $\varphi_S$ 表示方差为 $S$ 的零均值高斯密度。触发指示变量与接收量测的混合条件分布为
$$
\begin{aligned}
p_{\theta,t}(0)&=\frac{\exp[-\nu_{\theta,t}^2/(2(S_t+1/Z))]}{\sqrt{1+ZS_t}},\\
p_{\theta,t}(1,z_t)&=\varphi_{S_t}(\tilde{z}_{\theta,t}+\nu_{\theta,t})g(\tilde{z}_{\theta,t}).
\end{aligned}\tag{7}
$$

这里 $p_{\theta,t}(1,z)$ 是发生发送且收到量测 $z$ 的联合密度。未触发概率与该密度在量测域上的积分之和为 1。令 $p_\theta^{(\tau)}$ 为截至 $\tau$ 的记录似然，$p_0^{(\tau)}$ 为无攻击似然。附录 A 构造归一化多模型加权参考分布 $q^{(\tau)}=p_0^{(\tau)}E_\tau$。在预设更新时刻保留满足 $p_\theta^{(\tau)}\ge\varepsilon q^{(\tau)}$ 的候选，等价于对数似然比 $\ln(p_\theta^{(\tau)}/p_0^{(\tau)})\ge h_\tau$，其中 $h_\tau=\ln(\varepsilon E_\tau)$。

**引理2（真实参数同时保留概率）**　对任一固定真实参数，在任意有限时域内所有预设更新时刻均保留该参数的概率至少为 $1-\varepsilon$。

证明　记 $D_\tau$ 为首次误排除发生在 $\tau$ 的事件。其上有 $p_\theta^{(\tau)}<\varepsilon q^{(\tau)}$。在 $D_\tau$ 上积分得 $P_\theta(D_\tau)\le\varepsilon Q_{\mathrm{ref}}(D_\tau)$。各时刻的参考分布来自同一归一化递推，首次排除事件两两互斥，对各 $\tau$ 求和即得 $\sum_\tau P_\theta(D_\tau)\le\varepsilon$。

这一多时刻联合概率界[27]控制反复更新过程中至少一次误排除真实参数的总概率，各次更新共用同一个 $\varepsilon$。

### 3.2　连续幅值判别与可行偏置区间更新

记 $\ell_{k,\tau}(b)=\ln(p_{k,b}^{(\tau)}/p_0^{(\tau)})$。在更新时刻 $\tau$，考察 $k=0,\ldots,\tau$，按偏置注入后的首次发送合并等价候选。未来发生的偏置与尚未污染任何发送的候选均归入零响应类，首次启用前须连同无攻击模型一起考察。连续搜索对每个发生时刻覆盖完整先验 $[-b_{\max},b_{\max}]$，历史区间仅用于累积方向约束。首先，在发生时刻与幅值的离散网格上取最大对数似然比候选，将其非零估计偏差归一化，构造候选补偿方向 $\tilde{\boldsymbol{d}}$。对给定 $\zeta>0$，须在连续幅值区间上考察沿该方向偏差投影不足的候选参数
$$
\mathcal B_\tau(\tilde{\boldsymbol{d}},\zeta)
=\{(k,b):b\tilde{\boldsymbol{d}}^{\mathsf T}\boldsymbol{H}_{k,\tau}\le\zeta\}.
$$
连续判别覆盖了相邻网格点之间可能引起过补偿的幅值。无攻击以及攻击发生后尚无发送的候选具有零响应，亦计入判别。

其次，对固定 $k$，在假定偏置发生后的每个发送时刻 $s$，$b=z_s-c_s$ 意味着候选原始量测等于触发参考值，发送概率 $g(0)=0$，与观测到的发送矛盾。此处对数似然比为 $-\infty$。这些触发函数零点将幅值轴分成严格凹的光滑段（附录 A.2）。各段最大值可由端点或区间内唯一极值点确定，判别只需其保守上界。若各段在 $\mathcal B_\tau$ 内的上界均严格低于 $h_\tau$，并且存在对数似然比高于 $h_\tau$ 的可行候选，则接受该方向与下界。

最后，沿接受的方向分别收紧各候选发生时刻的幅值区间：
$$
I_{k,\tau}=I_{k,\tau^-}\cap
\{b:b\tilde{\boldsymbol{d}}^{\mathsf T}\boldsymbol{H}_{k,\tau}\ge\zeta\} .\tag{8}
$$
剔除空区间后，将剩余发生时刻记入 $\mathcal K$。这些闭区间保存历次通过的线性约束，构成累计偏置幅值的保守包络区间。

### 3.3　有限时域安全保证与在线算法

下述结论将真实参数同时保留概率转化为逐时刻输出补偿的条件风险保证。

**定理1（有限时域条件均方误差安全保证）**　在假设1、2下，设系统矩阵可逆，各次接受的方向与下界满足第 3.2 节连续幅值判据，并按算法1传播方向及计算补偿，对任意固定真实攻击参数 $\theta$ 与有限时域 $[0,T]$，
$$
\begin{gathered}
\Pr_\theta\!\left\{J_t(\hat{\boldsymbol{x}}_t^{\mathrm{c}})\le J_t(\hat{\boldsymbol{x}}_t),\ t=0,\ldots,T\right\}
\\
\ge 1-\varepsilon .
\end{gathered}
$$
当真实攻击参数未被误排除时，每次非零补偿均严格降低当前条件均方误差。

证明　由引理2，真实参数以至少 $1-\varepsilon$ 的概率在各预设时刻同时保留。因此真幅值满足各轮通过的线性约束，式（8）始终保留真实参数。由引理1和式（5），$\boldsymbol{d}_t^{\mathsf T}\boldsymbol{\delta}_t\ge s_t$。在非零补偿时，式（6）给出 $\lambda_t\|\boldsymbol{d}_t\|_2^2\le s_t$，故
$$
\Delta_t\ge2\lambda_t s_t-\lambda_t^2\|\boldsymbol{d}_t\|_2^2
\ge\lambda_t^2\|\boldsymbol{d}_t\|_2^2>0 .
$$
零补偿时两输出相同。无攻击时，$b=0$ 排除了真实参数未被排除时取得正投影保证的可能，故整个监测时域内出现误补偿的概率至多为 $\varepsilon$。此结论针对给定接收记录后的条件均方误差，单次仿真的瞬时实际平方误差仍会随噪声波动。

**算法1　固定幅值区间传播补偿（FI）**

| 项目 | 接收端运算（每个采样时刻顺序执行） |
| --- | --- |
| 输入 | 系统及触发参数，偏置先验，更新时刻集 $\mathcal{T}_{\mathrm{u}}$，$\varepsilon$，投影下界档位与限幅 $\delta_{\max}$ |
| 初始化 | 标称滤波初值，$E_{-1}=1$，$\boldsymbol{H}_{k,-1}=\boldsymbol{0}$，$\boldsymbol{d}_{-1}=\boldsymbol{0}$，$\mathcal K=\varnothing$ |
| 1 | **滤波与响应。** 读取 $(c_t,\gamma_t,\gamma_t z_t)$，更新标称滤波及 $\boldsymbol{F}_t$。首次启用前纳入 $k=t$，按式（4）更新响应，并更新候选对数似然比与 $E_t$ |
| 2 | **方向传播。** 若上步方向非零，解 $\boldsymbol{F}_t^{\mathsf T}\boldsymbol{d}_t=\boldsymbol{d}_{t-1}$；否则置 $\boldsymbol{d}_t=\boldsymbol{0}$ |
| 3 | **周期更新。** 若 $t\in\mathcal{T}_{\mathrm{u}}$，令 $h_t=\ln(\varepsilon E_t)$，构造候选方向并按第 3.2 节逐档验证。通过时用该方向替换 $\boldsymbol{d}_t$，按式（8）收紧区间并更新 $\mathcal K$ |
| 4 | **端点与限幅。** 若方向非零且 $\mathcal K\ne\varnothing$，按式（5）求 $s_t$。若 $s_t>0$，由式（6）取 $\boldsymbol{\delta}_t^{\mathrm{c}}=\lambda_t\boldsymbol{d}_t$；其余情况取零 |
| 5 | **输出与预测。** 输出 $\hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\boldsymbol{\delta}_t^{\mathrm{c}}$，由标称滤波器计算下一时刻触发参考值 |

注：按升序验证各档下界，首个未通过档终止搜索。已有档位通过时，本步使用通过的最高档；本次更新无一档通过时，本步输出标称估计，已有区间及传播方向留待下一步使用。

## 4　双容液位系统仿真与结果分析

### 4.1　仿真设置与对比方法

采用双容液位背景下的二维线性数值模型。两个状态分别表示相对于工作点的液位偏差，单位为 cm。传感器仅量测第一维液位，第二维通过动态耦合参与估计。采样周期 $T_s=1$ s，参数取
$$
\begin{aligned}
\boldsymbol{A}&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},&
\boldsymbol{B}&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix},\\
\boldsymbol{C}&=[1,0],&\boldsymbol{Q}&=0.0025\boldsymbol{I} .
\end{aligned}
$$

系统渐近稳定且可观，$\det(\boldsymbol{A})=0.853$。取 $R=0.02$、$Z=2$、$\hat{\boldsymbol{x}}_0^-=\boldsymbol{0}$ 和 $\boldsymbol{P}_0=0.25\boldsymbol{I}$。已知输入每 60 步在 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 之间切换。初始参考偏移为零，随后各时刻采用半宽约为 0.01163 cm 的独立均匀参考偏移。

每次仿真包含 $t=0,\ldots,607$ 共 608 步。无攻击组进行 3000 次独立蒙特卡洛仿真。攻击自 $k=50$ 起，偏置为 $+0.35,-0.35,+0.25,-0.25$ cm 的各组分别进行 500 次，共计 5000 次。各组采用同一双侧先验 $[-0.35,0.35]$ cm。无攻击、正大偏置、负大偏置的实际平均量测发送率分别为 4.11%、5.52%、5.58%。未触发期间仍记录触发指示变量。

四种方法读取同一历史观测。PC 在四个更新时刻从 $\{\pm0.07,\pm0.14,\pm0.21,\pm0.28,\pm0.35\}$ cm 及候选发生时刻中选取对数似然比最大者。阈值 8.5905 取自独立的 10000 次无攻击仿真，将每次四个时刻的最大值升序排列，取第 9990 个。超过阈值则按该候选修正，否则将修正量及偏置估计归零；更新间按已选偏置传播修正量。AF 将偏置作为零初值随机游走，初始方差和增量方差均设为 $10^{-4}$，状态初值与 NOM 相同。未触发时以触发参考值作为无偏置虚拟量测更新，触发时以触发概率修正后验前两矩并作高斯近似。

为考察低频更新时约束的跨时刻复用，FI 与 PC 均在第 127、255、383 和 511 步更新，索引从零计。取 $\varepsilon=0.001$；正对数似然比对应的偏差向量按无穷范数归一化（至少 $10^{-14}$），各分量保留六位小数。三档下界系数为 0.025、0.05、0.10 cm，均乘候选方向的 $\ell_1$ 范数。双精度实现要求至少一组候选超过 $h_t+u$，各段保守上界低于 $h_t-u$，$u=10^{-9}$，驻点求根容差为 $10^{-14}$ cm。各方法的输出修正均取 $\ell_1$ 限幅 $\delta_{\max}=1$ cm。

评价窗口为 $\mathcal W=\{50,\ldots,561\}$。窗口平均 MSE 先对每次仿真的两维实际误差平方和作时间平均，再在组内平均。各方法相对 NOM 的降幅由未舍入均值计算。单步和累计条件均方误差增大分别指窗口内至少一次 $\Delta_t<-10^{-10}$ 和 $\sum_{t\in\mathcal W}\Delta_t<-10^{-10}$，其中 $\Delta_t$ 按真实参数由式（3）离线计算。启用、单步增大或累计增大的次数均以仿真为单位，每次至多计一次。首次补偿等待时间定义为窗口内首次非零补偿索引减 50，仅在已启用的仿真中统计。在线耗时另用完整记录测量。

### 4.2　单次仿真动态与平均误差演化

图2采用正大偏置组预选的第一个样本。偏置自 $t=50$ 注入，正投影约束在 $t=255$ 首次产生非零补偿。此前两个滤波输出重合；此后实际液位误差仍受随机扰动影响。

![](submission_evidence/fi_final/figures/errors.png){width="6.10in"}

**图2　正大偏置下的液位估计误差、输出补偿与条件风险改善**
**Fig. 2　Level estimation errors, output correction and conditional risk reduction under positive bias**
注：(a)、(b) 分别给出两个液位分量的估计误差（估计值减真实值），蓝色阴影表示首次补偿后两种误差之差。(c) 底部短线表示触发发送，竖虚线表示预设更新时刻。(d) 的 $\Delta_t$ 利用真实参数离线计算，在线下界为 $\underline{\Delta}_t=2\lambda_t s_t-\lambda_t^2\|\boldsymbol{d}_t\|_2^2$；零补偿时下界记为零。

图2(d)中，非零补偿时在线下界为正，实际条件改善量达到或超过该下界。图3按组纳入全部 500 次仿真，含尚未启用补偿的样本；更新前的等待期也计入全窗口精度。

![](submission_evidence/fi_final/figures/means.png){width="6.10in"}

**图3　正、负大偏置下逐时刻平均平方估计误差**
**Fig. 3　Mean squared estimation error under positive and negative large biases**
注：两面板共用纵轴，竖虚线标示更新时刻。每个时刻对本组全部 500 次仿真的两维误差平方和取平均，蓝色阴影表示 NOM 与 FI 均值之差。

### 4.3　统计性能对比与计算开销

表1比较全窗口的平均精度，表2给出同一窗口内发生过输出修正与条件风险增大的仿真次数。

**表1　窗口平均 MSE 及相对标称估计的降幅**
**Table 1　Window MSE and reduction relative to the nominal estimate**

| 偏置 / cm | 仿真次数 | 窗口平均 MSE / cm² |  |  |  | 相对 NOM 降幅 / % |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
|  |  | NOM | PC | AF | FI | PC | AF | FI |
| 0 | 3000 | 0.03706 | 0.03706 | 0.03752 | 0.03706 | −0.001 | −1.25 | 0.00 |
| +0.35 | 500 | 0.05992 | 0.04537 | 0.04527 | 0.05912 | 24.28 | 24.44 | 1.32 |
| −0.35 | 500 | 0.05960 | 0.04475 | 0.04390 | 0.05870 | 24.91 | 26.34 | 1.51 |
| +0.25 | 500 | 0.04670 | 0.04153 | 0.03867 | 0.04656 | 11.09 | 17.21 | 0.31 |
| −0.25 | 500 | 0.04739 | 0.04199 | 0.03923 | 0.04728 | 11.39 | 17.22 | 0.25 |

注：降幅由未舍入的组均值计算。

AF 在偏置下获得较高的平均精度，但没有逐时刻条件风险约束。无攻击时标称输出已是条件均值，任何非零修正均使 $\Delta_t=-\|\boldsymbol{\delta}_t^{\mathrm{c}}\|_2^2<0$；此时 AF 偏离 NOM 是估计未知偏置的代价。FI 需等待各候选均支持同一修正，偏置较小时更难启用。正、负大偏置组已启用 FI 的首次补偿等待时间中位数分别为 333、333 步。

**表2　各偏置情形下输出修正与条件均方误差增大的仿真次数**
**Table 2　Runs with output corrections or increases in conditional MSE**

| 统计指标 | 方法 | 无攻击 (3000) | +0.35 cm (500) | −0.35 cm (500) | +0.25 cm (500) | −0.25 cm (500) |
| --- | --- | --- | --- | --- | --- | --- |
| 输出修正仿真次数 | PC | 2 | 500 | 497 | 497 | 493 |
|  | AF | 3000 | 500 | 500 | 500 | 500 |
|  | FI | 0 | 391 | 383 | 218 | 199 |
| 至少一次单步条件 MSE 增大次数 | PC | 2 | 32 | 24 | 17 | 12 |
|  | AF | 3000 | 463 | 464 | 447 | 460 |
|  | FI | 0 | 0 | 0 | 0 | 0 |
| 累计条件 MSE 增大次数 | PC | 2 | 24 | 18 | 15 | 11 |
|  | AF | 3000 | 42 | 30 | 10 | 10 |
|  | FI | 0 | 0 | 0 | 0 | 0 |

注：每次仿真在每项指标内至多计一次，NOM 各项为零。AF 的输出修正指其估计偏离 NOM。

同一批正、负大偏置记录上，FI 的窗口降幅分别为 1.32%、1.51%，原固定方向为 6.14%、7.20%；每次仿真在窗口内实际非零修正的平均步数分别为 126.7、141.8 和 125.7、140.7（均含未启动样本）。原固定方向在高档未通过时延至下步启用已通过档位，FI 当步即可使用；伴随传播虽可保持未触发时的投影，方向范数增长仍限制可用的修正幅值。

在 Intel Core Ultra 9 285H 上，以正、负大偏置组各 10 次完整记录作单进程单线程计时，范围为读取本步观测至输出估计。12080 个常规采样时刻的均值与第 95 百分位为 0.025、0.044 ms，80 个更新时刻为 2.67、11.54 ms。更新步的最大观测值为 22.22 ms，低于本模型的 1 s 采样周期。

## 5　结论

FI 按候选发生时刻保存恒定偏置约束，沿滤波动态传播方向，由区间端点确定限幅补偿量。对可逆系统，按第 3.2 节连续幅值判据更新时，以至少 $1-\varepsilon$ 的概率，有限时域内每次非零补偿均严格降低当前条件均方误差。双容液位仿真显示，等待共同有效的方向限制了平均精度收益，同时避免了所测记录中的单步或累计条件风险增大。方法依赖可靠的触发记录与触发后恒定偏置假设；时变偏置及补偿输出参与闭环控制时的性能有待研究。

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

固定候选发生时刻 $k$。由引理1，式（7）的预测偏移 $\nu_{\theta,s}$ 与量测残差 $\tilde{z}_{\theta,s}$ 均为幅值 $b$ 的仿射函数。记 $\mathcal S=\{s:k\le s\le\tau,\ \gamma_s=1\}$。取对数并减去无攻击对数似然，将高斯平方项展开，有
$$
\begin{aligned}
\ell_{k,\tau}(b)={}&\alpha_{k,\tau}b-\tfrac12\kappa_{k,\tau}b^2\\
&+\sum_{s\in\mathcal S}\ln\frac{g(z_s-c_s-b)}{g(z_s-c_s)} .
\end{aligned}
$$
常数项因 $\ell_{k,\tau}(0)=0$ 抵消。$\kappa_{k,\tau}$ 为各仿射项斜率平方除以相应方差之和，故高斯项的二阶导数为 $-\kappa_{k,\tau}\le0$。

对 $s\in\mathcal S$，令 $r=z_s-c_s-b\ne0$、$h=Zr^2/2>0$。对 $r$ 求导有 $h'=Zr$、$h''=Z$。由链式法则与商法则，
$$
\begin{aligned}
(\ln g)'(r)&=\frac{e^{-h}h'}{1-e^{-h}}=\frac{Zr}{e^h-1},\\
(\ln g)''(r)&=\frac{Z(e^h-1)-(Zr)^2 e^h}{(e^h-1)^2}\\
&=Z\frac{e^h(1-2h)-1}{(e^h-1)^2}.
\end{aligned}
$$
记 $\psi(h)=e^h(1-2h)-1$，则 $\psi(0)=0$ 且 $\psi'(h)=-e^h(1+2h)<0$，故 $(\ln g)''(r)<0$。又因 $\mathrm{d}r/\mathrm{d}b=-1$、$\mathrm d^2r/\mathrm db^2=0$，关于 $b$ 的二阶导数同样严格为负。若攻击发生后至少发送一次，叠加非正的高斯曲率即得：相邻零点之间的对数似然严格凹，减去与幅值无关的无攻击对数似然不改变该曲率。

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

**Abstract:**　A constant bias of unknown onset and magnitude can corrupt transmitted measurements after stochastic event triggering. The proposed fixed-interval method (FI) retains a bias-magnitude interval for each candidate onset. Between updates, it propagates the correction direction through the adjoint filter dynamics and uses the interval endpoints to compute an $\ell_1$-bounded correction. For a nonsingular state transition matrix and updates satisfying the continuous-magnitude criterion, every nonzero correction reduces the current conditional mean-square error with probability at least $1-\varepsilon$ jointly over a finite horizon for each fixed true parameter. In two-tank simulations, FI reduced the window mean-square error by 1.32% and 1.51% under positive and negative biases of 0.35 cm, respectively. No false corrections occurred in attack-free runs, and no one-step or cumulative conditional risk increases were observed in biased runs. Waiting for a direction shared by the candidate models limited the average gain.

**Key words:**　stochastic event triggering; remote state estimation; constant bias; interval compensation; conditional mean-square error
