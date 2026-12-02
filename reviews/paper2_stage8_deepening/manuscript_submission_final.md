# 基于固定幅值区间的随机事件触发远程估计安全补偿方法

**摘要：**　针对单传感器随机事件触发远程状态估计中触发发送后的未知恒定偏置攻击，提出固定幅值区间传播方法（Fixed Magnitude-Interval Propagation, FI）。基于发送量测与静默事件的混合条件分布建立线性偏置响应模型，利用因果参考预测似然比构造预设更新时刻同时覆盖真参数的相容参数集，并由对数似然分段严格凹性提取线性方向偏差约束。将该约束反演为逐起点偏置幅值区间后，可在半空间传播方法（Half-Space Propagation, HS）失去正下界时继续保持正偏差投影下界，并据此设计输出限幅补偿律。在相容参数集同时覆盖真参数的条件下，所提方法保证单步条件均方误差（MSE）不恶化，且无需离线正常样本阈值标定。在双容液位过程和弱不稳定二维系统各3000次仿真中，大偏置下FI平均有效步数分别增至HS的3.42、3.86、26.79和33.96倍。1200次正常仿真未出现误补偿，4000次大、中偏置攻击未出现累计条件MSE恶化。双容200条与弱不稳定系统100条预注册分层轨迹独立计时，FI在线路径单次608步平均耗时分别为10.443 s和61.856 s。

**关键词：**　随机事件触发；远程状态估计；偏置攻击；幅值区间；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

在带宽受限的远程监测系统中，传感器依据当前量测与共享预测中心的偏差决定是否发送。若偏置在触发判决之后注入，接收端仍可利用可信事件位，但通常难以从有限观测辨明偏置的起点与幅值。补偿的首要问题是判断当前估计能否安全修正，并确定允许的修正量。

确定性阈值触发下，静默事件通常导致非高斯后验。Han 等[1]采用高斯型触发概率，使静默等价于以共享预测中心为虚拟量测的高斯更新。吴寒等[2]结合新息统计特性设计反馈量化编码。相关研究还涉及多传感器顺序随机触发[3]、带量化新息的非线性估计[4]和依托后验信息的发送调度[5]。

针对网络化状态估计中的数据篡改威胁，已有研究首先分析攻击的隐蔽条件与检测方法。王彩云和李芳菲[6]在 KL 散度约束下研究最优线性欺诈攻击，陈佳玲和杨文[7]将物理水印与残差检验用于参数不确定电力系统。针对随机事件触发调度，Shang 等[8]、Guo 等[9]和 Song 等[10]分别分析隐蔽攻击及其对估计性能的影响；Deng 等[11]与 Xu 等[12]研究了非高斯调度器攻击和调度器指向型虚假数据注入。Zhang 等[13]进一步讨论随机隐蔽攻击下的短期优化与长期收敛，Shang 等[14]则利用单维加密增强主动辨识能力。

当偏置已进入滤波器并造成估计偏差累积时，仅检测异常不能消除既有误差。Friedland[15]通过两级递归滤波分离状态动态与恒定偏置响应；Li 等[16–19]围绕二值新息、量化观测、传输调度及马尔可夫篡改攻击研究辨识与补偿，Liu 等[20]则面向二值切换传感器提出一体化估计方法。分布式偏置抑制[21]、时空信息完整性估计[22]、间歇认证[23]、受约束估计[24]、分布式集合成员融合[25]和残差交换[26]利用多节点观测、可信认证或集合约束提供安全估计。上述方法分别从检测、辨识和空间冗余出发，但单传感器稀疏触发条件下可直接利用的独立观测较少，攻击起点和幅值又未知，补偿决策仍需面对逐时刻风险约束。

在有限观测下，不同攻击起点和偏置幅值可能与同一观测历史相容，却对应不同的当前估计偏差。按最大似然参数直接补偿时，一旦真实参数对应的偏差较小，就可能补偿过量。基于正常样本标定的判决阈值可以抑制误启动。要保证每次补偿后的条件MSE不增，还需让同一补偿量对全部相容参数成立。

时间一致置信序列[27]可控制真实参数在多次检查中被排除的概率。本文进一步将相容参数集映射为估计偏差的投影约束。常规半空间传播（Half-Space Propagation, HS）在每次发送时分别从先验区间取最不利的幅值。由此形成的状态空间保守外逼近包含符号相反的幅值组合，可能使投影下界过早失去正值。

本文提出固定幅值区间传播方法（Fixed Magnitude-Interval Propagation, FI），在远程估计器输出端独立计算补偿。该方法把可信观测给出的投影约束反演为各候选起点的幅值区间，使各次发送共用同一未知偏置幅值，并由传播后的投影下界确定限幅补偿量。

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

**假设2**　发送事件 $\gamma_t$ 在偏置注入前，由未受攻击的当前量测按式（2）产生。事件位、触发中心、时钟及记录顺序可由通信接口核验，且上行数据帧可靠到达。$\gamma_t=0$ 表示传感端报告的可信静默事件。攻击从未知时刻 $k$ 开始，仅在 $\gamma_t=1$ 时向上行量测注入同一未知恒定偏置 $b\in[l,u]$，其中 $l\leqslant0\leqslant u$。

本文采用双侧对称先验 $[-b_{\max},b_{\max}]$ 或单侧先验 $[0,b_{\max}]$。

补偿器读取历史观测信息
$$\mathcal H_t=\{(c_s,\gamma_s,\gamma_sz_s):0\leqslant s\leqslant t\},$$
并在输出端给出补偿估计 $\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$。补偿量不反馈至触发中心、名义滤波器或控制器，故各方法处理同一观测历史。该结构用于状态监测、故障诊断或监督估计。若输出进入闭环控制，需将补偿引起的控制输入和后续触发变化纳入模型。

给定真参数 $\theta=(k,b)$，记 $\boldsymbol{\mu}_t^{\theta,-}$ 为先验条件状态均值，$\boldsymbol{\mu}_t^{\theta,+}$ 为后验条件状态均值，令 $\boldsymbol{\delta}_t^+=\boldsymbol{m}_t^M-\boldsymbol{\mu}_t^{\theta,+}$。由引理1证明中的条件高斯更新关系可知，两种输出所对应估计误差的条件协方差同为 $\boldsymbol{P}_t^+$，且 $\mathrm{E}[\boldsymbol{\mu}_t^{\theta,+}-\boldsymbol{x}_t\mid\mathcal H_t,\theta]=0$；对给定的真实参数 $\theta$，$\boldsymbol{\delta}_t^+-\boldsymbol{a}_t$ 是历史观测信息 $\mathcal H_t$ 的函数。记 $\mathcal R_t(\boldsymbol{m})=\mathrm{E}[\|\boldsymbol{m}-\boldsymbol{x}_t\|_{\boldsymbol{W}}^2\mid\mathcal H_t,\theta]$。展开平方项，交叉项的条件期望为零，故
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

安全补偿首先需要描述恒定偏置如何经过事件触发滤波器进入状态估计。

在给定历史观测信息 $\mathcal H_{t-1}$ 与已知偏移 $r_t$ 时，固定攻击参数 $\theta=(k,b)$。记
$$
\begin{aligned}
\xi_t^\theta&=\boldsymbol C(\boldsymbol\mu_t^{\theta,-}-\boldsymbol m_t^-),\qquad
\beta_{k,t}=b\mathbf 1_{\{t\geqslant k\}},\\
S_t&=\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R,\qquad
\nu_t=z_t-\boldsymbol C\boldsymbol m_t^-.
\end{aligned}
$$
其中 $\nu_t$ 为名义新息，仅在发送时定义。$\phi_{S_t}$ 表示方差为 $S_t$ 的零均值高斯密度。定义滤波误差转移矩阵 $\boldsymbol F_t=(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)\boldsymbol A$。令 $\boldsymbol H_{k,-1}=\boldsymbol 0$，并将单位偏置响应 $\boldsymbol H_{k,t}$ 定义为
$$
\boldsymbol H_{k,t}=\boldsymbol F_t\boldsymbol H_{k,t-1}
 +\gamma_t\boldsymbol K_{1,t}\mathbf 1_{\{t\geqslant k\}}.
$$

**引理1（事件条件分布与偏置响应解耦）**　在假设1–2下，发送量测与静默事件的混合条件分布满足
$$
\begin{aligned}
p_{\theta,t}(1,\nu_t)
 &=\phi_{S_t}(\nu_t-\beta_{k,t}-\xi_t^\theta)\\
 &\quad{}\times g(\nu_t-\beta_{k,t}-r_t),\\
p_{\theta,t}(0)
 &=(1+ZS_t)^{-1/2}
 \\
 &\quad{}\times\exp\!\left[-\frac{(\xi_t^\theta-r_t)^2}{2(S_t+Z^{-1})}\right].
\end{aligned}\tag{4}
$$

估计偏差及单位响应的递推关系为
$$
\boldsymbol\delta_t^+=\boldsymbol F_t\boldsymbol\delta_{t-1}^+
 +\gamma_t\boldsymbol K_{1,t}b\mathbf 1_{\{t\geqslant k\}}.\tag{5}
$$

$$
\boldsymbol\delta_t^+=b\boldsymbol H_{k,t}.\tag{6}
$$

**证明**　发送分支给定量测后，触发因子只依赖已知量测和中心，在贝叶斯后验中消去，故仍为方差 $R$ 的高斯量测更新。静默分支令 $e_t=y_t-\boldsymbol C\boldsymbol m_t^-\sim\mathcal N(\xi_t^\theta,S_t)$。经配方法整理得
$$
\begin{aligned}
\frac{(e_t-\xi_t^\theta)^2}{S_t}+Z(e_t-r_t)^2
&=\frac{(e_t-\bar e_t)^2}{V_t}\\
&\quad{}+\frac{(\xi_t^\theta-r_t)^2}{S_t+Z^{-1}},\\
V_t&=(S_t^{-1}+Z)^{-1},\\
\bar e_t&=V_t(\xi_t^\theta/S_t+Zr_t).
\end{aligned}
$$

对第一项积分得到静默概率中的归一化常数 $(1+ZS_t)^{-1/2}$，从而得到式（4）。该静默更新等价于在 $c_t$ 处以方差 $R+Z^{-1}$ 进行虚拟量测更新[1]。

发送与静默更新使用相同的控制输入，作差后控制项抵消，代入更新式得到式（5）。由 $\boldsymbol\delta_{-1}^+=\boldsymbol 0$ 及单位响应的定义，按时刻递推即得式（6）。证毕。

式（4）用于依据可见观测筛查攻击参数；式（5）–（6）将未知幅值 $b$ 解耦为单位响应 $\boldsymbol H_{k,t}$ 的比例因子，为后续跨步约束传播提供线性基础。

### 2.2　联合似然相容参数集与分段严格凹性

引理1给出已知参数下的偏置响应。本节进一步检验观测历史与哪些候选攻击参数相容，并据此提取方向约束。

令 $O_t$ 表示第 $t$ 时刻的观测信息，即静默分支的事件位，或发送分支的事件位与接收量测。给定参数 $\theta=(k,b)$，由式（4）得到条件密度 $p_{\theta,t}(O_t\mid\mathcal H_{t-1},r_t)$，并设 $\Theta=\{0,1,\ldots\}\times[l,u]$。历史观测序列的联合密度为
$$
p_\theta^{(t)}(O_{0:t})=\prod_{s=0}^t p_{\theta,s}(O_s\mid\mathcal H_{s-1},r_s).
$$
取任意因果参考预测密度 $q_t(O_t\mid\mathcal H_{t-1},r_t)$，要求其对每个历史满足条件归一化，即静默概率与发送条件密度积分之和为1。记 $q^{(t)}=\prod_{s=0}^t q_s$，并定义相容参数集
$$
\mathcal C_t(\varepsilon)=\left\{\theta\in\Theta:
p_\theta^{(t)}\geqslant\varepsilon q^{(t)}\right\}.\tag{7}
$$
在名义无攻击模型联合密度 $p_0^{(t)}>0$ 时，定义对数似然比 $\ell_t(\theta)=\ln(p_\theta^{(t)}/p_0^{(t)})$，则式（7）等价于
$$
\mathcal C_t(\varepsilon)=\left\{\theta:\ell_t(\theta)\geqslant
\ln\frac{q^{(t)}}{p_0^{(t)}}+\ln\varepsilon\right\}.
$$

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

引理2控制预设更新时刻集合上的联合遗漏概率，因果参考预测分布 $q_t$ 则为似然比较提供逐时刻归一化基准。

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

因此，一维幅值搜索只需在各开子区间比较端点的单侧极限和可能存在的唯一内点驻点。

相容集边界含触发概率产生的非凸对数项，不能直接代入状态递推。为得到可传播的线性条件，在更新时刻 $\tau\in\mathcal T_q$，先由最大似然参数估计 $(\hat k,\hat b)$ 计算 $\hat{\boldsymbol\delta}_\tau=\hat b\boldsymbol H_{\hat k,\tau}$，再按 $\|\hat{\boldsymbol\delta}_\tau\|_\infty$ 归一化得到候选方向 $\boldsymbol d_\tau$。若该偏差向量为零，则跳过本次方向提取。对非零方向依次检验
$$
\zeta_\tau\in\{0.025,\,0.05,\,0.10\}\|\boldsymbol d_\tau\|_1,
$$
并保留通过检验的最大阈值。

给定候选阈值，记起点 $k$ 的方向响应投影为 $s_{k,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol H_{k,\tau}$，并定义低投影参数集
$$
\mathcal B_\tau(\boldsymbol d_\tau,\zeta_\tau)=
\left\{\theta=(k,b)\in\Theta: b s_{k,\tau}<\zeta_\tau\right\}.
$$

无攻击参数和未来起点 $k>\tau$ 的响应为零，均属于低投影参数集。对每个起点，按性质1在低投影幅值范围内分段计算 $\ell_\tau(k,b)$ 的上界。若各段上界均低于式（7）对应的保留阈值，则相容参数集与低投影参数集无交集。该阈值为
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

集合更新得到的方向约束需要沿滤波误差动态传播，才能判断后续时刻是否仍保持正投影下界。

取集合更新时刻 $\tau\in\mathcal T_q$ 及其方向约束 $\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\delta_\tau^+\geqslant\zeta_\tau$。对 $j>i$ 定义滤波误差转移矩阵乘积 $\boldsymbol\Phi_{j,i}=\boldsymbol F_j\cdots\boldsymbol F_{i+1}$，并令 $\boldsymbol\Phi_{i,i}=\boldsymbol I$。当 $\boldsymbol F_j$ 非奇异时，对 $j\geqslant i\geqslant\tau$ 定义伴随传播方向
$$
\boldsymbol d_j=\boldsymbol W^{-1}\boldsymbol\Phi_{j,\tau}^{-\mathsf T}\boldsymbol W\boldsymbol d_\tau,
$$
于是 $\boldsymbol d_j^{\mathsf T}\boldsymbol W\boldsymbol\Phi_{j,i}=\boldsymbol d_i^{\mathsf T}\boldsymbol W$。状态响应沿滤波误差动态正向传播时，伴随方向据此调整，使同一投影约束可在后续时刻继续使用。

**注2（伴随传播的可逆条件）**　由矩阵行列式引理，
$$
\det(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)
=\frac{R_{\gamma_t}}{\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R_{\gamma_t}}>0.
$$
因此，滤波误差转移矩阵 $\boldsymbol F_t$ 可逆当且仅当 $\boldsymbol A$ 可逆。第4节两个算例均满足这一条件。单位响应按第2.1节正向递推，矩阵求逆仅用于传播伴随方向。

先考察状态空间半空间法（HS）。记每次发送产生的伴随投影增量为
$$
h_i=\gamma_i\boldsymbol d_i^{\mathsf T}\boldsymbol W\boldsymbol K_{1,i}.
$$
若在每次发送时都允许从原先验 $[l,u]$ 中独立选择最不利偏置幅值，则既有方向的保证下界为
$$
\underline\zeta_t^{\mathrm{HS}}=\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}.
$$
这种逐次放宽会把恒定偏置下不可能同时出现的反号幅值组合纳入最坏情形，可能使HS下界过早降至零。

固定幅值区间法（FI）在每个候选起点内保留同一偏置幅值，不在每次发送时重新选择。对候选起点 $k\leqslant\tau$，沿用第2.2节定义的方向响应投影
$$
s_{k,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol H_{k,\tau}.
$$
首次检验前，幅值先验为 $I_{k,\tau^-}=[l,u]$；后续更新时刻则将上一轮收紧后的区间作为当前先验。由新方向约束保留满足 $b s_{k,\tau}\geqslant\zeta_\tau$ 的幅值，得到
$$
I_{k,\tau}=\{b\in I_{k,\tau^-}:b s_{k,\tau}\geqslant\zeta_\tau\}.\tag{9}
$$
将所得闭区间记为 $I_{k,\tau}=[L_{k,\tau},U_{k,\tau}]$。当 $s_{k,\tau}>0$ 时约束提高下端；当 $s_{k,\tau}<0$ 时约束降低上端；当 $s_{k,\tau}=0$ 时该起点不能满足正投影约束。仅保留非空区间对应的候选起点，构成集合 $\mathcal K_\tau$。

对 $k\in\mathcal K_\tau$，令 $q_{k,t}=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol H_{k,t}$。由于固定起点下 $bq_{k,t}$ 关于 $b$ 为线性函数，区间内的最小值在端点取得，故投影下界为
$$
\underline\zeta_t(\boldsymbol d_t)=
\min_{k\in\mathcal K_\tau}\min\{L_{k,\tau}q_{k,t},U_{k,\tau}q_{k,t}\}.\tag{10}
$$
两次集合更新之间，各起点幅值区间保持不变，单位响应按第2.1节的递推式更新，伴随方向按本节开头的递推关系传播，静默时刻仍可计算投影下界。正标量缩放方向时须同步缩放对应投影与下界。多轮更新中，新认证方向可与既有未失效方向并行传播，并逐时刻择优取用。

### 3.2　两种传播方法的投影下界比较

定理1考察由时刻 $\tau$ 的可信观测历史得到的同一方向约束在后续时刻的传播。记每次发送在伴随方向上的新增投影为 $h_i$，并定义
$$
\begin{aligned}
A_{\tau,t}&=\sum_{i=\tau+1}^t|h_i|,\\
G_{\tau,t}&=\sum_{i=\tau+1}^th_i.
\end{aligned}\tag{11}
$$
为刻画固定幅值区间传播相对于更新时投影的保留比例，定义
$$
\rho_{\tau,t}=\min_{k\in\mathcal K_\tau}\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right).
$$
**定理1**　设时刻 $\tau$ 的相容起点集合 $\mathcal K_\tau$ 非空，且各保留区间内的参数满足 $bs_{k,\tau}\geqslant\zeta_\tau>0$。若
$$
\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}\leqslant0,\tag{12}
$$
且 $\rho_{\tau,t}>0$，则半空间法（HS）对该既有方向已不能保证正投影下界，而固定幅值区间法（FI）的投影下界仍不小于 $\zeta_\tau\rho_{\tau,t}>0$。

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
根据 $bs_{k,\tau}\geqslant\zeta_\tau$ 和 $\rho_{\tau,t}>0$，对全部保留起点取最小值即可得到结论。证毕。

定理1比较的是一次方向认证后的既有约束。后续集合更新可产生新方向，方法据此重新收紧区间；若既有方向仍有效，则可与新方向并行传播。

**推论1（同向发送）**　若 $G_{\tau,t}$ 与所有 $s_{k,\tau}$ 同号，则 $\rho_{\tau,t}\geqslant1$，FI下界不低于 $\zeta_\tau$。若对所有 $k\in\mathcal K_\tau$ 均有 $G_{\tau,t}/s_{k,\tau}>0$，则时刻 $t$ 的下界严格大于 $\zeta_\tau$。

**证明**　由 $\rho_{\tau,t}$ 的定义，同号时各比例因子不小于1；若比值严格为正，则各因子严格大于1。证毕。

同向发送时，新增投影不会削弱已认证的偏差投影下界。

记 $D_t=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol d_t$。对式（13）确定的步长 $\lambda$，记二次改善下界为 $\underline\Delta_t=2\lambda\underline\zeta_t(\boldsymbol d_t)-\lambda^2D_t$。

**推论2（静默期下界演化）**　若 $(\tau,t]$ 内无数据包发送、沿用未经缩放的伴随传播方向且输出限幅未激活，则
$$
\underline\zeta_t(\boldsymbol d_t)\geqslant\zeta_\tau,\qquad
\underline\Delta_t=\frac{\underline\zeta_t(\boldsymbol d_t)^2}{D_t}\geqslant\frac{\zeta_\tau^2}{D_t}.
$$

**证明**　静默时各 $h_i=0$，故 $G_{\tau,t}=0$、$\rho_{\tau,t}=1$。单位响应满足 $\boldsymbol H_{k,t}=\boldsymbol\Phi_{t,\tau}\boldsymbol H_{k,\tau}$，其在伴随方向上的投影保持不变，故式（10）给出的下界不小于 $\zeta_\tau$。结合第3.3节定理2，输出限幅未激活时取 $\lambda=\underline\zeta_t(\boldsymbol d_t)/D_t$，代入二次改善下界即得结论。证毕。

静默期间，若输出限幅未激活且滤波误差动态使 $D_t$ 增大，条件MSE改善下界随 $1/D_t$ 下降。限幅激活时，按实际步长计算上述二次下界。

**例1**　考虑标量系统（$n=1$），取 $A=C=W=1$、$R=1$、$Q=0.5$、$P_0=1$，连续两个时刻均发送，增益为0.5。第一个时刻 $H_{0,0}=0.5$。令已有方向约束为 $d_0=1$、$\zeta_0=0.25$，幅值先验为 $[-1,1]$，则式（9）给出 $b\in[0.5,1]$。第二个时刻 $F_1=0.5$、$H_{0,1}=0.75$、$d_1=2$，新增投影 $h_1=1$。同一情形下，HS下界为 $-0.75$，FI下界为 $+0.75$。取 $a_1=0.375$（$\lambda=0.1875$），满足 $|a_1|\leqslant1$，由式（3）可知条件MSE改善至少为 $0.140625$。

### 3.3　单步安全补偿律与复杂度分析

可传播的正投影下界给出补偿方向与步长的安全范围；本节据此构造单步补偿律。

式（3）把补偿带来的风险变化分成两项：沿估计偏差方向移动可降低误差，补偿幅值过大则会增加误差。下面选择补偿方向与已认证方向一致，并用投影下界与输出幅值上限共同确定步长。

记 $D_t=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol d_t$。

**定理2**　若方向 $\boldsymbol d_t$ 对所有相容参数均满足 $\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol\delta_t^+\geqslant\underline\zeta_t(\boldsymbol d_t)>0$，取补偿量 $\boldsymbol a_t=\lambda\boldsymbol d_t$，其中
$$
\lambda=\min\left\{
\frac{\underline\zeta_t(\boldsymbol d_t)}{D_t},
\frac{a_{\max}}{\|\boldsymbol d_t\|_1}
\right\},\qquad a_{\max}>0.\tag{13}
$$
则 $\|\boldsymbol a_t\|_1\leqslant a_{\max}$，且在相容参数集同时覆盖真参数的条件下，
$$
\Delta_t(\boldsymbol a_t\mid\theta)\geqslant
\boldsymbol a_t^{\mathsf T}\boldsymbol W\boldsymbol a_t>0,
$$
即当前时刻条件均方误差严格下降。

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
**Algorithm 1　Fixed magnitude-interval bias compensation**

**输入**　可信历史观测信息、偏置先验区间、显著性水平 $\varepsilon\in(0,1)$ 及输出幅值上限 $a_{\max}$。

1. 对 $t=0,1,\ldots$，按第1.1节更新名义估计与协方差，按第2.1节的递推式更新各起点单位响应。
2. 传播已有方向：$\boldsymbol d_t^{\mathsf T}\boldsymbol W=\boldsymbol d_{t-1}^{\mathsf T}\boldsymbol W\boldsymbol F_t^{-1}$。若按正标量缩放方向，则同步缩放投影约束。
3. 若 $t\in\mathcal T_q$，检验新方向。仅当相容参数集非空且与低投影参数集无交集时，才收紧各起点区间并保留该方向。
4. 按式（10）计算各方向下界。对下界为正的方向，按式（13）生成限幅补偿，并用定理2的二次下界计算条件MSE改善下界；选择下界最大的FI补偿量，否则令 $\boldsymbol a_t=\boldsymbol 0$。
5. 分别复核FI与HS候选补偿的条件MSE改善下界。取已验证下界较大者对应的补偿量 $\boldsymbol a_t$，给出输出估计 $\boldsymbol m_t^R=\boldsymbol m_t^M-\boldsymbol a_t$。

**输出**　输出端补偿估计 $\boldsymbol m_t^R$。

**在线计算复杂度**　令 $\mathcal K_t$ 为当前活跃起点集合。非集合更新时刻主要涉及单位响应递推、方向传播和区间端点最小值，稠密矩阵实现每步计算量为 $O(|\mathcal K_t|n^2+n^3)$。周期更新时刻固定起点后，$N_{\mathrm{tx}}$ 次发送至多将先验幅值区间分为 $N_{\mathrm{tx}}+1$ 个开区间。更新耗时还取决于候选起点数、检验方向数和各段的上界求解。长时域运行中，方向反演可淘汰不相容起点。若采用滑动检测窗口，还需保留被移出起点的影响。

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

对比方法为名义估计器NOM、点补偿PC-0、PC-95和PC-99.5、半空间法HS及固定幅值区间法FI。点补偿按最大似然参数估计生成，并由方向保形的$\ell_1$限幅算子$\mathrm{sat}_{a_{\max}}(\cdot)$约束幅值。PC-95和PC-99.5阈值由独立的2000次正常工况离线仿真标定，分别为4.396 和 6.742；FI不需要离线正常样本阈值标定。有效补偿步数是评估窗口内条件MSE改善下界不低于$\eta$的时刻数。表1中的累计条件MSE恶化表示轨迹累计条件改善量为负；累计实际改善量按真实状态误差计算：
$$
J = \sum_{t\in\mathcal W} \left(\|\boldsymbol x_t-\boldsymbol m_t^M\|_{\boldsymbol W}^2-\|\boldsymbol x_t-\boldsymbol m_t^R\|_{\boldsymbol W}^2\right),
$$
其中$\mathcal W$为评估窗口。该统计量反映有限样本轨迹上的实际误差差值，与条件MSE保证分别报告。

图2展示正向大偏置下的一条轨迹。图2(a)为补偿后残余条件偏差的范数，图2(b)为同一轨迹的单步条件MSE改善下界。第511时刻更新方向约束，下一次发送发生在第515时刻，此后HS下界归零，FI连续44步达到有效阈值。负向大偏置的示例中，第386时刻发送后HS下界归零，FI连续有效15步。

![](submission_evidence/final_figures/two_tank_dynamics.png){width="6.3in"}

**图2　代表轨迹的残余偏差与条件MSE改善下界**\
**Fig. 2　Residual bias and conditional MSE-improvement bounds for a representative trajectory**
注：轨迹取自前期确认试验。图2(b)的有效阈值为 $\eta=0.625\times10^{-3}$ cm$^2$。

图3给出500条正向大偏置轨迹的平均累计改善下界。每条轨迹从第50时刻开始累计，图中显示第240时刻后的曲线。FI的组均值在后两次集合更新后与HS进一步拉开。

![](submission_evidence/final_figures/mean_cumulative_gain.png){width="6.3in"}

**图3　500次正向大偏置仿真的平均累计条件MSE改善下界**\
**Fig. 3　Mean cumulative conditional MSE-improvement lower bounds over 500 positive large-bias runs**

**表1　双容液位过程各补偿方法的蒙特卡洛综合性能对比**\
**Table 1　Monte Carlo performance comparison of compensation methods in the two-tank process**

| 方法 | 离线正常标定 | 正常误补偿（600次） | 累计条件MSE恶化（2000次攻击） | 大偏置平均有效步数（正/负） | 累计实际改善 $J$（正/负）/ cm$^2$ |
|---|---:|---:|---:|---:|---:|
| PC-0 | 否 | 600/600 | 142/2000 | 不适用 | 8.162 / 8.658 |
| PC-95 | 是（2000次） | 26/600 | 101/2000 | 不适用 | 7.870 / 8.259 |
| PC-99.5 | 是（2000次） | 2/600 | 74/2000 | 不适用 | 7.551 / 7.931 |
| HS | 否 | 0/600 | 0/2000 | 9.34 / 8.58 | 0.141 / 0.146 |
| **FI（本文方法）** | 否 | 0/600 | 0/2000 | 31.91 / 33.15 | 0.443 / 0.474 |

注：正常误补偿统计评估窗口内至少出现一次非零补偿的轨迹数；攻击条件恶化统计正向大偏置、负向大偏置、正向中偏置和负向中偏置共2000条轨迹。FI相对HS的配对实际累计改善差及其双侧配对 $t$ 置信区间，正、负大偏置分别为0.303 [0.269, 0.336] cm$^2$和0.328 [0.295, 0.361] cm$^2$。

FI在600条正常工况轨迹中未误补偿；在2000条大、中偏置攻击轨迹中，FI未出现累计条件MSE恶化（0/2000）。点补偿的实际累计改善均值较大，但部分攻击轨迹出现条件MSE恶化；FI则依据同时覆盖参数集上的方向约束确定补偿量。全部3000条轨迹的保留幅值区间均通过真参数核验。FI的单步与窗口累计条件MSE均未恶化。在1000条中偏置轨迹中，正向组HS与FI平均有效步数分别为2.36和5.63，负向组分别为2.89和6.47。另有400条微弱偏置轨迹，HS和FI均未启动（分别为0/400和0/400），FI累计条件MSE恶化为0/400。FI在线路径采用与大样本验证一致的区间认证Python实现，按工况比例预注册抽取200条轨迹、单进程单线程独立计时，不含轨迹生成、点补偿基准和文件I/O；单次608步平均耗时10.443 s，单步平均17.18 ms，更新时刻平均555.61 ms。

双容液位的双精度实现与归档3000条轨迹的有效步数、非零补偿步数和累计实际改善量一致，累计实际改善量核对容差为$10^{-9}$。用同一组200条轨迹对双精度实现单独计时，单次608步平均耗时22.05 ms。

### 4.2　算例2　弱不稳定二维系统

算例1已展示点补偿的平均实际误差改善与条件安全之间的权衡。算例2聚焦在免离线阈值标定且保证零恶化的框架下，FI相对HS能否在弱不稳定系统中延长有效补偿。

系统为无量纲自治模型，状态矩阵为
$$
\boldsymbol A=\begin{bmatrix}1.02&0.10\\0&0.97\end{bmatrix},
$$
谱半径为$\rho(\boldsymbol A)=1.02$。其余参数为$\boldsymbol C=[1,0]$、$\boldsymbol Q=0.05\boldsymbol I$、$R=0.20$、$Z=2$、$\boldsymbol P_0=0.8\boldsymbol I$。采用单侧偏置先验$[0,0.25]$和参考幅值网格$\{0.05,0.10,0.25\}$。共进行3000次独立仿真，每次608步：早期大偏置（$k=50$、幅值0.25）1000次，晚期大偏置（$k=96$、幅值0.25）1000次；微弱偏置（幅值0.10）在$k=50$和$k=96$各200次；正常工况600次。攻击组评估窗口为$[k,k+511]$，正常组为$[50,561]$；集合更新时刻、$\varepsilon$、$a_{\max}$和$\eta$沿用算例1，参考偏移满足$r_0=0$、$|r_t|<0.012$。

达标轨迹指评估窗口内至少一次达到有效阈值的轨迹。末期有效占比指窗口最后时刻仍达到有效阈值的轨迹比例。

**表2　弱不稳定二维系统下FI与HS的蒙特卡洛配对比较**\
**Table 2　Paired Monte Carlo comparison of FI and HS in the weakly unstable system**

| 工况 | 仿真次数 | 达标轨迹数（HS/FI） | 平均有效步数（HS/FI） | FI−HS配对实际改善差 [95%区间] | 末期有效占比（FI） |
|---|---:|---:|---:|---:|---:|
| 早期大偏置（$k=50$） | 1000 | 825/825 | 3.55 / **95.20** | 1.302 [1.216, 1.389] | **536/1000** |
| 晚期大偏置（$k=96$） | 1000 | 720/720 | 2.21 / **75.16** | 1.028 [0.952, 1.104] | **405/1000** |

注：状态与累计误差均为无量纲量。以同一轨迹上两法的累计实际改善差为样本，计算其均值的双侧95%配对 $t$ 置信区间。大偏置组中HS、FI的累计条件MSE恶化均为0/2000。400次微弱偏置和600次正常工况仿真中，两法均未触发补偿。

单侧先验下，若同向发送满足$h_i>0$，HS独立取幅值区间内的最坏值时下端为零，不能抵消静默期方向范数增大造成的改善下界衰减。FI保留经式（9）收紧的幅值区间；当$L_{k,\tau}>0$时，同向发送可贡献至少$L_{k,\tau}h_i$的投影增量。表2显示早、晚期大偏置下FI的平均有效补偿步数分别为95.20和75.16，相对HS分别增至26.79倍和33.96倍。早期组有536/1000条轨迹在窗口末期仍有效。全部3000条轨迹的传播约束均通过真参数核验。FI的单步与窗口累计条件MSE均未恶化。采用同一实现，对另一个算例的100条预注册分层轨迹独立计时，单次608步平均耗时为61.856 s，单步平均101.74 ms，更新时刻平均6290.09 ms。

## 5　结束语

本文针对单传感器随机事件触发远程估计中的触发后恒定偏置攻击，提出固定幅值区间安全补偿方法。通过事件条件分布建立偏置响应的线性解耦关系，并将可信方向约束反演为逐起点幅值区间，使同一恒定偏置在多次发送间保持一致，从而延长安全补偿的有效时域。

在两个系统各3000次仿真中，大偏置下FI平均有效步数分别为HS的3.42、3.86、26.79和33.96倍。1200次正常仿真中未出现FI误补偿，4000次大、中偏置攻击均无累计条件MSE恶化；本次6000条轨迹均保留真参数。按比例分层抽取的独立计时样本显示，FI在线路径单次608步平均耗时为10.443 s和61.856 s。后续将研究时变偏置、触发前攻击及闭环反馈耦合。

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

## Interval-Based Compensation for Constant Bias in Stochastic Event-Triggered Remote Estimation

**Author(s):** ____________________

**Affiliation(s):** ____________________

**Abstract:**　An output compensation method using fixed magnitude-interval propagation (FI) is proposed for single-sensor stochastic event-triggered remote estimation under post-trigger constant-bias attacks on transmitted measurements. The mixed conditional distribution yields a linear bias-response relation. A causal predictive likelihood ratio constructs a parameter set with simultaneous coverage at prescribed updates. Piecewise strict concavity gives directional bias constraints, inverted into onset-specific intervals retaining a common bias across transmissions. A sufficient condition preserves a positive projection lower bound after half-space propagation (HS) loses positivity. Output-limited correction guarantees non-increasing single-step conditional mean-square error (MSE) under simultaneous coverage and requires no offline attack-free threshold calibration. Across 3,000 runs per system, mean effective step counts with FI were 3.42 and 3.86 times those with HS for positive and negative large biases in a two-tank process, and 26.79 and 33.96 times those with HS for early and late large biases in a weakly unstable system. Among 1,200 nominal runs there was no false compensation, and 4,000 large- and medium-bias attacks had no cumulative conditional-MSE degradation. Single-thread Python timing on 200 two-tank and 100 weak-system stratified trajectories gave mean FI-path times of 10.443 s and 61.856 s per 608 steps.

**Key words:**　stochastic event triggering; remote state estimation; bias attack; fixed magnitude interval; conditional mean-square error
