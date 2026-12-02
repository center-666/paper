# /// script
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Single-worker FI-path timing on pre-registered Monte Carlo trajectories.

The timer covers only per-sample online filter/constraint/action updates. Record
generation, PC baselines, serialization, plotting, and file I/O are excluded.
FI is evaluated with the HS fallback used by the proposed output-selection rule.
"""
from __future__ import annotations

import csv
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import tempfile
import time

for variable in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
import scipy

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
REVIEW_ROOT = TASK.parent
STAGE8_CODE = TASK / "code"
STAGE7 = REVIEW_ROOT / "paper2_stage7_confirmation"
sys.path.insert(0, str(STAGE7 / "code"))
sys.path.insert(0, str(STAGE8_CODE))

import experiment as tank
import engine as v2

REGISTRATION = json.loads((HERE / "registration.json").read_text(encoding="utf8"))
TIMING_REGISTRATION_PATH = HERE / "timing_registration.json"
TIMING_REGISTRATION = json.loads(TIMING_REGISTRATION_PATH.read_text(encoding="utf8"))
OUTPUT = HERE / "results"
REGISTRATION_SHA256 = hashlib.sha256((HERE / "registration.json").read_bytes()).hexdigest()
TIMING_CACHE = (Path(tempfile.gettempdir()) / "paper2-fi-online-timing"
                / f"{hashlib.sha256(TIMING_REGISTRATION_PATH.read_bytes()).hexdigest()[:16]}-"
                  f"{hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]}")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clear_numerical_caches() -> None:
    v2.elementary_cache.cache_clear()
    v2.trigger_cache.cache_clear()


def timer_for_tank(group: str, episode: int, bias: float, rng_group: int) -> dict:
    public, _ = tank.record(REGISTRATION["root_seeds"]["two_tank"], rng_group, episode, bias)
    clear_numerical_caches()
    cap = abs(Decimal(str(REGISTRATION["two_tank"]["strong_positive"]["amplitude"])))
    method = tank.Methods(cap, "Infinity", mode="M3")
    update_seconds = []
    step_sum = 0.0
    for frame in public:
        before = time.perf_counter()
        _, query, _, _ = method.step(frame)
        elapsed = time.perf_counter() - before
        step_sum += elapsed
        if query is not None:
            update_seconds.append(float(query["seconds"]))
    if len(update_seconds) != len(tank.TIMES):
        raise ArithmeticError(f"Incomplete two-tank update history for {group}-{episode}.")
    return {"case": "two_tank", "group": group, "index": episode,
            "steps": len(public), "online_total_seconds": step_sum,
            "online_mean_step_seconds": step_sum / len(public),
            "online_mean_update_seconds": statistics.fmean(update_seconds),
            "update_count": len(update_seconds)}


def timer_for_v2(group: str, episode: int, bias: float, onset: int, case: int) -> dict:
    public, _ = v2.simulate(REGISTRATION["root_seeds"]["weakly_unstable"], case, episode, bias, onset)
    clear_numerical_caches()
    method = v2.Online({})
    update_seconds = []
    step_sum = 0.0
    for frame in public:
        before = time.perf_counter()
        _, query, _, _, _ = method.step(frame)
        elapsed = time.perf_counter() - before
        step_sum += elapsed
        if query is not None:
            update_seconds.append(float(query["seconds"]))
    if len(update_seconds) != len(v2.TIMES):
        raise ArithmeticError(f"Incomplete weak-system update history for {group}-{episode}.")
    return {"case": "weakly_unstable", "group": group, "index": episode,
            "steps": len(public), "online_total_seconds": step_sum,
            "online_mean_step_seconds": step_sum / len(public),
            "online_mean_update_seconds": statistics.fmean(update_seconds),
            "update_count": len(update_seconds)}


def planned_runs() -> list[tuple]:
    if TIMING_REGISTRATION["source_registration_sha256"] != REGISTRATION_SHA256:
        raise ValueError("The timing sample registration does not match the frozen simulation batch.")

    two_tank = []
    for group, spec in TIMING_REGISTRATION["two_tank"].items():
        source = REGISTRATION["two_tank"][group]
        if (spec["amplitude"], spec["onset"], spec["rng_group"]) != (
                source["amplitude"], source["onset"], source["rng_group"]):
            raise ValueError(f"The timing design changed the registered two-tank stratum {group}.")
        for index in range(*spec["index_range"]):
            if not 0 <= index < source["count"]:
                raise ValueError(f"Out-of-range two-tank trajectory index in {group}: {index}")
            two_tank.append((group, index, spec["amplitude"], spec["onset"], spec["rng_group"]))

    weak_system = []
    for group, spec in TIMING_REGISTRATION["weakly_unstable"].items():
        source = REGISTRATION["weakly_unstable"][group]
        if (spec["amplitude"], spec["onset"], spec["case"]) != (
                source["amplitude"], source["onset"], source["case"]):
            raise ValueError(f"The timing design changed the registered weak-system stratum {group}.")
        for index in range(*spec["index_range"]):
            if not 0 <= index < source["count"]:
                raise ValueError(f"Out-of-range weak-system trajectory index in {group}: {index}")
            weak_system.append((group, index, spec["amplitude"], spec["onset"], spec["case"]))

    expected_counts = TIMING_REGISTRATION["episodes_per_system"]
    if len(two_tank) != expected_counts["two_tank"] or len(weak_system) != expected_counts["weakly_unstable"]:
        raise ArithmeticError("The timing subsample counts do not match their registered design.")
    return [("two_tank", *row) for row in two_tank] + [("weakly_unstable", *row) for row in weak_system]


def cached_result(case: str, group: str, index: int) -> dict | None:
    path = TIMING_CACHE / case / group / f"trajectory-{index:04d}.json"
    if not path.is_file():
        return None
    row = json.loads(path.read_text(encoding="utf8"))
    if (row.get("case"), row.get("group"), row.get("index")) != (case, group, index):
        raise ValueError(f"Timing checkpoint identity mismatch: {path}")
    return row


def save_result(row: dict) -> None:
    folder = TIMING_CACHE / row["case"] / row["group"]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"trajectory-{row['index']:04d}.json"
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(row, ensure_ascii=False, allow_nan=False), encoding="utf8")
    os.replace(temporary, path)


def main() -> None:
    # Run serially in this process. BLAS/OpenMP thread pools are pinned above.
    if any(os.environ.get(variable) != "1" for variable in
           ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")):
        raise RuntimeError("All numerical-library thread limits must be set to one.")
    rows = []
    jobs = planned_runs()
    registered_hashes = REGISTRATION["inputs_sha256"]
    if digest(STAGE8_CODE / "experiment.py") != registered_hashes["paper2_stage8_deepening/code/experiment.py"]:
        raise ValueError("The two-tank online code differs from the frozen batch registration.")
    if digest(STAGE7 / "code" / "engine.py") != registered_hashes["paper2_stage7_confirmation/code/engine.py"]:
        raise ValueError("The weak-system online engine differs from the frozen batch registration.")
    for offset, item in enumerate(jobs, start=1):
        case = item[0]
        cached = cached_result(case, item[1], item[2])
        if cached is not None:
            rows.append(cached)
            continue
        if case == "two_tank":
            _, group, index, bias, onset, rng_group = item
            row = timer_for_tank(group, index, bias, rng_group)
        else:
            _, group, index, bias, onset, plant_case = item
            row = timer_for_v2(group, index, bias, onset, plant_case)
        rows.append(row)
        save_result(row)
        if offset % 1 == 0:
            print(f"FI-path timing: {offset}/{len(jobs)} trajectories", flush=True)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    csv_path = OUTPUT / "fi_online_timing.csv"
    with csv_path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summary = {}
    for case in ("two_tank", "weakly_unstable"):
        selected = [row for row in rows if row["case"] == case]
        totals = [row["online_total_seconds"] for row in selected]
        step_means = [row["online_mean_step_seconds"] for row in selected]
        updates = [row["online_mean_update_seconds"] for row in selected]
        summary[case] = {
            "episodes": len(selected),
            "mean_608_step_online_seconds": statistics.fmean(totals),
            "mean_online_step_milliseconds": 1000 * statistics.fmean(step_means),
            "mean_set_update_milliseconds": 1000 * statistics.fmean(updates),
            "median_608_step_online_seconds": statistics.median(totals),
            "p95_608_step_online_seconds": float(np.quantile(totals, 0.95)),
        }

    manifest = {
        "protocol": "isolated_fi_path_timing_v2",
        "source_registration_sha256": digest(HERE / "registration.json"),
        "timing_registration_sha256": digest(TIMING_REGISTRATION_PATH),
        "timing_script_sha256": digest(Path(__file__).resolve()),
        "two_tank_code_sha256": digest(STAGE8_CODE / "experiment.py"),
        "weak_system_code_sha256": digest(STAGE7 / "code" / "engine.py"),
        "python": sys.version,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "logical_processors_available": os.cpu_count(),
        "workers": 1,
        "blas_threads": 1,
        "sample_design": "Fixed IDs per case from timing_registration.json. The two-tank case has 200 and the weakly unstable case 100, each stratified approximately in proportion to registered group counts; no post-hoc selection",
        "timer": "time.perf_counter around each online step including filter update, direction/certificate update when scheduled, and output action; record generation and I/O excluded",
        "includes": "FI online path and the required HS comparison/fallback; PC threshold baselines excluded",
        "cache_policy": "clear exact elementary and trigger caches between trajectories; one atomic checkpoint per pre-registered trajectory; reruns resume missing IDs only",
        "case_summary": summary,
        "rows_csv": csv_path.name,
    }
    (OUTPUT / "fi_online_timing.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
