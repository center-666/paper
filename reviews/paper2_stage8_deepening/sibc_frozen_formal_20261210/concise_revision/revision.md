# 随机事件触发远程估计的区间偏置补偿

**摘要：**　针对随机事件触发后量测载荷受到未知恒定偏置的问题，提出一种区间偏置补偿方法。接收端利用可信发送与静默记录约束各候选起点的偏置幅值，再由单位偏置响应计算估计偏差的投影下界，确定补偿步长。在给定模型下，证明有限时域内条件均方误差不增加的概率保证。二维耦合液位数值例中，正、负强偏置下窗口平均均方误差较标称估计分别降低6.14%和7.20%，中等偏置下降幅为1.34%和1.28%。强偏置下，已启用补偿轨迹的中位等待均为334个采样周期，校准点补偿为205个周期。风险约束降低了估计精度收益，也减少了条件误差增大的情形。

**关键词：**　随机事件触发；远程状态估计；偏置攻击；偏置补偿；条件均方误差

**中图分类号：** TP273　　　　　　　　　**文献标志码：** A

## 0　引言

远程估计器根据传感器上传的量测重构过程状态。随机事件触发器使偏离预测中心较远的量测更可能发送；一次静默也因此提供了状态信息。Han等[1]给出了此类触发器的条件高斯滤波递推。量化新息编码则从载荷表示入手降低通信负载[2]。本文考虑连续量测与随机静默并存的情形，关注触发判决完成后、到达接收端的量测带有持续偏置时如何补偿。

Friedland[3]研究了递归滤波中状态与恒定偏置的估计。针对篡改量化量测，已有方法利用二值新息[4]或攻击转移模型[5]辨识参数并补偿估计。分布式集合估计还可约束融合误差落入指定椭球的概率[7]。本文考察单节点补偿相对标称估计的条件风险：在起点和幅值尚未辨明、多个解释都符合接收记录时，按某个点估计补偿，是否会使其他解释下的估计误差增大？

为此，本文保留各候选起点对应的幅值区间。首先建立幅值到当前状态估计偏差的线性递推关系；其次利用发送与静默的联合分布约束攻击参数，并控制多次检验中误排除真参数的概率[6]；最后由区间端点确定当前可用的补偿量。两次成功检验之间只固定方向，每个时刻均根据新的估计偏差重新确定步长。

## 1　问题描述与补偿目标

### 1.1　系统模型与随机事件触发

考虑带已知输入的离散线性系统
$$
\begin{aligned}
 x_{t+1}&=Ax_t+Bu_t+w_t,\\
 y_t&=Cx_t+v_t.\end{aligned}\tag{1}
$$
其中 $x_t\in\mathbb R^n$，$y_t$ 为标量，$C$ 为行向量。初态服从 $\mathcal N(m_0,P_0)$，过程噪声和量测噪声为相互独立的零均值高斯白噪声，协方差分别为 $Q\succeq0$ 和 $R>0$；各噪声与初态、触发随机数独立。给定当拍量测及共享预测中心 $c_t$，发送概率为 $g(y_t-c_t)$，其中 $g(r)=1-\exp(-Zr^2/2)$，$Z>0$。中心 $c_t=Cm_t^-+r_t$ 在触发前已知；$r_t$ 为收发两端共享的参考偏移，与当前噪声独立。

### 1.2　偏置攻击与输出补偿

设 $\theta=(k,b)$，其中 $k$ 为未知起点，$b\in[-b_{\max},b_{\max}]$ 为未知常值。传感端先依据原始量测产生发送位 $\gamma_t$。若发送，接收端取得 $z_t=y_t+\beta_{k,t}$，其中 $\beta_{k,t}=b\,\mathbf1_{\{t\ge k\}}$；若静默，无载荷。记 $\mathcal H_t$ 为截至 $t$ 的事件位、中心和已接收载荷，已知控制输入隐含于条件中。模型要求时序、发送位和中心可信，已发送载荷可靠到达。例如，接收端可读取可信时隙记录，而持续偏移发生在触发之后的量测转换环节。缺包与真实静默必须可区分。中心的可信性指双方对其取值一致；此前的受污染载荷仍可通过标称滤波影响其数值。

标称估计 $m_t^M$ 按无攻击模型处理同一记录。令 $\bar z_t=z_t$（发送）或 $c_t$（静默）。初始化 $m_0^-=m_0,\ P_0^-=P_0$，每步计算
$$
\begin{aligned}
 S_t&=CP_t^-C^\top+R,\\
 K_{\gamma,t}&=P_t^-C^\top/(S_t+(1-\gamma)/Z),\\
 m_t^M&=m_t^-+K_{\gamma,t}(\bar z_t-Cm_t^-),\\
 P_t^+&=(I-K_{\gamma,t}C)P_t^-,\\
 m_{t+1}^-&=Am_t^M+Bu_t,\quad
 P_{t+1}^-=AP_t^+A^\top+Q.\end{aligned}\tag{2}
$$
此处 $\gamma=\gamma_t$。远端输出 $m_t^R=m_t^M-a_t$；接收端单独计算的补偿量 $a_t$ 不进入下一次中心预测，以维持双端中心同步（图1）。

![图1　随机触发、载荷偏置与输出端补偿。Fig. 1　Event generation, payload bias and output correction.](figures/system.png)

### 1.3　条件均方误差

同一历史下，记 $\mu_t^\theta=\mathrm E_\theta[x_t\mid\mathcal H_t]$ 为已知真参数时的后验均值，仅用于推导和离线评价。令 $\delta_t=m_t^M-\mu_t^\theta$。用 $\mathcal R_t(m)=\mathrm E_\theta[\|x_t-m\|_2^2\mid\mathcal H_t]$ 比较两个输出。由于后验残差的条件均值为零，条件协方差迹在作差时抵消，得到
$$
 \Delta_t=\mathcal R_t(m_t^M)-\mathcal R_t(m_t^R)
          =2\delta_t^\top a_t-\|a_t\|_2^2. \tag{3}
$$
沿一个候选方向补偿，只需获得估计偏差在该方向的投影下界即可选择步长。单条轨迹的实际平方误差差值还含有后验残差的随机交叉项。

## 2　偏置影响分析与参数区间

### 2.1　估计偏差的递推关系

**引理1（单位偏置响应）**　在同一观测历史和事件分支下，每个候选参数与标称估计具有相同的后验协方差。令 $H_{k,-1}=0$，则
$$
\begin{aligned}
 F_t&=(I-K_{\gamma,t}C)A,\\
 H_{k,t}&=F_tH_{k,t-1}+\gamma_t K_{1,t}\mathbf1_{\{t\ge k\}},\\
 \delta_t&=bH_{k,t}.\end{aligned}\tag{4}
$$
证明　发送时，给定载荷与候选参数便确定了原始量测，触发因子与状态无关。静默时，对未发送量测积分，相当于以中心作虚拟量测、以 $R+1/Z$ 作噪声方差。两分支各自保持高斯。将真参数与标称滤波的预测及更新相减，共同输入 $Bu_t$ 抵消，由零初始差递推即得式（4）。具有同一首次受影响发送的起点可共用一个响应。

### 2.2　利用通信记录约束攻击参数

对每个候选参数，接收端需要同时评价静默的概率与收到某一载荷的密度。令 $v_{\theta,t}=c_t-C\mu_t^{\theta,-}$，$e_{\theta,t}=z_t-\beta_{k,t}-c_t$，$\varphi_S$ 为方差 $S$ 的零均值高斯密度。给定过去历史及当拍中心，
$$
\begin{aligned}
 p_{\theta,t}(0)&=\frac{\exp[-v_{\theta,t}^2/(2(S_t+1/Z))]}
                            {\sqrt{1+ZS_t}},\\
 p_{\theta,t}(1,z_t)&=\varphi_{S_t}(e_{\theta,t}+v_{\theta,t})g(e_{\theta,t}).\end{aligned}\tag{5}
$$
发送密度对载荷的积分与静默概率之和为1。以 $p_\theta^{(t)}$ 表示截至 $t$ 的观测似然，以 $q^{(t)}$ 表示从既有信息构造的归一化参考分布的路径密度。给定 $0<\varepsilon<1$，保留集合 $\mathcal C_t=\{\theta:p_\theta^{(t)}\ge\varepsilon q^{(t)}\}$；具体参考预测见文末附录。

**引理2（多次检验中的参数保留）**　对任意固定真参数，在所有预设检验时刻均保留该参数的概率至少为 $1-\varepsilon$。证明　令 $D_t$ 为真参数在第 $t$ 个采样时刻首次被排除的事件。在此事件上 $p_\theta^{(t)}<\varepsilon q^{(t)}$。对共同支配测度积分，得到 $P_\theta(D_t)\le\varepsilon Q_{\mathrm{ref}}(D_t)$。各首次排除事件互斥，求和即得总误排除概率至多 $\varepsilon$。

### 2.3　连续幅值检验与区间更新

在检验时刻 $\tau$，用双侧幅值网格和各候选起点寻找得分最高的参数，由其偏差向量提出方向 $d$。对于给定 $\zeta>0$，检验所有满足 $b\,d^\top H_{k,\tau}\le\zeta$ 的候选能否按式（5）排除。还须有似然超过截止值的相容见证。无攻击与尚无受影响发送的起点均属于零响应类，首次接受正下界前也必须排除。

对固定起点，关于幅值的对数似然比由一个凹二次项和若干 $\log g(z_s-c_s-b)$ 项组成。后者在 $b=z_s-c_s$ 处趋于负无穷。令 $h=Zr^2/2>0$，有 $(\log g)''(r)=Z[e^h(1-2h)-1]/(e^h-1)^2<0$。以这些零点分段后，可用切线给出每段最大值的上界；必要时结合导数符号及驻点求根收紧上界。各段上界都低于截止值并有相容见证时，才接受 $b\,d^\top H_{k,\tau}\ge\zeta$。幅值网格只用于提出候选方向和见证。

对每个起点，将已有区间与这个线性不等式取交。系数为正时收紧下端点，为负时收紧上端点；系数为零或交集为空时剔除该起点。首次成功后，未来才开始的偏置已被排除。保留区间是各次检验累积约束的外包，可以包含尚未排除的额外参数。

## 3　区间补偿及其性能

**主定理（有限时域的条件均方误差）**　在上述模型及正确执行连续参数检验的条件下，对任意有限时域和固定真参数，以至少 $1-\varepsilon$ 的概率，每个采样时刻的补偿估计均满足 $\mathcal R_t(m_t^R)\le\mathcal R_t(m_t^M)$，且每个非零补偿严格改善条件均方误差。

证明　取引理2的共同保留事件。令 $d$ 为最近一次检验通过的方向，$[L_k,U_k]$ 为起点 $k$ 的保留区间。令
$$
\begin{aligned}
 q_k&=d^\top H_{k,t},\qquad
 s_t=\min_k\min\{L_kq_k,U_kq_k\},\\
 \lambda_t&=\min\{s_t/\|d\|_2^2,\ a_{\max}/\|d\|_1\},\quad
 a_t=\lambda_t d.\end{aligned}\tag{6}
$$
式（6）仅在有非空候选区间、$d\ne0$ 且 $s_t>0$ 时使用，其余情况取零补偿。真参数始终位于其对应区间，故 $\delta_t^\top d\ge s_t$。代入式（3）有
$$
 \Delta_t\ge 2\lambda_t s_t-\lambda_t^2\|d\|_2^2
        \ge\lambda_t^2\|d\|_2^2. \tag{7}
$$
步长同时保证 $\|a_t\|_1\le a_{\max}$，结论成立。正常工况下零偏置属于共同保留集合，不能通过正投影检验，故整个时域曾经误补偿的概率至多 $\varepsilon$。

**在线实施。**（1）读取发送位、中心及已发送载荷，更新标称滤波器、各起点响应和似然。（2）在预设时刻提出方向并依次检验三个正下限，保留最近通过的约束。（3）在检验间隔内保持方向，发送和静默时均更新式（4）与式（6）。（4）输出 $m_t^M-a_t$。双精度实现采用分段切线上界，求根绝对容差为 $10^{-14}$ cm，对数似然比较余量为 $10^{-9}$。若连续搜索未能排除低投影候选或求解失败，当时刻取零补偿，已通过的约束可在下一时刻继续使用。上述概率结论针对数学模型与正确的检验判定。

## 4　仿真验证

### 4.1　模型与评价方法

采用反映双容液位耦合结构的二维线性数值例，两状态为相对工作点的液位偏差，单位 cm。矩阵按数值验证设定，未作实物辨识。采样周期为1 s，
$$
 A=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\quad
 B=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
$$
取 $C=[1,0]$，$Q=0.0025I$，$R=0.02$，$Z=2$，$m_0=0$，$P_0=0.25I$。输入每60步在 $(0.15,0.05)^\top$ 与 $(0.08,0.05)^\top$ 之间切换。初始中心偏移为零，随后采用独立均匀参考偏移，半宽约0.01163 cm。取 $b_{\max}=0.35$ cm，$a_{\max}=1$ cm，$\varepsilon=0.001$。参数检验在 $t=127,255,383,511$ 进行，投影下限依次取 $\|d\|_1$ 的0.025、0.05和0.10倍（cm）。

比较标称估计器（NOM）、窗口校准的点补偿（PC）、事件适配的增广偏置滤波（AF）和所提区间偏置补偿（SIBC）。PC在相同网格中选择最高分，超过门限8.5905才补偿；该门限取自另行生成的10000条正常轨迹的窗口最高得分。AF采用随机游走偏置，初始偏置及每步增量方差均为 $10^{-4}$；静默时更新无偏置虚拟量测，发送时用触发因子修正后验前两矩。三种补偿采用同一幅值上限。

每条轨迹含608个采样时刻。偏置于 $t=50$ 开始，评价窗口为 $50\le t\le561$。表1的MSE先按轨迹在窗口内平均状态平方误差之和，再对全部轨迹取平均；降幅按两种方法的组均值计算。表2分别统计窗口内至少一次补偿、至少一次单步条件退化及累计条件退化的轨迹数。条件改善采用式（3）离线计算，退化判定容差为 $10^{-10}$。正常误补偿另按完整608步统计。

### 4.2　估计精度与补偿风险

表1　不同偏置下的窗口MSE与相对降幅　Table 1　Window MSE and reduction relative to NOM

| 偏置/cm | 轨迹数 | NOM | PC | AF | SIBC |
|---|---:|---:|---:|---:|---:|
| 0 | 3000 | 0.03706 | 0.03706 (-0.001) | 0.03752 (-1.252) | 0.03706 (0.000) |
| +0.35 | 500 | 0.05992 | 0.04537 (24.284) | 0.04527 (24.441) | 0.05624 (6.143) |
| −0.35 | 500 | 0.05960 | 0.04475 (24.908) | 0.04390 (26.341) | 0.05530 (7.203) |
| +0.25 | 500 | 0.04670 | 0.04153 (11.087) | 0.03867 (17.210) | 0.04608 (1.339) |
| −0.25 | 500 | 0.04739 | 0.04199 (11.393) | 0.03923 (17.225) | 0.04678 (1.284) |

表中MSE单位为 cm²，括号内为相对NOM降幅（%）；负值表示平均误差增大。

强正偏置下，SIBC相对NOM的配对平均MSE改善为0.00368 cm²，轨迹配对双侧95%区间为[0.00332, 0.00404] cm²。PC在正负强偏置下的平均降幅分别为24.28%和24.91%。图2显示同一液位轨迹在稀疏发送下的误差变化；图3按各符号全部500条轨迹给出逐时平均结果。

![图2　正偏置首条轨迹的两状态估计误差（估计值减真实值）。实竖线为偏置起点，点线为四次检验，三角标记为SIBC首次补偿，底部短线为发送。Fig. 2　Component errors, transmissions, tests and first correction.](figures/errors.png)

![图3　正、负强偏置下逐时刻平均MSE，每个面板含500条轨迹及全部未启用补偿的样本，纵轴同尺度。Fig. 3　Mean squared errors under positive and negative biases.](figures/mse.png)

表2　评价窗口内补偿启用与条件误差退化　Table 2　Correction activation and conditional MSE deterioration

| 偏置/cm | 轨迹数 | NOM | PC | AF | SIBC |
|---|---:|---:|---:|---:|---:|
| 0 | 3000 | 0 / 0 / 0 | 2 / 2 / 2 | 3000 / 3000 / 3000 | 0 / 0 / 0 |
| +0.35 | 500 | 0 / 0 / 0 | 500 / 32 / 24 | 500 / 463 / 42 | 391 / 0 / 0 |
| −0.35 | 500 | 0 / 0 / 0 | 497 / 24 / 18 | 500 / 464 / 30 | 383 / 0 / 0 |
| +0.25 | 500 | 0 / 0 / 0 | 497 / 17 / 15 | 500 / 447 / 10 | 218 / 0 / 0 |
| −0.25 | 500 | 0 / 0 / 0 | 493 / 12 / 11 | 500 / 460 / 10 | 199 / 0 / 0 |

每格依次为至少一次非零补偿、至少一次单步条件退化、累计条件退化的轨迹数，分母见第二列。三项分别统计，同一轨迹可同时计入多项。

正、负强偏置下，PC分别有24和18条轨迹累计条件MSE增大；正强档最差轨迹的累计条件改善为-27.268 cm²。SIBC在这两组分别有391和383条轨迹启用补偿，均未观察到单步或累计条件退化。中等偏置下，激活比例降至218/500和199/500。已激活轨迹中，正、负中档的首次等待中位数分别为334和462个采样周期。

正常组608步内，SIBC误补偿为0/3000，双侧95%精确二项区间上限为0.123%；PC为2/3000。正常组实际发送率为4.11%，正负强档分别为5.52%和5.58%。这些比例仅统计量测上传。参数保留与补偿风险可分别核验：同批中正偏置历史的高精度参照检验曾有1/500条轨迹排除真参数，该组双精度补偿的累计条件退化为0/500。

### 4.3　计算开销

在Intel Core Ultra 9 285H上，对正负强档各10条完整轨迹进行单进程、单计算线程回放。计时覆盖读取当前记录至输出补偿估计，物理轨迹生成与离线评分另计。12080个普通步的平均、P95耗时为0.020、0.032 ms；80个检验步为2.33、11.93 ms，观测最大值为15.32 ms。该样本的检验耗时低于1 s采样周期。随发送次数增长，待检验起点和似然分段均可增加，以上实测值无法给出最坏执行时间。

## 5　结论

按候选起点保留恒定幅值，使接收端在两次成功检验之间仍能更新偏差下界。对符合模型且同时保留真参数的历史，正下界给出严格降低当前条件均方误差的补偿步长。液位数值例中，点补偿的平均估计精度较高；区间补偿等待更长，但在两档偏置样本中均未观察到条件退化。中等偏置下启用率与实际降损同步下降。保证依赖可信事件、触发后恒定偏置及连续检验的正确执行；触发前污染、偏置漂移和丢包需要各自的观测模型。

### 附录　参考预测分布

令 $p_{0,t}$ 为无攻击预测分布，$p_{j,t}$ 为从初始时刻即受固定偏置影响的参考预测分布。取六个参考幅值 $\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}$。令 $\omega_{-1}=1$，$\omega_t=1/(t+2)$，$\eta_t=\omega_{t-1}-\omega_t$，$M_{j,-1}=0$，$E_{-1}=1$。对每个可能的当拍观测按下式递推：

$$
\begin{aligned}
 M_{j,t}&=(M_{j,t-1}+\eta_t)p_{j,t}/p_{0,t},\\
 E_t&=\omega_t+\tfrac16\sum_{j=1}^6M_{j,t},\qquad
 q_t=p_{0,t}E_t/E_{t-1}.
\end{aligned}
$$

在无攻击分布的支撑上，$q_t$ 是 $p_{0,t}$ 和各 $p_{j,t}$ 的非负混合。未归一化权重和为 $\omega_t+\frac16\sum_j(M_{j,t-1}+\eta_t)=E_{t-1}$。因此每一步均为归一化预测分布，其连乘即引理2中使用的参考路径密度；连续密度在单一触发零点上的取值不影响积分。

## 参考文献

[1] HAN D, MO Y, WU J, et al. Stochastic event-triggered sensor schedule for remote state estimation[J]. IEEE Transactions on Automatic Control, 2015, 60(10): 2661–2675. DOI: 10.1109/TAC.2015.2406975.

[2] 吴寒, 丁文杰, 杨文. 基于新息的网络化系统高效量化编码通信方法[J]. 华东理工大学学报（自然科学版）, 2026, 52(4): 543–552. DOI: 10.14135/j.cnki.1006-3080.20251214001.

[3] FRIEDLAND B. Treatment of bias in recursive filtering[J]. IEEE Transactions on Automatic Control, 1969, 14(4): 359–367. DOI: 10.1109/TAC.1969.1099223.

[4] LI M, HU Y, GUO J. State estimation for linear discrete-time systems with binary-valued quantized innovations against data tampering attacks[J]. Journal of the Franklin Institute, 2024, 361(8): 106817. DOI: 10.1016/j.jfranklin.2024.106817.

[5] LI M, XUE W, ZHAO Y, et al. Remote state estimation with quantized communication against Markov tampering attack[J]. IEEE Transactions on Signal and Information Processing over Networks, 2026, 12: 452–463. DOI: 10.1109/TSIPN.2026.3672342.

[6] HOWARD S R, RAMDAS A, MCAULIFFE J, et al. Time-uniform, nonparametric, nonasymptotic confidence sequences[J]. The Annals of Statistics, 2021, 49(2): 1055–1080. DOI: 10.1214/20-AOS1991.

[7] CHEN K, SONG H, SHI P, et al. Probability-guaranteed distributed set-membership secure fusion estimation against nonlinear hybrid attacks[J]. IEEE Transactions on Automation Science and Engineering, 2025, 22: 5539–5550. DOI: 10.1109/TASE.2024.3424190.

## Interval Bias Compensation for Stochastic Event-Triggered Remote Estimation

**Abstract:**　A persistent bias in transmitted measurements can have an unknown onset and sign. We use trusted transmission and silence records to constrain the bias separately for each candidate onset. The interval endpoints and the unit bias response give a lower bound on the projection of the current estimation error, which determines the correction step. Under the stated model, simultaneous retention of the true parameter yields a finite-horizon probability bound for non-increasing conditional mean-square error. In a two-state coupled tank simulation, interval compensation reduced mean squared error by 6.14% and 7.20% for large positive and negative biases, and by 1.34% and 1.28% for moderate biases. For large biases of either sign, the median delay among activated runs was 334 sampling periods, compared with 205 for calibrated point compensation.

**Key words:**　stochastic event triggering; remote state estimation; bias attack; bias compensation; conditional mean-square error
