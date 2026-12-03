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
ENGLISH_TITLE = "## Constant-Bias Compensation in Stochastic Event-Triggered Remote State Estimation"
SOURCE_ENGLISH_TITLE = "## Interval-Based Compensation for Constant Bias in Stochastic Event-Triggered Remote Estimation"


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
    end = text.index(ENGLISH_TITLE, start)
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



def normalize_final_vocabulary(text: str) -> str:
    replacements = {
        "半空间传播基线（HS）HS": "半空间传播基线（HS）",
        "半空间传播消融设置HS": "半空间传播基线（HS）",
        "HS消融设置": "半空间传播基线（HS）",
        "半空间传播消融设置": "半空间传播基线（HS）",
        "半空间消融设置": "半空间传播基线（HS）",
        "半空间传播消融组": "半空间传播基线（HS）",
        "HS消融组": "半空间传播基线（HS）",
        "半空间消融组": "半空间传播基线（HS）",
        "HS消融": "半空间传播基线（HS）",
        "半空间消融": "半空间传播基线（HS）",
        "半空间法 HS": "半空间传播基线（HS）",
        "半空间传播基线 HS": "半空间传播基线（HS）",
        "所提区间传播方法（FI）FI": "所提区间传播方法（FI）",
        "完整区间传播方法（FI）": "所提区间传播方法（FI）",
        "完整方法（FI）": "所提区间传播方法（FI）",
        "FI完整方法": "所提区间传播方法（FI）",
        "完整方法": "所提区间传播方法（FI）",
        "与第4.1节消融设置采用同一实现口径": "与第4.1节半空间传播基线采用同一实现口径",
        "所提完整方法": "所提区间传播方法（FI）",
        "半空间备选补偿量": "半空间备选补偿量",
        "区间候选补偿量与半空间备选补偿量": "区间候选补偿量与半空间备选补偿量",
        "区间候选补偿量": "区间候选补偿量",
        "FI候选补偿量": "FI候选补偿量",
        "区间候选与半空间备选动作": "区间候选补偿量与半空间备选补偿量",
        "区间候选与半空间备选": "区间候选补偿量与半空间备选补偿量",
        "半空间备选动作": "半空间备选补偿量",
        "备选动作": "备选补偿量",
        "区间候选": "区间候选补偿量",
        "FI候选": "FI候选补偿量",
        "表1　双容液位过程估计性能改善与单步单步条件MSE恶化比较": "表1　双容液位过程估计性能改善与单步条件MSE恶化比较",
        "表1　双容液位过程补偿收益与单步条件风险比较": "表1　双容液位过程估计性能改善与单步条件MSE恶化比较",
        "Table 1　Compensation gains and single-step conditional risks in the two-tank process": "Table 1　MSE improvement and single-step conditional MSE degradation in the two-tank process",
        "Compensation gains and single-step conditional risks in the two-tank process": "MSE improvement and single-step conditional MSE degradation in the two-tank process",
        "补偿收益与单步条件风险比较": "估计性能改善与单步条件MSE恶化比较",
        "补偿收益": "估计性能改善",
        "平均实际修正收益": "平均实际误差降幅",
        "实际修正收益": "实际误差降幅",
        "修正收益": "估计性能改善",
        "单步条件风险": "单步条件MSE恶化",
        "逐拍条件风险": "单步条件MSE恶化",
        "条件风险": "单步条件MSE恶化",
        "需用仿真真参数事后核验的残余条件偏差范数": "基于真实状态计算的残余条件偏差范数",
        "事后残余偏差": "真实残余偏差",
        "事后核验": "真实状态评估",
        "Post-hoc residual bias": "True residual bias",
        "Post-hoc": "True-state evaluation",
        "筛查攻击参数": "筛选候选攻击参数",
        "似然得分最高的参数": "对数似然比最大的参数",
        "似然得分": "对数似然比",
        "提出候选方向": "构造候选方向",
        "无线网络和边缘—远程协同架构中": "无线网络化监测系统中",
        "候选方向本身不构成保证，保证来自随后对连续幅值范围的检验。": "该候选方向仅用于确定投影方向，其安全性由后续连续幅值区间检验认证。",
        "以下三行分别给出保留条件、低投影参数的排除条件及其推论。": "上述区间检验满足如下逻辑蕴含关系：",
        "不采纳该方向与相应区间收紧": "不更新方向约束与幅值区间",
        "有限通信记录": "有限历史观测信息",
        "实际通信记录": "实际历史观测信息",
        "通信记录": "历史观测信息",
        "事件记录": "事件与量测序列",
        "记录顺序": "数据包时序",
        "末期有效占比": "末期有效补偿轨迹比例",
        "末期有效轨迹数": "末期有效补偿轨迹数",
        "达标轨迹数": "有效补偿轨迹数",
        "达标轨迹": "有效补偿轨迹",
        "连续达标": "连续有效",
        "FI组均值": "FI的平均累计改善下界",
        "FI 的组均值": "FI的平均累计改善下界",
        "FI组平均累计改善下界": "FI的平均累计改善下界",
        "图示为独立确认试验中的正向大偏置轨迹。": "图示为一条典型正向大偏置轨迹。",
        "图示为独立试验中的正向大偏置轨迹。": "图示为一条典型正向大偏置轨迹。",
        "代表轨迹的事后残余偏差与在线": "代表轨迹的真实残余偏差与在线",
        "两组均获得新的方向约束": "两种方法均获得新的方向约束",
        "幅值区间传播均未排除真攻击参数": "全部3000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）",
        "传播方向约束均未排除真攻击参数": "全部3000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）",
        "6000次仿真中的传播约束均未排除真攻击参数": "全部6000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）",
        "经逐轨核验，传播幅值区间始终包含真参数": "经逐轨核验，真参数始终满足传播约束",
        "经逐轨核验，传播方向约束始终包含真参数": "经逐轨核验，真参数始终满足传播约束",
        "共享的触发中心": "共享预测中心",
        "共享触发中心": "共享预测中心",
        "共享中心": "共享预测中心",
        "事后": "基于真实状态的",
        "发送判决后": "事件触发检验后",
        "触发判决后": "事件触发检验后",
        "触发判决": "事件触发检验",
        "发送判决": "事件触发检验",
        "下一拍": "下一时刻",
        "上一拍": "上一时刻",
        "当拍": "当前时刻",
        "静默拍": "静默时刻",
        "发送拍": "发送时刻",
        "更新拍": "更新时刻",
        "逐拍": "逐时刻",
        "每拍": "每个采样时刻",
        "输出修正量": "输出补偿量",
        "非零输出修正": "非零输出补偿",
        "修正当前状态估计": "补偿当前状态估计",
        "修正当前估计": "补偿当前估计",
        "非零修正": "非零补偿",
        "零修正": "零补偿",
        "输出修正": "输出补偿",
        "修正量": "补偿量",
        "修正估计": "补偿估计",
        "固定修正方向": "固定补偿方向",
        "输出端修正": "输出端补偿",
        "不回写": "不反馈至",
        "the half-space ablation": "the half-space propagation baseline",
        "half-space ablation": "half-space propagation baseline",
        "the full method": "the proposed FI method",
        "full method": "proposed FI method",
        "the complete method": "the proposed FI method",
        "complete method": "proposed FI method",
    }
    pattern = re.compile("|".join(re.escape(key) for key in sorted(replacements, key=len, reverse=True)))
    text = pattern.sub(lambda match: replacements[match.group(0)], text)

    text = re.sub(r"第(\d+)拍", r"第\1时刻", text)
    text = re.sub(r"连续有效(\d+)拍", r"连续有效\1步", text)
    text = re.sub(r"连续(\d+)拍", r"连续\1步", text)
    text = re.sub(r"(\d+)拍", r"\1步", text)
    text = text.replace("拍", "时刻")

    abstract_match = re.search(r"(?s)(\*\*Abstract:\*\*.*?)(?=\n\n\*\*Key words:\*\*)", text)
    if abstract_match is not None:
        abstract = abstract_match.group(1)
        abstract = re.sub(
            r"\bamplitudes?\b",
            lambda match: "magnitudes" if match.group(0).lower().endswith("s") else "magnitude",
            abstract,
            flags=re.IGNORECASE,
        )
        abstract = abstract.replace("output-limited correction", "output-limited compensation")
        abstract = abstract.replace("nonzero correction", "nonzero compensation")
        text = text[:abstract_match.start(1)] + abstract + text[abstract_match.end(1):]

    return text


def apply_large_sample_results(text: str) -> str:
    """Replace every manuscript result with statistics from the registered CSVs."""
    registration_path = LARGE_SAMPLE / "registration.json"
    timing_registration_path = LARGE_SAMPLE / "timing_registration.json"
    summary_path = LARGE_RESULTS / "batch_summary.json"
    audit_path = LARGE_RESULTS / "batch_audit.json"
    timing_summary_path = LARGE_RESULTS / "fi_online_timing.json"
    binary64_path = LARGE_RESULTS / "fi_binary64_two_tank_timing.json"
    required = [registration_path, summary_path, audit_path,
                LARGE_RESULTS / "calibration_scores.csv",
                LARGE_RESULTS / "two_tank_runs.csv",
                LARGE_RESULTS / "weak_v2_runs.csv",
                LARGE_RESULTS / "two_tank_positive_large_mean_curve.csv",
                timing_registration_path, timing_summary_path,
                LARGE_RESULTS / "fi_online_timing.csv", binary64_path]
    missing = [path.name for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("The registered large-sample batch is incomplete: " + ", ".join(missing))

    registration_bytes = registration_path.read_bytes()
    registration = json.loads(registration_bytes)
    timing_registration_bytes = timing_registration_path.read_bytes()
    timing_registration = json.loads(timing_registration_bytes)
    summary = json.loads(summary_path.read_text(encoding="utf8"))
    audit = json.loads(audit_path.read_text(encoding="utf8"))
    timing_summary = json.loads(timing_summary_path.read_text(encoding="utf8"))
    binary64_timing = json.loads(binary64_path.read_text(encoding="utf8"))
    registration_hash = hashlib.sha256(registration_bytes).hexdigest()
    if summary["registration_sha256"] != registration_hash or audit["registration_sha256"] != registration_hash:
        raise ValueError("The summary, audit, and registered simulation inputs do not match.")
    timing_registration_hash = hashlib.sha256(timing_registration_bytes).hexdigest()
    if timing_registration.get("source_registration_sha256") != registration_hash:
        raise ValueError("The FI timing sample is registered against a different simulation batch.")
    if timing_summary.get("protocol") != "isolated_fi_path_timing_v2":
        raise ValueError("The isolated FI timing summary has an unexpected protocol identity.")
    if (timing_summary.get("source_registration_sha256") != registration_hash or
            timing_summary.get("timing_registration_sha256") != timing_registration_hash):
        raise ValueError("The timing summary, timing design, and simulation registration do not match.")

    def read_rows(filename: str) -> list[dict[str, str]]:
        with (LARGE_RESULTS / filename).open(encoding="utf8", newline="") as stream:
            return list(csv.DictReader(stream))

    calibration_rows = read_rows("calibration_scores.csv")
    tank_rows = read_rows("two_tank_runs.csv")
    v2_rows = read_rows("weak_v2_runs.csv")
    timing_rows = read_rows("fi_online_timing.csv")
    expected_groups = {
        "two_tank": {name: data["count"] for name, data in registration["two_tank"].items()},
        "weakly_unstable": {name: data["count"] for name, data in registration["weakly_unstable"].items()},
    }
    expected_timing_ids = set()
    for case, groups in (("two_tank", timing_registration["two_tank"]),
                         ("weakly_unstable", timing_registration["weakly_unstable"])):
        for group, spec in groups.items():
            start, stop = spec["index_range"]
            expected_timing_ids.update((case, group, index) for index in range(start, stop))
    actual_timing_ids = {
        (row["case"], row["group"], int(row["index"])) for row in timing_rows
    }
    expected_timing_count = sum(timing_registration["episodes_per_system"].values())
    if len(timing_rows) != expected_timing_count or actual_timing_ids != expected_timing_ids:
        raise ValueError("The FI timing results do not match all registered trajectory IDs.")
    if any(int(row["steps"]) != 608 or int(row["update_count"]) != 4 for row in timing_rows):
        raise ValueError("Every FI timing trajectory must contain 608 steps and four set updates.")
    timing_by_case = {
        case: [row for row in timing_rows if row["case"] == case]
        for case in ("two_tank", "weakly_unstable")
    }
    for case, case_rows in timing_by_case.items():
        expected_case_count = timing_registration["episodes_per_system"][case]
        if len(case_rows) != expected_case_count:
            raise ValueError(f"Expected {expected_case_count} registered FI timing trajectories for {case}.")
        case_summary = timing_summary["case_summary"][case]
        csv_total = fmean(float(row["online_total_seconds"]) for row in case_rows)
        csv_step_ms = 1000 * fmean(float(row["online_mean_step_seconds"]) for row in case_rows)
        csv_update_ms = 1000 * fmean(float(row["online_mean_update_seconds"]) for row in case_rows)
        for field, csv_value in (("mean_608_step_online_seconds", csv_total),
                                 ("mean_online_step_milliseconds", csv_step_ms),
                                 ("mean_set_update_milliseconds", csv_update_ms)):
            if abs(case_summary[field] - csv_value) > 1e-9:
                raise ValueError(f"The {case}/{field} summary does not match its trajectory CSV.")
    binary64_rows = binary64_timing["rows"]
    binary64_ids = {("two_tank", row["group"], row["index"]) for row in binary64_rows}
    if (binary64_timing["compared_two_tank_trajectories"] != len(tank_rows)
            or binary64_timing["differing_trajectories"] != 0
            or len(binary64_rows) != timing_registration["episodes_per_system"]["two_tank"]
            or binary64_ids != {identity for identity in expected_timing_ids if identity[0] == "two_tank"}):
        raise ValueError("The binary64 timing files do not match the verified two-tank sample.")
    fast_ms = 1000 * fmean(row["online_seconds"] for row in binary64_rows)
    if abs(fast_ms / 1000 - binary64_timing["mean_608_step_online_seconds"]) > 1e-9:
        raise ValueError("The binary64 mean does not match its individual timing records.")
    fast_tank_step_ms = binary64_timing["mean_single_step_ms"]
    fast_tank_update_ms = binary64_timing["mean_update_ms"]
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
    comparison_groups = (
        (tank_rows, "strong_positive"),
        (tank_rows, "strong_negative"),
        (v2_rows, "strong_early"),
        (v2_rows, "strong_late"),
    )
    effective_steps = []
    ratios = []
    for rows, group in comparison_groups:
        matched = select(rows, group)
        hs_mean = mean(matched, "HS_useful_steps")
        fi_mean = mean(matched, "FI_useful_steps")
        effective_steps.append((f"{hs_mean:.2f}", f"{fi_mean:.2f}"))
        ratios.append(fi_mean / hs_mean)
    (tank_pos_hs, tank_pos_fi), (tank_neg_hs, tank_neg_fi), (early_hs, early_fi), (late_hs, late_fi) = effective_steps
    positive_ratio, negative_ratio, early_ratio, late_ratio = (f"{ratio:.2f}" for ratio in ratios)

    table1_methods = ["PC-0", "PC-95", "PC-99.5", "HS", "FI"]
    table1_lines = [
        "| 方法 | 离线正常标定 | 正常误补偿（600次） | 至少一次单步条件MSE恶化（2000次攻击） | 大偏置平均有效步数（正/负） | 累计实际改善 $J$（正/负）/ cm$^2$ |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for method in table1_methods:
        calibration = "是（2000次）" if method in ("PC-95", "PC-99.5") else "否"
        if method in ("HS", "FI"):
            false_compensation = episodes(tank_health, f"{method}_nonzero_steps")
            effective = f"{mean(select(tank_rows, 'strong_positive'), f'{method}_useful_steps'):.2f} / " \
                        f"{mean(select(tank_rows, 'strong_negative'), f'{method}_useful_steps'):.2f}"
        else:
            false_compensation = episodes(tank_health, f"{method}_nonzero_steps")
            effective = "不适用"
        degradation = sum(int(row[f"{method}_single_step_negative_count"]) > 0
                          for row in tank_attacks)
        positive_gain = mean(select(tank_rows, "strong_positive"), f"{method}_actual_gain")
        negative_gain = mean(select(tank_rows, "strong_negative"), f"{method}_actual_gain")
        row_label = f"**FI（本文方法）**" if method == "FI" else method
        row = (f"| {row_label} | {calibration} | {false_compensation}/600 | "
               f"{degradation}/2000 | {effective} | {cell(positive_gain)} / {cell(negative_gain)} |")
        table1_lines.append(row)

    table2_lines = [
        "| 工况 | 仿真次数 | 达标轨迹数（HS/FI） | 平均有效步数（HS/FI） | FI−HS配对实际改善差 [95%区间] | 末期有效轨迹数（HS/FI） |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    table2_groups = [
        ("strong_early", "早期大偏置（$k=50$）"),
        ("strong_late", "晚期大偏置（$k=96$）"),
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
        hs_end = sum(row["HS_end_useful"].lower() == "true" for row in rows)
        fi_end = sum(row["FI_end_useful"].lower() == "true" for row in rows)
        paired = paired_cell("case2", group)
        table2_lines.append(
            f"| {label} | {count} | {hs_effective}/{fi_effective} | "
            f"{hs_mean:.2f} / **{fi_mean:.2f}** | {paired} | {hs_end}/**{fi_end}** |"
        )

    tank_attack_groups = "正向大偏置、负向大偏置、正向中偏置和负向中偏置"
    table1_cumulative = {
        method: episodes(tank_attacks, f"{method}_conditional_negative")
        for method in table1_methods
    }
    table1_single_step = {
        method: sum(int(row[f"{method}_single_step_negative_count"]) > 0
                    for row in tank_attacks)
        for method in table1_methods
    }
    if any(episodes(v2_attacks, f"{method}_conditional_negative") for method in ("HS", "FI")):
        raise ValueError("The large-bias rows do not support the zero-degradation Table 2 note.")
    v2_nominal_and_weak = attack_rows(v2_rows, ("health", "weak_early", "weak_late"))
    if any(episodes(v2_nominal_and_weak, f"{method}_nonzero_steps") for method in ("HS", "FI")):
        raise ValueError("The nominal and small-bias results do not support the Table 2 note.")
    total_nominal_false = (episodes(tank_health, "FI_nonzero_steps") +
                           episodes(v2_health, "FI_nonzero_steps"))
    all_rows = tank_rows + v2_rows
    all_retained = sum(int(row["coverage_misses"]) == 0 for row in all_rows)
    if all_retained != 6000:
        raise ValueError(f"The registered data contain {6000 - all_retained} propagation-retention failures.")
    tank_timing = timing_summary["case_summary"]["two_tank"]
    v2_timing = timing_summary["case_summary"]["weakly_unstable"]

    medium_positive_hs = mean(select(tank_rows, "transition_positive"), "HS_useful_steps")
    medium_positive_fi = mean(select(tank_rows, "transition_positive"), "FI_useful_steps")
    medium_negative_hs = mean(select(tank_rows, "transition_negative"), "HS_useful_steps")
    medium_negative_fi = mean(select(tank_rows, "transition_negative"), "FI_useful_steps")
    tank_weak_rows = attack_rows(tank_rows, ("weak_positive", "weak_negative"))
    tank_weak_hs_started = episodes(tank_weak_rows, "HS_nonzero_steps")
    tank_weak_fi_started = episodes(tank_weak_rows, "FI_nonzero_steps")
    tank_weak_fi_degradation = episodes(tank_weak_rows, "FI_conditional_negative")

    if total_nominal_false != 0:
        raise ValueError(f"FI false-compensated {total_nominal_false}/1,200 nominal trajectories.")
    if all_attack_fi_cumulative != 0:
        raise ValueError(f"FI had cumulative conditional-MSE degradation on {all_attack_fi_cumulative}/4,000 attacks.")
    if tank_covered[2] != 0 or v2_covered[2] != 0:
        raise ValueError("FI single-step conditional-MSE degradation was found in a registered simulation batch.")
    if tank_weak_hs_started or tank_weak_fi_started or tank_weak_fi_degradation:
        raise ValueError("The micro-bias results do not support the stated zero-action, zero-degradation outcome.")

    def degradation_sentence(label: str, count: int, denominator: int) -> str:
        if count == 0:
            return f"{label}未出现累计条件MSE恶化（0/{denominator}）"
        return f"{label}累计条件MSE恶化为{count}/{denominator}条轨迹"

    tank_retention_text = "全部3000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）；FI未出现单步或窗口累计条件MSE恶化。"
    v2_retention_text = "全部3000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）；FI未出现单步或窗口累计条件MSE恶化。"
    if tank_covered[4] or v2_covered[4]:
        raise ValueError("FI window-cumulative conditional-MSE degradation was found.")

    section_41 = f"""### 4.1　算例1　双容液位过程

双容液位偏差模型的状态矩阵和输入矩阵为
$$
\\begin{{aligned}}
\\boldsymbol A&=\\begin{{bmatrix}}0.94&0.08\\\\0.03&0.91\\end{{bmatrix}},\\\\
\\boldsymbol B&=\\begin{{bmatrix}}0.06&0.01\\\\0.02&0.05\\end{{bmatrix}}.
\\end{{aligned}}
$$
其余参数为 $\\boldsymbol C=[1,0]$、$\\boldsymbol Q=0.0025\\boldsymbol I$、$R=0.02$、$Z=2$、$\\boldsymbol P_0=0.25\\boldsymbol I$、$\\boldsymbol W=\\boldsymbol I$。两组控制输入 $(0.15,0.05)^{{\\mathsf T}}$ 与 $(0.08,0.05)^{{\\mathsf T}}$ 每60步切换，状态为上下水箱液位相对工作点的偏差，单位为cm。

共进行3000次独立蒙特卡洛仿真，每次608步。其中正常工况600次；正向和负向大偏置（幅值$\\pm{strong:.3f}$ cm）各500次；正向和负向中偏置（幅值$\\pm{medium:.3f}$ cm）各500次；正向和负向微弱偏置（幅值$\\pm{weak:.3f}$ cm）各200次。攻击从第50时刻开始，评估窗口为第50至561步；相容参数集在第127、255、383和511时刻更新，显著性水平为$\\varepsilon=0.001$。双侧偏置先验为$[-0.35,0.35]$ cm，参考幅值为$\\{{\\pm0.2b_{{\\max}},\\pm0.4b_{{\\max}},\\pm b_{{\\max}}\\}}$。补偿幅值上限为$a_{{\\max}}=1$ cm，有效补偿阈值为$\\eta=6.25\\times10^{{-4}}$ cm$^2$，已知参考微扰满足$|r_t|<0.012$ cm。

对照方法包括名义估计器NOM、点补偿PC-0、PC-95、PC-99.5、半空间传播基线（HS）和所提区间传播方法（FI）。点补偿依据候选网格上对数似然比最大的参数生成输出补偿，并由方向保形的$\\ell_1$限幅算子$\\mathrm{{sat}}_{{a_{{\\max}}}}(\\cdot)$约束幅值。PC-95和PC-99.5的阈值由2000次独立正常工况仿真标定，分别为{thresholds_text}。HS与FI使用相同的事件与量测序列、方向检验及输出限幅规则。HS按第3.3节的半空间传播下界生成补偿量，FI按算法1复核区间候选补偿量与半空间备选补偿量。有效补偿步数定义为$N_{{\\mathrm{{eff}}}}=\\sum_{{t\\in\\mathcal W}}\\mathbf{{1}}_{{\\{{\\underline{{\\Delta}}_t\\geqslant\\eta\\}}}}$，允许有效时刻不连续。表1报告至少一次单步条件MSE恶化的轨迹数，并在表注中补充累计条件MSE恶化轨迹数。累计实际改善量按真实状态误差计算：
$$
J = \\sum_{{t\\in\\mathcal W}} \\left(\\|\\boldsymbol x_t-\\boldsymbol m_t^M\\|_{{\\boldsymbol W}}^2-\\|\\boldsymbol x_t-\\boldsymbol m_t^R\\|_{{\\boldsymbol W}}^2\\right),
$$
其中$\\mathcal W$为评估窗口。该统计量反映有限样本轨迹上的实际误差差值，与条件MSE保证分别报告。

图2展示一条正向大偏置轨迹，(a)给出基于仿真真实状态计算的残余条件偏差范数，(b)给出接收端在线计算的单步条件MSE改善下界。第511时刻完成集合更新后，两种方法均获得新的方向约束；第515时刻首次收到后续发送量测时，半空间传播基线（HS）不再得到正的改善保证，而所提区间传播方法（FI）仍保留正下界，并在该轨迹上连续44步达到有效阈值。负向大偏置代表轨迹中，HS自第386时刻起不再有正下界，FI连续15步有效。

![](submission_evidence/final_figures/two_tank_dynamics.png){{width="6.3in"}}

**图2　代表轨迹的事后残余偏差与在线单步条件MSE改善下界**\\
**Fig. 2　Post-hoc residual bias and online single-step conditional MSE-improvement bound**
注：图示为一条典型正向大偏置轨迹。图2(b)的$0.625$对应有效阈值$\\eta=6.25\\times10^{{-4}}$ cm$^2$。浅蓝区域为FI连续有效的第515至558时刻。

图3给出500条正向大偏置轨迹的平均累计条件MSE改善下界。对第$j$条轨迹，该量为$\\sum_{{s=50}}^t\\underline{{\\Delta}}_{{j,s}}$，再对500条轨迹取平均；横轴仅显示第240至561时刻。竖线标记集合更新时刻。该下界不同于表1按真实状态误差计算的累计实际改善量$J$。FI的平均累计改善下界随后续更新与发送总体增加，并高于半空间传播基线（HS）。

![](submission_evidence/final_figures/mean_cumulative_gain.png){{width="6.3in"}}

**图3　500次正向大偏置仿真的平均累计条件MSE改善下界**\\
**Fig. 3　Mean cumulative conditional MSE-improvement lower bounds over 500 positive large-bias runs**

**表1　双容液位过程估计性能改善与单步条件MSE恶化比较**\\
**Table 1　MSE improvement and single-step conditional MSE degradation in the two-tank process**

{chr(10).join(table1_lines)}

注：正常误补偿指评估窗口内至少出现一次非零补偿；单步条件MSE恶化指该轨迹窗口内至少有一个时刻的条件MSE改善量为负。累计条件MSE恶化轨迹数（PC-0、PC-95、PC-99.5、HS、FI）分别为{table1_cumulative['PC-0']}、{table1_cumulative['PC-95']}、{table1_cumulative['PC-99.5']}、{table1_cumulative['HS']}和{table1_cumulative['FI']}。FI相对HS的配对实际累计改善差及双侧配对 $t$ 置信区间，正、负大偏置分别为{paired_cell('case1', 'strong_positive')} cm$^2$和{paired_cell('case1', 'strong_negative')} cm$^2$。

点补偿提高了平均实际误差降幅，但部分轨迹出现单步条件MSE恶化。以正向大偏置为例，PC-0、HS和FI的平均累计实际改善分别为{mean(select(tank_rows, 'strong_positive'), 'PC-0_actual_gain'):.3f}、{mean(select(tank_rows, 'strong_positive'), 'HS_actual_gain'):.3f}和{mean(select(tank_rows, 'strong_positive'), 'FI_actual_gain'):.3f} cm$^2$；表1按定理2对应口径报告窗口内至少出现一次单步条件MSE恶化的轨迹数，其中FI为{table1_single_step['FI']}/2000。全部3000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）。正、负向大偏置下FI平均有效步数为{mean(select(tank_rows, 'strong_positive'), 'FI_useful_steps'):.2f}和{mean(select(tank_rows, 'strong_negative'), 'FI_useful_steps'):.2f}；中偏置下正向组HS与FI均值为{medium_positive_hs:.2f}和{medium_positive_fi:.2f}，负向组为{medium_negative_hs:.2f}和{medium_negative_fi:.2f}。400次微弱偏置仿真均未触发补偿。

采用NumPy向量化双精度运算和SciPy brentq的Python实现，在200条分层代表轨迹上单进程单线程运行，608步平均耗时{fast_ms:.2f} ms，更新拍平均{fast_tank_update_ms:.2f} ms。该实现与3000次仿真的有效步数及非零补偿步数一致，累计实际改善量的绝对误差不超过$10^{{-9}}$。

### 4.2　算例2　弱不稳定二维系统"""

    section_42 = f"""### 4.2　算例2　弱不稳定二维系统

算例1已展示点补偿的平均实际误差改善与条件安全之间的权衡。算例2聚焦在免离线阈值标定且保证零恶化的框架下，FI相对HS能否在弱不稳定系统中延长有效补偿。

系统为无量纲自治模型，状态矩阵为
$$
\\boldsymbol A=\\begin{{bmatrix}}1.02&0.10\\\\0&0.97\\end{{bmatrix}},
$$
谱半径为$\\rho(\\boldsymbol A)=1.02$。其余参数为$\\boldsymbol C=[1,0]$、$\\boldsymbol Q=0.05\\boldsymbol I$、$R=0.20$、$Z=2$、$\\boldsymbol P_0=0.8\\boldsymbol I$。采用单侧偏置先验$[0,0.25]$和参考幅值网格$\\{{0.05,0.10,0.25\\}}$。共进行3000次独立仿真，每次608步：早期大偏置（$k=50$、幅值{case2_large:.2f}）1000次，晚期大偏置（$k=96$、幅值{case2_large:.2f}）1000次；微弱偏置（幅值{case2_weak:.2f}）在$k=50$和$k=96$各200次；正常工况600次。攻击组评估窗口为$[k,k+511]$，正常组为$[50,561]$；集合更新时刻、$\\varepsilon$、$a_{{\\max}}$和$\\eta$沿用算例1，参考偏移满足$r_0=0$、$|r_t|<0.012$。

有效补偿轨迹指评估窗口内至少一个时刻达到有效阈值的轨迹。末期有效补偿轨迹比例指窗口最后时刻仍达到有效阈值的轨迹比例。

**表2　弱不稳定二维系统下FI与HS的蒙特卡洛配对比较**\\
**Table 2　Paired Monte Carlo comparison of FI and HS in the weakly unstable system**

{chr(10).join(table2_lines)}

注：状态与累计误差均为无量纲量。以同一轨迹上两法的累计实际改善差为样本，计算其均值的双侧95%配对 $t$ 置信区间。大偏置组中HS、FI的累计条件MSE恶化均为0/2000。400次微弱偏置和600次正常工况仿真中，两法均未触发补偿。

单侧先验下，若同向发送满足$h_i>0$，HS独立取幅值区间内的最坏值时下端为零，不能抵消静默期方向范数增大造成的改善下界衰减。FI保留经式（9）收紧的幅值区间；当$L_{{k,\\tau}}>0$时，同向发送可贡献至少$L_{{k,\\tau}}h_i$的投影增量。表2显示早、晚期大偏置下FI的平均有效补偿步数分别为{mean(select(v2_rows, 'strong_early'), 'FI_useful_steps'):.2f}和{mean(select(v2_rows, 'strong_late'), 'FI_useful_steps'):.2f}，相对HS分别增至{mean(select(v2_rows, 'strong_early'), 'FI_useful_steps') / max(mean(select(v2_rows, 'strong_early'), 'HS_useful_steps'), 1e-15):.2f}倍和{mean(select(v2_rows, 'strong_late'), 'FI_useful_steps') / max(mean(select(v2_rows, 'strong_late'), 'HS_useful_steps'), 1e-15):.2f}倍。早期组有{sum(row['FI_end_useful'].lower() == 'true' for row in select(v2_rows, 'strong_early'))}/1000条轨迹在窗口末期仍有效。{v2_retention_text}采用同一实现，对另一个算例的100条预注册分层轨迹独立计时，单次608步平均耗时为{v2_timing['mean_608_step_online_seconds']:.3f} s，单步平均{v2_timing['mean_online_step_milliseconds']:.2f} ms，更新时刻平均{v2_timing['mean_set_update_milliseconds']:.2f} ms。"""

    section_42, timing_replacements = re.subn(
        r"单侧先验下.*?更新时刻平均.*?ms。",
        f"在单侧先验下，同向发送满足$h_i>0$时，半空间传播基线（HS）在该发送时刻的最坏投影增量为零，不能抵消静默期间方向范数增大造成的下界衰减。区间传播方法（FI）保留式（9）收紧的幅值区间；若$L_{{k,\\\\tau}}>0$，同向发送可增加至少$L_{{k,\\\\tau}}h_i$的投影。早期大偏置组中，HS与FI分别有{sum(int(row['HS_useful_steps']) > 0 for row in select(v2_rows, 'strong_early'))}/1000和{sum(int(row['FI_useful_steps']) > 0 for row in select(v2_rows, 'strong_early'))}/1000次仿真至少一次达到有效阈值，平均有效步数由{mean(select(v2_rows, 'strong_early'), 'HS_useful_steps'):.2f}增至{mean(select(v2_rows, 'strong_early'), 'FI_useful_steps'):.2f}；晚期组相应为{sum(int(row['HS_useful_steps']) > 0 for row in select(v2_rows, 'strong_late'))}/1000与{sum(int(row['FI_useful_steps']) > 0 for row in select(v2_rows, 'strong_late'))}/1000次仿真，平均步数由{mean(select(v2_rows, 'strong_late'), 'HS_useful_steps'):.2f}增至{mean(select(v2_rows, 'strong_late'), 'FI_useful_steps'):.2f}。两种方法的有效补偿轨迹数相同，但该统计量不反映具体哪些轨迹达到有效阈值；表2的差异主要体现在有效补偿持续时间。全部3000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）；弱不稳定算例中HS和FI均未出现单步或累计条件MSE恶化，400次微弱偏置仿真均未触发补偿。该算例的区间认证Python原型在100条分层代表轨迹上的单次608步平均耗时为{v2_timing['mean_608_step_online_seconds']:.3f} s，平均单步耗时为{v2_timing['mean_online_step_milliseconds']:.2f} ms，集合更新时刻平均耗时为{v2_timing['mean_set_update_milliseconds']:.2f} ms。两算例的状态矩阵、噪声参数及偏置先验同时不同，跨算例倍率不单独归因于系统不稳定性。",
        section_42,
        count=1,
    )
    if timing_replacements != 1:
        raise ValueError("The weak-system analysis paragraph could not be refined uniquely.")

    ending = f"""## 5　结束语

本文针对单传感器随机事件触发远程状态估计中发送判决后注入上行量测的恒定偏置，提出一种输出端补偿方法。该方法在预设时刻以观测信息检验候选偏置参数并收紧逐起点幅值区间，在每个采样时刻利用传播后的估计偏差投影下界计算输出修正量。名义滤波器及下一拍共享预测中心仍按原递推式计算。

两个系统各进行3000次仿真。双容过程在正、负向大偏置下的平均有效补偿步数分别由HS的{tank_pos_hs}和{tank_neg_hs}步增至{tank_pos_fi}和{tank_neg_fi}步，为HS的{positive_ratio}和{negative_ratio}倍。弱不稳定系统在早、晚期大偏置下分别由{early_hs}和{late_hs}步增至{early_fi}和{late_fi}步，为HS的{early_ratio}和{late_ratio}倍。1200次正常仿真未发生误补偿，4000次大、中偏置攻击均未出现单步或累计条件MSE恶化，全部6000次仿真中，真参数始终满足传播约束（相容参数集均覆盖真参数）。双容算例的向量化双精度实现运行608步平均耗时{fast_ms:.2f} ms，更新时刻平均{fast_tank_update_ms:.2f} ms。后续将研究时变偏置下的同时覆盖与补偿机制，以及触发前攻击和闭环反馈耦合。
"""

    text = replace_block(text, "### 4.1　", "### 4.2　", section_41)
    text = replace_block(text, "### 4.2　", "## 5　", section_42)
    text = replace_block(text, "## 5　", "## 参考文献", ending)

    abstract = (
        "针对单传感器随机事件触发远程状态估计中发送判决后注入的起点和幅值未知的恒定偏置，提出基于幅值区间传播的输出端补偿方法（FI）。"
        "根据接收量测与可信事件信息构造相容参数集，建立估计偏差对偏置幅值的线性响应。预设更新时刻按投影约束收紧各候选起点的幅值区间，每个采样时刻按传播所得投影下界计算限幅修正量。"
        "在相容参数集同时覆盖真参数的条件下，非零修正严格降低当前加权条件均方估计误差（MSE）。"
        f"两个算例各进行3000次仿真。与半空间消融设置相比，双容液位过程在正、负向大偏置下的平均有效补偿步数分别由{tank_pos_hs}和{tank_neg_hs}步增至{tank_pos_fi}和{tank_neg_fi}步，"
        f"弱不稳定二维系统在早、晚期大偏置下分别由{early_hs}和{late_hs}步增至{early_fi}和{late_fi}步。"
        "两算例均无需离线正常样本标定阈值，合计1200次正常工况未出现误补偿，4000次大、中偏置攻击未出现单步或累计条件MSE恶化。"
        f"双容算例的向量化双精度实现运行608步平均耗时{fast_ms:.2f} ms（更新拍{fast_tank_update_ms:.2f} ms）。"
    )
    text, abstract_replacements = re.subn(
        r"(?m)^\*\*摘要：\*\*.*$",
        "**摘要：**　" + abstract,
        text,
        count=1,
    )
    if abstract_replacements != 1:
        raise ValueError("Could not update the Chinese abstract uniquely.")

    english_abstract = (
        "An interval-propagation method (FI) compensates for post-trigger constant bias with unknown onset and amplitude "
        "in single-sensor stochastic event-triggered remote state estimation. Received measurements and trusted event "
        "information define a compatible parameter set, and estimation bias varies linearly with the injected amplitude. "
        "Directional constraints tighten onset-specific amplitude intervals at prescribed updates. The propagated projection "
        "bound determines the output-limited correction at each sample. On the simultaneous coverage event, each nonzero "
        "correction strictly reduces the current weighted conditional mean-square error (MSE). "
        "Each system is evaluated in 3,000 simulations. Compared with the half-space ablation, mean effective compensation "
        f"steps increase from {tank_pos_hs}/{tank_neg_hs} to {tank_pos_fi}/{tank_neg_fi} for positive/negative large biases "
        f"in the two-tank process and from {early_hs}/{late_hs} to {early_fi}/{late_fi} for early/late large biases in the "
        "weakly unstable two-dimensional system. Across both systems, no offline attack-free threshold calibration is "
        "required, no false compensation occurs in 1,200 nominal runs, and no single-step or cumulative conditional MSE "
        "degradation occurs in 4,000 large- and medium-bias attacks. "
        f"On the two-tank process, a vectorized double-precision implementation averages {fast_ms:.2f} ms per 608-step run "
        f"({fast_tank_update_ms:.2f} ms per update)."
    )
    abstract_match = re.search(r"(?s)(\*\*Abstract:\*\*\s*).*?(?=\n\n\*\*Key words:\*\*)", text)
    if abstract_match is None:
        raise ValueError("The English abstract block could not be located.")
    text = text[:abstract_match.start()] + abstract_match.group(1) + english_abstract + text[abstract_match.end():]
    text = text.replace("constant bias; magnitude interval;", "bias attack; fixed magnitude interval;")
    return text


def refine_manuscript(text: str) -> str:
    text = text.replace(
        r"**引理1**　在给定历史观测信息 $\mathcal H_{t-1}$ 和当前时刻已知参考偏移 $r_t$ 的条件下，固定真参数 $\theta=(k,b)$。令 $\xi_t^\theta=\boldsymbol{C}(\boldsymbol{\mu}_t^{\theta,-}-\boldsymbol{m}_t^-)$、$\beta_{k,t}=b\mathbf{1}_{\{t\geqslant k\}}$，并记",
        r"**引理1**　在给定历史观测信息 $\mathcal H_{t-1}$ 和当前时刻已知参考偏移 $r_t$ 的条件下，固定真参数 $\theta=(k,b)$。其中 $\boldsymbol{\mu}_t^{\theta,-}$ 为先验条件状态均值。令 $\xi_t^\theta=\boldsymbol{C}(\boldsymbol{\mu}_t^{\theta,-}-\boldsymbol{m}_t^-)$、$\beta_{k,t}=b\mathbf{1}_{\{t\geqslant k\}}$，并记",
    )
    section_21 = r"""### 2.1　事件条件分布与线性偏置响应

本节先建立观测信息的条件概率模型，再给出偏置在滤波误差中的线性响应。

在给定历史观测信息 $\mathcal H_{t-1}$ 和参考偏移 $r_t$ 时，固定真参数 $\theta=(k,b)$。记
$$
\begin{aligned}
\xi_t^\theta&=\boldsymbol C(\boldsymbol\mu_t^{\theta,-}-\boldsymbol m_t^-),\qquad
\beta_{k,t}=b\mathbf 1_{\{t\geqslant k\}},\\
S_t&=\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R,\qquad
\nu_t=z_t-\boldsymbol C\boldsymbol m_t^-.
\end{aligned}
$$
其中，$\boldsymbol\mu_t^{\theta,-}$ 为先验条件状态均值，$\xi_t^\theta$ 为先验量测预测偏移，$\beta_{k,t}$ 为当前偏置，$S_t$ 为新息方差，$\nu_t$ 为仅在发送时定义的名义新息；$\phi_{S_t}$ 表示方差为 $S_t$ 的零均值高斯密度。定义滤波误差转移矩阵 $\boldsymbol F_t=(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)\boldsymbol A$，并令单位偏置响应满足
$$
\boldsymbol H_{k,-1}=\boldsymbol 0,\qquad
\boldsymbol H_{k,t}=\boldsymbol F_t\boldsymbol H_{k,t-1}
 +\gamma_t\boldsymbol K_{1,t}\mathbf 1_{\{t\geqslant k\}}.
$$

**引理1（事件条件分布与偏置响应解耦）**　在假设1–2下，发送量测与静默事件的混合条件分布满足式（4），且名义估计偏差满足式（5）–（6）：
$$
\begin{aligned}
p_{\theta,t}(1,\nu_t)
 &=\phi_{S_t}(\nu_t-\beta_{k,t}-\xi_t^\theta)\\
 &\quad{}\times g(\nu_t-\beta_{k,t}-r_t),\\
p_{\theta,t}(0)
 &=(1+ZS_t)^{-1/2}\\
 &\quad{}\times\exp\!\left[-\frac{(\xi_t^\theta-r_t)^2}{2(S_t+Z^{-1})}\right].
\end{aligned}\tag{4}
$$
$$
\boldsymbol\delta_t^+=\boldsymbol F_t\boldsymbol\delta_{t-1}^+
+\gamma_t\boldsymbol K_{1,t}b\mathbf 1_{\{t\geqslant k\}}.\tag{5}
$$
$$
\boldsymbol\delta_t^+=b\boldsymbol H_{k,t}.\tag{6}
$$

**证明**　发送分支给定量测后，触发因子在贝叶斯后验中消去，条件状态更新仍为方差 $R$ 的高斯量测更新。静默分支令 $e_t=y_t-\boldsymbol C\boldsymbol m_t^-\sim\mathcal N(\xi_t^\theta,S_t)$，则静默概率为$\mathrm E[\exp(-Z(e_t-r_t)^2/2)]$。对该高斯积分可得式（4）第二行，其中参考偏移$r_t$通过$(\xi_t^\theta-r_t)^2$进入概率表达式；该分支等价于以共享中心$c_t$为虚拟量测、噪声方差为$R+Z^{-1}$的高斯更新[1]。发送与静默更新使用相同控制输入，作差后控制项抵消，得到式（5）；结合单位响应递推式（5a）及零初值，逐时刻归纳得到式（6）。证毕。

式（4）把发送量测与静默事件统一为观测信息的条件分布，可用于筛查攻击参数；式（5）–（6）则把未知幅值分离为单位响应的比例因子，为后续方向约束传播提供线性关系。"""
    text = replace_block(text, "### 2.1　", "### 2.2　", section_21)
    text = replace_once(
        text,
        "### 2.2　联合似然相容参数集与分段严格凹性\n\n",
        "### 2.2　联合似然相容参数集与分段严格凹性\n\n"
        "已知参数下的偏置响应由引理1给出；本节据观测记录筛选未知攻击参数。\n\n",
    )

    section_22 = r"""### 2.2　联合似然相容参数集与分段严格凹性

第2.1节刻画了已知攻击参数下的条件分布与偏差响应。本节进一步从实际通信记录构造相容参数集，并说明其中哪些偏差投影可以认证。

令 $O_t$ 表示第 $t$ 时刻的观测信息，即静默分支的事件位，或发送分支的事件位与接收量测。由式（4），给定攻击参数 $\theta=(k,b)$ 的条件密度为 $p_{\theta,t}(O_t\mid\mathcal H_{t-1},r_t)$。历史观测序列的联合密度为
$$
p_\theta^{(t)}(O_{0:t})=\prod_{s=0}^t p_{\theta,s}(O_s\mid\mathcal H_{s-1},r_s).
$$
取对每个历史满足条件归一化的因果参考预测密度 $q_t(O_t\mid\mathcal H_{t-1},r_t)$，其中静默概率与发送条件密度积分之和为1。记 $q^{(t)}=\prod_{s=0}^t q_s$，并定义
$$
\mathcal C_t(\varepsilon)=\left\{\theta\in\Theta:
p_\theta^{(t)}\geqslant\varepsilon q^{(t)}\right\}.\tag{7}
$$
以名义无攻击模型联合密度 $p_0^{(t)}>0$ 为基准，记 $\ell_t(\theta)=\ln(p_\theta^{(t)}/p_0^{(t)})$。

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

引理2给出预设更新时刻集合上的同时覆盖性，因果参考预测密度 $q_t$ 的递推构造见本节末尾注1。

相容集边界含有触发概率引入的非凸对数项，不能直接用于滤波误差动态递推。实现中先在候选起点和幅值网格上选择似然得分最高的参数 $(\hat k,\hat b)$，并以偏差响应 $\hat{\boldsymbol\delta}_\tau=\hat b\boldsymbol H_{\hat k,\tau}$ 提出候选方向；若该向量非零，则按无穷范数归一化得到 $\boldsymbol d_\tau$。候选方向本身不构成保证，保证来自随后对连续幅值范围的检验。对非零方向依次检验 $\zeta_\tau\in\{0.025,0.05,0.10\}\|\boldsymbol d_\tau\|_1$，取通过检验的最大阈值。记 $s_{k,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol H_{k,\tau}$，定义低投影参数集
$$
\mathcal B_\tau(\boldsymbol d_\tau,\zeta_\tau)=
\{\theta=(k,b)\in\Theta:bs_{k,\tau}<\zeta_\tau\}.
$$
无攻击假设与未来起点 $k>\tau$ 的单位响应均为零，故均属于 $\mathcal B_\tau$。记式（7）对应的相容性检验阈值为 $T_\tau=\ln(q^{(\tau)}/p_0^{(\tau)})+\ln\varepsilon$。方向检验须验证每个低投影幅值区间上的对数似然比上确界严格低于 $T_\tau$。

**性质1（对数似然的分段严格凹性）**　固定候选起点 $k$ 后，若从该起点至当前时刻至少发生一次发送，则累计对数似然在触发似然奇异点切分所得的每个开子区间上严格凹。若起点之后没有发送，则似然与偏置幅值 $b$ 无关，且单位响应为零。

**证明**　固定起点后，候选滤波均值与量测偏移关于 $b$ 呈仿射关系，故发送、静默分支的高斯对数似然项均为凹二次函数。每个受攻击发送时刻还包含触发项
$$
\ln\left[1-\exp\left(-\frac Z2(\nu_s-r_s-b)^2\right)\right],
$$
其在 $b=\nu_s-r_s$ 处趋于 $-\infty$。令 $\chi_s=Z(\nu_s-r_s-b)^2/2>0$，则 $\chi_s''=Z$、$(\chi_s')^2=2Z\chi_s$，触发项关于 $b$ 的二阶导数为
$$
Z\,\frac{e^{\chi_s}(1-2\chi_s)-1}{(e^{\chi_s}-1)^2}.
$$
令 $\psi(\chi)=e^\chi(1-2\chi)-1$，有 $\psi(0)=0$ 及 $\psi'(\chi)=-e^\chi(1+2\chi)<0$（$\chi>0$），故 $\psi(\chi_s)<0$，触发项严格凹。若起点后没有发送，则无偏置注入滤波状态，$\boldsymbol H_{k,s}=\boldsymbol 0$ 且 $\xi_s^\theta=0$，发送与静默似然均与 $b$ 无关。证毕。

各开子区间上的上确界可由端点单侧极限与可能存在的唯一内点驻点计算。连续幅值检验通过时，以下三行分别给出保留条件、低投影参数的排除条件及其推论。
$$
\begin{aligned}
(k,b)\in\mathcal C_\tau(\varepsilon)&\Longrightarrow \ell_\tau(k,b)\geqslant T_\tau,\\
bs_{k,\tau}<\zeta_\tau&\Longrightarrow \ell_\tau(k,b)<T_\tau,\\
(k,b)\in\mathcal C_\tau(\varepsilon)&\Longrightarrow bs_{k,\tau}\geqslant\zeta_\tau.
\end{aligned}
$$
接受该方向还要求相容参数集非空。在引理2的同时覆盖条件下，真参数属于该集合，故
$$
\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\delta_\tau^+\geqslant\zeta_\tau.
$$
多档阈值检验只是对同一相容参数集的确定性检验，在引理2的同时覆盖条件下不额外消耗显著性水平 $\varepsilon$。若连续区间上界检验未能排除全部低投影参数，则本次未能认证新方向，不采纳该方向与相应区间收紧，已有约束仍继续传播。

**注1（参考预测密度的递推构造）**　类似于多模型滤波的混合预测思想，将若干固定偏置参考模型按递减权重因果混合，可逐步递推构造条件归一化的参考预测密度。本文采用起点 $k=0$ 的固定幅值条件模型作为基础参考模型。令 $\omega_t=1/[(t+1)(t+2)]$、$\alpha_t=1/(t+2)$，对参考幅值 $\{b_j\}_{j=1}^{N_b}$ 定义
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
令 $q_t=p_{0,t}E_t/E_{t-1}$，其中 $E_{-1}=1$、$\alpha_{-1}=1$。各参考条件密度均满足条件归一化，且 $\alpha_{t-1}-\alpha_t=\omega_t$，故每步参考预测密度满足条件归一化。"""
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

首先考察状态空间半空间传播方法（HS）。令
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

    section_32 = r"""### 3.2　幅值区间传播的投影下界

沿用式（10）的投影下界。记区间 $(\tau,t]$ 内单位偏置响应产生的累计投影增量为
$$
G_{\tau,t}=\sum_{i=\tau+1}^t h_i,\qquad
h_i=\gamma_i\boldsymbol d_i^{\mathsf T}\boldsymbol W\boldsymbol K_{1,i}.\tag{11}
$$
定义各保留起点下界的最小保留比例为
$$
\rho_{\tau,t}=\min_{k\in\mathcal K_\tau}\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right).\tag{12}
$$

**定理1**　设 $\mathcal K_\tau$ 非空，且各保留区间内的幅值满足 $bs_{k,\tau}\geqslant\zeta_\tau>0$。若 $\rho_{\tau,t}>0$，则FI的偏差投影下界满足
$$
\underline\zeta_t(\boldsymbol d_t)\geqslant\zeta_\tau\rho_{\tau,t}>0.
$$

**证明**　对固定候选起点 $k$，单位响应递推展开为
$$
\boldsymbol H_{k,t}=\boldsymbol\Phi_{t,\tau}\boldsymbol H_{k,\tau}
+\sum_{i=\tau+1}^t\gamma_i\boldsymbol\Phi_{t,i}\boldsymbol K_{1,i}.
$$
左乘伴随方向并乘以该起点共用的幅值 $b$，得
$$
\begin{aligned}
\boldsymbol d_t^{\mathsf T}\boldsymbol W(b\boldsymbol H_{k,t})
&=b(s_{k,\tau}+G_{\tau,t})\\
&=(bs_{k,\tau})\left(1+\frac{G_{\tau,t}}{s_{k,\tau}}\right).
\end{aligned}
$$
由幅值区间约束及 $\rho_{\tau,t}>0$，对全部保留起点取最小值即得结论。证毕。

**推论1（同向发送）**　若 $G_{\tau,t}$ 与所有 $s_{k,\tau}$ 同号，则 $\rho_{\tau,t}\geqslant1$，投影下界不低于 $\zeta_\tau$。若对所有 $k\in\mathcal K_\tau$ 均有 $G_{\tau,t}/s_{k,\tau}>0$，则时刻 $t$ 的投影下界严格大于 $\zeta_\tau$。

**证明**　此时各保留起点的比例因子不小于1，且在后一条件下均严格大于1。证毕。

该结论适用于一次方向认证后仍被保留的幅值区间；后续更新可收紧区间并增添新方向。"""
    text = replace_block(text, "### 3.2　", "### 3.3　", section_32)

    section_33 = r"""### 3.3　单步安全补偿律与算法实现

第3.2节得到的投影下界可逐时刻传播。本节据此确定补偿步长，给出单步安全补偿律。

记 $D_t=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol d_t$。

**定理2**　若方向 $\boldsymbol d_t$ 对所有相容参数均满足 $\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol\delta_t^+\geqslant\underline\zeta_t(\boldsymbol d_t)>0$，取 $\boldsymbol a_t=\lambda\boldsymbol d_t$，其中
$$
\lambda=\min\left\{
\frac{\underline\zeta_t(\boldsymbol d_t)}{D_t},
\frac{a_{\max}}{\|\boldsymbol d_t\|_1}
\right\},\qquad a_{\max}>0.\tag{13}
$$
则 $\|\boldsymbol a_t\|_1\leqslant a_{\max}$，且在相容参数集同时覆盖真参数的条件下
$$
\Delta_t(\boldsymbol a_t\mid\theta)\geqslant
\boldsymbol a_t^{\mathsf T}\boldsymbol W\boldsymbol a_t>0,
$$
即当前时刻条件均方误差严格下降。

**证明**　式（13）给出 $\lambda\|\boldsymbol d_t\|_1\leqslant a_{\max}$ 和 $0<\lambda D_t\leqslant\underline\zeta_t(\boldsymbol d_t)$。由式（3）和方向约束，
$$
\begin{aligned}
\Delta_t(\boldsymbol a_t\mid\theta)
&\geqslant\lambda\bigl(2\underline\zeta_t(\boldsymbol d_t)-\lambda D_t\bigr)\\
&\geqslant\lambda^2D_t=\boldsymbol a_t^{\mathsf T}\boldsymbol W\boldsymbol a_t>0.
\end{aligned}
$$
证毕。

对给定步长，记二次改善下界为 $\underline\Delta_t(\lambda)=2\lambda\underline\zeta_t(\boldsymbol d_t)-\lambda^2D_t$。

**推论2（静默期下界演化）**　若 $(\tau,t]$ 内无发送、沿用未经缩放的伴随方向且输出限幅未激活，则
$$
\underline\zeta_t(\boldsymbol d_t)\geqslant\zeta_\tau,\qquad
\underline\Delta_t(\lambda_t)=\frac{\underline\zeta_t(\boldsymbol d_t)^2}{D_t}
\geqslant\frac{\zeta_\tau^2}{D_t},
$$
其中 $\lambda_t=\underline\zeta_t(\boldsymbol d_t)/D_t$。

**证明**　静默时 $h_i=0$，故 $G_{\tau,t}=0$、$\rho_{\tau,t}=1$，伴随投影保持不变，式（10）给出的下界不小于 $\zeta_\tau$。结合定理2在未触及输出限幅时的步长表达式即得结论。证毕。

静默期间，若未限幅且滤波误差动态使 $D_t$ 增大，则上述方向约束所给的改善下界随 $1/D_t$ 下降。若输出限幅激活，则按实际步长计算二次下界。

算法1给出逐时刻计算次序。集合仅在预设更新时刻重新检验，其余滤波量和方向约束逐步递推。

在同一方向认证与输出限幅框架下，若在状态空间对每次发送独立取先验区间内的最不利幅值，可得半空间传播备选下界 $\underline{\zeta}_t^{\mathrm{HS}}=\zeta_\tau+\sum_{i=\tau+1}^t\min\{lh_i,uh_i\}$。为兼顾数值稳健性并与第4.1节消融设置采用同一实现口径，算法1步骤5复核区间候选与半空间备选的条件MSE改善下界并择优输出。

**算法1　恒定偏置的幅值区间补偿**
**Algorithm 1　Bias compensation via interval propagation**

**输入**　可信观测信息、偏置先验区间、显著性水平 $\varepsilon\in(0,1)$ 及输出幅值上限 $a_{\max}$。

1. 对 $t=0,1,\ldots$，更新名义估计和协方差，并按第2.1节单位响应递推式更新各起点响应。
2. 按第3.1节伴随关系传播已有方向；若按正标量缩放方向，则同步缩放相应投影约束。
3. 仅在 $t\in\mathcal T_q$ 时按第2.2节检验新方向。检验通过后收紧幅值区间并保留新方向。本次未获得新方向时，已有约束仍参与当前时刻的补偿计算。
4. 按式（10）计算各方向投影下界，对正下界的方向按式（13）生成限幅补偿并计算其二次改善下界；选择已验证下界最大的FI候选，否则取 $\boldsymbol a_t=\boldsymbol 0$。
5. 在区间候选与半空间备选动作中，取已验证条件MSE改善下界较大者对应的修正量。若各候选均未获得正改善下界，取 $\boldsymbol a_t=\boldsymbol 0$，输出名义估计。

**输出**　补偿估计 $\boldsymbol m_t^R=\boldsymbol m_t^M-\boldsymbol a_t$。

**在线计算复杂度**　令 $\mathcal K_t$ 为当前活跃起点集合。非集合更新时刻的单位响应、方向传播和端点比较，在稠密矩阵实现下每步计算量为 $O(|\mathcal K_t|n^2+n^3)$。固定一个起点时，$N_{\mathrm{tx}}$ 次发送至多将先验区间划分为 $N_{\mathrm{tx}}+1$ 个开区间；总体更新耗时还取决于候选起点数、检验方向数及各段上界求解。若采用有限滑动检测窗口控制活跃起点数，需将滑出窗口的历史起点影响折算入边界余量，相关扩展留待后续研究。"""
    text = replace_block(text, "### 3.3　", "## 4　", section_33)

    literature = """针对网络化状态估计中的数据篡改威胁，已有研究首先分析攻击的隐蔽条件与检测方法。王彩云和李芳菲[6]在 KL 散度约束下研究最优线性欺诈攻击，陈佳玲和杨文[7]将物理水印与残差检验用于参数不确定电力系统。针对随机事件触发调度，Shang 等[8]、Guo 等[9]和 Song 等[10]分别分析隐蔽攻击及其对估计性能的影响；Deng 等[11]与 Xu 等[12]研究了非高斯调度器攻击和调度器指向型虚假数据注入。Zhang 等[13]进一步讨论随机隐蔽攻击下的短期优化与长期收敛，Shang 等[14]则利用单维加密增强主动辨识能力。\n\n当偏置已进入滤波器并造成估计偏差累积时，仅检测异常不能消除既有误差。Friedland[15]通过两级递归滤波分离状态动态与恒定偏置响应；Li 等[16–19]围绕二值新息、量化观测、传输调度及马尔可夫篡改攻击研究辨识与补偿，Liu 等[20]则面向二值切换传感器提出一体化估计方法。分布式偏置抑制[21]、时空信息完整性估计[22]、间歇认证[23]、受约束估计[24]、分布式集合成员融合[25]和残差交换[26]利用多节点观测、可信认证或集合约束提供安全估计。上述方法分别从检测、辨识和空间冗余出发，但单传感器稀疏触发条件下可直接利用的独立观测较少，攻击起点和幅值又未知，补偿决策仍需面对逐时刻风险约束。"""
    old_literature_start = "针对网络化状态估计中的数据篡改威胁，现有研究已从攻击隐蔽性分析"
    old_literature_end = "分别依托多节点空间冗余、可信认证时段或分布级集合约束抑制了攻击误差。"
    start = text.index(old_literature_start)
    end = text.index(old_literature_end, start) + len(old_literature_end)
    text = text[:start] + literature + text[end:]

    gap = """有限通信记录可能同时与多个攻击起点和偏置幅值相容，而这些参数对应的当前估计偏差并不相同。若只按一个候选参数修正输出，其余仍与历史相容的参数可能导致过补偿。因而，接收端需要回答两个问题：现有记录能否支持同一个输出修正；在两次参数集合更新之间，该修正依据什么信息逐拍调整？

时间一致置信序列[27]可控制真参数在多个预设更新时刻被误排除的概率，并可将相容参数集转化为估计偏差的投影约束。然而，若每次发送都独立放宽恒定偏置幅值，跨发送时刻本不可能同时出现的反号组合也会进入最坏情形，投影下界可能因此过早失去正值。

本文提出一种基于恒定偏置幅值区间传播的输出端补偿方法。该方法在集合更新时刻将经检验的偏差投影约束反演为逐起点幅值区间，在每个采样时刻用伴随方向传播约束并计算可保证的投影下界，再据此确定满足限幅要求的输出修正量。名义滤波器及触发机制保持原递推，修正量仅作用于远程估计输出。"""
    old_gap_start = "尽管上述研究取得了重要进展，但在缺乏空间冗余的单传感器事件触发远程估计场景下"
    old_gap_end = "沿已验证方向施加输出限幅补偿。"
    start = text.index(old_gap_start)
    end = text.index(old_gap_end, start) + len(old_gap_end)
    text = text[:start] + gap + text[end:]
    intro_start = text.index("随着化工过程监控")
    intro_end = text.index(literature, intro_start)
    introduction = """工业信息物理系统（CPS）将现场感知、网络通信、计算与控制紧密结合，广泛应用于流程工业监控、能源系统和无人平台。远程状态估计器汇集传感器量测，为状态监测、故障诊断及上层控制提供信息；但在无线网络和边缘—远程协同架构中，通信带宽、能耗与时延均受约束，周期上传全部量测并不经济。随机事件触发机制依据量测相对共享预测中心的偏差决定发送时机，可减少冗余通信，并在适当的概率模型下维持条件高斯估计结构[1]。吴寒等[2]进一步利用新息统计特性设计反馈量化编码，以协调估计精度与通信负载。

事件触发远程估计的安全性还取决于量测从传感端到接收端的传输过程。确定性阈值触发时，静默事件往往对应截断后验；Han 等[1]采用高斯型触发概率，使静默可等价为以共享预测中心为虚拟量测的高斯更新。相关框架已拓展至多传感器顺序随机触发[3]、带量化新息的非线性估计[4]以及依托后验信息的发送调度[5]。在采集与转发分离的工业无线链路中，传感器可先依据原始量测完成触发判决，并通过认证保护事件位、时序及共享预测中心；然而，触发后已发送的量测仍可能在上行转发环节遭受偏置注入。接收端因此需要联合利用可信静默事件与可能受污染的发送量测，在攻击起点和幅值未知时判断能否安全修正当前估计。

"""
    text = text[:intro_start] + introduction + text[intro_end:]

    return text


def main():
    s = SRC.read_text(encoding="utf8")
    s = replace_once(
        s,
        "# 基于幅值区间的事件触发偏置补偿方法",
        "# 随机事件触发远程状态估计中的恒定偏置补偿",
    )
    ref0 = s.index("## 参考文献")
    ref1 = s.index(SOURCE_ENGLISH_TITLE)
    refs = s[ref0:ref1]
    s = s.replace("submission_evidence/v12_figures/", "submission_evidence/final_figures/")
    s = s.replace(SOURCE_ENGLISH_TITLE, ENGLISH_TITLE)
    s = s.replace("补偿仅作用于估计输出。", "补偿估计用于远程状态监测。", 1)

    s = s.replace(
        r"\bar z_t&=\gamma_t z_t+(1-\gamma_t)c_t",
        r"\bar z_t&=\begin{cases}z_t,&\gamma_t=1,\\c_t,&\gamma_t=0.\end{cases}",
    )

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
            lines[i] = r"5. 为减轻长时域浮点舍入造成区间下界微小偏低的影响，在区间候选补偿量与半空间备选补偿量中取已验证条件MSE改善下界较大者，给出补偿估计 $\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$。"
            break
    s = "\n".join(lines)

    assumption_2 = r"""**假设2**　发送事件 $\gamma_t$ 在偏置注入前，由未受攻击的当前量测按式（2）产生。事件位、触发中心、时钟及记录顺序可由通信接口核验，且上行数据帧可靠到达。$\gamma_t=0$ 表示传感端报告的可信静默事件。攻击从未知时刻 $k$ 开始，仅在 $\gamma_t=1$ 时向上行量测注入同一未知恒定偏置 $b\in[l,u]$，其中 $l\leqslant0\leqslant u$。

本文采用双侧对称先验 $[-b_{\max},b_{\max}]$ 或单侧先验 $[0,b_{\max}]$。"""
    s = replace_block(s, "**假设2**", "补偿器读取历史观测信息", assumption_2)
    s = s.replace(
        "补偿器读取历史观测信息",
        "接收端每个采样时刻输出 $\\boldsymbol m_t^R=\\boldsymbol m_t^M-\\boldsymbol a_t$。其中 $\\boldsymbol a_t$ 修正当前状态估计；名义滤波器及下一拍共享预测中心仍按原递推式计算。补偿器读取历史观测信息",
        1,
    )
    s = s.replace(
        "本文的设计目标是仅依据历史观测信息",
        "本文所称安全补偿是指：在相容参数集同时覆盖真参数的条件下，非零输出修正使当前加权条件均方估计误差严格下降；未能认证正改善下界时取零修正并保持名义估计风险。本文的设计目标是仅依据历史观测信息",
        1,
    )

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
        "首先考察状态空间半空间传播方法（HS）": "首先考察状态空间半空间传播方法（HS）",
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
    s = s.replace("Fixed-Interval Propagation, FI", "Fixed Magnitude-Interval Propagation, FI")
    s = s.replace("Fixed-interval bias compensation", "Fixed magnitude-interval bias compensation")
    s = s.replace("固定区间平滑", "固定幅值区间传播")
    s = s.replace("在真参数属于相容参数集的同时覆盖事件上", "在相容参数集同时覆盖真参数的条件下")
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
    s = re.sub(
        r"(?m)^\*\*假设1\*\*　.*$",
        lambda _: r"**假设1**　初态 $\boldsymbol x_0\sim\mathcal N(\boldsymbol m_0,\boldsymbol P_0)$。过程噪声 $\boldsymbol w_t\sim\mathcal N(\boldsymbol 0,\boldsymbol Q)$ 与量测噪声 $v_t\sim\mathcal N(0,R)$ 为相互独立的零均值高斯白噪声序列，且均独立于初态及触发随机数。设 $\boldsymbol P_0\succ0$、$\boldsymbol Q\succeq0$、$R>0$，且系统 $(\boldsymbol A,\boldsymbol C)$ 可观。",
        s,
        count=1,
    )
    s = replace_once(s, "两种输出所对应估计误差的条件协方差同为", "由引理1证明中的条件高斯更新关系可知，两种输出所对应估计误差的条件协方差同为")
    s = replace_once(
        s,
        r"$\boldsymbol{\delta}_t^+-\boldsymbol{a}_t$ 由历史观测信息 $\mathcal H_t$ 唯一确定",
        r"对给定的真实参数 $\theta$，$\boldsymbol{\delta}_t^+-\boldsymbol{a}_t$ 是历史观测信息 $\mathcal H_t$ 的函数",
    )
    s = s.replace("方法将可信历史", "该方法将可信历史")
    s = s.replace("偏置先验可取双侧区间", "偏置先验可取双侧对称区间")
    s = s.replace("Fixed-Interval Propagation, FI", "Fixed Magnitude-Interval Propagation, FI")
    post_refinement_terms = {
        "闭环状态转移矩阵": "滤波误差转移矩阵",
        "发送和静默记录": "发送量测与静默事件",
        "发送与静默记录": "发送量测与静默事件",
        "观测记录": "观测信息",
        "可见记录": "可见观测",
        "低投影危险参数集": "低投影参数集",
        "首先考察状态空间半空间传播方法（HS）": "首先考察状态空间半空间传播方法（HS）",
        "配方得": "经配方法整理得",
        "旧方向": "既有方向",
        "旧约束": "既有约束",
        "共同覆盖事件": "同时覆盖事件",
        "无攻击标称模型": "名义无攻击模型",
        "标称模型": "名义模型",
        "时空信息完整性估计[22]": "依托时空相关信息的完整性估计[22]",
        "真实参数在多次检查中被排除的概率": "真实参数在多个预设更新时刻被误排除的概率",
        "常规半空间传播（Half-Space Propagation, HS）": "同框架下的状态空间半空间传播消融基线（Half-Space Propagation, HS）",
    }
    for old, new in post_refinement_terms.items():
        s = s.replace(old, new)
    s = s.replace(
        "由定理1和定理2的二次下界表达，得到推论中的两个不等式。",
        "结合后文第3.3节定理2的二次下界表达，得到推论中的两个不等式。",
    )
    section_31 = r"""### 3.1　伴随方向与幅值区间传播

相容参数集仅在稀疏预设时刻 $\mathcal T_q$ 更新；为在两次更新之间维持逐时刻在线补偿，需将认证所得方向约束沿滤波误差动态传播。取更新时刻 $\tau\in\mathcal T_q$ 及方向约束 $\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol\delta_\tau^+\geqslant\zeta_\tau>0$。对 $j>i$ 定义滤波误差转移矩阵乘积 $\boldsymbol\Phi_{j,i}=\boldsymbol F_j\cdots\boldsymbol F_{i+1}$，并令 $\boldsymbol\Phi_{i,i}=\boldsymbol I$。当相应 $\boldsymbol F_j$ 非奇异时，对 $j\geqslant i\geqslant\tau$ 定义伴随传播方向
$$
\boldsymbol d_j=\boldsymbol W^{-1}\boldsymbol\Phi_{j,\tau}^{-\mathsf T}\boldsymbol W\boldsymbol d_\tau,
$$
于是 $\boldsymbol d_j^{\mathsf T}\boldsymbol W\boldsymbol\Phi_{j,i}=\boldsymbol d_i^{\mathsf T}\boldsymbol W$，使偏差投影可沿时间递推。

**注2（伴随传播的可逆条件）**　由矩阵行列式引理，
$$
\det(\boldsymbol I-\boldsymbol K_{\gamma_t,t}\boldsymbol C)
=\frac{R_{\gamma_t}}{\boldsymbol C\boldsymbol P_t^-\boldsymbol C^{\mathsf T}+R_{\gamma_t}}>0.
$$
故滤波误差转移矩阵 $\boldsymbol F_t$ 可逆当且仅当 $\boldsymbol A$ 可逆。第4节两个算例均满足这一条件。单位响应按第2.1节正向递推，矩阵求逆仅用于伴随方向传播。

固定幅值区间法（FI）保留每个候选起点对应的共同偏置幅值。对候选起点 $k\leqslant\tau$，令 $s_{k,\tau}=\boldsymbol d_\tau^{\mathsf T}\boldsymbol W\boldsymbol H_{k,\tau}$。首次检验前取先验区间 $I_{k,\tau^-}=[l,u]$，后续更新时刻沿用上一轮收紧后的区间。由 $bs_{k,\tau}\geqslant\zeta_\tau$ 得
$$
I_{k,\tau}=\{b\in I_{k,\tau^-}:bs_{k,\tau}\geqslant\zeta_\tau\}.\tag{9}
$$
将非空结果记为 $I_{k,\tau}=[L_{k,\tau},U_{k,\tau}]$，并仅保留对应候选起点，构成 $\mathcal K_\tau$。对 $k\in\mathcal K_\tau$，令 $q_{k,t}=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol H_{k,t}$。因 $bq_{k,t}$ 关于 $b$ 线性，区间内最小值在端点取得，故
$$
\underline\zeta_t(\boldsymbol d_t)=
\min_{k\in\mathcal K_\tau}\min\{L_{k,\tau}q_{k,t},U_{k,\tau}q_{k,t}\}.\tag{10}
$$
以单个候选起点为例，若已有约束 $0.5b\geqslant0.25$，则式（9）将先验 $[-1,1]$ 收紧为 $[0.5,1]$。后续某拍的单位响应投影若为 $1.5$，式（10）直接沿用区间下端，得到偏差投影下界 $0.5\times1.5=0.75$。

对 $k\leqslant\tau<t$，令 $h_t=\gamma_t\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol K_{1,t}$。沿未经缩放的伴随方向，由单位偏置响应递推式可得
$$
\begin{aligned}
q_{k,t}&=\boldsymbol d_t^{\mathsf T}\boldsymbol W\boldsymbol F_t\boldsymbol H_{k,t-1}+h_t\\
&=\boldsymbol d_{t-1}^{\mathsf T}\boldsymbol W\boldsymbol H_{k,t-1}+h_t=q_{k,t-1}+h_t.
\end{aligned}
$$
静默时，旧响应的加权投影保持不变。发送时，当拍滤波增益决定新增投影。即使投影保持不变，方向的加权平方范数仍可能变化，修正量因此需要逐拍重算。方向乘以正标量时，其投影约束与下界同步缩放。多轮更新中，新认证方向可与既有有效方向并行传播，逐时刻择优取用。"""
    s = replace_block(s, "### 3.1　", "### 3.2　", section_31)
    s = apply_large_sample_results(s)
    s = re.sub(r"该算例的区间认证Python原型在100条分层代表轨迹上的单次608步平均耗时为[^。]+。", "", s)
    s = s.replace("两种设置的达标轨迹数相同并不意味着达标的是相同轨迹，比较结果主要体现有效补偿持续时间的变化。", "完整方法在评估窗口内积累了更多有效补偿步。")
    s = s.replace("算例2聚焦在免离线阈值标定且保证零恶化的框架下，FI相对HS能否在弱不稳定系统中延长有效补偿。", "算例2考察采用单侧偏置先验时，幅值区间传播对有效补偿持续时间的贡献。")
    s = s.replace("末期有效占比指窗口最后时刻仍达到有效阈值的轨迹比例。", "末期有效轨迹指在评估窗口最后时刻仍达到有效阈值的轨迹。")
    s = s.replace("单位响应递推式（5a）", "单位偏置响应递推式")
    s = s.replace("单位偏置响应满足", "单位偏置响应递推式为")
    s = s.replace("由引理1证明中的条件高斯更新关系可知", "由第2.1节引理1的条件高斯更新性质可知")
    s = s.replace("利用可信发送量测与静默事件构造相容参数集", "利用接收量测与可信静默事件构造相容参数集")
    s = s.replace("under a constant bias injected into an uplink measurement", "under a constant bias injected into uplink measurements")
    s = s.replace(
        r"并在输出端给出补偿估计 $\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$。补偿量",
        "其中静默时第三项约定为零。补偿量",
    )
    s = replace_once(
        s,
        "本文的设计目标是仅依据历史观测信息",
        "固定修正方向后，式（3）只依赖估计偏差沿该方向的加权投影。本文的设计目标是仅依据历史观测信息",
    )
    s = normalize_final_vocabulary(s)
    s = format_reference_block(s)
    original_references = re.findall(r"(?m)^\[(\d{1,2})\]\s+(.+)$", refs)
    final_reference_block = s[s.index("## 参考文献"):s.index(ENGLISH_TITLE)]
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
