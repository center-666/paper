"""Aggregate frozen replays and generate evidence-backed tables and plots."""
import csv
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
GROUPS = ("normal", "large_positive", "large_negative", "medium_positive", "medium_negative")
GAPS = ("gate_wait", "remaining_enable", "direction", "interval_range", "step_choice")
RNG = np.random.default_rng(202612128003)


def read(name):
    with (HERE / name).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def write(name, rows):
    with (HERE / name).open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def array(rows, field):
    return np.array([float(row[field]) for row in rows])


def band(differences):
    means = []
    for group in differences:
        indices = RNG.integers(len(group), size=(2000, len(group)))
        means.append(group[indices].mean(axis=1))
    return np.quantile(np.mean(means, axis=0), [.025, .975])


def summarize_methods(source, field, order):
    rows = read(source)
    lookup = {(r["epsilon"],r["horizon"],r["group"],r[field],int(r["index"])):r for r in rows}
    out = []
    for risk in ("0.001", "0.01"):
        for horizon in ("w", "f"):
            for group in (*GROUPS,"attack_equal_weight"):
                groups = GROUPS[1:] if group == "attack_equal_weight" else (group,)
                for method in order:
                    pairs = []
                    for g in groups:
                        candidate = [r for r in rows if (r["epsilon"],r["horizon"],r["group"],r[field]) ==
                                     (risk,horizon,g,method)]
                        baseline = [lookup[risk,horizon,g,order[0],int(r["index"])] for r in candidate]
                        assert all(x["frame_sha256"] == y["frame_sha256"] for x,y in zip(candidate,baseline,strict=True))
                        pairs.append((candidate,baseline))
                    deltas = [array(a,"mse")-array(b,"mse") for a,b in pairs]
                    low,high = band(deltas)
                    block = [r for a,_ in pairs for r in a]
                    excess = array(block,"mse_difference")
                    harm = excess[excess > 1e-10]
                    entry = dict(epsilon=risk,horizon=horizon,group=group,method=method,N=len(block),
                                 mse=array(block,"mse").mean(),nominal_mse=array(block,"nom_mse").mean(),
                                 difference_vs_baseline=np.mean([d.mean() for d in deltas]),
                                 ci95_lo=low,ci95_hi=high,
                                 active_n=sum(int(r["active_steps"])>0 for r in block),
                                 mean_active_steps=array(block,"active_steps").mean(),
                                 mean_l1_action=array(block,"norm1_mean").mean(),
                                 mean_squared_action=array(block,"norm2_mean").mean(),
                                 single_n=int(array(block,"single").sum()), cumulative_n=int(array(block,"cumulative").sum()),
                                 mean_conditional_gain_sum=array(block,"cumulative_gain").mean(),
                                 mean_negative_mass=array(block,"negative_mass").mean(),
                                 max_single_loss=array(block,"maximum_loss").max(),
                                 normal_trial_peak_loss_p95=np.quantile(array(block,"maximum_loss"),.95) if group=="normal" else "",
                                 normal_trial_peak_loss_p99=np.quantile(array(block,"maximum_loss"),.99) if group=="normal" else "",
                                 actual_worse_n=len(harm),actual_worse_mean=harm.mean() if harm.size else "",
                                 max_actual_increase=max(0.,excess.max()))
                    if field=="method":
                        entry.update(mean_pe_excess_negative_mass=array(block,"common_negative_mass_increase").mean(),
                                     smallest_endpoint_gain=min((float(r["min_endpoint_gain"]) for r in block if r["min_endpoint_gain"]),default=""),
                                     smallest_covered_gain_margin=min((float(r["min_covered_gain_margin"]) for r in block if r["min_covered_gain_margin"]),default=""),
                                     mean_lambda_at_common_steps=array(block,"mean_lambda_at_common_steps").mean())
                    else:
                        gate = [int(r["first_packet_gate"])-50 for r in block if r["first_packet_gate"]]
                        first = [int(r["first_action_from_onset"])-50 for r in block if r["first_action_from_onset"]]
                        def abstention_delay(values):
                            return np.sort(values+[558]*(len(block)-len(values)))[(len(block)-1)//2]
                        entry.update(gate_n=len(gate),gate_median_if_crossed=np.median(gate) if gate and group!="normal" else "",
                                     postattack_action_n=len(first),
                                     first_median_if_activated=np.median(first) if first else "",
                                     first_median_all_samples=abstention_delay(first) if group!="normal" else "",
                                     preattack_n=int(array(block,"preattack_action").sum()))
                    out.append(entry)
    return out


def summarize_oracle():
    groups = defaultdict(list)
    for row in read("ORACLE_GAP_DECOMPOSITION.csv"):
        groups[row["epsilon"],row["group"],row["horizon"]].append(row)
        if row["group"] != "normal":
            groups[row["epsilon"],"attack_equal_weight",row["horizon"]].append(row)
    out = []
    for (risk,group,horizon), rows in groups.items():
        gaps = {key:array(rows,key).mean() for key in GAPS}
        total = array(rows,"total_gap").mean()
        assert abs(sum(gaps.values())-total) < 1e-12
        ideal = array(rows,"ideal_gain").mean()
        realized = array(rows,"realized_gain").mean()
        assert abs(ideal-realized-total) < 1e-12
        strata = {g:[r for r in rows if r["group"]==g] for g in GROUPS} if group=="attack_equal_weight" else {group:rows}
        intervals = {}
        for key in (*GAPS,"total_gap"):
            lo,hi = band([array(part,key) for part in strata.values() if part])
            intervals.update({key+"_ci95_lo":lo,key+"_ci95_hi":hi})
        out.append(dict(epsilon=risk, group=group, horizon=horizon, N=len(rows), **gaps,total_gap=total,
                        ideal_gain=ideal,realized_gain=realized,ideal_gain_fraction=realized/ideal if ideal>0 else "",
                        min_sample_step_gap=array(rows,"minimum_step_gap").min(), **intervals,
                        **{key:array(rows,key).mean() for key in rows[0] if key.startswith(("conditional_bias_cost_","actual_mse_"))}))
    return out


def reference_table(rows):
    items = [r for r in rows if r["horizon"] == "w" and r["group"] == "attack_equal_weight"]
    lines = [
        "# 逐包参考模型的配对精度与启用",
        "",
        "| 风险档 | 参考过程 | 攻击后启用 | 全样本首动中位等待/步 | 启用者中位等待/步 | 主窗配对 MSE 差及 95% 区间/cm² |",
        "|---:|---|---:|---:|---:|---|",
    ]
    for r in items:
        difference = (f'{r["difference_vs_baseline"]:.6f} [{r["ci95_lo"]:.6f}, {r["ci95_hi"]:.6f}]'
                      if r["method"] != "R0" else "—")
        lines.append(f'| {r["epsilon"]} | {r["method"]} | {r["postattack_action_n"]}/{r["N"]} | '
                     f'{r["first_median_all_samples"]} | {r["first_median_if_activated"]:g} | {difference} |')
    (HERE/"REFERENCE_ALIGNED_TABLE.md").write_text("\n".join(lines)+"\n", encoding="utf8", newline="\n")


def step_table(rows):
    lines = [
        "# 同启用条件的步长消融",
        "",
        "| 风险档 | 方法 | 攻击窗口 MSE/cm² | 配对 MSE 差与 95% 区间/cm² | 窗口实际 MSE 高于 NOM | 正常全程最大单步条件损失/cm² |",
        "|---:|---|---:|---|---:|---:|",
    ]
    normal = {(r["epsilon"],r["method"]):r for r in rows if r["horizon"]=="f" and r["group"]=="normal"}
    for r in rows:
        if (r["horizon"],r["group"]) != ("w","attack_equal_weight"):
            continue
        difference = (f'{r["difference_vs_baseline"]:.6f} [{r["ci95_lo"]:.6f}, {r["ci95_hi"]:.6f}]'
                      if r["method"] != "SIBC" else "—")
        label = "ρ=0.5" if r["method"]=="rho_0.5" else r["method"]
        loss = normal[r["epsilon"],r["method"]]["max_single_loss"]
        lines.append(f'| {r["epsilon"]} | {label} | {r["mse"]:.7f} | {difference} | '
                     f'{r["actual_worse_n"]}/{r["N"]} | {loss:.5g} |')
    (HERE/"STEP_ABLATION_TABLE.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")


def reference_waiting():
    rows = [r for r in read("REFERENCE_ALIGNED_RESULTS.csv") if r["horizon"]=="f"]
    paired, curves = [], []
    for epsilon in ("0.001","0.01"):
        for group in GROUPS:
            lookup = {(r["reference"],r["index"]):r for r in rows if (r["epsilon"],r["group"]) == (epsilon,group)}
            ids = [i for method,i in lookup if method=="R0"]
            origin = 0 if group == "normal" else 50
            events = ("first_gate_full","first_packet_gate",
                      "first_action" if group == "normal" else "first_action_from_onset")
            for event in events:
                for method in ("R0","R1","R2"):
                    times = sorted(int(lookup[method,i][event])-origin for i in ids if lookup[method,i][event])
                    for t in sorted(set([-origin,607-origin,*times])):
                        curves.append(dict(epsilon=epsilon,group=group,event=event,reference=method,
                                           time_origin=origin,delay=t,N=len(ids),
                                           cdf=np.searchsorted(times,t,side="right")/len(ids)))
                    if method=="R0":
                        continue
                    differences=[]
                    common=[]
                    for i in ids:
                        a,b = (lookup[key,i][event] for key in (method,"R0"))
                        differences.append((int(a) if a else 608)-(int(b) if b else 608))
                        if a and b:
                            common.append(int(a)-int(b))
                    low,high = band([np.array(differences)])
                    paired.append(dict(epsilon=epsilon,group=group,event=event,reference=method,N=len(ids),
                                       restricted_mean_difference=np.mean(differences),lo=low,hi=high,
                                       both_n=len(common),both_median=np.median(common) if common else "",
                                       candidate_only=sum(bool(lookup[method,i][event]) and not lookup["R0",i][event] for i in ids),
                                       baseline_only=sum(bool(lookup["R0",i][event]) and not lookup[method,i][event] for i in ids)))
    write("REFERENCE_ALIGNED_CDF.csv",curves)
    write("REFERENCE_ALIGNED_WAIT_PAIRED.csv",paired)
    groups=defaultdict(list)
    for row in read("REFERENCE_ALIGNED_COST_SAMPLES.csv"):
        groups[row["epsilon"],row["reference"],row["kind"]].append(float(row["elapsed_ms"]))
    write("REFERENCE_ALIGNED_COST.csv",[dict(epsilon=e,reference=r,kind=k,N=len(v),
                                             mean_ms=np.mean(v),p95_ms=np.quantile(v,.95),max_ms=max(v))
                                        for (e,r,k),v in sorted(groups.items())])


def coverage_and_timing():
    coverage = defaultdict(list)
    for row in read("COVERAGE_AUDIT.csv"):
        coverage[row["epsilon"],row["group"]].append(row)
        if row["group"]!="normal":
            coverage[row["epsilon"],"all_attack"].append(row)
    fields = ("like_full_fail","like_query_fail","future_full_fail","future_query_fail","interval_excluded",
              "interval_future_excluded","action_when_interval_excluded","coverage_joint_fail",
              "null_or_future_nonzero","empty_intersection","accepted_search","numerical_warning")
    write("COVERAGE_SUMMARY.csv",[dict(epsilon=e,group=g,N=len(rows),
                                      **{f"{x}_trials":int((array(rows,x)>0).sum()) for x in fields},
                                      **{f"{x}_steps":int(array(rows,x).sum()) for x in fields})
                                  for (e,g),rows in coverage.items()])
    groups = defaultdict(list)
    for row in read("ACTIVATION_RISK_TIMING.csv"):
        if row["group"]!="normal":
            groups[row["epsilon"],row["horizon"],row["order"]].append(row)
            groups[row["epsilon"],row["horizon"],"all"].append(row)
    write("ACTIVATION_RISK_TIMING_SUMMARY.csv",[dict(epsilon=e,horizon=h,order=g,N=len(rows),
        **{key:array(rows,key).sum() for key in ("pc_loss_before","pc_loss_from_sibc_first","pc_loss_steps_before",
                                                "pc_loss_steps_from_sibc_first","pc_loss_during_sibc_activity")})
        for (e,h,g),rows in groups.items()])


def figures(steps, oracle):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    colors = ("#A1543B", "#CB9857", "#6A8696", "#448780", "#354D69")
    fig_risk, risk_ax = plt.subplots(figsize=(5.4,3.8), layout="constrained")
    fig_gap, gap_axes = plt.subplots(1,2,sharey=True,figsize=(8.0,3.45),layout="constrained")
    for risk,marker in (("0.001","o"),("0.01","s")):
        sel=[r for r in steps if r["epsilon"]==risk and r["horizon"]=="w" and r["group"]=="attack_equal_weight"]
        for r,color in zip(sel,colors):
            normal = next(n for n in steps if n["epsilon"]==risk and n["horizon"]=="f"
                          and n["group"]=="normal" and n["method"]==r["method"])
            label = {"rho_0.5": "rho = 0.5"}.get(r["method"], r["method"])
            risk_ax.scatter(r["mse"],normal["max_single_loss"],c=color,marker=marker,label=label+" / "+risk)
    risk_ax.set(xlabel="Attack-window MSE (cm²)",ylabel="Peak normal loss per step (cm²)",
                ylim=(-1.e-6, .12), xticks=[.0435,.0445,.0455,.0465])
    risk_ax.set_yscale("symlog", linthresh=1.e-6)
    risk_ax.legend(fontsize=7,ncol=2,frameon=False,loc="upper center",bbox_to_anchor=(.5,-.18))
    labels = ("Gate","Enable","Direction","Interval","Step","Total")
    selected = [r for r in oracle if r["horizon"]=="w" and r["group"]=="attack_equal_weight"]
    for ax, r in zip(gap_axes,selected,strict=True):
        heights = np.array([r[key] for key in GAPS])
        endpoints = np.cumsum(heights)
        ax.bar(np.arange(5),heights,bottom=np.r_[0.,endpoints[:-1]],color=colors,width=.68)
        ax.bar(5,r["total_gap"],color="#5E6671",width=.68)
        for index,level in enumerate(endpoints):
            ax.hlines(level,index+.34,index+.66,color="#505050", linewidth=.7)
        ax.set(title=f'Risk parameter {r["epsilon"]}',xticks=np.arange(6),xticklabels=labels)
        ax.tick_params(axis="x",labelsize=8)
    gap_axes[0].set_ylabel("Mean conditional MSE gap (cm²)")
    for name,fig in (("STEP_RISK_PRECISION",fig_risk),("ORACLE_GAP_WATERFALL",fig_gap)):
        for ext in ("png","pdf"):
            fig.savefig(HERE/f"{name}.{ext}",dpi=300)
        plt.close(fig)


def main():
    steps=summarize_methods("STEP_ABLATION_PER_TRIAL.csv","method",("SIBC","PE","rho_0.5","Oracle"))
    write("STEP_ABLATION_SUMMARY.csv",steps)
    step_table(steps)
    write("STEP_TRADEOFF_FINAL.csv",[r for r in steps if r["method"] in ("SIBC","rho_0.5")])
    oracle=summarize_oracle()
    write("ORACLE_GAP_SUMMARY.csv",oracle)
    reference=summarize_methods("REFERENCE_ALIGNED_RESULTS.csv","reference",("R0","R1","R2"))
    write("REFERENCE_ALIGNED_SUMMARY.csv",reference)
    reference_table(reference)
    reference_waiting()
    coverage_and_timing()
    figures(steps,oracle)


if __name__ == "__main__":
    main()
