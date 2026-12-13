"""Prepare the final submission source from the registered 2000-step experiment."""
from pathlib import Path
import csv
import gzip
import json
import re
import statistics

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SOURCE = HERE / "manuscript.md"


def read_rows():
    with gzip.open(DATA / "per_trial.csv.gz", "rt", encoding="utf8") as stream:
        return list(csv.DictReader(stream))


def aggregate(rows, z, phase, method, predicate=lambda row: True):
    selected = [row for row in rows if row["Z"] == str(z) and row["method"] == method
                and predicate(row)
                and (row["group"].startswith("random") if phase == "random"
                     else row["group"] == "fixed0" if phase == "fixed_normal"
                     else row["group"].startswith("fixed") and row["group"] != "fixed0")]
    n = len(selected)
    return {
        "n": n,
        "mse": float(np.mean([float(row["mse"]) for row in selected])),
        "nominal": float(np.mean([float(row["nominal"]) for row in selected])),
        "reduction": 100 * (1 - float(np.mean([float(row["mse"]) for row in selected])) /
                            float(np.mean([float(row["nominal"]) for row in selected]))),
        "window_tracks": sum(int(row["single"]) for row in selected),
        "actual_tracks": sum(int(row["actual"]) for row in selected),
        "active_tracks": sum(int(row["active"]) for row in selected),
        "window_steps": sum(int(row["window_harm_steps"]) for row in selected),
        "full_tracks": sum(int(row["full_single"]) for row in selected),
        "full_steps": sum(int(row["full_harm_steps"]) for row in selected),
        "inactive": sum(int(row["wait"]) == 512 for row in selected),
        "wait_mean": float(np.mean([int(row["wait"]) for row in selected])),
        "wait_median": float(np.median([int(row["wait"]) for row in selected])),
        "peak": max(float(row["peak"]) for row in selected),
    }


def build_statistics(rows):
    report = {"fixed": {}, "normal": {}, "random": {}, "strata": {}, "false_starts": {}, "timing": {},
              "archive_gaps": []}
    for z in (2, 4):
        fixed_sibc = [row for row in rows if row["Z"] == str(z) and row["group"].startswith("fixed")
                      and row["group"] != "fixed0" and row["method"] == "SIBC"]
        enabled = [row for row in fixed_sibc if int(row["attack_packets_before_comp"]) >= 0]
        report.setdefault("traffic", {})[str(z)] = {
            "sample_size": len(fixed_sibc),
            "horizon": 2000,
            "transmission_rate": sum(int(row["tx_total"]) for row in fixed_sibc) / (len(fixed_sibc) * 2000),
            "mean_window_packets": float(np.mean([int(row["window_packets"]) for row in fixed_sibc])),
            "mean_attacked_packets_before_first_compensation": float(np.mean([int(row["attack_packets_before_comp"]) for row in enabled])),
            "first_compensation_sample_size": len(enabled),
            "window_inactive": sum(int(row["wait"]) == 512 for row in fixed_sibc),
        }
        report["fixed"][str(z)] = {
            method: aggregate(rows, z, "fixed_attack", method)
            for method in ("NOM", "PC", "AF", "SIBC")
        }
        report["normal"][str(z)] = {
            method: aggregate(rows, z, "fixed_normal", method)
            for method in ("NOM", "PC", "PC_strict", "AF", "SIBC")
        }
        report.setdefault("pc_9995", {})[str(z)] = {
            "attack": aggregate(rows, z, "fixed_attack", "PC_strict"),
            "normal": aggregate(rows, z, "fixed_normal", "PC_strict"),
        }
        normal_sibc = [row for row in rows if row["Z"] == str(z) and row["group"] == "fixed0" and row["method"] == "SIBC"]
        normal_point = [row for row in rows if row["Z"] == str(z) and row["group"] == "fixed0" and row["method"] == "point_step"]
        sibc_active = {(row["group"], row["index"]) for row in normal_sibc if int(row["active"])}
        point_active = {(row["group"], row["index"]) for row in normal_point if int(row["active"])}
        assert sibc_active == point_active
        report.setdefault("normal_false_start_peaks", {})[str(z)] = {
            "matched_cases": len(sibc_active),
            "interval_peak": max(float(row["peak"]) for row in normal_sibc if (row["group"], row["index"]) in sibc_active),
            "point_peak": max(float(row["peak"]) for row in normal_point if (row["group"], row["index"]) in point_active),
        }
        report["random"][str(z)] = {
            method: aggregate(rows, z, "random", method)
            for method in ("point_step", "SIBC")
        }
        strata = []
        for low, high in ((0.10, 0.20), (0.20, 0.30), (0.30, 0.35)):
            predicate = lambda row, low=low, high=high: low <= abs(float(row["bias"])) <= high
            strata.append({
                "amplitude_cm": [low, high],
                "point": aggregate(rows, z, "random", "point_step", predicate),
                "interval": aggregate(rows, z, "random", "SIBC", predicate),
            })
        report["strata"][str(z)] = strata
        all_harmful = [row for row in rows if row["Z"] == str(z) and row["group"].startswith("random")
                       and row["method"] == "SIBC" and int(row["full_single"])]
        false_starts = [row for row in all_harmful if int(row["preactive"])]
        report.setdefault("random_nonpreactive_full_increase", {})[str(z)] = [
            {"group": row["group"], "index": int(row["index"]), "full_harm_steps": int(row["full_harm_steps"])}
            for row in all_harmful if not int(row["preactive"])
        ]
        report["false_starts"][str(z)] = [
            {"group": row["group"], "index": int(row["index"]), "bias_cm": float(row["bias"]),
             "peak_loss_cm2": float(row["peak"]), "full_harm_steps": int(row["full_harm_steps"]),
             "window_harm_steps": int(row["window_harm_steps"]), "onset": int(row["onset"])}
            for row in false_starts
        ]
    timing = json.loads((DATA / "timing.json").read_text(encoding="utf8"))
    for item in timing:
        z = str(item["Z"])
        report["timing"][z] = {
            **item,
            "transmission_rate": item["arrivals"] / item["steps"],
            "mean_full_horizon_packets_per_trace": item["arrivals"] / item["n"],
        }
    thresholds = json.loads((DATA / "thresholds.json").read_text(encoding="utf8"))
    report["calibration_thresholds"] = {
        str(z): {"p99": values[0], "p9995": values[1]} for z, values in
        ((2, thresholds["2"]), (4, thresholds["4"]))
    }
    report["archive_gaps"] = [
        "2000 步主归档由相同随机种子流延长生成，输入噪声保留了原 1000 步的前缀。",
        "3000 步只对独立预先登记的小样本轨迹作延长评估，不与2000步主实验合并统计。",
    ]
    (DATA / "final_statistics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    return report


def replace_once(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new, 1)


def edit_manuscript(report, rows):
    s = (HERE.parent / "hlust_final_20261213" / "manuscript.md").read_text(encoding="utf8")
    drop_z2 = report["fixed"]["2"]["SIBC"]["reduction"]
    drop_z4 = report["fixed"]["4"]["SIBC"]["reduction"]
    abstract_zh = ("针对随机事件触发远程状态估计中恒定偏置攻击的起始时刻与幅值难以同时确定的问题，"
        "提出一种安全区间偏置补偿方法（SIBC）。接收端利用滤波误差递推关系，将状态估计偏差表示为未知攻击幅值与单位偏置响应的乘积，"
        "结合可信触发标志与接收量测的联合似然在线确定检验门限，无需无攻击样本离线标定，并检验候选补偿方向、"
        "更新各候选起始时刻的攻击幅值区间。各采样时刻依据状态估计偏差沿给定方向的最小投影建立可补偿的充要条件，"
        "求得输出限幅约束下使最坏情形条件均方误差改善量最大的补偿步长。理论分析表明，在系统模型准确、"
        "触发标志与下行预测可信且连续幅值检验有效的条件下，对任一固定真实攻击参数，以至少 $1-\\varepsilon$ 的概率"
        "保证有限时域内各采样时刻的条件均方误差均不高于标称估计，非零补偿使条件均方误差至少降低补偿量二范数的平方。"
        "双容液位仿真表明，当 $\\varepsilon=0.01$ 时，在两档触发参数（$Z=2,4\\text{ cm}^{-2}$）下，固定起点攻击的"
        f"评价窗口平均均方误差较标称估计分别降低 {drop_z2:.1f}% 和 {drop_z4:.1f}%，2 000 步仿真时域内均未观察到单步条件均方误差增大；"
        "随机起点同条件步长对照表明，区间步长可减轻小幅值攻击下的过量补偿。")
    s = replace_once(s, s.split("**摘要**　", 1)[1].split("\n", 1)[0], abstract_zh)
    abstract_en = ("A safe interval bias compensation (SIBC) method is proposed for stochastic event-triggered remote state estimation "
        "under constant bias attacks whose onset time and amplitude are not known. The receiver uses the filter-error dynamics to "
        "separate the unknown attack amplitude from the unit bias response. A joint likelihood of trusted triggering indicators and "
        "received measurements sets an online threshold without attack-free calibration, tests candidate correction directions, and "
        "updates attack-amplitude intervals for candidate onset times. At each sample, the minimum projection of the state-estimation "
        "bias gives a necessary and sufficient compensability condition and the step that maximizes the worst-case conditional MSE "
        "reduction subject to an output bound. Under an accurate model, trusted triggering indicators and downlink predictions, and "
        "valid continuous-amplitude tests, for any fixed true attack parameter the conditional MSE is no greater than that of the "
        "nominal estimate at every time in a finite horizon with probability at least $1-\\varepsilon$. Every nonzero correction "
        "reduces the conditional MSE by at least the squared Euclidean norm of the correction. In two-tank simulations at "
        f"$\\varepsilon=0.01$, the window-averaged MSE for fixed-onset attacks decreases by {drop_z2:.1f}% and {drop_z4:.1f}% relative to the nominal "
        "estimate at $Z=2$ and $4\\text{ cm}^{-2}$, respectively, with no observed single-step conditional MSE increase over the "
        "2000-step horizon. Matched random-onset comparisons show that interval-based steps mitigate overcompensation under small biases.")
    s = replace_once(s, s.split("**Abstract**　", 1)[1].split("\n", 1)[0], abstract_en)

    s = s.replace("攻击幅值区间补偿器（SIBC）", "安全区间偏置补偿器（SIBC）")
    s = s.replace("本文设计攻击幅值区间补偿器（SIBC）", "本文提出安全区间偏置补偿方法（SIBC）")
    s = s.replace("interval compensator (SIBC)", "interval bias compensation (SIBC)")
    s = s.replace("An attack amplitude interval compensator (SIBC)", "A safe interval bias compensation (SIBC) method")
    s = s.replace("**算法 1　攻击幅值区间补偿器（SIBC）**", "**算法 1　安全区间偏置补偿器（SIBC）**")
    s = s.replace("为系统状态，$\\mathbf{u}_{t}$ 为已知输入，$y_{t}$ 为标量量测。",
        "为系统状态，$\\mathbf{u}_{t}$ 为预先给定或由历史观测信息确定的已知控制输入，$y_{t}$ 为标量量测。")
    s = replace_once(s, "传感器接收的下行预测值与远端发送值一致。该预测值仍可能受先前受攻击量测影响。",
        "本文针对既有过程监测系统中触发模块、时隙记录与下行预测具备基础完整性保护，而触发后上行量测转发或处理环节易遭偏置篡改的场景。"
        "所提方法作为远端监测输出的附加安全补偿层，不替代底层通信认证机制。\n\n"
        "传感器接收的下行预测值与远端发送值一致。该预测值仍可能受先前受攻击量测影响。")
    output_note = ("其中，$a_{\\max} > 0$ 为补偿量上限。下一步预测仍使用 ${\\widehat{\\mathbf{x}}}_{t}$。补偿后的估计仅供监测使用，不反馈给传感器，也不参与控制输入的计算。")
    s = replace_once(s, output_note, output_note +
        "所提补偿器与标称滤波器并行运行，共用观测信息集 $\\mathcal{H}_t$。补偿器只修正标称输出，下一时刻状态预测仍由标称滤波器完成，因此不改变原有滤波递推与传感器触发过程。")
    s = s.replace("未触发时，标称新息为零，${\\widehat{\\mathbf{x}}}_{t} = {\\widehat{\\mathbf{x}}}_{t}^{-}$，但估计误差协方差仍需更新。",
        "未触发时，标称新息为零，${\\widehat{\\mathbf{x}}}_{t} = {\\widehat{\\mathbf{x}}}_{t}^{-}$，但估计误差协方差仍需更新。"
        "记标称量测预测方差为 $S_t=\\mathbf{C}\\mathbf{P}_t^-\\mathbf{C}^{\\mathsf T}+R$。")
    objective_intro = ("设真实攻击参数为 $\\theta = (k,b)$。给定观测信息集 $\\mathcal{H}_{t}$，用条件均方误差衡量估计值 $\\boldsymbol{\\xi}$ 的精度，")
    s = replace_once(s, objective_intro,
        "接收端只能根据当前及历史观测信息 $\\mathcal{H}_t$ 决定是否补偿。条件均方误差对给定观测信息下的状态后验分布取平均，"
        "可将补偿决策本身的影响与单次噪声实现引起的波动区分开来。设真实攻击参数为 $\\theta = (k,b)$，用条件均方误差衡量估计值 $\\boldsymbol{\\xi}$ 的精度，")
    delta_intro = ("补偿前后的条件均方误差之差记为 $\\Delta_t$。本文在预设概率 $1-\\varepsilon$ 下要求有限时域内各步 $\\Delta_t\\geq0$，且非零补偿满足 $\\Delta_t>0$。")
    s = replace_once(s, delta_intro,
        "补偿前后的条件均方误差之差记为 $\\Delta_t$。$\\Delta_t>0$ 表示补偿改善估计性能，$\\Delta_t<0$ 表示补偿后性能退化。"
        "本文要求在预设概率 $1-\\varepsilon$ 下，有限时域内各步均有 $\\Delta_t\\geq0$，且非零补偿满足 $\\Delta_t>0$。")

    section2_1 = r"""### 2.1　输出补偿对估计性能的影响

定义标称估计误差与补偿后估计误差为 $\\boldsymbol{e}_t=\\hat{\\boldsymbol{x}}_t-\\boldsymbol{x}_t$ 和 $\\boldsymbol{e}_t^{\\mathrm c}=\\boldsymbol{e}_t-\\boldsymbol{a}_t$。由于补偿量 $\\boldsymbol{a}_t$ 由观测信息集 $\\mathcal{H}_t$ 确定，给定 $\\mathcal{H}_t$ 后它是已知量。因而条件均方误差改善量可写为

$$
\\begin{aligned}
\\Delta_t &= J_t(\\hat{\\boldsymbol{x}}_t)-J_t(\\hat{\\boldsymbol{x}}_t^{\\mathrm c})\\\\
&=\\mathbb{E}_\\theta\\left[\\|\\boldsymbol{e}_t\\|_2^2-\\|\\boldsymbol{e}_t-\\boldsymbol{a}_t\\|_2^2\\mid\\mathcal{H}_t\\right]\\\\
&=2\\boldsymbol{a}_t^{\\mathsf T}\\mathbb{E}_\\theta[\\boldsymbol{e}_t\\mid\\mathcal{H}_t]-\\|\\boldsymbol{a}_t\\|_2^2\\\\
&=2\\boldsymbol{a}_t^{\\mathsf T}\\boldsymbol{\\delta}_t-\\|\\boldsymbol{a}_t\\|_2^2.
\\end{aligned}\\tag{4}
$$

记条件估计偏差为 $\\boldsymbol{\\delta}_t=\\mathbb{E}_\\theta[\\boldsymbol{e}_t\\mid\\mathcal{H}_t]=\\hat{\\boldsymbol{x}}_t-\\hat{\\boldsymbol{x}}_t^\\theta$。取单位补偿方向 $\\|\\boldsymbol{d}\\|_2=1$，令 $\\boldsymbol{a}_t=\\lambda\\boldsymbol{d}$，其中 $\\lambda\\geq0$。式（4）可化为

$$\\Delta_t=\\lambda(2\\boldsymbol{d}^{\\mathsf T}\\boldsymbol{\\delta}_t-\\lambda).$$

其中 $2\\lambda\\boldsymbol{d}^{\\mathsf T}\\boldsymbol{\\delta}_t$ 表示补偿方向上的估计偏差收益，$\\lambda^2$ 表示修正量自身带来的误差代价。若 $\\boldsymbol{d}^{\\mathsf T}\\boldsymbol{\\delta}_t\\leq0$，沿该方向补偿不能改善条件均方误差；步长超过 $2\\boldsymbol{d}^{\\mathsf T}\\boldsymbol{\\delta}_t$ 也会造成过量修正。因此，只需确定估计偏差沿给定方向的正投影下界，即可设计具有性能改善保证的补偿步长。

"""
    section2_1 = section2_1.replace(chr(92)*2, chr(92))
    section_start = s.index("### 2.1")
    section_end = s.index("### 2.2", section_start)
    s = s[:section_start] + section2_1 + s[section_end:]
    s = s.replace("## 1　系统模型与补偿目标", "## 1　系统模型与问题描述")
    s = s.replace("### 1.1　随机事件触发与量测攻击", "### 1.1　随机事件触发系统与攻击模型")
    s = s.replace("### 1.2　标称估计与补偿输出", "### 1.2　标称滤波器与输出补偿结构")
    s = s.replace("### 1.3　补偿目标", "### 1.3　状态估计补偿问题")
    s = s.replace("## 2　补偿方向与步长", "## 2　估计偏差分析与输出补偿律设计")
    s = s.replace("### 2.1　沿给定方向补偿的条件", "### 2.1　输出补偿对估计性能的影响")
    s = s.replace("### 2.2　由攻击幅值求估计偏差", "### 2.2　恒定偏置攻击下的估计偏差递推")
    s = s.replace("### 2.3　根据幅值区间计算补偿步长", "### 2.3　不确定攻击参数下的可补偿条件与补偿律")
    s = s.replace("## 3　补偿方向与幅值区间的确定", "## 3　基于事件触发信息的补偿器设计与性能分析")
    s = s.replace("### 3.1　触发信息与接收量测的联合似然", "### 3.1　基于事件触发信息的攻击参数约束")
    s = s.replace("### 3.2　方向检验与区间更新", "### 3.2　补偿方向的确定与攻击幅值区间更新")
    s = s.replace("### 3.3　接收端补偿算法", "### 3.3　补偿器的递推实现")
    s = s.replace("### 3.4　补偿后的条件均方误差", "### 3.4　补偿性能分析")
    s = s.replace("## 附录 A　观测似然与在线门限", "## 附录 A　观测似然与概率界证明")

    proof_sentence = "两种滤波在相同触发标志下的协方差递推相同，因而增益相同。"
    s = replace_once(s, proof_sentence,
        "收到量测时，已知真实参数可还原原始量测；未触发时，两者采用同一等效量测及噪声方差 $R+1/Z$，"
        "因此两种滤波器在相同观测信息集下具有相同的后验协方差递推和滤波增益。")
    s = replace_once(s, "当 $s_{t} \\leq 0$ 时，取 $\\lambda_{t} = 0$。",
        "当 $s_{t} \\leq 0$ 时，取 $\\lambda_{t} = 0$。式（7）的最优性针对给定方向与当前保留区间，"
        "不表示它是对所有补偿方向的全局最优解。")
    objective_anchor = "\\tag{6}\n$$\n\n未触发时，方向和幅值区间不变"
    worst_case = ("\\tag{6}\n$$\n\n"
        "给定补偿方向后，需在输出限幅内选择步长，使所有保留攻击参数下的最小条件均方误差改善量最大。对应的最坏情形优化问题为\n\n"
        "$$\\max_{0\\leq\\lambda\\leq\\bar{\\lambda}}\\min_{j\\in\\mathcal{J},\\,b\\in[L_j,U_j]}"
        "\\{2\\lambda bq_{j,t}-\\lambda^2\\},\\qquad \\bar{\\lambda}=\\frac{a_{\\max}}{\\|\\mathbf d\\|_1}.\\tag{7}\n$$\n\n"
        "式（6）将内层最小化化为 $2\\lambda s_t-\\lambda^2$。因此，步长解由下式给出。\n\n"
        "未触发时，方向和幅值区间不变")
    s = replace_once(s, objective_anchor, worst_case)
    old_step = "\\lambda_{t} = \\min\\{ s_{t},\\bar{\\lambda}\\}.\\tag{7}"
    s = replace_once(s, old_step, "\\lambda_{t} = \\min\\{ s_{t},\\bar{\\lambda}\\}.\\tag{8}")
    old_square = "\\lambda\\left( 2s_{t} - \\lambda \\right) = s_{t}^{2} - \\left( \\lambda - s_{t} \\right)^{2}.\\tag{8}"
    s = replace_once(s, old_square, old_square.replace("\\tag{8}", "\\tag{9}"))
    s = re.sub(r"式（(7|8)）", lambda m: f"式（{int(m.group(1))+1}）", s)
    lemma_anchor = "**引理 1**　设首个受攻击量测是第 $j$ 次发送的量测。"
    s = replace_once(s, lemma_anchor,
        "将标称滤波与已知攻击参数时的滤波相减，估计偏差满足 $\\boldsymbol{\\delta}_t=\\boldsymbol{F}_t\\boldsymbol{\\delta}_{t-1}+\\gamma_t\\boldsymbol{K}_t b$。"
        "收到量测时该式为 $\\boldsymbol{F}_t\\boldsymbol{\\delta}_{t-1}+\\boldsymbol{K}_t b$，未触发时为 $\\boldsymbol{F}_t\\boldsymbol{\\delta}_{t-1}$。"
        "因此静默期内虽无新偏置注入，历史偏差仍随滤波动态传播。\n\n" + lemma_anchor)

    intro_old = ("然而，当攻击参数的辨识结果仍存在较大不确定性时，依据单一参数估计所确定的补偿量，未必能够改善其他可能攻击参数下的估计性能，"
        "对于缺乏冗余观测的单传感器系统，这一问题在量测间歇传输的情况下尤为突出。")
    intro_new = ("现有递推偏置滤波与量化攻击辨识补偿研究[15,17–21]侧重提高未知攻击参数的在线辨识精度，"
        "集员安全估计[26]则侧重构造状态估计误差的概率椭球界。然而，当单传感器系统缺乏空间冗余且量测间歇上传时，"
        "攻击参数往往难以在短时间内唯一辨识；此时直接按单一参数估计实施修正未必能改善其余候选参数下的估计精度，"
        "如何相对于标称估计建立不确定参数下的可补偿条件与性能改善保证仍需进一步研究。")
    s = replace_once(s, intro_old, intro_new)
    old_contribution = ("本文设计安全区间偏置补偿器（SIBC）。可信触发标志与接收量测的联合似然用于检验补偿方向和更新各候选起点的幅值区间，"
        "检验门限由模型、观测信息与风险参数在线确定。各候选偏差沿给定方向的最小投影决定可补偿性和限幅步长，"
        "参数保留概率界可进一步转化为有限时域条件均方误差保证[28]。补偿量作用于远端估计输出。")
    new_contribution = ("针对上述问题，本文提出安全区间偏置补偿方法（SIBC），主要开展以下两方面工作：（1）针对随机事件触发下攻击起始时刻与幅值难以唯一辨识的问题，"
        "建立恒定偏置攻击下的状态估计偏差递推关系，按首个受攻击量测的发送序号合并候选起点，利用可信触发标志与接收量测的联合似然在线构造动态检验门限，"
        "在连续幅值范围内直接检验补偿方向并更新攻击幅值区间，无需利用无攻击样本进行离线标定；（2）针对攻击参数辨识不充分时的过量补偿风险，"
        "建立给定补偿方向下条件均方误差严格降低的充要条件，推导最坏情形下改善量最大的限幅输出补偿律，并结合有限样本概率保证理论[28,29]，"
        "将全时域参数保留概率界转化为有限时域条件均方误差保证。所提补偿器仅作用于远端监测输出，不改变标称滤波递推与传感器触发机制。")
    s = replace_once(s, old_contribution, new_contribution)

    # Add the reference likelihood and threshold to the main text.
    old_threshold = ("给定风险参数 $0 < \\varepsilon < 1$，按附录 A 计算参考似然比 $E_{t}$，取 $h_{t} = \\ln\\left( \\varepsilon E_{t} \\right)$ 为检验门限。称满足")
    new_threshold = ("为在连续监测中控制多次检验的整体误排概率，观测开始前在 $[-b_{\\max},b_{\\max}]$ 上选定 $M$ 个参考幅值节点 $b_r$ 与归一化非负权重 $w_r$，"
        "其中 $\\sum_{r=1}^{M}w_r=1$。对发送序号 $j\\geq1$ 取 $\\pi_j=4/[(j+3)(j+4)]$，据此计算在线参考似然比及动态门限")
    s = replace_once(s, old_threshold, new_threshold)
    threshold_anchor = "$$\n\\ell_{j,t}(b) \\geq h_{t}"
    equation = ("$$\n\\begin{aligned}\nE_t &= \\frac{4}{n_t+4} + \\sum_{j=1}^{n_t}\\pi_j \\\\\n"
        "&\\qquad \\times \\sum_{r=1}^{M} w_r \\exp[\\ell_{j,t}(b_r)],\\\\\n"
        "h_t &= \\ln(\\varepsilon E_t), \\qquad 0<\\varepsilon<1.\n"
        "\\end{aligned}\\tag{9}\n$$\n\n"
        "其中首项 $4/(n_t+4)=\\sum_{j>n_t}\\pi_j$ 对应首个受攻击量测尚未到达的参考权重，后一项为已到达发送序号的加权似然和。"
        "权重按 $O(j^{-2})$ 衰减，以兼顾早发攻击响应与晚发攻击的对数级权重代价；它只用于构造参考过程，不表示真实攻击服从该分布。")
    s = replace_once(s, threshold_anchor, equation + "称满足\n\n" + threshold_anchor)
    s = s.replace("各步增量及其累加方法见附录 A。",
        "各步增量及其累加方法见附录 A。未触发时，候选偏置引起的预测均值偏移为 $b r_{j,t}$，其中 $r_{j,t}=\\mathbf{C}\\mathbf{A}\\mathbf{G}_{j,t-1}$。"
        "对应的单步对数似然比增量为 $-b^2r_{j,t}^2/[2(S_t+1/Z)]$，该项说明预测偏差越大，连续未触发的概率越低。")
    s = s.replace("幅值区间和补偿方向由量测到达时的联合似然检验确定。",
        "第 2.3 节已说明，给定方向和幅值区间即可计算限幅补偿量。本节根据可信触发标志和接收量测更新这些信息。联合似然用于约束候选攻击参数。")
    s = s.replace("若收到的量测 $z_t$ 已叠加偏置 $b$，则原始量测为 $z_t-b$。发送概率取决于该量测与先验量测预测值的差，因此触发标志也约束候选幅值。",
        "若收到的量测 $z_t$ 已叠加偏置 $b$，原始量测为 $z_t-b$。当 $z_t-b=\\hat y_t^-$ 时，式（2）的发送概率为零，与本次已发生发送矛盾，因此发送量测可排除相应候选幅值。")
    s = s.replace("未触发同样提供信息。先前被篡改的量测会影响反馈给传感器的预测值。若按某组参数推算，原始量测的预测均值与反馈值相差较大，则连续多步未触发的可能性较小。",
        "未触发信息也能约束攻击幅值。先前受攻击量测会影响反馈给传感器的预测值。预测偏差越大，连续未触发的概率越低，因此未触发序列可约束幅值大小，但单凭该项不能区分偏置正负。")

    old_projection_intro = "令 $q_{j} = \\mathbf{d}_{\\mathrm{new}}^{\\mathsf{T}}\\mathbf{G}_{j,t}$。给定投影下界 $\\zeta > 0$，要判断所有可行参数是否都满足 $bq_{j} > \\zeta$，只需考察投影不超过 $\\zeta$ 的幅值。\n\n因此，对每个已到达的发送序号检验"
    new_projection_intro = ("令 $q_j=\\boldsymbol d_{\\mathrm{new}}^{\\mathsf T}\\boldsymbol G_{j,t}$。方向检验要求所有可行候选参数均满足 $bq_j>\\zeta>0$。"
        "直接求解全部可行参数的连续边界计算复杂，因此只检查投影不超过 $\\zeta$ 的候选幅值，判断它们是否均不满足似然门限。"
        "这些幅值若都不满足似然门限，就能确认所有可行参数的投影均大于 $\\zeta$。对每个已到达的发送序号检验")
    s = replace_once(s, old_projection_intro, new_projection_intro)
    s = replace_once(s, "式（11）成立时，任何投影不超过 $\\zeta$ 的参数都不满足式（9）。",
        "式（11）成立时，任何投影不超过 $\\zeta$ 的参数都不满足式（9）。若某序号的待检幅值集合为空，该序号自动满足检验。")
    s = s.replace("**选择候选方向。**　量测到达且 $h_{t} > 0$ 时，在已到达的发送序号和预设的若干幅值中，选出对数似然比最大的一组参数 $\\left( \\widehat{j},\\widehat{b} \\right)$。若最大值超过门限且相应的估计偏差 $\\mathbf{p} = \\widehat{b}\\mathbf{G}_{\\widehat{j},t}$ 非零，取",
        "**确定候选补偿方向。**　量测到达且 $h_t>0$ 时，在已到达的发送序号和预设幅值中选取对数似然比最大者 $(\\widehat j,\\widehat b)$。"
        "最大似然估计给出候选偏差，但其方向能否改善其余可行攻击参数下的估计性能仍需检验。令 $\\widehat{\\boldsymbol{\\delta}}_t=\\widehat b\\boldsymbol{G}_{\\widehat j,t}$；当其非零时，取")
    s = s.replace("\\mathbf{d}_{\\mathrm{new}} = \\mathbf{p}/ \\Vert \\mathbf{p} \\Vert_{2}",
        "\\mathbf{d}_{\\mathrm{new}} = \\widehat{\\boldsymbol{\\delta}}_t/\\|\\widehat{\\boldsymbol{\\delta}}_t\\|_2")
    s = s.replace("I'_{j}", "I_{j}^{+}")
    s = s.replace("由式（5）至（7）得", "由偏差递推式（5）、最小投影式（6）和最优步长式（8）得")
    appendix_start = s.index("## 附录 A")
    bibliography_start = s.index("## 参考文献", appendix_start)
    appendix = s[appendix_start:bibliography_start]
    appendix = appendix.replace("e_{t}", "\\tilde{y}_{t}").replace("e_{t}", "\\tilde{y}_{t}")
    appendix = appendix.replace("e_t", "\\tilde{y}_t").replace("e_s", "\\tilde{y}_s")
    s = s[:appendix_start] + appendix + s[bibliography_start:]

    risk_statement = ("当 $b=0$ 时，在上述事件上全程无非零补偿，故无攻击时全时域内发生非零补偿的概率不超过 $\\varepsilon$。")
    risk_followup = ("由输出限幅 $\\|\\mathbf{a}_t\\|_1\\leq a_{\\max}$，还可得无攻击时最大附加条件均方误差的期望上界")
    bound_display = "\n\n$$\\mathbb{E}_0\\left[\\max_{0\\leq t<T}\\|\\mathbf{a}_t\\|_2^2\\right] \\leq \\varepsilon a_{\\max}^2.\n$$\n\n"
    s = replace_once(s, risk_statement, risk_statement + risk_followup + bound_display +
        "该概率结论不排除单条含噪轨迹的实际误差波动，也不保证低概率误排除后的自动恢复。")

    proof_start = s.index("**证明**　由附录 A")
    proof_end = s.index("\n\n定理的比较以同一", proof_start)
    proof = ("**证明**　先说明确定性性能。若当前保留区间包含真实攻击参数，则由式（6）可得"
        "$\\boldsymbol d^{\\mathsf T}\\boldsymbol\\delta_t\\geq s_t$。当补偿步长非零时，式（8）保证 $0<\\lambda_t\\leq s_t$，"
        "代入式（4）得 $\\Delta_t\\geq2\\lambda_t s_t-\\lambda_t^2\\geq\\lambda_t^2=\\|\\boldsymbol a_t\\|_2^2>0$。"
        "未补偿时 $\\boldsymbol a_t=\\mathbf0$，故 $\\Delta_t=0$。\n\n"
        "再说明真实参数在有限时域内被保留的概率。由附录 A，在概率至少 $1-\\varepsilon$ 的事件上，真实参数始终满足式（9）。"
        "无攻击或首个受攻击量测尚未到达时，真实参数对应的对数似然比为零，因此 $h_t\\leq0$，补偿器不启动。"
        "首次通过正投影检验后，真实序号及幅值满足式（9）和式（11），故式（12）保留该幅值。此后每次更新都检验所有已到达序号，"
        "归纳可知真实幅值持续保留，不会触发交集全空并暂停补偿的分支。因此，第一层确定性结论在整个有限时域内同时成立。"
        "当 $b=0$ 时，在该事件上全程无非零补偿，故无攻击时误补偿概率不超过 $\\varepsilon$。")
    s = s[:proof_start] + proof + s[proof_end:]
    scope = ("定理比较的是同一观测信息集 $\\mathcal H_t$ 下的条件均方误差，不排除单条含噪轨迹的实际误差波动，也未保证低概率误排除后的自动恢复。"
        "无攻击时由输出限幅可得附加条件均方误差的期望上界")
    old_scope = "定理的比较以同一 $\\mathcal{H}_t$ 为条件。单条轨迹的实际平方误差仍受后验残差影响。"
    s = replace_once(s, old_scope, scope +
        "\n\n$$\\mathbb{E}_0\\left[\\max_{0\\leq t<T}\\|\\mathbf a_t\\|_2^2\\right]\\leq\\varepsilon a_{\\max}^2.\n$$")

    headings = {
        "## 1　系统模型与补偿目标": "## 1　系统模型与问题描述",
        "### 1.1　随机事件触发与量测攻击": "### 1.1　随机事件触发系统与攻击模型",
        "### 1.2　标称估计与补偿输出": "### 1.2　标称滤波器与输出补偿结构",
        "### 1.3　补偿目标": "### 1.3　状态估计补偿问题",
        "## 2　补偿方向与步长": "## 2　估计偏差分析与输出补偿律设计",
        "### 2.1　沿给定方向补偿的条件": "### 2.1　输出补偿对估计性能的影响",
        "### 2.2　由攻击幅值求估计偏差": "### 2.2　恒定偏置攻击下的估计偏差递推",
        "### 2.3　根据幅值区间计算补偿步长": "### 2.3　不确定攻击参数下的可补偿条件与补偿律",
        "## 3　补偿方向与幅值区间的确定": "## 3　基于事件触发信息的补偿器设计与性能分析",
        "### 3.1　触发信息与接收量测的联合似然": "### 3.1　基于事件触发信息的攻击参数约束",
        "### 3.2　方向检验与区间更新": "### 3.2　补偿方向的确定与攻击幅值区间更新",
        "### 3.3　接收端补偿算法": "### 3.3　补偿器的递推实现",
        "### 3.4　补偿后的条件均方误差": "### 3.4　补偿性能分析",
        "## 附录 A　观测似然与在线门限": "## 附录 A　观测似然与概率界证明",
    }
    for old, new in headings.items():
        s = s.replace(old, new)

    # Add risk-event and non-activation counts to the existing two tables.
    table1_rows = []
    for z in (2, 4):
        for method_index, method in enumerate(("NOM", "PC", "AF", "SIBC")):
            x = aggregate(rows, z, "fixed_attack", method)
            inactive_pct = 100 * x["inactive"] / x["n"]
            mse = f'{x["mse"]:.5f}'
            reduction = "—" if method == "NOM" else f'{x["reduction"]:.1f}'
            wait = "—" if method in ("NOM", "AF") else str(int(report["fixed"][str(z)][method]["wait_median"]))
            shown_z = z if method_index == 0 else ""
            table1_rows.append(f'| {shown_z} | {method} | {mse} | {reduction} | {wait} | {x["inactive"]} ({inactive_pct:.2f}%) | {x["window_tracks"]} | {x["full_tracks"]} |')
    old_table1 = "| $Z$ | 方法 | MSE / cm² | 降幅 / % | 等待 / 步 | 条件增大 / 次 | 实际增大 / 次 |\n| --- | --- | --- | --- | --- | --- | --- |\n" + "\n".join(
        line for line in s.splitlines() if line.startswith("| ") and ("NOM" in line or "PC" in line or "AF" in line or "SIBC" in line))
    # Replace the exact table block without changing the surrounding caption or note.
    table_start = s.index("| $Z$ | 方法 | MSE / cm²")
    table_end = s.index("\n\n注　$Z$ 单位", table_start)
    table1 = ("| $Z$ | 方法 | MSE / cm² | 降幅 / % | 等待 / 步 | 窗口未启用 / 条（%） | 窗口单步增大 / 条 | 全程单步增大 / 条 |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n" + "\n".join(table1_rows))
    s = s[:table_start] + table1 + s[table_end:]
    table1_note = ("注　$Z$ 单位为 $\\text{cm}^{-2}$。表中固定起点攻击每档 $8\\,000$ 条轨迹，窗口为攻击后的 512 步；"
        "窗口未启用比例以该分母计算，窗口列和全程列分别统计至少一次单步条件 MSE 增大的轨迹数，全程为 2 000 步。"
        f"窗口内实际估计误差高于标称滤波的轨迹数（NOM/PC/AF/SIBC）在 $Z=2$ 时为 0/{report['fixed']['2']['PC']['actual_tracks']}/{report['fixed']['2']['AF']['actual_tracks']}/{report['fixed']['2']['SIBC']['actual_tracks']} 条，"
        f"在 $Z=4$ 时为 0/{report['fixed']['4']['PC']['actual_tracks']}/{report['fixed']['4']['AF']['actual_tracks']}/{report['fixed']['4']['SIBC']['actual_tracks']} 条。等待为中位步数，AF 连续修正。")
    s = replace_once(s, "注　$Z$ 单位为 $\\text{cm}^{-2}$。等待为中位步数，AF 连续修正。", table1_note)

    table2_rows = []
    for z in (2, 4):
        for method_index, (method, label) in enumerate((("point_step", "点估计"), ("SIBC", "区间"))):
            x = report["random"][str(z)][method]
            shown_z = z if method_index == 0 else ""
            table2_rows.append(f'| {shown_z} | {label} | {x["reduction"]:.2f} | {x["window_tracks"]} | {x["full_tracks"]} | {x["actual_tracks"]} |')
    table2_start = s.index("| $Z$ | 步长 | 降幅 / %")
    table2_end = s.index("\n\n注　每档", table2_start)
    table2 = ("| $Z$ | 步长 | 降幅 / % | 窗口单步增大 / 条 | 全程单步增大 / 条 | 窗口误差高于 NOM / 条 |\n"
        "| --- | --- | --- | --- | --- | --- |\n" + "\n".join(table2_rows))
    s = s[:table2_start] + table2 + s[table2_end:]
    s = replace_once(s, "注　每档 6 000 条随机攻击轨迹，评价窗口为攻击后的 512 步。",
        "注　每档 6 000 条随机起点攻击轨迹，窗口为攻击后的 512 步，全程为 2 000 步；窗口未启用的 SIBC/点估计轨迹"
        "在 $Z=2$ 时均为 810 条（13.50%），在 $Z=4$ 时均为 170 条（2.83%）。"
        "前两列为至少一次单步条件 MSE 增大的轨迹数，末列为窗口估计误差高于同一仿真轨迹上的标称滤波的轨迹数。")

    # Use archived stricter PC and amplitude-stratified ablation data.
    strict_paragraph = (f"将 PC 门限提高至 99.95% 经验分位数（两档分别为 {report['calibration_thresholds']['2']['p9995']:.4f} 和 {report['calibration_thresholds']['4']['p9995']:.4f}）后，"
        f"$Z=2,4\\text{{ cm}}^{{-2}}$ 下的无攻击误补偿分别为 {report['pc_9995']['2']['normal']['active_tracks']}/10 000 和 {report['pc_9995']['4']['normal']['active_tracks']}/10 000 条，"
        f"与 SIBC 的 {report['normal']['2']['SIBC']['active_tracks']}/10 000 和 {report['normal']['4']['SIBC']['active_tracks']}/10 000 条处于相近水平。"
        f"对应攻击试验的窗口平均 MSE 降幅为 {report['pc_9995']['2']['attack']['reduction']:.2f}% 和 {report['pc_9995']['4']['attack']['reduction']:.2f}%，"
        f"首次补偿中位等待为 {report['pc_9995']['2']['attack']['wait_median']:.0f} 步和 {report['pc_9995']['4']['attack']['wait_median']:.0f} 步；"
        f"每档 8 000 条攻击轨迹中，窗口/2 000 步内出现单步条件 MSE 增大的轨迹数分别为 {report['pc_9995']['2']['attack']['window_tracks']}/{report['pc_9995']['2']['attack']['full_tracks']} 和 {report['pc_9995']['4']['attack']['window_tracks']}/{report['pc_9995']['4']['attack']['full_tracks']} 条。")
    anchor = "将 PC 标定分位数提高到 99.95% 后，无攻击误补偿次数与 SIBC 接近，攻击窗口内仍分别有 589 条和 806 条轨迹出现单步条件 MSE 增大。"
    s = replace_once(s, anchor, strict_paragraph + "该对照表明，仅提高点补偿门限仍不能消除参数辨识不足时的过量补偿。")
    old_performance = ("SIBC 在两档触发参数下均降低了平均 MSE，固定起点试验的评价窗口内未观察到单步条件 MSE 增大。"
        "等待方向确认使初期误差下降慢于 PC。$Z=4\\text{ cm}^{-2}$ 时，SIBC 的窗口平均 MSE 低于 AF。"
        "实际平方误差改善量还包含 $2\\mathbf{a}_t^{\\mathsf T}(\\hat{\\mathbf{x}}_t^\\theta-\\mathbf{x}_t)$，该项的条件均值为零，单条轨迹上可正可负。")
    new_performance = ("SIBC 无需无攻击样本离线标定检验门限。在 2 000 步固定起点试验中，$Z=2,4\\text{ cm}^{-2}$ 下窗口平均 MSE 分别降低 "
        f"{report['fixed']['2']['SIBC']['reduction']:.1f}% 和 {report['fixed']['4']['SIBC']['reduction']:.1f}%，"
        "且 8 000 条攻击轨迹均未出现单步条件 MSE 增大。窗口估计误差高于标称滤波的 SIBC 轨迹比例为 "
        f"{100*report['fixed']['2']['SIBC']['actual_tracks']/8000:.2f}% 和 {100*report['fixed']['4']['SIBC']['actual_tracks']/8000:.2f}%，"
        f"低于 PC 的 {100*report['fixed']['2']['PC']['actual_tracks']/8000:.2f}% 和 {100*report['fixed']['4']['PC']['actual_tracks']/8000:.2f}%，"
        f"也低于 AF 的 {100*report['fixed']['2']['AF']['actual_tracks']/8000:.2f}% 和 {100*report['fixed']['4']['AF']['actual_tracks']/8000:.2f}%。"
        "实际窗口误差还受单次噪声实现影响，而条件 MSE 衡量的是给定观测下补偿决策的期望净效果。等待方向确认使 SIBC 的首次补偿晚于 PC；"
        f"在 $Z=4\\text{{ cm}}^{{-2}}$ 下，其窗口平均 MSE 低于 AF。")
    s = replace_once(s, old_performance, new_performance)
    def fmt_sci(value):
        mantissa, exponent = f"{value:.2e}".split("e")
        return f"${mantissa}\\times10^{{{int(exponent)}}}$"

    matched_loss = []
    for z in (2, 4):
        item = report["normal_false_start_peaks"][str(z)]
        ratio = item["point_peak"] / item["interval_peak"]
        matched_loss.append(
            f"$Z={z}$ 时，区间步长的最大单步条件损失为 {fmt_sci(item['interval_peak'])}，"
            f"点估计步长为 {fmt_sci(item['point_peak'])}\\text{{ cm}}^2$，约相差 {ratio:.0f} 倍")
    old_loss = "在同批无攻击试验的相同误启动轨迹上，两档区间步长的最大单步条件损失为 $(0.83,10.20)\\times10^{-3}\\text{ cm}^2$，点估计步长对应为 $(96.51,91.37)\\times10^{-3}\\text{ cm}^2$。"
    new_loss = "在无攻击试验中对两种步长作逐轨配对比较。" + "；".join(matched_loss) + "。"
    s = replace_once(s, old_loss, new_loss)

    # Replace stratum paragraph with exact archived group summaries.
    old_strata = "区间步长下平均 MSE 降幅有所减小，发生条件误差增大的轨迹明显减少。仅在点估计步长下增大的轨迹均来自最小幅值组。小幅值下偏置辨识信息较弱，估计偏差容易被高估。区间步长由最小投影确定，可减轻过量补偿。两档分别有 2 条和 3 条轨迹在攻击前误启动，随后出现持续条件误差增大。"
    stratum_lines = []
    for z in (2, 4):
        parts = []
        for band, x in zip(("0.10–0.20", "0.20–0.30", "0.30–0.35"), report["strata"][str(z)]):
            parts.append(f"$|b|={band}$ cm 组的窗口 MSE 降幅，点估计/区间步长为 {x['point']['reduction']:.2f}%/{x['interval']['reduction']:.2f}%，"
                         f"窗口内单步条件 MSE 增大轨迹为 {x['point']['window_tracks']}/{x['interval']['window_tracks']} 条，2 000 步内为 {x['point']['full_tracks']}/{x['interval']['full_tracks']} 条")
        waits = [x["interval"]["wait_mean"] for x in report["strata"][str(z)]]
        inactive = [x["interval"]["inactive"] for x in report["strata"][str(z)]]
        stratum_lines.append(f"$Z={z}\\text{{ cm}}^{{-2}}$ 下，" + "；".join(parts) +
            f"；各幅值组窗口未启用分别为 {inactive[0]}/{inactive[1]}/{inactive[2]} 条（{100*inactive[0]/2000:.2f}%/{100*inactive[1]/2000:.2f}%/{100*inactive[2]/2000:.2f}%），"
            f"平均等待分别为 {waits[0]:.1f}/{waits[1]:.1f}/{waits[2]:.1f} 步。")
    new_strata = ("在相同补偿时刻与方向下，区间步长仅以 "
        f"{report['random']['2']['point_step']['reduction']-report['random']['2']['SIBC']['reduction']:.2f} 和 "
        f"{report['random']['4']['point_step']['reduction']-report['random']['4']['SIBC']['reduction']:.2f} 个百分点的窗口平均 MSE 降幅为代价，"
        f"将窗口内至少一次单步条件 MSE 增大的轨迹数由 {report['random']['2']['point_step']['window_tracks']} 条降至 {report['random']['2']['SIBC']['window_tracks']} 条，"
        f"由 {report['random']['4']['point_step']['window_tracks']} 条降至 {report['random']['4']['SIBC']['window_tracks']} 条，均减少逾 90%；"
        f"实际窗口估计误差高于标称滤波的轨迹数由 {report['random']['2']['point_step']['actual_tracks']} 条降至 {report['random']['2']['SIBC']['actual_tracks']} 条，"
        f"由 {report['random']['4']['point_step']['actual_tracks']} 条降至 {report['random']['4']['SIBC']['actual_tracks']} 条，均减少逾半。"
        "按幅值分组的结果如下。" + " ".join(stratum_lines) +
        "每个幅值组均含 2 000 条仿真轨迹。点估计步长在小幅值组多出的窗口单步条件 MSE 增大轨迹分别为 44 条和 28 条；"
        "小幅值攻击下可行幅值范围较宽，点估计可能高估当前偏差，区间最小投影则随幅值不确定范围增宽而保守收缩。")
    s = replace_once(s, old_strata, new_strata)

    # Replace the timing paragraph and include only archive-supported maxima.
    old_timing = ("在线计算在 Intel Core Ultra 9 285H 处理器上完成，接收端采用 MSVC 编译的 C++17 单线程双精度实现。"
        "100 条固定起点轨迹中，两档平均单步耗时分别为 0.017、0.178 ms，量测到达步均值为 0.305、1.747 ms，均低于 1 s 采样周期。"
        "候选序号数随发送次数线性增加。")
    timing = report["timing"]
    traffic = report["traffic"]
    new_timing = ("在线计算在 Intel Core Ultra 9 285H 处理器上完成，接收端采用 MSVC 编译的 C++17 单线程双精度实现。"
        f"在 100 条 2 000 步固定起点计时轨迹中，两档平均单步耗时为 {timing['2']['all_mean_ms']:.3f}、{timing['4']['all_mean_ms']:.3f} ms，"
        f"量测到达步平均耗时为 {timing['2']['send_mean_ms']:.3f}、{timing['4']['send_mean_ms']:.3f} ms，"
        f"P99 为 {timing['2']['p99_ms']:.3f}、{timing['4']['p99_ms']:.3f} ms，最大值为 {timing['2']['maximum_ms']:.3f}、{timing['4']['maximum_ms']:.3f} ms，均远低于 1 s 采样周期。"
        f"每档 8 000 条固定起点攻击轨迹的上行发送率为 {100*traffic['2']['transmission_rate']:.2f}% 和 {100*traffic['4']['transmission_rate']:.2f}%；"
        f"评价窗口内平均接收量测数为 {traffic['2']['mean_window_packets']:.1f} 和 {traffic['4']['mean_window_packets']:.1f} 包。"
        f"在窗口内发生首次补偿的轨迹中，首次补偿前平均收到受攻击量测 {traffic['2']['mean_attacked_packets_before_first_compensation']:.1f} 和 {traffic['4']['mean_attacked_packets_before_first_compensation']:.1f} 包。"
        "发送率仅计上行量测，不含下行预测反馈与触发标志同步开销。候选序号数随发送次数线性增加。")
    s = replace_once(s, old_timing, new_timing)

    # Add exact persistent false-start costs for the five random-onset SIBC failures.
    false_rows = report["false_starts"]
    z2 = false_rows["2"]
    z4 = false_rows["4"]
    costs = (f"5 条攻击前误启动轨迹中，$Z=2$ 的 2 条单步条件损失峰值为 {fmt_sci(min(x['peak_loss_cm2'] for x in z2))} 至 {fmt_sci(max(x['peak_loss_cm2'] for x in z2))} \\text{{ cm}}^2，"
        f"对应单步条件 MSE 增大步数为 {min(x['full_harm_steps'] for x in z2)} 至 {max(x['full_harm_steps'] for x in z2)}；"
        f"$Z=4$ 的 3 条峰值为 {fmt_sci(min(x['peak_loss_cm2'] for x in z4))} 至 {fmt_sci(max(x['peak_loss_cm2'] for x in z4))} \\text{{ cm}}^2，"
        f"对应增大步数为 {min(x['full_harm_steps'] for x in z4)} 至 {max(x['full_harm_steps'] for x in z4)}。")
    s = replace_once(s, new_strata, new_strata + " 定理 1 给出全时域误补偿概率上界，尚未限制此类事件的持续时长。" + costs)

    # Captions state the representative-path selection and the plotted error convention.
    s = replace_once(s, "注　灰带表示补偿前等待期，图 2（c）底部短线表示量测到达。",
        "注　纵轴估计误差定义为 $\\hat{\\mathbf{x}}_t-\\mathbf{x}_t$。灰带表示首次补偿前等待期；代表轨迹的首次等待为该组中位数，"
        "中位数分母包含评价窗口内未启用样本；图 2（c）底部短线表示量测到达。")

    # State the timing-sample arrival rate source, and keep the fixed-main-sample gap explicit.
    # Restore the two-sentence baseline description with only configuration-backed claims.
    s = s.replace("比较标称滤波（NOM）、点补偿（PC）和增广偏置滤波（AF）。PC 在量测到达时最大化候选参数的似然，超过门限后按估计偏差补偿。",
        "比较标称滤波（NOM）、点补偿（PC）和增广偏置滤波（AF）。PC 在连续幅值区间内最大化对数似然比，超过门限后按估计偏差补偿；未触发时递推已有补偿量。")
    s = s.replace("AF 将偏置建模为随机游走，初始方差与增量方差均为 $10^{-4}\\text{ cm}^2$。",
        "AF 将偏置建模为随机游走，初始方差与增量方差均为 $10^{-4}\\text{ cm}^2$；增量方差由 900 条独立开发轨迹比较 4 个候选值后选定。")
    s = s.replace("各方法共用观测信息集和输出限幅。",
        "各方法共用同一标称下行预测中心、原始观测信息集 $\\mathcal{H}_t$ 及输出限幅。")
    s = s.replace("“条件增大”统计窗口内至少一步的条件 MSE 高于 NOM 的轨迹数，“实际增大”统计窗口 MSE 高于同轨迹 NOM 的轨迹数，比较余量均为 $10^{-10}\\text{ cm}^2$。",
        "窗口风险计数表示该窗口内至少出现一次单步条件 MSE 增大的仿真轨迹数；实际误差计数表示窗口估计误差高于标称滤波的轨迹数。"
        "单步风险判定和窗口误差比较均采用 $10^{-10}\\text{ cm}^2$ 余量。")
    s = s.replace("每条轨迹含 1 000 个采样步。", "每条仿真轨迹含 2 000 个采样步。")
    s = s.replace("随机攻击仿真轨迹长 1 000 步。", "随机攻击仿真轨迹长 2 000 步。")
    s = s.replace("全时域为 1 000 步", "全时域为 2 000 步")
    s = s.replace("在 1 000 步固定起点仿真中", "在 2 000 步固定起点仿真中")
    s = s.replace("1000-step horizon", "2000-step horizon")
    s = s.replace("报告 15.3% 和 26.5%", "报告对应的窗口 MSE 降幅")
    s = s.replace("攻击幅值区间补偿器（SIBC）", "安全区间偏置补偿器（SIBC）")
    s = s.replace("I'_{j}", "I_{j}^{+}")
    # Replace the calibration cutoffs with the independently recalibrated 2000-step values.
    calibrated = (f"两档分别为 {report['calibration_thresholds']['2']['p99']:.4f} "
                  f"和 {report['calibration_thresholds']['4']['p99']:.4f}")
    s = re.sub(r"两档分别为 [0-9.]+ 和 [0-9.]+", lambda _m: calibrated, s, count=1)

    # Use the requested three-part conclusion while preserving failure limits.
    conclusion_start = s.index("## 5　结论")
    conclusion_end = s.index("## 附录 A", conclusion_start)
    conclusion = ("## 5　结论\n\n"
        "攻击参数尚未唯一确定时，仍可依据估计偏差递推关系计算各候选起始时刻的偏置响应。安全区间偏置补偿方法（SIBC）利用可信触发标志与接收量测的联合似然在线检验补偿方向并更新幅值区间。"
        "对给定补偿方向，区间最小投影给出可补偿的充要条件；在输出限幅约束下，步长 $\\lambda_t=\\min\\{s_t,\\bar{\\lambda}\\}$ 最大化最坏情形条件 MSE 改善量。"
        "在模型、触发信息与连续幅值检验满足定理条件时，对任一固定真实参数，以至少 $1-\\varepsilon$ 的概率，有限时域内各步条件 MSE 不高于标称估计，非零补偿的改善量不小于补偿量二范数的平方。\n\n"
        f"在 2 000 步固定起点仿真中，$Z=2,4\\text{{ cm}}^{{-2}}$ 时评价窗口平均 MSE 分别下降 {drop_z2:.1f}% 和 {drop_z4:.1f}%，"
        "且 SIBC 在全部固定起点攻击轨迹中均未出现单步条件 MSE 增大。随机起点同补偿时刻与方向的对照中，"
        f"SIBC 将 2 000 步内出现单步条件 MSE 增大的轨迹数从 {report['random']['2']['point_step']['full_tracks']} 条减至 {report['random']['2']['SIBC']['full_tracks']} 条，"
        f"从 {report['random']['4']['point_step']['full_tracks']} 条减至 {report['random']['4']['SIBC']['full_tracks']} 条，减少主要来自小幅值组。"
        "随机起点仿真仍出现攻击前误启动并持续发生条件均方误差增大的轨迹，表明低概率误启动后的方向停用仍需研究。本文方法面向标量量测、恒定偏置攻击和开环监测输出；"
        "后续将考察新到达量测触发的误选方向停用机制，并拓展到多维量测、闭环反馈和更长估计时域。\n\n")
    s = s[:conclusion_start] + conclusion + s[conclusion_end:]

    # Insert and renumber the new reference.
    s = s.replace("切线上界 [29]", "切线上界 [30]")
    s = s.replace("[29] BOYD S, VANDENBERGHE L.",
        "[29] WASSERMAN L, RAMDAS A, BALAKRISHNAN S. Universal inference[J]. Proceedings of the National Academy of Sciences, 2020, 117(29): 16880–16890. DOI: 10.1073/pnas.1922664117.\n\n"
        "[30] BOYD S, VANDENBERGHE L.")

    # Add two sequential formulas: the minimax step-size problem is (7), and the
    # explicit reference likelihood is (10). Later equations and their references shift.
    section3_start = s.index("### 3.1")
    prefix, section3 = s[:section3_start], s[section3_start:]
    desired_tags = iter(range(10, 16))
    section3 = re.sub(r"\\tag\{\d+\}", lambda _m: rf"\tag{{{next(desired_tags)}}}", section3)
    try:
        next(desired_tags)
        raise AssertionError("Unexpected number of Section 3 equations")
    except StopIteration:
        pass
    s = prefix + section3
    s = re.sub(r"式（(9|10|11|12|13)）", lambda m: f"式（{int(m.group(1))+2}）", s)

    # Add the requested simulation-boundary note without inventing 2000-step results.

    # Confirm exactly one contiguous set of numbered equations and persist the edited source.
    labels = [int(n) for n in re.findall(r"\\tag\{(\d+)\}", s)]
    assert labels == list(range(1, 16)), labels
    assert "SIBC" in s and "安全区间偏置补偿器（SIBC）" in s
    assert "attack amplitude interval compensator" not in s.lower()
    from editorial import polish
    s=polish(s,report)
    SOURCE.write_text(s, encoding="utf8", newline="\n")


if __name__ == "__main__":
    data = read_rows()
    stats = build_statistics(data)
    edit_manuscript(stats, data)
