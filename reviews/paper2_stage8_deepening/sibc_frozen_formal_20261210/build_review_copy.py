"""Build the previous-version revision using only independently finished confirmation strata."""
import json
from pathlib import Path
from previous_version import revised_body,previous_references,previous_source
from render_manuscript import build

HERE=Path(__file__).resolve().parent


def main():
    archive=json.loads((HERE/"results/completed_strata.json").read_text())
    healthy=json.loads((HERE/"results/healthy_stratum_audit.json").read_text())
    normal=archive["strata"]["normal"]
    strong=archive["strata"]["large_positive"]
    negative=archive["strata"]["large_negative"]
    if normal["n"]!=3000 or strong["n"]!=500 or negative["n"]!=500:
        raise ValueError("Incomplete review-copy strata")
    s=strong["methods"]["SIBC"]
    p=strong["methods"]["PC-window"]
    ng=strong["methods"]["NOM"]["method_minus_SIBC_MSE_paired_mean_low_high"]
    pg=p["method_minus_SIBC_MSE_paired_mean_low_high"]
    introduction=revised_body()
    label="**审读版说明：**　本版汇入已完整复核的正常3000次及正、负向大偏置各500次。中弱档、敏感性与独占计时另按冻结协议验收。"
    lines=["# 随机事件触发远程状态估计的安全区间偏置补偿方法",
           f"**摘要：**　随机事件触发远程状态估计可节约通信资源，但稀疏量测可能不足以辨识触发后载荷偏置的起点和幅值。本文由可信发送与静默信息构造时间一致的参数外包，保持最近通过检验的补偿方向，逐拍递推各起点的单位幅值响应，由区间端点计算补偿下界。真实参数保留时，受保护的非零发布严格降低条件均方误差。已完成的双容液位确认中，正常整轨误补偿为0/3000，正向大偏置下平均窗口MSE相对标称降低{s['gain_percent_relative_to_NOM']:.2f}%，校准点补偿降低{p['gain_percent_relative_to_NOM']:.2f}%。两方法累计条件MSE退化分别为{s['episodes_negative_cumulative_conditional']}/500和{p['episodes_negative_cumulative_conditional']}/500。",
           "**关键词：**　随机事件触发；远程状态估计；偏置攻击；幅值区间；条件均方误差",
           "**中图分类号：** TP273　　　　　　　　　**文献标志码：** A",label,introduction,
           "主算例采用采样周期1 s的双容液位过程，系统状态为工作点附近的液位偏差。先验半宽与正向大偏置均为0.35 cm。所有方法读取同一条事件与载荷历史，比较窗口为第50至561拍。",
           "表1　已完成工况的估计精度和激活情况　Table 1　Estimation accuracy and activation in completed strata",
           "| 工况 | 方法 | 样本 | MSE/cm² | 相对NOM降幅/% | 窗口激活数 | 累计条件退化数 |\n|---|---|---:|---:|---:|---:|---:|\n"+
           "\n".join(f"| {case} | {m} | {row['n']} | {v['MSE']:.5f} | {v['gain_percent_relative_to_NOM']:.3f} | {v['window_active_episodes']} | {v['episodes_negative_cumulative_conditional']} |"
                       for case,row in (("正常",normal),("大正",strong),("大负",negative)) for m,v in row["methods"].items()),
           f"正向大偏置下，SIBC相对NOM的配对MSE改善为{ng[0]:.5f} cm²，95%区间为[{ng[1]:.5f}, {ng[2]:.5f}]。"
           f"点补偿减SIBC的配对MSE差为{pg[0]:.5f} cm²，95%区间为[{pg[1]:.5f}, {pg[2]:.5f}]。"
           f"SIBC在{s['window_active_episodes']}/500条轨迹激活，成功者中位等待{s['wait_median_among_active']:.0f}拍；点补偿在{p['window_active_episodes']}/500条激活，中位等待{p['wait_median_among_active']:.0f}拍。",
           f"正常整轨误补偿概率的双侧95%精确上限为{100*healthy['sibc_healthy_action_probability_95_exact'][1]:.4f}%。"
           "窗口实际平方误差、真参数下的条件风险和理论覆盖分别评价。尚未齐备的确认组、事件消融结果及单进程独占计时不进入本版摘要。",
           f"负向大偏置下，SIBC相对NOM的平均降幅为{negative['methods']['SIBC']['gain_percent_relative_to_NOM']:.2f}%，窗口校准点补偿为{negative['methods']['PC-window']['gain_percent_relative_to_NOM']:.2f}%。"
           f"SIBC在{negative['methods']['SIBC']['window_active_episodes']}/500条轨迹激活。图2给出预登记的正向代表轨迹，图3采用每个符号全部500条轨迹。",
           "![图2　双容液位的真实状态与估计值。Fig. 2　True and estimated tank levels on the prespecified trajectory.](figures/representative.png)",
           "![图3　正、负大偏置下的逐拍平均MSE。Fig. 3　Monte Carlo MSE under large positive and negative biases.](figures/mc_mse.png)",
           "## 5　结束语",
           "保留按起点区分的幅值区间，使接收端在两次参数检验之间可以沿最近认证方向安全补偿。正常与正负大偏置确认显示，条件风险约束能够阻止一部分点补偿带来的风险恶化，同时伴随更长的首次等待与较小的平均降损。中弱档、敏感性与完整在线计算开销需由各自独立确认结果界定。",previous_references(),
           "## Fixed-Direction Safe Interval Bias Compensation for Stochastic Event-Triggered Remote Estimation",
           f"**Abstract:**　A trusted stochastic event and an uncertain continuous payload jointly constrain the onset and magnitude of a persistent bias. The receiver propagates the unit bias response for each onset and caps the correction along the most recently certified direction. On the simultaneous coverage event, every protected nonzero action reduces conditional mean-square error. In the completed two-tank strata, no false compensation occurred in 3,000 nominal trajectories. Under a large positive bias, SIBC reduced window MSE by {s['gain_percent_relative_to_NOM']:.2f}% relative to the nominal monitor, compared with {p['gain_percent_relative_to_NOM']:.2f}% for calibrated point compensation. Cumulative conditional deterioration occurred in {s['episodes_negative_cumulative_conditional']} and {p['episodes_negative_cumulative_conditional']} of 500 trajectories, respectively. Additional registered strata and timing results are pending.",
           "**Key words:**　stochastic event triggering; remote state estimation; persistent bias; interval compensation; conditional mean-square error"]
    root=HERE/"manuscript_review"
    root.mkdir(exist_ok=True)
    source=root/"revision.md"
    source.write_text("\n\n".join(lines)+"\n",encoding="utf8")
    build(source,root)


if __name__=="__main__":
    main()
