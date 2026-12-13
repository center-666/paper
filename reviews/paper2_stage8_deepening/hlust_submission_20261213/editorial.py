"""Final journal text and matched comparisons from the locked 2000-step results."""
import re
import json
from pathlib import Path

def section(s, a, b, v):
    start=s.index(a)
    end=s.index(b,start+len(a))
    return s[:start]+v.rstrip()+"\n\n"+s[end:]

def polish(s,r):
    root=Path(__file__).resolve().parent
    f=r["fixed"]
    normal=r["normal"]
    timed=r["timing"]
    random=r["random"]
    strata=r["strata"]
    g=r["traffic"]
    pc=r["pc_9995"]
    for z in ("2","4"):
        assert f[z]["SIBC"]["n"]==8000 and random[z]["SIBC"]["n"]==6000
    fixed_bad=[f[z]["SIBC"]["full_tracks"] for z in ("2","4")]
    if any(fixed_bad):
        zh="两档分别有 %d 和 %d 条仿真轨迹在 2 000 步内出现单步条件均方误差增大"%tuple(fixed_bad)
        s=s.replace("2 000 步仿真时域内均未观察到单步条件均方误差增大",zh)
        s=s.replace("且 SIBC 在全部固定起点攻击轨迹中均未出现单步条件 MSE 增大",zh)
        s=s.replace("with no observed single-step conditional MSE increase over the 2000-step horizon",f"with single-step conditional MSE increases in {fixed_bad[0]} and {fixed_bad[1]} trajectories over 2000 steps")
    s=s.replace("，按式（6）、（7）求步长","，按式（6）、（8）求步长")
    s=s.replace("采用附录 A 的门限","采用式（10）的在线门限")
    s=s.replace("**定理 1**","**定理 1（有限时域补偿性能）**").replace("**引理 1**","**引理 1（恒定偏置攻击下的估计偏差递推关系）**").replace("**命题 1**","**命题 1（可补偿条件与最优限幅补偿律）**")
    s=s.replace("**步骤 1　每步递推。**","**步骤 1　标称滤波与偏差响应递推（每步）。**").replace("**步骤 2　收到量测时更新方向和区间。**","**步骤 2　方向与区间更新（量测到达时）。**").replace("**步骤 3　每步计算补偿量。**","**步骤 3　输出补偿（每步）。**")
    s=s.replace("式（6）将内层最小化化为","由区间端点计算的最小投影可将目标函数化为").replace("因此，步长解由下式给出。","")
    s=s.replace(r"\mathbf{Q} \succcurlyeq 0",r"\mathbf{Q}\succeq\mathbf{0}")
    s=s.replace(r"b = e_{s}",r"b = \tilde{y}_{s}")
    s=s.replace("增量方差由 900 条独立开发轨迹比较 4 个候选值后选定","增量方差沿用独立开发试验从四个候选值中选定的取值")
    s=s.replace("随机攻击仿真轨迹长 1 000 步","随机攻击仿真轨迹长 2 000 步")
    s=s.replace("最坏情形条件 MSE","最坏情形下的条件 MSE")
    s=s.replace("the worst-case conditional MSE","the worst-case conditional mean-square error (MSE)")
    s=s.replace("Every nonzero correction reduces","On the same event, every nonzero correction reduces")
    s=s.replace("为未知攻击幅值与单位偏置响应的乘积","为未知攻击幅值与单位偏置响应的乘积")
    s=s.replace("的线性解耦递推关系","的递推关系")
    s=s.replace("；当其非零时，取","。当网格最大对数似然比超过门限且候选偏差非零时，取")
    s=s.replace("门限随观测信息更新，无需用无攻击样本离线标定。","门限随观测信息在线更新，真实参数的有限时域保留概率见附录 A。")
    # Restore the two-stage mapping explicitly, with its equation on a separate line.
    s=section(s,"将标称滤波与已知攻击参数时的滤波相减","**引理 1",r"""令 $\mathbf F_t=(\mathbf I-\mathbf K_t\mathbf C)\mathbf A$。从首个受攻击量测到达时刻 $t_j$ 起，估计偏差以 $\boldsymbol{\delta}_{t_j-1}=\mathbf 0$ 为初值，满足

$$\boldsymbol{\delta}_t=\mathbf F_t\boldsymbol{\delta}_{t-1}+\gamma_t\mathbf K_t b.$$

收到量测时，滤波增益将当步偏置引入估计。未触发时，已有偏差按 $\mathbf F_t$ 传播。由此可以递推单位幅值的响应，对各候选幅值共用同一滤波增益。""")
    s=s.replace("其中，$\\mathbf{F}_{t} = \\left( \\mathbf{I} - \\mathbf{K}_{t}\\mathbf{C} \\right)\\mathbf{A}$，","其中，")
    s=s.replace(r"\Delta_{t} \geq \Vert \mathbf{a}_{t} \Vert_{2}^{2},\quad 0 \leq t < T.",r"\Pr_{\theta}\!\left\{\Delta_t\geq\|\mathbf a_t\|_2^2,\ \forall\,0\leq t<T\right\}\geq1-\varepsilon.")
    s=s.replace("以至少 $1 - \\varepsilon$ 的概率，各时刻同时满足","有")
    s=s.replace("保存的区间仅反映历次确认的投影约束，区间内的幅值未必都满足本步的似然条件。","恒定攻击幅值须满足历次确认的约束，故端点可跨步保存。量测到达时用正下界 $\\zeta$ 检验方向，每个采样时刻用保存的区间和当前单位响应重算 $s_t$。")
    s=s.replace("**在线门限。**"+s.split("**在线门限。**",1)[1].split("**多次检验的概率界。**",1)[0],"") if "**在线门限。**" in s else s
    s=s.replace(r"以下比较在相同观测序列上",r"以下比较在相同观测序列上")
    s=section(s,"图 2 取","![](figures/fig2_mechanism.png)",r"""图 2 给出 $Z=2\text{ cm}^{-2}$、$b=+0.35\text{ cm}$ 的一条仿真轨迹。第 50 步注入偏置后，接收端保持标称输出，直至第 231 步确认共同补偿方向。此后连续 16 步未触发，单位偏置响应随滤波递推衰减，补偿步长平滑回落。第 248 步量测到达后步长再次上升。可见，即使攻击幅值恒定，补偿量也需随当前估计偏差调整。图 2（d）中，逐步计算的条件均方误差改善量均不低于在线下界，非零补偿时下界为正，与定理 1 一致。""")
    name="### 4.3　估计精度与条件误差"
    first=("SIBC 的检验门限由系统模型和观测信息在线确定，无需无攻击样本离线标定。"
        f"在两档固定起点攻击试验中，攻击后 512 步的平均 MSE 较标称滤波分别降低 {f['2']['SIBC']['reduction']:.1f}% 和 {f['4']['SIBC']['reduction']:.1f}%。"
        +("每档 8 000 条仿真轨迹在 2 000 步内均未观察到单步条件均方误差增大。" if not any(fixed_bad) else f"全程分别有 {fixed_bad[0]} 和 {fixed_bad[1]} 条仿真轨迹出现单步条件均方误差增大。")
        +r"表 1 分别统计窗口内及全程至少发生一次单步条件均方误差增大的仿真轨迹数。实际窗口误差按两液位的平方误差之和计算，两类误差比较的数值余量均为 $10^{-10}\text{ cm}^2$。")
    s=section(s,name,"**表 1",name+"\n\n"+first)
    s=section(s,"SIBC 无需无攻击样本离线标定检验门限。","将 PC 门限提高至",
        r"""图 3 中，SIBC 需等待方向得到确认，早期误差下降慢于 PC。在 $Z=4\text{ cm}^{-2}$ 下，SIBC 后期逐渐接近 PC，窗口平均 MSE 低于 AF。两档试验中，SIBC 的实际窗口误差高于标称滤波的轨迹比例也低于 PC 和 AF。少数轨迹的实际误差仍随当次后验残差波动，条件均方误差则衡量给定观测信息下补偿的期望改善量。""")
    s=s.replace("窗口/2 000 步内出现单步条件 MSE 增大的轨迹数分别为","出现单步条件均方误差增大的轨迹数（窗口内／全程）分别为")
    s=s.replace("处于相近水平","可直接对照")
    s=s.replace("在窗口内发生首次补偿的轨迹中，首次补偿前平均收到受攻击量测","在全程发生非零补偿的轨迹中，从注入偏置至首次补偿（含当步）平均收到受攻击量测")
    # Put the stratum details in Table 2, not a long list of results in the prose.
    start=s.index("| $Z$ | 步长")
    end=s.index("## 5　结论",start)
    tab=["| $Z$ | 幅值 / cm | 步长 | MSE 降幅 / % | 窗口 / 全程¹ | 窗口误差² | 启用率 / % |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    for z in ("2","4"):
        for i,(label,group) in enumerate([("全部",{"point":random[z]["point_step"],"interval":random[z]["SIBC"]})]+
                [(label,group) for label,group in zip(("0.10–0.20","0.20–0.30","0.30–0.35"),strata[z])]):
            for key,step in (("point","点估计"),("interval","区间")):
                x=group[key]
                tab.append(f"| {z if i==0 and key=='point' else ''} | {label if key=='point' else ''} | {step} | {x['reduction']:.2f} | {x['window_tracks']} / {x['full_tracks']} | {x['actual_tracks']} | {100*(1-x['inactive']/x['n']):.2f} |")
    tab.append("\n注　每档 6 000 条随机起点仿真轨迹，各幅值组含 2 000 条。¹ 在 512 步窗口和 2 000 步全程内至少出现一次单步条件均方误差增大的轨迹数。² 实际窗口估计误差高于标称滤波的轨迹数。启用率为窗口内出现非零补偿的比例。")
    price=[random[z]["point_step"]["reduction"]-random[z]["SIBC"]["reduction"] for z in ("2","4")]
    risks=[100*(1-random[z]["SIBC"]["window_tracks"]/random[z]["point_step"]["window_tracks"]) for z in ("2","4")]
    weights=r["normal_false_start_peaks"]
    words=(f"在相同补偿时刻和方向下，采用区间步长使两档试验的平均 MSE 降幅分别减少 {price[0]:.2f} 和 {price[1]:.2f} 个百分点，"
      f"窗口内发生单步条件均方误差增大的轨迹数则分别减少 {risks[0]:.1f}% 和 {risks[1]:.1f}%。实际窗口估计误差高于标称滤波的轨迹数均减少一半以上。"
      "两种步长的差异主要出现在小幅值组。该组在窗口内的启用率最低，反映了微弱偏置下确认方向所需的等待。"
      "当观测仍与较宽的幅值范围相符时，点估计可能高估偏差，区间步长只修正各候选偏差沿给定方向共有的分量。")
    loss="在每档 10 000 条无攻击仿真轨迹中，两种步长在相同轨迹上误启动。"
    for z in ("2","4"):
        x=weights[z]
        loss+=f"在 $Z={z}$ 下，区间步长和点估计步长的最大单步条件损失分别为 {x['interval_peak']*1000:.2f} 和 {x['point_peak']*1000:.2f} "+r"$\times10^{-3}\text{ cm}^2$。"
    bad=r["false_starts"]
    lines=[]
    for z in ("2","4"):
        a=bad[z]
        if a:
            lines.append(f"$Z={z}$ 时有 {len(a)} 条仿真轨迹在攻击前误启动，各轨迹全程出现单步条件均方误差增大的累计步数为 {min(t['full_harm_steps'] for t in a)}–{max(t['full_harm_steps'] for t in a)} 步，"
                f"单步损失峰值为 {1000*min(t['peak_loss_cm2'] for t in a):.3f}–{1000*max(t['peak_loss_cm2'] for t in a):.3f} "+r"$\times10^{-3}\text{ cm}^2$。")
    s=s[:start]+"\n".join(tab)+"\n\n"+words+"\n\n"+loss+"\n\n随机起点试验也揭示了误选方向的代价。"+"".join(lines)+"定理 1 约束误启动的概率，误启动后的持续时间仍需单独考察。\n\n"+s[end:]
    s=s.replace("**摘要**　针对","**摘要**　针对").replace("的条件偏差记为","的条件偏差记为")
    audit=json.loads((root/"data/continuous_check_100.json").read_text())
    assert audit["missed_or_unresolved"]==0 and audit["action_difference"]<1e-12
    s=s.replace("不构成对全部浮点舍入误差的形式化证明。",
        "不构成对全部浮点舍入误差的形式化证明。"
        f"在两档各 50 条仿真轨迹的 2 000 个采样步上复核正式实现，独立导数检验核查了 {audit['accepted']:,} 个通过的投影下界，未发现被排除区间中仍满足似然门限的幅值。")
    return s
