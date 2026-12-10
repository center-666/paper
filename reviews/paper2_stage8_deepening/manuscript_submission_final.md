# 随机事件触发远程状态估计中基于幅值区间的恒定偏置补偿

**摘要：**　针对随机触发判决后已发送量测中叠加恒定偏置、偏置起点与幅值均未知的问题，研究远程状态估计的输出补偿。接收端利用可信的发送与静默记录和已接收量测检验偏差方向，按候选起点收紧偏置幅值区间。在相邻两次成功检验之间，接收端保持方向，随发送或静默更新单位偏置响应，由区间端点逐拍计算投影下界与补偿步长。在给定模型和连续参数检验判定正确的条件下，对任一固定真参数，以至少 $1-\varepsilon$ 的概率，有限时域内每个非零修正均降低当拍的条件均方误差。双容液位算例中，正、负 0.35 cm 偏置下的窗口平均均方误差分别较标称估计降低 6.14% 和 7.20%，两种符号、两档幅值的 2000 条偏置轨迹中有 1191 条启用补偿，评价窗口内未观察到单步条件均方误差增大。

**关键词：**　随机事件触发；远程状态估计；恒定偏置；输出补偿；条件均方误差

**中图分类号：**TP273　　　　　　　　　**文献标志码：**A

远程状态估计器利用传感器上传的量测重构过程状态。通信受限时，传感器可依据量测与共享预测中心的偏差随机选择发送时刻。偏差越大，发送概率越高，一次静默因而也能提供状态信息。Han 等[1]给出了此类机制下的条件高斯滤波递推。吴寒等[2]通过新息量化降低单次通信的比特数，本文考虑发送时接收端取得连续量测值的情形。

传感器可在前端完成触发判决，以可信时隙记录和事件位标识发送或静默。即使这一记录可核验，已发送量测仍可能在后续转发或转换环节受到持续偏置。在量测稀疏的条件下，同一段历史可能同时支持多个偏置起点和幅值，这些参数对应的当前估计偏差各不相同。若仅按最可能的一组参数修正输出，如何判断这一动作在其他仍相容的情形下也会降低当前估计误差？

恒定偏置滤波通过分离状态动态与偏置响应递推估计未知偏置[3]。在量化数据受到篡改的情形下，已有方法利用二值新息辨识攻击参数并补偿估计[4]，或根据攻击模式的转移模型更新状态估计[5]。这些估计给出一个可用于修正的参数或状态值。分布式集合估计则利用多节点的观测约束融合误差落入指定区域的概率[6]。对于只有一个稀疏量测通道的系统，本文要求同一输出修正在各相容参数下相对标称估计均具有当拍条件均方误差（MSE）改善保证。

为此，本文从滤波递推建立恒定幅值与当前状态估计偏差之间的单位响应关系。接收端结合发送与静默的联合似然验证候选方向，收紧各起点的幅值区间，再将区间端点投影到最近通过检验的方向，求出限幅修正。通过控制多次检验中误排除真参数的概率，给出有限时域内各次修正的同时保证。双容液位实验分别考察平均估计精度、补偿等待和单步条件风险。

## 1　问题描述与系统建模

### 1.1　离散系统与标称滤波

记 $\|\cdot\|_2$ 和 $\|\cdot\|_1$ 分别为欧氏范数和 1 范数，$\mathbf1_{\{\cdot\}}$ 为指示函数。

考虑线性离散系统
$$
\begin{aligned}
x_{t+1}&=Ax_t+Bu_t+w_t,\\
y_t&=Cx_t+v_t.
\end{aligned} \tag{1}
$$
其中 $x_t\in\mathbb R^n$、$y_t\in\mathbb R$、$u_t\in\mathbb R^p$；$A$、$B$、$C$ 为相应维数的已知实矩阵，$u_t$ 为收发两端已知的控制输入。

**假设1**　初态 $x_0\sim\mathcal N(m_0,P_0)$。过程噪声 $w_t\sim\mathcal N(0,Q)$ 与量测噪声 $v_t\sim\mathcal N(0,R)$ 为相互独立的零均值高斯白噪声序列，且均独立于初态及触发随机数。设 $P_0\succ0$、$Q\succeq0$、$R>0$。

标称估计器（NOM）从 $(m_0^-,P_0^-)=(m_0,P_0)$ 出发。记发送和静默的等效方差分别为 $R_1=R$ 和 $R_0=R+Z^{-1}$。令 $c_t$ 表示收发两端共享预测中心（定义见第1.2节），用 $\bar z_t$ 表示当前时刻更新所用的等效量测，有
$$
\begin{aligned}
m_t^-&=Am_{t-1}^M+Bu_{t-1}\quad(t\geqslant1),\\
P_t^-&=AP_{t-1}^+A^{\mathsf T}+Q\quad(t\geqslant1),\\
K_{\gamma_t,t}&=P_t^-C^{\mathsf T}(CP_t^-C^{\mathsf T}+R_{\gamma_t})^{-1},\\
\bar z_t&=\begin{cases}z_t,&\gamma_t=1,\\c_t,&\gamma_t=0.\end{cases}\\
m_t^M&=m_t^-+K_{\gamma_t,t}(\bar z_t-Cm_t^-),\\
P_t^+&=(I-K_{\gamma_t,t}C)P_t^-.
\end{aligned}
$$
发送时使用接收量测 $z_t$，静默时使用共享预测中心 $c_t$ 及其等效方差 $R_0$。

### 1.2　触发后恒定偏置与输出补偿

传感端在触发前取得共享预测中心
$$c_t=Cm_t^-+r_t,$$
其中 $r_t$ 为当前时刻已知的参考偏移，由预设参考值或已知微扰信号产生，并在事件触发检验前为收发两端同步获知。本文在给定该偏移实现值的条件下进行分析。给定量测和中心，发送概率为
$$
g(y_t-c_t)=1-\exp[-Z(y_t-c_t)^2/2],\quad Z>0. \tag{2}
$$
触发随机数独立于状态、过程噪声和量测噪声。

**假设2**　发送事件 $\gamma_t$ 在偏置注入前，由未受攻击的当前量测按式（2）产生。事件位、触发中心、时钟及数据包时序可由通信接口核验，且已发送的数据帧可靠到达，因而可以区分真实静默与丢包。$\gamma_t=0$ 表示传感端报告的可信静默事件。攻击从未知时刻 $k$ 开始，仅在 $\gamma_t=1$ 时向上行量测注入同一未知恒定偏置 $b\in[-b_{\max},b_{\max}]$。发送时接收值为 $z_t=y_t+\beta_{k,t}$，其中 $\beta_{k,t}=b\mathbf1_{\{t\ge k\}}$。

接收端每个采样时刻输出 $m_t^R=m_t^M-a_t$。其中 $a_t$ 补偿当前状态估计；标称滤波器及下一时刻共享预测中心仍按原递推式计算。补偿器读取历史观测信息
$$\mathcal H_t=\{(c_s,\gamma_s,\gamma_sz_s):0\leqslant s\leqslant t\},$$
其中静默时第三项约定为零。补偿量不反馈至触发中心、标称滤波器或控制器，故各方法处理同一观测历史。共享中心由标称预测支路产生（图1）。

![](submission_evidence/sibc_review/figures/system.png){width="6.3in"}

**图1　随机事件触发下的量测传输与接收端偏置补偿**
**Fig. 1　Measurement transmission and receiver-side compensation under stochastic triggering**
注：发送与静默均产生可信事件记录；只有发送量测经过偏置环节。

### 1.3　条件 MSE 与补偿目标

对固定参数 $\theta=(k,b)$，记 $\mu_t^\theta=E_\theta[x_t\mid\mathcal H_t]$，$\delta_t=m_t^M-\mu_t^\theta$。真参数对应的条件均值仅用于推导和离线评价。令 $R_t(m)=E_\theta[\|m-x_t\|_2^2\mid\mathcal H_t]$。后验残差的条件均值为零，平方项展开后有
$$
\begin{aligned}
R_t(m_t^R)&=\operatorname{tr}(P_t^+)+\|\delta_t-a_t\|_2^2,\\
R_t(m_t^M)&=\operatorname{tr}(P_t^+)+\|\delta_t\|_2^2 .
\end{aligned}
$$
相减并消去公共协方差项，得
$$
\begin{aligned}
\Delta_t&=R_t(m_t^M)-R_t(m_t^R)\\
&=2\delta_t^{\mathsf T}a_t-\|a_t\|_2^2 .\end{aligned}\tag{3}
$$
给定一个修正方向，只要知道当前条件估计偏差在该方向上至少有多大，就能决定可用步长。单条轨迹的实际平方误差还含有随机后验残差，实验中另行统计。

## 2　偏置响应与输出补偿律

### 2.1　从均值递推到单位偏置响应

**引理1（单位幅值响应）**　在同一接收记录上，给定起点 $k$ 的条件估计偏差满足 $\delta_t=bH_{k,t}$，其中 $H_{k,t}$ 可在未知幅值时计算。

证明　发送时，给定参数和接收值即可还原量测 $z_t-\beta_{k,t}$。触发概率在该量测下为常数，条件状态更新采用通常的高斯量测增益。静默时对未发送的量测积分，静默似然等价于以 $c_t$ 为虚拟量测、以 $R+1/Z$ 为噪声方差的更新。两个分支下，条件后验均为高斯，其协方差与同一事件分支下的标称滤波一致。

因此两条均值递推具有相同增益。预测时共同输入 $Bu_{t-1}$ 抵消，预测均值之差为 $A\delta_{t-1}$。发送时标称支路所用量测比候选支路多 $\beta_{k,t}$，静默时两者采用相同的 $c_t$。记 $F_t=(I-K_{\gamma_t,t}C)A$，两分支合并为
$$
\delta_t=F_t\delta_{t-1}+\gamma_tK_{1,t}\beta_{k,t}.
$$
初始预测差为零。令 $H_{k,-1}=0$，按
$$
H_{k,t}=F_tH_{k,t-1}+\gamma_tK_{1,t}\mathbf1_{\{t\ge k\}}\tag{4}
$$
更新单位响应，代入上式归纳即得结论。两个起点若有相同的首次受影响发送，其后响应在同一记录上也相同，可合并计算。

### 2.2　区间端点与最小投影

先设已取得非空起点集合 $\mathcal K$、各起点对应的幅值区间 $[L_k,U_k]$ 以及一个已通过检验的非零方向 $d$。对固定起点，偏差向量落在 $L_kH_{k,t}$ 与 $U_kH_{k,t}$ 之间的线段上。记 $q_{k,t}=d^{\mathsf T}H_{k,t}$，所有保留参数在该方向上的共同投影下界为
$$
s_t=\min_{k\in\mathcal K}\min\{L_kq_{k,t},U_kq_{k,t}\} .\tag{5}
$$
对每条线段取较小端点投影，可同时处理正、负的 $q_{k,t}$；再对起点取最小值，使一个修正量适用于尚未区分的各个起点。两次成功检验之间 $d$ 保持不变。发送时式（4）可增加直接量测响应，静默时仍有 $H_{k,t}=F_tH_{k,t-1}$，故各端点投影及共同下界均须逐拍重算。

### 2.3　限幅补偿律

令 $a_t=\lambda_t d$。若真参数在保留区间内且 $s_t>0$，式（3）给出的改善量至少为 $2\lambda_t s_t-\lambda_t^2\|d\|_2^2$。在 $\lambda_t\ge0$ 上，该凹二次式在 $s_t/\|d\|_2^2$ 处达到最大。施加 $\|a_t\|_1\le a_{\max}$ 后得到
$$
\lambda_t=\min\!\left\{\frac{s_t}{\|d\|_2^2},\frac{a_{\max}}{\|d\|_1}\right\},\qquad m_t^R=m_t^M-\lambda_t d .\tag{6}
$$
没有有效方向、区间为空或 $s_t\le0$ 时取 $a_t=0$。预设检验时刻的搜索失败分支见算法1。

## 3　方向检验、区间更新与性能保证

### 3.1　由发送与静默记录提出方向

对候选 $\theta=(k,b)$，记预测条件均值为 $\mu_t^{\theta,-}$。在给定过去历史及可信参考偏移 $r_t$ 后，令
$$
\begin{aligned}
v_{\theta,t}&=c_t-C\mu_t^{\theta,-},\\
e_{\theta,t}&=z_t-\beta_{k,t}-c_t,\quad S_t=CP_t^-C^{\mathsf T}+R .
\end{aligned}
$$
以静默点的计数测度与发送载荷的勒贝格测度为共同支配测度，令 $\varphi_S$ 为方差 $S$ 的零均值高斯密度。给定当拍中心，两分支的混合密度为
$$
\begin{aligned}
p_{\theta,t}(0)&=\frac{\exp[-v_{\theta,t}^2/(2(S_t+1/Z))]}{\sqrt{1+ZS_t}},\\
p_{\theta,t}(1,z_t)&=\varphi_{S_t}(e_{\theta,t}+v_{\theta,t})g(e_{\theta,t}).
\end{aligned}\tag{7}
$$
发送密度在量测域上的积分与静默点的质量之和为 1。记历史联合似然为 $p_\theta^{(\tau)}$，无攻击似然为 $p_0^{(\tau)}$。在预设时刻 $\tau$，以 $\log(p_\theta^{(\tau)}/p_0^{(\tau)})$ 为得分，在起点与幅值网格上选取最高分候选，以其非零偏差向量提出方向 $d$。网格同时提供相容见证；网格点之间的幅值另经连续搜索检验。

### 3.2　低投影检验与幅值区间更新

以归一化因果参考预测的连乘 $q^{(\tau)}$ 定义相容集 $\mathcal C_\tau=\{\theta:p_\theta^{(\tau)}\ge\varepsilon q^{(\tau)}\}$。对给定投影下限 $\zeta>0$，只需检查所有满足 $bd^{\mathsf T}H_{k,\tau}\le\zeta$ 的低投影参数能否全部排除，并找到至少一个相容候选。零偏置和截至检验时刻尚无受影响发送的起点具有零响应，首次接受正下限前也须排除。

固定起点后，在每个受影响发送对应的 $b=z_s-c_s$ 处分段。在这些点，候选解释将已发送的量测恰好还原至共享中心，发送概率为零。相邻零点之间的对数似然严格凹（附录 A），可在各段上用切线或端点求外侧数值上界。对数截止值取 $h_\tau=\log(\varepsilon q^{(\tau)}/p_0^{(\tau)})$。低投影搜索包括等号边界，见证得分须超过 $h_\tau+u$，每段上界加 $u$ 均须小于 $h_\tau$。双精度实现取 $u=10^{-9}$，驻点求根绝对容差为 $10^{-14}$ cm。

通过检验后，对各保留起点执行
$$
[L_k,U_k]\ \leftarrow\ [L_k,U_k]\cap\{b:bd^{\mathsf T}H_{k,\tau}\ge\zeta\} .\tag{8}
$$
系数为正时收紧下端点，为负时收紧上端点；剔除空区间，并保存本次通过的方向。初始区间取整个双侧先验。所得区间累积历次通过的线性约束，可以包含未通过完整似然检验的幅值。由此，检验间隔内可直接按式（4）—（6）更新输出。

### 3.3　同时覆盖与当拍改善

**引理2（预设检验时刻的同时覆盖）**　对任一固定真参数，在任意有限时域内所有预设检验时刻均保留该参数的概率至少为 $1-\varepsilon$。时间一致的误排除控制亦见文献[7]。

证明　记 $D_\tau$ 为首次误排除真参数发生在预设检验时刻 $\tau$ 的事件。在 $D_\tau$ 上有 $p_\theta^{(\tau)}<\varepsilon q^{(\tau)}$。积分得到 $P_\theta(D_\tau)\le\varepsilon Q_{\mathrm{ref}}(D_\tau)$。附录 A 给出的参考预测归一化，因而各检验时刻的 $Q_{\mathrm{ref}}$ 源于同一参考过程。对互斥的首次误排除事件求和，误排除概率至多为 $\varepsilon$。

**定理1（有限时域的逐拍补偿保证）**　在给定模型及连续参数检验判定正确的条件下，对任一固定真参数和任意有限时域，以至少 $1-\varepsilon$ 的概率，每个采样时刻均有 $R_t(m_t^R)\le R_t(m_t^M)$，且每个非零补偿使不等式严格成立。

证明　在引理2的共同保留事件上，真参数满足历次通过的线性约束，故式（8）保留真起点及真幅值。由引理1与式（5），$d^{\mathsf T}\delta_t\ge s_t$。对非零补偿，由式（6）有 $\lambda_t\|d\|_2^2\le s_t$，代入式（3）即得
$$
\Delta_t\ge2\lambda_t s_t-\lambda_t^2\|d\|_2^2
\ge\lambda_t^2\|d\|_2^2>0 .
$$
无补偿时两输出相同。正常工况 $b=0$ 在共同保留事件上排除了正投影保证的可能，故监测时域内至少发生一次误补偿的概率至多为 $\varepsilon$。

**算法1　固定方向幅值区间补偿**

（1）读取当拍中心、事件位和已发送量测，更新标称滤波、候选单位响应和似然。

（2）仅在预设检验时刻提出方向、按下限从小到大连续检验。每一档通过即更新区间与最近通过的方向。若未提出有效方向或零响应类仍相容，则跳过本轮搜索。

**搜索失败分支**　某档未排除低投影候选或求解失败，停止本轮搜索，本拍输出零修正，下一拍可继续使用已保存的约束。同拍已经通过的较低档亦予保留。

（3）其余可补偿的采样时刻，按当前响应和区间端点计算式（5），在正下界下按式（6）限幅。

（4）输出 $m_t^M-a_t$。标称预测继续生成下一拍的共享中心。

## 4　双容液位数值实验

### 4.1　双容液位模型与评价方法

两个状态分别表示两容器相对工作点的液位偏差，单位为 cm。传感器只量测第一维，第二维经动态耦合参与估计。按数值验证设定参数，采样周期为 1 s：
$$
\begin{aligned}
A&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},&
B&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix},\\
C&=[1,0],&Q&=0.0025I .
\end{aligned}
$$
系统渐近稳定且可观。取 $R=0.02$、$Z=2$、$m_0=0$ 和 $P_0=0.25I$。已知输入每 60 拍在 $(0.15,0.05)^{\mathsf T}$、$(0.08,0.05)^{\mathsf T}$ 之间切换。初始参考偏移为零，随后各拍取半宽约 0.01163 cm 的独立均匀偏移。

每条轨迹取 $t=0,\ldots,607$。正常评价组 3000 条。偏置自 $t=50$ 开始，正、负 0.35 cm 和正、负 0.25 cm 各 500 条，统一采用双侧先验 $[-0.35,0.35]$ cm。正常、正大偏置和负大偏置组的量测发送率分别为 4.11%、5.52% 和 5.58%。事件位仍逐拍记录。

标称估计器（NOM）、点补偿（PC）、增广滤波（AF）及本文的幅值区间补偿（SIBC）逐轨读取相同的中心、事件与量测。PC 在 $t=127,255,383,511$ 选取网格最高分候选，超过门限才依该点估计补偿。其门限 8.5905 由独立的 10000 条正常轨迹标定，标定统计量为一条轨迹四次检验的最高得分。AF 将偏置作为随机游走状态，初始方差和增量方差均为 $10^{-4}$；发送时按触发概率修正后验前两矩，静默时用无偏置虚拟量测更新。将标称估计减去 AF 的状态估计，所得向量经限幅即为 AF 的输出修正量。

SIBC 在相同四个预设时刻检验，取 $\varepsilon=0.001$。若最高得分为正且偏差向量的无穷范数至少为 $10^{-14}$，则除以该范数并将各分量保留六位小数得到 $d$。三档下限依次为 $\{0.025,0.05,0.10\}\|d\|_1$ cm。三种修正方法均采用 $\|a_t\|_1\le1$ cm 的输出限幅。

评价窗口为 $\mathcal W=\{50,\ldots,561\}$。先在每条轨迹上对两维样本误差平方和取窗口平均，再在组内平均，以衡量实际估计精度。条件风险由真参数对应的后验均值按式（3）离线评价。单步条件 MSE 增大指至少一拍 $\Delta_t<-10^{-10}$，累计增大指 $\sum_{t\in\mathcal W}\Delta_t<-10^{-10}$。启用指窗口内至少一次输出非零修正。首次等待时间为首次非零修正的索引减 50，仅在已启用轨迹上统计。

### 4.2　单条轨迹上的补偿过程

图2取正大偏置组按生成顺序的第一条轨迹。纵轴采用有符号样本误差，以便直接对照修正前后各液位分量的位移。偏置从 $t=50$ 起作用于发送量测，接收端此时尚无法从同一记录排除其他起点和幅值。即使发生发送，也要等到预设检验时刻取得共同正投影约束，才有依据修正输出。

![](submission_evidence/sibc_review/figures/errors.png){width="6.3in"}

**图2　正大偏置组首条轨迹的液位样本误差和补偿量**
**Fig. 2　Signed level errors and correction magnitude in the first positive large-bias run**
注：样本误差＝估计值减真实值。主图覆盖全部 608 拍；局部窗口显示首次动作前后的第一维液位误差。图2(c)下缘短线表示发送。

$t=127$ 时没有得到可用约束。到 $t=255$，最低档投影下限通过，较高档未通过，按算法1保存已通过的约束，当拍修正仍为零。下一拍 $t=256$ 为静默，更新单位响应后下界为正，SIBC 首次输出非零补偿。两个时刻均采用从 0 开始的索引，对应相邻的采样时刻；从偏置起点到首次动作共等待 206 个采样周期。

局部图中，$t=255$ 两条第一维误差曲线重合；到 $t=256$，标称误差为 0.23710 cm，补偿后为 0.20897 cm。第二维相应由 0.27192 cm 变为 0.25888 cm，两维位移之和约为 0.04117 cm。图2(c)给出的动作与 $e^M_{j,t}-e^R_{j,t}=a_{j,t}$ 逐分量一致。动作之后误差仍随过程与量测噪声波动，单条样本曲线的高低与定理中的条件期望应分别理解。

### 4.3　平均估计精度与逐拍补偿风险

图3给出正、负大偏置两组的逐拍平均平方估计误差。每一条曲线均纳入该组全部 500 条轨迹，也包括窗口末仍未启用 SIBC 的轨迹。窗口前段 SIBC 与 NOM 接近，随较多轨迹取得可用约束，两者的平均误差逐渐分开。表1将同一窗口的逐拍误差进一步平均，表2则按轨迹统计修正和条件风险增大的发生情况。

![](submission_evidence/sibc_review/figures/means.png){width="6.3in"}

**图3　正、负大偏置下各方法的跨轨迹平均平方估计误差**
**Fig. 3　Mean squared estimation error across runs under positive and negative large biases**
注：两面板共用纵轴范围，每拍统计两维液位误差平方和，评价窗口为 $t=50,\ldots,561$。

**表1　各偏置工况的窗口平均 MSE 及相对标称估计的降幅**
**Table 1　Window MSE and reduction relative to the nominal estimate**

| 偏置 / cm | 轨迹数 | 窗口平均 MSE / cm² |  |  |  | 相对 NOM 降幅 / % |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
|  |  | NOM | PC | AF | SIBC | PC | AF | SIBC |
| 0 | 3000 | 0.03706 | 0.03706 | 0.03752 | 0.03706 | −0.001 | −1.25 | 0.00 |
| +0.35 | 500 | 0.05992 | 0.04537 | 0.04527 | 0.05624 | 24.28 | 24.44 | 6.14 |
| −0.35 | 500 | 0.05960 | 0.04475 | 0.04390 | 0.05530 | 24.91 | 26.34 | 7.20 |
| +0.25 | 500 | 0.04670 | 0.04153 | 0.03867 | 0.04608 | 11.09 | 17.21 | 1.34 |
| −0.25 | 500 | 0.04739 | 0.04199 | 0.03923 | 0.04678 | 11.39 | 17.22 | 1.28 |

注：各方法降幅由未舍入的组均值计算。负降幅表示窗口平均 MSE 高于 NOM。

在 $+0.35$ cm 偏置下，SIBC 将窗口平均 MSE 从 0.05992 降至 0.05624 cm²，按轨迹配对得到的平均改善为 0.00368 cm²，双侧 95% 置信区间为 [0.00332, 0.00404] cm²。PC 和 AF 的平均降幅分别为 24.28% 和 24.44%，高于 SIBC 的 6.14%。在同组 500 条轨迹中，PC 和 AF 分别有 32 条和 463 条至少出现一次单步条件 MSE 增大。SIBC 在 391 条轨迹上启用补偿，全组未观察到此类增大。

**表2　各偏置工况下的非零修正与条件 MSE 增大轨迹数**
**Table 2　Runs with nonzero corrections or conditional MSE increases by bias condition**

| 窗口内指标 | 方法 | 正常（3000） | +0.35（500） | −0.35（500） | +0.25（500） | −0.25（500） |
| --- | --- | --- | --- | --- | --- | --- |
| 至少一次非零修正 | PC | 2 | 500 | 497 | 497 | 493 |
|  | AF | 3000 | 500 | 500 | 500 | 500 |
|  | SIBC | 0 | 391 | 383 | 218 | 199 |
| 至少一次单步条件 MSE 增大 | PC | 2 | 32 | 24 | 17 | 12 |
|  | AF | 3000 | 463 | 464 | 447 | 460 |
|  | SIBC | 0 | 0 | 0 | 0 | 0 |
| 累计条件 MSE 增大 | PC | 2 | 24 | 18 | 15 | 11 |
|  | AF | 3000 | 42 | 30 | 10 | 10 |
|  | SIBC | 0 | 0 | 0 | 0 | 0 |

注：三组指标均在评价窗口内按轨迹计数，NOM 各项为零。AF 的非零修正表示其估计输出偏离 NOM，不等同于报警。

当偏置幅值由 0.35 cm 减至 0.25 cm 时，SIBC 在正、负两组的启用率分别由 78.2%、76.6% 降至 43.6%、39.8%，对应的窗口平均 MSE 降幅由 6.14%、7.20% 降至 1.34%、1.28%。在已启动的正、负大偏置轨迹中，SIBC 首次补偿等待时间的中位数均为 334 个采样周期，PC 均为 205 个采样周期；中等正、负偏置下 SIBC 分别为 334 和 462 个采样周期。区间约束带来的保守性同时体现在较长的等待和较小的平均精度收益上。

单步与累计退化的计数也有差别。例如，正大偏置下 AF 有 463 条轨迹至少出现过一次单步条件 MSE 增大，累计条件 MSE 增大的有 42 条。在全部 2000 条偏置轨迹中，SIBC 有 1191 条启用，窗口内未观察到单步或累计条件 MSE 增大。中等正偏置组的高精度参照检验曾在 1/500 条轨迹上排除真参数；真参数保留是定理的充分条件，该事件需与实际输出退化分别统计。

另在 3000 条正常评价轨迹的完整 608 拍上统计误补偿。PC 有 2 条出现非零修正，SIBC 为 0 条，后者双侧 95% 精确二项置信区间上限约为 0.123%。

### 4.4　计算开销

在 Intel Core Ultra 9 285H 上，对正、负大偏置组各 10 条完整轨迹进行单进程、单计算线程回放。计时覆盖读取当前记录至输出估计的在线过程，物理轨迹生成与离线评价另计。12080 个普通拍的平均与第 95 百分位耗时分别为 0.020、0.032 ms；80 个检验拍分别为 2.33、11.93 ms。最大观测耗时为检验拍的 15.32 ms，低于 1 s 的采样周期。检验拍还需遍历候选起点与似然分段，上述 20 条回放给出的是样本耗时。

## 5　结论

针对随机触发后已发送量测中的未知恒定偏置，本文将可信记录提供的方向约束保存为各候选起点的幅值区间。在相邻两次成功检验之间，固定方向与逐拍更新的单位响应共同确定端点投影下界和限幅步长。对同时保留真参数的历史，数值检验判定正确时，每个非零修正均降低当拍条件 MSE。液位实验中，PC 与 AF 的平均 MSE 降幅较大，SIBC 的启用较迟，在两档幅值、两种符号的 2000 条轨迹中启用 1191 条，窗口内未观察到单步或累计条件 MSE 增大。幅值较小时，启用比例和平均精度收益均下降。上述保证依赖可信的发送与静默记录、触发后注入以及恒定幅值模型。

### 附录 A　参考预测归一化与分段凹性

记 $p_{0,t}$ 为无偏置预测密度，$p_{j,t}$ 为自初始时刻即叠加固定偏置的参考预测密度，六个参考幅值取 $\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}$。令 $\omega_{-1}=1$、$\omega_t=1/(t+2)$、$\eta_t=\omega_{t-1}-\omega_t$，取 $M_{j,-1}=0,E_{-1}=1$。对每个可能的当拍观测递推
$$
\begin{aligned}
M_{j,t}&=(M_{j,t-1}+\eta_t)p_{j,t}/p_{0,t},\\
E_t&=\omega_t+\tfrac16\sum_{j=1}^6M_{j,t},\quad q_t=p_{0,t}E_t/E_{t-1}.
\end{aligned}
$$
在无偏置分布支撑上，$q_t$ 为 $p_{0,t}$ 与各 $p_{j,t}$ 的非负混合。未归一化权重之和为 $\omega_t+\frac16\sum_j(M_{j,t-1}+\eta_t)=E_{t-1}$。故每一步参考预测归一化，连乘得到引理2的参考路径密度。发送密度在单个零点上的取值不影响积分。

对固定起点，幅值对数似然由凹二次项与各受影响发送的 $\log g(z_s-c_s-b)$ 之和构成。令 $h=Zr^2/2>0$，则
$$
(\log g)''(r)=Z\frac{e^h(1-2h)-1}{(e^h-1)^2}<0 .
$$
因 $e^h(1-2h)$ 从 1 起严格递减，各相邻零点之间的对数似然严格凹。驻点处的切线或端点导数符号可用于收紧该段最大值的上界。

## 参考文献

[1]	HAN D, MO Y, WU J, et al. Stochastic event-triggered sensor schedule for remote state estimation[J]. IEEE Transactions on Automatic Control, 2015, 60(10): 2661–2675. DOI: 10.1109/TAC.2015.2406975.

[2]	吴寒, 丁文杰, 杨文. 基于新息的网络化系统高效量化编码通信方法[J]. 华东理工大学学报（自然科学版）, 2026, 52(4): 543–552. DOI: 10.14135/j.cnki.1006-3080.20251214001.

[3]	FRIEDLAND B. Treatment of bias in recursive filtering[J]. IEEE Transactions on Automatic Control, 1969, 14(4): 359–367. DOI: 10.1109/TAC.1969.1099223.

[4]	LI M, HU Y, GUO J. State estimation for linear discrete-time systems with binary-valued quantized innovations against data tampering attacks[J]. Journal of the Franklin Institute, 2024, 361(8): 106817. DOI: 10.1016/j.jfranklin.2024.106817.

[5]	LI M, XUE W, ZHAO Y, et al. Remote state estimation with quantized communication against Markov tampering attack[J]. IEEE Transactions on Signal and Information Processing over Networks, 2026, 12: 452–463. DOI: 10.1109/TSIPN.2026.3672342.

[6]	CHEN K, SONG H, SHI P, et al. Probability-guaranteed distributed set-membership secure fusion estimation against nonlinear hybrid attacks[J]. IEEE Transactions on Automation Science and Engineering, 2025, 22: 5539–5550. DOI: 10.1109/TASE.2024.3424190.

[7]	HOWARD S R, RAMDAS A, MCAULIFFE J, et al. Time-uniform, nonparametric, nonasymptotic confidence sequences[J]. The Annals of Statistics, 2021, 49(2): 1055–1080. DOI: 10.1214/20-AOS1991.

## Constant-Bias Compensation Using Magnitude Intervals in Stochastic Event-Triggered Remote State Estimation

**Author(s):** ____________________

**Affiliation(s):** ____________________

**Abstract:**　We study remote state estimation when a constant bias of unknown onset and magnitude is added to measurements after the stochastic transmission decision. At prescribed test times, the receiver uses trusted transmission and silence records together with the received measurements to constrain the bias magnitude for each candidate onset. Between successful tests, the accepted direction stays fixed while the receiver updates the unit bias response and uses interval endpoints to determine a projection bound on the estimation bias and a correction step at each sample. Under the assumed model and correct continuous-parameter tests, for each fixed true parameter, with probability at least $1-\varepsilon$ every nonzero correction over a finite horizon reduces the current conditional mean-square error, jointly over the horizon. In a two-tank simulation, window-averaged squared estimation error decreased by 6.14% and 7.20% relative to the nominal estimator for biases of +0.35 cm and −0.35 cm, respectively, and 1,191 of 2,000 biased runs used a correction, with no observed one-step increase in conditional mean-square error within the evaluation window.

**Key words:**　stochastic event triggering; remote state estimation; constant bias; output compensation; conditional mean-square error
