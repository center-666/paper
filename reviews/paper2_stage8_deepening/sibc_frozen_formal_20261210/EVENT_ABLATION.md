# 可信事件信息的同历史消融设计

令 $H_{t-1}$ 为完整接收历史，$\gamma_t\in\{0,1\}$ 为可信发送位。候选参数 $\theta$ 下，其条件观测核写为 $p_\theta(\gamma_t\mid H_{t-1})$ 和发送时的归一化条件密度 $f_{\theta,t}(z_t\mid\gamma_t=1,H_{t-1})$。随机触发机制使这两个因子均依赖候选参数。消融只去掉事件边缘概率的似然贡献，保留原始数据中的事件序列、发送时刻、载荷、预测中心、滤波增益和所有候选偏差响应。

取任意由 $H_{t-1}$ 可预测且对 $z$ 归一化的发送参考密度 $g_t(z\mid H_{t-1},\gamma_t=1)$，定义每个候选参数的过程

$$M_{\theta,t}=\prod_{s\le t:\gamma_s=1}
\frac{g_s(z_s\mid H_{s-1},\gamma_s=1)}{f_{\theta,s}(z_s\mid H_{s-1},\gamma_s=1)},\qquad M_{\theta,-1}=1.$$

当 $\gamma_t=0$，因子为1。对任意固定候选参数，先对发送与静默分支条件化，可得

$$\mathbb E_\theta[M_{\theta,t}/M_{\theta,t-1}\mid H_{t-1}]
=p_\theta(\gamma_t=0\mid H_{t-1})+
p_\theta(\gamma_t=1\mid H_{t-1})\int g_t(z)\,dz=1.$$

因此 $M_{\theta,t}$ 是非负鞅，Ville不等式给出 $\Pr_\theta\{\sup_t M_{\theta,t}\ge1/\varepsilon\}\le\varepsilon$。保守攻击参数集合可定义为 $\{\theta:M_{\theta,t}<1/\varepsilon\}$，每次预设时刻及其时间交集均具有相同时间一致覆盖界。该过程针对不同 $\theta$ 使用不同的发送条件密度，不能直接套用完整事件似然的共同参考路径密度公式。

在标量高斯预测下，令 $\mu_{\theta,t}^-=C m_{\theta,t}^-$，$S_t=CP_t^-C^\mathsf T+R$，已发送载荷为 $z=y+b\mathbf1_{t\ge k}$，则

$$p_{\theta,t}^{\mathrm{send}}=1-\frac{\exp[-(\mu_{\theta,t}^--c_t)^2/(2(S_t+Z^{-1}))]}{\sqrt{1+ZS_t}},$$
$$f_{\theta,t}(z\mid\gamma_t=1,H_{t-1})=
\frac{\varphi(z-b\mathbf1_{t\ge k};\mu_{\theta,t}^-,S_t)
\{1-e^{-Z(z-b\mathbf1_{t\ge k}-c_t)^2/2}\}}
{p_{\theta,t}^{\mathrm{send}}}.$$

分母是候选参数自己的发送概率。静默时不更新该似然过程，但候选条件状态仍必须按可信静默事件正确递推，才能形成下一时刻的发送条件密度。选择 $g_t=f_{0,t}(\cdot\mid\gamma_t=1,H_{t-1})$ 可得到发送条件似然比。对数似然中额外出现 $-\log p_{\theta,t}^{\mathrm{send}}$，原完整似然的分段严格凹性不能直接沿用。连续幅值排除需要采用包含该项的有效区间上界或其他经证明的全局检验，未决时保留参数并输出零。因果预测参考密度的构造不能读取当前发送结果或真实攻击参数。

该实验通过同一历史上两种参数检验和相同的补偿律比较覆盖、首次补偿、激活率、实际MSE、条件MSE和计算量。两种方法的时间一致覆盖均须独立核验，有限仿真覆盖率只作经验结果。固定调度实验改变了观测机制，需作为不同通信方案单独解释。
