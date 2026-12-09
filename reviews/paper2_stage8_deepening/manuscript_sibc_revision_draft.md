# 随机事件触发远程状态估计的安全区间偏置补偿方法

**摘要：** 针对随机事件触发远程状态估计中上行量测受到恒定偏置攻击的问题，提出一种安全区间偏置补偿方法。接收端利用可信事件信息与接收量测构造攻击参数相容集，并根据标称估计偏差对攻击幅值的线性响应检验候选补偿方向。在预设更新时刻，将通过检验的方向约束转化为各候选起点的偏置幅值区间。在每个采样时刻，利用区间端点计算偏差投影下界，并据此确定满足幅值约束的输出补偿量。理论分析表明，在真参数于全部预设更新时刻均被相容集覆盖的事件上，每个非零补偿均严格降低当前时刻的条件均方估计误差。二维线性离散系统的仿真结果及定量结论待实验完成后补充。

**关键词：** 随机事件触发；远程状态估计；偏置攻击；幅值区间；均方估计误差

工业信息物理系统将现场感知、网络通信、计算与控制结合，广泛应用于流程工业、能源系统和网络化装备。远程状态估计为状态监测、故障诊断和控制决策提供信息。受带宽和能耗约束，传感器通常不能在每个采样时刻上传量测。随机事件触发机制根据当前量测与共享预测中心之间的偏差决定是否发送数据，在减少通信的同时可保持适于递推计算的条件高斯结构[1]。相关研究已将随机触发方法扩展到多传感器调度、量化通信及非线性估计[2–5]。

网络传输也使远程估计面临数据篡改。已有工作研究了随机事件触发系统中的隐蔽攻击及其检测[6–14]，并通过偏置辨识、量测认证和冗余信息改善攻击下的估计性能[15–26]。在单传感器场景中，接收端能够获得的量测较为稀疏。若攻击在事件触发检验之后注入上行量测，可信事件位与受污染量测需要共同用于判断攻击参数。

单一参数估计可以给出当前偏差的一个候选值，但有限观测信息可能同时与多个攻击起点和偏置幅值相容。当真实参数偏离点估计时，直接按该候选值补偿可能增大估计误差。为控制逐时刻补偿风险，需要同时考虑所有尚未被观测信息排除的参数，并在两次参数检验之间持续利用已获得的约束。

本文提出安全区间偏置补偿方法（safe interval bias compensation，SIBC）。该方法利用因果混合似然比构造相容参数集，从候选偏差方向出发，通过连续幅值检验认证正投影约束，并将约束反演为各候选起点的偏置幅值区间。区间和单位偏置响应共同给出当前时刻的投影下界，进而确定带输出限幅的补偿量。补偿仅作用于接收端输出，标称滤波器和共享预测中心按原递推运行。

## 1　问题描述

### 1.1　系统模型与事件触发估计

考虑单输出线性离散系统

$$
\begin{aligned}
\boldsymbol x_{t+1}&=\boldsymbol A\boldsymbol x_t+\boldsymbol B\boldsymbol u_t+\boldsymbol w_t,\\
y_t&=\boldsymbol C\boldsymbol x_t+v_t,
\end{aligned}\tag{1}
$$

其中 $\boldsymbol x_t\in\mathbb R^n$、$\boldsymbol u_t\in\mathbb R^p$、$y_t\in\mathbb R$，矩阵 $\boldsymbol A$、$\boldsymbol B$ 和 $\boldsymbol C$ 已知，控制输入为收发两端已知量。设初态服从 $\mathcal N(\boldsymbol m_0,\boldsymbol P_0)$，过程噪声和量测噪声分别为零均值高斯白噪声，协方差为 $\boldsymbol Q\succeq0$ 和 $R>0$。初态、两种噪声及触发随机数相互独立，且 $(\boldsymbol A,\boldsymbol C)$ 可观。

传感端和接收端使用共享预测中心 $c_t=\boldsymbol C\boldsymbol m_t^-+r_t$，其中 $r_t$ 为触发前双方已知的参考偏移。给定当前量测，传感端以概率

$$
g(y_t-c_t)=1-\exp\!\left[-\frac Z2(y_t-c_t)^2\right],\qquad Z>0
\tag{2}
$$

发送数据。记事件位 $\gamma_t=1$ 表示发送，$\gamma_t=0$ 表示静默。

标称卡尔曼滤波器（NOM）以 $(\boldsymbol m_0^-,\boldsymbol P_0^-)=(\boldsymbol m_0,\boldsymbol P_0)$ 初始化。令 $R_1=R$、$R_0=R+Z^{-1}$，并令发送时的等效量测为 $\bar z_t=z_t$、静默时为 $\bar z_t=c_t$。标称递推为

$$
\begin{aligned}
\boldsymbol m_t^-&=\boldsymbol A\boldsymbol m_{t-1}^M+\boldsymbol B\boldsymbol u_{t-1},\\
\boldsymbol P_t^-&=\boldsymbol A\boldsymbol P_{t-1}^+\boldsymbol A^{\mathsf T}+\boldsymbol Q,\\
\boldsymbol K_{\gamma_t,t}&=\boldsymbol P_t^-\boldsymbol C^{\mathsf T}
 (\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R_{\gamma_t})^{-1},\\
\boldsymbol m_t^M&=\boldsymbol m_t^-+\boldsymbol K_{\gamma_t,t}
 (\bar z_t-\boldsymbol C\boldsymbol m_t^-),\\
\boldsymbol P_t^+&=(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)\boldsymbol P_t^-.
\end{aligned}
$$

前两式用于 $t\geqslant1$。静默时的更新等价于使用共享预测中心作为虚拟量测，其等效噪声方差为 $R_0$[1]。

### 1.2　攻击模型与补偿目标

事件触发检验在攻击注入之前完成，事件位、共享预测中心和数据包时序可信，已发送的数据帧可靠到达。攻击从未知时刻 $k$ 开始，仅在发送后向上行量测注入恒定偏置。接收量测为

$$
z_t=y_t+b\mathbf 1_{\{t\geqslant k\}},\qquad \gamma_t=1,
$$

其中偏置幅值 $b$ 未知，先验满足 $b\in[-b_{\max},b_{\max}]$，$b_{\max}>0$。接收端在时刻 $t$ 可使用的历史信息记为 $\mathcal H_t=\{(c_s,\gamma_s,\gamma_sz_s):0\leqslant s\leqslant t\}$。

接收端每时刻输出 $\boldsymbol m_t^R=\boldsymbol m_t^M-\boldsymbol a_t$。其中 $\boldsymbol a_t$ 由历史信息计算，且满足 $\|\boldsymbol a_t\|_1\leqslant a_{\max}$。补偿量不反馈至标称滤波器和共享预测中心。给定真参数 $\theta=(k,b)$，令 $\boldsymbol\mu_t^{\theta,+}$ 为状态的条件后验均值，$\boldsymbol\delta_t^+=\boldsymbol m_t^M-\boldsymbol\mu_t^{\theta,+}$ 为标称估计偏差。由后验均值的正交性，补偿前后的条件均方误差之差为

$$
\Delta_t(\boldsymbol a_t\mid\theta)
=2(\boldsymbol\delta_t^+)^{\mathsf T}\boldsymbol a_t-\|\boldsymbol a_t\|_2^2.
\tag{3}
$$

设计目标是在相容参数集于全部预设更新时刻覆盖真参数的事件上，使每个非零补偿均满足 $\Delta_t(\boldsymbol a_t\mid\theta)>0$。当观测信息不足以认证正改善下界时，取 $\boldsymbol a_t=\boldsymbol0$。

## 2　偏置响应与安全方向认证

本节首先建立攻击幅值与标称估计偏差之间的线性关系，再利用事件与量测序列检验候选方向。相容参数集的同时覆盖性质为后续补偿提供概率保证。

### 2.1　混合条件分布与偏置响应

固定参数 $\theta=(k,b)$，记 $\boldsymbol\mu_t^{\theta,-}$ 为条件先验均值，$\xi_t^\theta=\boldsymbol C(\boldsymbol\mu_t^{\theta,-}-\boldsymbol m_t^-)$，$\beta_{k,t}=b\mathbf1_{\{t\geqslant k\}}$，$S_t=\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R$。发送时定义新息 $\nu_t=z_t-\boldsymbol C\boldsymbol m_t^-$。以 $\phi_{S_t}$ 表示方差为 $S_t$ 的零均值高斯密度，事件与接收量测的混合条件分布为

$$
\begin{aligned}
p_{\theta,t}(1,\nu_t)
 &=\phi_{S_t}(\nu_t-\beta_{k,t}-\xi_t^\theta)
 g(\nu_t-\beta_{k,t}-r_t),\\
p_{\theta,t}(0)
 &=(1+ZS_t)^{-1/2}
 \exp\!\left[-\frac{(\xi_t^\theta-r_t)^2}{2(S_t+Z^{-1})}\right].
\end{aligned}\tag{4}
$$

记 $\boldsymbol F_t=(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)\boldsymbol A$。对每个候选起点 $k$，令 $\boldsymbol H_{k,-1}=\boldsymbol0$，并递推

$$
\boldsymbol H_{k,t}=\boldsymbol F_t\boldsymbol H_{k,t-1}
+\gamma_t\boldsymbol K_{1,t}\mathbf1_{\{t\geqslant k\}}.
\tag{5}
$$

**引理1（标称滤波偏差的线性解耦）**　在上述系统与攻击条件下，给定 $\mathcal H_t$ 和真参数 $\theta$，状态后验分布为 $\mathcal N(\boldsymbol\mu_t^{\theta,+},\boldsymbol P_t^+)$。标称估计偏差满足

$$
\boldsymbol\delta_t^+
=\boldsymbol F_t\boldsymbol\delta_{t-1}^+
+\gamma_t\boldsymbol K_{1,t}b\mathbf1_{\{t\geqslant k\}}
=b\boldsymbol H_{k,t}.
\tag{6}
$$

**证明**　发送时，给定量测后的触发因子与状态无关，条件状态更新仍为高斯量测更新。静默时，对高斯新息的静默概率取条件期望得到式（4）的第二项，其后验等价于方差为 $R+Z^{-1}$ 的虚拟量测更新[1]。因此，两种情况下的后验协方差均为 $\boldsymbol P_t^+$。将标称递推与真参数下的后验均值递推相减，已知控制输入抵消，得到式（6）中的偏差递推。结合式（5）和零初始偏差可得线性解耦关系。证毕。

式（4）用于计算候选参数的似然，式（6）将未知幅值保留为单位响应的比例因子。不同起点具有不同的单位响应，同一起点的偏置幅值在全部发送时刻保持一致。

### 2.2　相容集与方向认证

令 $O_t$ 表示当前事件位及发送时接收的量测，$p_{\theta,t}(O_t\mid\mathcal H_{t-1},r_t)$ 为式（4）对应的条件密度。用 $p_\theta^{(t)}$ 表示观测信息至时刻 $t$ 的联合密度，$p_0^{(t)}$ 表示无攻击模型的联合密度，并记累计对数似然比为 $\ell_t(\theta)=\ln(p_\theta^{(t)}/p_0^{(t)})$。

为在多个预设更新时刻检验未知参数，取逐时刻条件归一化的因果参考预测密度 $q_t$，记其联合密度为 $q^{(t)}$。定义

$$
E_t=\frac{q^{(t)}}{p_0^{(t)}},\qquad
T_t=\ln E_t+\ln\varepsilon,\qquad
\mathcal C_t(\varepsilon)=\{\theta:\ell_t(\theta)\geqslant T_t\},
\tag{7}
$$

其中 $\varepsilon\in(0,1)$。参考预测密度的混合递推及其归一化见附录A.1。

在更新时刻 $\tau$，先在起点和幅值网格上选取对数似然比最大的参数 $(\hat k,\hat b)$，由 $\hat b\boldsymbol H_{\hat k,\tau}$ 构造非零候选方向 $\boldsymbol d_\tau$。对待检验的 $\zeta_\tau>0$，记

$$
s_{k,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol H_{k,\tau},\qquad
\mathcal B_\tau(\boldsymbol d_\tau,\zeta_\tau)
=\{(k,b):bs_{k,\tau}<\zeta_\tau\}.
\tag{8}
$$

候选方向确定投影方向，安全性由连续幅值范围上的检验确定。对同一方向可采用多档阈值或二分搜索寻找通过检验的较大 $\zeta_\tau$。所有检验均针对同一相容集。

**定理1（安全补偿方向认证）**　设参考预测密度逐时刻条件归一化，$\mathcal T_q$ 为有限预设更新时刻集合。对固定真参数 $\theta$，有

$$
\Pr_\theta\{\exists\tau\in\mathcal T_q:\theta\notin\mathcal C_\tau(\varepsilon)\}
\leqslant\varepsilon.
\tag{9}
$$

在真参数被全部更新时刻的相容集覆盖的事件上，若 $\mathcal C_\tau(\varepsilon)\ne\varnothing$ 且

$$
\sup_{\theta'\in\mathcal B_\tau(\boldsymbol d_\tau,\zeta_\tau)}
\ell_\tau(\theta')<T_\tau,
$$

则 $\boldsymbol d_\tau^{\mathsf T}\boldsymbol\delta_\tau^+\geqslant\zeta_\tau>0$。

**证明**　令 $A_\tau$ 为真参数首次在预设更新时刻 $\tau$ 被排除的事件。这些事件两两互斥。在 $A_\tau$ 上，$p_\theta^{(\tau)}<\varepsilon q^{(\tau)}$。对该事件积分并对 $\tau$ 求和，由参考密度的归一化性得到式（9）。在同时覆盖事件上，真参数属于 $\mathcal C_\tau(\varepsilon)$。若其投影小于 $\zeta_\tau$，则真参数属于 $\mathcal B_\tau$，与低投影集上的严格似然检验矛盾。证毕。

固定起点后，触发传输的似然在 $b=\nu_s-r_s$ 处趋于零。累计对数似然比在这些点分割的各开区间上严格凹，故连续区间上的上确界可由端点极限与可能存在的唯一内点驻点计算。凹性推导见附录A.2。

## 3　幅值区间传播与安全补偿

### 3.1　幅值区间和投影下界

定理1给出的方向约束可利用式（6）转化为偏置幅值约束。对候选起点 $k$，首次认证前取 $I_{k,\tau^-}=[-b_{\max},b_{\max}]$，后续认证沿用此前保留的区间。更新规则为

$$
I_{k,\tau}=\{b\in I_{k,\tau^-}:bs_{k,\tau}\geqslant\zeta_\tau\}
=[L_{k,\tau},U_{k,\tau}].
\tag{10}
$$

仅保留非空区间，对应起点集合记为 $\mathcal K_\tau$。例如，约束 $0.5b\geqslant0.25$ 将先验 $[-1,1]$ 收紧为 $[0.5,1]$。若后续单位响应在所选方向上的投影为 $1.5$，则该区间给出的投影下界为 $0.75$。

为在两次集合更新之间使用既有方向，定义 $\boldsymbol\Phi_{j,i}=\boldsymbol F_j\cdots\boldsymbol F_{i+1}$，并令 $\boldsymbol\Phi_{i,i}=\boldsymbol I$。当相关 $\boldsymbol F_j$ 可逆时，伴随方向满足

$$
\boldsymbol d_t=\boldsymbol F_t^{-\mathsf T}\boldsymbol d_{t-1},\qquad
\boldsymbol d_t^{\mathsf T}\boldsymbol\Phi_{t,i}=\boldsymbol d_i^{\mathsf T}.
\tag{11}
$$

由矩阵行列式引理，$\det(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)=R_{\gamma_t}/(\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R_{\gamma_t})>0$，因此 $\boldsymbol F_t$ 可逆当且仅当 $\boldsymbol A$ 可逆。单位响应仍由式（5）正向递推。

对保留起点，令 $q_{k,t}=\boldsymbol d_t^{\mathsf T}\boldsymbol H_{k,t}$。区间内线性投影的最小值出现在端点，故当前投影下界为

$$
\underline\zeta_t(\boldsymbol d_t)=
\min_{k\in\mathcal K_\tau}\min\{L_{k,\tau}q_{k,t},U_{k,\tau}q_{k,t}\}.
\tag{12}
$$

若更新时刻之后尚未获得新认证方向，则沿用已保留的区间和方向。多个有效方向可以并行传播，并在每个时刻分别计算下界。正标量缩放方向时，其投影下界同步缩放。

对 $k\leqslant\tau<t$，令 $h_t=\gamma_t\boldsymbol d_t^{\mathsf T}\boldsymbol K_{1,t}$。由式（5）和式（11）得

$$
q_{k,t}=\boldsymbol d_t^{\mathsf T}\boldsymbol F_t\boldsymbol H_{k,t-1}+h_t
=q_{k,t-1}+h_t.
$$

静默时，既有响应在伴随方向上的投影保持不变。发送时，新增投影由当前增益和方向决定。方向范数仍随时间变化，因此补偿步长需要逐时刻重算。

### 3.2　限幅补偿律与在线流程

对于非零方向 $\boldsymbol d_t$，记 $D_t=\|\boldsymbol d_t\|_2^2$。当式（12）的下界为正时，取

$$
\lambda_t=\min\!\left\{\frac{\underline\zeta_t(\boldsymbol d_t)}{D_t},
\frac{a_{\max}}{\|\boldsymbol d_t\|_1}\right\},\qquad
\boldsymbol a_t=\lambda_t\boldsymbol d_t.
\tag{13}
$$

**定理2（输出限幅单步安全补偿律）**　在定理1的同时覆盖事件上，若 $\underline\zeta_t(\boldsymbol d_t)>0$，则式（13）给出的补偿量满足 $\|\boldsymbol a_t\|_1\leqslant a_{\max}$，且

$$
\Delta_t(\boldsymbol a_t\mid\theta)\geqslant
\underline\Delta_t
\triangleq2\lambda_t\underline\zeta_t(\boldsymbol d_t)-\lambda_t^2D_t
\geqslant\|\boldsymbol a_t\|_2^2>0.
\tag{14}
$$

**证明**　由式（13），$\lambda_t\|\boldsymbol d_t\|_1\leqslant a_{\max}$，且 $0<\lambda_tD_t\leqslant\underline\zeta_t(\boldsymbol d_t)$。将方向约束代入式（3），即得式（14）。证毕。

二次下界在 $0\leqslant\lambda_t\leqslant\underline\zeta_t/D_t$ 上随步长增大而增大。式（13）保持认证方向并限制输出幅值。静默时投影保持不变；若此时未触及输出限幅，改善下界为 $\underline\zeta_t^2/D_t$，其变化由伴随方向范数决定。

**算法1　安全区间偏置补偿估计器**

**输入**　历史事件与量测信息、双侧偏置先验、显著性水平 $\varepsilon$、预设更新时刻集合及输出上限 $a_{\max}$。

1. **标称估计与响应更新。** 每时刻更新标称滤波器、增益及式（5）的候选起点单位响应。
2. **既有方向传播。** 每时刻按式（11）传播已认证方向。若对方向作正标量缩放，同步缩放其投影约束。
3. **方向检验与区间收紧。** 在 $t\in\mathcal T_q$ 时，根据网格候选参数构造方向，在连续幅值范围内检验式（8）的低投影集。检验通过且相容集非空时，按式（10）收紧各起点区间并保留新方向。未通过时沿用既有约束。
4. **计算并输出补偿。** 每时刻对各保留方向按式（12）计算投影下界。对正下界按式（13）生成补偿量和式（14）的改善下界，选择改善下界最大的候选。若均无正下界，取零补偿。输出 $\boldsymbol m_t^R=\boldsymbol m_t^M-\boldsymbol a_t$。

非更新时刻的主要计算包括单位响应递推、方向传播和区间端点比较。更新时刻还需对候选起点及幅值子区间执行似然检验，其开销取决于活跃起点、发送时刻和候选阈值的数量。

## 4　仿真设置与结果

考虑二维线性离散系统

$$
\boldsymbol A=\begin{bmatrix}0.95&0.08\\0.02&0.90\end{bmatrix},\qquad
\boldsymbol B=\begin{bmatrix}0.05\\0.10\end{bmatrix},\qquad
\boldsymbol C=[1,0].
$$

设置 $\boldsymbol Q=0.0025\boldsymbol I$、$R=0.02$、$\boldsymbol P_0=0.25\boldsymbol I$，控制输入取 $u_t=0.2\sin(0.05t)$。默认触发参数为 $Z=2.0$，参考偏移满足 $|r_t|<0.012$。偏置先验为 $[-0.40,0.40]$，参考幅值网格为 $\{\pm0.2b_{\max},\pm0.5b_{\max},\pm b_{\max}\}$，$a_{\max}=1.0$，$\varepsilon=0.001$。每次仿真运行300步，攻击从 $k=50$ 开始，评估窗口为 $[50,299]$，预设更新时刻为 $\{100,150,200,250\}$。

计划设置正常工况、正负大偏置 $\pm0.35$ 和正负中偏置 $\pm0.25$，每组500次独立仿真。对比标称卡尔曼滤波器、三种最大似然点补偿方法与SIBC。PC-95和PC-99.5使用独立正常工况确定阈值。统计攻击后RMSE、MSE、相对标称方法的降幅、平均通信率、正常工况误补偿次数和单步及累计条件MSE退化次数。

**实验结果、图表与计时待完成新模型仿真及数据核验后补充。**

## 5　结束语

本文研究随机事件触发远程状态估计中的恒定偏置补偿。所构造的相容参数集用于认证偏差方向，并将方向约束转化为逐起点幅值区间。基于区间端点的投影下界与输出限幅规则，接收端可逐时刻计算具有条件均方误差改善保证的补偿量。数值实验结论待新算例完成后补充。

## 附录A　参考密度与凹性计算

### A.1　因果参考预测密度

选取起点为0的固定幅值参考模型，参考幅值记为 $\{b_j\}_{j=1}^{N_b}$。令 $\omega_t=1/[(t+1)(t+2)]$、$\alpha_t=1/(t+2)$，并定义

$$
\Lambda_{j,t}=\frac{p_{(0,b_j),t}(O_t\mid\mathcal H_{t-1},r_t)}
{p_{0,t}(O_t\mid\mathcal H_{t-1},r_t)},\quad
M_{j,t}=(M_{j,t-1}+\omega_t)\Lambda_{j,t},
$$

$$
E_t=\frac1{N_b}\sum_{j=1}^{N_b}M_{j,t}+\alpha_t,
\qquad M_{j,-1}=0,\quad E_{-1}=1.
$$

取 $q_t=p_{0,t}E_t/E_{t-1}$。由于每个参考条件密度均归一化，且 $\alpha_{t-1}-\alpha_t=\omega_t$，可得 $\mathrm E_0[E_t\mid\mathcal H_{t-1}]=E_{t-1}$，因此 $q_t$ 逐时刻条件归一化。逐时刻相乘得到 $q^{(t)}=p_0^{(t)}E_t$。

### A.2　对数似然比的分段凹性

固定攻击起点后，候选滤波均值关于偏置幅值为仿射函数，式（4）中的高斯对数项为凹二次函数。发送时的触发项为

$$
\ln\!\left[1-\exp\!\left(-\frac Z2(\nu_s-r_s-b)^2\right)\right].
$$

在 $\chi=Z(\nu_s-r_s-b)^2/2>0$ 的区间内，该项对 $b$ 的二阶导数为 $Z[e^\chi(1-2\chi)-1]/(e^\chi-1)^2$。记 $\psi(\chi)=e^\chi(1-2\chi)-1$，则 $\psi(0)=0$、$\psi'(\chi)=-e^\chi(1+2\chi)<0$。因此 $\psi(\chi)<0$，触发项严格凹。若候选起点之后没有发送，偏置未进入滤波状态，单位响应为零，似然与幅值无关。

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

## Safe Interval Bias Compensation in Stochastic Event-Triggered Remote State Estimation

**Abstract:** A safe interval bias compensation method is developed for stochastic event-triggered remote state estimation under an unknown constant measurement bias. A compatible parameter set is constructed from authenticated event information and received measurements. The linear response of the nominal estimation bias to the attack magnitude is used to certify candidate compensation directions. At prescribed update times, the certified constraints are converted into onset-specific bias intervals. At each sampling time, interval endpoints provide a lower bound on the bias projection, from which an output-limited compensation is calculated. On the event that the compatible sets cover the true parameter at all prescribed updates, every nonzero compensation strictly reduces the current conditional mean-square estimation error. Numerical results for the proposed two-dimensional system will be added after the simulations and data checks are completed.

**Key words:** stochastic event triggering; remote state estimation; bias attack; magnitude interval; conditional mean-square error
