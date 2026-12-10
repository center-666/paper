"""Create the formal acceptance record using only complete registered data."""
import csv
import json
from pathlib import Path
from collections import defaultdict
import hashlib
import numpy as np
from scipy.stats import beta
from summarize_formal import binomial,write_csv
from assemble_manuscript import table, NAMES, METHODS

HERE=Path(__file__).resolve().parent


def read(name):
    with (HERE/"results/tables"/(name+".csv")).open(encoding="utf8",newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    raw=read("trajectory_metrics")
    main=read("method_summary")
    diagnostics=read("diagnostics")
    supplements=read("supplement_methods")
    ablation=read("event_ablation_pairs")
    if len(raw)!=5400*len(METHODS) or len(main)!=7*len(METHODS) or len(ablation)!=3:
        raise ValueError("Incomplete main or event comparison")
    full, risk=[],[]
    for case in NAMES:
        rows=[]
        for path in sorted((HERE/"results/action_audit"/case).glob("chunk_*.json")):
            rows.extend(json.loads(path.read_text())["records"])
        n=len(rows)
        if n!=int(next(r["n"] for r in diagnostics if r["group"]==case)):
            raise ValueError("Incomplete matched action audit")
        for m in METHODS:
            data=[r["metrics"][m] for r in rows]
            if case=="normal":
                k=sum(d["active_608"]>0 for d in data)
                lo,hi=binomial(k,n)
                full.append([m,k,n,k/n,lo,hi])
            neg=sum(d["negative_risk_steps_512"] for d in data)
            denom=sum(d["opportunity_512"] for d in data)
            numer=sum(d["conditional_sum_512"] for d in data)
            risk.append({"group":case,"method":m,"episodes":n,"negative_condition_steps":neg,
                         "total_evaluation_steps":512*n,"step_degradation_fraction":neg/(512*n),
                         "episodes_with_negative_step":sum(d["negative_risk_steps_512"]>0 for d in data),
                         "episodes_with_negative_sum":sum(d["conditional_sum_512"]< -1e-10 for d in data),
                         "conditional_improvement_sum":numer,"unrestricted_true_mean_opportunity":denom,
                         "fraction_of_opportunity":numer/denom if denom>0 else None})
    write_csv(HERE/"results/tables/risk_and_opportunity.csv",risk)
    timing=json.loads((HERE/"results/timing_main/summary.json").read_text())["three_levels"]
    memory=json.loads((HERE/"results/timing_main/memory_profile.json").read_text())
    times_b=json.loads((HERE/"results/timing_bisection/summary.json").read_text())
    summary=json.loads((HERE/"results/development_bisection/summary.json").read_text())
    table1=table(["组","方法","n","MSE","相对NOM降幅/%","实测差95%区间","激活数","等待中位数/拍"],
                 [[NAMES[r["group"]],r["method"],r["n"],f'{float(r["mean_window_MSE"]):.6f}',
                   f'{float(r["relative_gain_percent"]):.3f}',
                   f'[{float(r["gain_paired_95_low"]):.6f}, {float(r["gain_paired_95_high"]):.6f}]',
                   r["active_episodes"],r["median_wait_if_active"] or "不适用"] for r in main])
    entries=["# 固定方向 SIBC 正式计算验收",
             "主确认5400条、敏感性开发1560条、敏感性确认4680条、弱不稳定300条、同历史事件消融360条。消融基准复用相同编号的敏感性确认历史。"
             "开发校准、独立计时与正式确认分别登记。各实验种子与哈希见本目录登记和数据分卷。",
             "## 完整主试验",table1,
             "等待只在成功者中取中位数，未激活轨迹保留在n和实际MSE分母中。表中配对差为NOM减相应方法，单位cm²。",
             "## 正常工况整条608拍至少一次非零发布",
             table(["方法","误动数","n","比例","95%下界","95%上界"],[[m,k,n,f'{rate:.5f}',f'{lo:.5f}',f'{hi:.5f}'] for m,k,n,rate,lo,hi in full]),
             "## 可信事件联合核增量",
             table(["工况","配对n","消融减完整MSE","95%下界","95%上界"],
                   [[NAMES[r["group"]],r["n"],r["conditional_only_minus_full_window_MSE"],r["paired_low"],r["paired_high"]] for r in ablation]),
             "同轨迹、同前缀、同方向提议，唯一统计设计差异是发送条件密度检验去除事件边缘信息。两类连续参数验证器的数值包络不同，实际增量包含其保守性差异。",
             "## 计算开销",
             table(["计时入口","次数","均值/s","P95/s","最大/s"],[[k,v["n"],f'{v["mean_s"]:.6f}',f'{v["p95_s"]:.6f}',f'{v["max_s"]:.6f}'] for k,v in timing.items()]),
             "另以五个新进程分别回放正常及正负大中偏置的固定编号，整个解释器含输入和依赖的最大驻留工作集峰值为"
             f'{max(r["peak_after_filter_B"] for r in memory)/2**20:.2f} MiB。'
             "系统负载计数保存在每次定时NPZ中。CPU绑定、单线程及实验互斥均只能证明本任务内的资源约束。",
             "## 二分比较及工程适用性",
             f'80条独立开发配对中，二分减三档的平均MSE差为{summary["paired_mse_difference"]["mean"]:.9f}；'
             f'完整参数检验步的独立P95为三档{times_b["three_levels"]["test_step"]["p95_s"]:.3f} s、'
             f'二分{times_b["bisection"]["test_step"]["p95_s"]:.3f} s。按预注册采用标准，保持三档默认。',
             "## 核验与边界",
             f'主试验参数严格遗漏{sum(int(r["coverage_query_failures"]) for r in diagnostics)}次，'
             f'检验总数{sum(int(r["queries"]) for r in diagnostics)}，'
             f'数值未决{sum(int(r["coverage_query_unresolved"]) for r in diagnostics)}次。'
             f'外包遗漏累计{sum(int(r["outer_interval_omission_steps"]) for r in diagnostics)}拍。'
             "经验诊断无法代替模型内同时覆盖证明。",
             "各轨迹以相同编号配对，单列SIBC相对窗口校准点补偿、增广滤波及Oracle的实际MSE增量、累计条件改善增量和激活拍数差。健康误动比较另计两种方向的不一致事件，并分别构造97.5%精确二项区间后取差。[全组配对增量](results/tables/paired_method_increments.csv) · [健康配对误动](results/tables/healthy_discordances.csv)",
             "实际MSE来自模拟物理状态。离线条件改善来自真参数滤波；Oracle在发布时按一范数径向限幅，机会量则由不限幅的真参数后验差定义。逐拍退化与轨迹累计退化见专表。",
             f'评分器先独立用binary64卡尔曼递推得到NOM，再减在线入口返回的实际位移；'
             f'在线受保护监视器与评分器NOM两分量的全量最大绝对差为{max(float(r["max_nominal_publishing_discrepancy"]) for r in diagnostics):.3e} cm。'
             "Arb对在线监视器实际发布位移作严格符号核验，独立评分以10⁻¹⁰容差比较条件改善。",
             "[主方法全量统计](results/tables/method_summary.csv) · [条件风险与机会量](results/tables/risk_and_opportunity.csv) · [逐轨指标](results/tables/trajectory_metrics.csv) · [敏感性和弱系统](results/tables/supplement_methods.csv) · [覆盖诊断](results/tables/diagnostics.csv)",
             "[理论核查](FORMAL_PROOF_AUDIT.md) · [全文文献核查](LITERATURE_AUDIT.md) · [四视角审查](INDEPENDENT_REVIEW.md) · [投稿格式](JOURNAL_FORMAT.md)"]
    (HERE/"acceptance.md").write_text("\n\n".join(entries)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
