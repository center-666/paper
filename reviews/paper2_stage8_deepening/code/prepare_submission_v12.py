"""Apply the v12 notation and editorial changes to the immutable v11 source."""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
s=(ROOT/"manuscript_submission_v11.md").read_text(encoding="utf8")

def change(old,new):
    global s
    if old not in s:
        raise ValueError("Missing editorial target: "+old[:100])
    s=s.replace(old,new,1)

def section(left,right,new):
    global s
    start=s.index(left);end=s.index(right,start)
    s=s[:start]+new+s[end:]

abstract="针对单传感器随机事件触发远程状态估计中量测数据触发发送后遭受未知起点与未知幅值恒定偏置攻击的问题，提出一种非侵入式输出端幅值区间安全补偿方法。首先，基于发送量测与静默事件的混合条件分布建立线性偏置解耦模型，并借助因果参考预测似然比构造满足全更新时刻覆盖的相容参数集，利用对数似然的分段严格凹性求解线性方向误差约束。其次，将方向约束反演为逐起点的恒定偏置幅值区间以保留跨发送步的幅值相关性，证明了传统半空间传播失效后固定幅值区间传播仍保持正误差投影下界的充分条件，揭示了同向发送强化与静默期衰减的演化特性，进而设计了满足输出限幅的单步安全补偿律。最后，在双容液位过程与弱不稳定二维系统上的蒙特卡洛仿真表明：所提方法无需离线正常样本阈值标定，在相容集同时覆盖事件上可保证逐时刻条件均方误差非恶化；大偏置工况下，其有效补偿步数较半空间法分别提升近4倍与20倍以上，单次608步仿真平均耗时仅29.75 ms，且在偏置缓慢衰减下引入漂移松弛可有效消除标称下界越界。"
section("**摘　要**","**关键词**","**摘要：**　"+abstract+"\n\n")
change("**关键词**","**关键词：**")
change("**中图分类号**　TP273　　　　　　　　　**文献标志码**　A","**中图分类号：**TP273　　　　　　　　　**文献标志码：**A")
s=re.sub(r"本文其余部分组织如下：第 1 节.*?第 5 节总结全文。","",s)
change("用 $\\bar z_t$ 表示当前时刻更新所用的量测","令 $c_t$ 表示收发两端共享的触发中心（定义见第1.2节），用 $\\bar z_t$ 表示当前时刻更新所用的量测")
change(r"\min\{lh_i,uh_i\}\le0. \tag{12}",r"\min\{lh_i,uh_i\}\le0, \tag{12}")
change("其中 $\\mathbb Q$ 为由因果参考预测密度 $q_t$ 生成的概率分布。证毕。",
       "其中 $\\mathbb Q$ 为由因果参考预测密度 $q_t$ 生成的概率分布。证毕。\n\n引理2给出了有限预设更新集合上的同时覆盖保证，无论集合内包含多少次更新，真参数至少一次被误排除的概率均不超过$\\varepsilon$。该性质使方向约束可直接使用当前相容参数集，提供无需正常样本阈值标定的非渐近统计依据。")
change("本文据此引入可能的攻击起点。","本文采用起点为0的固定幅值条件模型作为参考核，并按下式因果加权。")
change("对 $N_b$ 个参考幅值中的第 $j$ 个分量定义单步密度比 $\\Lambda_{j,t}$ 及递推量",
       "对$N_b$个参考幅值$\\{b_j\\}_{j=1}^{N_b}$，以式（4）的起点0条件模型定义参考单步密度比\n$$\n\\Lambda_{j,t}=\\frac{p_{(0,b_j),t}(O_t\\mid\\mathcal H_{t-1},r_t)}{p_{0,t}(O_t\\mid\\mathcal H_{t-1},r_t)},\n$$\n其中参考滤波器从$t=0$起递推，$p_{0,t}$为无攻击条件密度。再定义递推量")
change("其中 $E_{-1}=1$","其中$E_{-1}=1$、$\\alpha_{-1}=1$")
change("保留通过低投影参数排除检验的候选阈值。","取通过检验的最大阈值作为当前方向约束。方向构造与多档检验均为同一相容参数集$\\mathcal C_t(\\varepsilon)$的确定性投影，在引理2的共同覆盖事件上同时成立，无需额外增加参数遗漏概率预算。")
change("由 $bs_{k,\\tau}\\ge\\zeta_\\tau$ 及正比例因子条件，取所有保留起点的最小值即得结论。证毕。",
       "由 $bs_{k,\\tau}\\ge\\zeta_\\tau$ 及正比例因子条件，取所有保留起点的最小值即得结论。证毕。\n\n定理1说明，HS独立放宽每次发送幅值，可引入恒定偏置模型中无法同时发生的不利组合，使旧约束失去正下界。FI保留同一起点下前后发送共有的幅值，在满足同向投影条件时获得正增益，从而延长原方向约束的有效时域。")
change("**算法1　固定幅值区间补偿**","**算法1　固定幅值区间补偿**\n**Algorithm 1　Fixed-interval bias compensation**\n")
change("4. 每个时刻按式（10）计算投影下界。若为正，则按式（14）生成限幅补偿并复核实际输出对应的改善下界，否则取 $a_t=0$。",
       "4. 每个时刻对各保留方向按式（10）计算投影下界。对下界为正的方向按式（14）生成限幅补偿，复核实际输出的改善下界并选取其中最大者作为区间法可行补偿量；否则取$a_t=0$。")
change("共进行130次独立蒙特卡洛仿真。","共进行130次独立蒙特卡洛仿真。仿真长度为608步，攻击组的评估窗口为$[k,k+511]$，正常组为$[50,561]$；集合更新时刻、$\\varepsilon$、$a_{\\max}$和$\\eta$沿用算例1的数值（无量纲）。参考偏移为已知独立微扰，$r_0=0$、$|r_t|<0.011629$。大偏置与微弱偏置分别为0.25、0.10，微弱偏置在$k=50$和$k=96$各取8次。")
section("即使HS已利用单侧偏置符号","![](submission_evidence/v11_figures/decay_2panel.png)",
        "在单侧先验$[0,0.25]$下，若$h_i>0$，HS独立扣减的最小增量为0；FI经式（9）收紧且$L_{k,\\tau}>0$时，可增加至少$L_{k,\\tau}h_i$的投影。该差异有助于解释两法在后续发送后的持续性差别。早、晚期大偏置的有效步数分别由3.9、2.7步增至97.1、89.2步，配对改善区间均为正，早期组有33/56次持续有效至评估结束。两组共66次大偏置仿真中，HS和FI均未出现累计条件MSE恶化（0/66）；微弱偏置和正常工况均未启动补偿。\n\n")
change("从双容正向大偏置工况抽取12次独立仿真，","按冻结注册顺序，选用双容正向大偏置工况编号0–11的12次独立仿真，")
change("在下游投影下界中扣除漂移余量","50%衰减时取$\\kappa_b=1/2920\\approx3.425\\times10^{-4}$ cm/步。在下游投影下界中扣除漂移余量")
change("将评估窗内下界越界次数由28次降至0次","在两法各1202次非零补偿下界核验中，将越界次数由28次（2.3%）降至0次")
change("将该漂移松弛约束纳入上游相容参数集覆盖证明将作为后续研究重点。","该余量仅补偿集合更新后的下游漂移，尚未计入更新前的历史漂移及其对上游覆盖的影响，完整覆盖证明将作为后续研究重点。")
section("## 5　结论","## Interval-Based",
"""## 5　结束语

针对单传感器随机事件触发远程状态估计中触发发送后恒定偏置攻击的安全补偿问题，本文提出非侵入式输出端幅值区间补偿方法。发送量测与静默事件的混合条件分布给出名义估计偏差与偏置幅值的线性解耦关系，因果参考预测似然比据此构造全更新时刻同时覆盖的相容参数集。利用对数似然的分段严格凹性获得方向约束，并将其反演为逐起点幅值区间，保留跨发送步的幅值相关性。本文给出半空间传播失效后固定幅值区间传播仍保持正投影下界的充分条件，分析同向发送增强与静默期传播，并在同时覆盖事件上构造满足输出限幅的条件均方误差非恶化补偿律。

双容液位过程与弱不稳定二维系统的蒙特卡洛仿真中，大偏置下有效补偿步数达到半空间法的近4倍和20倍以上，且未见正常误补偿与累计条件恶化。方法无需离线正常样本阈值标定，双精度实现每次608步仿真平均耗时29.75 ms。偏置缓慢衰减时，下游漂移松弛基本保留补偿续航并消除了已测样本的标称下界越界。后续将研究变幅偏置的同时覆盖证明，以及模型摄动、触发检验前攻击和闭环反馈耦合对补偿性能的影响。

""")
change("| - |","| 不适用 |")
s=s.replace("| - |","| 不适用 |").replace("v11_figures","v12_figures")
change("注：正向样本自第515时刻起连续有效44步；负向样本自第386时刻起连续有效15步。",
       "注：(a)正向大偏置$b=+0.35$ cm，自第515时刻起连续有效44步；(b)负向大偏置$b=-0.35$ cm，自第386时刻起连续有效15步。")
change("**Fig. 4　Effective compensation steps and lower-bound exceedances under bias decay**",
       "**Fig. 4　Effective compensation steps and lower-bound exceedances under bias decay**\n注：(b)两法分别核验1202个非零补偿时刻的下界。")
# Place the first experiment figure before the method-definition paragraph so the
# full-width block can use the remaining space on the preceding page.
fig_start=s.index("![](submission_evidence/v12_figures/two_tank_dynamics.png)")
fig_end=s.index("图2(a)",fig_start)
figure=s[fig_start:fig_end]
s=s[:fig_start]+s[fig_end:]
where=s.index("双容液位偏差模型的状态矩阵")
s=s[:where]+figure+s[where:]
# Typeset matrix/vector variables only inside math spans. Protect operator names and alphabets.
def bold_math(expr):
    protected={}
    def hold(m):
        key=f"§{len(protected)}§";protected[key]=m[0];return key
    expr=re.sub(r"\\(?:begin|end)\{[^{}]*\}|\\(?:mathsf|mathrm|mathbb|mathcal|mathbf|operatorname|text|boldsymbol)\s*\{[^{}]*\}|\\(?:mathcal|mathbb)\s+[A-Za-z]",hold,expr)
    def token(m):
        word=m[0];after=expr[m.end():]
        if word=="A" and re.match(r"_(?:t|\{\\tau,t\})",after):return word
        if word=="I" and re.match(r"_\{k,",after):return word
        if word=="a" and re.match(r"_\{?\\?max",after):return word
        if word=="u" and not re.match(r"_(?:t|\{t)",after):return word
        if word in {"X","A","B","C","P","Q","W","I","K","F","x","w","m","H","d","a","u",r"\mu",r"\delta",r"\Phi"}:
            return r"\boldsymbol{"+word+"}"
        return word
    expr=re.sub(r"\\[A-Za-z]+|[A-Za-z]",token,expr)
    for key,value in protected.items():expr=expr.replace(key,value)
    expr=re.sub(r"\\le(?![A-Za-z])",r"\\leqslant",expr)
    expr=re.sub(r"\\ge(?![A-Za-z])",r"\\geqslant",expr)
    expr=expr.replace(r"\mathbb E",r"\mathrm{E}").replace(r"\mathbf1",r"\mathbf{1}")
    expr=expr.replace(r"_\boldsymbol{W}",r"_{\boldsymbol{W}}")
    return expr
# References and English prose remain untouched.
s=re.sub(r"\$\$(.*?)\$\$|\$([^$\n]+)\$",lambda m: "$$"+bold_math(m[1])+"$$" if m[1] is not None else "$"+bold_math(m[2])+"$",s,flags=re.S)
# Update English abstract to mirror the revised Chinese scope and probability condition.
en_start=s.index("**Abstract**")
en_end=s.index("**Key words**",en_start)
s=s[:en_start]+"""**Abstract**　A nonintrusive output compensation method is developed for single-sensor stochastic event-triggered remote estimation under constant-bias attacks of unknown onset and magnitude after transmission. The joint conditional distribution of measurements and silent events yields a linear bias-response model. A causal predictive likelihood ratio defines a compatible parameter set with simultaneous coverage at all prescribed update times, and piecewise strict concavity of the log likelihood allows linear directional constraints to be computed. Inverting these constraints into onset-specific bias intervals preserves the common magnitude across transmissions. A sufficient condition is established under which fixed-interval propagation retains a positive error-projection bound after half-space propagation loses its positive bound. Same-direction transmissions and silent-period evolution are analyzed, and an output-limited compensation law guarantees non-increasing conditional mean-square error on the simultaneous coverage event. Monte Carlo simulations of a two-tank process and a weakly unstable two-dimensional system show that the method requires no offline threshold calibration on attack-free data. Under large biases, effective compensation lasts nearly four times and more than twenty times as long as with half-space propagation, respectively. A 608-step simulation takes 29.75 ms on average. Under slowly decaying bias, downstream drift relaxation eliminates observed violations of the nominal lower bound while largely preserving effective compensation duration.

"""+s[en_end:]
# Put the English front matter after the bibliography.
start=s.index("## Interval-Based")
end=s.index("## 参考文献",start)
english=s[start:end].strip()
s=s[:start]+s[end:].rstrip()+"\n\n"+english+"\n"
s=s.replace("**Abstract**","**Abstract:**").replace("**Key words**","**Key words:**")
english_title="## Interval-Based Compensation for Constant Bias in Stochastic Event-Triggered Remote Estimation"
s=s.replace(english_title,english_title+"\n\n**Author(s):** ____________________\n\n**Affiliation(s):** ____________________")

(ROOT/"manuscript_submission_v12.md").write_text(s.rstrip()+"\n",encoding="utf8")
