# 基于幅值区间的事件触发偏置补偿方法

**摘　要**　针对单传感器随机事件触发远程状态估计中，量测数据在触发发送后遭受未知起点与未知幅值恒定偏置攻击、有限样本下直接采用点估计补偿易导致估计性能恶化的问题，提出一种非侵入式输出端幅值区间补偿方法。首先，基于发送量测与静默事件的混合条件分布建立线性偏置解耦模型，并利用参考预测似然比构建满足全更新时刻覆盖的相容参数集与分段严格凹求解机制，导出名义估计偏差的线性方向误差约束。其次，将方向约束反演为逐起点的恒定偏置幅值区间以保留跨发送步的幅值相关性，证明了传统半空间传播方法失效后，固定幅值区间传播仍保持正条件均方误差（MSE）改善下界的充分条件及静默/发送演化特性，进而设计了满足输出限幅的单步安全补偿律。最后，在双容液位过程与弱不稳定二维系统上的蒙特卡洛仿真验证了所提方法的有效性与在线计算效率，其在免除离线正常样本阈值标定并保证逐时刻条件 MSE 非恶化的前提下，将大偏置工况的有效补偿步数较半空间法提升了数倍至二十余倍。

**关键词**　随机事件触发；远程状态估计；恒定偏置；幅值区间；条件均方误差

**中图分类号**　TP273　　　　　　　　　**文献标志码**　A

工业信息物理系统（CPS）广泛应用于化工过程监控、智能电网及远程工业自动化，传感端与监控中心通常依托带宽受限的无线网络交换信息。在降低通信负载的同时保持估计精度，是网络化远程状态估计的重要问题。Han等[1]提出高斯型随机事件触发调度机制，远程估计器在静默时刻仍可利用事件信息获取量测相对预测中心的位置，并保持条件高斯结构。吴寒等[2]进一步利用新息统计特性设计反馈量化编码通信方法；相关研究拓展至多传感器顺序随机触发[3]、量化新息非线性事件触发估计[4]和基于后验信息的随机触发调度[5]。在采集与转发分离的工业无线链路中，事件位、时钟与共享预测中心可由认证帧头保护，但触发发送后的上行量测数据仍可能遭受恒定偏置攻击。单传感器缺少空间冗余，稀疏发送下仅报警会使估计偏差累积，直接采用点估计补偿则可能因参数误判而过补偿。

针对上述问题，现有研究仍有两方面不足。(1) **有限过渡期内缺少安全补偿。** 王彩云和李芳菲[6]研究KL散度约束下的最优线性欺诈攻击，陈佳玲和杨文[7]利用水印与残差检测识别参数不确定系统中的攻击；随机事件触发下的隐蔽攻击与单维加密研究[8-14]主要分析攻击条件或异常检测。Friedland[15]提出偏置解耦滤波，Li等[16-19]和Liu等[20]研究量化篡改下的攻击辨识与状态补偿。这些方法提供了攻击分析、检测或点补偿机制，但在参数仍有歧义的有限过渡时窗内，缺少对全部相容参数均成立的逐时刻条件MSE非恶化保证。(2) **单传感器置信约束的跨步传播容易过度保守。** 分布式偏置抑制[21]、时空信息源安全分析[22]、间歇数据认证[23]、联合虚假数据注入约束[24]及集合成员融合与残差交换[25-26]利用了多节点拓扑或额外认证信息。单传感器可信历史信息虽可借助时间一致置信序列[27]导出线性方向误差约束，但若直接采用状态空间半空间法（HS）向后传播，每当新数据包到达，因传播过程舍弃历次发送由同一恒定偏置产生的幅值相关性，就须按先验中最不利的反向幅值独立扣减，导致下界迅速减小并使补偿失效。

针对上述不足，本文提出基于固定幅值区间传播的非侵入式输出端补偿方法（FI）。该方法将线性方向约束反演至偏置参数空间，逐起点维护恒定偏置幅值区间，以保留跨发送步的幅值相关性，并结合方向保形限幅构造逐时刻条件MSE安全补偿律。第1章建立系统模型与攻击描述，第2章推导偏置响应及相容参数集，第3章分析幅值区间传播并给出补偿律，第4章通过仿真验证方法性能。

## 1　问题描述与系统建模

### 1.1　符号约定与系统模型

记 $\mathbb R^n$ 为 $n$ 维实向量空间，$I_n$ 为 $n$ 阶单位矩阵，$X^{\mathsf T}$ 为矩阵转置。对称矩阵 $X\succ0$（$X\succeq0$）表示正定（半正定），定义 $\|x\|_W^2=x^{\mathsf T}Wx$、$\|x\|_1$ 及指示函数 $\mathbf1_{\{\cdot\}}$。

考虑线性离散系统
$$
x_{t+1}=Ax_t+Bu_t+w_t,\qquad y_t=Cx_t+v_t. \tag{1}
$$
**假设1**　其中 $x_t\in\mathbb R^n$、$y_t\in\mathbb R$，$u_t$ 为收发两端已知的控制输入。初态 $x_0\sim\mathcal N(m_0,P_0)$，过程噪声 $w_t\sim\mathcal N(0,Q)$，量测噪声 $v_t\sim\mathcal N(0,R)$；各噪声序列相互独立、时间独立，并独立于初态及触发随机数。本文两个系统的 $P_0\succ0$、$Q\succeq0$、$R>0$，且 $W=W^{\mathsf T}\succ0$。两种仿真对象均可观。

名义估计器（NOM）的预测和事件条件混合更新为
$$
\begin{aligned}
m_t^-&=Am_{t-1}^++Bu_{t-1}, &P_t^-&=AP_{t-1}^+A^{\mathsf T}+Q,\\
R_1&=R, &R_0&=R+Z^{-1},\\
K_{\gamma_t,t}&=P_t^-C^{\mathsf T}(CP_t^-C^{\mathsf T}+R_{\gamma_t})^{-1},\\
m_t^M&=m_t^-+K_{\gamma_t,t}\bigl(\gamma_tz_t+(1-\gamma_t)c_t-Cm_t^-\bigr),\\
P_t^+&=(I-K_{\gamma_t,t}C)P_t^-.
\end{aligned}
$$
发送时使用接收量测 $z_t$，静默时使用共享中心 $c_t$ 及其等效方差 $R_0$。

### 1.2　触发后恒定偏置攻击与输出端补偿

传感端在触发前取得共享中心
$$c_t=Cm_t^-+r_t,$$
其中 $r_t$ 为当时刻已知的参考偏移，由预设参考值或已知微扰信号产生，并在事件触发检验前告知接收端。本文在给定该偏移实现值的条件下进行分析。给定量测和中心，发送概率为
$$
g(y_t-c_t)=1-\exp\!\left[-Z(y_t-c_t)^2/2\right],\qquad Z>0. \tag{2}
$$
触发随机数独立于状态、过程噪声和量测噪声。

**假设2**　发送事件 $\gamma_t$ 在偏置注入前，由未受攻击的当前量测按式（2）产生。事件位、中心、时钟和记录顺序可由通信接口核验，发送数据帧可靠到达。丢包不在本文模型内。$\gamma_t=0$ 是传感端报告的可信静默事件，不由接收端将缺失数据包推断而来。攻击从未知采样时刻 $k$ 开始，仅在 $\gamma_t=1$ 时向上行量测数据加入同一个未知偏置 $b\in[l,u]$，其中 $l\le0\le u$。双侧对称先验记为 $[-b_{\max},b_{\max}]$，单侧先验记为 $[0,b_{\max}]$。本文不考虑事件触发检验前的量测修改。

补偿器读取历史观测信息
$$\mathcal H_t=\{(c_s,\gamma_s,\gamma_sz_s):0\le s\le t\},$$
并在输出端输出 $m_t^R=m_t^M-a_t$。补偿量不回写触发中心、名义滤波状态或控制输入，故各方法处理同一记录。该结构用于显示、诊断或监督估计。若输出进入闭环控制，需将补偿引起的控制输入和后续触发变化纳入模型。

给定真参数 $\theta=(k,b)$，记 $\mu_t^{\theta,+}$ 为条件状态均值，令 $\delta_t^+=m_t^M-\mu_t^{\theta,+}$。两估计的条件协方差同为 $P_t^+$，且 $\mathbb E[\mu_t^{\theta,+}-x_t\mid\mathcal H_t,\theta]=0$；$\delta_t^+-a_t$ 由历史观测信息 $\mathcal H_t$ 唯一确定。因此，
$$
\begin{aligned}
\mathbb E[\|m_t^R-x_t\|_W^2\mid\mathcal H_t,\theta]
&=\operatorname{tr}(WP_t^+)+\|\delta_t^+-a_t\|_W^2,\\
\mathbb E[\|m_t^M-x_t\|_W^2\mid\mathcal H_t,\theta]
&=\operatorname{tr}(WP_t^+)+\|\delta_t^+\|_W^2.
\end{aligned}
$$
相减并消去公共协方差项，得到条件MSE改善量
$$
\Delta_t(a_t\mid\theta)=2(\delta_t^+)^{\mathsf T}Wa_t-a_t^{\mathsf T}Wa_t. \tag{3}
$$
是仅依据历史观测信息 $\mathcal H_t$ 生成满足 $\|a_t\|_1\le a_{\max}$ 的非侵入式补偿量。在真参数属于相容参数集的事件上，要求每个非零补偿满足 $\Delta_t(a_t\mid\theta)>0$，并通过保留跨发送时刻的偏置约束延长达到有效改善阈值的时域。


**图1　触发记录、上行偏置与输出端补偿的信息通路**\
**Fig. 1　Event record, uplink bias, and output compensation**

![](submission_evidence/v7_figures/architecture.png){width="6.3in"}

**图1　随机事件触发估计与输出端补偿结构**\\
**Fig. 1　Stochastic event-triggered estimation and output compensation**\\
注：$\gamma_t=0$ 为传感端报告的静默事件；偏置仅在触发发送后注入；补偿仅作用于估计输出。\\


## 2　偏置响应解耦与相容参数集构造

### 2.1　事件条件分布与线性偏置响应

**引理1**　在给定历史观测信息 $\mathcal H_{t-1}$ 和当时刻已知参考偏移 $r_t$ 的条件下，固定真参数 $\theta=(k,b)$。令 $\xi_t^\theta=C(\mu_t^{\theta,-}-m_t^-)$、$\beta_{k,t}=b\mathbf1_{\{t\ge k\}}$，并记
$$
S_t=CP_t^-C^{\mathsf T}+R,\qquad \nu_t=z_t-Cm_t^-.
$$
$\nu_t$ 仅在发送时定义。相对于发送量测条件密度与静默事件概率质量构成的混合条件分布，发送量测联合密度与静默概率分别为
$$
\begin{aligned}
p_{\theta,t}(1,\nu_t)
 &=\phi_{S_t}(\nu_t-\beta_{k,t}-\xi_t^\theta)
   g(\nu_t-\beta_{k,t}-r_t),\\
p_{\theta,t}(0)
 &=(1+ZS_t)^{-1/2}
   \exp\!\left[-\frac{(\xi_t^\theta-r_t)^2}{2(S_t+Z^{-1})}\right],
\end{aligned}\tag{4}
$$
其中 $\phi_S$ 为方差 $S$ 的零均值高斯密度。定义 $R_1=R$、$R_0=R+Z^{-1}$，以及
$$
\begin{gathered}
K_{\gamma_t,t}=P_t^-C^{\mathsf T}(CP_t^-C^{\mathsf T}+R_{\gamma_t})^{-1},\\
F_t=(I-K_{\gamma_t,t}C)A.
\end{gathered}\tag{5}
$$
则名义估计与真参数条件均值之差满足
$$
\delta_t^+=F_t\delta_{t-1}^+
+\gamma_tK_{1,t}b\mathbf1_{\{t\ge k\}}.
$$
令 $H_{k,-1}=0$，单位偏置响应递推为
$$
H_{k,t}=F_tH_{k,t-1}+\gamma_tK_{1,t}\mathbf1_{\{t\ge k\}},\qquad
\delta_t^+=bH_{k,t}.\tag{6}
$$

**证明**　发送分支中，给定 $\gamma_t=1$、接收量测和候选参数后，触发因子仅依赖已知载荷与中心，不依赖隐藏状态，故在贝叶斯后验归一化中消去，发送更新仍是方差 $R$ 的高斯量测更新。静默分支令 $e=y_t-Cm_t^-\sim\mathcal N(\xi_t^\theta,S_t)$。配方得
$$
\frac{(e-\xi_t^\theta)^2}{S_t}+Z(e-r_t)^2
=\frac{(e-\bar e_t)^2}{V_t}
+\frac{(\xi_t^\theta-r_t)^2}{S_t+Z^{-1}},
$$
其中 $V_t=(S_t^{-1}+Z)^{-1}$、$\bar e_t=V_t(\xi_t^\theta/S_t+Zr_t)$。对第一项积分后，归一化常数为 $(1+ZS_t)^{-1/2}$，得到式（4）的静默概率；这等价于在 $c_t$ 处以方差 $R+Z^{-1}$ 作虚拟量测更新[3]。由于两估计共享协方差和同一已知控制输入 $Bu_{t-1}$，相减后控制项抵消，按发送与静默两种更新分别代入即可得到式（5）、（6）。证毕。

### 2.2　联合似然相容参数集与分段严格凹性

本节先构造一个逐时归一化的因果参考预测分布，再据此定义相容参数集。随后利用对数似然关于偏置幅值的分段严格凹性，检验低投影候选参数并得到线性方向误差约束。

令 $O_t$ 表示第 $t$ 拍的观测记录，即静默分支的事件位，或发送分支的事件位与接收量测。给定参数 $\theta=(k,b)$，由式（4）得到条件密度 $p_{\theta,t}(O_t\mid\mathcal H_{t-1},r_t)$，并设 $\Theta=\{0,1,\ldots\}\times[l,u]$。记历史观测序列的联合密度为
$$
p_\theta^{(t)}(O_{0:t})=\prod_{s=0}^t p_{\theta,s}(O_s\mid\mathcal H_{s-1},r_s).
$$
取任意因果参考预测密度 $q_t(O_t\mid\mathcal H_{t-1},r_t)$，其对每个历史均满足条件积分为1，并定义 $q^{(t)}=\prod_{s=0}^t q_s$。相容参数集取为
$$
\mathcal C_t(\varepsilon)=\left\{\theta\in\Theta:
\frac{p_\theta^{(t)}}{q^{(t)}}\ge\varepsilon\right\}.\tag{7}
$$
等价地，令 $p_0^{(t)}$ 为无攻击标称模型的联合观测密度，并定义
$$
\begin{gathered}\ell_t(\theta)=\ln\frac{p_\theta^{(t)}}{p_0^{(t)}},\\
\mathcal C_t(\varepsilon)=\left\{\theta:\ell_t(\theta)\ge
\ln\frac{q^{(t)}}{p_0^{(t)}}+\ln\varepsilon\right\}.\end{gathered}
$$

**引理2（相容参数集的全更新时刻覆盖性）**　对固定真参数 $\theta$，任意有限预设更新时刻集合 $\mathcal T_q$ 均满足
$$
\Pr_\theta\{\exists t\in\mathcal T_q:\theta\notin\mathcal C_t(\varepsilon)\}\le\varepsilon.\tag{8}
$$
**证明**　令 $A_t$ 表示真参数在时刻 $t$ 首次被排除的事件。这些事件两两互斥，且在 $A_t$ 上有 $p_\theta^{(t)}<\varepsilon q^{(t)}$。于是
$$\Pr_\theta\!\left(\bigcup_{t\in\mathcal T_q}A_t\right)=\sum_{t\in\mathcal T_q}\Pr_\theta(A_t)\le\varepsilon\sum_{t\in\mathcal T_q}\mathbb Q(A_t)\le\varepsilon. \quad\text{证毕。}$$

**注1（参考预测密度的递推构造）**　类似于多模型滤波的混合预测思想，将若干固定偏置参考模型按递减权重因果混合，即可通过初等递推保证每步条件积分为1。本文据此引入可能的攻击起点。令 $\omega_t=1/[(t+1)(t+2)]$、$\alpha_t=1/(t+2)$，对 $N_b$ 个参考幅值中的第 $j$ 个分量定义单步密度比 $\Lambda_{j,t}$ 及递推量
$$
\begin{gathered}M_{j,t}=(M_{j,t-1}+\omega_t)\Lambda_{j,t},\\
E_t=\frac1{N_b}\sum_{j=1}^{N_b} M_{j,t}+\alpha_t,\quad M_{j,-1}=0.\end{gathered}
$$
以 $q_t=p_{0,t}E_t/E_{t-1}$ 定义参考单步预测密度，其中 $E_{-1}=1$。由于各参考条件密度积分为1，且 $\alpha_{t-1}-\alpha_t=\omega_t$，该递推给出归一化的因果预测分布。幅值网格设置见第4章。这里的 $\omega_t$ 是参考预测混合权重，与过程噪声 $w_t$ 无关；$\Lambda_{j,t}$ 是单步密度比，与补偿步长 $\lambda$ 无关。

**性质1（对数似然的分段严格凹性）**　固定起点 $k$ 后，候选滤波均值和量测偏移关于标量 $b$ 呈仿射关系，发送及静默高斯项的对数似然为凹二次函数。当 $k$ 后至少有一次发送时，每个受攻击发送时刻另含触发项
$$
\ln\!\left[1-\exp\!\left(-\frac Z2(\nu_s-r_s-b)^2\right)\right].
$$
该项在触发似然奇异点 $b=\nu_s-r_s$ 处趋于 $-\infty$。令 $\chi_s=Z(\nu_s-r_s-b)^2/2>0$，其二阶导数为
$$
Z\,\frac{e^{\chi_s}(1-2\chi_s)-1}{(e^{\chi_s}-1)^2}<0.
$$
令 $\psi(u)=e^u(1-2u)-1$。则 $\psi(0)=0$，且 $\psi'(u)=-e^u(1+2u)<0$（$u>0$），故 $\psi(u)<0$。代入二阶导数表达式即得其严格小于零。
因此，将幅值区间按触发似然奇异点分段后，起点固定时的累计对数似然在每个开子区间上严格凹。若该起点之后没有发送，似然与 $b$ 无关且单位响应为零。数值求解仅需比较各开子区间端点与唯一驻点即可获得极大值。

给定方向 $d_t$ 和待验证阈值 $\zeta_t>0$，定义低投影参数集合
$$
\mathcal B_t(d_t,\zeta_t)=\{\theta=(k,b)\in\Theta:
d_t^{\mathsf T}WbH_{k,t}<\zeta_t\}.
$$
若对该集合中每个起点及每段幅值区间，其对数似然上界均小于相容集阈值 $\ln(q^{(t)}/p_0^{(t)})+\ln\varepsilon$，且存在满足相容条件的可行参数，则所有低投影候选参数均被排除。于是，在引理2的共同覆盖事件上，
$$
d_t^{\mathsf T}W\delta_t^+\ge\zeta_t.
$$
相容集合包含无攻击假设及尚未发生污染的未来起点。若在规定迭代步数内不能排除低投影候选参数，本次不更新正向方向约束，既有约束仍可继续传播。

周期更新时刻的候选方向由最大似然参数对应的偏差向量构造。先计算 $p=bH_{k,t}$，再按 $\|p\|_\infty$ 归一化并将分量保留六位小数；若该向量为零，则不生成候选方向。对生成的方向依次检验 $0.025\|d_t\|_1$、$0.05\|d_t\|_1$ 和 $0.10\|d_t\|_1$ 三个投影阈值，保留通过低投影参数排除检验的候选阈值。

## 3　幅值区间传播与单步安全补偿律

### 3.1　半空间传播与固定幅值区间传播

在周期更新时刻 $\tau\in\mathcal T_q$，对每个已启动起点 $k$ 令
$$
\begin{aligned}
s_{k,\tau}&=d_\tau^{\mathsf T}WH_{k,\tau},\\
I_{k,\tau^-}&=[L_{k,\tau-1},U_{k,\tau-1}],\\
I_{k,\tau}&=[L_{k,\tau},U_{k,\tau}].
\end{aligned}
$$
初始区间为先验 $I_{k,0}=[l,u]$。若求解模块得到方向约束 $d_\tau^{\mathsf T}W\delta_\tau^+\ge\zeta_\tau$，则
$$
I_{k,\tau}=\{b\in I_{k,\tau^-}:bs_{k,\tau}\ge\zeta_\tau\}. \tag{9}
$$
当 $s_{k,\tau}>0$ 时该约束提高区间下端点；当 $s_{k,\tau}<0$ 时降低上端点；若 $s_{k,\tau}=0$，该起点与正方向约束不相容。只保留非空区间的起点集合 $\mathcal K_\tau$。系数存在数值区间时，将所有可能满足约束的幅值外包，因而不会错误排除真实幅值。

给定传播方向 $d_t$，令 $q_{k,t}=d_t^{\mathsf T}WH_{k,t}$。所有保留起点和幅值对应的偏差投影下界为
$$
\underline{\zeta}_t(d_t)=
\min_{k\in\mathcal K_t}
\min\{L_{k,t}q_{k,t},U_{k,t}q_{k,t}\}. \tag{10}
$$
若 $q_{k,t}$ 本身以区间表示，则取两幅值端点与两响应端点所成的四个乘积的最小值。区间在每个集合更新时刻由新方向约束收紧；两次更新之间仍按已知系统转移传播，静默时刻也据此计算可用的投影下界。

状态空间半空间法（HS）在每次新发送到达时独立选取先验内最不利幅值。令 $h_i=\gamma_i d_i^{\mathsf T}WK_{1,i}$，其投影下界递推为 $\underline\zeta_t^{\mathrm{HS}}=\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}$。固定幅值区间法（FI）则先按式（9）收紧逐起点幅值区间，再按式（10）对端点线性函数求最小值，因而保留历次发送对应同一恒定偏置的关系。

### 3.2　严格性能分离条件与动力学演化特性

比较同一可信记录、同一时刻取得的方向约束及沿用该约束的传播。令 $\Phi_{j,i}=F_j\cdots F_{i+1}$，$\Phi_{i,i}=I$。为向后传播逆向传播方向（伴随向量），假设比较区间内 $F_j$ 非奇异，并取未归一化方向
$$d_j=W^{-1}\Phi_{j,\tau}^{-\mathsf T}Wd_\tau,$$
从而 $d_j^{\mathsf T}W\Phi_{j,i}=d_i^{\mathsf T}W$。各拍发送对方向的投影和累计量定义为
$$
\begin{aligned}
h_i&=\gamma_i d_i^{\mathsf T}WK_{1,i},\\
A_{\tau,t}&=\sum_{i=\tau+1}^t|h_i|,\qquad
G_{\tau,t}=\sum_{i=\tau+1}^th_i .
\end{aligned}\tag{11}
$$
方向如按正数缩放，所有相应投影和下界必须同步缩放。

**定理1**　设在第 $\tau$ 时刻，相容起点集合 $\mathcal K_\tau$ 非空，且全部区间内参数满足方向约束 $bs_{k,\tau}\ge\zeta_\tau>0$。给定幅值先验 $[l,u]$，若
$$
\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}\le0. \tag{12}
$$
且
$$
\rho_{\tau,t}=
\min_{k\in\mathcal K_\tau}
\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right)>0. \tag{13}
$$
则旧约束下半空间法（HS）的可保证投影下界已非正，而固定幅值区间法（FI）的投影下界仍不小于 $\zeta_\tau\rho_{\tau,t}>0$。本结论比较同一旧方向约束的传播；新一轮集合更新可能使任一方法取得新的正向约束。

**证明**　HS在每次发送后独立选取 $b_i\in[l,u]$。在线性投影 $b_i h_i$ 上取最小值，逐次相加即得 $\zeta_\tau+\sum_i\min\{lh_i,uh_i\}$。因此，双容过程的双侧先验 $[-b_{\max},b_{\max}]$ 给出逐时刻绝对值扣减，系统II的单侧先验 $[0,b_{\max}]$ 则只扣除 $h_i<0$ 的项。对FI，固定同一个 $b$，由式（6）沿伴随方向展开可得
$$
H_{k,t}=\Phi_{t,\tau}H_{k,\tau}
+\sum_{i=\tau+1}^t\gamma_i\Phi_{t,i}K_{1,i}.$$
左乘 $d_t^{\mathsf T}W$ 后，
$$
d_t^{\mathsf T}W(bH_{k,t})
=b(s_{k,\tau}+G_{\tau,t})
=(bs_{k,\tau})\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right).
$$
由 $bs_{k,\tau}\ge\zeta_\tau$ 及正比例因子条件，取所有保留起点的最小值即得结论。证毕。

**注2（方向反向传播的条件）**　由矩阵行列式引理，
$$
\det(I-K_{\gamma_t,t}C)
=\frac{R_{\gamma_t}}{CP_t^-C^{\mathsf T}+R_{\gamma_t}}>0.
$$
因此 $F_t=(I-K_{\gamma_t,t}C)A$ 非奇异当且仅当 $A$ 非奇异。双容过程与系统II的状态矩阵行列式均非零，故对应计算满足该条件。单位响应 $H_{k,t}$ 仍由式（6）正向递推，不依赖矩阵求逆。

**推论1（同向发送）**　若截至 $t$ 的有符号累计投影 $G_{\tau,t}$ 与所有保留起点的 $s_{k,\tau}$ 同号，则 $\rho_{\tau,t}\ge1$，FI在该方向上的投影下界不小于 $\zeta_\tau$。若所有比值严格为正，投影下界严格增加。是否能形成更大的输出补偿量，还取决于方向尺度、状态权矩阵、补偿幅值上限及当前方向下的可计算投影下界。

**推论2（静默期下界演化与系统动力学特性）**　若区间 $(\tau,t]$ 内无新数据包发送，则 $h_i=0$、$G_{\tau,t}=0$，故 $\rho_{\tau,t}=1$，FI投影下界保持不小于 $\zeta_\tau$。由定理2，无补偿幅值约束时的单步条件MSE改善下界为
$$\underline\Delta_t=\frac{\underline\zeta_t^{\mathrm{FI}}(d_t)^2}{d_t^{\mathsf T}Wd_t}=\frac{\underline\zeta_t^{\mathrm{FI}}(d_t)^2}{d_\tau^{\mathsf T}W\Phi_{t,\tau}^{-1}W^{-1}\Phi_{t,\tau}^{-\mathsf T}Wd_\tau}.$$
当静默期转移矩阵在相应方向上收缩时，分母增大，改善下界随时间平滑衰减；若弱不稳定模态减缓该收缩，再叠加推论1所述同向发送增强，则有效补偿时域可能延长。
+
**例1**　取 $A=C=W=1$、$R=1$、$Q=0.5$、$P_0=1$，连续两个时刻触发发送，发送增益均为 $0.5$。第一时刻响应 $H_{0,0}=0.5$。若已有方向约束 $d_0=1$、$\zeta_0=0.25$、幅值先验 $[-1,1]$，式（9）得到 $b\in[0.5,1]$。第二时刻 $F_1=0.5$、$H_{0,1}=0.75$，伴随方向为 $d_1=2$，新增发送投影 $h_1=1$。此时HS的投影下界为 $-0.75$，FI的投影下界为 $0.75$。取 $a_1=0.375$（$\lambda=0.1875$），满足 $|a_1|\le1$，由式（3）得条件均方误差减小量至少为 $0.140625$。

### 3.3　单步安全补偿律与复杂度分析

若在第 $t$ 拍存在方向 $d_t$，使全部相容参数均满足
$$d_t^{\mathsf T}W\delta_t^+\ge\underline{\zeta}_t(d_t)>0,$$
则沿 $a_t=\lambda d_t$ 修正。由式（3）和投影下界，
$$
\Delta_t(a_t\mid\theta)\ge
2\lambda\underline{\zeta}_t(d_t)-\lambda^2d_t^{\mathsf T}Wd_t.
$$
**定理2**　令
$$
\begin{gathered}D_t=d_t^{\mathsf T}Wd_t,\\
\lambda=\min\!\left\{
\frac{\underline{\zeta}_t(d_t)}{D_t},
\frac{a_{\max}}{\|d_t\|_1}
\right\},\quad a_{\max}>0.\end{gathered}\tag{14}
$$
则 $\|a_t\|_1\le a_{\max}$，且在真参数受相容集合覆盖时，当时刻条件均方误差下降。

**证明**　令 $\lambda^*=\underline{\zeta}_t(d_t)/D_t$，写作 $\lambda=\kappa\lambda^*$，其中 $0<\kappa\le1$。代入上述二次下界可得
$$
\begin{aligned}
\Delta_t(a_t\mid\theta)
&\ge(2\kappa-\kappa^2)\frac{\underline{\zeta}_t(d_t)^2}{D_t}\\
&\ge\kappa^2\frac{\underline{\zeta}_t(d_t)^2}{D_t}
=a_t^{\mathsf T}Wa_t>0.
\end{aligned}
$$
因为 $2\kappa(1-\kappa)\ge0$，第二个不等式成立。二次下界在 $[0,\lambda^*]$ 上单调增加，故方向保形 $\ell_1$ 限幅将动作保持在该区间内。证毕。

算法1给出逐时刻计算顺序。相容参数集仅在指定集合更新时刻依据新记录收紧；单位响应、旧方向、区间投影及当时刻补偿量则逐时刻更新。

**算法1　固定幅值区间补偿**\
**输入**　可信历史观测信息、偏置先验区间、显著性水平 $\varepsilon$ 及输出幅值上限 $a_{\max}$。

1. 对 $t=0,1,\ldots$，按式（5）、（6）更新名义估计、协方差及各起点单位响应。
2. 对已保留方向逐时刻按 $d_t^{\mathsf T}W=d_{t-1}^{\mathsf T}WF_t^{-1}$ 传播；正数归一化时同步缩放投影约束。
3. 若 $t\in\mathcal T_q$，检验新方向。仅当相容参数集内所有低投影候选参数均被排除时，收紧各起点区间并保留该方向。
4. 每个时刻按式（10）计算投影下界。若为正，则按式（14）生成限幅补偿并复核实际输出对应的改善下界，否则取 $a_t=0$。
5. 比较区间法和半空间法的可行补偿量，选取条件改善下界较大者，输出 $m_t^R=m_t^M-a_t$，以避免数值舍入在临界时刻造成微小保守退化。补偿量不回写名义估计器、触发中心或物理控制器。

**输出**　输出端补偿估计 $m_t^R$。

**在线计算复杂度**　非集合更新时刻主要计算单位响应递推、方向传播和各起点区间端点的最小值，稠密矩阵实现每步计算量为 $O(|\mathcal K_t|n^2+n^3)$。周期更新时刻固定起点后，$N_{\mathrm{tx}}$ 次发送至多把先验幅值区间分为 $N_{\mathrm{tx}}+1$ 个开区间；由性质1在各段比较端点及唯一驻点，搜索规模随发送次数线性增长。

## 4　仿真实验与分析

### 4.1　算例1：双容液位过程

双容液位偏差模型采用 $A=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix}$、$B=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}$、$C=[1,0]$、$Q=0.0025I$、$R=0.02$、$Z=2$、$P_0=0.25I$、$W=I$。控制输入 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 每60步切换，状态为上下水箱液位相对工作点的偏差，单位为cm。

共进行116次独立608步蒙特卡洛仿真，包括正常工况36次、正负向大偏置各20次、正负向中偏置各12次、正负向微弱偏置各8次。攻击起点为第50时刻，评估窗为第50至561步，集合更新时刻为127、255、383和511，$\varepsilon=0.001$。双侧先验为 $[-0.35,0.35]$ cm，参考网格为 $\{\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}\}$；补偿幅值上限为1 cm，有效阈值为 $6.25\times10^{-4}$ cm$^2$，已知微扰满足 $|r_t|<0.012$ cm。

对比方法包括NOM、PC-0/PC-95/PC-99.5、HS与FI。PC方法依据最大似然候选更新输出端补偿向量 $a_t=\mathrm{sat}_{a_{\max}}(\hat bH_{\hat k,t})$，不改变主滤波器状态；PC-95和PC-99.5的检测阈值依据200次正常工况蒙特卡洛仿真的最高得分分位点确定，分别为4.12和5.46。评价指标为有效补偿步数、累计条件MSE改善量及实际累计误差改善量 $J=\sum_{t\in\mathcal W}(\|x_t-m_t^M\|_W^2-\|x_t-m_t^R\|_W^2)$。前者描述条件分布下的改善保证，$J$描述每次仿真的实际误差变化，两者分别统计。

图2(a)放大显示第508至560时刻。第511时刻集合更新后两法同步取得方向约束；第515时刻新数据包到达后，HS下界归零并退回NOM，FI仍利用恒定幅值区间抑制偏置。图2(b)给出20次正向大偏置仿真的平均累计条件MSE改善下界，FI持续增加而HS较早停滞。图3表明，新发送可按推论1提高FI下界，静默期则按推论2平滑变化，代表性样本中的正、负向有效分离时段分别为44步和15步。

**表1　双容液位过程各补偿方法的蒙特卡洛综合性能对比**\\
**Table 1　Monte Carlo performance comparison of compensation methods in the two-tank process**

| 补偿方法 | 离线正常标定 | 正常误补偿（36次） | 攻击条件恶化（64次） | 有效步数（正/负大偏置） | 累计改善 $J$（正/负大偏置）/ cm$^2$ |
|---|---:|---:|---:|---:|---:|
| PC-0 | 否 | 36/36 | 5/64 | — | 5.269 / 8.287 |
| PC-95 | 是（200次） | 3/36 | 5/64 | — | 4.863 / 7.234 |
| PC-99.5 | 是（200次） | 0/36 | 4/64 | — | 5.296 / 7.120 |
| HS | 否 | 0/36 | 0/64 | 9.2 / 7.3 | 0.055 / 0.147 |
| **FI（本文方法）** | **否** | **0/36** | **0/64** | **34.9 / 28.4** | **0.380 / 0.509** |

注：攻击工况包括正负向大偏置和中偏置。FI相对HS的同组蒙特卡洛配对改善增量95%区间分别为0.326 [0.179, 0.473] cm$^2$和0.362 [0.211, 0.513] cm$^2$。\\

表1显示，FI无需离线正常样本标定，在正常工况无误补偿，在攻击样本中未出现累计条件恶化；大偏置下有效补偿步数较HS提高近4倍，配对改善区间均为正。PC方法取得较大的实际改善，但需离线标定且仍有条件恶化。微弱偏置与正常工况下HS、FI均不补偿；正向中偏置的平均有效步数由5.5步增至11.9步，负向样本在本组仿真中未达到启动阈值。双精度实现平均每次608步仿真耗时29.75 ms，每次集合更新约1.08 ms。

![](submission_evidence/v7_figures/two_tank_dynamics.png){width="6.3in"}

**图2　活跃窗口残余偏置与累计条件MSE改善下界**\\
**Fig. 2　Residual bias in the active window and cumulative conditional MSE-improvement lower bound**\\

![](submission_evidence/v7_figures/separation_bounds.png){width="6.3in"}

**图3　半空间法与固定幅值区间法的条件MSE改善下界**\\
**Fig. 3　Conditional MSE-improvement bounds under HS and FI**\\
注：正向样本自第515时刻起连续有效44步；负向样本自第386时刻起连续有效15步。\\


### 4.2　算例2：弱不稳定二维系统

算例2为无量纲自治系统，$A=\begin{bmatrix}1.02&0.10\\0&0.97\end{bmatrix}$、$\rho(A)=1.02$、$C=[1,0]$、$Q=0.05I$、$R=0.20$、$Z=2$、$P_0=0.8I$，采用单侧先验 $[0,0.25]$ 和参考幅值网格 $\{0.05,0.10,0.25\}$，共进行130次独立蒙特卡洛仿真。

**表2　弱不稳定二维系统下FI与HS的蒙特卡洛配对比较**\\
**Table 2　Paired Monte Carlo comparison of FI and HS in the weakly unstable system**

| 工况 | 仿真次数 | 有效补偿次数（HS/FI） | 平均有效步数（HS/FI） | FI−HS配对改善差[95%区间] | 末期有效占比（FI） |
|---|---:|---:|---:|---:|---:|
| 早期大偏置（$k=50$） | 56 | 43/43 | 3.9 / **97.1** | **1.351** [0.975, 1.726] | **33/56** |
| 晚期大偏置（$k=96$） | 10 | 7/7 | 2.7 / **89.2** | **1.078** [0.480, 1.675] | **4/10** |
| 微弱偏置 | 16 | 0/0 | 0 / 0 | 0 | 0/16 |
| 正常工况 | 48 | 0/0 | 0 / 0 | 0 | 0/48 |

注：状态及累计误差为无量纲量；配对改善差按同组蒙特卡洛样本的实际累计误差改善量计算。\\

早、晚期大偏置下，即使HS利用单侧先验符号，FI平均有效补偿步数仍提高20倍以上，配对改善差为正；过半早期大偏置样本在仿真末期仍有效。弱不稳定模态减缓静默期改善下界的衰减，同向新息则在新发送后提高投影下界，两者共同延长FI的有效补偿时域。\\


### 4.3　偏置缓慢衰减下的适应性讨论

从双容正向大偏置工况抽取12次独立仿真，考察偏置在评估窗内线性衰减至初值50%的情形。图4显示，偏置衰减加剧时静态FI的有效补偿步数相应减少，最大衰减下偶有单步改善低于标称下界，但累计条件改善仍非负。在下游投影下界中加入松弛余量 $\rho\sum_{s=\tau+1}^t(s-\tau)|h_s|$ 后，FI-$\rho$将评估窗内下界越界次数由28次降至0次，平均有效补偿步数由18.1步变为16.5步。该松弛项尚未纳入上游相容参数集的覆盖论证，相关结果用于描述模型失配下的适应性。

![](submission_evidence/v7_figures/decay_dual_axis.png){width="5.6in"}

**图4　偏置衰减下有效补偿步数与下界越界次数**\\
**Fig. 4　Effective compensation steps and lower-bound exceedances under bias decay**\\


## 5　结论

（1）对事件触发检验形成后注入的恒定偏置，名义估计的条件偏差可分解为偏置值与单位响应之积。由同一线性方向约束收紧的起点区间保留了逐次发送独立放宽时舍弃的跨时幅值关系。

（2）在真参数由相容集合同时覆盖的条件下，本文给出了半空间传播下界非正而固定幅值区间传播投影仍为正的充分条件，并据此构造有输出幅值限制的单步补偿。双容过程与弱不稳定系统的大偏置试验中，区间法增加了达到有效阈值的步数；点补偿则取得了较大的平均实际累计平方误差减小量。

（3）双精度实现对116条双容蒙特卡洛样本的补偿决策与高精度版本一致。偏置衰减试验显示，偏离标称条件后，平均误差改善与逐步条件改善下界的有效性需分别考察。

后续将研究有变化速率约束的偏置参数集及其同时覆盖条件，并分析事件触发检验前攻击与闭环补偿对事件生成和状态估计的共同影响。

## Interval-Based Compensation for Constant Bias in Stochastic Event-Triggered Remote Estimation

**Abstract**　A nonintrusive output compensation method based on bias-magnitude intervals is proposed for single-sensor remote state estimation with stochastic event-triggered transmission and post-transmission constant-bias attacks of unknown onset and magnitude. A linear bias-response model is derived from the mixed conditional distribution of transmitted measurements and silent events. A reference predictive likelihood ratio defines a compatible parameter set with simultaneous coverage at finitely many prespecified update times and yields directional error constraints. These constraints are mapped to onset-specific intervals that retain the common bias magnitude across transmission times. A sufficient separation condition is established under which fixed-interval propagation maintains a positive lower bound on conditional mean-square-error improvement after half-space propagation loses its positive bound. The silent-period evolution of this bound is also characterized, and an output-limited one-step compensation law is derived. Monte Carlo simulations of a two-tank process and a weakly unstable two-dimensional system show that the proposed method extends effective compensation under large biases while avoiding offline threshold calibration on attack-free samples. The double-precision implementation requires an average of 29.75 ms per 608-step simulation.

**Key words**　stochastic event triggering; remote state estimation; constant bias; magnitude interval; conditional mean-square error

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
