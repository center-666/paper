# 随机事件触发远程状态估计的安全区间偏置补偿方法

**摘要：**　随机事件触发远程状态估计可节约通信资源，但稀疏量测可能不足以辨识触发后载荷偏置的起点和幅值。本文由可信发送与静默信息构造时间一致的参数外包，保持最近通过检验的补偿方向，逐拍递推各起点的单位幅值响应，由区间端点计算补偿下界。真实参数保留时，受保护的非零发布严格降低条件均方误差。已完成的双容液位确认中，正常整轨误补偿为0/3000，正向大偏置下平均窗口MSE相对标称降低6.14%，校准点补偿降低24.28%。两方法累计条件MSE退化分别为0/500和24/500。

**关键词：**　随机事件触发；远程状态估计；偏置攻击；幅值区间；条件均方误差

**中图分类号：** TP273　　　　　　　　　**文献标志码：** A

**审读版说明：**　本版汇入已完整复核的正常3000次及正、负向大偏置各500次。中弱档、敏感性与独占计时另按冻结协议验收。

工业信息物理系统（CPS）将现场感知、网络通信、计算与控制紧密结合，广泛应用于流程工业监控、能源系统和无人平台。远程状态估计器汇集传感器量测，为状态监测、故障诊断及上层控制提供信息；但在无线网络化监测系统中，通信带宽、能耗与时延均受约束，周期上传全部量测并不经济。随机事件触发机制依据量测相对共享预测中心的偏差决定发送时机，可减少冗余通信，并在适当的概率模型下维持条件高斯估计结构[1]。吴寒等[2]进一步利用新息统计特性设计反馈量化编码，以协调估计精度与通信负载。

事件触发远程估计的安全性还取决于量测从传感端到接收端的传输过程。确定性阈值触发时，静默事件往往对应截断后验；Han 等[1]采用高斯型触发概率，使静默可等价为以共享预测中心为虚拟量测的高斯更新。相关框架已拓展至多传感器顺序随机触发[3]、带量化新息的非线性估计[4]以及依托后验信息的发送调度[5]。在采集与转发分离的工业无线链路中，传感器可先依据原始量测完成事件触发检验，由可信源端记录发送时序与共享中心，上行转换链路的持续偏移作用于触发后的载荷。接收端因此需要联合利用可信静默事件与可能受污染的发送量测，在攻击起点和幅值未知时判断能否安全补偿当前估计。

针对网络化状态估计中的数据篡改威胁，已有研究首先分析攻击的隐蔽条件与检测方法。王彩云和李芳菲[6]在 KL 散度约束下研究最优线性欺诈攻击，陈佳玲和杨文[7]将物理水印与残差检验用于参数不确定电力系统。针对随机事件触发调度，Shang 等[8]、Guo 等[9]和 Song 等[10]分别分析隐蔽攻击及其对估计性能的影响；Deng 等[11]与 Xu 等[12]研究了非高斯调度器攻击和调度器指向型虚假数据注入。Zhang 等[13]进一步讨论随机隐蔽攻击下的短期优化与长期收敛，Shang 等[14]则利用单维加密增强主动辨识能力。

当偏置已进入滤波器并造成估计偏差累积时，仅检测异常不能消除既有误差。Friedland[15]通过两级递归滤波分离状态动态与恒定偏置响应；Li 等[16–19]围绕二值新息、量化观测、传输调度及马尔可夫篡改攻击研究辨识与补偿，Liu 等[20]则面向二值切换传感器提出一体化估计方法。分布式偏置抑制[21]、依托时空相关信息的完整性估计[22]、间歇认证[23]、受约束估计[24]、分布式集合成员融合[25]和残差交换[26]利用多节点观测、可信认证或集合约束提供安全估计。上述方法分别从检测、辨识和空间冗余出发，但单传感器稀疏触发条件下可直接利用的独立观测较少，攻击起点和幅值又未知，补偿决策仍需面对逐时刻风险约束。

有限历史观测信息可能同时与多个攻击起点和偏置幅值相容，而这些参数对应的当前估计偏差并不相同。若只按一个候选参数修正输出，其余仍与历史相容的参数可能导致过补偿。因而，接收端需要回答两个问题：现有记录能否支持同一个输出补偿；在两次参数集合更新之间，该修正依据什么信息逐时刻调整？

时间一致置信序列[27]可控制真参数在多个预设更新时刻被误排除的概率，并可将相容参数集转化为估计偏差的投影约束。然而，若每次发送都独立放宽恒定偏置幅值，跨发送时刻本不可能同时出现的反号组合也会进入最坏情形，投影下界可能因此过早失去正值。

本文的工作包括三个相互连接的部分。首先，建立触发后持续偏置下的联合条件核及逐起点单位幅值响应。其次，用归一化因果参考过程构造时间一致参数外包，将认证投影约束转为起点相关幅值区间。最后，保持最近已认证方向，按正向响应重算支撑下界并解析限幅，通过向外舍入保护约束发布时的条件MSE。实验报告该保证换来的等待时间、保守性和计算成本。

## 1　问题描述与系统建模

### 1.1　符号约定与系统模型

记 $\mathbb R^n$ 为 $n$ 维实向量空间，$I$ 为单位矩阵，$X^{\mathsf T}$ 为转置。$\|x\|_2^2=x^{\mathsf T}x$ 为欧氏范数平方，$\|x\|_1$ 用于约束补偿幅值，$\operatorname{tr}(P)$ 表示协方差矩阵的迹。本文的状态 MSE 是两个状态分量平方误差之和的期望。一般 $n$ 维模型对全部分量求和。

考虑线性离散系统
$$
\begin{aligned}
{x}_{t+1}&={A}{x}_t+{B}{u}_t+{w}_t,\\
y_t&={C}{x}_t+v_t.
\end{aligned} \tag{1}
$$
其中 ${x}_t\in\mathbb R^n$、$y_t\in\mathbb R$、${u}_t\in\mathbb R^p$；$A$、$B$、$C$ 为相应维数的已知实矩阵，${u}_t$ 为收发两端已知的控制输入。

**假设1**　初态 $x_0\sim\mathcal N( m_0, P_0)$。过程噪声 $w_t\sim\mathcal N( 0, Q)$ 与量测噪声 $v_t\sim\mathcal N(0,R)$ 为相互独立的零均值高斯白噪声序列，且均独立于初态及触发随机数。设 $P_0\succ0$、$Q\succeq0$、$R>0$，且系统 $( A, C)$ 可观。

名义估计器（NOM）从 $({m}_0^-,{P}_0^-)=({m}_0,{P}_0)$ 出发。记发送和静默的等效方差分别为 $R_1=R$ 和 $R_0=R+Z^{-1}$。令 $c_t$ 表示收发两端共享预测中心（定义见第1.2节），用 $\bar z_t$ 表示当前时刻更新所用的等效量测，有
$$
\begin{aligned}
{m}_t^-&={A}{m}_{t-1}^M+{B}{u}_{t-1}\quad(t\geqslant1),\\
{P}_t^-&={A}{P}_{t-1}^+{A}^{\mathsf T}+{Q}\quad(t\geqslant1),\\
{K}_{\gamma_t,t}&={P}_t^-{C}^{\mathsf T}({C}{P}_t^-{C}^{\mathsf T}+R_{\gamma_t})^{-1},\\
\bar z_t&=\begin{cases}z_t,&\gamma_t=1,\\c_t,&\gamma_t=0.\end{cases},\\
{m}_t^M&={m}_t^-+{K}_{\gamma_t,t}(\bar z_t-{C}{m}_t^-),\\
{P}_t^+&=({I}-{K}_{\gamma_t,t}{C}){P}_t^-.
\end{aligned}
$$
发送时使用接收量测 $z_t$，静默时使用共享预测中心 $c_t$ 及其等效方差 $R_0$。

### 1.2　触发后恒定偏置攻击与输出端补偿

传感端在触发前取得共享预测中心
$$c_t={C}{m}_t^-+r_t,$$
其中 $r_t$ 为当前时刻已知的参考偏移，由预设参考值或已知微扰信号产生，并在事件触发检验前为收发两端同步获知。本文在给定该偏移实现值的条件下进行分析；仿真以独立随机流在当拍新息产生前生成该偏移。给定量测和中心，发送概率为
$$
g(y_t-c_t)=1-\exp[-Z(y_t-c_t)^2/2],\quad Z>0. \tag{2}
$$
触发随机数独立于状态、过程噪声和量测噪声。

**假设2**　发送事件 $\gamma_t$ 在偏置注入前，由未受攻击的当前量测按式（2）产生。事件位、触发中心、时钟及数据包时序可由通信接口核验，且上行数据帧可靠到达。$\gamma_t=0$ 表示传感端报告的可信静默事件。攻击从未知时刻 $k$ 开始，仅在 $\gamma_t=1$ 时向上行量测注入同一未知恒定偏置 $b\in[l,u]$，其中 $l\leqslant0\leqslant u$。

本文固定双侧对称先验 $[l,u]=[-b_{\max},b_{\max}]$，偏置符号未知。

公开记录包括时刻、事件位、中心和实际发送载荷。接收端须能确认真实静默，且共享中心和历史记录可追溯。工程适用场景是本地独立触发后，网关、封装或转换链路产生持续载荷偏移。可信事件需要可靠的源端发送记录或满足接收可达性条件的时隙监测，以及可信记录存储。载波感知和ACK本身不能在任意丢包、干扰或恶意伪造下保证事件可信。若将系统解释为恶意篡改，必须另有能限制攻击写权限的设备隔离或分层信任边界。本文将这些接口作为外部假设，未设计或验证密码学协议。

接收端每个采样时刻输出 $m_t^R= m_t^M- a_t$。其中 $a_t$ 补偿当前状态估计；名义滤波器及下一时刻共享预测中心仍按原递推式计算。补偿器读取历史观测信息
$$\mathcal H_t=\{(c_s,\gamma_s,\gamma_sz_s):0\leqslant s\leqslant t\},$$
其中静默时第三项约定为零。补偿量不反馈至触发中心、名义滤波器或控制器，故各方法处理同一观测历史。该结构用于状态监测、故障诊断或监督估计。若输出进入闭环控制，需将补偿引起的控制输入和后续触发变化纳入模型。

给定真参数 $\theta=(k,b)$，记 ${\mu}_t^{\theta,-}$ 为先验条件状态均值，${\mu}_t^{\theta,+}$ 为后验条件状态均值，令 ${\delta}_t^+={m}_t^M-{\mu}_t^{\theta,+}$。由第2.1节定理1的条件高斯更新性质可知，两种输出所对应估计误差的条件协方差同为 ${P}_t^+$，且 $\mathrm{E}[{\mu}_t^{\theta,+}-{x}_t\mid\mathcal H_t,\theta]=0$；对给定的真实参数 $\theta$，${\delta}_t^+-{a}_t$ 是历史观测信息 $\mathcal H_t$ 的函数。记 $\mathcal R_t({m})=\mathrm{E}[\|{m}-{x}_t\|_2^2\mid\mathcal H_t,\theta]$。展开平方项，交叉项的条件期望为零，故
$$
\begin{aligned}
\mathcal R_t({m}_t^R)&=\operatorname{tr}({P}_t^+)+\|{\delta}_t^+-{a}_t\|_2^2,\\
\mathcal R_t({m}_t^M)&=\operatorname{tr}({P}_t^+)+\|{\delta}_t^+\|_2^2.
\end{aligned}
$$
相减并消去公共协方差项，得到条件MSE改善量
$$
\Delta_t({a}_t\mid\theta)=2({\delta}_t^+)^{\mathsf T}{a}_t-{a}_t^{\mathsf T}{a}_t. \tag{3}
$$
本文所称安全补偿是指：在相容参数集同时覆盖真参数的条件下，非零输出补偿使当前条件均方估计误差严格下降；未能认证正改善下界时取零补偿并保持名义估计风险。固定补偿方向后，式（3）只依赖估计偏差沿该方向的投影。本文的设计目标是仅依据历史观测信息 $\mathcal H_t$ 生成满足 $\|{a}_t\|_1\leqslant a_{\max}$ 的非侵入式补偿量。在相容参数集同时覆盖真参数的条件下，要求每个非零补偿满足 $\Delta_t({a}_t\mid\theta)>0$，并通过保留跨发送时刻的偏置约束延长达到有效改善阈值的时域。

下文简记 $\mu_t^\theta=\mu_t^{\theta,+}$、$\mathcal R_t^M=\mathcal R_t(m_t^M)$ 和 $\mathcal R_t^R=\mathcal R_t(m_t^R)$。

理论中的$z_t$是连续载荷。数值实验用binary64生成噪声和公开记录，Arb将这些有限精度记录作为精确输入进行局部数值保护。该实现解释尚未建立实际有限码字观测空间上的似然与概率覆盖定理。

![图1　随机事件触发估计与输出端安全补偿结构。Fig. 1　Stochastic event-triggered estimation and output compensation.](figures/architecture.png)

## 2　偏置响应解耦与相容参数集构造

### 2.1　事件条件分布与线性偏置响应

为比较不同偏置解释，先写出它们在同一公开中心下的条件核。令$\mu_t^{\theta,-}$和$P_t^-$为候选预测均值和协方差，$S_t=CP_t^-C^\mathsf T+R$，$g(r)=1-e^{-Zr^2/2}$，$\varphi_S$为零均值高斯密度。静默质量和发送联合密度分别为
$$
\begin{aligned}
v_\theta&=c_t-C\mu_t^{\theta,-},\qquad r=z-\beta_t-c_t,\\
p_\theta(0)&=\frac{\exp[-v_\theta^2/(2(S_t+Z^{-1}))]}{\sqrt{1+ZS_t}},\\
p_\theta(1,z)&=\varphi_{S_t}(r+v_\theta)\,g(r).
\end{aligned}\tag{4}
$$
两分支积分和为1。中心在当前观测前可测，因此该核可用于因果似然。

**定理1　条件后验与单位幅值响应。** 给定固定参数和公开事件序列，后验保持高斯。令$K_{\gamma,t}=P_t^-C^\mathsf T/[S_t+(1-\gamma_t)/Z]$，则候选和标称协方差相同，且
$$
\begin{aligned}
m_t^M-\mu_t^\theta&=bH_{k,t},\qquad H_{k,-1}=0,\\
F_t&=(I-K_{\gamma,t}C)A,\\
H_{k,t}&=F_tH_{k,t-1}+\gamma_tK_{1,t}1_{\{t\ge k\}}.
\end{aligned}\tag{5}
$$
第0拍以共同先验$m_0,P_0$更新。

证明　发送时在给定载荷、参数和中心后，触发权重与状态无关，状态更新采用$z_t-\beta_t$。静默时积分消去量测，得到中心$c_t$及方差$R+Z^{-1}$的虚拟量测。两分支的增益均与偏置幅值无关。将标称和候选预测、更新相减，公共已知输入$Bu_t$抵消，即得式(5)。证毕。

定理1使每个候选起点只需递推单位响应。多个起点若共享首次受偏置影响的发送时刻，则其核与响应相同，可以合并；首个受影响发送尚未出现的起点属于零响应类。该递推允许奇异$A$。

### 2.2　联合似然相容参数集

有限数据下的点参数可能选择错误。本文保留一组可相容解释。设$p_0$为健康核，$p_{j,t}$为六个固定幅值参考滤波核。取$\omega_{-1}=1$、$\omega_t=(t+2)^{-1}$、$\eta_t=\omega_{t-1}-\omega_t$，从$M_{j,-1}=0$开始递推
$$
\begin{aligned}
M_{j,t}&=(M_{j,t-1}+\eta_t)\frac{p_{j,t}}{p_{0,t}},\\
E_t&=\omega_t+J^{-1}\sum_{j=1}^JM_{j,t},\quad J=6.
\end{aligned}\tag{6}
$$
参考幅值取$\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}$。它们从时刻0递推，混合权重只依赖已往历史。

**定理2　时间一致参数覆盖。** 定义$q_t=p_{0,t}E_t/E_{t-1}$及路径密度$q^{(t)}$，并在每个预设检验时刻取
$$
\mathcal C_t=\{\theta:p_\theta^{(t)}\ge\varepsilon q^{(t)}\}. \tag{7}
$$
对任意固定真实$\theta$，所有检验时刻同时满足$\theta\in\mathcal C_t$的概率至少为$1-\varepsilon$。

证明　因$\omega_t+J^{-1}\sum_j(M_{j,t-1}+\eta_t)=E_{t-1}$，$q_t$为归一化非负条件核。令$D_t$为真实参数在$t$首次被严格排除的事件。在$D_t$上$p_\theta^{(t)}<\varepsilon q^{(t)}$，故$P_\theta(D_t)\le\varepsilon Q(D_t)$。首次排除事件互斥，求和后得到总排除概率至多$\varepsilon$。证毕。

方向和检验档位均是同一参数集合的确定性推论，具有共同覆盖事件。覆盖对象是参数跨时刻保留，区别于单时刻估计误差落入某个椭球的概率[25]。数值求解可保守保留未决候选。

### 2.3　分段严格凹性与连续幅值排除

给定起点，对数似然由高斯二次项和发送触发项组成。逐起点缓存系数后可写为
$$
\begin{aligned}
\log(p_{k,b}^{(t)}/p_0^{(t)})&=\ell_{k,t}b-\tfrac12v_{k,t}b^2\\
&\quad+\sum_{\substack{k\le s\le t\\\gamma_s=1}}
\log\frac{g(z_s-c_s-b)}{g(z_s-c_s)}.
\end{aligned}\tag{8}
$$
其中$v_{k,t}\ge0$。触发零点将幅值轴分成光滑区间。

**引理1　分段严格凹性。** 至少有一次受影响发送时，式(8)在不跨触发零点的每个光滑段上严格凹。令$h=Zr^2/2>0$，则
$$
(\log g)''(r)=
Z\,\frac{e^h(1-2h)-1}{(e^h-1)^2}<0. \tag{9}
$$
证明　$e^h(1-2h)$在$h>0$上严格递减，且在0处等于1。将式(9)与非正高斯二次曲率相加即得。证毕。

因此可用切线上界和分支定界排除低投影候选。网格点只提出方向与相容见证，连续区间仍须独立检验。分支预算耗尽时保留参数，本次发布零补偿。

## 3　幅值区间传播与单步安全补偿律

### 3.1　固定方向与幅值区间传播

为把参数集合转为当前补偿约束，选方向$d$并检验
$$
\inf_{\theta\in\mathcal C_\tau}b\,d^\mathsf T H_{k,\tau}>z_*>0. \tag{10}
$$
初次通过后零偏置和未来零响应类被排除。按每个已出现起点，将旧幅值区间与$bq_k\ge z_*$取交集，$q_k=d^\mathsf T H_{k,\tau}$。若$q_k>0$收紧下端点，若$q_k<0$收紧上端点，$q_k=0$则剔除。区间系数存在数值不确定时取所有可能分支的外包。以后保留最近通过的方向，正向递推$H_{k,t}$。

### 3.2　投影下界与安全补偿条件

**定理3　固定方向端点安全补偿。** 在定理2的共同覆盖事件上，以上交集始终保留真实幅值。设非空外包为$\{[L_k,U_k]\}$，取
$$
\begin{aligned}
s_t&=\min_k\min_{e\in\{L_k,U_k\}}e\,d^\mathsf T H_{k,t},\\
\lambda_t&=\min\left\{\frac{s_t}{d^\mathsf T d},\frac{a_{\max}}{\|d\|_1}\right\},\\
a_t&=\lambda_td.
\end{aligned}\tag{11}
$$
当$d\ne0$、$s_t>0$时，$\|a_t\|_1\le a_{\max}$且
$$
\begin{aligned}
\mathcal R_t^M-\mathcal R_t^R
&=2(bH_{k,t})^\mathsf T a_t-a_t^\mathsf T a_t\\
&\ge\lambda_t^2d^\mathsf T d>0.
\end{aligned}\tag{12}
$$
其他情形取$a_t=0$。

证明　通过的投影约束包含所有相容参数，区间外包取交集保留真实参数。线性函数在区间的最小值在端点取得，故真实投影不低于$s_t$。条件二次风险的协方差项抵消，再以$\lambda_t\le s_t/(d^\mathsf T d)$代入即得。证毕。

定理3将重复检验后的信息保存在每个起点的幅值区间中。其代价是固定方向及外包带来的保守性。每次失败的查询不引入新证书，未决当拍发布零，既有证书可在后续时刻重新接受保护检查。

**推论1　正常工况误补偿。** 在健康模型下，任意预定窗口至少一次非零发布的概率不超过$\varepsilon$。因为$b=0$仍在共同覆盖事件中时，式(10)不能成立。

实际发布含浮点减法舍入。实现先通过向内限幅和位移误差界，随后用Arb重算参考过程、幅值盒、端点支撑及相对精确标称后验的均值误差。只有实际位移对应的改善下界严格为正才发布。该保护目前保证正改善，不能将理想式(12)的数值原样当作每个binary64发布动作的认证值。无法严格判定时输出零。

### 3.3　单步补偿律与算法实现

算法的输入只有时间、发送位、可信中心和实际发送载荷。每拍更新标称估计、联合似然缓存、Arb参考过程和逐起点单位响应。预设检验拍用网格提出方向，依次检查三档投影阈值，执行连续幅值排除和独立Arb核验。成功后与旧区间相交并更新方向。普通拍保持方向并依式(11)提出补偿，数值保护通过后输出$m_t^M-a_t$。空区间、零方向、非正支撑或数值未决均发布标称输出。该流程不需要状态转移矩阵求逆。

候选数随已发送量测增长，每拍缓存更新为$O(N_tn^2)$，存储为$O(N_tn)$并保留发送标记。检验成本另取决于幅值区间分段、分支预算和Arb盒细分，本文以实测分布报告。该复杂度描述尚未包含长期流的历史裁剪策略。

## 4　仿真实验与分析

### 4.1　双容液位过程与评价方法

双容液位偏差模型的状态矩阵和输入矩阵为
$$
\begin{aligned}
 A&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\\
 B&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
\end{aligned}
$$
其余参数为 $C=[1,0]$、$Q=0.0025 I$、$R=0.02$、$Z=2$、$P_0=0.25 I$。两组控制输入 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 每60步切换，状态为上下水箱液位相对工作点的偏差，单位为cm。

主算例为带已知输入的二维双容液位偏差模型。正常3000次，正负大、中偏置每组500次，正负弱偏置每组200次，共5400条独立轨迹。每条608拍，固定查询拍127、255、383、511，评价窗口50–561。全部方法共享同一公开记录。主试验种子为202612103202，偏置起点50。

NOM为原始监视器。PC-0每次查询按最高网格得分执行点补偿，窗口校准PC使用独立10000条健康轨迹的窗口最大得分99.9%经验分位，门限为8.590477770895621，严格超过才启用。该分位是经验校准量。增广滤波采用状态和随机游走偏置，发送分支根据发送概率修正后验前两矩，静默分支用无偏置虚拟观测，属于事件适配的矩近似滤波。所有发布动作均径向限幅至一范数1。Oracle使用真参数后验差的相同径向限幅，作为理想信息参照。

独立80条开发轨迹比较三档与最多四次二分。二分减三档的窗口MSE均值为$1.58898\times10^{-5}$，配对95%区间为$[3.89745\times10^{-6},2.78822\times10^{-5}]$；按NOM归一化的增益为$-0.03130$个百分点。默认保留三档。

统计以整条轨迹为单位，报告相对NOM的配对双侧95% $t$区间、完整激活分母、条件风险退化和二项精确区间。未激活轨迹同样计入。等待时间的中位数明确限定在已激活者，收到量测数包含首次动作当拍。健康误补偿按608拍整条轨迹定义，窗口MSE另用512拍。数值退化比较容差为$10^{-10}$。

显著性、触发率、检验周期、先验宽度与起点敏感性按单因素预登记运行；弱不稳定补充系统采用独立种子。可信事件消融保持同一历史，仅从检验因子中去除事件边缘概率，保留正确归一化的发送条件密度。静默时仍为下一发送密度更新候选状态。该消融的参考核与幅值上界另行归一化核验，其未决率需与完整方法并列解释。

### 4.2　双容液位确认结果

主算例采用采样周期1 s的双容液位过程，系统状态为工作点附近的液位偏差。先验半宽与正向大偏置均为0.35 cm。所有方法读取同一条事件与载荷历史，比较窗口为第50至561拍。

表1　已完成工况的估计精度和激活情况　Table 1　Estimation accuracy and activation in completed strata

| 工况 | 方法 | 样本 | MSE/cm² | 相对NOM降幅/% | 窗口激活数 | 累计条件退化数 |
|---|---|---:|---:|---:|---:|---:|
| 正常 | NOM | 3000 | 0.03706 | 0.000 | 0 | 0 |
| 正常 | PC-0 | 3000 | 0.03987 | -7.596 | 3000 | 3000 |
| 正常 | PC-window | 3000 | 0.03706 | -0.001 | 2 | 2 |
| 正常 | Augmented | 3000 | 0.03752 | -1.252 | 3000 | 3000 |
| 正常 | SIBC | 3000 | 0.03706 | 0.000 | 0 | 0 |
| 正常 | Oracle | 3000 | 0.03706 | 0.000 | 0 | 0 |
| 大正 | NOM | 500 | 0.05992 | 0.000 | 0 | 0 |
| 大正 | PC-0 | 500 | 0.04365 | 27.143 | 500 | 38 |
| 大正 | PC-window | 500 | 0.04537 | 24.284 | 500 | 24 |
| 大正 | Augmented | 500 | 0.04527 | 24.441 | 500 | 42 |
| 大正 | SIBC | 500 | 0.05624 | 6.143 | 391 | 0 |
| 大正 | Oracle | 500 | 0.03576 | 40.312 | 500 | 0 |
| 大负 | NOM | 500 | 0.05960 | 0.000 | 0 | 0 |
| 大负 | PC-0 | 500 | 0.04281 | 28.170 | 500 | 33 |
| 大负 | PC-window | 500 | 0.04475 | 24.908 | 497 | 18 |
| 大负 | Augmented | 500 | 0.04390 | 26.341 | 500 | 30 |
| 大负 | SIBC | 500 | 0.05530 | 7.203 | 383 | 0 |
| 大负 | Oracle | 500 | 0.03596 | 39.665 | 500 | 0 |

正向大偏置下，SIBC相对NOM的配对MSE改善为0.00368 cm²，95%区间为[0.00332, 0.00404]。点补偿减SIBC的配对MSE差为-0.01087 cm²，95%区间为[-0.01180, -0.00994]。SIBC在391/500条轨迹激活，成功者中位等待334拍；点补偿在500/500条激活，中位等待205拍。

正常整轨误补偿概率的双侧95%精确上限为0.1229%。窗口实际平方误差、真参数下的条件风险和理论覆盖分别评价。尚未齐备的确认组、事件消融结果及单进程独占计时不进入本版摘要。

负向大偏置下，SIBC相对NOM的平均降幅为7.20%，窗口校准点补偿为24.91%。SIBC在383/500条轨迹激活。图2给出预登记的正向代表轨迹，图3采用每个符号全部500条轨迹。

![图2　双容液位的真实状态与估计值。Fig. 2　True and estimated tank levels on the prespecified trajectory.](figures/representative.png)

![图3　正、负大偏置下的逐拍平均MSE。Fig. 3　Monte Carlo MSE under large positive and negative biases.](figures/mc_mse.png)

## 5　结束语

保留按起点区分的幅值区间，使接收端在两次参数检验之间可以沿最近认证方向安全补偿。正常与正负大偏置确认显示，条件风险约束能够阻止一部分点补偿带来的风险恶化，同时伴随更长的首次等待与较小的平均降损。中弱档、敏感性与完整在线计算开销需由各自独立确认结果界定。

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

## Fixed-Direction Safe Interval Bias Compensation for Stochastic Event-Triggered Remote Estimation

**Abstract:**　A trusted stochastic event and an uncertain continuous payload jointly constrain the onset and magnitude of a persistent bias. The receiver propagates the unit bias response for each onset and caps the correction along the most recently certified direction. On the simultaneous coverage event, every protected nonzero action reduces conditional mean-square error. In the completed two-tank strata, no false compensation occurred in 3,000 nominal trajectories. Under a large positive bias, SIBC reduced window MSE by 6.14% relative to the nominal monitor, compared with 24.28% for calibrated point compensation. Cumulative conditional deterioration occurred in 0 and 24 of 500 trajectories, respectively. Additional registered strata and timing results are pending.

**Key words:**　stochastic event triggering; remote state estimation; persistent bias; interval compensation; conditional mean-square error
