"""Assemble the two-column paper from the paired replay, frozen comparators and timing."""
import csv
import json
from pathlib import Path
import re
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from render_manuscript import build
from audit_figure_bounds import audit

def main():
    rows=list(csv.DictReader((HERE/"summary.csv").open(encoding="utf8-sig")))
    result={(r["group"],r["method"]):r for r in rows}
    cases=("normal","large_positive","large_negative","medium_positive","medium_negative")
    labels=("0","+0.35","−0.35","+0.25","−0.25")
    methods=("NOM","PC-window","Augmented","SIBC")
    def val(group,name,key,fmt=".2f"):
        return format(float(result[group,name][key]),fmt)
    gp,gn,mp,mn=cases[1:]
    sp,sn,sm,sw=[val(c,"SIBC","percent") for c in cases[1:]]
    text=[ "# 随机事件触发远程估计的区间偏置补偿",
       f"**摘要：**　针对随机事件触发后量测载荷受到未知恒定偏置的问题，提出一种区间偏置补偿方法。接收端利用可信发送与静默记录约束各候选起点的偏置幅值，再由单位偏置响应计算估计偏差的投影下界，确定补偿步长。在给定模型下，证明有限时域内条件均方误差不增加的概率保证。二维耦合液位数值例中，正、负强偏置下窗口平均均方误差较标称估计分别降低{sp}%和{sn}%，中等偏置下降幅为{sm}%和{sw}%。强偏置下，已启用补偿轨迹的中位等待均为334个采样周期，校准点补偿为205个周期。风险约束降低了估计精度收益，也减少了条件误差增大的情形。",
       "**关键词：**　随机事件触发；远程状态估计；偏置攻击；偏置补偿；条件均方误差",
       "**中图分类号：** TP273　　　　　　　　　**文献标志码：** A",
       (HERE/"body.md").read_text(encoding="utf8").strip(),
       "### 4.2　估计精度与补偿风险",
       "表1　不同偏置下的窗口MSE与相对降幅　Table 1　Window MSE and reduction relative to NOM"]
    header="| 偏置/cm | 轨迹数 | NOM | PC | AF | SIBC |\n|---|---:|---:|---:|---:|---:|\n"
    table=[]
    for case,label in zip(cases,labels):
        entries=[val(case,"NOM","mse",".5f")]
        for m in methods[1:]:
            entries.append(val(case,m,"mse",".5f")+" ("+val(case,m,"percent",".3f")+")")
        table.append("| "+" | ".join([label,result[case,"NOM"]["n"],*entries])+" |")
    text.extend([header+"\n".join(table),"表中MSE单位为 cm²，括号内为相对NOM降幅（%）；负值表示平均误差增大。",
        f"强正偏置下，SIBC相对NOM的配对平均MSE改善为{val(gp,'SIBC','improvement','.5f')} cm²，轨迹配对双侧95%区间为[{val(gp,'SIBC','ci_low','.5f')}, {val(gp,'SIBC','ci_high','.5f')}] cm²。PC在正负强偏置下的平均降幅分别为{val(gp,'PC-window','percent')}%和{val(gn,'PC-window','percent')}%。图2显示同一液位轨迹在稀疏发送下的误差变化；图3按各符号全部500条轨迹给出逐时平均结果。",
        "![图2　正偏置首条轨迹的两状态估计误差（估计值减真实值）。实竖线为偏置起点，点线为四次检验，三角标记为SIBC首次补偿，底部短线为发送。Fig. 2　Component errors, transmissions, tests and first correction.](figures/errors.png)",
        "![图3　正、负强偏置下逐时刻平均MSE，每个面板含500条轨迹及全部未启用补偿的样本，纵轴同尺度。Fig. 3　Mean squared errors under positive and negative biases.](figures/mse.png)",
        "表2　评价窗口内补偿启用与条件误差退化　Table 2　Correction activation and conditional MSE deterioration"])
    tab=["| 偏置/cm | 轨迹数 | NOM | PC | AF | SIBC |","|---|---:|---:|---:|---:|---:|"]
    for case,label in zip(cases,labels):
        cells=[" / ".join(result[case,m][key] for key in ("active","single","cumulative")) for m in methods]
        tab.append("| "+" | ".join([label,result[case,"NOM"]["n"],*cells])+" |")
    time=json.loads((HERE/"timing.json").read_text())
    text.extend(["\n".join(tab),
       "每格依次为至少一次非零补偿、至少一次单步条件退化、累计条件退化的轨迹数，分母见第二列。三项分别统计，同一轨迹可同时计入多项。",
       f"正、负强偏置下，PC分别有{result[gp,'PC-window']['cumulative']}和{result[gn,'PC-window']['cumulative']}条轨迹累计条件MSE增大；正强档最差轨迹的累计条件改善为{val(gp,'PC-window','worst_cumulative','.3f')} cm²。SIBC在这两组分别有391和383条轨迹启用补偿，均未观察到单步或累计条件退化。中等偏置下，激活比例降至218/500和199/500。已激活轨迹中，正、负中档的首次等待中位数分别为334和462个采样周期。",
       "正常组608步内，SIBC误补偿为0/3000，双侧95%精确二项区间上限为0.123%；PC为2/3000。正常组实际发送率为4.11%，正负强档分别为5.52%和5.58%。这些比例仅统计量测上传。参数保留与补偿风险可分别核验：同批中正偏置历史的高精度参照检验曾有1/500条轨迹排除真参数，该组双精度补偿的累计条件退化为0/500。",
       "### 4.3　计算开销",
       f"在Intel Core Ultra 9 285H上，对正负强档各10条完整轨迹进行单进程、单计算线程回放。计时覆盖读取当前记录至输出补偿估计，物理轨迹生成与离线评分另计。{time['regular']['n']}个普通步的平均、P95耗时为{time['regular']['mean_ms']:.3f}、{time['regular']['p95_ms']:.3f} ms；{time['query']['n']}个检验步为{time['query']['mean_ms']:.2f}、{time['query']['p95_ms']:.2f} ms，观测最大值为{time['query']['max_ms']:.2f} ms。该样本的检验耗时低于1 s采样周期。随发送次数增长，待检验起点和似然分段均可增加，以上实测值无法给出最坏执行时间。",
       "## 5　结论",
       "按候选起点保留恒定幅值，使接收端在两次成功检验之间仍能更新偏差下界。对符合模型且同时保留真参数的历史，正下界给出严格降低当前条件均方误差的补偿步长。液位数值例中，点补偿的平均估计精度较高；区间补偿等待更长，但在两档偏置样本中均未观察到条件退化。中等偏置下启用率与实际降损同步下降。保证依赖可信事件、触发后恒定偏置及连续检验的正确执行；触发前污染、偏置漂移和丢包需要各自的观测模型。",
       "### 附录　参考预测分布",
       r"令 $p_{0,t}$ 为无攻击预测分布，$p_{j,t}$ 为从初始时刻即受固定偏置影响的参考预测分布。取六个参考幅值 $\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}$。令 $\omega_{-1}=1$，$\omega_t=1/(t+2)$，$\eta_t=\omega_{t-1}-\omega_t$，$M_{j,-1}=0$，$E_{-1}=1$。对每个可能的当拍观测按下式递推：",
       r"""$$
\begin{aligned}
 M_{j,t}&=(M_{j,t-1}+\eta_t)p_{j,t}/p_{0,t},\\
 E_t&=\omega_t+\tfrac16\sum_{j=1}^6M_{j,t},\qquad
 q_t=p_{0,t}E_t/E_{t-1}.
\end{aligned}
$$""",
       r"在无攻击分布的支撑上，$q_t$ 是 $p_{0,t}$ 和各 $p_{j,t}$ 的非负混合。未归一化权重和为 $\omega_t+\frac16\sum_j(M_{j,t-1}+\eta_t)=E_{t-1}$。因此每一步均为归一化预测分布，其连乘即引理2中使用的参考路径密度；连续密度在单一触发零点上的取值不影响积分。",
       "## 参考文献"])
    orig=(HERE.parent/"manuscript_review/revision.md").read_text(encoding="utf8")
    for i,old in enumerate((1,2,15,16,19,27,25),1):
        line=re.search(r"(?m)^\["+str(old)+r"\]\s+(.+)$",orig).group(1)
        text.append(f"[{i}] {line}")
    text.extend(["## Interval Bias Compensation for Stochastic Event-Triggered Remote Estimation",
        f"**Abstract:**　A persistent bias in transmitted measurements can have an unknown onset and sign. We use trusted transmission and silence records to constrain the bias separately for each candidate onset. The interval endpoints and the unit bias response give a lower bound on the projection of the current estimation error, which determines the correction step. Under the stated model, simultaneous retention of the true parameter yields a finite-horizon probability bound for non-increasing conditional mean-square error. In a two-state coupled tank simulation, interval compensation reduced mean squared error by {sp}% and {sn}% for large positive and negative biases, and by {sm}% and {sw}% for moderate biases. For large biases of either sign, the median delay among activated runs was 334 sampling periods, compared with 205 for calibrated point compensation.",
        "**Key words:**　stochastic event triggering; remote state estimation; bias attack; bias compensation; conditional mean-square error"])
    src=HERE/"revision.md"
    src.write_text("\n\n".join(text)+"\n",encoding="utf8")
    build(src,HERE)
    audit(HERE,"revision")
if __name__=="__main__": main()
