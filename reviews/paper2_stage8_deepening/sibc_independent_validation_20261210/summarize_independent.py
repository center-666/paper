"""Summarize registered independent trials and reconstruct conditional MSE."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import beta, t

from run_independent import A, GROUPS, MODEL, SEED, control, record

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / "independent_results.json").read_text(encoding="utf-8"))
methods = ("FI", "SIBC-adjoint", "SIBC-fixed", "robust-QP", "SIBC-bisection")
rows = data["records"]


def conditional_baseline(row):
    frames, _ = record(SEED, row["group_id"], row["index"], row["bias"])
    covariance = np.asarray(MODEL["P0_prior"], dtype=float)
    process_noise = np.asarray(MODEL["Q"], dtype=float)
    sensor = np.asarray(MODEL["C"], dtype=float)
    nominal_prior = np.zeros(2)
    true_prior = np.zeros(2)
    values = []
    for time, sent, center, payload in frames:
        variance = float(MODEL["R"]) + (0 if sent else 1 / float(MODEL["Z"]))
        gain = (covariance @ sensor.T / (float((sensor @ covariance @ sensor.T)[0, 0]) + variance)).ravel()
        posterior_covariance = (np.eye(2) - np.outer(gain, sensor.ravel())) @ covariance
        nominal_observation = payload if sent else center
        true_observation = payload - (row["bias"] if time >= 50 else 0) if sent else center
        nominal = nominal_prior + gain * (nominal_observation - nominal_prior[0])
        truth = true_prior + gain * (true_observation - true_prior[0])
        if 50 <= time <= 561:
            delta = nominal - truth
            values.append(float(np.trace(posterior_covariance) + delta @ delta))
        nominal_prior = A @ nominal + np.asarray(MODEL_B) @ control(time)
        true_prior = A @ truth + np.asarray(MODEL_B) @ control(time)
        covariance = A @ posterior_covariance @ A.T + process_noise
    return float(np.mean(values))


from run_independent import B as MODEL_B

for row in rows:
    conditional_nominal = conditional_baseline(row)
    row["nominal_conditional_window_MSE"] = conditional_nominal
    for name in methods:
        metric = row["metrics"][name]
        metric["conditional_window_MSE"] = conditional_nominal - metric["conditional_MSE_improvement"] / 512

summary = {}
for group, _, _ in GROUPS:
    group_rows = [row for row in rows if row["group"] == group]
    nominal = np.mean([row["nominal_window_MSE"] for row in group_rows])
    item = {"n": len(group_rows), "nominal_MSE": float(nominal),
            "mean_communication_percent": float(np.mean([100 * r["communication_rate"] for r in group_rows])),
            "methods": {}}
    for name in methods:
        values = [row["metrics"][name] for row in group_rows]
        active_times = [v["first_nonzero_time"] for v in values if v["first_nonzero_time"] is not None]
        mean_mse = float(np.mean([v["actual_window_MSE"] for v in values]))
        item["methods"][name] = {
            "actual_MSE": mean_mse,
            "actual_MSE_reduction_percent": float(100 * (nominal - mean_mse) / nominal),
            "conditional_MSE": float(np.mean([v["conditional_window_MSE"] for v in values])),
            "single_step_degradation_runs": sum(v["negative_single_steps"] > 0 for v in values),
            "cumulative_degradation_runs": sum(v["negative_cumulative_window"] for v in values),
            "active_runs": len(active_times),
            "mean_first_active_time_when_active": float(np.mean(active_times)) if active_times else None,
            "mean_nonzero_steps": float(np.mean([v["nonzero_steps"] for v in values])),
            "mean_conditional_improvement_sum": float(np.mean([v["conditional_MSE_improvement"] for v in values])),
        }
    paired = np.asarray([r["metrics"]["SIBC-adjoint"]["actual_window_MSE"]
                         - r["metrics"]["SIBC-fixed"]["actual_window_MSE"] for r in group_rows])
    half = t.ppf(.975, len(paired) - 1) * np.std(paired, ddof=1) / np.sqrt(len(paired))
    item["fixed_over_adjoint_MSE_difference"] = {"mean": float(np.mean(paired)),
                                                  "ci95": [float(np.mean(paired) - half), float(np.mean(paired) + half)]}
    summary[group] = item

binary_results = json.loads((HERE / "binary64_verification.json").read_text(encoding="utf-8"))
audits = {}
for variant in ("grid", "bisection"):
    values = [row[variant] for row in binary_results]
    audits[variant] = {
        "runs": len(values),
        "accepted_certificates": sum(v["accepted_certificates"] for v in values),
        "unverified_certificates": sum(len(v["unverified_certificates"]) for v in values),
        "checked_nonzero_actions": sum(v["checked_nonzero_actions"] for v in values),
        "unverified_actions": sum(len(v["unverified_actions"]) for v in values),
    }

attacks = [r for r in rows if r["group"] != "health"]
baseline_mean = np.mean([r["nominal_window_MSE"] for r in attacks])
binary_gain = 100 * np.mean([r["metrics"]["SIBC-fixed"]["actual_window_MSE"]
                             - r["metrics"]["SIBC-bisection"]["actual_window_MSE"] for r in attacks]) / baseline_mean
per_group_changes = {name: summary[name]["methods"]["SIBC-bisection"]["actual_MSE_reduction_percent"]
                     - summary[name]["methods"]["SIBC-fixed"]["actual_MSE_reduction_percent"]
                     for name, _, _ in GROUPS if name != "health"}
active_grid = sum(r["metrics"]["SIBC-fixed"]["nonzero_steps"] > 0 for r in attacks)
active_binary = sum(r["metrics"]["SIBC-bisection"]["nonzero_steps"] > 0 for r in attacks)
degraded = sum(r["metrics"]["SIBC-bisection"]["negative_single_steps"] > 0 for r in attacks)
decision = (binary_gain >= .5 and active_binary >= active_grid and min(per_group_changes.values()) >= -.2
            and degraded == 0 and audits["bisection"]["unverified_certificates"] == 0
            and audits["bisection"]["unverified_actions"] == 0)
query_timing = {}
for kind in ("original", "fixed", "bisection"):
    times = np.asarray([1000 * q["seconds"] for row in rows for q in row["queries"][kind]])
    query_timing[kind] = {"count": len(times), "mean_ms": float(times.mean()),
                          "p95_ms": float(np.percentile(times, 95)), "max_ms": float(times.max())}
online_timing = {name: float(np.mean([1000 * row["elapsed_seconds"][name] for row in rows]))
                 for name in rows[0]["elapsed_seconds"]}
results = {"groups": summary, "binary64_audit": audits,
           "bisection_selection": {"pooled_MSE_reduction_gain_percentage_points": float(binary_gain),
                                   "group_gain_percentage_points": per_group_changes,
                                   "grid_active": active_grid, "bisection_active": active_binary,
                                   "bisection_negative_single_step_runs": degraded,
                                   "meets_preregistered_criteria": bool(decision)},
           "coverage_failures_fixed": sum(not r["coverage"]["fixed"] for r in rows),
           "coverage_failures_bisection": sum(not r["coverage"]["bisection"] for r in rows),
           "normal_zero_count_one_sided_95_percent_upper": float(beta.ppf(.95, 1, 5)),
           "query_timing": query_timing, "mean_608_step_component_ms": online_timing,
           "timing_note": "Concurrent processes, includes algorithm-specific work; no real-time claim.",
           "hash_rule": "SHA-256 after normalizing CRLF to LF",
           "input_sha256": hashlib.sha256((HERE / "independent_results.json").read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
           "numerical_audit_sha256": hashlib.sha256((HERE / "binary64_verification.json").read_bytes().replace(b"\r\n", b"\n")).hexdigest()}
(HERE / "summary.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n", encoding="utf-8")
print(json.dumps(results, indent=2, allow_nan=False))
