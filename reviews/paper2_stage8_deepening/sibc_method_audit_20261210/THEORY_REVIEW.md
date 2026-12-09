# 安全补偿的理论核查与完整推导

本说明采用欧氏均方误差。估计偏差定义为标称估计与真参数条件后验均值之差，记为 $\delta_t=m_t^M-\mu_t^{\theta,+}$。攻击仅作用于触发发送后的量测，事件位、预测中心和数据包时序可信，控制输入已知，攻击起点与幅值固定。

## 1　为什么先分析估计偏差

补偿量的作用对象是远程估计输出。给定历史信息和真参数，状态可写成 $x_t=\mu_t^{\theta,+}+\tilde x_t$，其中 $\mathbb E_\theta[\tilde x_t\mid\mathcal H_t]=0$。因此

$$
\begin{aligned}
\mathbb E_\theta[\|x_t-m_t^M\|^2\mid\mathcal H_t]
 &=\operatorname{tr}P_t^++\|\delta_t\|^2,\\
\mathbb E_\theta[\|x_t-(m_t^M-a_t)\|^2\mid\mathcal H_t]
 &=\operatorname{tr}P_t^++\|\delta_t-a_t\|^2.
\end{aligned}
$$

两式相减得 $\Delta_t(a_t\mid\theta)=2\delta_t^\mathsf T a_t-\|a_t\|^2$。该式把补偿设计转化为对当前偏差的约束问题。

发送时，给定真参数即可恢复原量测 $y_t=z_t-b\mathbf1_{\{t\ge k\}}$。触发因子仅依赖该已知量测和预测中心，因而在状态后验归一化时约去。静默时，高斯量测密度与 $\exp[-Z(y_t-c_t)^2/2]$ 相乘，等价于方差为 $R+Z^{-1}$、取值为 $c_t$ 的虚拟量测更新。两种分支具有相同的标称后验协方差递推。

将标称后验均值与真参数后验均值递推相减，已知控制输入抵消，得到

$$
\delta_t=F_t\delta_{t-1}+\gamma_tK_{1,t}b\mathbf1_{\{t\ge k\}},\qquad
F_t=(I-K_{\gamma_t,t}C)A.
$$

零初始偏差下，递推 $H_{k,t}=F_tH_{k,t-1}+\gamma_tK_{1,t}\mathbf1_{\{t\ge k\}}$ 即得 $\delta_t=bH_{k,t}$。各候选攻击起点的单位幅值响应可以从接收信息在线计算，未知幅值作为一个固定比例因子保留下来。

## 2　攻击参数集合为什么能够提供概率保证

以同时包含静默原子和发送量测连续部分的共同测度定义条件密度。令 $p_{\theta,t}$ 为真参数条件密度，$p_{0,t}$ 为无攻击条件密度。取对每一历史信息均条件归一化的参考密度 $q_t$，定义

$$
\mathcal C_t=\{\theta:p_\theta^{(t)}\ge\varepsilon q^{(t)}\}
=\{\theta:\ell_t(\theta)\ge\log E_t+\log\varepsilon\}.
$$

参考密度的构造允许使用历史信息。附录A.1的递推取 $\omega_t=1/[(t+1)(t+2)]$、$\alpha_t=1/(t+2)$、$M_{j,-1}=0$、$E_{-1}=1$，并令

$$
M_{j,t}=(M_{j,t-1}+\omega_t)\Lambda_{j,t},\quad
E_t=N_b^{-1}\sum_jM_{j,t}+\alpha_t,\quad
q_t=p_{0,t}E_t/E_{t-1}.
$$

每个参考条件模型均满足 $\int p_{0,t}\Lambda_{j,t}=1$。又有 $\alpha_{t-1}=\omega_t+\alpha_t$，所以

$$
\int q_t
=\frac{N_b^{-1}\sum_j(M_{j,t-1}+\omega_t)+\alpha_t}{E_{t-1}}=1.
$$

逐时刻相乘得到 $q^{(t)}=p_0^{(t)}E_t$。$E_t$衡量参考预测模型相对无攻击模型对历史信息的解释能力，其数值由参考幅值、权重和条件模型共同决定。

设 $A_\tau$ 为真参数首次在预设检验时刻 $\tau$被排除的事件。在该事件上，$p_\theta^{(\tau)}<\varepsilon q^{(\tau)}$。各参考前缀密度来自同一归一化路径概率测度 $\mathbb Q$，故

$$
\Pr_\theta(A_\tau)\le\varepsilon\mathbb Q(A_\tau),\qquad
\Pr_\theta\{\exists\tau\in\mathcal T_q:\theta\notin\mathcal C_\tau\}
\le\varepsilon\sum_\tau\mathbb Q(A_\tau)\le\varepsilon.
$$

最后一步使用首次排除事件互斥及 $\mathbb Q$ 总质量为1。因而同一概率界覆盖全部预设检验时刻。对同一个集合检验多个补偿方向和多个投影下限，均属于该集合的确定性推论。

## 3　连续幅值检验如何约束补偿

对候选方向 $d_\tau$，令 $s_{k,\tau}=d_\tau^\mathsf TH_{k,\tau}$。若连续幅值检验确认

$$
\sup_{(k,b):\,bs_{k,\tau}<\zeta_\tau}\ell_\tau(k,b)<T_\tau,
$$

则 $\mathcal C_\tau$ 中的每个参数均满足 $bs_{k,\tau}\ge\zeta_\tau$。相容集合非空时，这一条件提供共同可用的补偿方向。

给定起点，接收量测中的触发因子在 $b=z_s-c_s$ 处为零。这对应候选参数将真实量测解释为恰好等于预测中心，此时模型规定发送概率为零。累计对数似然比在这些点间严格凹，可利用端点和驻点求上界。无发送的候选起点，其幅值尚未影响量测，似然与幅值无关。

将有效方向约束与先验相交，得到 $I_{k,\tau}=I_{k,\tau^-}\cap\{b:bs_{k,\tau}\ge\zeta_\tau\}$。在同时覆盖事件上，真起点对应的真实幅值一直保留。所得区间还可能包含已被完整似然排除的幅值，行文应称为攻击幅值的保守外包区间。

无攻击参数及尚未发生的攻击都对应零偏差。若仍保留这些参数，就无法取得共同的严格正投影约束。首次检验通过后，它们已被本次参数检验排除。在同时覆盖事件上，真实攻击已经开始，因此后续区间递推可以继续保留此前候选起点，未发生攻击的候选起点仍由先前约束排除。

连续检验采用向外舍入上界且严格小于阈值时，区间排除步骤具有数值保守性。当前普通二维系统的快速脚本采用浮点运算和 $10^{-9}$ 数值余量。由数值余量直接推到形式化覆盖保证，还需要相应的舍入误差界。冻结双容原型已经使用区间上界和未决时保留参数的处理。

## 4　方向递推服务于什么

在相邻两次攻击参数检验之间，估计偏差继续随滤波误差动态变化。若选择 $d_t=F_t^{-\mathsf T}d_{t-1}$，则 $d_t^\mathsf TF_t=d_{t-1}^\mathsf T$，从而

$$
d_t^\mathsf TH_{k,t}=d_{t-1}^\mathsf TH_{k,t-1}+\gamma_td_t^\mathsf TK_{1,t}.
$$

这一关系便于分析静默和量测更新对投影约束的作用。其实现要求 $A$ 可逆，因为

$$
\det(I-K_{\gamma_t,t}C)=\frac{R_{\gamma_t}}{CP_t^-C^\mathsf T+R_{\gamma_t}}>0.
$$

已经获得幅值区间并继续正向递推 $H_{k,t}$ 后，也可以在任意当前方向 $d$上直接计算

$$
\underline\zeta_t(d)=\min_k\min\{L_{k,\tau}d^\mathsf TH_{k,t},U_{k,\tau}d^\mathsf TH_{k,t}\}.
$$

因此，补偿条件的有效性可以通过端点每步重算。伴随关系提供一种可分析的方向选择方式，实际保守性需要结合数据评价。

## 5　补偿律与统一的有限时域保证

当 $\underline\zeta_t(d_t)>0$时，取

$$
\lambda_t=\min\left\{\frac{\underline\zeta_t(d_t)}{\|d_t\|^2},
\frac{a_{\max}}{\|d_t\|_1}\right\},\qquad a_t=\lambda_td_t.
$$

在同时覆盖事件上，真偏差满足端点下界。因此

$$
\Delta_t\ge2\lambda_t\underline\zeta_t-\lambda_t^2\|d_t\|^2
\ge\lambda_t^2\|d_t\|^2>0.
$$

第二个不等式使用 $\lambda_t\|d_t\|^2\le\underline\zeta_t$。输出约束由步长第二项直接保证。无正下界时输出零补偿。

设检验时刻预先确定，所有区间收紧均有效，检验后持续保留真起点并按其固定幅值正向递推响应。则在任意固定有限时域 $[0,T]$上有

$$
\Pr_\theta\{\Delta_t(a_t\mid\theta)\ge0,\ \forall 0\le t\le T\}\ge1-\varepsilon.
$$

该事件上每个非零补偿均给出严格正改善。正常工况下 $\delta_t=0$，任何非零补偿对应 $\Delta_t=-\|a_t\|^2<0$，因而

$$
\Pr_0\{\exists t\le T:a_t\ne0\}\le\varepsilon.
$$

上述结论约束给定历史和真参数的条件MSE。实际平方误差还含随机状态误差项，逐次仿真的实际误差变化可有不同符号。无条件期望MSE需要另外控制覆盖失败事件上的损失，滤波稳定性还涉及长期误差有界性。

## 6　鲁棒参照的几何结论

给定非空有限偏差线段并集 $\mathcal D_t$，记 $P_t=\operatorname{conv}\mathcal D_t$。对固定补偿量，改善量关于偏差为线性函数，故在 $\mathcal D_t$和 $P_t$上的最小值相同，且只需检查幅值区间端点。

令 $p$ 为原点到 $P_t$的欧氏投影。由投影的一阶最优条件，$\delta^\mathsf Tp\ge\|p\|^2$对所有 $\delta\in P_t$成立。取 $a=p$给出最坏改善 $\|p\|^2$。任意 $a$则满足

$$
\min_{\delta\in P_t}(2\delta^\mathsf Ta-\|a\|^2)
\le2p^\mathsf Ta-\|a\|^2=\|p\|^2-\|a-p\|^2.
$$

因此 $p$为无幅值限制时的全局最优补偿。若 $p\ne0$，取 $a=\alpha p$且 $0<\alpha\le1$、$\alpha\|p\|_1\le a_{\max}$，其最坏改善为 $(2\alpha-\alpha^2)\|p\|^2>0$。若 $0\in P_t$，任意非零 $a$的最坏改善至多为 $-\|a\|^2$。故存在非零严格安全补偿当且仅当 $0\notin P_t$。

幅值受限时可用二次优化直接求解最坏改善量最大化问题。沿无约束投影缩放能保证安全，其受限最优性需要单独判断。例如偏差集合仅含 $(2,1)$、一范数上限为1时，按方向缩放得 $(2/3,1/3)$，改善量为 $25/9$。受限最优补偿 $(1,0)$给出改善量3。

以上投影和凸优化结论属于经典凸分析。本项目早期理论稿及 `paper2_stage6_vector_correction_20261122/projection.py` 已有相关推导和二维精确实现。论文贡献需要落到可信事件信息、攻击偏差动态、可计算区间和估计性能保证的具体连接。
