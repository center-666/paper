"""Registered development comparison of the three-level and bisection SIBC."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import statistics
import time

import numpy as np
from scipy.stats import t

from formal_experiment import evaluate, plant_config
from register_formal import verify

HERE = Path(__file__).resolve().parent
SEED = 202612103210
GROUPS = (("large_positive", 1, .35), ("large_negative", 2, -.35),
          ("medium_positive", 3, .25), ("medium_negative", 4, -.25))
N_PER_GROUP = 20


def run_one(job):
    group, group_id, bias, index, bisection = job
    start = time.perf_counter()
    result, _, _ = evaluate(SEED, group_id, index, bias, 0., use_bisection=bisection)
    elapsed = time.perf_counter() - start
    metric = result["metrics"]["SIBC"]
    return {"group": group, "group_id": group_id, "index": index,
            "bisection": bisection, "seed": SEED, "window_MSE": metric["window_MSE"],
            "conditional_improvement": metric["conditional_improvement"],
            "active_steps": metric["active_steps"], "first_compensation": metric["first_compensation"],
            "coverage_failures": result["coverage_failures"],
            "coverage_unresolved": result["coverage_unresolved"],
            "interval_failure_steps": result["interval_failure_steps"],
            "reasons": result["reasons"], "elapsed_seconds": elapsed,
            "step_mean_seconds": statistics.fmean(result["step_times"]),
            "query_times": result["query_times"],
            "query_elapsed_seconds": sum(result["query_times"])}


def mean_ci(values):
    x = np.asarray(values, dtype=float)
    half = float(t.ppf(.975, len(x) - 1) * x.std(ddof=1) / math.sqrt(len(x)))
    return {"n": len(x), "mean": float(x.mean()), "low": float(x.mean() - half),
            "high": float(x.mean() + half), "sd": float(x.std(ddof=1))}


def summarize(rows):
    by_id = {(r["group"], r["index"], r["bisection"]): r for r in rows}
    groups = {}
    for group, _, _ in GROUPS:
        levels = [by_id[(group, i, False)] for i in range(N_PER_GROUP)]
        bisect = [by_id[(group, i, True)] for i in range(N_PER_GROUP)]
        pairs = [b["window_MSE"] - a["window_MSE"] for a, b in zip(levels, bisect)]
        onset = [r["first_compensation"] for r in levels]
        bisect_onset = [r["first_compensation"] for r in bisect]
        groups[group] = {
            "mse_difference_bisection_minus_grid": mean_ci(pairs),
            "active_fraction_grid": sum(r["active_steps"] > 0 for r in levels) / N_PER_GROUP,
            "active_fraction_bisection": sum(r["active_steps"] > 0 for r in bisect) / N_PER_GROUP,
            "mean_active_steps_grid": statistics.fmean(r["active_steps"] for r in levels),
            "mean_active_steps_bisection": statistics.fmean(r["active_steps"] for r in bisect),
            "median_first_compensation_grid_among_active": statistics.median(
                [r for r in onset if r is not None]) if any(x is not None for x in onset) else None,
            "median_first_compensation_bisection_among_active": statistics.median(
                [r for r in bisect_onset if r is not None]) if any(x is not None for x in bisect_onset) else None,
            "mean_online_seconds_grid": statistics.fmean(r["elapsed_seconds"] for r in levels),
            "mean_online_seconds_bisection": statistics.fmean(r["elapsed_seconds"] for r in bisect),
            "query_mean_ms_grid": 1000 * statistics.fmean(r["query_elapsed_seconds"] / 4 for r in levels),
            "query_mean_ms_bisection": 1000 * statistics.fmean(r["query_elapsed_seconds"] / 4 for r in bisect),
            "coverage_or_interval_failures": sum(r["coverage_failures"] + r["interval_failure_steps"] for r in levels + bisect),
            "unresolved_grid": sum(r["coverage_unresolved"] > 0 or
                                    any(r["reasons"].get(k, 0) for k in ("unresolved_certificate", "unresolved_output"))
                                    for r in levels),
            "unresolved_bisection": sum(r["coverage_unresolved"] > 0 or
                                         any(r["reasons"].get(k, 0) for k in ("unresolved_certificate", "unresolved_output"))
                                         for r in bisect),
        }
    all_pairs = [by_id[(g, i, True)]["window_MSE"] - by_id[(g, i, False)]["window_MSE"]
                 for g, _, _ in GROUPS for i in range(N_PER_GROUP)]
    ci = mean_ci(all_pairs)
    nominal = [by_id[(g, i, False)]["window_MSE"] for g, _, _ in GROUPS for i in range(N_PER_GROUP)]
    relative_gain = -ci["mean"] / statistics.fmean(nominal) if statistics.fmean(nominal) else 0.
    grid_active = sum(by_id[(g, i, False)]["active_steps"] > 0 for g, _, _ in GROUPS for i in range(N_PER_GROUP))
    bis_active = sum(by_id[(g, i, True)]["active_steps"] > 0 for g, _, _ in GROUPS for i in range(N_PER_GROUP))
    grid_unresolved = sum(any(by_id[(g, i, False)]["reasons"].get(k, 0)
                              for k in ("unresolved_certificate", "unresolved_output"))
                          for g, _, _ in GROUPS for i in range(N_PER_GROUP))
    bis_unresolved = sum(any(by_id[(g, i, True)]["reasons"].get(k, 0)
                             for k in ("unresolved_certificate", "unresolved_output"))
                         for g, _, _ in GROUPS for i in range(N_PER_GROUP))
    # Pre-registered gate: positive paired improvement with at least 0.5% gain,
    # no reduction in activation, no new numerical/safety failure, and query P95 <= 1 s.
    gate = {
        "positive_95_percent_interval": ci["high"] < 0,
        "relative_mse_gain_at_least_0point5_percent": relative_gain >= .005,
        "activation_not_reduced": bis_active >= grid_active,
        "no_new_unresolved_episodes": bis_unresolved <= grid_unresolved,
        "no_coverage_or_interval_failures": sum(r["coverage_failures"] + r["interval_failure_steps"] for r in rows) == 0,
        "exclusive_timing_gate_pending": True,
        "relative_mse_gain": relative_gain,
    }
    gate["all_pre_registered_conditions_met"] = all(v for k, v in gate.items()
        if k in ("positive_95_percent_interval", "relative_mse_gain_at_least_0point5_percent",
                 "activation_not_reduced", "no_new_unresolved_episodes",
                 "no_coverage_or_interval_failures"))
    return {"seed": SEED, "n_per_stratum": N_PER_GROUP, "paired_episodes": len(all_pairs),
            "paired_mse_difference": ci, "strata": groups, "adoption_gate": gate}


def main():
    frozen = verify()
    registration = json.loads((HERE / "development_bisection_registration.json").read_text(encoding="utf-8"))
    for relative, expected in registration["source_sha256"].items():
        path = HERE.parents[2] / relative
        actual = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        if actual != expected:
            raise ValueError(f"Development source differs from its registration: {relative}")
    plant_config()
    output = HERE / "results/development_bisection"
    output.mkdir(parents=True, exist_ok=True)
    jobs = [(g, gid, bias, i, mode) for g, gid, bias in GROUPS
            for i in range(N_PER_GROUP) for mode in (False, True)]
    started = time.perf_counter()
    rows = []
    with ProcessPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(run_one, job) for job in jobs]
        for n, future in enumerate(as_completed(futures), 1):
            rows.append(future.result())
            if n % 8 == 0:
                print(f"completed {n}/{len(jobs)} in {time.perf_counter()-started:.0f} s", flush=True)
    rows.sort(key=lambda r: (r["group_id"], r["index"], r["bisection"]))
    with (output / "paired_trials.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=[k for k in rows[0] if k != "query_times"] + ["query_times"])
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "reasons": json.dumps(row["reasons"], sort_keys=True),
                             "query_times": json.dumps(row["query_times"])})
    summary = summarize(rows)
    summary.update({"wall_seconds": time.perf_counter()-started,
                    "max_worker_count": 8,
                    "formal_registration_sha256": hashlib.sha256((HERE / "registration.json").read_bytes()).hexdigest(),
                    "development_registration_sha256": hashlib.sha256(
                        (HERE / "development_bisection_registration.json").read_bytes()).hexdigest()})
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps(summary["adoption_gate"], indent=2), flush=True)


if __name__ == "__main__":
    main()
