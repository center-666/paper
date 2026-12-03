# /// script
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Adapt the binary64 interval certifier to weak V2, verify 3,000 paths, and time 100."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys
import tempfile
import time

for variable in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
REVIEW_ROOT = TASK.parent
STAGE7 = REVIEW_ROOT / "paper2_stage7_confirmation"
FAST_SOURCE = TASK / "submission_evidence" / "fast"
sys.path[:0] = [str(FAST_SOURCE), str(STAGE7 / "code")]
from method import Fast, np as fast_numpy
import engine

REGISTRATION = json.loads((HERE / "registration.json").read_text(encoding="utf8"))
TIMING_REGISTRATION = json.loads((HERE / "timing_registration.json").read_text(encoding="utf8"))
MODEL = json.loads((REVIEW_ROOT / "paper2_stage6_vector_correction_20261122" / "model.json")
                   .read_text(encoding="utf8"))
MODEL["R"] = float(MODEL["R"])
MODEL["Z"] = float(MODEL["Z"])
CONFIRMATION = STAGE7 / "results" / "confirmation"
OUTPUT = HERE / "results"
CACHE = (Path(tempfile.gettempdir()) / "paper2-fast-v2-timing"
         / hashlib.sha256((HERE / "timing_registration.json").read_bytes()).hexdigest()[:16])
GRID = (0.05, 0.10, 0.15, 0.20, 0.25)
USEFUL = 1 / 1600
STEPS = 608


def fast_method() -> Fast:
    return Fast(
        model=MODEL,
        bias_cap=0.25,
        grid=GRID,
        reference=GRID,
        queries=(127, 255, 383, 511),
        confidence=0.001,
        levels=(0.025, 0.05, 0.10),
        prior_interval=(0.0, 0.25),
    )


def adapt_public_frame(method: Fast, frame: tuple) -> tuple:
    """Map the V2 reference-offset frame to the fast filter's absolute-center convention."""
    time_index, sent, reference_offset, payload = frame
    center = method.prior[0] + reference_offset
    equivalent_payload = method.prior[0] + payload if sent else None
    return time_index, sent, center, equivalent_payload


def simulate(group: str, index: int) -> tuple[list, list, dict]:
    spec = REGISTRATION["weakly_unstable"][group]
    return (*engine.simulate(REGISTRATION["root_seeds"]["weakly_unstable"],
                             spec["case"], index, spec["amplitude"], spec["onset"]),
            spec)


def evaluate_path(item: tuple[str, int, dict[str, str]]) -> dict:
    group, index, expected = item
    public, states, spec = simulate(group, index)
    method = fast_method()
    start = spec["onset"] if spec["amplitude"] != 0 else 50
    end = start + 511
    useful = [0, 0]
    nonzero = [0, 0]
    actual_gain = [0.0, 0.0]
    for frame, state in zip(public, states, strict=True):
        outputs, _, _, _ = method.step(adapt_public_frame(method, frame))

        if start <= frame[0] <= end:
            error = np.asarray(state, dtype=float)
            for index_method, (action, bound) in enumerate(outputs):
                action = np.asarray(action, dtype=float)
                useful[index_method] += int(bound >= USEFUL)
                nonzero[index_method] += int(np.any(action))
                corrected = error + action
                actual_gain[index_method] += error @ error - corrected @ corrected

    result = {
        "group": group,
        "index": index,
        "HS_useful_steps": useful[0],
        "FI_useful_steps": useful[1],
        "HS_nonzero_steps": nonzero[0],
        "FI_nonzero_steps": nonzero[1],
        "HS_actual_gain": actual_gain[0],
        "FI_actual_gain": actual_gain[1],
    }
    max_gain_error = 0.0
    step_count_mismatches = []
    nonzero_count_mismatches = []
    for name in ("HS", "FI"):
        for field in ("useful_steps", "nonzero_steps"):
            key = f"{name}_{field}"
            if result[key] != int(expected[key]):
                mismatch = (group, index, name, result[key], int(expected[key]))
                (step_count_mismatches if field == "useful_steps"
                 else nonzero_count_mismatches).append(mismatch)
        key = f"{name}_actual_gain"
        max_gain_error = max(max_gain_error, abs(result[key] - float(expected[key])))
    result["max_actual_gain_absolute_error"] = max_gain_error
    result["actual_gain_mismatch"] = max_gain_error > 1e-9
    result["step_count_mismatches"] = step_count_mismatches
    result["nonzero_count_mismatches"] = nonzero_count_mismatches
    return result


def summarize_timing(group: str, index: int) -> dict:
    public, _, spec = simulate(group, index)
    method = fast_method()
    step_seconds = []
    query_seconds = []
    for frame in public:
        started = time.perf_counter()
        _, query, _, _ = method.step(adapt_public_frame(method, frame))
        elapsed = time.perf_counter() - started
        step_seconds.append(elapsed)
        if query is not None:
            query_seconds.append(elapsed)
    if len(step_seconds) != STEPS or len(query_seconds) != 4:
        raise ArithmeticError(f"Timing path incomplete for {group}/{index}.")
    return {
        "case": "weakly_unstable",
        "group": group,
        "index": index,
        "steps": STEPS,
        "update_count": len(query_seconds),
        "online_total_seconds": sum(step_seconds),
        "online_mean_step_seconds": statistics.fmean(step_seconds),
        "online_mean_update_seconds": statistics.fmean(query_seconds),
    }


def expected_comparison() -> dict[tuple[str, int], dict[str, str]]:
    with (OUTPUT / "weak_v2_runs.csv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 3000:
        raise ValueError(f"Expected 3000 frozen V2 outcomes, found {len(rows)}.")
    return {(row["group"], int(row["index"])): row for row in rows}


def main() -> None:
    archived = expected_comparison()
    jobs = [(group, index, archived[(group, index)]) for group, index in sorted(archived)]
    if len(jobs) != 3000:
        raise ValueError("The weak-system comparison ID set is incomplete.")

    max_error = 0.0
    step_count_mismatches = []
    nonzero_count_mismatches = []
    actual_gain_mismatches = []
    with ProcessPoolExecutor(max_workers=6) as pool:
        for count, result in enumerate(pool.map(evaluate_path, jobs, chunksize=4), start=1):
            max_error = max(max_error, result["max_actual_gain_absolute_error"])
            step_count_mismatches.extend(result["step_count_mismatches"])
            nonzero_count_mismatches.extend(result["nonzero_count_mismatches"])
            if result["actual_gain_mismatch"]:
                actual_gain_mismatches.append((result["group"], result["index"],
                                               result["max_actual_gain_absolute_error"]))
            if count % 100 == 0:
                print(f"Binary64 weak-system verification: {count}/3000", flush=True)

    timing_design = TIMING_REGISTRATION["weakly_unstable"]
    jobs_timing = [(group, index) for group, spec in timing_design.items()
                   for index in range(*spec["index_range"])]
    if len(jobs_timing) != 100:
        raise ValueError(f"Expected 100 preregistered weak-system timing IDs, got {len(jobs_timing)}.")
    measured = [summarize_timing(group, index) for group, index in jobs_timing]
    total_seconds = [row["online_total_seconds"] for row in measured]
    summary = {
        "protocol": "binary64_fast_fi_weak_v2",
        "implementation": "Python with vectorized NumPy binary64 recursions and SciPy brentq for active likelihood-segment stationary points; a reference-offset adapter maps the public V2 frame to the absolute-center interface",
        "workers": 1,
        "numerical_threads": 1,
        "verification": {
            "compared_trajectories": 3000,
            "differing_actual_gain_trajectories": len(actual_gain_mismatches),
            "maximum_actual_gain_absolute_error": max_error,
            "absolute_tolerance": 1e-9,
            "effective_step_count_mismatches": len(step_count_mismatches),
            "nonzero_step_count_mismatches": len(nonzero_count_mismatches),
            "example_effective_step_count_mismatches": step_count_mismatches[:12],
            "example_nonzero_step_count_mismatches": nonzero_count_mismatches[:12],
            "example_actual_gain_mismatches": actual_gain_mismatches[:12],
        },
        "timing": {
            "trajectories": len(measured),
            "steps_per_trajectory": STEPS,
            "mean_608_step_online_seconds": statistics.fmean(total_seconds),
            "median_608_step_online_seconds": statistics.median(total_seconds),
            "p95_608_step_online_seconds": float(np.quantile(total_seconds, 0.95)),
            "mean_step_milliseconds": 1000 * statistics.fmean(
                row["online_mean_step_seconds"] for row in measured),
            "mean_update_milliseconds": 1000 * statistics.fmean(
                row["online_mean_update_seconds"] for row in measured),
        },
        "rows": measured,
    }
    output = OUTPUT / "fi_binary64_weak_timing.json"
    output.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps({key: value for key, value in summary.items() if key != "rows"},
                     ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
