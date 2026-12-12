# 参考似然过程的归一化与覆盖推导

本文件补充 [REFERENCE_MODEL_REVIEW.md](REFERENCE_MODEL_REVIEW.md) 中 R0、R1、R2 的概率论证。所有结论先在精确概率模型下陈述。当前双精度实现带有普通浮点保护，但没有定向舍入证明，不能仅凭本推导宣称代码中的数值比较具备严格的浮点安全证书。

## 记号与共同观测

令 \(X_t\) 表示时刻 \(t\) 的接收结果，包括发送指示 \(\gamma_t\)，以及仅在 \(\gamma_t=1\) 时收到的量测载荷 \(z_t\)。令 \(\mathcal F_t=\sigma(X_0,\ldots,X_t)\)。若共享预测中心或抖动量在接收结果产生前可见，记为当前步协变量 \(U_t\)。参考密度可条件于 \(U_t\) 计算，但 R2 的参数选择不得使用 \(U_t\)。若 \(U_t\) 随机，其条件分布须在零假设和固定攻击模型中相同，或将其联合密度纳入完整路径似然。

标称模型的条件密度记为

\[
p_{0,t}(x_t\mid\mathcal F_{t-1},U_t),
\qquad \int p_{0,t}(x\mid\mathcal F_{t-1},U_t)\,\nu_t(dx)=1,
\]

其中 \(\nu_t\) 是包含离散发送位和连续发送量测的共同支配测度。静默时只对 \(\gamma_t=0\) 这一离散分支积分，发送时对 \(\gamma_t=1\) 和载荷积分。以下要求备择核与标称核在相关路径上绝对连续。触发信息只有在模型中明确包含其概率贡献时才可作为该核的一部分。

固定参数 \(\theta\) 对应的完整路径密度和似然比记为

\[
p_\theta^{(t)}(x_{0:t})=
\prod_{r=0}^t p_{\theta,r}(x_r\mid\mathcal F_{r-1}),
\qquad
L_{\theta,t}=\frac{p_\theta^{(t)}}{p_0^{(t)}},
\qquad L_{\theta,-1}=1.
\]

定义一步条件似然比 \(\lambda_{\theta,t}=p_{\theta,t}/p_{0,t}\)。

## R0 时间注入递推

设每个参考幅值 \(b_j\) 定义一个给定历史及当前步协变量 \(U_t\) 的归一化预测核 \(q_{j,t}\)，其一步似然比为 \(\Lambda_{j,t}=q_{j,t}/p_{0,t}\)。于是

\[
\mathbb E_0[\Lambda_{j,t}\mid\mathcal F_{t-1},U_t]
=\int\frac{q_{j,t}(x\mid\mathcal F_{t-1},U_t)}
{p_{0,t}(x\mid\mathcal F_{t-1},U_t)}
p_{0,t}(x\mid\mathcal F_{t-1},U_t)\,\nu_t(dx)=1.
\]

令 \(M_{j,-1}=0\)，并取

\[
M_{j,t}=(M_{j,t-1}+w_t)\Lambda_{j,t},
\qquad w_t=\frac1{(t+1)(t+2)}.
\]

先条件于 \(U_t\)，再利用其在各测度下共同的条件分布积分，得到下列递推关系。

\[
\mathbb E_0[M_{j,t}\mid\mathcal F_{t-1}]=M_{j,t-1}+w_t.
\]

再取 \(\alpha_t=1/(t+2)\)，则 \(\alpha_{t-1}=\alpha_t+w_t\)，其中 \(\alpha_{-1}=1\)。因此

\[
E_t=\alpha_t+\frac1m\sum_{j=1}^{m}M_{j,t}
\]

满足 \(E_{-1}=1\) 和 \(\mathbb E_0[E_t\mid\mathcal F_{t-1}]=E_{t-1}\)。它是标称测度下的非负鞅。

递推展开为

\[
E_t=\alpha_t+\frac1m\sum_{j=1}^{m}\sum_{s=0}^{t}
w_s\prod_{r=s}^{t}\Lambda_{j,r}.
\]

由于

\[
\sum_{s=0}^{t}w_s=1-\frac1{t+2},\qquad
\sum_{s=t+1}^{\infty}w_s=\frac1{t+2},
\]

可以把 \(E_t\) 看作权重 \(w_s/m\) 下各延迟启用预测策略的似然比混合。这里策略的核是同一个 \(q_{j,r}\)。如果 \(q_{j,r}\) 的响应状态从观测历史最早的发送量测起递推，那么改变 \(s\) 只改变策略何时开始累计赔率，不能把核变成物理攻击在 \(s\) 时刻新起始的核。鞅性质与物理起点解释是两个不同命题。

若对任意固定真实路径 \(p_\theta\)，上述 R0 混合确实定义了一个归一化路径测度 \(Q\)，则 \(E_t/L_{\theta,t}=Q^{(t)}/p_\theta^{(t)}\) 在 \(P_\theta\) 下也是非负似然比鞅。由 Ville 不等式，

\[
P_\theta\!\left\{\sup_{t\le T}
\frac{E_t}{L_{\theta,t}}\ge\frac1\varepsilon\right\}\le\varepsilon.
\]

于是集合 \(\mathcal C_t=\{\theta:L_{\theta,t}>\varepsilon E_t\}\) 同时覆盖固定真实参数，至少以概率 \(1-\varepsilon\) 对所有 \(t\le T\) 成立。对无攻击参数 \(\theta=0\)，有 \(L_{0,t}=1\)。若算法要依据排除 \(\theta=0\) 来声称出现正向攻击证据，必须发生 \(E_t\ge1/\varepsilon\)；在 \(P_0\) 下该全程事件概率不超过 \(\varepsilon\)。

## R1 固定起点和幅值的完整混合

固定终止时刻 \(T=607\)，候选起点集合 \(\mathcal K=\{0,\ldots,T\}\)，幅值集合 \(\mathcal B=\{b_1,\ldots,b_6\}\)。令

\[
\pi_0=\frac12,\qquad
\pi_{k,j}=\frac1{2(T+1)6}.
\]

这些权重非负，且 \(\pi_0+\sum_{k,j}\pi_{k,j}=1\)。定义路径测度

\[
Q_{\rm R1}^{(T)}=\pi_0P_0^{(T)}+
\sum_{k\in\mathcal K}\sum_{j=1}^{6}\pi_{k,j}P_{k,b_j}^{(T)}.
\]

它是完整归一化的路径混合。对任意前缀 \(t\le T\)，边缘化未来观测后有

\[
q_{\rm R1}^{(t)}=
\frac12p_0^{(t)}+
\frac1{2(T+1)6}\sum_{k,j}p_{k,b_j}^{(t)}.
\]

其似然比为

\[
E_t^{\rm R1}=\frac{q_{\rm R1}^{(t)}}{p_0^{(t)}}
=\frac12+\frac1{2(T+1)6}\sum_{k,j}L_{k,b_j,t}.
\]

对前缀密度求条件分布，得到一步预测核

\[
q_{\rm R1,t}(x\mid\mathcal F_{t-1})=
\frac{\frac12p_0^{(t-1)}p_{0,t}(x\mid\mathcal F_{t-1})
+\sum_{k,j}\pi_{k,j}p_{k,b_j}^{(t-1)}
p_{k,b_j,t}(x\mid\mathcal F_{t-1})}
{q_{\rm R1}^{(t-1)}}.
\]

分子对 \(x\) 积分等于分母，故条件归一化。等价地，令

\[
\omega_{i,t-1}=\frac{\pi_i p_i^{(t-1)}}
{q_{\rm R1}^{(t-1)}}
\]

为给定历史的分量权重，则 \(q_{\rm R1,t}=\sum_i\omega_{i,t-1}p_{i,t}\)，是归一化条件密度的凸混合。

在候选真参数 \((k,b)\) 下，

\[
\frac{E_t^{\rm R1}}{L_{k,b,t}}
=\frac{q_{\rm R1}^{(t)}}{p_{k,b}^{(t)}}
\]

是参考测度与真实测度的似然比鞅。因此

\[
P_{k,b}\!\left\{\exists t\le T:
L_{k,b,t}\le\varepsilon E_t^{\rm R1}\right\}\le\varepsilon.
\]

这给出有限时域内的时间一致覆盖。候选幅值离散化影响对数据的贴合和检验功效，但不改变该似然比覆盖论证，只要固定真实参数路径密度正确、参考密度归一化并满足绝对连续性。

## R2 由过去估计驱动的因果预测

令 \(\widehat\theta_{t-1}=g_{t-1}(X_{0:t-1})\)，并要求它在当前触发位、当前共享预测中心和当前载荷到达前确定。对每个历史，指定条件核

\[
q_{\rm R2,t}(x\mid\mathcal F_{t-1})=
p_{\widehat\theta_{t-1},t}(x\mid\mathcal F_{t-1}),
\qquad \int q_{\rm R2,t}(x\mid\mathcal F_{t-1})\nu_t(dx)=1.
\]

虽然预测参数随历史改变，但一串因果归一化核通过逐步相乘定义了路径测度

\[
q_{\rm R2}^{(t)}=\prod_{r=0}^{t}q_{\rm R2,r}(x_r\mid\mathcal F_{r-1}).
\]

令

\[
E_t^{\rm R2}=\frac{q_{\rm R2}^{(t)}}{p_0^{(t)}}
=\prod_{r=0}^{t}\frac{q_{\rm R2,r}}{p_{0,r}}.
\]

在标称模型下，逐步条件期望为

\[
\mathbb E_0\!\left[\frac{q_{\rm R2,t}}{p_{0,t}}
\middle|\mathcal F_{t-1},U_t\right]=1.
\]

如果 \(U_t\) 的条件分布在零假设与参考/攻击测度下相同，则再对 \(U_t\) 条件分布积分，仍有给定 \(\mathcal F_{t-1}\) 的单位条件期望。若该分布不同，必须把 \(U_t\) 的似然贡献一并纳入 \(E_t\)。因此

\[
\mathbb E_0\!\left[\frac{q_{\rm R2,t}}{p_{0,t}}
\middle|\mathcal F_{t-1}\right]=1,
\]

故 \(E_t^{\rm R2}\) 是非负鞅。对任意固定真参数 \(\theta\)，

\[
\frac{E_t^{\rm R2}}{L_{\theta,t}}
=\frac{q_{\rm R2}^{(t)}}{p_\theta^{(t)}}
\]

在 \(P_\theta\) 下也是非负鞅。Ville 不等式给出

\[
P_\theta\!\left\{\exists t\le T:
L_{\theta,t}\le\varepsilon E_t^{\rm R2}\right\}\le\varepsilon.
\]

若已选模型的一步预测密度需要当前共享预测中心作为协变量，可在参数选定后用该中心评价条件密度，但证明必须对中心条件化，或把中心的联合分布纳入路径密度。中心不得参与当步参数选择。若参数估计使用当前触发位、当前中心或当前载荷，则 \(q_{\rm R2,t}\) 不再是给定上一步历史的预先确定核，上述条件期望一般不为 1。此时必须改用只由过去决定的分量权重混合，或单独证明新的条件归一化性质。仅将逐时刻最大似然值相乘不足以推出覆盖。

## 随机发送分支的归一化要求

每个 R1 或 R2 的一步核必须包括完整接收结果。抽象写为

\[
q_t(\gamma=0\mid\mathcal F_{t-1})+
\int q_t(\gamma=1,z\mid\mathcal F_{t-1})\,dz=1.
\]

因此只对发送量测的连续密度归一化不够。静默概率、发送概率和发送后的量测密度必须来自同一条件模型，并覆盖实际使用的所有信息。若攻击仅作用于发送载荷，触发位的条件概率仍可能通过隐状态后验依赖既往攻击观测，不能未经推导便删去静默分支。

数值实现应在同一共同支配测度下计算密度比，处理零概率分支和下溢，并避免当步数据泄漏。浮点似然阈值与连续幅值上界的比较还需独立数值验证。当前 `GUARD = 1e-9` 是普通双精度工程余量，不构成严格定向舍入界。
