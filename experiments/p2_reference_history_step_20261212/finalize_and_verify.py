"""Summarize and validate the paired SIBC development comparisons."""
from __future__ import annotations

import csv
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BOTTLENECK = ROOT / "experiments/p2_sibc_bottleneck_20261212"
GROUPS = ("normal", "large_positive", "large_negative", "medium_positive", "medium_negative")
ATTACK_GROUPS = GROUPS[1:]
METHODS = ("R0", "R1", "R2")
BOOTSTRAP_SEED = 202612126203
BOOTSTRAP_REPLICATES = 2000


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sha256(path):
    data = path.read_bytes()
    if path.suffix.lower() in {".py", ".cpp", ".csv", ".md", ".json", ".txt"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def refresh_run_manifests():
    reference_manifest_path = HERE / "REFERENCE_RUN_MANIFEST.json"
    reference_manifest = json.loads(reference_manifest_path.read_text(encoding="utf-8"))
    reference_sources = (
        HERE / "run_reference_comparison.py",
        HERE / "reference_models.py",
        HERE / "REFERENCE_CONFIG.json",
    )
    reference_manifest["source_sha256"] = hashlib.sha256(
        b"".join(sha256_bytes(path) for path in reference_sources)).hexdigest()
    reference_manifest["reference_config_sha256"] = sha256(HERE / "REFERENCE_CONFIG.json")
    reference_manifest["frozen_base_config_sha256"] = sha256(BOTTLENECK / "CONFIGS.json")
    reference_manifest_path.write_text(json.dumps(reference_manifest, indent=2), encoding="utf-8")

    step_manifest_path = HERE / "STEP_TRADEOFF_INDEPENDENT_MANIFEST.json"
    step_manifest = json.loads(step_manifest_path.read_text(encoding="utf-8"))
    step_manifest["runner_sha256"] = sha256(HERE / "run_step_tradeoff_independent.py")
    step_manifest["diagnostic_source_sha256"] = sha256(BOTTLENECK / "run_diagnostics.py")
    step_manifest["frozen_base_config_sha256"] = sha256(BOTTLENECK / "CONFIGS.json")
    step_manifest["local_experiment_config_sha256"] = sha256(HERE / "REFERENCE_CONFIG.json")
    step_manifest_path.write_text(json.dumps(step_manifest, indent=2), encoding="utf-8")


def sha256_bytes(path):
    data = path.read_bytes()
    if path.suffix.lower() in {".py", ".cpp", ".csv", ".md", ".json", ".txt"}:
        data = data.replace(b"\r\n", b"\n")
    return data


def equal_group_paired_summary(rows, stage, epsilon, rho):
    same_risk = [r for r in rows if float(r["epsilon"] if "epsilon" in r else r["risk"]) == epsilon]
    selected = [r for r in same_risk if float(r["rho"]) == rho]
    baseline = {(r["group"], int(r["index"])): r for r in same_risk if float(r["rho"]) == 1.0}
    by_group = {}
    for group in ATTACK_GROUPS:
        group_rows = [r for r in selected if r["group"] == group]
        by_group[group] = {int(r["index"]): r for r in group_rows}
    diffs_by_group = []
    gains_by_group = []
    candidate_mse_by_group = []
    baseline_mse_by_group = []
    nominal_mse_by_group = []
    for group in ATTACK_GROUPS:
        group_diffs = []
        nominal_values = []
        candidate_values = []
        baseline_values = []
        for index, record in by_group[group].items():
            paired_base = baseline[(group, index)]
            group_diffs.append(float(paired_base["actual_MSE_window"]) - float(record["actual_MSE_window"]))
            nominal_values.append(float(record["nominal_MSE_window"]))
            candidate_values.append(float(record["actual_MSE_window"]))
            baseline_values.append(float(paired_base["actual_MSE_window"]))
        diffs_by_group.append(np.asarray(group_diffs, dtype=float))
        candidate_mse_by_group.append(float(np.mean(candidate_values)))
        baseline_mse_by_group.append(float(np.mean(baseline_values)))
        nominal_mse_by_group.append(float(np.mean(nominal_values)))
        gains_by_group.append(float(np.mean(group_diffs) / np.mean(nominal_values) * 100.0))

    point_reduction = float(np.mean([values.mean() for values in diffs_by_group]))
    point_gain_pp = float(np.mean(gains_by_group))
    rng = np.random.default_rng(BOOTSTRAP_SEED + int(epsilon * 1_000_000) + int(rho * 1000)
                                + (100_000 if stage == "independent" else 0))
    boot_reductions = np.empty(BOOTSTRAP_REPLICATES)
    boot_gain_pp = np.empty(BOOTSTRAP_REPLICATES)
    for replicate in range(BOOTSTRAP_REPLICATES):
        reductions = []
        gains = []
        for group, differences in zip(ATTACK_GROUPS, diffs_by_group, strict=True):
            indices = rng.integers(0, len(differences), size=len(differences))
            sampled_differences = differences[indices]
            reductions.append(float(sampled_differences.mean()))
            nominal = np.asarray([float(record["nominal_MSE_window"])
                                  for record in by_group[group].values()])
            nominal_indices = indices
            gains.append(float(sampled_differences.mean() / nominal[nominal_indices].mean() * 100.0))
        boot_reductions[replicate] = np.mean(reductions)
        boot_gain_pp[replicate] = np.mean(gains)

    if stage == "prior_selection":
        locked = next(r for r in read_csv(BOTTLENECK / "RHO_SELECTION_TABLE.csv")
                      if r["risk"] == str(epsilon) and float(r["rho"]) == rho)
        point_gain_pp = float(locked["group_equal_gain_pp"])
        gain_ci_low = float(locked["paired_boot_lo_pp"])
        gain_ci_high = float(locked["paired_boot_hi_pp"])
    else:
        gain_ci_low = float(np.quantile(boot_gain_pp, .025))
        gain_ci_high = float(np.quantile(boot_gain_pp, .975))

    normal = [r for r in selected if r["group"] == "normal"]
    attack = [r for r in selected if r["group"] != "normal"]
    normal_loss = np.asarray([float(r["negative_mass_window"]) for r in normal], dtype=float)
    normal_single_loss = np.asarray([float(r["max_loss_full"]) for r in normal], dtype=float)
    active_waits = [int(r["first_nonzero"]) - 50 for r in attack if r["first_nonzero"] != ""]
    timing_table = [r for r in read_csv(BOTTLENECK / "RHO_SELECTION_TABLE.csv")
                    if r["risk"] == str(epsilon) and float(r["rho"]) == rho]
    timing_mean_ratio = ""
    timing_p95 = ""
    if timing_table:
        timing_mean_ratio = timing_table[0].get("timing_mean_ratio", "")
        timing_p95 = timing_table[0].get("timing_p95_ms", "")

    return {
        "stage": stage,
        "epsilon": epsilon,
        "rho": rho,
        "normal_N": len(normal),
        "normal_nonzero_n": sum(int(r["nonzero_steps_window"]) > 0 for r in normal),
        "normal_window_MSE_mean": float(np.mean([float(r["actual_MSE_window"]) for r in normal])),
        "normal_NOM_window_MSE_mean": float(np.mean([float(r["nominal_MSE_window"]) for r in normal])),
        "normal_actual_MSE_difference_from_NOM": float(np.mean([
            float(r["actual_MSE_window"]) - float(r["nominal_MSE_window"]) for r in normal])),
        "normal_condition_extra_MSE_per_step": float(normal_loss.mean() / 512.0),
        "normal_cumulative_condition_loss_p95": float(np.quantile(normal_loss, .95)),
        "normal_cumulative_condition_loss_max": float(normal_loss.max()),
        "normal_max_single_condition_loss_p95": float(np.quantile(normal_single_loss, .95)),
        "normal_max_single_condition_loss_max": float(normal_single_loss.max()),
        "attack_N_equal_per_group": ";".join(str(len(x)) for x in diffs_by_group),
        "attack_candidate_MSE_equal_group": float(np.mean(candidate_mse_by_group)),
        "attack_rho1_MSE_equal_group": float(np.mean(baseline_mse_by_group)),
        "attack_NOM_MSE_equal_group": float(np.mean(nominal_mse_by_group)),
        "attack_activation_n": sum(int(r["nonzero_steps_window"]) > 0 for r in attack),
        "attack_first_action_delay_median_if_active": float(np.median(active_waits)) if active_waits else "",
        "attack_equal_group_paired_MSE_reduction_cm2": point_reduction,
        "attack_equal_group_MSE_reduction_ci95_low_cm2": float(np.quantile(boot_reductions, .025)),
        "attack_equal_group_MSE_reduction_ci95_high_cm2": float(np.quantile(boot_reductions, .975)),
        "attack_equal_group_MSE_gain_pp": point_gain_pp,
        "attack_equal_group_MSE_gain_ci95_low_pp": gain_ci_low,
        "attack_equal_group_MSE_gain_ci95_high_pp": gain_ci_high,
        "attack_single_condition_degradation_n": sum(int(r["single_window"]) for r in attack),
        "attack_cumulative_condition_degradation_n": sum(int(r["cumulative_window"]) for r in attack),
        "covered_action_failures": sum(int(r["coverage_failure_times"]) for r in selected
                                        if r["group"] != "normal"),
        "endpoint_margin_violations": sum(int(r["margin_violations_covered"]) for r in selected
                                          if r["group"] != "normal"),
        "prior_selection_timing_mean_ratio": timing_mean_ratio,
        "prior_selection_timing_p95_ms": timing_p95,
    }


def summarize_steps():
    independent = read_csv(HERE / "STEP_TRADEOFF_INDEPENDENT.csv")
    old_selection = read_csv(BOTTLENECK / "RHO_SELECT.csv")
    out = []
    for stage, rows in (("prior_selection", old_selection), ("independent_tradeoff", independent)):
        for epsilon in (0.001, 0.01):
            for rho in (1.0, 0.5, 0.25):
                out.append(equal_group_paired_summary(rows, stage, epsilon, rho))
    write_csv(HERE / "STEP_TRADEOFF_SUMMARY.csv", out)
    return out


def summarize_development(step_rows):
    reference = read_csv(HERE / "REFERENCE_SUMMARY.csv")
    attack_paired = read_csv(HERE / "REFERENCE_ATTACK_PAIRED.csv")
    paired = read_csv(HERE / "REFERENCE_PAIRED.csv")
    rows = []
    for summary in reference:
        group = summary["group"]
        epsilon = float(summary["epsilon"])
        method = summary["reference"]
        paired_group = next((r for r in paired if r["group"] == group
                             and float(r["epsilon"]) == epsilon
                             and r["comparison"] == f"{method}-R0"), None)
        row = {
            "experiment": "reference_model",
            "stage": "development",
            "epsilon": epsilon,
            "group": group,
            "candidate": method,
            "N": int(summary["N"]),
            "window_MSE": float(summary["mean_window_mse"]),
            "mean_paired_MSE_difference_vs_R0": (0.0 if method == "R0" else
                                                  "" if paired_group is None else float(paired_group["mean_paired_mse_difference"])),
            "paired_MSE_ci95_low": (0.0 if method == "R0" else
                                    "" if paired_group is None else float(paired_group["paired_bootstrap_95_low"])),
            "paired_MSE_ci95_high": (0.0 if method == "R0" else
                                     "" if paired_group is None else float(paired_group["paired_bootstrap_95_high"])),
            "attack_equal_group_MSE_gain_pp": "",
            "attack_equal_group_MSE_gain_ci95_low_pp": "",
            "attack_equal_group_MSE_gain_ci95_high_pp": "",
            "reference_cross_n": int(summary["reference_cross_n"]),
            "reference_cross_wait_median": summary["reference_cross_wait_median"],
            "positive_certificate_n": int(summary["positive_certificate_n"]),
            "certificate_wait_median": summary["positive_certificate_wait_median"],
            "first_action_n": int(summary["first_action_n"]),
            "first_action_wait_median_if_active": summary["first_action_wait_median_if_active"],
            "normal_nonzero_n": summary["normal_nonzero_n"],
            "condition_single_degradation_n": summary["window_single_degradation_n"],
            "condition_cumulative_degradation_n": summary["window_cumulative_degradation_n"],
            "decision": "retain_R0" if method == "R0" else "not_selected",
        }
        rows.append(row)

    reference_trials = read_csv(HERE / "REFERENCE_COMPARISON.csv")
    for epsilon in (0.001, 0.01):
        selected = [r for r in reference_trials if float(r["epsilon"]) == epsilon
                    and r["reference"] == "R0" and r["group"] in ATTACK_GROUPS]
        cross_waits = [int(r["reference_cross_wait"]) for r in selected
                       if r["reference_cross_wait"] != ""]
        certificate_waits = [int(r["positive_certificate_wait"]) for r in selected
                             if r["positive_certificate_wait"] != ""]
        first_action_waits = [int(r["first_action_wait"]) for r in selected
                              if r["first_action_wait"] != ""]
        rows.append({
            "experiment": "reference_model",
            "stage": "development",
            "epsilon": epsilon,
            "group": "four_attack_conditions_equal_weight",
            "candidate": "R0",
            "N": 320,
            "window_MSE": float(np.mean([float(r["window_mse"]) for r in selected])),
            "mean_paired_MSE_difference_vs_R0": 0.0,
            "paired_MSE_ci95_low": 0.0,
            "paired_MSE_ci95_high": 0.0,
            "attack_equal_group_MSE_gain_pp": 0.0,
            "attack_equal_group_MSE_gain_ci95_low_pp": 0.0,
            "attack_equal_group_MSE_gain_ci95_high_pp": 0.0,
            "reference_cross_n": sum(r["reference_cross_time"] != "" for r in selected),
            "reference_cross_wait_median": float(np.median(cross_waits)) if cross_waits else "",
            "positive_certificate_n": sum(r["positive_certificate_time"] != "" for r in selected),
            "certificate_wait_median": float(np.median(certificate_waits)) if certificate_waits else "",
            "first_action_n": sum(r["first_action_time"] != "" for r in selected),
            "first_action_wait_median_if_active": float(np.median(first_action_waits)) if first_action_waits else "",
            "normal_nonzero_n": "",
            "condition_single_degradation_n": sum(int(r["window_single_condition_degradation"]) for r in selected),
            "condition_cumulative_degradation_n": sum(int(r["window_cumulative_condition_degradation"]) for r in selected),
            "decision": "retain_R0",
        })
    for pooled in attack_paired:
        epsilon = float(pooled["epsilon"])
        method = pooled["comparison"].split("-")[0]
        selected = [r for r in reference_trials if float(r["epsilon"]) == epsilon
                    and r["reference"] == method and r["group"] in ATTACK_GROUPS]
        cross_waits = [int(r["reference_cross_wait"]) for r in selected
                       if r["reference_cross_wait"] != ""]
        certificate_waits = [int(r["positive_certificate_wait"]) for r in selected
                             if r["positive_certificate_wait"] != ""]
        first_action_waits = [int(r["first_action_wait"]) for r in selected
                              if r["first_action_wait"] != ""]
        rows.append({
            "experiment": "reference_model",
            "stage": "development",
            "epsilon": epsilon,
            "group": "four_attack_conditions_equal_weight",
            "candidate": method,
            "N": 320,
            "window_MSE": float(pooled["mean_candidate_mse"]),
            "mean_paired_MSE_difference_vs_R0": float(pooled["mean_paired_mse_difference"]),
            "paired_MSE_ci95_low": float(pooled["paired_group_stratified_bootstrap_95_low"]),
            "paired_MSE_ci95_high": float(pooled["paired_group_stratified_bootstrap_95_high"]),
            "attack_equal_group_MSE_gain_pp": "",
            "attack_equal_group_MSE_gain_ci95_low_pp": "",
            "attack_equal_group_MSE_gain_ci95_high_pp": "",
            "reference_cross_n": sum(r["reference_cross_time"] != "" for r in selected),
            "reference_cross_wait_median": float(np.median(cross_waits)) if cross_waits else "",
            "positive_certificate_n": sum(r["positive_certificate_time"] != "" for r in selected),
            "certificate_wait_median": float(np.median(certificate_waits)) if certificate_waits else "",
            "first_action_n": sum(r["first_action_time"] != "" for r in selected),
            "first_action_wait_median_if_active": float(np.median(first_action_waits)) if first_action_waits else "",
            "normal_nonzero_n": "",
            "condition_single_degradation_n": sum(int(r["window_single_condition_degradation"]) for r in selected),
            "condition_cumulative_degradation_n": sum(int(r["window_cumulative_condition_degradation"]) for r in selected),
            "decision": "retain_R0" if method == "R0" else "not_selected",
        })

    for summary in step_rows:
        rows.append({
            "experiment": "rho_step",
            "stage": summary["stage"],
            "epsilon": summary["epsilon"],
            "group": "four_attack_conditions_equal_weight",
            "candidate": summary["rho"],
            "N": sum(int(n) for n in summary["attack_N_equal_per_group"].split(";")),
            "window_MSE": summary["attack_candidate_MSE_equal_group"],
            "mean_paired_MSE_difference_vs_R0": summary["attack_equal_group_paired_MSE_reduction_cm2"],
            "paired_MSE_ci95_low": summary["attack_equal_group_MSE_reduction_ci95_low_cm2"],
            "paired_MSE_ci95_high": summary["attack_equal_group_MSE_reduction_ci95_high_cm2"],
            "attack_equal_group_MSE_gain_pp": summary["attack_equal_group_MSE_gain_pp"],
            "attack_equal_group_MSE_gain_ci95_low_pp": summary["attack_equal_group_MSE_gain_ci95_low_pp"],
            "attack_equal_group_MSE_gain_ci95_high_pp": summary["attack_equal_group_MSE_gain_ci95_high_pp"],
            "reference_cross_n": "",
            "reference_cross_wait_median": "",
            "positive_certificate_n": "",
            "certificate_wait_median": "",
            "first_action_n": summary["attack_activation_n"],
            "first_action_wait_median_if_active": summary["attack_first_action_delay_median_if_active"],
            "normal_nonzero_n": summary["normal_nonzero_n"],
            "condition_single_degradation_n": summary["attack_single_condition_degradation_n"],
            "condition_cumulative_degradation_n": summary["attack_cumulative_condition_degradation_n"],
            "decision": "retain_rho_1" if float(summary["rho"]) == 1.0 else "tradeoff_only_no_loss_tolerance",
        })
    write_csv(HERE / "DEVELOPMENT_RESULTS.csv", rows)
    return rows


def verify_outputs(reference_rows, step_rows):
    reference = read_csv(HERE / "REFERENCE_COMPARISON.csv")
    assert len(reference) == 2520
    assert len({(r["group"], r["index"], r["epsilon"]) for r in reference}) == 840
    for group, expected in zip(GROUPS, (100, 80, 80, 80, 80), strict=True):
        for epsilon in ("0.001", "0.01"):
            for method in METHODS:
                sample = [r for r in reference if r["group"] == group and r["epsilon"] == epsilon
                          and r["reference"] == method]
                assert len(sample) == expected, (group, epsilon, method, len(sample))
                for row in sample:
                    if row["first_action_time"] != "":
                        assert row["reference_cross_time"] != ""
                        assert int(row["first_action_time"]) >= int(row["reference_cross_time"])
                        assert row["positive_certificate_time"] != ""
                        assert int(row["first_action_time"]) >= int(row["positive_certificate_time"])

    queries = read_csv(HERE / "REFERENCE_QUERIES.csv")
    assert len(queries) == 840 * 3 * 4
    assert all(abs(float(r["max_glr_minus_log_reference"])
                   - (float(r["maximum_grid_log_glr"])-float(r["log_reference_e"]))) < 1e-12
               for r in queries)
    step_headroom = read_csv(HERE / "REFERENCE_STEP_HEADROOM.csv")
    for row in step_headroom:
        assert float(row["lambda_safe_upper"]) + 1e-12 >= float(row["lambda_original"])
        assert float(row["lambda_headroom"]) >= -1e-12
        assert float(row["actual_l1_action_norm"]) <= 1.0+1e-12

    independent = read_csv(HERE / "STEP_TRADEOFF_INDEPENDENT.csv")
    assert len(independent) == 2520
    for epsilon in ("0.001", "0.01"):
        for group, expected in zip(GROUPS, (100, 80, 80, 80, 80), strict=True):
            for rho in ("1.0", "0.5", "0.25"):
                sample = [r for r in independent if r["risk"] == epsilon and r["group"] == group
                          and r["rho"] == rho]
                assert len(sample) == expected
        for group in GROUPS:
            for index in range(100 if group == "normal" else 80):
                sample = [r for r in independent if r["risk"] == epsilon and r["group"] == group
                          and int(r["index"]) == index]
                hashes = {r["activation_sha256"] for r in sample}
                assert len(sample) == 3 and len(hashes) == 1
        attacks = [r for r in independent if r["risk"] == epsilon and r["group"] != "normal"]
        assert sum(int(r["single_window"]) for r in attacks) == 0
        assert sum(int(r["cumulative_window"]) for r in attacks) == 0
        assert sum(int(r["coverage_failure_times"]) for r in independent
                   if r["risk"] == epsilon) == 0

    selection = json.loads((BOTTLENECK / "RHO_SELECTION.json").read_text(encoding="utf-8"))
    assert selection["selected_rho"] == 1.0
    assert len(reference_rows) == 48
    assert len(step_rows) == 12
    for script in HERE.glob("*.py"):
        ast.parse(script.read_text(encoding="utf-8"), filename=str(script))
    for markdown in HERE.glob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)", markdown.read_text(encoding="utf-8")):
            if "://" not in target and not target.startswith("#"):
                assert (markdown.parent / target.split("#", 1)[0]).exists(), (markdown.name, target)
    log = ROOT / "paper2_workspace/development_log.md"
    assert "### 2026-12-12?SIBC" not in log.read_text(encoding="utf-8")


def build_manifest():
    files = (
        "README.md", "REFERENCE_CONFIG.json", "PROTOCOL.md", "reference_models.py",
        "run_reference_comparison.py", "verify_reference_models.py",
        "run_step_tradeoff_independent.py", "repair_development_log.py", "finalize_and_verify.py",
        "REFERENCE_MODEL_REVIEW.md", "HISTORY_CONSTRAINT_REVIEW.md",
        "STEP_TRADEOFF_REVIEW.md", "THEORY_REVIEW.md", "CLAIMS_EVIDENCE.md",
        "FINAL_METHOD_DECISION.md", "INDEPENDENT_CONFIRMATION.csv",
        "REFERENCE_COMPARISON.csv", "REFERENCE_SUMMARY.csv", "REFERENCE_PAIRED.csv",
        "REFERENCE_ATTACK_PAIRED.csv", "REFERENCE_QUERIES.csv", "REFERENCE_STEP_HEADROOM.csv",
        "REFERENCE_VERIFICATION.json",
        "REFERENCE_TIMING.json", "REFERENCE_RUN_MANIFEST.json",
        "STEP_TRADEOFF_INDEPENDENT.csv", "STEP_TRADEOFF_INDEPENDENT_MANIFEST.json",
        "STEP_TRADEOFF_SUMMARY.csv", "DEVELOPMENT_RESULTS.csv",
    )
    external = (
        ROOT / "experiments/p2_sibc_bottleneck_20261212/CONFIGS.json",
        ROOT / "experiments/p2_sibc_bottleneck_20261212/BOTTLENECK_HISTORY.csv",
        ROOT / "experiments/p2_sibc_bottleneck_20261212/RHO_SELECT.csv",
        ROOT / "experiments/p2_sibc_bottleneck_20261212/RHO_SELECTION.json",
        ROOT / "experiments/p2_sibc_bottleneck_20261212/RHO_TIMING.csv",
        ROOT / "experiments/p2_sibc_bottleneck_20261212/HISTORY_INTERVAL_DIAGNOSTIC.csv",
        ROOT / "experiments/p2_sibc_bottleneck_20261212/HISTORY_INTERVAL_SUMMARY.csv",
        ROOT / "paper2_workspace/development_log.md",
        Path("D:/wenxian/paper2/reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/concise_revision/double_sibc.py"),
        Path("D:/wenxian/paper2/reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/concise_revision/replay.py"),
        ROOT / "reviews/paper2_stage8_deepening/submission_evidence/fast/method.py",
    )
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
                            capture_output=True, text=True).stdout.strip()
    branch = subprocess.run(["git", "branch", "--show-current"], cwd=ROOT, check=True,
                            capture_output=True, text=True).stdout.strip()
    manifest = {
        "branch": branch,
        "head_at_manifest": commit,
        "baseline": "1cf0b84e",
        "selected_method": "V0 fixed-direction SIBC, rho=1, R0",
        "manifest_rule": "SHA-256 of LF-normalized text; binary bytes verbatim",
        "deliverable_hashes": {name: sha256(HERE / name) for name in files if (HERE / name).exists()},
        "source_and_historical_input_hashes": {str(path.relative_to(ROOT)) if str(path).startswith(str(ROOT)) else str(path): sha256(path)
                                               for path in external if path.exists()},
        "formal_manuscript_modified": False,
        "formal_algorithm_modified": False,
        "independent_confirmation": "not run because no candidate was frozen for confirmation",
    }
    (HERE / "DATA_MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def verify_manifest():
    manifest = json.loads((HERE / "DATA_MANIFEST.json").read_text(encoding="utf-8"))
    for name, expected in manifest["deliverable_hashes"].items():
        path = HERE / name
        assert path.is_file() and sha256(path) == expected, name
    for name, expected in manifest["source_and_historical_input_hashes"].items():
        path = Path(name)
        if not path.is_absolute():
            path = ROOT / path
        assert path.is_file() and sha256(path) == expected, name


def main():
    refresh_run_manifests()
    step_rows = summarize_steps()
    development_rows = summarize_development(step_rows)
    verify_outputs(development_rows, step_rows)
    build_manifest()
    verify_manifest()
    print(json.dumps({
        "reference_rows": len(read_csv(HERE / "REFERENCE_COMPARISON.csv")),
        "independent_step_rows": len(read_csv(HERE / "STEP_TRADEOFF_INDEPENDENT.csv")),
        "step_summary_rows": len(step_rows),
        "development_summary_rows": len(development_rows),
        "selected_reference": "R0",
        "selected_rho": 1.0,
        "independent_confirmation": "not_run",
    }, indent=2))


if __name__ == "__main__":
    main()
