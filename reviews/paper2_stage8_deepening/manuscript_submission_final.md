# 随机事件触发远程状态估计中的恒定偏置补偿

**摘要：**　针对单传感器随机事件触发远程状态估计中事件触发检验后注入的起点和幅值未知的恒定偏置，提出基于幅值区间传播的输出端补偿方法（FI）。根据接收量测与可信事件信息构造相容参数集，建立估计偏差对偏置幅值的线性响应。预设更新时刻按投影约束收紧各候选起点的幅值区间，每个采样时刻按传播所得投影下界计算限幅补偿量。在相容参数集同时覆盖真参数的条件下，非零补偿严格降低当前加权条件均方估计误差（MSE）。两个算例各进行3000次仿真。与半空间传播基线（HS）相比，双容液位过程在正、负向大偏置下的平均有效补偿步数分别由9.34和8.58步增至31.91和33.15步，弱不稳定二维系统在早、晚期大偏置下分别由3.55和2.21步增至95.20和75.16步。两算例均无需离线正常样本标定阈值，合计1200次正常工况未出现误补偿，4000次大、中偏置攻击未出现单步或累计条件MSE恶化。双容算例的向量化双精度实现运行608步平均耗时27.67 ms（更新时刻1.14 ms）。

**关键词：**　随机事件触发；远程状态估计；偏置攻击；幅值区间；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

工业信息物理系统（CPS）将现场感知、网络通信、计算与控制紧密结合，广泛应用于流程工业监控、能源系统和无人平台。远程状态估计器汇集传感器量测，为状态监测、故障诊断及上层控制提供信息；但在无线网络化监测系统中，通信带宽、能耗与时延均受约束，周期上传全部量测并不经济。随机事件触发机制依据量测相对共享预测中心的偏差决定发送时机，可减少冗余通信，并在适当的概率模型下维持条件高斯估计结构[1]。吴寒等[2]进一步利用新息统计特性设计反馈量化编码，以协调估计精度与通信负载。

事件触发远程估计的安全性还取决于量测从传感端到接收端的传输过程。确定性阈值触发时，静默事件往往对应截断后验；Han 等[1]采用高斯型触发概率，使静默可等价为以共享预测中心为虚拟量测的高斯更新。相关框架已拓展至多传感器顺序随机触发[3]、带量化新息的非线性估计[4]以及依托后验信息的发送调度[5]。在采集与转发分离的工业无线链路中，传感器可先依据原始量测完成事件触发检验，并通过认证保护事件位、时序及共享预测中心；然而，触发后已发送的量测仍可能在上行转发环节遭受偏置注入。接收端因此需要联合利用可信静默事件与可能受污染的发送量测，在攻击起点和幅值未知时判断能否安全补偿当前估计。

针对网络化状态估计中的数据篡改威胁，已有研究首先分析攻击的隐蔽条件与检测方法。王彩云和李芳菲[6]在 KL 散度约束下研究最优线性欺诈攻击，陈佳玲和杨文[7]将物理水印与残差检验用于参数不确定电力系统。针对随机事件触发调度，Shang 等[8]、Guo 等[9]和 Song 等[10]分别分析隐蔽攻击及其对估计性能的影响；Deng 等[11]与 Xu 等[12]研究了非高斯调度器攻击和调度器指向型虚假数据注入。Zhang 等[13]进一步讨论随机隐蔽攻击下的短期优化与长期收敛，Shang 等[14]则利用单维加密增强主动辨识能力。

当偏置已进入滤波器并造成估计偏差累积时，仅检测异常不能消除既有误差。Friedland[15]通过两级递归滤波分离状态动态与恒定偏置响应；Li 等[16–19]围绕二值新息、量化观测、传输调度及马尔可夫篡改攻击研究辨识与补偿，Liu 等[20]则面向二值切换传感器提出一体化估计方法。分布式偏置抑制[21]、依托时空相关信息的完整性估计[22]、间歇认证[23]、受约束估计[24]、分布式集合成员融合[25]和残差交换[26]利用多节点观测、可信认证或集合约束提供安全估计。上述方法分别从检测、辨识和空间冗余出发，但单传感器稀疏触发条件下可直接利用的独立观测较少，攻击起点和幅值又未知，补偿决策仍需面对逐时刻风险约束。

有限历史观测信息可能同时与多个攻击起点和偏置幅值相容，而这些参数对应的当前估计偏差并不相同。若只按一个候选参数修正输出，其余仍与历史相容的参数可能导致过补偿。因而，接收端需要回答两个问题：现有记录能否支持同一个输出补偿；在两次参数集合更新之间，该修正依据什么信息逐时刻调整？

时间一致置信序列[27]可控制真参数在多个预设更新时刻被误排除的概率，并可将相容参数集转化为估计偏差的投影约束。然而，若每次发送都独立放宽恒定偏置幅值，跨发送时刻本不可能同时出现的反号组合也会进入最坏情形，投影下界可能因此过早失去正值。

本文提出一种基于恒定偏置幅值区间传播的输出端补偿方法。该方法在集合更新时刻将经检验的偏差投影约束反演为逐起点幅值区间，在每个采样时刻用伴随方向传播约束并计算可保证的投影下界，再据此确定满足限幅要求的输出补偿量。名义滤波器及触发机制保持原递推，补偿量仅作用于远程估计输出。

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
其中 $\boldsymbol{x}_t\in\mathbb R^n$、$y_t\in\mathbb R$、$\boldsymbol{u}_t\in\mathbb R^p$；$\boldsymbol A$、$\boldsymbol B$、$\boldsymbol C$ 为相应维数的已知实矩阵，$\boldsymbol{u}_t$ 为收发两端已知的控制输入。

**假设1**　初态 $\boldsymbol x_0\sim\mathcal N(\boldsymbol m_0,\boldsymbol P_0)$。过程噪声 $\boldsymbol w_t\sim\mathcal N(\boldsymbol 0,\boldsymbol Q)$ 与量测噪声 $v_t\sim\mathcal N(0,R)$ 为相互独立的零均值高斯白噪声序列，且均独立于初态及触发随机数。设 $\boldsymbol P_0\succ0$、$\boldsymbol Q\succeq0$、$R>0$，且系统 $(\boldsymbol A,\boldsymbol C)$ 可观。

名义估计器（NOM）从 $(\boldsymbol{m}_0^-,\boldsymbol{P}_0^-)=(\boldsymbol{m}_0,\boldsymbol{P}_0)$ 出发。记发送和静默的等效方差分别为 $R_1=R$ 和 $R_0=R+Z^{-1}$。令 $c_t$ 表示收发两端共享预测中心（定义见第1.2节），用 $\bar z_t$ 表示当前时刻更新所用的等效量测，有
$$
\begin{aligned}
\boldsymbol{m}_t^-&=\boldsymbol{A}\boldsymbol{m}_{t-1}^M+\boldsymbol{B}\boldsymbol{u}_{t-1}\quad(t\geqslant1),\\
\boldsymbol{P}_t^-&=\boldsymbol{A}\boldsymbol{P}_{t-1}^+\boldsymbol{A}^{\mathsf T}+\boldsymbol{Q}\quad(t\geqslant1),\\
\boldsymbol{K}_{\gamma_t,t}&=\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}(\boldsymbol{C}\boldsymbol{P}_t^-\boldsymbol{C}^{\mathsf T}+R_{\gamma_t})^{-1},\\
\bar z_t&=\begin{cases}z_t,&\gamma_t=1,\\c_t,&\gamma_t=0.\end{cases},\\
\boldsymbol{m}_t^M&=\boldsymbol{m}_t^-+\boldsymbol{K}_{\gamma_t,t}(\bar z_t-\boldsymbol{C}\boldsymbol{m}_t^-),\\
\boldsymbol{P}_t^+&=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{P}_t^-.
\end{aligned}
$$
发送时使用接收量测 $z_t$，静默时使用共享预测中心 $c_t$ 及其等效方差 $R_0$。

### 1.2　触发后恒定偏置攻击与输出端补偿

传感端在触发前取得共享预测中心
$$c_t=\boldsymbol{C}\boldsymbol{m}_t^-+r_t,$$
其中 $r_t$ 为当前时刻已知的参考偏移，由预设参考值或已知微扰信号产生，并在事件触发检验前为收发两端同步获知。本文在给定该偏移实现值的条件下进行分析。给定量测和中心，发送概率为
$$
g(y_t-c_t)=1-\exp[-Z(y_t-c_t)^2/2],\quad Z>0. \tag{2}
$$
触发随机数独立于状态、过程噪声和量测噪声。

**假设2**　发送事件 $\gamma_t$ 在偏置注入前，由未受攻击的当前量测按式（2）产生。事件位、触发中心、时钟及数据包时序可由通信接口核验，且上行数据帧可靠到达。$\gamma_t=0$ 表示传感端报告的可信静默事件。攻击从未知时刻 $k$ 开始，仅在 $\gamma_t=1$ 时向上行量测注入同一未知恒定偏置 $b\in[l,u]$，其中 $l\leqslant0\leqslant u$。

本文采用双侧对称先验 $[-b_{\max},b_{\max}]$ 或单侧先验 $[0,b_{\max}]$。

接收端每个采样时刻输出 $\boldsymbol m_t^R=\boldsymbol m_t^M-\boldsymbol a_t$。其中 $\boldsymbol a_t$ 补偿当前状态估计；名义滤波器及下一时刻共享预测中心仍按原递推式计算。补偿器读取历史观测信息
$$\mathcal H_t=\{(c_s,\gamma_s,\gamma_sz_s):0\leqslant s\leqslant t\},$$
其中静默时第三项约定为零。补偿量不反馈至触发中心、名义滤波器或控制器，故各方法处理同一观测历史。该结构用于状态监测、故障诊断或监督估计。若输出进入闭环控制，需将补偿引起的控制输入和后续触发变化纳入模型。

给定真参数 $\theta=(k,b)$，记 $\boldsymbol{\mu}_t^{\theta,-}$ 为先验条件状态均值，$\boldsymbol{\mu}_t^{\theta,+}$ 为后验条件状态均值，令 $\boldsymbol{\delta}_t^+=\boldsymbol{m}_t^M-\boldsymbol{\mu}_t^{\theta,+}$。由第2.1节引理1的条件高斯更新性质可知，两种输出所对应估计误差的条件协方差同为 $\boldsymbol{P}_t^+$，且 $\mathrm{E}[\boldsymbol{\mu}_t^{\theta,+}-\boldsymbol{x}_t\mid\mathcal H_t,\theta]=0$；对给定的真实参数 $\theta$，$\boldsymbol{\delta}_t^+-\boldsymbol{a}_t$ 是历史观测信息 $\mathcal H_t$ 的函数。记 $\mathcal R_t(\boldsymbol{m})=\mathrm{E}[\|\boldsymbol{m}-\boldsymbol{x}_t\|_{\boldsymbol{W}}^2\mid\mathcal H_t,\theta]$。展开平方项，交叉项的条件期望为零，故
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
本文所称安全补偿是指：在相容参数集同时覆盖真参数的条件下，非零输出补偿使当前加权条件均方估计误差严格下降；未能认证正改善下界时取零补偿并保持名义估计风险。固定补偿方向后，式（3）只依赖估计偏差沿该方向的加权投影。本文的设计目标是仅依据历史观测信息 $\mathcal H_t$ 生成满足 $\|\boldsymbol{a}_t\|_1\leqslant a_{\max}$ 的非侵入式补偿量。在相容参数集同时覆盖真参数的条件下，要求每个非零补偿满足 $\Delta_t(\boldsymbol{a}_t\mid\theta)>0$，并通过保留跨发送时刻的偏置约束延长达到有效改善阈值的时域。


![](submission_evidence/final_figures/architecture.png){width="6.3in"}

**图1　随机事件触发估计与输出端补偿结构**
**Fig. 1　Stochastic event-triggered estimation and output compensation**
注：$\gamma_t=0$ 为传感端报告的静默事件；偏置仅在触发发送后注入；补偿估计用于远程状态监测。


## 2　偏置响应解耦与相容参数集构造

### 2.1　事件条件分布与线性偏置响应

本节先建立观测信息的条件概率模型，再给出偏置在滤波误差中的线性响应。

在给定历史观测信息 $\mathcal H_{t-1}$ 和参考偏移 $r_t$ 时，固定真参数 $\theta=(k,b)$。记
$$
\begin{aligned}
\xi_t^\theta&=\boldsymbol C(\boldsymbol\mu_t^{\theta,-}-\boldsymbol m_t^-),\qquad
\beta_{k,t}=b\mathbf 1_{\{t\geqslant k\}},\\
S_t&=\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R,\qquad
\nu_t=z_t-\boldsymbol C\boldsymbol m_t^-.
\end{aligned}
$$
其中，$\boldsymbol\mu_t^{\theta,-}$ 为先验条件状态均值，$\xi_t^\theta$ 为先验量测预测偏移，$\beta_{k,t}$ 为当前偏置，$S_t$ 为新息方差，$\nu_t$ 为仅在发送时定义的名义新息；$\phi_{S_t}$ 表示方差为 $S_t$ 的零均值高斯密度。定义滤波误差转移矩阵 $\boldsymbol F_t=(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)\boldsymbol A$，并令单位偏置响应递推式为
$$
\boldsymbol H_{k,-1}=\boldsymbol 0,\qquad
\boldsymbol H_{k,t}=\boldsymbol F_t\boldsymbol H_{k,t-1}
 +\gamma_t\boldsymbol K_{1,t}\mathbf 1_{\{t\geqslant k\}}.
$$

**引理1（事件条件分布与偏置响应解耦）**　在假设1–2下，发送量测与静默事件的混合条件分布满足式（4），且名义估计偏差满足式（5）–（6）：
$$
\begin{aligned}
p_{\theta,t}(1,\nu_t)
 &=\phi_{S_t}(\nu_t-\beta_{k,t}-\xi_t^\theta)\\
 &\quad{}\times g(\nu_t-\beta_{k,t}-r_t),\\
p_{\theta,t}(0)
 &=(1+ZS_t)^{-1/2}\\
 &\quad{}\times\exp\!\left[-\frac{(\xi_t^\theta-r_t)^2}{2(S_t+Z^{-1})}\right].
\end{aligned}\tag{4}
$$
$$
\boldsymbol\delta_t^+=\boldsymbol F_t\boldsymbol\delta_{t-1}^+
+\gamma_t\boldsymbol K_{1,t}b\mathbf 1_{\{t\geqslant k\}}.\tag{5}
$$
$$
\boldsymbol\delta_t^+=b\boldsymbol H_{k,t}.\tag{6}
$$

**证明**　发送分支给定量测后，触发因子在贝叶斯后验中消去，条件状态更新仍为方差 $R$ 的高斯量测更新。静默分支令 $e_t=y_t-\boldsymbol C\boldsymbol m_t^-\sim\mathcal N(\xi_t^\theta,S_t)$，则静默概率为$\mathrm E[\exp(-Z(e_t-r_t)^2/2)]$。对该高斯积分可得式（4）第二行，其中参考偏移$r_t$通过$(\xi_t^\theta-r_t)^2$进入概率表达式；该分支等价于以共享预测中心$c_t$为虚拟量测、噪声方差为$R+Z^{-1}$的高斯更新[1]。发送与静默更新使用相同控制输入，作差后控制项抵消，得到式（5）；结合单位偏置响应递推式及零初值，逐时刻归纳得到式（6）。证毕。

式（4）把发送量测与静默事件统一为观测信息的条件分布，可用于筛选候选攻击参数；式（5）–（6）则把未知幅值分离为单位响应的比例因子，为后续方向约束传播提供线性关系。

### 2.2　联合似然相容参数集与分段严格凹性

第2.1节刻画了已知攻击参数下的条件分布与偏差响应。本节进一步从实际历史观测信息构造相容参数集，并说明其中哪些偏差投影可以认证。

令 $O_t$ 表示第 $t$ 时刻的观测信息，即静默分支的事件位，或发送分支的事件位与接收量测。由式（4），给定攻击参数 $\theta=(k,b)$ 的条件密度为 $p_{\theta,t}(O_t\mid\mathcal H_{t-1},r_t)$。历史观测序列的联合密度为
$$
p_\theta^{(t)}(O_{0:t})=\prod_{s=0}^t p_{\theta,s}(O_s\mid\mathcal H_{s-1},r_s).
$$
取对每个历史满足条件归一化的因果参考预测密度 $q_t(O_t\mid\mathcal H_{t-1},r_t)$，其中静默概率与发送条件密度积分之和为1。记 $q^{(t)}=\prod_{s=0}^t q_s$，并定义
$$
\mathcal C_t(\varepsilon)=\left\{\theta\in\Theta:
p_\theta^{(t)}\geqslant\varepsilon q^{(t)}\right\}.\tag{7}
$$
以名义无攻击模型联合密度 $p_0^{(t)}>0$ 为基准，记 $\ell_t(\theta)=\ln(p_\theta^{(t)}/p_0^{(t)})$。

**引理2（相容参数集的同时覆盖性）**　在假设1–2下，设 $q_t$ 为逐时刻条件归一化的因果参考预测密度，$\mathcal C_t(\varepsilon)$ 由式（7）定义。对固定真参数 $\theta$ 及任意有限预设更新时刻集合 $\mathcal T_q$，有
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

引理2给出预设更新时刻集合上的同时覆盖性，因果参考预测密度 $q_t$ 的递推构造见本节末尾注1。

相容集边界含有触发概率引入的非凸对数项，不能直接用于滤波误差动态递推。实现中先在候选起点和幅值网格上选择对数似然比最大的参数 $(\hat k,\hat b)$，并以偏差响应 $\hat{\boldsymbol\delta}_\tau=\hat b\boldsymbol H_{\hat k,\tau}$ 构造候选方向；若该向量非零，则按无穷范数归一化得到 $\boldsymbol d_\tau$。该候选方向仅用于确定投影方向，其安全性由后续连续幅值区间检验认证。对非零方向依次检验 $\zeta_\tau\in\{0.025,0.05,0.10\}\|\boldsymbol d_\tau\|_1$，取通过检验的最大阈值。记 $s_{k,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol H_{k,\tau}$，定义低投影参数集
$$
\mathcal B_\tau(\boldsymbol d_\tau,\zeta_\tau)=
\{\theta=(k,b)\in\Theta:bs_{k,\tau}<\zeta_\tau\}.
$$
无攻击假设与未来起点 $k>\tau$ 的单位响应均为零，故均属于 $\mathcal B_\tau$。记式（7）对应的相容性检验阈值为 $T_\tau=\ln(q^{(\tau)}/p_0^{(\tau)})+\ln\varepsilon$。方向检验须验证每个低投影幅值区间上的对数似然比上确界严格低于 $T_\tau$。

**性质1（对数似然的分段严格凹性）**　固定候选起点 $k$ 后，若从该起点至当前时刻至少发生一次发送，则累计对数似然在触发似然奇异点切分所得的每个开子区间上严格凹。若起点之后没有发送，则似然与偏置幅值 $b$ 无关，且单位响应为零。

**证明**　固定起点后，候选滤波均值与量测偏移关于 $b$ 呈仿射关系，故发送、静默分支的高斯对数似然项均为凹二次函数。每个受攻击发送时刻还包含触发项
$$
\ln\left[1-\exp\left(-\frac Z2(\nu_s-r_s-b)^2\right)\right],
$$
其在 $b=\nu_s-r_s$ 处趋于 $-\infty$。令 $\chi_s=Z(\nu_s-r_s-b)^2/2>0$，则 $\chi_s''=Z$、$(\chi_s')^2=2Z\chi_s$，触发项关于 $b$ 的二阶导数为
$$
Z\,\frac{e^{\chi_s}(1-2\chi_s)-1}{(e^{\chi_s}-1)^2}.
$$
令 $\psi(\chi)=e^\chi(1-2\chi)-1$，有 $\psi(0)=0$ 及 $\psi'(\chi)=-e^\chi(1+2\chi)<0$（$\chi>0$），故 $\psi(\chi_s)<0$，触发项严格凹。若起点后没有发送，则无偏置注入滤波状态，$\boldsymbol H_{k,s}=\boldsymbol 0$ 且 $\xi_s^\theta=0$，发送与静默似然均与 $b$ 无关。证毕。

各开子区间上的上确界可由端点单侧极限与可能存在的唯一内点驻点计算。连续幅值检验通过时，上述区间检验满足如下逻辑蕴含关系：
$$
\begin{aligned}
(k,b)\in\mathcal C_\tau(\varepsilon)&\Longrightarrow \ell_\tau(k,b)\geqslant T_\tau,\\
bs_{k,\tau}<\zeta_\tau&\Longrightarrow \ell_\tau(k,b)<T_\tau,\\
(k,b)\in\mathcal C_\tau(\varepsilon)&\Longrightarrow bs_{k,\tau}\geqslant\zeta_\tau.
\end{aligned}
$$
接受该方向还要求相容参数集非空。在引理2的同时覆盖条件下，真参数属于该集合，故
$$
\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\delta_\tau^+\geqslant\zeta_\tau.
$$
多档阈值检验只是对同一相容参数集的确定性检验，在引理2的同时覆盖条件下不额外消耗显著性水平 $\varepsilon$。若连续区间上界检验未能排除全部低投影参数，则本次未能认证新方向，不更新方向约束与幅值区间，已有约束仍继续传播。

**注1（参考预测密度的递推构造）**　类似于多模型滤波的混合预测思想，将若干固定偏置参考模型按递减权重因果混合，可逐步递推构造条件归一化的参考预测密度。本文采用起点 $k=0$ 的固定幅值条件模型作为基础参考模型。令 $\omega_t=1/[(t+1)(t+2)]$、$\alpha_t=1/(t+2)$，对参考幅值 $\{b_j\}_{j=1}^{N_b}$ 定义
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
令 $q_t=p_{0,t}E_t/E_{t-1}$，其中 $E_{-1}=1$、$\alpha_{-1}=1$。各参考条件密度均满足条件归一化，且 $\alpha_{t-1}-\alpha_t=\omega_t$，故每步参考预测密度满足条件归一化。

## 3　幅值区间传播与单步安全补偿律

### 3.1　伴随方向与幅值区间传播

相容参数集仅在稀疏预设时刻 $\mathcal T_q$ 更新；为在两次更新之间维持逐时刻在线补偿，需将认证所得方向约束沿滤波误差动态传播。取更新时刻 $\tau\in\mathcal T_q$ 及方向约束 $\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\delta_\tau^+\geqslant\zeta_\tau>0$。对 $j>i$ 定义滤波误差转移矩阵乘积 $\boldsymbol\Phi_{j,i}=\boldsymbol F_j\cdots\boldsymbol F_{i+1}$，并令 $\boldsymbol\Phi_{i,i}=\boldsymbol I$。当相应 $\boldsymbol F_j$ 非奇异时，对 $j\geqslant i\geqslant\tau$ 定义伴随传播方向
$$
\boldsymbol d_j=\boldsymbol W^{-1}\boldsymbol\Phi_{j,\tau}^{-\mathsf T}\boldsymbol W\boldsymbol d_\tau,
$$
于是 $\boldsymbol d_j^{\mathsf T}\boldsymbol W\boldsymbol\Phi_{j,i}=\boldsymbol d_i^{\mathsf T}\boldsymbol W$，使偏差投影可沿时间递推。

**注2（伴随传播的可逆条件）**　由矩阵行列式引理，
$$
\det(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)
=\frac{R_{\gamma_t}}{\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R_{\gamma_t}}>0.
$$
故滤波误差转移矩阵 $\boldsymbol F_t$ 可逆当且仅当 $\boldsymbol A$ 可逆。第4节两个算例均满足这一条件。单位响应按第2.1节正向递推，矩阵求逆仅用于伴随方向传播。

固定幅值区间法（FI）保留每个候选起点对应的共同偏置幅值。对候选起点 $k\leqslant\tau$，令 $s_{k,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol H_{k,\tau}$。首次检验前取先验区间 $I_{k,\tau^-}=[l,u]$，后续更新时刻沿用上一轮收紧后的区间。由 $bs_{k,\tau}\geqslant\zeta_\tau$ 得
$$
I_{k,\tau}=\{b\in I_{k,\tau^-}:bs_{k,\tau}\geqslant\zeta_\tau\}.\tag{9}
$$
将非空结果记为 $I_{k,\tau}=[L_{k,\tau},U_{k,\tau}]$，并仅保留对应候选起点，构成 $\mathcal K_\tau$。对 $k\in\mathcal K_\tau$，令 $q_{k,t}=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol H_{k,t}$。因 $bq_{k,t}$ 关于 $b$ 线性，区间内最小值在端点取得，故
$$
\underline\zeta_t(\boldsymbol d_t)=
\min_{k\in\mathcal K_\tau}\min\{L_{k,\tau}q_{k,t},U_{k,\tau}q_{k,t}\}.\tag{10}
$$
以单个候选起点为例，若已有约束 $0.5b\geqslant0.25$，则式（9）将先验 $[-1,1]$ 收紧为 $[0.5,1]$。后续某时刻的单位响应投影若为 $1.5$，式（10）直接沿用区间下端，得到偏差投影下界 $0.5\times1.5=0.75$。

对 $k\leqslant\tau<t$，令 $h_t=\gamma_t\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol K_{1,t}$。沿未经缩放的伴随方向，由单位偏置响应递推式可得
$$
\begin{aligned}
q_{k,t}&=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol F_t\boldsymbol H_{k,t-1}+h_t\\
&=\boldsymbol d_{t-1}^{\mathsf T}\boldsymbol W\boldsymbol H_{k,t-1}+h_t=q_{k,t-1}+h_t.
\end{aligned}
$$
静默时，旧响应的加权投影保持不变。发送时，当前时刻滤波增益决定新增投影。即使投影保持不变，方向的加权平方范数仍可能变化，补偿量因此需要逐时刻重算。方向乘以正标量时，其投影约束与下界同步缩放。多轮更新中，新认证方向可与既有有效方向并行传播，逐时刻择优取用。

### 3.2　幅值区间传播的投影下界

沿用式（10）的投影下界。记区间 $(\tau,t]$ 内单位偏置响应产生的累计投影增量为
$$
G_{\tau,t}=\sum_{i=\tau+1}^t h_i,\qquad
h_i=\gamma_i\boldsymbol d_i^{\mathsf T}\boldsymbol W\boldsymbol K_{1,i}.\tag{11}
$$
定义各保留起点下界的最小保留比例为
$$
\rho_{\tau,t}=\min_{k\in\mathcal K_\tau}\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right).\tag{12}
$$

**定理1**　设 $\mathcal K_\tau$ 非空，且各保留区间内的幅值满足 $bs_{k,\tau}\geqslant\zeta_\tau>0$。若 $\rho_{\tau,t}>0$，则FI的偏差投影下界满足
$$
\underline\zeta_t(\boldsymbol d_t)\geqslant\zeta_\tau\rho_{\tau,t}>0.
$$

**证明**　对固定候选起点 $k$，单位响应递推展开为
$$
\boldsymbol H_{k,t}=\boldsymbol\Phi_{t,\tau}\boldsymbol H_{k,\tau}
+\sum_{i=\tau+1}^t\gamma_i\boldsymbol\Phi_{t,i}\boldsymbol K_{1,i}.
$$
左乘伴随方向并乘以该起点共用的幅值 $b$，得
$$
\begin{aligned}
\boldsymbol d_t^{\mathsf T}\boldsymbol W(b\boldsymbol H_{k,t})
&=b(s_{k,\tau}+G_{\tau,t})\\
&=(bs_{k,\tau})\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right).
\end{aligned}
$$
由幅值区间约束及 $\rho_{\tau,t}>0$，对全部保留起点取最小值即得结论。证毕。

**推论1（同向发送）**　若 $G_{\tau,t}$ 与所有 $s_{k,\tau}$ 同号，则 $\rho_{\tau,t}\geqslant1$，投影下界不低于 $\zeta_\tau$。若对所有 $k\in\mathcal K_\tau$ 均有 $G_{\tau,t}/s_{k,\tau}>0$，则时刻 $t$ 的投影下界严格大于 $\zeta_\tau$。

**证明**　此时各保留起点的比例因子不小于1，且在后一条件下均严格大于1。证毕。

该结论适用于一次方向认证后仍被保留的幅值区间；后续更新可收紧区间并增添新方向。

### 3.3　单步安全补偿律与算法实现

第3.2节得到的投影下界可逐时刻传播。本节据此确定补偿步长，给出单步安全补偿律。

记 $D_t=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol d_t$。

**定理2**　若方向 $\boldsymbol d_t$ 对所有相容参数均满足 $\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol\delta_t^+\geqslant\underline\zeta_t(\boldsymbol d_t)>0$，取 $\boldsymbol a_t=\lambda\boldsymbol d_t$，其中
$$
\lambda=\min\left\{
\frac{\underline\zeta_t(\boldsymbol d_t)}{D_t},
\frac{a_{\max}}{\|\boldsymbol d_t\|_1}
\right\},\qquad a_{\max}>0.\tag{13}
$$
则 $\|\boldsymbol a_t\|_1\leqslant a_{\max}$，且在相容参数集同时覆盖真参数的条件下
$$
\Delta_t(\boldsymbol a_t\mid\theta)\geqslant
\boldsymbol a_t^{\mathsf T}\boldsymbol W\boldsymbol a_t>0,
$$
即当前时刻条件均方误差严格下降。

**证明**　式（13）给出 $\lambda\|\boldsymbol d_t\|_1\leqslant a_{\max}$ 和 $0<\lambda D_t\leqslant\underline\zeta_t(\boldsymbol d_t)$。由式（3）和方向约束，
$$
\begin{aligned}
\Delta_t(\boldsymbol a_t\mid\theta)
&\geqslant\lambda\bigl(2\underline\zeta_t(\boldsymbol d_t)-\lambda D_t\bigr)\\
&\geqslant\lambda^2D_t=\boldsymbol a_t^{\mathsf T}\boldsymbol W\boldsymbol a_t>0.
\end{aligned}
$$
证毕。

对给定步长，记二次改善下界为 $\underline\Delta_t(\lambda)=2\lambda\underline\zeta_t(\boldsymbol d_t)-\lambda^2D_t$。

**推论2（静默期下界演化）**　若 $(\tau,t]$ 内无发送、沿用未经缩放的伴随方向且输出限幅未激活，则
$$
\underline\zeta_t(\boldsymbol d_t)\geqslant\zeta_\tau,\qquad
\underline\Delta_t(\lambda_t)=\frac{\underline\zeta_t(\boldsymbol d_t)^2}{D_t}
\geqslant\frac{\zeta_\tau^2}{D_t},
$$
其中 $\lambda_t=\underline\zeta_t(\boldsymbol d_t)/D_t$。

**证明**　静默时 $h_i=0$，故 $G_{\tau,t}=0$、$\rho_{\tau,t}=1$，伴随投影保持不变，式（10）给出的下界不小于 $\zeta_\tau$。结合定理2在未触及输出限幅时的步长表达式即得结论。证毕。

静默期间，若未限幅且滤波误差动态使 $D_t$ 增大，则上述方向约束所给的改善下界随 $1/D_t$ 下降。若输出限幅激活，则按实际步长计算二次下界。

算法1给出逐时刻计算次序。集合仅在预设更新时刻重新检验，其余滤波量和方向约束逐步递推。

在同一方向认证与输出限幅框架下，若在状态空间对每次发送独立取先验区间内的最不利幅值，可得半空间传播备选下界 $\underline{\zeta}_t^{\mathrm{HS}}=\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}$。为兼顾数值稳健性并与第4.1节半空间传播基线采用同一实现口径，算法1步骤5复核区间候选补偿量与半空间备选补偿量的条件MSE改善下界并择优输出。

**算法1　恒定偏置的幅值区间补偿**
**Algorithm 1　Bias compensation via interval propagation**

**输入**　可信观测信息、偏置先验区间、显著性水平 $\varepsilon\in(0,1)$ 及输出幅值上限 $a_{\max}$。

1. 对 $t=0,1,\ldots$，更新名义估计和协方差，并按第2.1节单位响应递推式更新各起点响应。
2. 按第3.1节伴随关系传播已有方向；若按正标量缩放方向，则同步缩放相应投影约束。
3. 仅在 $t\in\mathcal T_q$ 时按第2.2节检验新方向。检验通过后收紧幅值区间并保留新方向。本次未获得新方向时，已有约束仍参与当前时刻的补偿计算。
4. 按式（10）计算各方向投影下界，对正下界的方向按式（13）生成限幅补偿并计算其二次改善下界；选择已验证下界最大的FI候选补偿量，否则取 $\boldsymbol a_t=\boldsymbol 0$。
5. 在区间候选补偿量与半空间备选补偿量中，取已验证条件MSE改善下界较大者对应的补偿量。若各候选均未获得正改善下界，取 $\boldsymbol a_t=\boldsymbol 0$，输出名义估计。

**输出**　补偿估计 $\boldsymbol m_t^R=\boldsymbol m_t^M-\boldsymbol a_t$。

**在线计算复杂度**　令 $\mathcal K_t$ 为当前活跃起点集合。非集合更新时刻的单位响应、方向传播和端点比较，在稠密矩阵实现下每步计算量为 $O(|\mathcal K_t|n^2+n^3)$。固定一个起点时，$N_{\mathrm{tx}}$ 次发送至多将先验区间划分为 $N_{\mathrm{tx}}+1$ 个开区间；总体更新耗时还取决于候选起点数、检验方向数及各段上界求解。若采用有限滑动检测窗口控制活跃起点数，需将滑出窗口的历史起点影响折算入边界余量，相关扩展留待后续研究。

## 4　仿真实验与分析

### 4.1　算例1　双容液位过程

双容液位偏差模型的状态矩阵和输入矩阵为
$$
\begin{aligned}
\boldsymbol A&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\\
\boldsymbol B&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
\end{aligned}
$$
其余参数为 $\boldsymbol C=[1,0]$、$\boldsymbol Q=0.0025\boldsymbol I$、$R=0.02$、$Z=2$、$\boldsymbol P_0=0.25\boldsymbol I$、$\boldsymbol W=\boldsymbol I$。两组控制输入 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 每60步切换，状态为上下水箱液位相对工作点的偏差，单位为cm。

共进行3000次独立蒙特卡洛仿真，每次608步。其中正常工况600次；正向和负向大偏置（幅值$\pm0.350$ cm）各500次；正向和负向中偏置（幅值$\pm0.250$ cm）各500次；正向和负向微弱偏置（幅值$\pm0.032$ cm）各200次。攻击从第50时刻开始，评估窗口为第50至561步；相容参数集在第127、255、383和511时刻更新，显著性水平为$\varepsilon=0.001$。双侧偏置先验为$[-0.35,0.35]$ cm，参考幅值为$\{\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}\}$。补偿幅值上限为$a_{\max}=1$ cm，有效补偿阈值为$\eta=6.25\times10^{-4}$ cm$^2$，已知参考微扰满足$|r_t|<0.012$ cm。

对照方法包括名义估计器NOM、点补偿PC-0、PC-95、PC-99.5、半空间传播基线（HS）和所提区间传播方法（FI）。点补偿依据候选网格上对数似然比最大的参数生成输出补偿，并由方向保形的$\ell_1$限幅算子$\mathrm{sat}_{a_{\max}}(\cdot)$约束幅值。PC-95和PC-99.5的阈值由2000次独立正常工况仿真标定，分别为4.396 和 6.742。HS与FI使用相同的事件与量测序列、方向检验及输出限幅规则。HS按第3.3节的半空间传播下界生成补偿量，FI按算法1复核区间候选补偿量与半空间备选补偿量。有效补偿步数定义为$N_{\mathrm{eff}}=\sum_{t\in\mathcal W}\mathbf{1}_{\{\underline{\Delta}_t\geqslant\eta\}}$，允许有效时刻不连续。表1报告至少一次单步条件MSE恶化的轨迹数，并在表注中补充累计条件MSE恶化轨迹数。累计实际改善量按真实状态误差计算：
$$
J = \sum_{t\in\mathcal W} \left(\|\boldsymbol x_t-\boldsymbol m_t^M\|_{\boldsymbol W}^2-\|\boldsymbol x_t-\boldsymbol m_t^R\|_{\boldsymbol W}^2\right),
$$
其中$\mathcal W$为评估窗口。该统计量反映有限样本轨迹上的实际误差差值，与条件MSE保证分别报告。

图2展示一条正向大偏置轨迹，(a)给出基于仿真真实状态计算的残余条件偏差范数，(b)给出接收端在线计算的单步条件MSE改善下界。第511时刻完成集合更新后，两种方法均获得新的方向约束；第515时刻首次收到后续发送量测时，半空间传播基线（HS）不再得到正的改善保证，而所提区间传播方法（FI）仍保留正下界，并在该轨迹上连续44步达到有效阈值。负向大偏置代表轨迹中，HS自第386时刻起不再有正下界，FI连续15步有效。

![](submission_evidence/final_figures/two_tank_dynamics.png){width="6.3in"}

**图2　代表轨迹的真实残余偏差与在线单步条件MSE改善下界**\
**Fig. 2　True residual bias and online single-step conditional MSE-improvement bound**
注：图示为一条典型正向大偏置轨迹。图2(b)的$0.625$对应有效阈值$\eta=6.25\times10^{-4}$ cm$^2$。浅蓝区域为FI连续有效的第515至558时刻。

图3给出500条正向大偏置轨迹的平均累计条件MSE改善下界。对第$j$条轨迹，该量为$\sum_{s=50}^t\underline{\Delta}_{j,s}$，再对500条轨迹取平均；横轴仅显示第240至561时刻。竖线标记集合更新时刻。该下界不同于表1按真实状态误差计算的累计实际改善量$J$。FI的平均累计改善下界随后续更新与发送总体增加，并高于半空间传播基线（HS）。

![](submission_evidence/final_figures/mean_cumulative_gain.png){width="6.3in"}

**图3　500次正向大偏置仿真的平均累计条件MSE改善下界**\
**Fig. 3　Mean cumulative conditional MSE-improvement lower bounds over 500 positive large-bias runs**

**表1　双容液位过程估计性能改善与单步条件MSE恶化比较**\
**Table 1　MSE improvement and single-step conditional MSE degradation in the two-tank process**

| 方法 | 离线正常标定 | 正常误补偿（600次） | 至少一次单步条件MSE恶化（2000次攻击） | 大偏置平均有效步数（正/负） | 累计实际改善 $J$（正/负）/ cm$^2$ |
|---|---:|---:|---:|---:|---:|
| PC-0 | 否 | 600/600 | 341/2000 | 不适用 | 8.162 / 8.658 |
| PC-95 | 是（2000次） | 26/600 | 148/2000 | 不适用 | 7.870 / 8.259 |
| PC-99.5 | 是（2000次） | 2/600 | 100/2000 | 不适用 | 7.551 / 7.931 |
| HS | 否 | 0/600 | 0/2000 | 9.34 / 8.58 | 0.141 / 0.146 |
| **FI（本文方法）** | 否 | 0/600 | 0/2000 | 31.91 / 33.15 | 0.443 / 0.474 |

注：正常误补偿指评估窗口内至少出现一次非零补偿；单步条件MSE恶化指该轨迹窗口内至少有一个时刻的条件MSE改善量为负。累计条件MSE恶化轨迹数（PC-0、PC-95、PC-99.5、HS、FI）分别为142、101、74、0和0。FI相对HS的配对实际累计改善差及双侧配对 $t$ 置信区间，正、负大偏置分别为0.303 [0.269, 0.336] cm$^2$和0.328 [0.295, 0.361] cm$^2$。

点补偿提高了平均实际误差降幅，但部分轨迹出现单步条件MSE恶化。以正向大偏置为例，PC-0、HS和FI的平均累计实际改善分别为8.162、0.141和0.443 cm$^2$；表1按定理2对应口径报告窗口内至少出现一次单步条件MSE恶化的轨迹数，其中FI为0/2000。全部3000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）。正、负向大偏置下FI平均有效步数为31.91和33.15；中偏置下正向组HS与FI均值为2.36和5.63，负向组为2.89和6.47。400次微弱偏置仿真均未触发补偿。

采用NumPy向量化双精度运算和SciPy brentq的Python实现，在200条分层代表轨迹上单进程单线程运行，608步平均耗时27.67 ms，更新时刻平均1.14 ms。该实现与3000次仿真的有效步数及非零补偿步数一致，累计实际改善量的绝对误差不超过$10^{-9}$。

### 4.2　算例2　弱不稳定二维系统

算例1已展示点补偿的平均实际误差改善与条件安全之间的权衡。算例2考察采用单侧偏置先验时，幅值区间传播对有效补偿持续时间的贡献。

系统为无量纲自治模型，状态矩阵为
$$
\boldsymbol A=\begin{bmatrix}1.02&0.10\\0&0.97\end{bmatrix},
$$
谱半径为$\rho(\boldsymbol A)=1.02$。其余参数为$\boldsymbol C=[1,0]$、$\boldsymbol Q=0.05\boldsymbol I$、$R=0.20$、$Z=2$、$\boldsymbol P_0=0.8\boldsymbol I$。采用单侧偏置先验$[0,0.25]$和参考幅值网格$\{0.05,0.10,0.25\}$。共进行3000次独立仿真，每次608步：早期大偏置（$k=50$、幅值0.25）1000次，晚期大偏置（$k=96$、幅值0.25）1000次；微弱偏置（幅值0.10）在$k=50$和$k=96$各200次；正常工况600次。攻击组评估窗口为$[k,k+511]$，正常组为$[50,561]$；集合更新时刻、$\varepsilon$、$a_{\max}$和$\eta$沿用算例1，参考偏移满足$r_0=0$、$|r_t|<0.012$。

有效补偿轨迹指评估窗口内至少一个时刻达到有效阈值的轨迹。末期有效补偿轨迹比例指窗口最后时刻仍达到有效阈值的轨迹比例。

**表2　弱不稳定二维系统下FI与HS的蒙特卡洛配对比较**\
**Table 2　Paired Monte Carlo comparison of FI and HS in the weakly unstable system**

| 工况 | 仿真次数 | 有效补偿轨迹数（HS/FI） | 平均有效步数（HS/FI） | FI−HS配对实际改善差 [95%区间] | 末期有效补偿轨迹数（HS/FI） |
|---|---:|---:|---:|---:|---:|
| 早期大偏置（$k=50$） | 1000 | 825/825 | 3.55 / **95.20** | 1.302 [1.216, 1.389] | 0/**536** |
| 晚期大偏置（$k=96$） | 1000 | 720/720 | 2.21 / **75.16** | 1.028 [0.952, 1.104] | 0/**405** |

注：状态与累计误差均为无量纲量。以同一轨迹上两法的累计实际改善差为样本，计算其均值的双侧95%配对 $t$ 置信区间。大偏置组中HS、FI的累计条件MSE恶化均为0/2000。400次微弱偏置和600次正常工况仿真中，两法均未触发补偿。

在单侧先验下，同向发送满足$h_i>0$时，半空间传播基线（HS）在该发送时刻的最坏投影增量为零，不能抵消静默期间方向范数增大造成的下界衰减。区间传播方法（FI）保留式（9）收紧的幅值区间；若$L_{k,\tau}>0$，同向发送可增加至少$L_{k,\tau}h_i$的投影。早期大偏置组中，HS与FI分别有825/1000和825/1000次仿真至少一次达到有效阈值，平均有效步数由3.55增至95.20；晚期组相应为720/1000与720/1000次仿真，平均步数由2.21增至75.16。两种方法的有效补偿轨迹数相同，但该统计量不反映具体哪些轨迹达到有效阈值；表2的差异主要体现在有效补偿持续时间。全部3000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）；弱不稳定算例中HS和FI均未出现单步或累计条件MSE恶化，400次微弱偏置仿真均未触发补偿。两算例的状态矩阵、噪声参数及偏置先验同时不同，跨算例倍率不单独归因于系统不稳定性。

## 5　结束语

本文针对单传感器随机事件触发远程状态估计中事件触发检验后注入上行量测的恒定偏置，提出一种输出端补偿方法。该方法在预设时刻以观测信息检验候选偏置参数并收紧逐起点幅值区间，在每个采样时刻利用传播后的估计偏差投影下界计算输出补偿量。名义滤波器及下一时刻共享预测中心仍按原递推式计算。

两个系统各进行3000次仿真。双容过程在正、负向大偏置下的平均有效补偿步数分别由HS的9.34和8.58步增至31.91和33.15步，为HS的3.42和3.86倍。弱不稳定系统在早、晚期大偏置下分别由3.55和2.21步增至95.20和75.16步，为HS的26.79和33.96倍。1200次正常仿真未发生误补偿，4000次大、中偏置攻击均未出现单步或累计条件MSE恶化，全部6000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）。双容算例的向量化双精度实现运行608步平均耗时27.67 ms，更新时刻平均1.14 ms。后续将研究时变偏置下的同时覆盖与补偿机制，以及触发前攻击和闭环反馈耦合。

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

## Constant-Bias Compensation in Stochastic Event-Triggered Remote State Estimation

**Author(s):** ____________________

**Affiliation(s):** ____________________

**Abstract:**　An interval-propagation method (FI) compensates for post-trigger constant bias with unknown onset and magnitude in single-sensor stochastic event-triggered remote state estimation. Received measurements and trusted event information define a compatible parameter set, and estimation bias varies linearly with the injected magnitude. Directional constraints tighten onset-specific magnitude intervals at prescribed updates. The propagated projection bound determines the output-limited compensation at each sample. On the simultaneous coverage event, each nonzero compensation strictly reduces the current weighted conditional mean-square error (MSE). Each system is evaluated in 3,000 simulations. Compared with the half-space propagation baseline, mean effective compensation steps increase from 9.34/8.58 to 31.91/33.15 for positive/negative large biases in the two-tank process and from 3.55/2.21 to 95.20/75.16 for early/late large biases in the weakly unstable two-dimensional system. Across both systems, no offline attack-free threshold calibration is required, no false compensation occurs in 1,200 nominal runs, and no single-step or cumulative conditional MSE degradation occurs in 4,000 large- and medium-bias attacks. On the two-tank process, a vectorized double-precision implementation averages 27.67 ms per 608-step run (1.14 ms per update).

**Key words:**　stochastic event triggering; remote state estimation; bias attack; fixed magnitude interval; conditional mean-square error
