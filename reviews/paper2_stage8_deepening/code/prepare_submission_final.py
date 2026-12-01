"""Create manuscript_submission_final from v12 without touching the frozen v12."""
from pathlib import Path
import csv
import json
from decimal import Decimal
from statistics import fmean
import hashlib
import math
import re

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "manuscript_submission_v12.md"
OUT = ROOT / "manuscript_submission_final.md"
LARGE_SAMPLE = ROOT / "large_sample_6000"
LARGE_RESULTS = LARGE_SAMPLE / "results"


def replace_block(text: str, start: str, end: str, replacement: str) -> str:
    start_at = text.index(start)
    end_at = text.index(end, start_at)
    return text[:start_at] + replacement.rstrip() + "\n\n" + text[end_at:]


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one occurrence of {old!r}, got {text.count(old)}")
    return text.replace(old, new, 1)


def format_reference_block(text: str) -> str:
    start = text.index("## 参考文献")
    end = text.index("## Interval-Based Compensation", start)
    block = text[start:end]
    entries = []
    for line in block.splitlines():
        match = re.match(r"^\[(\d{1,2})\]\s+(.+)$", line.strip())
        if match is None:
            continue
        number, content = match.groups()
        content = re.sub(r"\s+(?=DOI:)", " ", content)
        entries.append(f"[{number}]\t{content}")
    if len(entries) != 27:
        raise ValueError(f"Expected 27 reference entries, found {len(entries)}")
    formatted = "## 参考文献\n\n" + "\n\n".join(entries) + "\n\n"
    return text[:start] + formatted + text[end:]


def apply_large_sample_results(text: str) -> str:
    """Replace every manuscript result with statistics from the registered CSVs."""
    registration_path = LARGE_SAMPLE / "registration.json"
    summary_path = LARGE_RESULTS / "batch_summary.json"
    audit_path = LARGE_RESULTS / "batch_audit.json"
    required = [registration_path, summary_path, audit_path,
                LARGE_RESULTS / "calibration_scores.csv",
                LARGE_RESULTS / "two_tank_runs.csv",
                LARGE_RESULTS / "weak_v2_runs.csv",
                LARGE_RESULTS / "two_tank_positive_large_mean_curve.csv"]
    missing = [path.name for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("The registered large-sample batch is incomplete: " + ", ".join(missing))

    registration_bytes = registration_path.read_bytes()
    registration = json.loads(registration_bytes)
    summary = json.loads(summary_path.read_text(encoding="utf8"))
    audit = json.loads(audit_path.read_text(encoding="utf8"))
    registration_hash = hashlib.sha256(registration_bytes).hexdigest()
    if summary["registration_sha256"] != registration_hash or audit["registration_sha256"] != registration_hash:
        raise ValueError("The summary, audit, and registered simulation inputs do not match.")

    def read_rows(filename: str) -> list[dict[str, str]]:
        with (LARGE_RESULTS / filename).open(encoding="utf8", newline="") as stream:
            return list(csv.DictReader(stream))

    calibration_rows = read_rows("calibration_scores.csv")
    tank_rows = read_rows("two_tank_runs.csv")
    v2_rows = read_rows("weak_v2_runs.csv")
    expected_groups = {
        "two_tank": {name: data["count"] for name, data in registration["two_tank"].items()},
        "weakly_unstable": {name: data["count"] for name, data in registration["weakly_unstable"].items()},
    }
    if len(calibration_rows) != 2000 or len(tank_rows) != 3000 or len(v2_rows) != 3000:
        raise ValueError("Expected exactly 2,000 calibration, 3,000 two-tank, and 3,000 V2 rows.")
    if len({row["index"] for row in calibration_rows}) != 2000:
        raise ValueError("The calibration CSV contains duplicate trajectory IDs.")
    if len({row["id"] for row in tank_rows}) != 3000 or len({row["id"] for row in v2_rows}) != 3000:
        raise ValueError("A Monte Carlo CSV contains duplicate trajectory IDs.")
    expected_batch_rows = {"calibration": 2000, "two_tank": 3000, "weakly_unstable": 3000}
    if audit.get("rows") != expected_batch_rows:
        raise ValueError(f"Batch audit row counts do not match the CSVs: {audit.get('rows')}")
    for rows, expected, label in ((tank_rows, expected_groups["two_tank"], "two-tank"),
                                  (v2_rows, expected_groups["weakly_unstable"], "V2")):
        actual = {name: sum(row["group"] == name for row in rows) for name in expected}
        if actual != expected:
            raise ValueError(f"Unexpected {label} group counts: {actual}")

    sorted_calibration = sorted(Decimal(row["max_score"]) for row in calibration_rows)
    for label, quantile in (("PC-95", 0.95), ("PC-99.5", 0.995)):
        rank = math.ceil(quantile * len(sorted_calibration))
        if Decimal(summary["thresholds"][label]["threshold"]) != sorted_calibration[rank - 1]:
            raise ValueError(f"The {label} threshold does not match the registered calibration scores.")

    for case_name, rows, groups in (
        ("case1", tank_rows, expected_groups["two_tank"]),
        ("case2", v2_rows, expected_groups["weakly_unstable"]),
    ):
        for group in groups:
            selected = [row for row in rows if row["group"] == group]
            paired_mean = fmean(float(row["FI_actual_gain"]) - float(row["HS_actual_gain"])
                                for row in selected)
            registered_mean = summary[case_name][group]["FI_minus_HS_paired_gain"]["mean"]
            if abs(paired_mean - registered_mean) > 1e-10:
                raise ValueError(f"The {case_name}/{group} paired mean does not match its CSV rows.")

    def select(rows: list[dict[str, str]], group: str | None = None) -> list[dict[str, str]]:
        return [row for row in rows if group is None or row["group"] == group]

    def mean(rows: list[dict[str, str]], field: str) -> float:
        return fmean(float(row[field]) for row in rows) if rows else 0.0

    def total(rows: list[dict[str, str]], field: str) -> int:
        return sum(int(row[field]) for row in rows)

    def episodes(rows: list[dict[str, str]], field: str) -> int:
        def is_positive(value: str) -> bool:
            if value.lower() in ("true", "false"):
                return value.lower() == "true"
            return float(value) > 0

        return sum(is_positive(row[field]) for row in rows)

    def interval_text(case: str, group: str) -> str:
        interval = summary[case][group]["FI_minus_HS_paired_gain"]["95_t_interval"]
        return f"[{interval[0]:.3f}, {interval[1]:.3f}]"

    def cell(value: float) -> str:
        return f"{value:.3f}"

    def paired_cell(case: str, group: str) -> str:
        mean_difference = summary[case][group]["FI_minus_HS_paired_gain"]["mean"]
        return f"{cell(mean_difference)} {interval_text(case, group)}"

    def coverage_stats(rows: list[dict[str, str]]) -> tuple[int, int, int, int, int, int]:
        covered = [row for row in rows if int(row["coverage_misses"]) == 0]
        all_negative = total(rows, "FI_single_step_negative_count")
        covered_negative = total(covered, "FI_single_step_negative_count")
        all_cumulative = episodes(rows, "FI_conditional_negative")
        covered_cumulative = episodes(covered, "FI_conditional_negative")
        return len(covered), len(rows), all_negative, covered_negative, all_cumulative, covered_cumulative

    def attack_rows(rows: list[dict[str, str]], groups: tuple[str, ...]) -> list[dict[str, str]]:
        return [row for row in rows if row["group"] in groups]

    tank_health = select(tank_rows, "health")
    tank_attacks = attack_rows(tank_rows, ("strong_positive", "strong_negative",
                                           "transition_positive", "transition_negative"))
    v2_health = select(v2_rows, "health")
    v2_attacks = attack_rows(v2_rows, ("strong_early", "strong_late"))
    tank_covered = coverage_stats(tank_rows)
    v2_covered = coverage_stats(v2_rows)
    tank_fi_cumulative = episodes(tank_attacks, "FI_conditional_negative")
    v2_fi_cumulative = episodes(v2_attacks, "FI_conditional_negative")
    all_attack_fi_cumulative = tank_fi_cumulative + v2_fi_cumulative

    thresholds = summary["thresholds"]
    thresholds_text = (f"{float(thresholds['PC-95']['threshold']):.3f} 和 "
                       f"{float(thresholds['PC-99.5']['threshold']):.3f}")
    tank_spec = registration["two_tank"]
    v2_spec = registration["weakly_unstable"]
    strong = abs(float(tank_spec["strong_positive"]["amplitude"]))
    medium = abs(float(tank_spec["transition_positive"]["amplitude"]))
    weak = abs(float(tank_spec["weak_positive"]["amplitude"]))
    case2_large = abs(float(v2_spec["strong_early"]["amplitude"]))
    case2_weak = abs(float(v2_spec["weak_early"]["amplitude"]))

    table1_methods = ["PC-0", "PC-95", "PC-99.5", "HS", "FI"]
    table1_lines = [
        "| 方法 | 离线正常标定 | 正常误补偿（600次） | 累计条件MSE恶化（2,000次攻击） | 大偏置平均有效步数（正/负） | 累计实际改善 $J$（正/负）/ cm$^2$ |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for method in table1_methods:
        calibration = "是（2,000次）" if method in ("PC-95", "PC-99.5") else "否"
        if method in ("HS", "FI"):
            false_compensation = episodes(tank_health, f"{method}_nonzero_steps")
            effective = f"{mean(select(tank_rows, 'strong_positive'), f'{method}_useful_steps'):.2f} / " \
                        f"{mean(select(tank_rows, 'strong_negative'), f'{method}_useful_steps'):.2f}"
        else:
            false_compensation = episodes(tank_health, f"{method}_any_action")
            effective = "不适用"
        degradation = episodes(tank_attacks, f"{method}_conditional_negative")
        positive_gain = mean(select(tank_rows, "strong_positive"), f"{method}_actual_gain")
        negative_gain = mean(select(tank_rows, "strong_negative"), f"{method}_actual_gain")
        row_label = f"**FI（本文方法）**" if method == "FI" else method
        row = (f"| {row_label} | {calibration} | {false_compensation}/600 | "
               f"{degradation}/2,000 | {effective} | {cell(positive_gain)} / {cell(negative_gain)} |")
        table1_lines.append(row)

    table2_lines = [
        "| 工况 | 仿真次数 | 有效补偿次数（HS/FI） | 平均有效步数（HS/FI） | FI−HS配对实际改善差 [95%区间] | 末期有效占比（FI） |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    table2_groups = [
        ("strong_early", "早期大偏置（$k=50$）"),
        ("strong_late", "晚期大偏置（$k=96$）"),
        ("weak_early", "微弱偏置（$k=50$）"),
        ("weak_late", "微弱偏置（$k=96$）"),
        ("health", "正常工况"),
    ]
    for group, label in table2_groups:
        rows = select(v2_rows, group)
        count = len(rows)
        hs_steps = [int(row["HS_useful_steps"]) for row in rows]
        fi_steps = [int(row["FI_useful_steps"]) for row in rows]
        hs_effective = sum(value > 0 for value in hs_steps)
        fi_effective = sum(value > 0 for value in fi_steps)
        hs_mean = fmean(hs_steps) if hs_steps else 0.0
        fi_mean = fmean(fi_steps) if fi_steps else 0.0
        fi_end = sum(row["FI_end_useful"].lower() == "true" for row in rows)
        paired = paired_cell("case2", group)
        table2_lines.append(
            f"| {label} | {count} | {hs_effective}/{fi_effective} | "
            f"{hs_mean:.2f} / **{fi_mean:.2f}** | {paired} | **{fi_end}/{count}** |"
        )

    tank_attack_groups = "正向大偏置、负向大偏置、正向中偏置和负向中偏置"
    tank_normal_false = {method: episodes(tank_health, f"{method}_nonzero_steps" if method in ("HS", "FI")
                                                       else f"{method}_any_action")
                         for method in table1_methods}
    table1_cumulative = {
        method: episodes(tank_attacks, f"{method}_conditional_negative")
        for method in table1_methods
    }
    v2_cumulative = {method: episodes(v2_attacks, f"{method}_conditional_negative")
                     for method in ("HS", "FI")}
    case1_s = mean(tank_rows, "end_to_end_cpu_seconds")
    case1_update_ms = mean(tank_rows, "mean_update_seconds") * 1000
    case2_s = mean(v2_rows, "end_to_end_cpu_seconds")
    case2_update_ms = mean(v2_rows, "mean_update_seconds") * 1000
    total_nominal_false = (episodes(tank_health, "FI_nonzero_steps") +
                           episodes(v2_health, "FI_nonzero_steps"))
    all_rows = tank_rows + v2_rows
    all_covered = sum(int(row["coverage_misses"]) == 0 for row in all_rows)

    def degradation_sentence(label: str, count: int, denominator: int) -> str:
        if count == 0:
            return f"{label}未出现累计条件MSE恶化（0/{denominator}）"
        return f"{label}累计条件MSE恶化为{count}/{denominator}条轨迹"

    tank_coverage_text = (f"{tank_covered[0]:,}/{tank_covered[1]:,}条双容轨迹满足同时覆盖；"
                          f"全体样本与同时覆盖子集的FI单步条件MSE恶化时刻数分别为"
                          f"{tank_covered[2]}和{tank_covered[3]}，累计恶化轨迹数分别为"
                          f"{tank_covered[4]}和{tank_covered[5]}。")
    v2_coverage_text = (f"{v2_covered[0]:,}/{v2_covered[1]:,}条二维系统轨迹满足同时覆盖；"
                        f"全体样本与同时覆盖子集的FI单步条件MSE恶化时刻数分别为"
                        f"{v2_covered[2]}和{v2_covered[3]}，累计恶化轨迹数分别为"
                        f"{v2_covered[4]}和{v2_covered[5]}。")

    section_41 = f"""### 4.1　算例1　双容液位过程

双容液位偏差模型的状态矩阵和输入矩阵为
$$
\\begin{{aligned}}
\\boldsymbol A&=\\begin{{bmatrix}}0.94&0.08\\\\0.03&0.91\\end{{bmatrix}},\\\\
\\boldsymbol B&=\\begin{{bmatrix}}0.06&0.01\\\\0.02&0.05\\end{{bmatrix}}.
\\end{{aligned}}
$$
其余参数为 $\\boldsymbol C=[1,0]$、$\\boldsymbol Q=0.0025\\boldsymbol I$、$R=0.02$、$Z=2$、$\\boldsymbol P_0=0.25\\boldsymbol I$、$\\boldsymbol W=\\boldsymbol I$。两组控制输入 $(0.15,0.05)^{{\\mathsf T}}$ 与 $(0.08,0.05)^{{\\mathsf T}}$ 每60步切换，状态为上下水箱液位相对工作点的偏差，单位为cm。

共进行3,000次独立蒙特卡洛仿真，每次608步。其中正常工况600次；正向和负向大偏置（幅值$\\pm{strong:.3f}$ cm）各500次；正向和负向中偏置（幅值$\\pm{medium:.3f}$ cm）各500次；正向和负向微弱偏置（幅值$\\pm{weak:.3f}$ cm）各200次。攻击从第50时刻开始，评估窗口为第50至561步；相容参数集在第127、255、383和511时刻更新，显著性水平为$\\varepsilon=0.001$。双侧偏置先验为$[-0.35,0.35]$ cm，参考幅值为$\\{{\\pm0.2b_{{\\max}},\\pm0.4b_{{\\max}},\\pm b_{{\\max}}\\}}$。补偿幅值上限为$a_{{\\max}}=1$ cm，有效补偿阈值为$\\eta=6.25\\times10^{{-4}}$ cm$^2$，已知参考微扰满足$|r_t|<0.012$ cm。

对比方法为名义估计器NOM、点补偿PC-0、PC-95和PC-99.5、半空间法HS及区间法FI。点补偿按最大似然参数估计生成，并由方向保形的$\\ell_1$限幅算子$\\mathrm{{sat}}_{{a_{{\\max}}}}(\\cdot)$约束幅值。PC-95和PC-99.5阈值由独立的2,000次正常工况离线仿真标定，分别为{thresholds_text}；FI不需要离线正常样本阈值标定。有效补偿步数是评估窗口内条件MSE改善下界不低于$\\eta$的时刻数。表1中的累计条件MSE恶化表示轨迹累计条件改善量为负；累计实际改善量$J$由真实状态误差计算。

图2展示一条固定种子的正向大偏置代表轨迹。图2(a)给出输出残余偏差，图2(b)给出对应的条件MSE改善下界，竖虚线标示真实发送时刻。第511时刻更新方向约束后，第515时刻首次新发包，HS下界归零，FI仍高于有效阈值并连续有效44步。负向代表轨迹在第386时刻新发包后，FI连续有效15步，HS下界归零。

![](submission_evidence/final_figures/two_tank_dynamics.png){{width="6.3in"}}

**图2　代表轨迹的残余偏差与条件MSE改善下界**\\
**Fig. 2　Residual bias and conditional MSE-improvement bounds for a representative trajectory**

图3对500条正向大偏置轨迹逐时刻求平均。每条轨迹先累计非负条件MSE改善下界，再对累计曲线求样本均值。多轮更新后FI与HS的均值差持续扩大，说明代表轨迹中的续航优势在该固定随机种子批次中呈现为总体趋势。

![](submission_evidence/final_figures/mean_cumulative_gain.png){{width="6.3in"}}

**图3　500次正向大偏置仿真的平均累计条件MSE改善下界**\\
**Fig. 3　Mean cumulative conditional MSE-improvement lower bounds over 500 positive large-bias runs**

**表1　双容液位过程各补偿方法的蒙特卡洛综合性能对比**\\
**Table 1　Monte Carlo performance comparison of compensation methods in the two-tank process**

{chr(10).join(table1_lines)}

注：正常误补偿统计评估窗口内至少出现一次非零补偿的轨迹数；攻击条件恶化统计{tank_attack_groups}共2,000条轨迹。FI相对HS的配对实际累计改善差及其双侧配对 $t$ 置信区间，正、负大偏置分别为{paired_cell('case1', 'strong_positive')} cm$^2$和{paired_cell('case1', 'strong_negative')} cm$^2$。

FI在正常组的误补偿为{tank_normal_false['FI']}/600；在2,000条大、中偏置轨迹中，{degradation_sentence('FI', table1_cumulative['FI'], 2000)}。点补偿的实际累计改善均值可与表中数据直接比较，但其条件安全性取决于阈值判决；FI则以同时覆盖条件下的方向约束构造补偿。{tank_coverage_text}双容系统中，每条608步轨迹的仿真与配对评估完整流程平均CPU耗时为{case1_s:.2f} s，每次集合更新平均耗时为{case1_update_ms:.2f} ms。

### 4.2　算例2　弱不稳定二维系统"""

    section_42 = f"""### 4.2　算例2　弱不稳定二维系统

算例1已展示点补偿的平均实际误差改善与条件安全之间的权衡。算例2进一步考察弱不稳定系统中，在免离线阈值标定的安全框架下，幅值区间法FI相对半空间法HS能否延长有效补偿。

系统为无量纲自治模型，状态矩阵为
$$
\\boldsymbol A=\\begin{{bmatrix}}1.02&0.10\\\\0&0.97\\end{{bmatrix}},
$$
谱半径为$\\rho(\\boldsymbol A)=1.02$。其余参数为$\\boldsymbol C=[1,0]$、$\\boldsymbol Q=0.05\\boldsymbol I$、$R=0.20$、$Z=2$、$\\boldsymbol P_0=0.8\\boldsymbol I$。采用单侧偏置先验$[0,0.25]$和参考幅值网格$\\{{0.05,0.10,0.25\\}}$。共进行3,000次独立仿真，每次608步：早期大偏置（$k=50$、幅值{case2_large:.2f}）1,000次，晚期大偏置（$k=96$、幅值{case2_large:.2f}）1,000次；微弱偏置（幅值{case2_weak:.2f}）在$k=50$和$k=96$各200次；正常工况600次。攻击组评估窗口为$[k,k+511]$，正常组为$[50,561]$；集合更新时刻、$\\varepsilon$、$a_{{\\max}}$和$\\eta$沿用算例1，参考偏移满足$r_0=0$、$|r_t|<0.012$。

表2列出逐工况样本数、达到有效阈值的轨迹数、有效步数均值、FI相对HS的配对实际改善差及评估窗口末期仍有效的轨迹数。末期有效占比的分母为该行仿真次数。

**表2　弱不稳定二维系统下FI与HS的蒙特卡洛配对比较**\\
**Table 2　Paired Monte Carlo comparison of FI and HS in the weakly unstable system**

{chr(10).join(table2_lines)}

注：状态与累计误差均为无量纲量；配对改善差及其95%置信区间按同组独立轨迹作双侧配对 $t$ 检验计算。两类大偏置合计2,000次。HS与FI的累计条件MSE恶化分别为{v2_cumulative['HS']}/2,000和{v2_cumulative['FI']}/2,000。另有400次微弱偏置与600次正常工况仿真。

单侧先验下，若同向发送满足$h_i>0$，HS独立取幅值区间内的最坏值时下端为零，不能抵消静默期方向范数增大造成的改善下界衰减。FI保留经式（9）收紧的幅值区间；当$L_{{k,\\tau}}>0$时，同向发送可贡献至少$L_{{k,\\tau}}h_i$的投影增量。表2显示该机制在早期与晚期起点下均延长了有效时域。{v2_coverage_text}弱不稳定系统中，每条608步轨迹的仿真与配对评估完整流程平均CPU耗时为{case2_s:.2f} s，每次集合更新平均耗时为{case2_update_ms:.2f} ms。"""

    ending = f"""## 5　结束语

本文针对单传感器随机事件触发远程状态估计中触发发送后的恒定偏置攻击，提出一种非侵入式输出端固定幅值区间补偿方法。通过发送量测与静默事件的混合条件分布，建立名义估计偏差与偏置幅值的线性解耦关系；再借助因果参考预测似然比构造预设更新时刻上的同时覆盖参数集，并由对数似然的分段严格凹性提取线性方向偏差约束。将该约束反演为逐起点幅值区间后，可在半空间传播失去正下界时继续保留恒定偏置模型中的跨发送幅值相关性，并据此构造输出受限的单步条件MSE安全补偿律。

在双容液位过程和弱不稳定二维系统的各3,000次独立仿真中，FI的平均有效补偿步数分别增至HS的{mean(select(tank_rows, 'strong_positive'), 'FI_useful_steps') / max(mean(select(tank_rows, 'strong_positive'), 'HS_useful_steps'), 1e-15):.2f}倍、{mean(select(tank_rows, 'strong_negative'), 'FI_useful_steps') / max(mean(select(tank_rows, 'strong_negative'), 'HS_useful_steps'), 1e-15):.2f}倍，以及{mean(select(v2_rows, 'strong_early'), 'FI_useful_steps') / max(mean(select(v2_rows, 'strong_early'), 'HS_useful_steps'), 1e-15):.2f}倍、{mean(select(v2_rows, 'strong_late'), 'FI_useful_steps') / max(mean(select(v2_rows, 'strong_late'), 'HS_useful_steps'), 1e-15):.2f}倍。{degradation_sentence('合并的4,000次大、中偏置攻击仿真', all_attack_fi_cumulative, 4000)}；6,000条轨迹中相容参数集同时覆盖率为{all_covered:,}/6,000。两算例全部1,200次正常工况仿真中，FI在评估窗口内误补偿{total_nominal_false}/1,200。每条608步轨迹的仿真与方法评估平均CPU耗时，双容和弱不稳定系统分别为{case1_s:.2f} s和{case2_s:.2f} s。后续工作将研究时变与缓变偏置下的同时覆盖及补偿机制，并分析触发检验前攻击和闭环反馈耦合对补偿性能的影响。"""

    text = replace_block(text, "### 4.1　", "### 4.2　", section_41)
    text = replace_block(text, "### 4.2　", "## 5　", section_42)
    text = replace_block(text, "## 5　", "## 参考文献", ending)

    abstract = (
        f"针对单传感器随机事件触发远程状态估计中，上行量测触发发送后遭受未知起点和幅值恒定偏置攻击的问题，提出一种非侵入式输出端固定幅值区间补偿方法。基于发送量测与静默事件的混合条件分布，建立估计偏差与偏置幅值的线性解耦模型；利用因果参考预测似然比构造在预设更新时刻同时覆盖真参数的相容参数集，并依据对数似然分段严格凹性提取线性方向偏差约束。进一步将约束反演为逐起点偏置幅值区间，给出半空间下界失效后固定区间传播仍保持正偏差投影下界的充分条件，并构造输出限幅的单步补偿律。在双容液位过程和弱不稳定二维系统各3,000次仿真中，双容正、负向大偏置及二维系统早、晚期大偏置下的有效补偿步数分别增至HS的{mean(select(tank_rows, 'strong_positive'), 'FI_useful_steps') / max(mean(select(tank_rows, 'strong_positive'), 'HS_useful_steps'), 1e-15):.2f}、{mean(select(tank_rows, 'strong_negative'), 'FI_useful_steps') / max(mean(select(tank_rows, 'strong_negative'), 'HS_useful_steps'), 1e-15):.2f}、{mean(select(v2_rows, 'strong_early'), 'FI_useful_steps') / max(mean(select(v2_rows, 'strong_early'), 'HS_useful_steps'), 1e-15):.2f}和{mean(select(v2_rows, 'strong_late'), 'FI_useful_steps') / max(mean(select(v2_rows, 'strong_late'), 'HS_useful_steps'), 1e-15):.2f}倍。合计4,000次大、中偏置攻击中，FI累计条件MSE恶化{all_attack_fi_cumulative}次；理论保证限于相容参数集同时覆盖真参数的条件。"
    )
    text, abstract_replacements = re.subn(
        r"(?m)^\*\*摘要：\*\*.*$",
        "**摘要：**　" + abstract,
        text,
        count=1,
    )
    if abstract_replacements != 1:
        raise ValueError("Could not update the Chinese abstract uniquely.")

    english_degradation = (
        "No cumulative conditional-MSE degradation occurred in FI across 4,000 large- and medium-bias attacks."
        if all_attack_fi_cumulative == 0 else
        f"FI had {all_attack_fi_cumulative} cumulative conditional-MSE degradation episodes across 4,000 large- and medium-bias attacks."
    )
    english_abstract = (
        "An output-end fixed bias-magnitude-interval compensation method is proposed for single-sensor "
        "stochastic event-triggered remote estimation under transmitted constant-bias attacks with unknown "
        "onset and magnitude. Event-conditioned likelihoods yield a linear bias-response model and a parameter set "
        "simultaneously covering the true parameter at prescribed update times within a pre-specified finite "
        "evaluation horizon. Strict concavity on amplitude "
        "subintervals supplies directional bias constraints, inverted into onset-specific intervals that retain one "
        "bias across transmissions. A sufficient condition preserves positive projection bounds after half-space "
        "propagation loses positivity. An output-limited law guarantees non-increasing conditional MSE on the "
        "coverage event. Simulations use 3,000 trajectories per system and 2,000 attack-free calibration runs for "
        "point-compensation baselines. FI needs no offline threshold calibration. Relative to HS, its mean "
        "effective duration is "
        f"{mean(select(tank_rows, 'strong_positive'), 'FI_useful_steps') / max(mean(select(tank_rows, 'strong_positive'), 'HS_useful_steps'), 1e-15):.2f}, "
        f"{mean(select(tank_rows, 'strong_negative'), 'FI_useful_steps') / max(mean(select(tank_rows, 'strong_negative'), 'HS_useful_steps'), 1e-15):.2f}, "
        f"{mean(select(v2_rows, 'strong_early'), 'FI_useful_steps') / max(mean(select(v2_rows, 'strong_early'), 'HS_useful_steps'), 1e-15):.2f}, and "
        f"{mean(select(v2_rows, 'strong_late'), 'FI_useful_steps') / max(mean(select(v2_rows, 'strong_late'), 'HS_useful_steps'), 1e-15):.2f} times as long under positive and negative large biases in the two-tank case and early- and late-onset large biases in the weakly unstable case, respectively. "
        f"{english_degradation} A complete 608-step two-tank simulation and paired evaluation requires an average CPU time of {case1_s:.2f} s."
    )
    abstract_match = re.search(r"(?s)(\*\*Abstract:\*\*\s*).*?(?=\n\n\*\*Key words:\*\*)", text)
    if abstract_match is None:
        raise ValueError("The English abstract block could not be located.")
    text = text[:abstract_match.start()] + abstract_match.group(1) + english_abstract + text[abstract_match.end():]
    text = text.replace("constant bias; magnitude interval;", "bias attack; fixed magnitude interval;")
    return text


def refine_manuscript(text: str) -> str:
    text = replace_once(
        text,
        "### 2.1　事件条件分布与线性偏置响应\n\n",
        "### 2.1　事件条件分布与线性偏置响应\n\n"
        "安全补偿首先需要描述恒定偏置如何经过事件触发滤波器进入状态估计。\n\n",
    )
    text = text.replace(
        r"**引理1**　在给定历史观测信息 $\mathcal H_{t-1}$ 和当前时刻已知参考偏移 $r_t$ 的条件下，固定真参数 $\theta=(k,b)$。令 $\xi_t^\theta=\boldsymbol{C}(\boldsymbol{\mu}_t^{\theta,-}-\boldsymbol{m}_t^-)$、$\beta_{k,t}=b\mathbf{1}_{\{t\geqslant k\}}$，并记",
        r"**引理1**　在给定历史观测信息 $\mathcal H_{t-1}$ 和当前时刻已知参考偏移 $r_t$ 的条件下，固定真参数 $\theta=(k,b)$。其中 $\boldsymbol{\mu}_t^{\theta,-}$ 为先验条件状态均值。令 $\xi_t^\theta=\boldsymbol{C}(\boldsymbol{\mu}_t^{\theta,-}-\boldsymbol{m}_t^-)$、$\beta_{k,t}=b\mathbf{1}_{\{t\geqslant k\}}$，并记",
    )
    section_21 = r"""### 2.1　事件条件分布与线性偏置响应

安全补偿首先需要描述恒定偏置如何经过事件触发滤波器进入状态估计。

在给定历史观测信息 $\mathcal H_{t-1}$ 与已知偏移 $r_t$ 时，固定攻击参数 $\theta=(k,b)$。记
$$
\begin{aligned}
\xi_t^\theta&=\boldsymbol C(\boldsymbol\mu_t^{\theta,-}-\boldsymbol m_t^-),\qquad
\beta_{k,t}=b\mathbf 1_{\{t\geqslant k\}},\\
S_t&=\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R,\qquad
\nu_t=z_t-\boldsymbol C\boldsymbol m_t^-.
\end{aligned}
$$
其中 $\nu_t$ 仅在发送时定义，$\phi_{S_t}$ 表示方差为 $S_t$ 的零均值高斯密度。记 $\boldsymbol F_t$ 为闭环状态转移矩阵，$\boldsymbol H_{k,t}$ 为起点 $k$ 对应的单位偏置响应，并令 $\boldsymbol H_{k,-1}=\boldsymbol 0$。

**引理1（事件条件分布与偏置响应解耦）**　在假设1–2下，发送和静默记录的混合条件分布满足
$$
\begin{aligned}
p_{\theta,t}(1,\nu_t)
 &=\phi_{S_t}(\nu_t-\beta_{k,t}-\xi_t^\theta)\\
 &\quad{}\times g(\nu_t-\beta_{k,t}-r_t),\\
p_{\theta,t}(0)
 &=(1+ZS_t)^{-1/2}
 \\
 &\quad{}\times\exp\!\left[-\frac{(\xi_t^\theta-r_t)^2}{2(S_t+Z^{-1})}\right].
\end{aligned}\tag{4}
$$

估计偏差及单位响应的递推关系为
$$
\begin{aligned}
\boldsymbol F_t&=(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)\boldsymbol A,\\
\boldsymbol\delta_t^+&=\boldsymbol F_t\boldsymbol\delta_{t-1}^+
 +\gamma_t\boldsymbol K_{1,t}b\mathbf 1_{\{t\geqslant k\}},
\end{aligned}\tag{5}
$$

$$
\begin{aligned}
\boldsymbol H_{k,t}&=\boldsymbol F_t\boldsymbol H_{k,t-1}
 +\gamma_t\boldsymbol K_{1,t}\mathbf 1_{\{t\geqslant k\}},\\
\boldsymbol\delta_t^+&=b\boldsymbol H_{k,t}.
\end{aligned}\tag{6}
$$

因此，估计偏差等于偏置幅值与单位响应的乘积。

**证明**　发送分支给定量测后，触发因子只依赖已知量测和中心，在贝叶斯后验中消去，故仍为方差 $R$ 的高斯量测更新。静默分支令 $e_t=y_t-\boldsymbol C\boldsymbol m_t^-\sim\mathcal N(\xi_t^\theta,S_t)$。配方得
$$
\begin{aligned}
\frac{(e_t-\xi_t^\theta)^2}{S_t}+Z(e_t-r_t)^2
&=\frac{(e_t-\bar e_t)^2}{V_t}\\
&\quad{}+\frac{(\xi_t^\theta-r_t)^2}{S_t+Z^{-1}},\\
V_t&=(S_t^{-1}+Z)^{-1},\\
\bar e_t&=V_t(\xi_t^\theta/S_t+Zr_t).
\end{aligned}
$$

对第一项积分得到静默概率中的归一化常数 $(1+ZS_t)^{-1/2}$，从而得到式（4）。该静默更新等价于在 $c_t$ 处以方差 $R+Z^{-1}$ 进行虚拟量测更新[1]。

发送与静默更新使用相同的控制输入，作差后控制项抵消，代入更新式即得式（5）–（6）。证毕。"""
    text = replace_block(text, "### 2.1　", "### 2.2　", section_21)
    text = replace_once(
        text,
        "### 2.2　联合似然相容参数集与分段严格凹性\n\n",
        "### 2.2　联合似然相容参数集与分段严格凹性\n\n"
        "已知参数下的偏置响应由引理1给出；本节据观测记录筛选未知攻击参数。\n\n",
    )

    section_22 = r"""### 2.2　联合似然相容参数集与分段严格凹性

引理1给出已知参数下的偏置响应。本节进一步检验观测历史与哪些候选攻击参数相容，并据此提取方向约束。

令 $O_t$ 表示第 $t$ 时刻的观测记录，即静默分支的事件位，或发送分支的事件位与接收量测。给定参数 $\theta=(k,b)$，由式（4）得到条件密度 $p_{\theta,t}(O_t\mid\mathcal H_{t-1},r_t)$，并设 $\Theta=\{0,1,\ldots\}\times[l,u]$。历史观测序列的联合密度为
$$
p_\theta^{(t)}(O_{0:t})=\prod_{s=0}^t p_{\theta,s}(O_s\mid\mathcal H_{s-1},r_s).
$$
取任意因果参考预测密度 $q_t(O_t\mid\mathcal H_{t-1},r_t)$，要求其对每个历史满足条件归一化，即静默概率与发送条件密度积分之和为1。记 $q^{(t)}=\prod_{s=0}^t q_s$，并定义相容参数集
$$
\mathcal C_t(\varepsilon)=\left\{\theta\in\Theta:
p_\theta^{(t)}\geqslant\varepsilon q^{(t)}\right\}.\tag{7}
$$
在无攻击标称模型联合密度 $p_0^{(t)}>0$ 时，定义对数似然比 $\ell_t(\theta)=\ln(p_\theta^{(t)}/p_0^{(t)})$，则式（7）等价于
$$
\mathcal C_t(\varepsilon)=\left\{\theta:\ell_t(\theta)\geqslant
\ln\frac{q^{(t)}}{p_0^{(t)}}+\ln\varepsilon\right\}.
$$

**引理2（相容参数集的同时覆盖性）**　在假设1–2下，设 $q_t$ 为逐时刻条件归一化的因果参考预测密度，$\mathcal C_t(\varepsilon)$ 由式（7）定义。对固定真参数 $\theta$ 及任意有限预设更新时刻集合 $\mathcal T_q$，有
$$
\Pr_\theta\{\exists t\in\mathcal T_q:\theta\notin\mathcal C_t(\varepsilon)\}\leqslant\varepsilon.\tag{8}
$$
**证明**　令 $A_t$ 表示真参数首次于预设更新时刻 $t$ 被排除的事件。这些事件两两互斥，且在 $A_t$ 上有 $p_\theta^{(t)}<\varepsilon q^{(t)}$，故
$$
\begin{aligned}
\Pr_\theta\left(\bigcup_{t\in\mathcal T_q}A_t\right)
&=\sum_{t\in\mathcal T_q}\Pr_\theta(A_t)\\
&\leqslant\varepsilon\sum_{t\in\mathcal T_q}\mathbb Q(A_t)
\leqslant\varepsilon.
\end{aligned}
$$
其中 $\mathbb Q$ 由因果参考预测密度 $q_t$ 生成。证毕。

引理2控制预设更新时刻集合上的联合遗漏概率，因果参考预测分布 $q_t$ 则为似然比较提供逐时刻归一化基准。

**性质1（对数似然的分段严格凹性）**　固定候选起点 $k$ 后，累计对数似然在触发似然奇异点切分所得的每个开子区间上严格凹。若起点之后没有发送，则似然与偏置幅值 $b$ 无关，且单位响应为零。

**证明**　固定起点后，候选滤波均值与量测偏移关于 $b$ 呈仿射关系，故发送、静默分支的高斯对数似然项均为凹二次函数。每个受攻击发送时刻还包含触发项
$$
\ln\left[1-\exp\left(-\frac Z2(\nu_s-r_s-b)^2\right)\right],
$$
其在 $b=\nu_s-r_s$ 处趋于 $-\infty$。令 $\chi_s=Z(\nu_s-r_s-b)^2/2>0$，则 $\chi_s''=Z$、$(\chi_s')^2=2Z\chi_s$，触发项关于 $b$ 的二阶导数为
$$
Z\,\frac{e^{\chi_s}(1-2\chi_s)-1}{(e^{\chi_s}-1)^2}.
$$
令 $\psi(\chi)=e^\chi(1-2\chi)-1$，有 $\psi(0)=0$ 及 $\psi'(\chi)=-e^\chi(1+2\chi)<0$（$\chi>0$），故 $\psi(\chi_s)<0$，触发项严格凹。若起点后没有发送，则既无触发项，单位响应也恒为零。证毕。

因此，一维幅值搜索只需在各开子区间比较端点的单侧极限和可能存在的唯一内点驻点。

相容集边界含触发概率产生的非凸对数项，不能直接代入状态递推。为得到可传播的线性条件，在更新时刻 $\tau\in\mathcal T_q$，先由最大似然参数估计 $(\hat k,\hat b)$ 计算 $\hat{\boldsymbol\delta}_\tau=\hat b\boldsymbol H_{\hat k,\tau}$，再按 $\|\hat{\boldsymbol\delta}_\tau\|_\infty$ 归一化得到候选方向 $\boldsymbol d_\tau$。若该偏差向量为零，则跳过本次方向提取。对非零方向依次检验
$$
\zeta_\tau\in\{0.025,\,0.05,\,0.10\}\|\boldsymbol d_\tau\|_1,
$$
并保留通过检验的最大阈值。

给定候选阈值，记起点 $k$ 的方向响应投影为 $s_{k,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol H_{k,\tau}$，并定义低投影危险参数集
$$
\mathcal B_\tau(\boldsymbol d_\tau,\zeta_\tau)=
\left\{\theta=(k,b)\in\Theta: b s_{k,\tau}<\zeta_\tau\right\}.
$$

该集合也包含无攻击参数及未来起点 $k>\tau$，因为这些参数在时刻 $\tau$ 的响应为零。对每个起点，性质1将幅值先验分成若干开子区间。若低投影集合内每个区间的对数似然上确界均低于下列相容集阈值，则这些参数不属于相容集：
$$
\ln\frac{q^{(\tau)}}{p_0^{(\tau)}}+\ln\varepsilon.
$$

当相容集非空且检验通过时，得到

$$
\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\delta_\tau^+\geqslant\zeta_\tau.
$$
三个阈值只是对同一相容集作确定性投影，在引理2的同时覆盖条件下成立，不增加遗漏概率预算。若检验未能排除全部低投影参数，则当前时刻不更新方向约束，继续沿用已有约束传播。

**注1（参考预测密度的递推构造）**　类似于多模型滤波的混合预测思想，将若干固定偏置参考模型按递减权重因果混合，可用逐步递推保证每步条件归一化。本文采用起点为 $k=0$ 的固定幅值条件模型作为基础参考模型，并按下式因果加权。令 $\omega_t=1/[(t+1)(t+2)]$、$\alpha_t=1/(t+2)$，对 $N_b$ 个参考幅值 $\{b_j\}_{j=1}^{N_b}$ 定义参考单步密度比
$$
\Lambda_{j,t}=\frac{p_{(0,b_j),t}(O_t\mid\mathcal H_{t-1},r_t)}
{p_{0,t}(O_t\mid\mathcal H_{t-1},r_t)},
$$
并递推
$$
\begin{aligned}
M_{j,t}&=(M_{j,t-1}+\omega_t)\Lambda_{j,t},\\
E_t&=\frac1{N_b}\sum_{j=1}^{N_b}M_{j,t}+\alpha_t,
\qquad M_{j,-1}=0.
\end{aligned}
$$
令 $q_t=p_{0,t}E_t/E_{t-1}$，其中 $E_{-1}=1$、$\alpha_{-1}=1$。各参考条件密度均满足条件归一化，且 $\alpha_{t-1}-\alpha_t=\omega_t$，因此该递推定义逐时刻归一化的因果预测分布。参考幅值网格见第4节。"""
    text = replace_block(text, "### 2.2　", "## 3　", section_22)

    section_31 = r"""### 3.1　伴随方向与幅值区间传播

方向约束可立即用于当前估计，但还需沿闭环动态传播，以判断其在后续时刻是否仍能保证正投影。

取集合更新时刻 $\tau\in\mathcal T_q$ 及其方向约束 $\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\delta_\tau^+\geqslant\zeta_\tau$。为把这一约束沿系统动态传到后续时刻，先定义状态转移乘积：对 $j>i$，令 $\boldsymbol\Phi_{j,i}=\boldsymbol F_j\cdots\boldsymbol F_{i+1}$，并令 $\boldsymbol\Phi_{i,i}=\boldsymbol I$。当 $\boldsymbol F_j$ 非奇异时，对 $j\geqslant i\geqslant\tau$ 定义伴随传播方向
$$
\boldsymbol d_j=\boldsymbol W^{-1}\boldsymbol\Phi_{j,\tau}^{-\mathsf T}\boldsymbol W\boldsymbol d_\tau,
$$
从而 $\boldsymbol d_j^{\mathsf T}\boldsymbol W\boldsymbol\Phi_{j,i}=\boldsymbol d_i^{\mathsf T}\boldsymbol W$。这个定义使状态响应沿系统正向传播时，对应的投影方向反向调整，原约束因此可以在后续时刻继续使用。

**注2（伴随传播的可逆条件）**　由矩阵行列式引理，
$$
\det(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)
=\frac{R_{\gamma_t}}{\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R_{\gamma_t}}>0.
$$
因此 $\boldsymbol F_t=(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)\boldsymbol A$ 可逆当且仅当 $\boldsymbol A$ 可逆。第4节两个算例的离散状态矩阵均非奇异，满足这一条件。式（6）的单位响应仍按系统动态正向递推，不需要求逆；求逆只用于传播投影方向。

沿用第2.2节定义的方向响应投影 $s_{k,\tau}$，以下固定候选起点 $k\leqslant\tau$ 传播其幅值区间。
首次检验前，各候选起点的先验幅值区间为 $I_{k,\tau^-}=[l,u]$。由方向约束保留满足 $b s_{k,\tau}\geqslant\zeta_\tau$ 的幅值：
$$
I_{k,\tau}=\{b\in I_{k,\tau^-}:b s_{k,\tau}\geqslant\zeta_\tau\}.\tag{9}
$$
将所得闭区间端点记为 $I_{k,\tau}=[L_{k,\tau},U_{k,\tau}]$。若 $s_{k,\tau}>0$，约束提高区间下端；若 $s_{k,\tau}<0$，约束降低区间上端；若 $s_{k,\tau}=0$，该起点不满足正投影约束。仅保留非空区间对应的候选起点，构成 $\mathcal K_\tau$。

先看状态空间半空间法（HS）。令
$$
h_i=\gamma_i\boldsymbol d_i^{\mathsf T}\boldsymbol W\boldsymbol K_{1,i}.
$$
若每次新发送都允许在原先验 $[l,u]$ 中独立选取最不利偏置幅值，则旧方向的保证下界为
$$
\underline\zeta_t^{\mathrm{HS}}=\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}.
$$
这种逐次放宽会把恒定偏置下不可能同时出现的反号幅值组合也纳入最坏情形，因而可能使下界过早降至零。

固定幅值区间法（FI）保留同一攻击起点对应的幅值区间，不在每次发送时重新选择幅值。对 $k\in\mathcal K_\tau$，记 $q_{k,t}=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol H_{k,t}$。在时刻 $t$，由各保留区间端点直接得到投影下界
$$
\underline\zeta_t(\boldsymbol d_t)=
\min_{k\in\mathcal K_\tau}\min\{L_{k,\tau}q_{k,t},U_{k,\tau}q_{k,t}\}.\tag{10}
$$
这是因为固定起点下 $bq_{k,t}$ 关于 $b$ 为线性函数，区间内最小值必在端点取得。两次集合更新之间，各起点的幅值区间保持不变，单位响应按式（6）正向递推，伴随方向按上式传播；因此静默时刻也可计算已有约束的投影下界。若将方向乘以正标量，其对应投影和下界须同步缩放。在多轮更新中，新认证方向可与既有未失效方向并行传播，逐时刻择优取用。"""
    text = replace_block(text, "### 3.1　", "### 3.2　", section_31)

    section_32 = r"""### 3.2　严格性能分离条件与动力学演化特性

定理1考察由时刻 $\tau$ 的可信观测历史得到的同一方向约束在后续时刻的传播。记每次发送在伴随方向上的新增投影为 $h_i$，并定义
$$
\begin{aligned}
A_{\tau,t}&=\sum_{i=\tau+1}^t|h_i|,\\
G_{\tau,t}&=\sum_{i=\tau+1}^th_i.
\end{aligned}\tag{11}
$$
为刻画固定幅值区间传播相对于更新时投影的保留比例，定义
$$
\rho_{\tau,t}=\min_{k\in\mathcal K_\tau}\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right).
$$
**定理1**　设时刻 $\tau$ 的相容起点集合 $\mathcal K_\tau$ 非空，且各保留区间内的参数满足 $bs_{k,\tau}\geqslant\zeta_\tau>0$。若
$$
\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}\leqslant0,\tag{12}
$$
且 $\rho_{\tau,t}>0$，则半空间法（HS）对该旧方向已不能保证正投影下界，而固定幅值区间法（FI）的投影下界仍不小于 $\zeta_\tau\rho_{\tau,t}>0$。

**证明**　HS允许每次发送单独选择 $b_i\in[l,u]$，故逐项取最小值所得下界正是式（12）左端。双侧对称先验 $[-b_{\max},b_{\max}]$ 时，该下界为 $\zeta_\tau-b_{\max}A_{\tau,t}$；单侧先验 $[0,b_{\max}]$ 时，仅 $h_i<0$ 的项产生扣减。

FI则在固定起点 $k$ 下始终使用同一个幅值 $b$。由式（6）展开单位响应，
$$
\boldsymbol H_{k,t}=\boldsymbol\Phi_{t,\tau}\boldsymbol H_{k,\tau}
+\sum_{i=\tau+1}^t\gamma_i\boldsymbol\Phi_{t,i}\boldsymbol K_{1,i}.
$$
左乘伴随方向后，
$$
\begin{aligned}
\boldsymbol d_t^{\mathsf T}\boldsymbol W(b\boldsymbol H_{k,t})
&=b(s_{k,\tau}+G_{\tau,t})\\
&=(bs_{k,\tau})\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right).
\end{aligned}
$$
根据 $bs_{k,\tau}\geqslant\zeta_\tau$ 和 $\rho_{\tau,t}>0$，对全部保留起点取最小值即可得到结论。证毕。

定理1比较的是一次方向认证后的旧约束。后续集合更新可产生新方向，方法据此重新收紧区间；若旧方向仍有效，则可与新方向并行传播。

**推论1（同向发送）**　若 $G_{\tau,t}$ 与所有 $s_{k,\tau}$ 同号，则 $\rho_{\tau,t}\geqslant1$，FI下界不低于 $\zeta_\tau$。若对所有 $k\in\mathcal K_\tau$ 均有 $G_{\tau,t}/s_{k,\tau}>0$，则下界严格增加。

**证明**　由 $\rho_{\tau,t}$ 的定义，同号时各比例因子不小于1；若比值严格为正，则各因子严格大于1。证毕。

同向发送时，新增投影不会削弱已认证的误差投影下界。

令 $D_t=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol d_t$，并记 $\underline\Delta_t=\underline\zeta_t(\boldsymbol d_t)^2/D_t$ 为第3.3节定理2给出的条件MSE改善下界。

**推论2（静默期下界演化）**　若 $(\tau,t]$ 内无数据包发送且沿用未归一化的伴随传播方向，则
$$
\underline\zeta_t(\boldsymbol d_t)\geqslant\zeta_\tau,
\qquad
\underline\Delta_t\geqslant\frac{\zeta_\tau^2}{D_t}.
$$

**证明**　静默时各 $h_i=0$，故 $G_{\tau,t}=0$ 且由定义 $\rho_{\tau,t}=1$。伴随传播关系给出 $\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol\Phi_{t,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W$，从而
$$
D_t=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\Phi_{t,\tau}^{-1}
\boldsymbol W^{-1}\boldsymbol\Phi_{t,\tau}^{-\mathsf T}\boldsymbol W\boldsymbol d_\tau.
$$
由定理1和定理2的二次下界表达，得到推论中的两个不等式。证毕。

因此，静默期间伴随投影保持不变；若系统动力学使 $D_t$ 增大，条件MSE改善下界将按 $1/D_t$ 减小。

**例1**　考虑标量系统（$n=1$），取 $A=C=W=1$、$R=1$、$Q=0.5$、$P_0=1$，连续两个时刻均发送，增益为0.5。第一个时刻 $H_{0,0}=0.5$。令已有方向约束为 $d_0=1$、$\zeta_0=0.25$，幅值先验为 $[-1,1]$，则式（9）给出 $b\in[0.5,1]$。第二个时刻 $F_1=0.5$、$H_{0,1}=0.75$、$d_1=2$，新增投影 $h_1=1$。同一情形下，HS下界为 $-0.75$，FI下界为 $+0.75$。取 $a_1=0.375$（$\lambda=0.1875$），满足 $|a_1|\leqslant1$，由式（3）可知条件MSE改善至少为 $0.140625$。"""
    text = replace_block(text, "### 3.2　", "### 3.3　", section_32)

    section_33 = r"""### 3.3　单步安全补偿律与复杂度分析

可传播的正投影下界给出补偿方向与步长的安全范围；本节据此构造单步补偿律。

式（3）把补偿带来的风险变化分成两项：沿估计偏差方向移动可降低误差，补偿幅值过大则会增加误差。下面选择补偿方向与已认证方向一致，并用投影下界与输出幅值上限共同确定步长。

记 $D_t=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol d_t$。

**定理2**　若方向 $\boldsymbol d_t$ 对所有相容参数均满足 $\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol\delta_t^+\geqslant\underline\zeta_t(\boldsymbol d_t)>0$，取补偿量 $\boldsymbol a_t=\lambda\boldsymbol d_t$，其中
$$
\lambda=\min\left\{
\frac{\underline\zeta_t(\boldsymbol d_t)}{D_t},
\frac{a_{\max}}{\|\boldsymbol d_t\|_1}
\right\},\qquad a_{\max}>0.\tag{13}
$$
则 $\|\boldsymbol a_t\|_1\leqslant a_{\max}$，且在真参数受相容参数集覆盖的事件上，
$$
\Delta_t(\boldsymbol a_t\mid\theta)\geqslant
\boldsymbol a_t^{\mathsf T}\boldsymbol W\boldsymbol a_t>0,
$$
即当前时刻条件均方误差严格下降。

**证明**　由式（3）和方向约束，
$$
\Delta_t(\boldsymbol a_t\mid\theta)\geqslant
2\lambda\underline\zeta_t(\boldsymbol d_t)-\lambda^2D_t.
$$
令 $\lambda^*=\underline\zeta_t(\boldsymbol d_t)/D_t$，并写成 $\lambda=\kappa\lambda^*$，其中 $0<\kappa\leqslant1$。则
$$
\begin{aligned}
\Delta_t(\boldsymbol a_t\mid\theta)
&\geqslant(2\kappa-\kappa^2)\frac{\underline\zeta_t(\boldsymbol d_t)^2}{D_t}\\
&\geqslant\kappa^2\frac{\underline\zeta_t(\boldsymbol d_t)^2}{D_t}
=\boldsymbol a_t^{\mathsf T}\boldsymbol W\boldsymbol a_t>0.
\end{aligned}
$$
第二个不等式来自 $2\kappa(1-\kappa)\geqslant0$。方向保形的 $\ell_1$ 限幅只会减小步长，因此 $\lambda$ 仍处于二次下界单调增加的区间 $[0,\lambda^*]$ 内。证毕。

算法1按“更新名义滤波—传播历史约束—在更新时刻检验新方向—计算安全补偿”的顺序执行。集合更新只在预设时刻进行，其余量按每个采样时刻递推。

**算法1　固定幅值区间补偿**
**Algorithm 1　Fixed-interval bias compensation**

**输入**　可信历史观测信息、偏置先验区间、显著性水平 $\varepsilon\in(0,1)$ 及输出幅值上限 $a_{\max}$。

1. 对 $t=0,1,\ldots$，按第1.1节及式（5）、（6）更新名义估计、协方差和各起点单位响应。
2. 传播已有方向：$\boldsymbol d_t^{\mathsf T}\boldsymbol W=\boldsymbol d_{t-1}^{\mathsf T}\boldsymbol W\boldsymbol F_t^{-1}$。若按正标量重标方向，则同步缩放投影约束。
3. 若 $t\in\mathcal T_q$，检验新方向。仅当相容参数集中所有低投影参数均被排除时，才收紧各起点区间并保留该方向。
4. 按式（10）计算各方向下界。对下界为正的方向，按式（13）生成限幅补偿，并用定理2的二次下界计算条件MSE改善下界；选择下界最大的FI补偿量，否则令 $\boldsymbol a_t=\boldsymbol 0$。
5. 为避免长时域递推中的数值舍入误差，比较FI与HS的条件MSE改善下界，取下界较大者对应的补偿量，并计算输出端估计 $\boldsymbol m_t^R=\boldsymbol m_t^M-\boldsymbol a_t$。

**输出**　输出端补偿估计 $\boldsymbol m_t^R$。

**在线计算复杂度**　非集合更新时刻主要涉及单位响应递推、方向传播和各起点区间端点的最小值，稠密矩阵实现每步计算量为 $O(|\mathcal K_t|n^2+n^3)$。周期更新时刻固定起点后，$N_{\mathrm{tx}}$ 次发送至多将先验幅值区间分为 $N_{\mathrm{tx}}+1$ 个开区间；由性质1在各段比较端点与唯一驻点，搜索规模随发送次数线性增长。"""
    text = replace_block(text, "### 3.3　", "## 4　", section_33)

    literature = """针对网络化状态估计中的数据篡改威胁，已有研究首先分析攻击的隐蔽条件与检测方法。王彩云和李芳菲[6]在 KL 散度约束下研究最优线性欺诈攻击，陈佳玲和杨文[7]将物理水印与残差检验用于参数不确定电力系统。针对随机事件触发调度，Shang 等[8]、Guo 等[9]和 Song 等[10]分别分析隐蔽攻击及其对估计性能的影响；Deng 等[11]与 Xu 等[12]研究了非高斯调度器攻击和调度器指向型虚假数据注入。Zhang 等[13]进一步讨论随机隐蔽攻击下的短期优化与长期收敛，Shang 等[14]则利用单维加密增强主动辨识能力。\n\n当偏置已进入滤波器并造成估计偏差累积时，仅检测异常不能消除既有误差。Friedland[15]通过两级递归滤波分离状态动态与恒定偏置响应；Li 等[16–19]围绕二值新息、量化观测、传输调度及马尔可夫篡改攻击研究辨识与补偿，Liu 等[20]则面向二值切换传感器提出一体化估计方法。分布式偏置抑制[21]、时空信息完整性估计[22]、间歇认证[23]、受约束估计[24]、分布式集合成员融合[25]和残差交换[26]利用多节点观测、可信认证或集合约束提供安全估计。上述方法分别从检测、辨识和空间冗余出发，但单传感器稀疏触发条件下可直接利用的独立观测较少，攻击起点和幅值又未知，补偿决策仍需面对逐时刻风险约束。"""
    old_literature_start = "针对网络化状态估计中的数据篡改威胁，现有研究已从攻击隐蔽性分析"
    old_literature_end = "分别依托多节点空间冗余、可信认证时段或分布级集合约束抑制了攻击误差。"
    start = text.index(old_literature_start)
    end = text.index(old_literature_end, start) + len(old_literature_end)
    text = text[:start] + literature + text[end:]

    gap = """在单传感器场景中，异常检测仅能判别观测是否偏离名义无攻击模型。由于事件触发使可信发送稀疏，不同攻击起点与偏置幅值可能与现有观测历史相容，却对应不同的当前状态偏差。直接按最大似然参数补偿，可能对其他仍相容的真实参数过补偿；依赖正常样本离线标定阈值，也不能给出单次补偿后的条件MSE非恶化保证。

另一困难来自方向约束的跨时刻传播。时间一致置信序列[27]可控制预设更新时刻上的参数遗漏概率，并据此给出名义估计偏差的线性方向约束。但常规半空间法（Half-Space Propagation, HS）在每次新发送后都从先验幅值区间独立选择最坏情形，允许相邻发送分别取相反符号。恒定偏置模型不允许这种组合；状态空间保守外逼近却会将其纳入，令方向下界可能过早降至零。

针对上述问题，本文提出固定幅值区间传播方法（Fixed-Interval Propagation, FI），作为不反馈至名义滤波器与事件触发闭环的输出端补偿器。方法将可信历史导出的方向约束反演为逐攻击起点的恒定幅值区间，并在后续发送中沿用同一区间。由此保留恒定偏置跨发送时刻的相关性，再依据正偏差投影下界计算满足输出限幅的补偿量。"""
    old_gap_start = "尽管上述研究取得了重要进展，但在缺乏空间冗余的单传感器事件触发远程估计场景下"
    old_gap_end = "沿已验证方向施加输出限幅补偿。"
    start = text.index(old_gap_start)
    end = text.index(old_gap_end, start) + len(old_gap_end)
    text = text[:start] + gap + text[end:]

    section_41 = r"""### 4.1　算例1　双容液位过程

双容液位偏差模型的状态矩阵和输入矩阵为
$$
\begin{aligned}
\boldsymbol A&=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\\
\boldsymbol B&=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
\end{aligned}
$$

其余参数为 $\boldsymbol C=[1,0]$、$\boldsymbol Q=0.0025\boldsymbol I$、$R=0.02$、$Z=2$、$\boldsymbol P_0=0.25\boldsymbol I$、$\boldsymbol W=\boldsymbol I$。两组控制输入 $(0.15,0.05)^{\mathsf T}$ 与 $(0.08,0.05)^{\mathsf T}$ 每60步切换；状态为上下水箱液位相对工作点的偏差，单位为cm。

共进行116次独立蒙特卡洛仿真，每次608步。其中36次为正常工况；大偏置40次（$+0.35$ cm和$-0.35$ cm各20次）；中偏置24次（$+0.25$ cm和$-0.25$ cm各12次）；微弱偏置16次（$+0.032$ cm和$-0.032$ cm各8次）。攻击从第50时刻开始，评估窗口为第50至561步；相容集在第127、255、383和511时刻更新，显著性水平 $\varepsilon=0.001$。双侧偏置先验为 $[-0.35,0.35]$ cm，参考幅值为 $\{\pm0.2b_{\max},\pm0.4b_{\max},\pm b_{\max}\}$。补偿幅值上限为 $a_{\max}=1$ cm，有效步阈值为 $\eta=6.25\times10^{-4}$ cm$^2$，已知参考微扰满足 $|r_t|<0.012$ cm。

对比方法为名义估计器NOM、点补偿PC-0/PC-95/PC-99.5、半空间法HS和区间法FI。PC方法按最大似然参数生成点补偿，并通过 $\mathrm{sat}_{a_{\max}}(\cdot)$ 限制补偿幅值；PC-95与PC-99.5的阈值由200次正常工况离线仿真标定，分别为4.12和5.46。有效补偿步数是评估窗口内条件MSE改善下界不低于 $\eta$ 的时刻数。表1的“累计条件MSE恶化”统计累计条件改善量为负的轨迹数，累计实际改善量 $J$ 则由真实状态轨迹计算：
$$
J=\sum_{t\in\mathcal W}\left(\|\boldsymbol x_t-\boldsymbol m_t^M\|_{\boldsymbol W}^2-
\|\boldsymbol x_t-\boldsymbol m_t^R\|_{\boldsymbol W}^2\right),
$$
其中 $\mathcal W$ 为评估窗口。前者按条件分布计算，$J$ 按每条样本轨迹的实际状态误差计算。

图2对齐展示一条正向大偏置代表轨迹。图2(a)为输出残余偏差，图2(b)为同一轨迹的条件MSE改善下界，竖虚线对应真实发送时刻。第511时刻更新方向约束后，下一次发送发生在第515时刻；HS下界在该次发送后归零，FI仍超过有效阈值并连续保持44步。正向样本的发送累积作用可从图2(b)直接辨认。负向大偏置代表轨迹在第386时刻发送后，FI连续有效15步，HS则在该次发送后归零。

图3汇总20次正向大偏置仿真。对每条轨迹先累计各时刻非负的条件MSE改善下界，再逐时刻对20条轨迹求平均。图中标出第255、383和511时刻的集合更新；第255时刻之前两法均未启动。多轮更新后的曲线显示，FI相对HS的累计保证随时间扩大，单轨迹上的持续优势也出现在批量平均中。

![](submission_evidence/final_figures/two_tank_dynamics.png){width="6.3in"}

**图2　代表轨迹的残余偏差与条件MSE改善下界**
**Fig. 2　Residual bias and conditional MSE-improvement bounds for a representative trajectory**

![](submission_evidence/final_figures/mean_cumulative_gain.png){width="6.3in"}

**图3　20次正向大偏置仿真的平均累计条件MSE改善下界**
**Fig. 3　Mean cumulative conditional MSE-improvement lower bounds over 20 positive large-bias runs**

**表1　双容液位过程各补偿方法的蒙特卡洛综合性能对比**
**Table 1　Monte Carlo performance comparison of compensation methods in the two-tank process**

| 补偿方法 | 离线正常标定 | 正常误补偿（36次） | 累计条件MSE恶化（64次） | 有效步数（正/负大偏置） | 累计实际改善 $J$（正/负大偏置）/ cm$^2$ |
|---|---:|---:|---:|---:|---:|
| PC-0 | 否 | 36/36 | 5/64 | 不适用 | 5.269 / 8.287 |
| PC-95 | 是（200次） | 3/36 | 5/64 | 不适用 | 4.863 / 7.234 |
| PC-99.5 | 是（200次） | 0/36 | 4/64 | 不适用 | 5.296 / 7.120 |
| HS | 否 | 0/36 | 0/64 | 9.2 / 7.3 | 0.055 / 0.147 |
| **FI（本文方法）** | **否** | **0/36** | **0/64** | **34.9 / 28.4** | **0.380 / 0.509** |

注：64条攻击轨迹由大偏置40条和中偏置24条组成。FI相对HS的配对实际累计改善增量95%区间，正、负大偏置分别为0.326 [0.179, 0.473] cm$^2$和0.362 [0.211, 0.513] cm$^2$。

FI在36条正常轨迹上没有误补偿，64条攻击轨迹均未出现累计条件MSE恶化，且无需正常样本离线标定。大偏置下，FI的平均有效步数约为HS的3.8倍和3.9倍。点补偿方法的累计实际改善均值较大，但攻击样本中出现过累计条件改善为负的轨迹；PC-95和PC-99.5还依赖离线阈值标定。另有16条微弱偏置轨迹中两种方向方法均未启动，正向中偏置的平均有效步数由HS的5.5步增至FI的11.9步，负向中偏置在本组中未达到有效阈值。双精度实现的单次608步仿真平均耗时为29.75 ms，每次集合更新约1.08 ms。"""
    text = replace_block(text, "### 4.1　", "### 4.2　", section_41)

    section_42 = r"""### 4.2　算例2　弱不稳定二维系统

第二个算例用于检验当系统存在弱不稳定模态时，保留幅值相关性是否仍能延长有效补偿。系统为无量纲自治模型，状态矩阵为
$$
\boldsymbol A=\begin{bmatrix}1.02&0.10\\0&0.97\end{bmatrix},
$$
谱半径为 $\rho(\boldsymbol A)=1.02$。其余参数为 $\boldsymbol C=[1,0]$、$\boldsymbol Q=0.05\boldsymbol I$、$R=0.20$、$Z=2$、$\boldsymbol P_0=0.8\boldsymbol I$。偏置先验为 $[0,0.25]$，参考幅值网格为 $\{0.05,0.10,0.25\}$。

共进行130次独立仿真，每次608步。大偏置组（幅值0.25）共66次，其中56次从 $k=50$ 起始，10次从 $k=96$ 起始；另有16次幅值0.10的微弱偏置仿真，早、晚起点各8次，以及48次正常工况仿真。攻击组评估窗口为 $[k,k+511]$，正常组为 $[50,561]$。相容集更新时刻、$\varepsilon$、$a_{\max}$及$\eta$沿用算例1，参考偏移满足 $r_0=0$、$|r_t|<0.012$。

末期有效占比指评估窗口最后时刻仍达到有效阈值的轨迹比例。

**表2　弱不稳定二维系统下FI与HS的蒙特卡洛配对比较**
**Table 2　Paired Monte Carlo comparison of FI and HS in the weakly unstable system**

| 工况 | 仿真次数 | 有效补偿次数（HS/FI） | 平均有效步数（HS/FI） | FI−HS配对改善差[95%区间] | 末期有效占比（FI） |
|---|---:|---:|---:|---:|---:|
| 早期大偏置（$k=50$） | 56 | 43/43 | 3.9 / **97.1** | **1.351** [0.975, 1.726] | **33/56** |
| 晚期大偏置（$k=96$） | 10 | 7/7 | 2.7 / **89.2** | **1.078** [0.480, 1.675] | **4/10** |

注：状态及累计误差为无量纲量。另有16次微弱偏置和48次正常工况仿真，HS与FI均未触发补偿。两类大偏置共66次仿真中，HS与FI均未出现累计条件MSE恶化（0/66）。

即使利用单侧先验，HS仍会在每次发送时重新取最不利幅值。对同向发送 $h_i>0$，HS从 $[0,0.25]$ 得到的最坏增量为零，无法抵消静默期方向范数增大造成的改善下界衰减。FI则将当前方向约束反演为 $L_{k,\tau}>0$ 的幅值区间下端，每次同向发送可增加至少 $L_{k,\tau}h_i$ 的投影下界。与此机制一致，早、晚期大偏置的平均有效步数分别由HS的3.9和2.7步提高至FI的97.1和89.2步；早期组有33/56条轨迹在评估窗口结束时仍有效。配对改善差的95%置信区间均为正，说明该差异也反映在逐轨迹实际误差改善中。"""
    text = replace_block(text, "### 4.2　", "## 5　", section_42)

    ending = r"""## 5　结束语

本文针对随机事件触发远程状态估计中的触发后恒定偏置，提出一种非侵入式输出端固定幅值区间补偿方法。该方法将可信历史所得方向约束反演为逐起点幅值区间，保留恒定偏置跨发送时刻的相关性，并据正投影下界构造单步条件MSE非恶化补偿。

在双容液位过程和弱不稳定二维系统仿真中，大偏置下FI有效补偿步数约为HS的4倍和20倍以上。正常工况无误补偿，64次大、中偏置试验均未出现累计条件MSE恶化；单次608步计算平均耗时29.75 ms。后续工作将重点研究时变与缓变偏置下的同时覆盖与补偿机制，以及触发检验前攻击与闭环反馈耦合对补偿性能的影响。"""
    text = replace_block(text, "## 5　", "## 参考文献", ending)

    english_abstract = (
        "An output-end fixed-interval compensation method is proposed for single-sensor stochastic "
        "event-triggered remote estimation under post-trigger constant-bias attacks with unknown onset "
        "and magnitude. The event-conditioned distribution yields a linear bias-response model. A causal "
        "predictive likelihood ratio defines a parameter set with simultaneous coverage at prescribed "
        "update times. Piecewise strict concavity of the log-likelihood yields a linear error-direction "
        "constraint by excluding parameter values with insufficient projection. The constraint is inverted "
        "into onset-specific intervals that retain the common bias across transmissions. We give a "
        "sufficient condition under which fixed-interval propagation preserves a positive projection "
        "lower bound after half-space propagation loses its positive bound. An output-limited law guarantees "
        "non-increasing conditional MSE on this event. Simulations show that attack-free threshold "
        "calibration is unnecessary. Large-bias effective duration rises from 9.2 to 34.9 and 7.3 to 28.4 "
        "steps in the two-tank case, and from 3.9 to 97.1 and 2.7 to 89.2 steps for early- and late-onset "
        "attacks in the weakly unstable case. No cumulative conditional-risk degradation occurred in 64 "
        "large- and medium-bias trials, and 36 nominal trials had no false compensation. A 608-step "
        "double-precision simulation takes 29.75 ms."
    )
    abstract_match = re.search(
        r"(?s)(\*\*Abstract:\*\*\s*).*?(?=\n\n\*\*Key words:\*\*)",
        text,
    )
    if abstract_match is None or len(re.findall(r"\*\*Abstract:\*\*", text)) != 1:
        raise ValueError("The English abstract block could not be located uniquely.")
    text = text[:abstract_match.start()] + abstract_match.group(1) + english_abstract + text[abstract_match.end():]
    text, removed = re.subn(
        r"，且在偏置缓慢衰减下引入漂移松弛可有效消除(?:标称下界越界|低于标称下界的越界现象)。?",
        "。",
        text,
        count=1,
    )
    if removed != 1:
        raise ValueError("The obsolete Chinese abstract drift claim was not found exactly once.")

    return text


def main():
    s = SRC.read_text(encoding="utf8")
    ref0 = s.index("## 参考文献")
    ref1 = s.index("## Interval-Based Compensation")
    refs = s[ref0:ref1]
    s = s.replace("submission_evidence/v12_figures/", "submission_evidence/final_figures/")

    lines = s.splitlines()
    i = next(i for i, line in enumerate(lines) if "two_tank_dynamics.png" in line)
    figure = lines[i:i + 5]
    del lines[i:i + 5]
    section = next(i for i, line in enumerate(lines) if line.startswith("### 4.1"))
    matrix = next(i for i, line in enumerate(lines[section:], section) if r"\boldsymbol{B}&=" in line)
    close = next(i for i in range(matrix + 1, len(lines)) if lines[i].strip() == "$$")
    lines[close + 1:close + 1] = [""] + figure + [""]
    s = "\n".join(lines)

    s = s.replace(r"\boldsymbol{w}_t\sim\mathcal N(0,\boldsymbol{Q})", r"\boldsymbol{w}_t\sim\mathcal N(\boldsymbol{0},\boldsymbol{Q})")
    s = s.replace(r"\boldsymbol{H}_{k,-1}=0", r"\boldsymbol{H}_{k,-1}=\boldsymbol{0}")
    s = re.sub(r"\$a_t=0\$", r"$\boldsymbol{a}_t=\boldsymbol{0}$", s)
    s = s.replace("|r_t|<0.011629", "|r_t|<0.012")
    s = s.replace("$\\boldsymbol{I}_n$ 为 $n$ 阶单位矩阵，", "$\\boldsymbol{I}_n$ 为 $n$ 阶单位矩阵（不致混淆时简记为 $\\boldsymbol{I}$），")
    s = s.replace("定义 $\\|\\boldsymbol{x}\\|_{\\boldsymbol{W}}^2=\\boldsymbol{x}^{\\mathsf T}\\boldsymbol{W}\\boldsymbol{x}$、$\\|\\boldsymbol{x}\\|_1$ 及指示函数", "分别记 $\\|\\boldsymbol{x}\\|_{\\boldsymbol{W}}^2=\\boldsymbol{x}^{\\mathsf T}\\boldsymbol{W}\\boldsymbol{x}$（$\\boldsymbol{W}=\\boldsymbol{W}^{\\mathsf T}\\succ0$ 为状态误差加权矩阵）和 $\\|\\boldsymbol{x}\\|_1$ 为加权欧氏范数平方与 $\\ell_1$ 范数，并记")
    s = s.replace("并记 $\\mathbf{1}_{\\{\\cdot\\}}$。", "$\\mathrm{E}[\\cdot]$ 为数学期望、$\\operatorname{tr}(\\cdot)$ 为矩阵迹，以及指示函数 $\\mathbf{1}_{\\{\\cdot\\}}$。")
    s = s.replace("各噪声序列相互独立、时间独立，并独立于初态及触发随机数。", "均为相互独立的零均值高斯白噪声序列，且与初态及触发随机数相互独立。")
    s = s.replace("用 $\\bar z_t$ 表示当前时刻更新所用的量测", "用 $\\bar z_t$ 表示当前时刻更新所用的等效量测")

    s = s.replace("并在事件触发检验前告知接收端", "并在事件触发检验前为收发两端同步获知")
    s = s.replace("在输出端输出 $\\boldsymbol{m}_t^R", "在输出端给出补偿估计 $\\boldsymbol{m}_t^R")
    s = s.replace("该结构用于显示、诊断或监督估计", "该结构用于状态监测、故障诊断或监督估计")
    s = s.replace("条件积分为1", "条件归一化（静默概率与发送条件密度积分之和为1）")
    s = s.replace("起点0条件模型", "起点为 $k=0$ 的条件模型")
    s = s.replace("共同覆盖事件", "同时覆盖事件").replace("正向方向约束", "有效方向约束")
    s = s.replace("对每个已启动起点 $k", "对每个候选起点 $k\\leqslant\\tau")
    s = s.replace("未归一化的逆向传播方向（伴随向量）", "伴随传播方向").replace("逆向传播方向", "伴随传播方向")
    s = s.replace("双容过程与算例2的状态矩阵行列式均非零", "常规离散化系统状态矩阵 $\\boldsymbol{A}$（含第4节两个算例）的行列式均非零")
    s = s.replace("**例1**　取 $\\boldsymbol{A}=", "**例1**　考虑标量系统（$n=1$），取 $\\boldsymbol{A}=")
    s = s.replace("复核实际输出的改善下界", "按定理2的二次下界计算对应条件MSE改善下界")
    s = s.replace("有效补偿步数统计改善下界达到阈值的时刻数。", "补偿幅值上限为 $a_{\\max}=1$ cm，有效补偿阈值为 $\\eta=6.25\\times10^{-4}$ cm$^2$。PC方法中的 $\\mathrm{sat}_{a_{\\max}}(\\cdot)$ 为方向保形的 $\\ell_1$ 范数限幅算子。有效补偿步数统计改善下界达到阈值的时刻数。", 1)


    s = s.replace("传输调度与马尔可夫篡改系统发展了", "传输调度与马尔可夫篡改攻击，系统发展了")
    s = s.replace("当时刻条件均方误差下降", "当前时刻条件均方误差严格下降")
    s = s.replace("双容液位过程与弱不稳定二维系统的蒙特卡洛仿真中，大偏置下", "在双容液位过程与弱不稳定二维系统的蒙特卡洛仿真中，大偏置下")
    s = s.replace("变幅偏置的同时覆盖证明", "时变偏置的同时覆盖证明")
    s = s.replace("\u4f20\u8f93\u8c03\u5ea6\u4e0e\u9a6c\u5c14\u53ef\u592b\u7be1\u6539\u7cfb\u7edf\u53d1\u5c55\u4e86", "\u4f20\u8f93\u8c03\u5ea6\u4e0e\u9a6c\u5c14\u53ef\u592b\u7be1\u6539\u653b\u51fb\uff0c\u7cfb\u7edf\u53d1\u5c55\u4e86")
    s = s.replace("\\nu_t = z_t-\\boldsymbol{C}\\boldsymbol{m}_t^-", "\\nu_t = z_t-\\boldsymbol{C}\\boldsymbol{m}_t^-")
    s = s.replace("$\\nu_t=z_t-\\boldsymbol{C}\\boldsymbol{m}_t^-.$", "$\\nu_t=z_t-\\boldsymbol{C}\\boldsymbol{m}_t^-\\text{ 为名义新息}.$")
    s = s.replace("当前时刻更新所用的量测", "当前时刻更新所用的等效量测")
    s = s.replace("当时刻", "当前时刻")
    s = s.replace("各噪声序列相互独立、时间独立，并独立于初态及触发随机数。", "均为相互独立的零均值高斯白噪声序列，且与初态及触发随机数相互独立。")
    s = s.replace("已启动起点", "候选起点")
    s = s.replace("双容过程与算例2的状态矩阵行列式均非零", "常规离散化系统状态矩阵 $\\boldsymbol{A}$（含第4节两个算例）的行列式均非零")
    s = s.replace(r"$\boldsymbol{\mu}_t^{\theta,+}$ 为条件状态均值",
                  r"$\boldsymbol{\mu}_t^{\theta,-}$ 为先验条件状态均值，$\boldsymbol{\mu}_t^{\theta,+}$ 为后验条件状态均值")
    s = s.replace(r"$\nu_t$ 仅在发送时定义。",
                  r"$\nu_t=z_t-\boldsymbol{C}\boldsymbol{m}_t^-$ 称为名义新息，仅在发送时定义。")
    # Keep the final algorithm step concise and readable while preserving its output rule.
    lines = s.splitlines()
    for i, line in enumerate(lines):
        if line.lstrip().startswith("5.") and r"\boldsymbol{m}_t^R" in line:
            lines[i] = r"5. 比较 FI 与 HS 对应的可行补偿下界，取较大者作为最终补偿量 $\boldsymbol{a}_t$，并计算输出端补偿估计 $\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$。"
            break
    s = "\n".join(lines)

    assumption_2 = r"""**假设2**　发送事件 $\gamma_t$ 在偏置注入前，由未受攻击的当前量测按式（2）产生。事件位、触发中心、时钟及记录顺序可由通信接口核验，且上行数据帧可靠到达。$\gamma_t=0$ 表示传感端报告的可信静默事件。攻击从未知时刻 $k$ 开始，仅在 $\gamma_t=1$ 时向上行量测注入同一未知恒定偏置 $b\in[l,u]$，其中 $l\leqslant0\leqslant u$。

本文采用双侧先验 $[-b_{\max},b_{\max}]$ 或单侧先验 $[0,b_{\max}]$。不考虑事件触发检验前的量测修改。"""
    s = replace_block(s, "**假设2**", "补偿器读取历史观测信息", assumption_2)

    replacements = {
        "现场传感器通常以固定周期采集过程状态": "现场传感器通常以固定周期采集过程量测",
        "闭环状态转移矩阵": "滤波误差转移矩阵",
        "沿闭环动态传播": "沿滤波误差动态传播",
        "不回写触发中心、名义滤波状态或控制输入": "不反馈至触发中心、名义滤波器或控制器",
        "不回写名义滤波器与事件触发闭环": "不反馈至名义滤波器与事件触发闭环",
        "线性方向误差约束": "线性方向偏差约束",
        "正误差投影下界": "正偏差投影下界",
        "误差投影下界": "偏差投影下界",
        "无攻击标称模型": "名义无攻击模型",
        "标称模型": "名义模型",
        "标称模型联合密度": "名义无攻击模型联合密度",
        "报警只能说明": "异常检测仅能判别",
        "发送和静默记录": "发送量测与静默事件",
        "可见记录": "可见观测",
        "观测记录": "观测信息",
        "配方得": "经配方法整理得",
        "低投影危险参数集": "低投影参数集",
        "先看状态空间半空间法（HS）": "首先考察状态空间半空间传播方法（HS）",
        "旧方向": "既有方向",
        "旧约束": "既有约束",
        "重标方向": "正标量缩放方向",
        "直接辨认": "直观反映",
        "状态空间外包": "状态空间保守外逼近",
        "通过依据": "依据",
        "对估计性能的退化机理": "导致估计性能退化的机理",
        "单传感器可信历史虽可借助": "在单传感器场景下，虽可基于可信观测历史借助",
    }
    for old, new in replacements.items():
        s = s.replace(old, new)
    s = s.replace(
        "其中 $\\boldsymbol{x}_t\\in\\mathbb R^n$、$y_t\\in\\mathbb R$，$\\boldsymbol{u}_t$ 为收发两端已知的控制输入。",
        "其中 $\\boldsymbol{x}_t\\in\\mathbb R^n$、$y_t\\in\\mathbb R$、$\\boldsymbol{u}_t\\in\\mathbb R^p$；$\\boldsymbol A$、$\\boldsymbol B$、$\\boldsymbol C$ 为相应维数的已知实矩阵，$\\boldsymbol{u}_t$ 为收发两端已知的控制输入。",
    )
    s = s.replace(
        "$R>0$、$\\boldsymbol{W}=\\boldsymbol{W}^{\\mathsf T}\\succ0$，且系统",
        "$R>0$，且系统",
    )
    s = s.replace(
        "利用对数似然的分段严格凹性求解线性方向偏差约束",
        "利用对数似然的分段严格凹性求得线性方向偏差约束",
    )
    s = s.replace(
        "在相容集同时覆盖事件上可保证逐时刻条件均方误差非恶化",
        "在相容参数集同时覆盖真参数的条件下可保证逐时刻条件均方误差非恶化",
    )
    s = s.replace(
        "其有效补偿步数较半空间法分别提升近4倍与20倍以上",
        "其有效补偿步数分别增至半空间法的近4倍与20倍以上",
    )
    s = s.replace("作为不反馈至名义滤波器与事件触发闭环的输出端补偿器。", "且补偿量不修正名义滤波器状态或事件触发机制。")
    s = s.replace("采用双侧先验", "偏置先验可取双侧区间")
    s = s.replace("**关键词：**　随机事件触发；远程状态估计；恒定偏置；", "**关键词：**　随机事件触发；远程状态估计；偏置攻击；")
    s = s.replace("相容集同时覆盖真参数的条件下", "相容参数集同时覆盖真参数的条件下")
    s = s.replace("phi", "phi")
    s = s.replace("真参数受相容参数集覆盖的事件上", "真参数属于相容参数集的同时覆盖事件上")
    s = s.replace("式（4）给出接收端可见观测的条件分布，式（5）–（6）则描述同一记录下的偏置传播。", "式（4）给出接收端可见观测的条件分布，式（5）–（6）则描述同一观测信息下的偏置传播。")
    s = s.replace("未受攻击的当前量测", "未受攻击的当前量测")
    s = refine_manuscript(s)
    post_refinement_terms = {
        "闭环状态转移矩阵": "滤波误差转移矩阵",
        "发送和静默记录": "发送量测与静默事件",
        "发送与静默记录": "发送量测与静默事件",
        "观测记录": "观测信息",
        "可见记录": "可见观测",
        "低投影危险参数集": "低投影参数集",
        "先看状态空间半空间法（HS）": "首先考察状态空间半空间传播方法（HS）",
        "配方得": "经配方法整理得",
        "旧方向": "既有方向",
        "旧约束": "既有约束",
        "共同覆盖事件": "同时覆盖事件",
        "无攻击标称模型": "名义无攻击模型",
        "标称模型": "名义模型",
    }
    for old, new in post_refinement_terms.items():
        s = s.replace(old, new)
    s = s.replace(
        "由定理1和定理2的二次下界表达，得到推论中的两个不等式。",
        "结合后文第3.3节定理2的二次下界表达，得到推论中的两个不等式。",
    )
    section_31 = r"""### 3.1　伴随方向与幅值区间传播

集合更新得到的方向约束需要沿滤波误差动态传播，才能判断后续时刻是否仍保持正投影下界。

取集合更新时刻 $\tau\in\mathcal T_q$ 及其方向约束 $\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\delta_\tau^+\geqslant\zeta_\tau$。对 $j>i$ 定义状态转移矩阵乘积 $\boldsymbol\Phi_{j,i}=\boldsymbol F_j\cdots\boldsymbol F_{i+1}$，并令 $\boldsymbol\Phi_{i,i}=\boldsymbol I$。当 $\boldsymbol F_j$ 非奇异时，对 $j\geqslant i\geqslant\tau$ 定义伴随传播方向
$$
\boldsymbol d_j=\boldsymbol W^{-1}\boldsymbol\Phi_{j,\tau}^{-\mathsf T}\boldsymbol W\boldsymbol d_\tau,
$$
于是 $\boldsymbol d_j^{\mathsf T}\boldsymbol W\boldsymbol\Phi_{j,i}=\boldsymbol d_i^{\mathsf T}\boldsymbol W$。状态响应沿滤波误差动态正向传播时，伴随方向据此调整，使同一投影约束可在后续时刻继续使用。

**注2（伴随传播的可逆条件）**　由矩阵行列式引理，
$$
\det(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)
=\frac{R_{\gamma_t}}{\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R_{\gamma_t}}>0.
$$
因此 $\boldsymbol F_t=(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)\boldsymbol A$ 可逆当且仅当 $\boldsymbol A$ 可逆。常规离散化系统状态矩阵 $\boldsymbol A$（包括第4节两个算例）均非奇异，满足这一条件。单位响应仍按式（6）正向递推；求逆仅用于伴随方向传播。

先考察状态空间半空间法（HS）。记每次发送产生的伴随投影增量为
$$
h_i=\gamma_i\boldsymbol d_i^{\mathsf T}\boldsymbol W\boldsymbol K_{1,i}.
$$
若在每次发送时都允许从原先验 $[l,u]$ 中独立选择最不利偏置幅值，则既有方向的保证下界为
$$
\underline\zeta_t^{\mathrm{HS}}=\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}.
$$
这种逐次放宽会把恒定偏置下不可能同时出现的反号幅值组合纳入最坏情形，可能使HS下界过早降至零。

固定幅值区间法（FI）在每个候选起点内保留同一偏置幅值，不在每次发送时重新选择。对候选起点 $k\leqslant\tau$，沿用第2.2节定义的方向响应投影
$$
s_{k,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol H_{k,\tau}.
$$
首次检验前，幅值先验为 $I_{k,\tau^-}=[l,u]$；后续更新时刻则将上一轮收紧后的区间作为当前先验。由新方向约束保留满足 $b s_{k,\tau}\geqslant\zeta_\tau$ 的幅值，得到
$$
I_{k,\tau}=\{b\in I_{k,\tau^-}:b s_{k,\tau}\geqslant\zeta_\tau\}.\tag{9}
$$
将所得闭区间记为 $I_{k,\tau}=[L_{k,\tau},U_{k,\tau}]$。当 $s_{k,\tau}>0$ 时约束提高下端；当 $s_{k,\tau}<0$ 时约束降低上端；当 $s_{k,\tau}=0$ 时该起点不能满足正投影约束。仅保留非空区间对应的候选起点，构成集合 $\mathcal K_\tau$。

对 $k\in\mathcal K_\tau$，令 $q_{k,t}=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol H_{k,t}$。由于固定起点下 $bq_{k,t}$ 关于 $b$ 为线性函数，区间内的最小值在端点取得，故投影下界为
$$
\underline\zeta_t(\boldsymbol d_t)=
\min_{k\in\mathcal K_\tau}\min\{L_{k,\tau}q_{k,t},U_{k,\tau}q_{k,t}\}.\tag{10}
$$
两次集合更新之间，各起点幅值区间保持不变，单位响应按式（6）递推，伴随方向按上式传播，静默时刻仍可计算投影下界。正标量缩放方向时须同步缩放对应投影与下界。多轮更新中，新认证方向可与既有未失效方向并行传播，并逐时刻择优取用。"""
    s = replace_block(s, "### 3.1　", "### 3.2　", section_31)
    complexity_old = (
        "非集合更新时刻主要涉及单位响应递推、方向传播和各起点区间端点的最小值，稠密矩阵实现每步计算量为 "
        "$O(|\\mathcal K_t|n^2+n^3)$。周期更新时刻固定起点后，$N_{\\mathrm{tx}}$ 次发送至多将先验幅值区间分为 "
        "$N_{\\mathrm{tx}}+1$ 个开区间；由性质1在各段比较端点与唯一驻点，搜索规模随发送次数线性增长。"
    )
    complexity_new = (
        "令 $\\mathcal K_t$ 为当前活跃起点集合。非集合更新时刻主要涉及单位响应递推、方向传播和区间端点最小值，"
        "稠密矩阵实现每步计算量为 $O(|\\mathcal K_t|n^2+n^3)$。周期更新时刻固定起点后，$N_{\\mathrm{tx}}$ 次发送至多将先验幅值区间分为 "
        "$N_{\\mathrm{tx}}+1$ 个开区间；由性质1在各段比较端点与唯一驻点，搜索规模随发送次数线性增长。"
        "长时域运行中，方向反演会持续淘汰不相容起点；也可结合有限滑动检测窗口控制 $|\\mathcal K_t|$ 的上界。"
    )
    if s.count(complexity_old) != 1:
        raise ValueError("The online-complexity paragraph could not be located uniquely.")
    s = s.replace(complexity_old, complexity_new, 1)
    s = apply_large_sample_results(s)
    s = format_reference_block(s)
    original_references = re.findall(r"(?m)^\[(\d{1,2})\]\s+(.+)$", refs)
    final_reference_block = s[s.index("## 参考文献"):s.index("## Interval-Based Compensation")]
    formatted_references = re.findall(r"(?m)^\[(\d{1,2})\]\t(.+)$", final_reference_block)
    if original_references != formatted_references:
        raise ValueError("Reference text changed while applying the hanging-indent format.")
    if len(formatted_references) != 27:
        raise ValueError(f"Expected 27 references, found {len(formatted_references)}")
    for line in final_reference_block.splitlines():
        if "DOI:" in line:
            doi = line.split("DOI:", 1)[1].strip()
            if any(character.isspace() for character in doi):
                raise ValueError("A DOI contains an internal space.")
    forbidden = [r"(?m)^### 4\.3", r"图\s*4", r"Fig\.\s*4", "FI-d", "漂移松弛", "1202"]
    if any(re.search(pattern, s) for pattern in forbidden):
        raise ValueError("A removed bias-decay section or figure reference remains in the manuscript.")
    if r"I_{k,\tau}=[L_{k,\tau},U_{k,\tau}]" not in s:
        raise ValueError("The fixed-interval endpoint notation is missing.")
    english_abstract_text = re.search(r"(?s)\*\*Abstract:\*\*\s*(.*?)\n\n\*\*Key words:\*\*", s).group(1)
    word_count = len(re.findall(r"\b[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*\b", english_abstract_text))
    if not 170 <= word_count <= 200:
        raise ValueError(f"English abstract should contain 170–200 words, got {word_count}")
    OUT.write_text(s.rstrip() + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
