# 随机事件触发远程状态估计中基于幅值区间的恒定偏置补偿

**摘要：**　针对随机事件触发远程状态估计中已发送量测受到恒定偏置、偏置起点和幅值均未知的问题，提出一种基于幅值区间的输出补偿方法。接收端结合可信的发送与静默记录和已接收量测，在预设检验时刻收紧各候选起点对应的幅值区间。在相邻两次检验通过之间，接收端沿用已确定的方向，逐时刻由区间端点计算估计偏差的投影下界，并据此确定补偿步长。在给定模型及连续参数检验判定正确的条件下，对任一固定真参数，以至少 $1-\varepsilon$ 的概率，有限时域内每次非零补偿均降低当时的条件均方误差。双容液位数值算例中，正、负 0.35 cm 偏置下的窗口平均均方误差较标称估计分别降低 6.14% 和 7.20%。在两种符号、两档幅值的 2000 条偏置轨迹中，1191 条启用补偿，评价窗口内未观察到单步条件均方误差增大。

**关键词：**　随机事件触发；远程状态估计；恒定偏置；输出补偿；条件均方误差

**中图分类号：** TP273　　　　　　　　　**文献标志码：** A

## 0　引言

远程状态估计器利用传感器上传的量测重构过程状态。在随机事件触发机制下，量测偏离共享预测中心越远，发送概率越高，因而一次静默也能为状态估计提供信息。Han 等[1]给出了这类机制下的条件高斯滤波递推。与通过新息量化降低每次传输比特数的研究[2]相比，本文考虑由传感器选择发送时刻、接收端在发送时获得连续量测值的情形。

本文关注传感端完成触发判决后，已发送的量测在后续传输或转换环节叠加持续偏置的情形。接收端能核验各采样时刻的事件位和共享预测中心。由于量测传输稀疏，同一段记录可能同时支持多个偏置起点和幅值。这些参数对当前估计的影响各不相同。若直接按得分最高的一组参数修正输出，所得修正可能过大，甚至使当前条件均方误差增大。

恒定偏置滤波研究了状态与偏置的递推估计[3]。在数据篡改情形下，已有方法利用二值新息或攻击转移模型辨识参数并补偿估计[4–5]，分布式集合估计还可给出融合误差落入指定区域的概率界[6]。对于仅有一个量测通道的随机事件触发系统，本文关注另一个性能要求：当历史记录仍容许多种攻击解释时，接收端能否找到一个修正量，使这些解释下当前的条件均方误差均低于标称估计？

为此，本文先建立恒定偏置幅值到当前估计偏差的线性响应关系，再利用发送和静默的联合似然，在预设时刻验证偏差的方向约束，并将其保存为各候选起点的幅值区间。接收端沿最近一次检验通过的方向，逐时刻计算偏差投影下界和限幅步长。通过控制多次检验误排除真参数的概率，给出有限时域内逐时刻补偿的条件均方误差保证。液位算例进一步比较区间补偿、点补偿及增广滤波在平均估计精度、补偿等待和条件误差增大频次方面的差异。

## 1　系统与补偿目标

### 1.1　系统模型与随机事件触发

$\|\cdot\|_2$ 和 $\|\cdot\|_1$ 分别表示欧氏范数和 1 范数，$\mathbf1_{\{\cdot\}}$ 表示指示函数。考虑带已知输入的离散线性系统
$$
\begin{aligned}
x_{t+1}&=Ax_t+Bu_t+w_t,\\
y_t&=Cx_t+v_t .
\end{aligned}\tag{1}
$$
其中 $x_t\in\mathbb R^n$，$y_t$ 为标量量测。初态服从 $\mathcal N(m_0,P_0)$，过程噪声与量测噪声为相互独立的零均值高斯白噪声，协方差分别为 $Q\succeq0$ 和 $R>0$。初态、各噪声与触发随机数相互独立。共享预测中心为 $c_t=Cm_t^-+r_t$，其中 $r_t$ 为触发前双方已知且独立于当前噪声的参考偏移。给定量测和中心，发送概率为 $g(y_t-c_t)$，其中 $g(r)=1-\exp(-Zr^2/2)$，$Z>0$。

### 1.2　接收记录与标称滤波

设 $\gamma_t\in\{0,1\}$ 表示静默或发送。本文考虑 $b\in[-b_{\max},b_{\max}]$ 的未知恒定偏置。设 $k$ 为未知起点，$\beta_{k,t}=b\mathbf1_{\{t\ge k\}}$。仅在 $\gamma_t=1$ 时接收端获得 $z_t=y_t+\beta_{k,t}$。时序、事件位及共享中心可信，已发送量测可靠到达。接收记录 $\mathcal H_t$ 包括截至 $t$ 的事件位、中心和已接收量测。令 $\bar z_t$ 在发送时取 $z_t$、静默时取 $c_t$。从 $m_0^-=m_0$、$P_0^-=P_0$ 出发，标称支路按下式更新，其中 $\gamma=\gamma_t$：
$$
\begin{aligned}
S_t&=CP_t^-C^\top+R,\\
K_{\gamma,t}&=P_t^-C^\top/(S_t+(1-\gamma)/Z),\\
m_t^M&=m_t^-+K_{\gamma,t}(\bar z_t-Cm_t^-),\\
P_t^+&=(I-K_{\gamma,t}C)P_t^-,\\
m_{t+1}^-&=Am_t^M+Bu_t,\\
P_{t+1}^-&=AP_t^+A^\top+Q .
\end{aligned}\tag{2}
$$
接收端输出 $m_t^R=m_t^M-a_t$（图1）。共享预测中心由标称支路产生。各比较方法读取相同的事件与量测记录，输出修正量仅用于远程状态估计。

![图1　随机事件触发下的量测传输与接收端偏置补偿。Fig. 1　Measurement transmission and receiver-side bias compensation.](figures/system.png)

### 1.3　条件均方误差

对固定参数 $\theta=(k,b)$，记 $\mu_t^\theta=E_\theta[x_t\mid\mathcal H_t]$，$\delta_t=m_t^M-\mu_t^\theta$。接收端可以计算标称估计；真参数对应的条件均值仅用于分析和离线评价。以 $R_t(m)=E_\theta[\|m-x_t\|_2^2\mid\mathcal H_t]$ 表示给定接收记录时的估计风险。由于后验残差的条件均值为零，在同一记录上比较两个输出可得
$$
\begin{aligned}
\Delta_t&=R_t(m_t^M)-R_t(m_t^R)\\
&=2\delta_t^\top a_t-\|a_t\|_2^2 .
\end{aligned}\tag{3}
$$
因而，沿给定方向修正输出时，只需为当前条件估计偏差在该方向上的投影确定下界，即可计算满足幅值限制的补偿步长。单条轨迹上的实际平方误差还受随机后验残差影响，另在实验中统计。

## 2　偏置响应与输出补偿律

先假设已获得各候选起点的幅值范围，求取具有共同改善保证的输出修正。第 3 节再说明如何从接收记录获得这些范围。

### 2.1　单位幅值响应

**引理1**　在同一接收记录上，候选参数与标称支路具有相同的后验协方差。发送时，给定参数和载荷即确定原始量测，触发因子对状态为常数。静默时，对未发送量测积分，相当于以 $c_t$ 作虚拟量测，等效方差为 $R+1/Z$。两分支后验均保持高斯。

令 $F_t=(I-K_{\gamma_t,t}C)A$。从 $H_{k,-1}=0$ 出发，按
$$
 H_{k,t}=F_tH_{k,t-1}+\gamma_tK_{1,t}\mathbf1_{\{t\ge k\}}\tag{4}
$$
递推单位幅值响应。两条均值递推作差时共同输入抵消，由零初始差得 $\delta_t=bH_{k,t}$。因此，起点决定响应向量，幅值决定该向量的倍数。若两个起点对应同一首次受影响发送，则在相同历史上它们具有相同的单位响应。

### 2.2　由区间端点求投影下界

设最近一次检验通过的方向为 $d\ne0$，保留起点集合为 $\mathcal K$，各起点的幅值范围为 $[L_k,U_k]$。对于起点 $k$，当前偏差落在以 $L_kH_{k,t}$ 和 $U_kH_{k,t}$ 为端点的线段上。记 $q_{k,t}=d^\top H_{k,t}$，则
$$
s_t=\min_{k\in\mathcal K}\min\{L_kq_{k,t},U_kq_{k,t}\}.\tag{5}
$$
固定起点时，两端点中较小的一项处理幅值不确定性；再对起点取最小，使同一修正适用于所有保留起点。在相邻两次检验通过之间，接收端保持方向 $d$，以更新后的 $H_{k,t}$ 重新计算 $s_t$。静默时 $H_{k,t}=F_tH_{k,t-1}$，其在固定方向上的投影仍可能变化。

### 2.3　限幅补偿步长

取 $a_t=\lambda_t d$。当真参数受保留区间包含且 $s_t>0$ 时，条件 MSE 改善量下界为 $2\lambda_t s_t-\lambda_t^2\|d\|_2^2$。该二次式在 $\lambda_t=s_t/\|d\|_2^2$ 处达到最大。考虑输出限幅，取
$$
\lambda_t=\min\{s_t/\|d\|_2^2,\ a_{\max}/\|d\|_1\}.\tag{6}
$$
当没有有效方向、候选区间为空或投影下界非正时，接收端输出标称估计。下一节说明如何在预设时刻由接收记录确定方向和区间。

## 3　方向检验、区间更新与性能保证

### 3.1　联合似然与参数保留

以静默点的计数测度和发送载荷的勒贝格测度为共同支配测度。给定过去历史与当拍可信中心，令 $v_{\theta,t}=c_t-C\mu_t^{\theta,-}$，$e_{\theta,t}=z_t-\beta_{k,t}-c_t$，$\varphi_S$ 为方差 $S$ 的零均值高斯密度，$S_t$ 见式（2）。两分支的混合密度为
$$
\begin{aligned}
p_{\theta,t}(0)&=\frac{\exp[-v_{\theta,t}^2/(2(S_t+1/Z))]}{\sqrt{1+ZS_t}},\\
p_{\theta,t}(1,z_t)&=\varphi_{S_t}(e_{\theta,t}+v_{\theta,t})g(e_{\theta,t}).
\end{aligned}\tag{7}
$$
静默概率与发送密度的积分之和为 1。在预设检验时刻 $\tau$，设 $p_\theta^{(\tau)}$ 为历史记录在候选参数下的联合似然，$q^{(\tau)}$ 为同一记录的因果参考密度。保留满足 $p_\theta^{(\tau)}\ge\varepsilon q^{(\tau)}$ 的候选。参考预测递推和归一化证明见附录 A。

**引理2**　对任一固定真参数，各预设时刻同时保留该参数的概率至少为 $1-\varepsilon$。这类同时控制不同检验时刻错误的目标亦见文献[7]。证明　令 $D_\tau$ 为首次误排除该参数发生在预设检验时刻 $\tau$ 的事件。在 $D_\tau$ 上有 $p_\theta^{(\tau)}<\varepsilon q^{(\tau)}$。在共同支配测度下积分，得 $P_\theta(D_\tau)\le\varepsilon Q_{\mathrm{ref}}(D_\tau)$。由归一化参考预测连乘构造同一参考过程，各 $D_\tau$ 互斥，故求和得误排除概率至多为 $\varepsilon$。无攻击时的误补偿事件包含在真参数曾被误排除事件中，详见第 3.3 节。

### 3.2　连续投影检验与区间更新

在起点与幅值网格上选取似然得分最高的候选，以其非零偏差响应提出方向 $d$。对给定投影下限 $\zeta>0$，接收端检验低投影候选能否被观测记录全部排除。固定起点后，在各个受影响发送时刻对应的 $b=z_s-c_s$ 处分段。此处触发概率为零，意味着该幅值下量测恰在中心却发生了发送。各零点之间的对数似然严格凹（见附录 A），可用切线和端点给出段上界。

连续检验覆盖双侧先验内满足 $bd^\top H_{k,\tau}\le\zeta$ 的闭区间，分段包含其边界。以相对于无攻击的对数似然比计分，记相容性截止值为 $h_\tau=\log(\varepsilon q^{(\tau)}/p_0^{(\tau)})$。实现采用比较余量 $u=10^{-9}$：无攻击和无受影响发送的零响应类须满足 $0+u<h_\tau$，网格上至少一个见证得分须大于 $h_\tau+u$，且每一低投影片段的外侧数值上界加 $u$ 均须小于 $h_\tau$。双精度驻点求根绝对容差为 $10^{-14}$ cm。

通过检验后，对每个保留起点将原区间与 $\{b:bd^\top H_{k,\tau}\ge\zeta\}$ 取交，剔除空区间。所得闭区间保存历次通过的线性约束，仍可能包含未通过完整似然检验的幅值。

### 3.3　有限时域保证与算法

**定理1**　在给定模型和连续参数检验正确执行的条件下，对任一固定真参数和任意有限时域，以至少 $1-\varepsilon$ 的概率，该时域内各采样时刻均有 $R_t(m_t^R)\le R_t(m_t^M)$，且每个非零补偿使不等式严格成立。

证明　在引理2的共同保留事件上，真起点和真幅值满足历次通过的约束，因而真幅值始终位于该起点的区间内。由引理1与式（5），$d^\top\delta_t\ge s_t$。将式（6）代入式（3），非零补偿满足
$$
\Delta_t\ge 2\lambda_t s_t-\lambda_t^2\|d\|_2^2
\ge\lambda_t^2\|d\|_2^2>0 .
$$
无补偿时两输出相同。在共同保留事件上，$b=0$ 排除了正投影保证的可能，故监测时域内至少发生一次误补偿的概率至多为 $\varepsilon$。

**算法1**　（1） 每拍更新标称滤波、候选单位响应及似然。（2） 仅在预设时刻提出方向、执行连续检验、更新非空区间和最近通过的方向。（3） 每拍按当前响应与区间端点求 $s_t$ 并限幅。（4） 输出 $m_t^M-a_t$。

各档下限依次检验，每次通过即保存约束。若本次连续搜索未排除低投影候选或求解失败，当拍取零，旧约束可在下一拍继续使用。同拍较低档已通过时亦遵循这一规则。若没有提出方向或零响应类未通过预筛，本拍跳过连续搜索，依现有区间计算输出。

## 4　液位数值算例

### 4.1　液位模型与评价方法

采用反映双容液位耦合关系的二维离散线性模型，两个状态表示相对工作点的液位偏差，单位为 cm。传感器量测第一维液位，第二维液位通过动态耦合参与估计。模型参数按数值验证设定，采样周期为 1 s。取
$$
\begin{aligned}
 A&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\quad
 B=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix},\\
 C&=[1,0].
\end{aligned}
$$
该系统渐近稳定且可观。取 $Q=0.0025I$、$R=0.02$、$Z=2$、$m_0=0$、$P_0=0.25I$。已知输入每 60 拍在 $(0.15,0.05)^\top$ 和 $(0.08,0.05)^\top$ 之间切换。初始中心偏移为零，此后使用半宽约为 0.01163 cm 的独立均匀参考偏移。

每条轨迹包含 608 个采样时刻。正常工况生成 3000 条评价轨迹。偏置从第 50 拍开始，分别取 +0.35、−0.35、+0.25 和 −0.25 cm，每组 500 条。各偏置组采用相同的双侧幅值先验 $[-0.35,0.35]$ cm。取输出限幅 $a_{\max}=1$ cm、误排除概率上限 $\varepsilon=0.001$，在第 127、255、383 和 511 拍检验候选参数。最高得分为正且偏差向量无穷范数至少为 $10^{-14}$ 时，除以该范数、逐分量取至小数点后六位得到 $d$。三个试探投影下限按方向的 1 范数缩放，系数依次为 0.025、0.05 和 0.10 cm。

比较标称估计器（NOM）、经窗口标定的点补偿（PC）、考虑触发信息的增广偏置滤波（AF）和本文的区间补偿（SIBC）。PC 从同一候选网格选取得分最高的参数，得分超过 8.5905 时执行补偿。该门限由另行生成的 10000 条正常轨迹的窗口最高得分标定。AF 将偏置建模为随机游走，初始偏置方差和增量方差均取 $10^{-4}$；静默时用无偏置虚拟量测更新，发送时利用触发概率修正后验前两矩。三种修正方法采用相同的输出幅值上限。

评价窗口为 $\mathcal W=\{50,\ldots,561\}$。对每种方法，先对每条轨迹在窗口内的两维状态误差平方和取平均，再对组内全部轨迹求均值，得到表 1 的窗口平均 MSE。相对降幅由各方法与 NOM 的未舍入组均值计算。表 2 统计窗口内发生过非零修正、至少一次单步条件 MSE 增大或累计条件 MSE 增大的轨迹数。条件改善量由真参数及式（3）离线计算，数值退化判定容差按实现设为 $10^{-10}$。另在完整 608 拍上统计正常工况误补偿。正常组及正、负大偏置组的量测发送率分别为 4.11%、5.52%、5.58%。

### 4.2　单轨迹补偿与总体估计误差

图 2 比较同一发送记录上两种输出相对真实液位的有符号误差，时间轴覆盖全部 608 拍。

![图2　正向大偏置下首条轨迹的液位估计误差和输出补偿量。Fig. 2　Signed level errors and correction magnitude for the first positive large-bias run.](figures/errors.png)

图 2 取 +0.35 cm 组按原生成顺序排列的第一条轨迹。偏置自第 50 拍起作用于发送量测。在首次非零补偿之前，SIBC 与 NOM 输出相同，两种方法的液位误差曲线重合。第 256 拍，SIBC 首次输出非零补偿。此后两种估计在各液位分量上的差值等于相应的补偿分量。图 2(c) 给出了修正量随时间的变化；图 2(a)、(b) 中样本误差仍含随机波动。

![图3　正、负向大偏置下各方法的逐时刻平均平方估计误差。Fig. 3　Mean squared estimation errors under positive and negative large biases.](figures/mse.png)

图 3 分别给出正、负 0.35 cm 偏置下各方法的逐时刻平均平方误差。每一面板均纳入该组全部 500 条轨迹，包括至窗口末仍未启用 SIBC 的轨迹。各方法在完整窗口内的平均精度见表 1。

### 4.3　估计精度、启用比例与条件误差增大

表1　窗口平均 MSE（cm²）及相对 NOM 的降幅　Table 1　Window MSE and reduction relative to NOM

| 偏置 / cm | 轨迹数 | NOM | PC | AF | SIBC |
| --- | --- | --- | --- | --- | --- |
| 0 | 3000 | 0.03706 | 0.03706（−0.001%） | 0.03752（−1.25%） | 0.03706（0.00%） |
| +0.35 | 500 | 0.05992 | 0.04537（24.28%） | 0.04527（24.44%） | 0.05624（6.14%） |
| −0.35 | 500 | 0.05960 | 0.04475（24.91%） | 0.04390（26.34%） | 0.05530（7.20%） |
| +0.25 | 500 | 0.04670 | 0.04153（11.09%） | 0.03867（17.21%） | 0.04608（1.34%） |
| −0.25 | 500 | 0.04739 | 0.04199（11.39%） | 0.03923（17.22%） | 0.04678（1.28%） |

在 +0.35 cm 偏置下，SIBC 将窗口平均 MSE 从 0.05992 降至 0.05624 cm²。按轨迹配对，平均改善为 0.00368 cm²，双侧 95% 置信区间为 [0.00332, 0.00404] cm²。PC 和 AF 的相对降幅分别为 24.28% 和 24.44%，SIBC 为 6.14%。三者在该组 500 条轨迹中至少出现一次单步条件 MSE 增大的轨迹数分别为 32、463 和 0。SIBC 在其中 391 条轨迹上启用了补偿。负向大偏置下，SIBC 的窗口平均 MSE 降幅为 7.20%，500 条轨迹中有 383 条启用补偿。

表2　评价窗口内按轨迹计数的指标　Table 2　Trajectory counts within the evaluation window

| 窗口内指标 | 方法 | 正常（3000） | +0.35（500） | −0.35（500） | +0.25（500） | −0.25（500） |
| --- | --- | --- | --- | --- | --- | --- |
| 至少一次非零补偿 | PC | 2 | 500 | 497 | 497 | 493 |
|  | AF | 3000 | 500 | 500 | 500 | 500 |
|  | SIBC | 0 | 391 | 383 | 218 | 199 |
| 至少一次单步条件 MSE 增大 | PC | 2 | 32 | 24 | 17 | 12 |
|  | AF | 3000 | 463 | 464 | 447 | 460 |
|  | SIBC | 0 | 0 | 0 | 0 | 0 |
| 累计条件 MSE 增大 | PC | 2 | 24 | 18 | 15 | 11 |
|  | AF | 3000 | 42 | 30 | 10 | 10 |
|  | SIBC | 0 | 0 | 0 | 0 | 0 |

注：NOM 各项计数均为零。AF 的非零修正按同轨迹相对 NOM 的输出变化确定。

在已启用的正、负向大偏置轨迹中，SIBC 首次补偿等待时间的中位数均为 334 个采样周期，PC 均为 205 个采样周期。等待时间取首次非零拍减 50，第 50 拍启动计为零。偏置幅值减至 0.25 cm 后，SIBC 在正、负两组的启用率由 78.2%、76.6% 分别降至 43.6%、39.8%，相应的 MSE 降幅为 1.34%、1.28%。正、负中等偏置组中，已启用轨迹的中位等待分别为 334 和 462 个采样周期。

在 3000 条正常评价轨迹的完整记录上，SIBC 未发生非零补偿，PC 有 2 条发生非零补偿。SIBC 正常误补偿率的双侧 95% 精确二项置信区间上限约为 0.123%。在中等正偏置组的高精度参照检验中，有 1 条轨迹曾排除真参数；同组双精度补偿结果未观察到累计条件 MSE 增大。真参数保留是定理的充分条件，参数被排除与输出性能实际发生退化应分别统计。

### 4.4　在线计算开销

在 Intel Core Ultra 9 285H 上，对正、负大偏置组各 10 条完整轨迹进行单进程、单计算线程回放。计时从读取当前记录开始，至输出补偿估计结束，另计物理轨迹生成和离线评价。12080 个普通步的平均耗时与第 95 百分位耗时分别为 0.020 和 0.032 ms；80 个检验步对应为 2.33 和 11.93 ms，最大观测值为 15.32 ms，低于本算例 1 s 的采样周期。候选起点和似然分段数可能随记录增长，上述结果为样本计时。

## 5　结论

本文研究了随机触发判决后已发送量测受到未知恒定偏置时的输出补偿。接收端以可信事件记录和接收量测检验候选参数，按起点保存幅值区间。在相邻两次成功检验之间，通过更新单位响应即可重新计算当前投影下界和限幅补偿步长。在真参数同时保留且数值检验判定正确的条件下，每次非零补偿均降低当拍的条件 MSE。双容液位算例中，PC 和 AF 取得较大的平均 MSE 降幅；SIBC 在 2000 条偏置轨迹中启用 1191 条，评价窗口内未观察到单步或累计条件 MSE 增大。中等偏置下的启用率与平均改善幅度均低于大偏置工况。本文结论适用于可核验发送和静默、偏置在触发后注入且幅值保持恒定的情形。

### 附录 A　参考预测递推与分段凹性

令 $p_{0,t}$ 为无攻击预测分布，$p_{j,t}$ 为从初始时刻即受固定偏置影响的参考预测分布。取六个参考幅值 $\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}$。令 $\omega_{-1}=1$，$\omega_t=1/(t+2)$，$\eta_t=\omega_{t-1}-\omega_t$，$M_{j,-1}=0$，$E_{-1}=1$。对每个可能的当拍观测按下式递推：

$$
\begin{aligned}
 M_{j,t}&=(M_{j,t-1}+\eta_t)p_{j,t}/p_{0,t},\\
 E_t&=\omega_t+\tfrac16\sum_{j=1}^6M_{j,t},\qquad
 q_t=p_{0,t}E_t/E_{t-1}.
\end{aligned}
$$

在无攻击分布的支撑上，$q_t$ 是 $p_{0,t}$ 和各 $p_{j,t}$ 的非负混合。未归一化权重和为 $\omega_t+\frac16\sum_j(M_{j,t-1}+\eta_t)=E_{t-1}$。因此每一步均为归一化预测分布，其连乘即引理2中使用的参考路径密度；连续密度在单一触发零点上的取值不影响积分。

令 $h=Zr^2/2>0$，则
$$
(\log g)''(r)=Z\frac{e^h(1-2h)-1}{(e^h-1)^2}<0.
$$
分子中的 $e^h(1-2h)$ 从 1 起严格递减。加上高斯预测给出的凹二次项，得到第 3.2 节所用的分段严格凹性。

## 参考文献

[1] HAN D, MO Y, WU J, et al. Stochastic event-triggered sensor schedule for remote state estimation[J]. IEEE Transactions on Automatic Control, 2015, 60(10): 2661–2675. DOI: 10.1109/TAC.2015.2406975.

[2] 吴寒, 丁文杰, 杨文. 基于新息的网络化系统高效量化编码通信方法[J]. 华东理工大学学报（自然科学版）, 2026, 52(4): 543–552. DOI: 10.14135/j.cnki.1006-3080.20251214001.

[3] FRIEDLAND B. Treatment of bias in recursive filtering[J]. IEEE Transactions on Automatic Control, 1969, 14(4): 359–367. DOI: 10.1109/TAC.1969.1099223.

[4] LI M, HU Y, GUO J. State estimation for linear discrete-time systems with binary-valued quantized innovations against data tampering attacks[J]. Journal of the Franklin Institute, 2024, 361(8): 106817. DOI: 10.1016/j.jfranklin.2024.106817.

[5] LI M, XUE W, ZHAO Y, et al. Remote state estimation with quantized communication against Markov tampering attack[J]. IEEE Transactions on Signal and Information Processing over Networks, 2026, 12: 452–463. DOI: 10.1109/TSIPN.2026.3672342.

[6] CHEN K, SONG H, SHI P, et al. Probability-guaranteed distributed set-membership secure fusion estimation against nonlinear hybrid attacks[J]. IEEE Transactions on Automation Science and Engineering, 2025, 22: 5539–5550. DOI: 10.1109/TASE.2024.3424190.

[7] HOWARD S R, RAMDAS A, MCAULIFFE J, et al. Time-uniform, nonparametric, nonasymptotic confidence sequences[J]. The Annals of Statistics, 2021, 49(2): 1055–1080. DOI: 10.1214/20-AOS1991.

## Constant-Bias Compensation Using Magnitude Intervals in Stochastic Event-Triggered Remote State Estimation

**Abstract:**　A constant bias introduced after a transmission decision can affect remote state estimates even when the receiver knows which samples were transmitted. We consider a bias of unknown onset and magnitude. At prescribed test times, the receiver combines the transmission and silence record with the received measurements to tighten a bias-magnitude interval for each candidate onset. Between successful tests, it retains the accepted direction and uses the interval endpoints to update a lower bound on the projection of the estimation bias at each sample. The bound determines the correction step. Under the assumed model and correct continuous-parameter tests, for each fixed true parameter, every nonzero correction over a finite horizon reduces the current conditional mean-square error with probability at least $1-\varepsilon$ jointly over the horizon. In a two-tank numerical example, the mean squared error over the evaluation window decreased by 6.14% and 7.20% relative to the nominal estimator for biases of +0.35 cm and −0.35 cm, respectively. Of 2,000 biased runs at two magnitudes and both signs, 1,191 used a correction, and none exhibited a one-step increase in conditional mean-square error within the evaluation window.

**Key words:**　stochastic event triggering; remote state estimation; constant bias; output compensation; conditional mean-square error
