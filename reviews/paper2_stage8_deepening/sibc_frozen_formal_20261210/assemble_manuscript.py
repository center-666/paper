"""Write the submission source only from complete registered tables and action audits."""
import csv
import json
from pathlib import Path
from statistics import mean
import numpy as np

HERE=Path(__file__).resolve().parent
NAMES={"normal":"正常","large_positive":"大正","large_negative":"大负","medium_positive":"中正",
       "medium_negative":"中负","weak_positive":"弱正","weak_negative":"弱负"}
METHODS=("NOM","PC-0","PC-window","Augmented","SIBC","Oracle")


def read(name):
    with (HERE/"results/tables"/(name+".csv")).open(encoding="utf8",newline="") as stream:
        return list(csv.DictReader(stream))


def table(head, lines):
    return "\n".join(["| "+" | ".join(head)+" |","|"+"|".join(["---"]*len(head))+"|",
                      *["| "+" | ".join(map(str,row))+" |" for row in lines]])


def fmt(s,pattern=".5f"):
    return format(float(s),pattern) if s not in (None,"") else "—"


def main():
    method={(r["group"],r["method"]):r for r in read("method_summary")}
    diag={r["group"]:r for r in read("diagnostics")}
    supp=read("supplement_methods")
    ablation=read("event_ablation_pairs")
    timing=json.loads((HERE/"results/timing_main/summary.json").read_text())["three_levels"]
    audit={}
    for case in NAMES:
        raw=[]
        for path in sorted((HERE/"results/action_audit"/case).glob("chunk_*.json")):
            raw.extend(json.loads(path.read_text())["records"])
        n=int(diag[case]["n"])
        if {v["index"] for v in raw}!=set(range(n)) or len(raw)!=n:
            raise ValueError("Action audit is incomplete")
        audit[case]=raw
    def count(case,m,key):
        return sum(r["metrics"][m][key]>0 for r in audit[case])
    health=count("normal","SIBC","active_608")
    risk_steps=sum(r["metrics"]["SIBC"]["negative_risk_steps_512"] for raw in audit.values() for r in raw)
    positive=method["large_positive","SIBC"]
    negative=method["large_negative","SIBC"]
    pc=method["large_positive","PC-window"]
    weak=sum(int(method[(case,"SIBC")]["active_episodes"]) for case in ("weak_positive","weak_negative"))
    query=timing["test_step"]
    normal_n=len(audit["normal"])
    positive_gain=fmt(positive["relative_gain_percent"],".2f")
    negative_gain=fmt(negative["relative_gain_percent"],".2f")
    pc_gain=fmt(pc["relative_gain_percent"],".2f")
    waits=fmt(positive["median_wait_if_active"],".0f")
    p95=fmt(query["p95_s"],".3f")
    query_max=fmt(query["max_s"],".3f")
    zh=(f"针对随机事件触发远程状态估计中未知起点和未知符号的持续载荷偏置，提出固定方向安全区间补偿方法。"
        f"由发送与静默联合核建立参数跨时刻外包，逐起点正向递推单位偏差响应，使用区间端点确定解析限幅动作。"
        f"在真实参数保留的共同覆盖事件上，各时刻发布的条件均方误差不高于标称估计。"
        f"双容液位5400条独立仿真中，大正、负偏置下窗口MSE相对标称分别降低{positive_gain}%、{negative_gain}%。"
        f"大正偏置下窗口校准点补偿降幅为{pc_gain}%，安全区间方法在有动作轨迹中的首次等待中位数为{waits}拍。"
        f"健康误补偿为{health}/{normal_n}，弱偏置下激活{weak}/400。完整参数检验步耗时P95为{p95} s。")
    en=(f"We study remote estimation with a trusted stochastic transmission event and an unknown persistent payload bias. "
        f"A time-uniform parameter set constrains the forward bias response for each onset. Endpoint support bounds give a capped correction along the latest certified direction. "
        f"On the simultaneous coverage event, the conditional mean-square error of every protected output is bounded by that of the nominal monitor. "
        f"In 5,400 independent two-tank trials, the window MSE reductions for large positive and negative biases were {positive_gain}% and {negative_gain}%. "
        f"The calibrated point rule achieved {pc_gain}% for the large positive bias. Among active histories, the median SIBC waiting time was {waits} steps in that stratum. "
        f"SIBC activated in {health} of {normal_n} healthy trials and {weak} of 400 weak-bias trials. The 95th percentile of full test-step time was {p95} s.")
    sections=["# 可信随机事件触发远程状态估计中的固定方向安全区间偏置补偿",
              "**摘要**　"+zh,"**关键词**　远程状态估计；随机事件触发；持续偏置；条件均方误差；区间补偿",
              (HERE/"manuscript_theory.md").read_text(encoding="utf8").rstrip(),
              "双容系统采样周期为1 s，状态为工作点附近的液位偏差（cm）。"
              "系统矩阵为 $A=[[0.94,0.08],[0.03,0.91]]$，$B=[[0.06,0.01],[0.02,0.05]]$，"
              "$C=[1,0]$，$Q=0.0025I$，$P_0=0.25I$，$m_0=0$，$R=0.02$，$Z=2$，$W=I$。"
              "泵输入每60拍在两档之间切换，首分量为0.15或0.08，次分量恒为0.05。偏置幅值为±0.35、±0.25和±0.032 cm。",
              "表1　全部轨迹的窗口平均MSE（cm²）　Table 1　Window MSE across all trajectories",
              table(["工况","样本数",*METHODS],[[NAMES[c],diag[c]["n"],*[fmt(method[c,m]["mean_window_MSE"]) for m in METHODS]] for c in NAMES]),
              "表2　固定方向补偿的激活与条件风险　Table 2　Activation and conditional risk of SIBC",
              table(["工况","激活/总数","平均激活拍数","已激活中位等待/拍","累计退化轨迹"],
                    [[NAMES[c],method[c,"SIBC"]["active_episodes"]+"/"+diag[c]["n"],fmt(method[c,"SIBC"]["mean_active_steps"],".1f"),
                     fmt(method[c,"SIBC"]["median_wait_if_active"],".0f"),method[c,"SIBC"]["episodes_cumulative_degradation"]] for c in NAMES]),
              f"全部预设检验中真实参数严格排除{sum(int(r['coverage_query_failures']) for r in diag.values())}次，"
              f"相容性数值未决{sum(int(r['coverage_query_unresolved']) for r in diag.values())}次。"
              f"在5400×512个评价拍中，SIBC相对真参数后验的条件退化达到容差的有{risk_steps}拍。"
              "有限样本中的遗漏率与退化率用于诊断；时间一致保证来自固定模型下的覆盖定理。"
              "统计附表列出逐工况配对区间、两类退化的不同分母及发送率。",
              "![图1　预登记大正偏置轨迹的真实液位与估计值。Fig. 1　True and estimated tank levels on the prespecified trajectory.](figures/representative.png)",
              "![图2　大正与大负偏置的逐拍蒙特卡洛MSE。Fig. 2　Monte Carlo MSE for large positive and negative biases.](figures/mc_mse.png)",
              "### 5.1　同历史事件似然消融与敏感性",
              "消融保持同一公开历史和点方向提议，改变的是参数检验的似然因子及其适用的数值包络。配对差定义为发送条件消融减完整SIBC的窗口MSE。正值表示完整联合信息对应较低窗口MSE。",
              table(["组","独立配对数","MSE差","95%下限","95%上限"],[[NAMES[r["group"]],r["n"],fmt(r["conditional_only_minus_full_window_MSE"]),fmt(r["paired_low"]),fmt(r["paired_high"])] for r in ablation]),
              "表3　单因素敏感性确认，大正偏置组　Table 3　Single-factor sensitivity in the large positive-bias stratum",
              table(["变更","样本量","MSE","相对NOM降损","激活数","通信率"],
                    [[r["case"],r["n"],fmt(r["mean_window_MSE"]),fmt(r["mean_gain"]),r["episodes_active_in_window"],fmt(r["communication_rate"],".3f")]
                     for r in supp if r["phase"]=="sensitivity_confirmation" and r["group"]=="large_positive" and r["method"]=="SIBC"]),
              "弱不稳定系统仅将 $A$ 换成 $[[1.02,0.10],[0,0.97]]$，其余输入和噪声沿用主算例。"
              "两类系统不能仅凭跨系统均值差把性能变化归因于谱半径。完整附表保留各档正常及负偏置结果。",
              "### 5.2　计算成本与适用范围",
              table(["完整在线路径","观测数","均值/s","P95/s","最大/s"],[[label,timing[k]["n"],fmt(timing[k]["mean_s"],".5f"),
                     fmt(timing[k]["p95_s"],".5f"),fmt(timing[k]["max_s"],".5f")] for k,label in
                     (("ordinary_step","普通拍"),("test_step","检验拍"),("all_steps","全部拍"),("trajectory_online_time","608拍轨迹"))]),
              f"参数检验步P95为{p95} s，实测最大值为{query_max} s，双容采样周期为1 s。"
              "计时覆盖在线保护入口；独立仿真生成、绘图和离线条件风险评分不进入单拍计时。"
              "高分位耗时和实测最大值均属于本机有限回放，尚不能给出硬实时最坏时延保证。",
              "## 6　结论",
              f"可信事件历史将未知起点、双侧幅值及状态偏差联系起来。固定方向端点约束使接收端能在允许拒绝补偿的前提下约束条件MSE。"
              f"两组大偏置的风险受限输出与点规则体现了误补偿控制、恢复幅度和首次等待的权衡；弱档激活{weak}/400，"
              "该结果界定了本次仿真的小幅偏置辨识能力。模型失配、起点后的幅值变化、真实静默不可辨识及载荷量化均需新的观测核或覆盖证明。",
              "## Fixed-Direction Safe Interval Bias Compensation for Stochastic Event-Triggered Remote Estimation",
              "**Abstract**　"+en,"**Keywords**　remote estimation; stochastic event triggering; persistent bias; conditional mean-square error; interval compensation",
              "## 参考文献",
              "[1] HAN D, MO Y, WU J, et al. Stochastic event-triggered sensor schedule for remote state estimation. IEEE Transactions on Automatic Control, 2015, 60(10), 2661–2675. DOI 10.1109/TAC.2015.2406975.",
              "[2] SHANG J, YU H, CHEN T. Worst-case stealthy attacks on stochastic event-based state estimation. IEEE Transactions on Automatic Control, 2022, 67(4), 2052–2059. DOI 10.1109/TAC.2021.3071948.",
              "[3] FRIEDLAND B. Treatment of bias in recursive filtering. IEEE Transactions on Automatic Control, 1969, 14(4), 359–367. DOI 10.1109/TAC.1969.1099223.",
              "[4] LI M, HU Y, GUO J. State estimation for linear discrete-time systems with binary-valued quantized innovations against data tampering attacks. Journal of the Franklin Institute, 2024, 361(8), 106817. DOI 10.1016/j.jfranklin.2024.106817.",
              "[5] CHEN K, SONG H, SHI P, et al. Probability-guaranteed distributed set-membership secure fusion estimation against nonlinear hybrid attacks. IEEE Transactions on Automation Science and Engineering, 2025, 22, 5539–5550. DOI 10.1109/TASE.2024.3424190.",
              "[6] HOWARD S R, RAMDAS A, MCAULIFFE J, et al. Time-uniform, nonparametric, nonasymptotic confidence sequences. The Annals of Statistics, 2021, 49(2), 1055–1080. DOI 10.1214/20-AOS1991."]
    directory=HERE/"manuscript"
    directory.mkdir(exist_ok=True)
    (directory/"submission.md").write_text("\n\n".join(sections)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
