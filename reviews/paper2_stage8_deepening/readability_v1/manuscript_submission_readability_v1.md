# 随机事件触发远程估计的区间偏置补偿

**摘要：**　随机事件触发使远端量测稀疏。若已发送量测受到起点和幅值未知的恒定偏置污染，按单一参数估计修正，可能进一步增大估计误差。本文提出输出端安全区间偏置补偿方法（SIBC），沿用标称滤波递推和原有触发规则。接收端结合可信的触发与未触发信息，按候选起点保留偏置幅值区间，以当前可能偏差在已验证方向上的最小投影确定补偿量，无需正常样本经验门限标定。在模型准确、事件信息可信且连续幅值检验有效时，对每个固定真实参数，有限时域内真实参数同时被保留的概率至少为 $1-\varepsilon$。在此事件上，每个时刻的条件均方误差（MSE）均不高于标称估计，每次非零补偿使其严格降低。双容液位数值模型中，$\varepsilon=0.01$ 时正向 $0.35$ cm 偏置下第50至561步的平均 MSE 较标称估计降低 18.71%，3000次正常仿真中有 7 次出现非零补偿。相较于充分标定的点补偿，区间补偿需要等待更多观测以确认修正方向。

**关键词：**　随机事件触发；远程状态估计；恒定偏置；区间补偿；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

## 0　引言

工业无线监测需要利用间断上传的量测持续估计过程状态。确定性事件触发会改变量测的条件分布，使常规高斯滤波难以直接应用。高斯型随机事件触发使偏离预测值较远的量测更可能发送。接收端获知未触发时，也就取得了关于量测与预测值接近程度的信息；在线性高斯模型下，这部分信息可通过一次等效量测更新纳入滤波[1]。相关研究进一步结合新息量化、多传感器调度、非线性估计和后验信息改进触发机制[2–5]。这些方法有助于降低通信负荷或扩展估计模型，但单传感器的相邻量测可能相隔多个采样周期，一次被篡改的量测会在后续状态预测中持续影响远端估计。本文关注如何保持既有滤波递推和触发规则，利用已有通信记录判断一次附加输出修正是否有益，以及可以修正多少。

恒定偏置攻击能够改变上行量测，同时保留传感端已经作出的触发决定。已有研究依据 Kullback–Leibler 散度约束和水印残差分析攻击隐蔽性及其可检测性[6–7]；针对随机事件触发估计，也研究了隐蔽攻击、最优攻击、调度器定向注入和加密防护等问题[8–14]。这些工作刻画了攻击策略、估计后果或防护机制，但检测报警本身不能给出安全修正量。当多个攻击起点和偏置幅值仍能解释现有观测时，若只按单个参数估计直接修正，可能造成过补偿并增大估计误差。

现有补偿方法大致沿两条路线发展。单节点方法包括联合估计状态与偏置的增广偏置滤波[15]，以及通过广义似然比选择突变起点和幅值的点补偿[16]；在量化观测、切换模型或具有结构化攻击转移规律时，还可利用编码和动态模型辨识篡改参数并补偿估计[17–21]。这些方法提供偏置点估计，或依赖额外的传输结构；在观测稀疏时，起点与幅值的不确定性可能仍然较大，对点估计还需另行判断其修正对其他相容参数是否有益。另一类方法通过分布式时空关联[22–23]、间歇认证[24]、状态约束[25]、集员融合[26]或节点间残差交换[27]增加验证信息。这些冗余观测或辅助约束有助于识别异常，但单传感器监测链路可能无法获得。因而，本文关注如何仅依据单个远端估计器已有的事件记录与量测，判断当前一次补偿是否有益。

本文考虑传感器本地依据未受污染的量测作出触发判断，通过可信下行反馈与接收端同步标称先验量测预测值，并在触发后、量测进入远端估计前注入恒定偏置。接收端能够核验触发指示并区分未触发与传输丢失；补偿只作用于估计输出，不改变双方共享的标称滤波递推。在这一信息条件下，稀疏观测带来两个控制难点。其一，一段稀疏记录可能同时与较早出现的小偏置、较晚出现的大偏置相容。即使一组参数最可能产生当前记录，沿其对应偏差作出的修正也可能使另一组相容参数下的条件 MSE 增大。接收端需要从同一记录中检验这些参数是否支持共同的修正方向，检验门限还应能在缺少无攻击样本时确定。其二，未触发期间虽没有新的偏置注入，已有偏差仍随系统和滤波动态演化，因此过去接受的补偿方向必须配合逐时刻更新的安全步长。

本文的主要工作包括两点。第一，利用可信触发与未触发信息及单位偏置响应，无需正常样本经验门限标定，按候选起点维护偏置幅值区间，并以多时刻概率界控制有限时域内真实参数被误排除的概率[28]。第二，将保留的参数集合映射为当前状态偏差集合，由区间端点投影推导沿已验证方向的闭式 $\ell_1$ 限幅补偿律，并在真实参数同时保留时证明攻击期各时刻的条件 MSE 不高于标称估计，并给出正常时全程发生非零补偿的概率上界。双容液位耦合数值模型用于比较正常额外损失、攻击期条件风险、估计精度、首次启用等待与计算开销。第1节给出系统与信息模型，第2节推导偏差响应和幅值区间更新，第3节给出补偿律及有限时域保证，第4节报告数值比较，第5节总结结果与适用条件。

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

接收端要判断附加修正能否降低当前估计误差，并在给定限幅内选择修正量。比较时，两种输出使用同一通信记录。对固定的真实攻击参数 $\theta=(k,b)$，记 $\hat{\boldsymbol{x}}_t^\theta=E_\theta[\boldsymbol{x}_t\mid\mathcal H_t]$，$\boldsymbol{\delta}_t=\hat{\boldsymbol{x}}_t-\hat{\boldsymbol{x}}_t^\theta$。真实参数对应的条件均值仅用于推导和离线评价。令 $J_t(\boldsymbol{\xi})=E_\theta[\|\boldsymbol{\xi}-\boldsymbol{x}_t\|_2^2\mid\mathcal H_t]$。后验残差的条件均值为零，平方项展开后有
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

本章与第 3 章按“偏差解耦—区间收紧—限幅补偿”展开。先将滤波偏差表示为未知幅值与已知单位响应的乘积，再在量测到达时筛选偏置幅值区间，最后由区间端点计算安全补偿量。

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

**提出方向。** 首次受影响量测相同的候选起点共用单位响应。量测到达时，以历史观测似然最大的网格候选提出方向 $\tilde{\boldsymbol d}$；尚未影响量测的起点与无偏置情形具有相同的当前偏差。

**检验方向。** 给定正数 $\zeta$，将投影不超过它的候选记为 $\mathcal B_\tau=\{(k,b): b\tilde{\boldsymbol d}^{\mathsf T}\boldsymbol H_{k,\tau}\le\zeta\}$。只有排除无偏差情形、至少一个候选与记录相容，且 $\sup_{(k,b)\in\mathcal B_\tau}\ell_{k,\tau}(b)<h_\tau$ 时，才接受该投影下界。检验遍及所有历史起点和完整连续幅值先验。分段上界的计算见附录 A.2 [29]。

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

当 $s_t>0$ 时，偏差范围内条件 MSE 改善量的下界为 $2\lambda_t s_t-\lambda_t^2\|\boldsymbol d\|_2^2$。该下界随步长先增大后减小，其最大值对应的无约束步长为 $\lambda_t^*=s_t/\|\boldsymbol d\|_2^2$。再考虑输出补偿的 $\ell_1$ 范数上限，得到
$$
\lambda_t=\min\!\left\{\frac{s_t}{\|\boldsymbol{d}\|_2^2},\frac{a_{\max}}{\|\boldsymbol{d}\|_1}\right\},\qquad \hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\lambda_t \boldsymbol{d} .\tag{8}
$$

按 $\ell_1$ 范数上限等比例缩放步长，不改变补偿方向，并使 $\lambda_t$ 不超过 $\lambda_t^*$，从而保留改善量下界随步长递增的性质。在真实偏差属于 $\mathcal D_t$ 且 $s_t>0$ 时，非零补偿严格降低当前条件 MSE。若没有已验证方向、没有保留的候选起点，或 $s_t\le0$，则令 $\boldsymbol{a}_t=\boldsymbol0$。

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

证明　由引理2，$\Pr_\theta(\mathcal E_\theta)\ge1-\varepsilon$。首次接受正下界时，无偏差情形已被排除。在 $\mathcal E_\theta$ 上，若存在真实攻击，它至少影响过一次触发量测，真实起点及其幅值因而进入首次初始化的候选范围。假设一次区间更新后真实参数仍被保留；下一次方向检验覆盖全部历史候选起点，所以真实参数仍满足新接受的约束，并在按式（6）更新后继续处于该起点的偏置幅值区间内。若没有接受新约束，则沿用原区间。由此归纳可知，在 $\mathcal E_\theta$ 上，每次补偿时真实状态估计偏差均属于当前偏差范围 $\mathcal D_t$。根据式（7），真实偏差在方向 $\boldsymbol d$ 上的投影不小于 $s_t$。又因式（8）给出 $\lambda_t\|\boldsymbol d\|_2^2\le s_t$，代入式（3）即得结论（2）。本时刻取零补偿时，补偿估计与标称估计相同，故结论（1）成立。若 $b=0$，真实偏差为零，事件 $\mathcal E_\theta$ 上不可能通过正下界检验，因此全时域内至少一次误补偿的概率至多为 $\varepsilon$。

**注3**　无攻击时，以至少 $1-\varepsilon$ 的概率全程保持标称输出。有攻击时，比较基准是同一受攻击记录下的标称估计。该保证针对给定历史观测序列的条件均方误差；一次仿真中的瞬时平方误差仍随随机后验残差波动。若状态分量量纲不同，可用预先确定的正对角尺度矩阵归一化状态与补偿量，再在归一化坐标下定义风险与限幅。

### 3.3　在线实现流程

**算法1　在线安全区间偏置补偿（SIBC）**

| 行 | 接收端运算 |
| --- | --- |
| 输入 | 当前时刻 $t$、触发指示 $\gamma_t$、先验量测预测 $\hat y_t^-$、触发时的接收量测 $z_t$、控制输入 $\boldsymbol u_t$、系统与触发参数、偏置先验范围、风险参数 $\varepsilon$、输出限幅 $a_{\max}$ |
| 输出 | 补偿估计 $\hat{\boldsymbol{x}}_t^{\mathrm{c}}$ |
| 初始化 | 给定标称初值，$E_{-1}=1$，$\boldsymbol H_{k,-1}=\boldsymbol 0$，$\boldsymbol d=\boldsymbol 0$，$\mathcal K=\varnothing$ |
| 1 | **for** $t=0,1,\ldots,T$ **do** |
| 2 | 　由标称滤波器读入当前观测，更新状态估计 $\hat{\boldsymbol x}_t$、滤波增益及 $\boldsymbol F_t$，允许本步补偿 |
| 3 | 　**if** $\gamma_t=1$ **then** 建立当前时刻对应的候选攻击起点 |
| 4 | 　按式（4）递推各候选起点的单位偏置响应 $\boldsymbol H_{k,t}$，更新历史观测似然与 $E_t$ |
| 5 | 　**if** $\gamma_t=1$ **then** |
| 6 | 　　由幅值网格上最大似然候选的非零偏差归一化得到 $\tilde{\boldsymbol d}$，并在完整偏置先验范围内检验正投影下界 $\zeta$ |
| 7 | 　　**if** 存在通过检验的正下界 $\zeta$，且无偏置情形已被排除 **then** |
| 8 | 　　　首次由全部历史起点的先验按式（6）更新；此后仅对 $\mathcal K$ 中的起点按式（6）更新区间 |
| 9 | 　　　若有可取幅值，保留这些起点和幅值，并令 $\boldsymbol d=\tilde{\boldsymbol d}$；否则保留原区间与方向，禁止本步补偿 |
| 10 | 　　**end if** |
| 11 | 　**end if** |
| 12 | 　置当前时刻补偿量 $\boldsymbol{a}_t=\boldsymbol 0$ |
| 13 | 　**if** 本步允许补偿、$\boldsymbol d\ne\boldsymbol 0$ 且 $\mathcal K\ne\varnothing$ **then** |
| 14 | 　　按式（7）计算当前估计偏差在补偿方向上的下界 $s_t$ |
| 15 | 　　**if** $s_t>0$ **then** |
| 16 | 　　　按式（8）计算限幅补偿量 $\boldsymbol{a}_t=\lambda_t\boldsymbol d$ |
| 17 | 　　**end if** |
| 18 | 　**end if** |
| 19 | 　输出补偿估计 $\hat{\boldsymbol x}_t^{\mathrm c}=\hat{\boldsymbol x}_t-\boldsymbol{a}_t$，并由标称估计计算下一时刻的先验量测预测 $\hat y_{t+1}^-$ |
| 20 | **end for** |

注：未得到新的有效正下界时，沿用已确认的补偿方向和偏置幅值区间。新约束与当前区间无公共幅值时，仅当前时刻取零补偿，并保留原区间供后续时刻使用。

接收端对各候选起点递推单位偏置响应，并共用标称滤波及其增益。量测到达时，依据触发与未触发记录检验补偿方向；只有检验通过才更新相应的偏置幅值区间。相邻两次成功更新之间继续使用已验证方向，并根据当前估计偏差范围逐时刻计算补偿量。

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

各方法使用相同的通信记录。NOM 为标称滤波。PC 将广义似然比与连续幅值最大似然点估计结合，在量测到达时重新判断是否补偿。用10000次独立正常仿真各自的全程最大统计量，分别标定 0.1% 与 1% 目标的门限 10.0020、7.1737。AF 联合估计状态与随机游走偏置，初始偏置均值和交叉协方差为零，初始偏置方差与增量方差均为 $10^{-4}\,\mathrm{cm}^2$。增量方差由独立开发样本选定。未触发时用 $[\boldsymbol C,0]$ 更新，触发时根据发送概率更新后验前两阶矩并作高斯矩匹配。PC 与 AF 均采用上述输出限幅。PC 与 SIBC 名称后的百分数分别表示经验误报目标和理论风险参数。

### 4.2　输出补偿过程与正常情形的影响

图2沿用已存档的正向大偏置首例（编号0，$\varepsilon=0.01$），用作机理示例，与独立确认集分开。等待期间接收端发布标称估计。首次确认方向后，即使未触发，偏置响应也会改变，补偿量随之调整。图2(d)将接收端依据区间算出的下界与离线利用真实参数计算的条件 MSE 改善量并列；(a)、(b)中的样本误差仍可波动。

![](figures/errors.png){width="6.10in"}

**图2　输出端偏置补偿过程及条件均方误差改善**
**Fig. 2　Output correction and conditional MSE improvement**
注：灰色背景为等待期，两条误差曲线间的填充为输出修正造成的差值。(c) 底部短线表示量测到达。

正常时，标称估计等于条件均值，调整造成的额外条件 MSE 就是 $\|\boldsymbol a_t\|_2^2$。表2分别列出曾发生调整的仿真数、全部正常仿真的平均每步额外损失和最大单步损失。AF 的持续调整来自其状态与偏置联合更新，属于输出差异。SIBC 与充分标定的 PC 在严格档均只有少数仿真启用。表1汇总全部样本的实际 MSE，先用表2考察调整本身造成的条件损失。

### 4.3　攻击期补偿风险与估计精度

**表2　正常输出调整与攻击期条件损失（全程）**
**Table 2　Output adjustments and conditional losses over the full horizon**

| 方法 | 正常调整数 | 正常平均额外 MSE | 正常最大损失 | 攻击单步增大数 | 攻击累计增大数 | 攻击最大损失 |
| --- | --- | --- | --- | --- | --- | --- |
| PC 0.1% | 1 | 3.9e-07 | 0.0349 | 191 | 22 | 0.3552 |
| PC 1% | 33 | 1.11e-05 | 0.0982 | 289 | 32 | 0.3552 |
| AF | 3000 | 0.000425 | 0.236 | 1931 | 100 | 1.0815 |
| SIBC 0.1% | 1 | 7.6e-11 | 2.18e-06 | 0 | 0 | 0.0000 |
| SIBC 1% | 7 | 3.43e-08 | 0.000444 | 0 | 0 | 0.0000 |

注：前三项按全部3000次正常仿真统计，后三项按全部2000次有偏置仿真统计。平均为每步每次仿真的均值，最大为单步最大值，损失单位为 cm²。

图3将每次攻击仿真的全程条件改善量相加，负值表示后续收益仍不足以抵消此前损失。PC 与 AF 的累计改善分布延伸到零的左侧；两档 SIBC 在这批样本中均未观察到单步或累计条件 MSE 增大。以 $(-\sum_t\Delta_t)_+$ 计入净损失并对全体攻击仿真取平均，1% 档 PC 和 AF 分别为 0.065 和 0.876 cm²。从未启用的仿真也以零改善计入分布。四种偏置的合并频数用于描述该批样本，定理1的概率则针对每个固定真实参数。

![](figures/gain.png){width="6.10in"}

**图3　攻击仿真全程累计条件 MSE 改善量的经验分布**
**Fig. 3　Empirical distributions of cumulative conditional MSE improvement**
注：每条曲线含四种攻击设置的全部2000次仿真。横轴采用关于零对称的对数刻度，零附近为线性刻度。

**表1　攻击后统计时段的平均估计误差**
**Table 1　Window MSE and reduction relative to NOM**

| 偏置/cm | NOM | PC 0.1% | PC 1% | AF | SIBC 0.1% | SIBC 1% |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 3.721 | 3.721 (-0.0017%) | 3.722 (-0.05%) | 3.767 (-1.25%) | 3.721 (-1.6e-05%) | 3.721 (-0.00052%) |
| +0.35 | 5.795 | 4.089 (29.44%) | 4.014 (30.73%) | 4.394 (24.17%) | 4.884 (15.73%) | 4.711 (18.71%) |
| −0.35 | 6.064 | 4.152 (31.53%) | 4.059 (33.07%) | 4.640 (23.49%) | 5.063 (16.50%) | 4.869 (19.70%) |
| +0.25 | 4.624 | 4.023 (13.00%) | 3.969 (14.17%) | 3.885 (15.98%) | 4.422 (4.37%) | 4.346 (6.02%) |
| −0.25 | 4.631 | 4.000 (13.63%) | 3.937 (14.98%) | 3.866 (16.52%) | 4.418 (4.61%) | 4.343 (6.22%) |

注：MSE 以 $10^{-2}$ cm² 计，括号内为相对 NOM 的降幅。每组含全部仿真，正常组采用相同窗口。

两种大偏置下，充分标定的 PC 平均 MSE 最低；两种中等偏置下，AF 最低。SIBC 的平均实际 MSE 均低于对应的标称估计，但等待方向确认使其平均降幅较小。表1的实际平方误差与表2的条件损失分别回答平均精度和补偿风险两个问题。

### 4.4　启用等待、标定需求与计算开销

图4以攻击起点为等待零点。对每个设置的全部500次仿真，首次启用绝对时刻为 $t_{\rm first}$，等待为 $t_{\rm first}-50$。横轴负值表示攻击前已调整。曲线首次达到50%处为总体中位等待，随访结束仍未达到时记为未达到。正向大偏置、1% 档的 PC 与 SIBC 总体中位等待分别为 75 和 198 步。AF 在攻击前即可调整，其首次非零输出没有攻击检测延迟的含义。

![](figures/wait.png){width="6.10in"}

**图4　攻击后首次启用的累计比例**
**Fig. 4　Cumulative activation from bias onset**
注：每个面板对应一种固定幅值，未启用的仿真始终计入分母。横虚线为50%。

**表3　标定需求及在线计算耗时**
**Table 3　Calibration requirements and online computation time**

| 方法 | 门限标定数 | 选参仿真数 | 全程均值/ms | 到达步均值/ms | 单步最大/ms |
| --- | --- | --- | --- | --- | --- |
| NOM | 0 | 0 | 8.261 | 0.014 | 0.500 |
| AF | 0 | 900 | 24.133 | 0.054 | 1.403 |
| PC 0.1% | 10000 | 0 | 17.139 | 0.100 | 1.190 |
| SIBC 0.1% | 0 | 0 | 27.692 | 0.276 | 18.745 |
| PC 1% | 10000 | 0 | 14.557 | 0.081 | 1.132 |
| SIBC 1% | 0 | 0 | 21.336 | 0.200 | 1.542 |

注：计时为50次单线程回放。PC 原始标定记录生成耗时未记录。AF 的开发仿真用于偏置方差选取；SIBC 门限直接由风险参数计算。

充分标定的 PC 直接估计偏置，启动较早；经验门限的尾部分位数随标定样本量变化。在已有的100次嵌套子集比较中，0.1% 档仅用100条标定记录时，正常全程调整比例的子集均值为 0.96%。AF 的开发样本用于选择偏置过程方差。SIBC 的解析检验门限无需正常样本经验标定。另在已完成的触发权重敏感性比较中，正向大偏置、严格档 SIBC 在窗口内已启用样本的中位等待，从 $Z=1$ 的 317 步降至 $Z=4$ 的 175 步。这个条件中位数与图4的全样本中位数使用不同分母。表3的成本来自单进程单线程完整在线入口，样本最大耗时不能推出未来的最坏耗时。

## 5　结论

SIBC 利用既有通信记录修正远端输出，保留标称滤波递推和触发规则。模型准确、事件可信且连续幅值检验有效时，对任一固定真实参数，以至少 $1-\varepsilon$ 的概率在有限时域内始终保留真实参数。在该事件上，非零补偿严格降低当前条件 MSE，正常时全程保持标称输出。双容液位数值模型中，区间补偿降低了攻击期平均估计误差，代价是较长的首次启用等待，平均精度仍落后于充分标定的 PC 或 AF。上述保证适用于触发后持续恒定偏置及同一记录下的估计输出。时变偏置、模型失配与闭环控制性能仍需另行研究。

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

对固定起点，$b=z_s-\hat y_s^-$ 意味着候选原始量测等于预测值，发送概率为零，与已经到达的量测矛盾。接近这一临界幅值时，对数似然比趋于 $-\infty$。由以上推导，相邻临界幅值之间的对数似然比严格凹，凹函数图像位于切线下方[29]。在各段中点作切线，用端点的切线值给出整段上界。若上界低于门限，整段可以排除。否则根据导数符号二分缩小需要检查的范围。在给定精度内仍无法排除的候选参数予以保留。

从可行网格候选的最小投影取得搜索上界，在零与该上界之间作整数二分，仅接受已通过连续检验的正投影下界。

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

**Abstract:**　Sparse event-triggered measurements may carry a constant post-trigger bias of unknown onset and magnitude. Correcting a remote estimate using a single poorly identified parameter can increase estimation error. Safe interval bias compensation (SIBC) preserves the nominal filter and trigger. The receiver uses trusted transmissions and non-transmissions to retain a magnitude interval for each candidate onset and sets the correction from the smallest projection of the possible estimation biases along a verified direction. Its threshold requires no empirical calibration on attack-free data. For each fixed true parameter, an accurate model, trusted event information and valid continuous-magnitude tests ensure simultaneous parameter coverage over a finite horizon with probability at least $1-\varepsilon$. On this event, conditional mean-square error (MSE) never exceeds the nominal value, and every nonzero correction strictly reduces it. In the two-tank numerical model at $\varepsilon=0.01$, window-averaged MSE over steps 50–561 decreased by 18.71% relative to the nominal estimate under a bias of $+0.35$ cm. Nonzero corrections occurred in 7 of 3,000 attack-free simulations over the full horizon. Verifying a direction delayed activation compared with empirically calibrated point compensation.

**Key words:**　stochastic event triggering; remote state estimation; constant bias; interval compensation; conditional mean-square error
