"""Last pass on the final source using only measured data."""
from pathlib import Path
import re,json
import numpy as np
HERE=Path(__file__).resolve().parent
def run():
    p=HERE/'manuscript.md';s=p.read_text(encoding='utf8')
    stats=json.loads((HERE/'data/final_statistics.json').read_text())
    horizon=json.loads((HERE/'experiment_3000_pilot/pilot_results.json').read_text())
    rows={z:[r for r in horizon if r['Z']==z] for z in (2,4)}
    assert all(all(r['window_mse']==rr[0]['window_mse'] for r in rr) for rr in rows.values())
    assert all(min(rr,key=lambda r:r['attack_mse'])['horizon']==3000 for rr in rows.values())
    para=("为考察等待期在较长运行时段中所占比重，每档从四个固定偏置组按编号各取前 25 条仿真轨迹，共 100 条，"
       "延长至 3 000 步并比较同一条轨迹的三个时域。若均在第 50–561 步评价，三个时域内的 SIBC 平均 MSE 完全相同。"
       "从攻击开始一直平均到各自终点时，1 000、2 000、3 000 步下的平均 MSE 在 $Z=2$ 时分别为 "
       + "、".join(f"{r['attack_mse']:.5f}" for r in rows[2])+" cm²，在 $Z=4$ 时分别为 "
       + "、".join(f"{r['attack_mse']:.5f}" for r in rows[4])+" cm²。"
       "两档均以 3 000 步的攻击后平均 MSE 最低，此时平均值中已有补偿的时刻占比更高。")
    s=s.replace('### 4.4',para+'\n\n### 4.4',1)
    best=[min(rows[z],key=lambda r:r["attack_mse"]) for z in (2,4)]
    long_zh=(f"在每档 100 条配对轨迹的时域比较中，3 000 步的攻击后平均 MSE 最低，分别为 {best[0]['attack_mse']:.5f} 和 {best[1]['attack_mse']:.5f} cm²。")
    s=s.replace("随机起点同条件步长对照表明，区间步长可减轻小幅值攻击下的过量补偿。","随机起点对照中，区间步长减轻了小幅值攻击下的过量补偿。"+long_zh,1)
    long_en=(f" Among 100 matched trajectories per trigger setting, the mean MSE from attack onset to the end of the run was lowest at 3000 steps, at {best[0]['attack_mse']:.5f} and {best[1]['attack_mse']:.5f} cm², respectively.")
    s=s.replace("Matched random-onset comparisons show that interval-based steps mitigate overcompensation under small biases.","Matched random-onset comparisons show that interval-based steps mitigate overcompensation under small biases."+long_en,1)
    s=s.replace("称满足称满足","称满足").replace("。的参数在本步可行。","。")
    s=s.replace("，因此，后续","。后续").replace("传播。两项作用均与恒定攻击幅值线性相关。","传播。")
    s=s.replace("**检验投影下界。**","**检验补偿方向的有效性。**").replace("**收紧幅值区间。**","**更新攻击幅值区间。**")
    s=s.replace("先说明确定性性能。","给定真实攻击参数仍被保留的观测序列。").replace("再说明真实参数在有限时域内被保留的概率。","")
    s=s.replace("由式（6）可得$","由式（6）可得 $")
    s=s.replace(r"输出限幅 $",r"输出限幅 $")
    # Put the optimization first and the endpoint reduction directly underneath.
    a=s.index("令 $q_{j,t}");b=s.index("给定补偿方向后",a);c=s.index("式（6）将",b) if "式（6）将" in s[b:] else s.index("由区间端点计算",b)
    obj=s[b:c].replace(r"2\lambda bq_{j,t}",r"2\lambda b\mathbf d^{\mathsf T}\mathbf G_{j,t}").replace(r"\tag{7}",r"\tag{6}")
    obj=obj.replace(r"\},\qquad \bar{\lambda}=\frac{a_{\max}}{\|\mathbf d\|_1}.",r"\}.")
    obj=obj.replace("对应的最坏情形优化问题为",r"记 $\bar{\lambda}=a_{\max}/\|\mathbf d\|_1$，需求解")
    endpoints=s[a:b].replace(r"\tag{6}",r"\tag{7}")
    tail=s[c:]
    s=s[:a]+obj+endpoints+tail
    s=s.replace("由式（4）和（6）","由式（4）和（7）").replace("按式（6）、（7）求步长","按式（7）、（8）求步长").replace("按式（6）、（8）求步长","按式（7）、（8）求步长").replace("由式（6）可得","由式（7）可得")
    s=s.replace("可将目标函数化为","可将式（6）的目标函数化为")
    s=s.replace("参照","参照").replace("根据历次", "根据历次")
    s=s.replace("当 $s_{t} \\leq 0$ 时，取 $\\lambda_{t} = 0$。",r"据此，$s_t>0$ 时取 $\mathbf a_t=\min\{s_t,\bar{\lambda}\}\mathbf d$；$s_t\leq0$ 时取 $\mathbf a_t=\mathbf 0$。")
    s=s.replace("在第 10", "在第 10")
    s=s.replace(r"b = e_{s}",r"b = \tilde{y}_{s}")
    s=s.replace(r"补偿前后的条件均方误差之差记为 $\Delta_t$。",r"定义 $\Delta_t=J_t(\hat{\mathbf x}_t)-J_t(\hat{\mathbf x}_t^{\mathrm c})$。")
    s=s.replace("补偿量二范数的平方。","补偿量二范数的平方。")
    s=s.replace("求解最坏","求解最坏")
    s=s.replace(r"空集时，",r"空集时，")
    s=s.replace("远端监测输出的附加安全补偿层","远端监测输出的附加保护层")
    s=s.replace("均远低于 1 s 采样周期","各样本的实测耗时均低于 1 s 采样周期")
    s=s.replace("在 100 条 2 000 步固定起点计时轨迹中","对并行批次中每档前 50 条正向大偏置轨迹的接收端单线程耗时作统计")
    s=s.replace("对真实观测信息", "对真实观测信息")
    s=s.replace("该预测值仍可能受先前受攻击量测影响。","先前受攻击的量测仍可能改变该预测值。")
    s=s.replace("由此可以递推单位幅值的响应，对各候选幅值共用同一滤波增益。","因此只需递推单位幅值的响应，各候选幅值共用同一滤波增益。")
    s=s.replace("由式（6）和","由式（7）和")
    s=s.replace("展开条件均方误差差得","展开条件均方误差之差得")
    s=s.replace("无攻击时，两档 SIBC 分别有 7 条和 11 条轨迹出现非零补偿。","")
    s=s.replace(r"平均收到受攻击量测",r"平均收到受攻击量测")
    s=s.replace("图 2（d）","图 2（d）")
    s=s.replace(r"因而条件均方误差改善量可写为",r"因而条件均方误差改善量可写为")
    # Avoid a display longer than a journal column.
    s=s.replace(r"&=\mathbb{E}_\theta\left[\|\boldsymbol{e}_t\|_2^2-\|\boldsymbol{e}_t-\boldsymbol{a}_t\|_2^2\mid\mathcal{H}_t\right]",r"&=\mathbb{E}_\theta[\|\boldsymbol{e}_t\|_2^2-\|\boldsymbol{e}_t^{\mathrm c}\|_2^2\mid\mathcal{H}_t]")
    s=s.replace(r"因此，第一层确定性结论在整个有限时域内同时成立。","因此式（15）在该事件上成立。")
    s=s.replace("该概率结论不排除","该概率结论不排除")
    p.write_text(s,encoding='utf8',newline='\n')
if __name__=='__main__': run()
