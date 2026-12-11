# 随机事件触发远程估计的区间偏置补偿

**摘要：**　针对单传感器随机事件触发远程状态估计中，上行量测稀疏且在触发后遭受未知起点与幅值的恒定偏置攻击、辨识不充分时按单一估计直接补偿易增大估计误差的问题，提出一种不改变标称滤波结构的输出端安全区间偏置补偿方法（SIBC）。接收端联合利用可信的触发与未触发信息，将标称滤波条件偏差分解为未知偏置幅值与可递推单位偏置响应的乘积，在量测到达时基于多时刻概率界检验可行补偿方向，并在判据通过后收紧各候选起点的偏置幅值区间，无需利用无攻击仿真离线标定检测门限。在相邻两次区间成功收紧之间保持最近验证方向，逐时刻将幅值区间映射为当前状态偏差集合，由端点投影推导闭式 $\ell_1$ 限幅补偿律以适应未触发期间的滤波动态变化。在模型准确、事件信息可信及连续幅值判据成立的条件下，该方法以至少 $1-\varepsilon$ 的概率保证有限时域内各时刻的条件均方误差（MSE）均不高于标称估计，且每次非零补偿均使其严格降低。双容液位耦合数值模型仿真表明，相较于点补偿与增广偏置滤波，SIBC 在 2000 次有偏置全程仿真中均未观察到单步或累计条件 MSE 增大，在 3000 次无攻击全程仿真中仅发生极少量误补偿（$\varepsilon=0.01$ 时为 $0.17\%$），同时在攻击后统计时段（第 $50$ 至 $561$ 步）内使正、负 $0.35\,\mathrm{cm}$ 偏置下的平均 MSE 相对标称估计分别降低 $18.41\%$ 和 $19.05\%$，有效兼顾了估计精度与逐时刻运行安全性。

**关键词：**　随机事件触发；远程状态估计；恒定偏置；区间补偿；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

## 0　引言

工业无线监测需要利用间断上传的量测持续估计过程状态。确定性事件触发会改变量测的条件分布，使常规高斯滤波难以直接应用。高斯型随机事件触发使偏离预测值较远的量测更可能发送。接收端获知未触发时，也就取得了关于量测与预测值接近程度的信息；在线性高斯模型下，这部分信息可通过一次等效量测更新纳入滤波[1]。相关研究进一步结合新息量化、多传感器调度、非线性估计和后验信息改进触发机制[2–5]。这些方法有助于降低通信负荷或扩展估计模型，但单传感器的相邻量测可能相隔多个采样周期，一次被篡改的量测会在后续状态预测中持续影响远端估计。

恒定偏置攻击能够改变上行量测，同时保留传感端已经作出的触发决定。已有研究依据 Kullback–Leibler 散度约束和水印残差分析攻击隐蔽性及其可检测性[6–7]；针对随机事件触发估计，也研究了隐蔽攻击、最优攻击、调度器定向注入和加密防护等问题[8–14]。这些工作刻画了攻击策略、估计后果或防护机制，但检测报警本身不能给出安全修正量。当多个攻击起点和偏置幅值仍能解释现有观测时，若只按单个参数估计直接修正，可能造成过补偿并增大估计误差。

现有补偿方法大致沿两条路线发展。单节点方法包括联合估计状态与偏置的增广偏置滤波[15]，以及通过广义似然比选择突变起点和幅值的点补偿[16]；在量化观测、切换模型或具有结构化攻击转移规律时，还可利用编码和动态模型辨识篡改参数并补偿估计[17–21]。这些方法提供偏置点估计，或依赖额外的传输结构；在观测稀疏时，起点与幅值的不确定性可能仍然较大，且缺少对每次修正逐时刻风险的约束。另一类方法通过分布式时空关联[22–23]、间歇认证[24]、状态约束[25]、集员融合[26]或节点间残差交换[27]增加验证信息。这些冗余观测或辅助约束有助于识别异常，但单传感器监测链路可能无法获得。因而，本文关注如何仅依据单个远端估计器已有的事件记录与量测，判断当前一次补偿是否有益。

本文考虑传感器本地依据未受污染的量测作出触发判断，通过可信下行反馈与接收端同步标称先验量测预测值，并在触发后、量测进入远端估计前注入恒定偏置。接收端能够核验触发指示并区分未触发与传输丢失；补偿只作用于估计输出，不改变双方共享的标称滤波递推。在这一信息条件下，稀疏观测带来两个控制难点。其一，一段稀疏记录可能同时与较早出现的小偏置、较晚出现的大偏置相容。即使一组参数最可能产生当前记录，沿其对应偏差作出的修正也可能使另一组相容参数下的条件 MSE 增大。接收端需要从同一记录中检验这些参数是否支持共同的修正方向，检验门限还应能在缺少无攻击样本时确定。其二，未触发期间虽没有新的偏置注入，已有偏差仍随系统和滤波动态演化，因此过去接受的补偿方向必须配合逐时刻更新的安全步长。

本文的主要工作包括两点。第一，利用可信触发与未触发信息及单位偏置响应，无需无攻击样本离线标定门限，按候选起点维护偏置幅值区间，并以多时刻概率界控制有限时域内真实参数被误排除的概率[28]。第二，将保留的参数集合映射为当前状态偏差集合，由区间端点投影推导沿已验证方向的闭式 $\ell_1$ 限幅补偿律，并证明参数共同保留事件可保证整个有限时域内条件 MSE 不高于标称估计。双容液位耦合数值模型用于比较估计精度、误补偿与等待时间。第1节给出系统与信息模型，第2节推导偏差响应和幅值区间更新，第3节给出补偿律及有限时域保证，第4节报告数值比较，第5节总结结果与适用条件。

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

接收端输出 $\hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\boldsymbol{\delta}_t^{\mathrm{c}}$。图1中两支路读取同一记录，补偿量仅作用于估计输出，下一时刻的先验量测预测值仍由标称预测产生。

![](submission_evidence/packet_rt0_final/figures/system.png){width="6.10in"}

**图1　随机事件触发远程估计与区间偏置补偿结构**
**Fig. 1　Architecture of stochastic event-triggered remote estimation with interval bias compensation**
注：触发指示变量 $\gamma_t$ 由未受污染的量测生成，恒定偏置在事件触发后注入。触发指示变量、先验量测预测值与传输时序未受篡改。先验量测预测值由标称估计支路产生。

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

补偿是否有益取决于真实估计偏差在修正方向上的投影。下一节利用可信观测记录约束未知偏置幅值，并给出该投影的下界。第 3 节仅在该下界为正时施加限幅补偿。

## 2　偏差线性解耦与偏置幅值区间更新

本章与第 3 章按“偏差解耦—区间收紧—限幅补偿”展开。先将滤波偏差表示为未知幅值与已知单位响应的乘积，再在量测到达时筛选偏置幅值区间，最后由区间端点计算安全补偿量。

### 2.1　单位偏置响应

为在偏置幅值未知时确定修正依据，借鉴状态与偏置分离的思路[15]，先考察单位偏置如何随滤波递推传递至当前估计。

**引理1（标称滤波偏差的线性解耦）**　在假设1和假设2下，对任意固定攻击参数 $\theta=(k,b)$，给定相同的历史观测信息集 $\mathcal H_t$ 及触发状态，条件后验为高斯分布。其协方差 $\boldsymbol P_t^+$ 和增益 $\boldsymbol K_{\gamma_t,t}$ 均与标称卡尔曼滤波器相同。令 $\boldsymbol{F}_t=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{A}$，从 $\boldsymbol{H}_{k,-1}=\boldsymbol{0}$ 正向递推
$$
\boldsymbol{H}_{k,t}=\boldsymbol{F}_t\boldsymbol{H}_{k,t-1}+\gamma_t\boldsymbol{K}_{1,t}\mathbf{1}_{\{t\ge k\}} .\tag{4}
$$
则 $\boldsymbol{\delta}_t\triangleq\hat{\boldsymbol{x}}_t-\hat{\boldsymbol{x}}_t^\theta$ 满足  $\boldsymbol{\delta}_t=b\boldsymbol{H}_{k,t}$。

证明　在触发发送情形下，给定参数和接收量测即可还原原始量测 $z_t-\beta_{k,t}$。触发概率在给定该值后为常数，可以采用通常的高斯量测更新。未触发时，对未发送量测积分，等价于以 $\hat{y}_t^-$ 为虚拟量测、以 $R+1/Z$ 为等效方差的高斯更新[1]。因此，对同一记录，候选参数滤波器与标称滤波器具有相同的协方差递推和增益。两者预测均值作差，共同的控制输入抵消；发送时所用量测相差 $\beta_{k,t}$，未触发时使用同一先验量测预测值。于是 $\boldsymbol{\delta}_t=\boldsymbol{F}_t\boldsymbol{\delta}_{t-1}+\gamma_t\boldsymbol{K}_{1,t}\beta_{k,t}$。由零初始差与式（4）归纳即得结论。

正向递推将未知幅值 $b$ 从误差动态中分离出来，无需为每个幅值并行运行卡尔曼滤波器，也不要求 $\boldsymbol{F}_t$ 或 $\boldsymbol{A}$ 可逆。首次受偏置影响的触发量测相同的候选攻击起点具有相同的响应与似然，可合并计算。

### 2.2　触发与未触发联合似然及参数可行集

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

要验证一个方向，需要检查沿该方向投影最小的候选偏差。在量测到达时刻 $\tau$，将首次受偏置影响的触发量测相同的候选攻击起点归为一组。未来的攻击起点以及尚未影响触发量测的攻击起点与无攻击参数同属无偏差情形。每次提出方向与检验投影下界，都考虑截至当前时刻的全部历史组及无偏差情形，每组的连续幅值检验覆盖完整先验区间。先用幅值网格寻找对数似然比最大的候选攻击参数，将其对应的非零偏差归一化，得到候选方向 $\tilde{\boldsymbol d}$。给定正下限 $\zeta$，需要排除投影不足的全部候选参数，即

$$
\mathcal B_\tau(\tilde{\boldsymbol{d}},\zeta)
=\{(k,b):b\tilde{\boldsymbol{d}}^{\mathsf T}\boldsymbol{H}_{k,\tau}\le\zeta\}.
$$
对固定起点，$b=z_s-\hat y_s^-$ 意味着候选原始量测等于预测值，发送概率为零，与已经到达的量测矛盾。接近这一临界幅值时，对数似然比趋于 $-\infty$。相邻临界幅值之间的对数似然比严格凹（附录 A.2），凹函数图像位于切线下方[29]。在各段中点作切线，用端点的切线值给出整段上界。若上界低于门限，整段可以排除。否则根据导数符号二分缩小需要检查的范围。在给定精度内仍无法排除的候选参数予以保留。

无偏差情形已被排除、存在超过门限的候选参数，且全部投影不足的连续幅值均被排除时，才接受正下限。随着下限提高，需要排除的幅值增多。据此在零与可行网格候选的最小投影之间二分，取二分搜索中已通过判据的正投影下界。首次确认方向时，以当前全部历史组的先验区间为初值。后续更新只对已保留的候选起点求交：

$$
I_{k,\tau}=I_{k,\tau^-}\cap
\{b:b\tilde{\boldsymbol{d}}^{\mathsf T}\boldsymbol{H}_{k,\tau}\ge\zeta\} .\tag{6}
$$
交集非空的候选攻击起点组成 $\mathcal K$。式（6）的偏置幅值区间由历次有效投影约束保守确定，不要求其中每个幅值都满足全部似然条件；在真实参数始终保留的事件上，它包含真实幅值。此后新出现的起点仍参与方向检验，补偿所用的 $\mathcal K$ 只会缩小。

## 3　区间映射的限幅补偿与有限时域安全保证

### 3.1　状态估计偏差范围与限幅补偿

当历次区间更新均保留真实攻击参数时，由引理1可知，每个保留起点 $k\in\mathcal K$ 对应的偏置幅值区间 $[L_k,U_k]$ 映射为状态空间中的一条估计偏差线段 $\{b\boldsymbol H_{k,t}:L_k\le b\le U_k\}$。所有这些线段合起来，给出当前时刻可能的状态估计偏差范围：
$$
\mathcal D_t=\bigcup_{k\in\mathcal K}\{b\boldsymbol H_{k,t}:L_k\le b\le U_k\}.
$$

固定最近一次通过检验的补偿方向 $\boldsymbol d\ne\boldsymbol 0$。在输出限幅范围内选择补偿步长 $\lambda_t\ge0$，使当前偏差范围内最不利情形的条件 MSE 改善量最大。令 $\boldsymbol{\delta}_t^{\mathrm c}=\lambda_t\boldsymbol d$，由式（3）得到
$$
\max_{0\le\lambda\le\delta_{\max}/\|\boldsymbol d\|_1}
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

当 $s_t>0$ 时，偏差范围内条件 MSE 改善量的下界为 $2\lambda_t s_t-\lambda_t^2\|\boldsymbol d\|_2^2$。该下界随步长先增大后减小，其最大值对应的无约束步长为 $\lambda_t^*=s_t/\|\boldsymbol d\|_2^2$。再考虑输出补偿的 $\ell_1$ 范数上限，得到
$$
\lambda_t=\min\!\left\{\frac{s_t}{\|\boldsymbol{d}\|_2^2},\frac{\delta_{\max}}{\|\boldsymbol{d}\|_1}\right\},\qquad \hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\lambda_t \boldsymbol{d} .\tag{8}
$$

按 $\ell_1$ 范数上限等比例缩放步长，不改变补偿方向，并使 $\lambda_t$ 不超过 $\lambda_t^*$，从而保留改善量下界随步长递增的性质。在真实偏差属于 $\mathcal D_t$ 且 $s_t>0$ 时，非零补偿严格降低当前条件 MSE。若没有已验证方向、没有保留的候选起点，或 $s_t\le0$，则令 $\boldsymbol{\delta}_t^{\mathrm c}=\boldsymbol0$。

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

（3）无攻击（$b=0$）时，全时域内至少一次误补偿的概率至多为 $\varepsilon$。

证明　由引理2，$\Pr_\theta(\mathcal E_\theta)\ge1-\varepsilon$。首次接受正下界时，无偏置情形已被排除。在 $\mathcal E_\theta$ 上，若存在真实攻击，它至少影响过一次触发量测，真实起点及其幅值因而进入首次初始化的候选范围。假设一次区间更新后真实参数仍被保留；下一次方向检验覆盖全部历史候选起点，所以真实参数仍满足新接受的约束，并在按式（6）更新后继续处于该起点的偏置幅值区间内。若没有接受新约束，则沿用原区间。由此归纳可知，在 $\mathcal E_\theta$ 上，每次补偿时真实状态估计偏差均属于当前偏差范围 $\mathcal D_t$。根据式（7），真实偏差在方向 $\boldsymbol d$ 上的投影不小于 $s_t$。又因式（8）给出 $\lambda_t\|\boldsymbol d\|_2^2\le s_t$，代入式（3）即得结论（2）。本时刻取零补偿时，补偿估计与标称估计相同，故结论（1）成立。若 $b=0$，真实偏差为零，事件 $\mathcal E_\theta$ 上不可能通过正下界检验，因此全时域内至少一次误补偿的概率至多为 $\varepsilon$。

**注3**　上述保证针对给定历史观测序列的条件均方误差；一次仿真中的瞬时平方误差仍随随机后验残差波动。若状态分量量纲不同，可用预先确定的正对角尺度矩阵归一化状态与补偿量，再在归一化坐标下定义风险与限幅。

### 3.3　在线实现流程

**算法1　在线安全区间偏置补偿（SIBC）**

| 行 | 接收端运算 |
| --- | --- |
| 输入 | 当前时刻 $t$、触发指示 $\gamma_t$、先验量测预测 $\hat y_t^-$、触发时的接收量测 $z_t$、控制输入 $\boldsymbol u_t$、系统与触发参数、偏置先验范围、风险参数 $\varepsilon$、输出限幅 $\delta_{\max}$ |
| 输出 | 补偿估计 $\hat{\boldsymbol{x}}_t^{\mathrm{c}}$ |
| 初始化 | 给定标称初值，$E_{-1}=1$，$\boldsymbol H_{k,-1}=\boldsymbol 0$，$\boldsymbol d=\boldsymbol 0$，$\mathcal K=\varnothing$ |
| 1 | **for** $t=0,1,\ldots,T$ **do** |
| 2 | 　由标称滤波器读入当前观测，更新状态估计 $\hat{\boldsymbol x}_t$、滤波增益及 $\boldsymbol F_t$ |
| 3 | 　**if** $\gamma_t=1$ **then** 建立当前时刻对应的候选攻击起点 |
| 4 | 　按式（4）递推各候选起点的单位偏置响应 $\boldsymbol H_{k,t}$，更新历史观测似然与 $E_t$ |
| 5 | 　**if** $\gamma_t=1$ **then** |
| 6 | 　　在候选方向网格上选取 $\tilde{\boldsymbol d}$，并在完整偏置先验范围内检验正的安全裕度下界 $\zeta$ |
| 7 | 　　**if** 存在通过检验的正下界 $\zeta$，且无偏置情形已被排除 **then** |
| 8 | 　　　首次通过检验时初始化各候选起点的偏置幅值区间；此后仅对 $\mathcal K$ 中的起点按式（6）更新区间 |
| 9 | 　　　若更新后仍有非空偏置幅值区间，则更新 $\mathcal K$，并令 $\boldsymbol d\leftarrow\tilde{\boldsymbol d}$ |
| 10 | 　　**end if** |
| 11 | 　**end if** |
| 12 | 　置当前时刻补偿量 $\boldsymbol{\delta}_t^{\mathrm c}=\boldsymbol 0$ |
| 13 | 　**if** $\boldsymbol d\ne\boldsymbol 0$ 且 $\mathcal K\ne\varnothing$ **then** |
| 14 | 　　按式（7）计算当前估计偏差在补偿方向上的下界 $s_t$ |
| 15 | 　　**if** $s_t>0$ **then** |
| 16 | 　　　按式（8）计算限幅补偿量 $\boldsymbol{\delta}_t^{\mathrm c}=\lambda_t\boldsymbol d$ |
| 17 | 　　**end if** |
| 18 | 　**end if** |
| 19 | 　输出补偿估计 $\hat{\boldsymbol x}_t^{\mathrm c}=\hat{\boldsymbol x}_t-\boldsymbol{\delta}_t^{\mathrm c}$，并计算下一时刻的先验量测预测 $\hat y_{t+1}^-$ |
| 20 | **end for** |

注：未得到新的有效正下界时，沿用已确认的补偿方向和偏置幅值区间。新约束与当前区间无公共幅值时，仅当前时刻取零补偿，并保留原区间供后续时刻使用。

接收端对各候选起点递推单位偏置响应，并共用标称滤波及其增益。量测到达时，依据触发与未触发记录检验补偿方向；只有检验通过才更新相应的偏置幅值区间。相邻两次成功更新之间继续使用已验证方向，并根据当前估计偏差范围逐时刻计算补偿量。

## 4　仿真验证与结果分析

### 4.1　仿真模型与对比方案

取受双容液位耦合特性启发的二维线性数值模型。矩阵取值用于数值验证，未经实物辨识。两个状态分别表示相对于工作点的液位偏差，单位为 cm。传感器仅量测第一维液位，第二维通过动态耦合参与估计。采样周期 $T_s=1\text{ s}$，参数取
$$
\begin{aligned}
\boldsymbol{A}&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},&
\boldsymbol{B}&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix},\\
\boldsymbol{C}&=[1,0],&\boldsymbol{Q}&=0.0025\boldsymbol{I} .
\end{aligned}
$$

系统渐近稳定且可观。泵输入为归一化指令，每60步在 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 之间切换。$\boldsymbol A$ 和 $\boldsymbol C$ 无量纲，$\boldsymbol B$ 表示单位输入引起的液位变化（cm）。过程噪声协方差 $\boldsymbol Q$、量测噪声方差 $R=0.02$ 及初始协方差 $\boldsymbol P_0=0.25\boldsymbol I$ 的单位均为 $\mathrm{cm}^2$。初始均值为零，$Z=2\,\mathrm{cm}^{-2}$。

5000 次独立仿真均运行608步，对应 $t=0,\ldots,607$。无攻击组3000次，偏置为 $+0.35,-0.35,+0.25,-0.25$ cm 的各组各500次。攻击从 $k=50$ 开始，偏置先验范围为 $[-0.35,0.35]$ cm，输出补偿的 $\ell_1$ 限幅为 $\delta_{\max}=1$ cm。方向候选幅值采用正负对称网格，幅值为 $0.07$、$0.14$、$0.21$、$0.28$ 和 $0.35$ cm；SIBC 的风险参数为 $\varepsilon=0.001$ 和 $0.01$。无攻击及正、负大偏置情形的量测上行发送率分别为4.10%、5.52%和5.55%。

所有方法使用相同的触发量测与未触发信息。NOM [1] 给出标称估计。点补偿 PC [16] 将广义似然比方法用于随机触发系统，在量测到达时联合估计攻击起点和幅值，以网格最大值决定是否补偿。门限9.9513由另行开展的10000次独立无攻击全程仿真按0.1%经验误报率标定。增广偏置滤波 AF [15] 将 $[\boldsymbol{x}_t^{\mathsf T},b_t]^{\mathsf T}$ 作为增广状态，偏置初始均值为零，初始方差及每步随机游走增量方差均为 $10^{-4}\,\mathrm{cm}^2$，初始状态与偏置交叉协方差为零。未触发时使用增广观测矩阵 $[\boldsymbol C,0]$ 和虚拟量测 $\hat y_t^-$；触发时根据发送概率更新后验前两阶矩，并用矩匹配高斯近似继续递推。其输出与其他方法使用相同的 $\ell_1$ 限幅 $\delta_{\max}=1\,\mathrm{cm}$。SIBC 取 $\varepsilon=0.001$ 和 $0.01$，各补偿方法使用相同的输出限幅。

令 $\mathcal W=\{50,\ldots,561\}$，方法 $j$ 在攻击后统计时段内的平均平方误差为
$$
\mathrm{MSE}_j=|\mathcal W|^{-1}\sum_{t\in\mathcal W}
\|\hat{\boldsymbol x}_{j,t}-\boldsymbol x_t\|_2^2 .
$$
对各次仿真取平均得到表1的 MSE。无攻击时的误补偿情况按全程仿真统计。对有攻击的仿真，补偿启动比例为至少发生一次非零修正的仿真比例。单步条件 MSE 增大次数和累计条件 MSE 增大次数分别统计给定时段内至少一次 $\Delta_t<0$ 和 $\sum_{t\in\mathcal W}\Delta_t<0$ 的仿真次数。最大单步条件 MSE 增大量 $B_{\max}$ 取该组所有时刻、所有仿真的 $[-\Delta_t]_+$ 最大值。首次等待从攻击起点计至首次非零补偿，只在相应统计时段已启动的仿真中汇总。

### 4.2　仿真结果与对比分析

**1）单次仿真中的等待与动态补偿过程**　图2给出正向大偏置情形下的一次典型仿真结果。偏置自 $t=50$ 起注入后，初期触发量测尚不足以确认可靠的补偿方向，接收端因此在首次补偿前保持标称估计输出；直至 $t=241$ 量测到达并完成方向验证后，补偿器才施加非零修正。此后即使未触发，估计偏差仍会随系统状态转移和滤波增益演化，SIBC 依托单位偏置响应逐时刻调整限幅补偿量。从图2(d)可见，非零补偿时刻的离线条件改善量始终高于在线理论下界且为正，说明在参数保留条件成立时，补偿能够降低条件 MSE。图2(a)、(b)中的单次估计误差仍受到过程噪声和量测噪声扰动。

![](submission_evidence/packet_rt0_final/figures/errors.png){width="6.10in"}

**图2　正向大偏置下的液位估计误差、输出补偿与条件风险改善**
**Fig. 2　Level estimation errors, output correction and conditional risk reduction under positive bias**
注：(a)、(b) 为估计值减真实值，阴影表示首次补偿后的误差差；(c) 底部短线表示触发发送。(d) 中 $\Delta_t$ 为离线计算值，$\underline{\Delta}_t=2\lambda_t s_t-\lambda_t^2\|\boldsymbol d\|_2^2$ 为在线下界；零补偿时下界为零。

**2）平均估计精度与逐时刻条件风险权衡**　图3和表1给出各方法在攻击后统计时段内的平均 MSE。总体而言，PC 较早进行修正，在有偏置情形下的平均误差最低；AF 在攻击后段持续跟踪偏置，但在无攻击时也会调整输出，因此其无攻击平均 MSE 高于标称估计。相比之下，SIBC 需要等待方向信息得到验证，前段误差下降较缓，随后逐渐接近 AF，并在正、负大偏置情形下均取得明显的平均误差改善。

表2进一步比较了各方法的条件风险。PC 和 AF 在部分有偏置仿真中出现单步或累计条件 MSE 增大，说明按单一参数点估计修正或持续跟踪偏置，仍可能在辨识不充分时发生过补偿。SIBC 则在 2000 次有偏置全程仿真中均未观察到单步或累计条件 MSE 增大；在 3000 次无攻击仿真中，$\varepsilon=0.01$ 时的误补偿率为 $0.17\%$。这里的经验结果与定理所给的条件风险保证口径不同，不能由有限样本验证极小概率事件。累计指标判断给定统计时段内条件改善量总和是否为负，后期正改善可能抵消前期负值，因此全程累计增大的仿真数可能少于攻击后统计时段内的数量。

**表1　攻击后统计时段的平均 MSE 及相对标称估计的改善量**
**Table 1　Window-averaged MSE and improvement relative to the nominal estimate**

| 偏置幅值 / cm | NOM [1] | PC [16] | AF [15] | SIBC ($\varepsilon=0.001$) | SIBC ($\varepsilon=0.01$) |
| --- | --- | --- | --- | --- | --- |
| 0 | 3.71 (0.00%) | 3.71 (0.00%) | 3.75 (−1.27%) | 3.71 (0.00%) | 3.71 (0.00%*) |
| +0.35 | 5.99 (0.00%) | 4.17 (30.41%) | 4.53 (24.37%) | 5.06 (15.59%) | 4.89 (18.41%) |
| −0.35 | 5.96 (0.00%) | 4.13 (30.63%) | 4.42 (25.82%) | 5.00 (16.03%) | 4.82 (19.05%) |
| +0.25 | 4.67 (0.00%) | 4.02 (13.89%) | 3.87 (17.25%) | 4.45 (4.80%) | 4.36 (6.63%) |
| −0.25 | 4.73 (0.00%) | 4.06 (14.16%) | 3.92 (17.16%) | 4.49 (5.15%) | 4.41 (6.89%) |

注：各格为平均 MSE（单位为 $10^{-2}\,\mathrm{cm}^2$），括号内为相对 NOM 的降幅；$^*$ 表示降幅绝对值小于 $0.001\%$。SIBC 相对 NOM 的配对 MSE 改善量 $\Delta$（双侧 95% 误差限半宽）按未舍入数据计算，按偏置幅值依次为：+0.35 cm，ε=0.001：+0.93±0.06，ε=0.01：+1.10±0.06；−0.35 cm，ε=0.001：+0.96±0.06，ε=0.01：+1.13±0.06；+0.25 cm，ε=0.001：+0.22±0.02，ε=0.01：+0.31±0.02；−0.25 cm，ε=0.001：+0.24±0.03，ε=0.01：+0.33±0.03（单位均为 $10^{-2}\,\mathrm{cm}^2$）。

![](submission_evidence/packet_rt0_final/figures/means.png){width="6.10in"}

**图3　正、负大偏置下逐时刻平均平方估计误差**
**Fig. 3　Mean squared estimation error under positive and negative large biases**
注：每组含全部 500 次仿真。浅色细线为逐时刻均值，深色线为 15 步居中滑动均值，仅用于显示趋势；表1采用原始数据。

**表2　安全性与条件风险统计**
**Table 2　Correction and conditional-risk statistics**

| 补偿方法 | 免无攻击仿真标定 | 无攻击非零修正<br>（全程 3000 次） | 启动率（统计时段） | 单步条件 MSE 增大<br>（统计时段，全程） | 累计条件 MSE 增大<br>（统计时段，全程） | $B_{\max}$ / cm$^2$ |
| --- | --- | --- | --- | --- | --- | --- |
| PC [16] | 否 | 0 (0.00%) | 99.6% | 174 (174) | 33 (25) | 0.3479 |
| AF [15] | 是 | 3000 (100.0%) | 100.0% | 1837 (1924) | 92 (86) | 1.1000 |
| SIBC ($\varepsilon=0.001$) | 是 | 1 (0.03%) | 92.0% | 0 (0) | 0 (0) | 0.0000 |
| SIBC ($\varepsilon=0.01$) | 是 | 5 (0.17%) | 96.1% | 0 (0) | 0 (0) | 0.0000 |

注：括号内为全程仿真（$t=0,\ldots,607$），括号外为攻击后统计时段（$t=50,\ldots,561$）。有攻击共2000次仿真，四个偏置设置各500次；两档 SIBC 在每个偏置设置均为0/500次单步和累计条件 MSE 增大。AF 无攻击时的非零修正表示其输出偏离 NOM。

**3）点补偿不同实现与宽先验范围下的对比分析**　为公平比较网格搜索与连续幅值估计，使用同一批无攻击仿真分别标定检测门限，结果见表3。将 PC 改为连续幅值估计或放宽经验误报目标后，平均误差略有下降，但单步条件 MSE 增大的情形仍然存在。这说明细化搜索网格或放宽门限不能消除按单一参数估计修正所带来的过补偿风险。

**表3　中等偏置情形下点补偿不同实现方式对比**
**Table 3　Point-compensation implementations under moderate biases**

| 点补偿实现 | 标定门限 | 无攻击误补偿 | +$0.25$ cm<br>MSE（降幅） | +$0.25$ cm<br>单步/累计 | −$0.25$ cm<br>MSE（降幅） | −$0.25$ cm<br>单步/累计 |
| --- | --- | --- | --- | --- | --- | --- |
| 网格 PC（主表） | 0.1% (9.9513) | 0/3000 | 4.02 (13.89%) | 29 / 8 | 4.06 (14.16%) | 32 / 2 |
| 连续 PC | 0.1% (10.0020) | 0/3000 | 4.02 (14.06%) | 33 / 8 | 4.06 (14.33%) | 32 / 3 |
| 网格 PC（1%） | 1.0% (7.1384) | 30/3000 | 3.95 (15.41%) | 58 / 10 | 4.01 (15.36%) | 48 / 5 |
| 连续 PC（1%） | 1.0% (7.1737) | 30/3000 | 3.94 (15.59%) | 62 / 9 | 4.00 (15.51%) | 48 / 7 |

注：MSE 单位为 $10^{-2}\,\mathrm{cm}^2$。“单步/累计增大”分别表示各500次仿真中至少一次单步条件 MSE 增大和统计时段累计条件 MSE 增大的仿真数。连续 PC 的门限由同批独立无攻击仿真重新标定，使经验误报目标与网格 PC 一致。

进一步将连续检验域和初始区间放宽至 $[-0.50,0.50]\,\mathrm{cm}$，而保持方向提议网格与参考幅值不变。放宽后，首次补偿等待略有增加，窗口平均 MSE 改善幅度略有减弱；宽先验相对于原先验的配对 MSE 差见表1中 $+0.35\,\mathrm{cm}$ 偏置设置下 SIBC 的配对改善量及误差限。该 500 次正向大偏置比较中，攻击后统计时段与全程均未观察到条件 MSE 增大，说明在所检验的先验扩展下，条件风险特性得以保持。

**4）首次补偿等待代价与在线计算耗时**　图4展示了首次补偿累计启用比例随采样时刻的变化。总体上，偏置幅值越大、风险参数 $\varepsilon$ 越宽松，启用比例上升越快。稀疏触发下，接收端需要积累足够的触发量测才能形成方向和区间约束，因此首次补偿前存在等待期，这体现了启动速度与逐时刻条件风险约束之间的权衡。完整在线流程的单步计算均在 $1\,\mathrm{s}$ 采样周期内完成，具体计时样本和统计量见本节末。

![](submission_evidence/packet_rt0_final/figures/risk.png){width="6.10in"}

**图4　各偏置设置首次补偿的累计启用比例**
**Fig. 4　Cumulative proportion of simulations with a first correction**
注：每条曲线的分母均为该偏置设置的500次仿真。竖虚线标出统计时段终点，横虚线标出50%启用比例；中位等待按已启动的正向大偏置仿真计算。

在常规桌面计算机的单线程程序中，统计正、负大偏置情形各 10 次仿真的完整在线耗时，计入标称滤波、单位响应与似然递推、连续区间检验及限幅。$\varepsilon=0.01$ 时，未触发时刻与量测到达时刻的平均单步耗时分别为 $0.0225\,\mathrm{ms}$ 与 $0.238\,\mathrm{ms}$，最大分别为 $0.310\,\mathrm{ms}$ 与 $1.010\,\mathrm{ms}$；$\varepsilon=0.001$ 时，量测到达时刻的最大单步耗时为 $1.454\,\mathrm{ms}$。本次样本的所有单步运算均在 $1\,\mathrm{s}$ 采样周期内完成。以上结果针对模型准确、触发事件可信且偏置在触发后持续恒定的监测情形。

## 5　结论

当事件信息可信、偏置在触发后以恒定幅值注入且连续幅值判据成立时，SIBC 利用偏置幅值区间确定沿最近验证方向的限幅步长。对任一固定真实参数，以至少 $1-\varepsilon$ 的概率，有限时域内各时刻的条件均方误差均不高于标称估计，非零补偿使其严格降低。液位仿真表明，等待触发量测会推迟首次补偿，降低平均精度收益。放宽风险上限能够提早启动，也会增加无攻击时的误补偿。所提方法以一定的首次补偿前等待期换取逐时刻条件风险约束，更适用于对误修正高度敏感、允许以适度响应延迟换取安全保证的远程监测任务。后续工作将进一步研究时变偏置、模型不确定性以及闭环反馈控制下的安全区间补偿问题。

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

## Interval Bias Compensation for Stochastic Event-Triggered Remote Estimation

**Abstract:**　We propose output-side safe interval bias compensation (SIBC) for single-sensor remote state estimation with sparse, stochastically triggered measurements: a constant bias of unknown onset and magnitude can affect measurements after triggering, and correction based on a single poorly identified parameter estimate can increase estimation error. Using trusted transmission and non-transmission information, the receiver expresses the nominal filter’s conditional estimation bias as the product of the unknown bias magnitude and a recursively computed unit response, tests a candidate correction direction at each measurement arrival using a time-uniform probability bound, and tightens the magnitude interval for each candidate onset only when the test passes, without offline threshold calibration on attack-free simulations. Between successive tightenings, the receiver retains the last verified direction and maps the intervals to the current set of state estimation biases at each step, using endpoint projections to compute a closed-form $\ell_1$-limited correction that accounts for filter dynamics during non-transmission. With an accurate model, trusted event information and valid continuous-magnitude tests, conditional mean-square error (MSE) is no greater than the nominal value at every step over a finite horizon with probability at least $1-\varepsilon$ for each fixed true parameter, and every nonzero correction strictly reduces it on that event. In a coupled two-tank simulation comparing SIBC with point compensation and augmented bias filtering, SIBC showed no single-step or cumulative conditional MSE increase over the full duration of any of the 2,000 simulations with bias. At $\varepsilon=0.01$, false corrections occurred in $0.17\%$ of 3,000 attack-free simulations, and the window-averaged MSE over steps 50–561 decreased by $18.41\%$ and $19.05\%$ relative to the nominal estimate for biases of $+0.35$ and $-0.35\,\mathrm{cm}$, respectively.

**Key words:**　stochastic event triggering; remote state estimation; constant bias; interval compensation; conditional mean-square error
