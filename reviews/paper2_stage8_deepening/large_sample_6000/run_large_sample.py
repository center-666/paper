# /// script
# dependencies = ["numpy>=2.5,<2.6", "scipy>=1.18,<1.19"]
# ///
"""Registered, resumable 3,000 + 3,000 Monte Carlo expansion for paper 2."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from concurrent.futures import ProcessPoolExecutor, as_completed
import csv
from decimal import Decimal
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import subprocess
import tempfile
import time
import traceback
import uuid

for variable in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
import scipy
from scipy.stats import t as student_t

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
REVIEW_ROOT = TASK.parent
STAGE8_CODE = TASK / "code"
STAGE7 = REVIEW_ROOT / "paper2_stage7_confirmation"
STAGE7_CODE = STAGE7 / "code"
sys.path.insert(0, str(STAGE7_CODE))
sys.path.insert(0, str(STAGE8_CODE))

import experiment as tank_experiment
import engine as v2_engine

TANK = tank_experiment
TANK_SPEC = json.loads((TASK / "registration.json").read_text(encoding="utf-8"))
V2_SPEC = json.loads((STAGE7 / "registration.json").read_text(encoding="utf-8"))
OUT = HERE / "results"
CACHE = Path(tempfile.gettempdir()) / "paper2-large-sample-6000-0244d1a8"
REGISTRATION = HERE / "registration.json"

WORKERS = 12
CHUNK_SIZE = 10
TANK_SEED = 202612020101
V2_SEED = 202612020102
CALIBRATION_SEED = 202612020103
CONDITIONAL_TOLERANCE = 1e-10

TANK_GROUPS = {
    "health": {"count": 600, "amplitude": 0.0, "onset": 50, "rng_group": 0},
    "strong_positive": {"count": 500, "amplitude": 0.35, "onset": 50, "rng_group": 1},
    "strong_negative": {"count": 500, "amplitude": -0.35, "onset": 50, "rng_group": 2},
    "transition_positive": {"count": 500, "amplitude": 0.25, "onset": 50, "rng_group": 3},
    "transition_negative": {"count": 500, "amplitude": -0.25, "onset": 50, "rng_group": 4},
    "weak_positive": {"count": 200, "amplitude": 0.032, "onset": 50, "rng_group": 5},
    "weak_negative": {"count": 200, "amplitude": -0.032, "onset": 50, "rng_group": 6},
}
V2_GROUPS = {
    "strong_early": {"count": 1000, "amplitude": 0.25, "onset": 50, "case": 0},
    "strong_late": {"count": 1000, "amplitude": 0.25, "onset": 96, "case": 1},
    "weak_early": {"count": 200, "amplitude": 0.10, "onset": 50, "case": 2},
    "weak_late": {"count": 200, "amplitude": 0.10, "onset": 96, "case": 3},
    "health": {"count": 600, "amplitude": 0.0, "onset": 50, "case": 4},
}

TANK_PC_NAMES = ("PC-0", "PC-95", "PC-99.5")
TANK_METHODS = ("NOM", "PC-0", "PC-95", "PC-99.5", "HS", "FI")


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json_atomic(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                         encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def write_csv_atomic(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"Refusing to write an empty CSV: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def load_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def source_paths() -> list[Path]:
    return [
        HERE / "run_large_sample.py",
        TASK / "registration.json",
        TASK / "config" / "confirmation_protocol.json",
        TASK / "config" / "plants.json",
        STAGE8_CODE / "experiment.py",
        STAGE8_CODE / "signed_certify.py",
        STAGE8_CODE / "propagation.py",
        STAGE7 / "registration.json",
        STAGE7_CODE / "engine.py",
        STAGE7_CODE / "common.py",
        STAGE7 / "config" / "confirmation_protocol.json",
        REVIEW_ROOT / "paper2_stage7_fixed_amplitude_20261122" / "fixed_amplitude.py",
        REVIEW_ROOT / "paper2_stage7_fixed_amplitude_20261122" / "direction_cache_corrected.py",
        REVIEW_ROOT / "paper2_stage6_vector_correction_20261122" / "pilot_v2.py",
        REVIEW_ROOT / "paper2_stage6_vector_correction_20261122" / "vector_record.py",
        REVIEW_ROOT / "paper2_stage6_vector_correction_20261122" / "exact_linear.py",
        REVIEW_ROOT / "paper2_stage6_vector_correction_20261122" / "model.json",
        REVIEW_ROOT / "paper2_stage4_certified_correction_20261122" / "certificate.py",
        REVIEW_ROOT / "paper2_stage4_certified_correction_20261122" / "interval_arithmetic.py",
        REVIEW_ROOT / "paper2_stage5_certification_acceleration_20261122" / "strong_concavity.py",
    ]


def register() -> None:
    if REGISTRATION.exists():
        raise FileExistsError(f"A large-sample registration already exists: {REGISTRATION}")
    paths = source_paths()
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing registered inputs: " + ", ".join(missing))

    registration = {
        "protocol": "large_sample_6000_v1",
        "source_commit": subprocess_commit(),
        "seed_policy": "NumPy SeedSequence([root_seed, fixed_group_id, episode_index]); one independent public trajectory per row",
        "root_seeds": {"two_tank": TANK_SEED, "weakly_unstable": V2_SEED, "calibration": CALIBRATION_SEED},
        "workers": WORKERS,
        "chunk_size": CHUNK_SIZE,
        "steps": 608,
        "two_tank": TANK_GROUPS,
        "weakly_unstable": V2_GROUPS,
        "calibration": {"normal_trajectories": 2000, "confidence_levels": [0.95, 0.995],
                        "statistic": "maximum MLE score across the four registered update times per independent normal trajectory",
                        "quantile_rule": "nearest-rank ceiling(quantile*n) order statistic"},
        "statistics": {"pairwise_interval": "two-sided Student-t 95% interval over paired independent trajectories",
                       "conditional_step_tolerance": CONDITIONAL_TOLERANCE,
                       "coverage_event": "no true-parameter omission at any registered update time in that trajectory"},
        "runtime": {"python": sys.version, "numpy": np.__version__, "scipy": scipy.__version__,
                    "logical_processors": os.cpu_count()},
        "inputs_sha256": {path.relative_to(REVIEW_ROOT).as_posix(): file_digest(path) for path in paths},
    }
    write_json_atomic(REGISTRATION, registration)
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"Registered {sum(v['count'] for v in TANK_GROUPS.values())} two-tank, "
          f"{sum(v['count'] for v in V2_GROUPS.values())} V2 and 2,000 calibration trajectories.", flush=True)


def subprocess_commit() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=REVIEW_ROOT.parent,
                          check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def validate_registration() -> dict:
    if not REGISTRATION.exists():
        raise FileNotFoundError("Run the register phase before launching simulations.")
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    current = {path.relative_to(REVIEW_ROOT).as_posix(): file_digest(path) for path in source_paths()}
    if registration["inputs_sha256"] != current:
        raise ValueError("A registered simulation input changed; do not reuse its cache.")
    if registration["runtime"]["numpy"] != np.__version__ or registration["runtime"]["scipy"] != scipy.__version__:
        raise ValueError("NumPy or SciPy version differs from the registered runtime.")
    return registration


def chunk_path(phase: str, group: str, chunk_index: int) -> Path:
    return CACHE / phase / group / f"chunk-{chunk_index:04d}.json"


def publish_chunk(path: Path, manifest_digest: str, rows: list[dict], curve_sum=None) -> None:
    payload = {"registration_sha256": manifest_digest, "rows": rows}
    if curve_sum is not None:
        payload["curve_sum"] = np.asarray(curve_sum, dtype=float).tolist()
    write_json_atomic(path, payload)


def validate_chunk(path: Path, manifest_digest: str) -> dict | None:
    if not path.exists():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("registration_sha256") != manifest_digest:
        raise ValueError(f"Checkpoint registration mismatch: {path}")
    return payload


def score_calibration_trajectory(index: int) -> dict:
    public, _ = TANK.record(CALIBRATION_SEED, 0, index, 0.0)
    method = TANK.Methods(Decimal(TANK_SPEC["strong"]), "Infinity", "M1")
    scores = []
    for frame in public[:TANK.TIMES[-1] + 1]:
        _, query, _, _ = method.step(frame)
        if query is not None:
            scores.append(query["score"])
    if len(scores) != len(TANK.TIMES):
        raise ArithmeticError(f"Calibration trajectory {index} has an incomplete query history.")
    return {"index": index, **{f"score_t{time}": score for time, score in zip(TANK.TIMES, scores)},
            "max_score": str(max(map(Decimal, scores)))}


def calibration_chunk(job: tuple[int, int, int, str]) -> str:
    chunk_index, start, stop, identity = job
    path = chunk_path("calibration", "health", chunk_index)
    cached = validate_chunk(path, identity)
    if cached is not None:
        return str(path)
    started = time.perf_counter()
    rows = [score_calibration_trajectory(index) for index in range(start, stop)]
    publish_chunk(path, identity, rows)
    print(f"calibration {start}:{stop} finished in {time.perf_counter()-started:.1f}s", flush=True)
    return str(path)


def load_cached_rows(phase: str, group: str) -> list[dict]:
    rows = []
    for path in sorted((CACHE / phase / group).glob("chunk-*.json")):
        payload = validate_chunk(path, json.loads(REGISTRATION.read_text(encoding="utf-8"))["registration_sha256"])
        rows.extend(payload["rows"])
    return rows


def run_calibration(workers: int) -> dict:
    validate_registration()
    identity = registration_identity()
    count = registration["calibration"]["normal_trajectories"]
    chunks = []
    for chunk_index, start in enumerate(range(0, count, CHUNK_SIZE)):
        stop = min(start + CHUNK_SIZE, count)
        path = chunk_path("calibration", "health", chunk_index)
        if validate_chunk(path, identity) is None:
            chunks.append((chunk_index, start, stop, identity))
    print(f"Calibration trajectories queued: {len(chunks)*CHUNK_SIZE} maximum, {workers} workers.", flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(calibration_chunk, job) for job in chunks]
        for future in as_completed(futures):
            future.result()
    rows = sorted(load_cached_rows("calibration", "health"), key=lambda row: int(row["index"]))
    if len(rows) != count or [int(row["index"]) for row in rows] != list(range(count)):
        raise ArithmeticError(f"Calibration cache has {len(rows)} rows, expected {count} unique IDs.")
    write_csv_atomic(OUT / "calibration_scores.csv", rows)

    ordered = sorted(Decimal(row["max_score"]) for row in rows)
    thresholds = {}
    for label, quantile in (("PC-95", .95), ("PC-99.5", .995)):
        rank = math.ceil(quantile * count)
        thresholds[label] = {"rank_1_based": rank, "quantile": quantile,
                             "threshold": str(ordered[rank - 1])}
    calibration = {"registration_sha256": identity, "n": count,
                   "definition": "per-trajectory maximum MLE score over the four registered update times",
                   "thresholds": thresholds}
    write_json_atomic(OUT / "calibration_thresholds.json", calibration)
    return calibration


def load_thresholds(identity: str) -> dict:
    path = OUT / "calibration_thresholds.json"
    if not path.exists():
        raise FileNotFoundError("Complete the registered 2,000-trajectory calibration first.")
    result = json.loads(path.read_text(encoding="utf-8"))
    if result["registration_sha256"] != identity or result["n"] != 2000:
        raise ValueError("The threshold file does not match the current large-sample registration.")
    return {"PC-0": "0", "PC-95": result["thresholds"]["PC-95"]["threshold"],
            "PC-99.5": result["thresholds"]["PC-99.5"]["threshold"]}


def empty_point_metrics() -> dict:
    return {"loss": 0.0, "conditional": 0.0, "single_step_negative": 0,
            "conditional_negative": False, "any_action": 0, "nonzero_steps": 0}


def evaluate_tank_points(public: list, states: list, bias: float, cap: Decimal,
                         thresholds: dict[str, str]) -> dict:
    method = TANK.Methods(cap, "0", mode="M1")
    branches = {name: (np.zeros(2), 0.0) for name in thresholds}
    metrics = {name: empty_point_metrics() for name in thresholds}
    hashes = {name: hashlib.sha256() for name in thresholds}
    unit_response = np.zeros(2)
    start, end = 50, 561

    for frame, state in zip(public, states, strict=True):
        time_index, sent, center, payload = frame
        _, query, gain, transition = method.step(frame)
        active_attack = bool(sent and time_index >= start)
        unit_response = transition @ unit_response + (gain if active_attack else 0.0)
        bias_response = bias * unit_response

        score = Decimal(query["score"]) if query is not None else None
        for name, (point, point_bias) in list(branches.items()):
            point = transition @ point + (gain * point_bias if sent else 0.0)
            if query is not None:
                if score > Decimal(thresholds[name]):
                    # Methods.step has already clipped the shared proposal.
                    point, point_bias = method.point.copy(), method.b
                else:
                    point, point_bias = np.zeros(2), 0.0
            point, actual = TANK.point_output(method.monitor, point)
            branches[name] = (point, point_bias)
            action = np.asarray(actual, dtype=float)
            hashes[name].update(np.asarray(actual, dtype=">f8").tobytes())
            metric = metrics[name]
            nonzero = bool(any(actual))
            metric["any_action"] += int(nonzero)
            if start <= time_index <= end:
                conditional = float(2 * bias_response @ action - action @ action)
                error = state - method.monitor + action
                metric["loss"] += float(error @ error)
                metric["conditional"] += conditional
                metric["single_step_negative"] += int(conditional < -CONDITIONAL_TOLERANCE)
                metric["nonzero_steps"] += int(nonzero)

    for metric in metrics.values():
        metric["conditional_negative"] = metric["conditional"] < -CONDITIONAL_TOLERANCE
    return {name: {**metric, "actions_sha256": hashes[name].hexdigest()}
            for name, metric in metrics.items()}


def evaluate_tank_certified(public: list, states: list, bias: float, cap: Decimal) -> dict:
    method = TANK.Methods(cap, "Infinity", mode="paired")
    metrics = {name: empty_point_metrics() | {"bound_sum": 0.0, "useful_steps": 0,
                                              "end_useful": False, "first_useful": None}
               for name in ("NOM", "HS", "FI")}
    prior = np.zeros(2)
    unit_response = np.zeros(2)
    bounds_curve = []
    misses = checked = risk_violations = 0
    update_seconds = []
    start, end = 50, 561

    for frame, state in zip(public, states, strict=True):
        time_index, sent, center, payload = frame
        actions, query, gain, transition = method.step(frame)
        if query is not None:
            update_seconds.append(float(query["seconds"]))
        active_attack = bool(sent and time_index >= start)
        unit_response = transition @ unit_response + (gain if active_attack else 0.0)
        bias_response = bias * unit_response
        observation = (payload - (bias if active_attack else 0.0)) if sent else center
        candidate_mean = prior + gain * (observation - prior[0])
        direct_error = method.monitor - candidate_mean - bias_response
        if np.max(np.abs(direct_error)) > 1e-9:
            raise ArithmeticError(f"Independent conditional filter mismatch at time {time_index}.")
        prior = TANK.A @ candidate_mean + TANK.B @ TANK.control(time_index)

        onset_index = bisect_left(method.core.send_times, start)
        kept = method.intervals is None or (
            onset_index in method.intervals and
            method.intervals[onset_index][0] <= TANK.F(str(bias)) <= method.intervals[onset_index][1]
        )
        misses += int(not kept)
        actions["NOM"] = (TANK.ZERO, None)
        bound_row = [float(actions["M2"][1]), float(actions["M3"][1])]
        bounds_curve.append(bound_row)

        for name, (actual, lower_bound) in (("NOM", actions["NOM"]),
                                             ("HS", actions["M2"]),
                                             ("FI", actions["M3"])):
            action = np.asarray(actual, dtype=float)
            metric = metrics[name]
            nonzero = bool(any(actual))
            metric["any_action"] += int(nonzero)
            if lower_bound is not None and nonzero and kept:
                checked += 1
                actual_conditional = float(2 * bias_response @ action - action @ action)
                risk_violations += int(actual_conditional + 1e-10 < float(lower_bound))
            if start <= time_index <= end:
                conditional = float(2 * bias_response @ action - action @ action)
                error = state - method.monitor + action
                metric["loss"] += float(error @ error)
                metric["conditional"] += conditional
                metric["single_step_negative"] += int(conditional < -CONDITIONAL_TOLERANCE)
                metric["nonzero_steps"] += int(nonzero)
                if lower_bound is not None:
                    metric["bound_sum"] += float(lower_bound)
                    useful = float(lower_bound) >= float(TANK.USEFUL)
                    metric["useful_steps"] += int(useful)
                    if useful and metric["first_useful"] is None:
                        metric["first_useful"] = time_index
                    if time_index == end:
                        metric["end_useful"] = useful

    for metric in metrics.values():
        metric["conditional_negative"] = metric["conditional"] < -CONDITIONAL_TOLERANCE
    return {"metrics": metrics, "coverage_misses": misses,
            "certificate_checks": checked, "certificate_risk_violations": risk_violations,
            "update_seconds": update_seconds, "bounds": bounds_curve}


def flatten_tank_run(group: str, index: int, spec: dict, calibration: dict) -> tuple[dict, list | None]:
    wall_start = time.perf_counter()
    cpu_start = time.process_time()
    public, states = TANK.record(TANK_SEED, spec["rng_group"], index, spec["amplitude"])
    simulation_seconds = time.perf_counter() - wall_start
    cap = Decimal(TANK_SPEC["strong"])
    paired_start = time.perf_counter()
    certified = evaluate_tank_certified(public, states, spec["amplitude"], cap)
    paired_evaluation_seconds = time.perf_counter() - paired_start
    point_start = time.perf_counter()
    point = evaluate_tank_points(public, states, spec["amplitude"], cap,
                                 load_thresholds(registration_identity()))
    point_family_seconds = time.perf_counter() - point_start
    metrics = certified["metrics"]
    baseline = metrics["NOM"]["loss"]
    row = {"id": f"{group}-{index:04d}", "group": group, "index": index,
           "bias_cm": spec["amplitude"], "onset": spec["onset"],
           "steps": len(public), "simulation_seconds": simulation_seconds,
           "paired_evaluation_seconds": paired_evaluation_seconds,
           "point_family_evaluation_seconds": point_family_seconds,
           "end_to_end_cpu_seconds": time.process_time() - cpu_start,
           "coverage_misses": certified["coverage_misses"],
           "certificate_checks": certified["certificate_checks"],
           "certificate_risk_violations": certified["certificate_risk_violations"],
           "mean_update_seconds": (sum(certified["update_seconds"]) / len(certified["update_seconds"])
                                   if certified["update_seconds"] else 0.0)}
    for name in ("HS", "FI"):
        metric = metrics[name]
        row[f"{name}_loss"] = metric["loss"]
        row[f"{name}_actual_gain"] = baseline - metric["loss"]
        row[f"{name}_conditional_gain"] = metric["conditional"]
        row[f"{name}_single_step_negative_count"] = metric["single_step_negative"]
        row[f"{name}_conditional_negative"] = metric["conditional_negative"]
        row[f"{name}_useful_steps"] = metric["useful_steps"]
        row[f"{name}_end_useful"] = metric["end_useful"]
        row[f"{name}_first_useful"] = metric["first_useful"]
        row[f"{name}_nonzero_steps"] = metric["nonzero_steps"]
    for name in TANK_PC_NAMES:
        metric = point[name]
        row[f"{name}_loss"] = metric["loss"]
        row[f"{name}_actual_gain"] = baseline - metric["loss"]
        row[f"{name}_conditional_gain"] = metric["conditional"]
        row[f"{name}_single_step_negative_count"] = metric["single_step_negative"]
        row[f"{name}_conditional_negative"] = metric["conditional_negative"]
        row[f"{name}_any_action"] = metric["any_action"]
        row[f"{name}_nonzero_steps"] = metric["nonzero_steps"]
    curve = None
    if group == "strong_positive":
        bounds = np.asarray(certified["bounds"], dtype=float)
        useful_curve = np.maximum(bounds[50:562, :], 0.0).cumsum(axis=0)
        curve = useful_curve.tolist()
    return row, curve


def evaluate_v2_audited(public: list, private: list, bias: float, onset: int) -> dict:
    online = v2_engine.Online({})
    start = onset if bias != 0 else 50
    end = start + 511
    method_names = ("NOM", "HS", "FI")
    metrics = {name: empty_point_metrics() | {"bound_sum": 0.0, "useful_steps": 0,
                                              "end_useful": False, "first_useful": None}
               for name in method_names}
    state_estimate = np.zeros(2)
    unit_response = np.zeros(2)
    opportunity = 0.0
    misses = risk_violations = certificate_checks = 0
    update_seconds = []

    for frame, error in zip(public, private, strict=True):
        time_index, sent, reference, payload = frame
        actions, query, prior, gain, transition = online.step(frame)
        if query is not None:
            update_seconds.append(float(query["seconds"]))
        active_attack = bool(time_index >= onset and sent and bias != 0)
        unit_response = transition @ unit_response + (gain if active_attack else 0.0)
        mu_prior = v2_engine.A @ state_estimate
        innovation = ((payload if sent else reference) + (prior[0] - mu_prior[0])
                      - (bias if active_attack else 0.0))
        candidate_mean = mu_prior + gain * innovation
        bias_response = bias * unit_response
        direct_error = online.monitor - candidate_mean - bias_response
        if np.max(np.abs(direct_error)) > v2_engine.ABS_TOL + v2_engine.REL_TOL * np.max(np.abs(bias_response)):
            raise ArithmeticError(f"V2 independent conditional filter mismatch at time {time_index}.")
        state_estimate = candidate_mean

        kept = not online.envelope.constraints or (
            time_index >= onset and online.envelope.contains_truth_amplitude(onset, Decimal(str(bias)))
        )
        misses += int(not kept)
        actions["NOM"] = (v2_engine.ZERO, None, False)
        for name, (actual, lower_bound, _) in (("NOM", actions["NOM"]),
                                                ("HS", actions["M2"]),
                                                ("FI", actions["M3"])):
            action = np.asarray(actual, dtype=float)
            metric = metrics[name]
            nonzero = bool(any(actual))
            metric["any_action"] += int(nonzero)
            if lower_bound is not None:
                assert sum(map(abs, actual)) <= v2_engine.CAP
                conditional = float(2 * bias_response @ action - action @ action)
                risk_violations += int(kept and conditional + v2_engine.ABS_TOL < float(lower_bound))
                certificate_checks += int(kept and nonzero)
            if start <= time_index <= end:
                conditional = float(2 * bias_response @ action - action @ action)
                metric["loss"] += float((error + action) @ (error + action))
                metric["conditional"] += conditional
                metric["single_step_negative"] += int(conditional < -CONDITIONAL_TOLERANCE)
                metric["nonzero_steps"] += int(nonzero)
                if lower_bound is not None:
                    metric["bound_sum"] += float(lower_bound)
                    useful = float(lower_bound) >= float(v2_engine.USEFUL)
                    metric["useful_steps"] += int(useful)
                    if useful and metric["first_useful"] is None:
                        metric["first_useful"] = time_index
                    if time_index == end:
                        metric["end_useful"] = useful
        if start <= time_index <= end:
            opportunity += float(bias_response @ bias_response)

    for metric in metrics.values():
        metric["conditional_negative"] = metric["conditional"] < -CONDITIONAL_TOLERANCE
    return {"metrics": metrics, "coverage_misses": misses,
            "certificate_checks": certificate_checks,
            "certificate_risk_violations": risk_violations,
            "update_seconds": update_seconds, "opportunity": opportunity}


def flatten_v2_run(group: str, index: int, spec: dict) -> dict:
    wall_start = time.perf_counter()
    cpu_start = time.process_time()
    public, private = v2_engine.simulate(V2_SEED, spec["case"], index, spec["amplitude"], spec["onset"])
    simulation_seconds = time.perf_counter() - wall_start
    evaluation_start = time.perf_counter()
    audited = evaluate_v2_audited(public, private, spec["amplitude"], spec["onset"])
    evaluation_seconds = time.perf_counter() - evaluation_start
    baseline = audited["metrics"]["NOM"]["loss"]
    row = {"id": f"{group}-{index:04d}", "group": group, "index": index,
           "bias": spec["amplitude"], "onset": spec["onset"], "steps": len(public),
           "simulation_seconds": simulation_seconds,
           "paired_evaluation_seconds": evaluation_seconds,
           "end_to_end_cpu_seconds": time.process_time() - cpu_start,
           "coverage_misses": audited["coverage_misses"],
           "certificate_checks": audited["certificate_checks"],
           "certificate_risk_violations": audited["certificate_risk_violations"],
           "mean_update_seconds": (sum(audited["update_seconds"]) / len(audited["update_seconds"])
                                   if audited["update_seconds"] else 0.0)}
    for name in ("HS", "FI"):
        metric = audited["metrics"][name]
        row[f"{name}_loss"] = metric["loss"]
        row[f"{name}_actual_gain"] = baseline - metric["loss"]
        row[f"{name}_conditional_gain"] = metric["conditional"]
        row[f"{name}_single_step_negative_count"] = metric["single_step_negative"]
        row[f"{name}_conditional_negative"] = metric["conditional_negative"]
        row[f"{name}_useful_steps"] = metric["useful_steps"]
        row[f"{name}_end_useful"] = metric["end_useful"]
        row[f"{name}_first_useful"] = metric["first_useful"]
        row[f"{name}_nonzero_steps"] = metric["nonzero_steps"]
    return row


def registration_identity() -> str:
    return file_digest(REGISTRATION)


def cache_root() -> Path:
    return CACHE / registration_identity()


def run_chunk(job: tuple) -> str:
    phase, group, chunk_index, start, stop, thresholds = job
    manifest_digest = registration_identity()
    path = cache_root() / phase / group / f"chunk-{chunk_index:04d}.json"
    if validate_chunk(path, manifest_digest) is not None:
        return str(path)

    started = time.perf_counter()
    rows = []
    curve_sum = None
    if phase == "case1":
        spec = TANK_GROUPS[group]
        for index in range(start, stop):
            row, curve = flatten_tank_run(group, index, spec, thresholds)
            rows.append(row)
            if curve is not None:
                curve_array = np.asarray(curve, dtype=float)
                curve_sum = curve_array if curve_sum is None else curve_sum + curve_array
    elif phase == "case2":
        spec = V2_GROUPS[group]
        for index in range(start, stop):
            rows.append(flatten_v2_run(group, index, spec))
    elif phase == "calibration":
        for index in range(start, stop):
            rows.append(score_calibration_trajectory(index))
    else:
        raise ValueError(f"Unknown batch phase {phase!r}")

    publish_chunk(path, manifest_digest, rows, curve_sum)
    print(f"{phase}/{group} {start}:{stop} done, {time.perf_counter()-started:.1f}s", flush=True)
    return str(path)


def phase_jobs(phase: str, thresholds: dict | None = None) -> list[tuple]:
    if phase == "calibration":
        groups, total = {"normal_calibration": 2000}, 2000
    elif phase == "case1":
        groups = {name: spec["count"] for name, spec in TANK_GROUPS.items()}
    elif phase == "case2":
        groups = {name: spec["count"] for name, spec in V2_GROUPS.items()}
    else:
        raise ValueError(phase)

    jobs = []
    for group, count in groups.items():
        for chunk_index, start in enumerate(range(0, count, CHUNK_SIZE)):
            stop = min(start + CHUNK_SIZE, count)
            cache_group = "health" if phase == "calibration" else group
            path = cache_root() / phase / cache_group / f"chunk-{chunk_index:04d}.json"
            if validate_chunk(path, registration_identity()) is None:
                jobs.append((phase, cache_group, chunk_index, start, stop, thresholds or {}))
    return jobs


def run_phase(phase: str, workers: int, thresholds: dict | None = None) -> None:
    jobs = phase_jobs(phase, thresholds)
    total = sum(stop - start for _, _, _, start, stop, _ in jobs)
    print(f"Starting {phase}: {total} trajectories remain across {len(jobs)} chunks, {workers} workers.",
          flush=True)
    if not jobs:
        return
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(run_chunk, job) for job in jobs]
        finished = 0
        for future in as_completed(futures):
            future.result()
            finished += 1
            if finished % 20 == 0 or finished == len(futures):
                print(f"{phase}: completed {finished}/{len(futures)} chunks", flush=True)


def read_phase_chunks(phase: str, group: str) -> list[dict]:
    rows = []
    folder = cache_root() / phase / group
    for path in sorted(folder.glob("chunk-*.json")):
        payload = validate_chunk(path, registration_identity())
        if payload is None:
            continue
        rows.extend(payload["rows"])
    return rows


def confidence_interval(values: list[float]) -> list[float]:
    values = np.asarray(values, dtype=float)
    if len(values) <= 1:
        mean = float(values.mean()) if len(values) else 0.0
        return [mean, mean]
    half_width = float(student_t.ppf(.975, len(values) - 1) * values.std(ddof=1) / np.sqrt(len(values)))
    mean = float(values.mean())
    return [mean - half_width, mean + half_width]


def summarize_method(rows: list[dict], method: str, covered_only: bool = False) -> dict:
    selected = [row for row in rows if not covered_only or row["coverage_misses"] == 0]
    return {
        "episodes": len(selected),
        "mean_actual_gain": float(np.mean([row[f"{method}_actual_gain"] for row in selected])) if selected else 0.0,
        "actual_gain_95_t_interval": confidence_interval([row[f"{method}_actual_gain"] for row in selected]),
        "mean_conditional_gain": float(np.mean([row[f"{method}_conditional_gain"] for row in selected])) if selected else 0.0,
        "cumulative_conditional_degradation_episodes": sum(bool(row[f"{method}_conditional_negative"]) for row in selected),
        "single_step_conditional_degradation_steps": sum(int(row[f"{method}_single_step_negative_count"]) for row in selected),
        "single_step_degradation_episodes": sum(int(row[f"{method}_single_step_negative_count"] > 0) for row in selected),
    }


def summarize_group(rows: list[dict], case_name: str, group: str) -> dict:
    rows = [row for row in rows if row["group"] == group]
    methods = ("HS", "FI") if case_name == "case2" else ("HS", "FI", *TANK_PC_NAMES)
    result = {"n": len(rows), "bias_values": sorted({row["bias_cm"] if case_name == "case1" else row["bias"] for row in rows}),
              "coverage_misses": sum(int(row["coverage_misses"]) for row in rows),
              "certificate_checks": sum(int(row["certificate_checks"]) for row in rows),
              "certificate_risk_violations": sum(int(row["certificate_risk_violations"]) for row in rows),
              "mean_end_to_end_cpu_seconds": float(np.mean([row["end_to_end_cpu_seconds"] for row in rows])),
              "mean_simulation_wall_seconds": float(np.mean([row["simulation_seconds"] for row in rows]))}
    result["mean_paired_evaluation_seconds"] = float(np.mean([row["paired_evaluation_seconds"] for row in rows]))
    result["mean_update_seconds"] = float(np.mean([row["mean_update_seconds"] for row in rows]))
    result["methods"] = {}
    for method in methods:
        summary = summarize_method(rows, method)
        if method in ("HS", "FI"):
            useful = [int(row[f"{method}_useful_steps"]) for row in rows]
            summary.update({
                "effective_episodes": sum(value > 0 for value in useful),
                "mean_effective_steps": float(np.mean(useful)),
                "end_effective_episodes": sum(bool(row[f"{method}_end_useful"]) for row in rows),
                "mean_nonzero_steps": float(np.mean([row[f"{method}_nonzero_steps"] for row in rows])),
            })
        elif method in TANK_PC_NAMES:
            summary["any_action_episodes"] = sum(int(row[f"{method}_any_action"] > 0) for row in rows)
            summary["mean_nonzero_steps"] = float(np.mean([row[f"{method}_nonzero_steps"] for row in rows]))
        result["methods"][method] = summary

    paired = []
    for row in rows:
        paired.append(row["FI_actual_gain"] - row["HS_actual_gain"])
    result["FI_minus_HS_paired_gain"] = {
        "mean": float(np.mean(paired)),
        "95_t_interval": confidence_interval(paired),
    }
    covered = [row for row in rows if row["coverage_misses"] == 0]
    result["simultaneous_coverage_subset"] = {
        "episodes": len(covered),
        "FI": summarize_method(rows, "FI", covered_only=True),
    }
    if case_name == "case2":
        result["early_end_effective"] = sum(bool(row["FI_end_useful"]) for row in rows)
    return result


def write_summary() -> dict:
    registration = validate_registration()
    identity = registration_identity()
    calibration_rows = read_phase_chunks("calibration", "health")
    if len(calibration_rows) != 2000:
        raise ValueError(f"Calibration cache has {len(calibration_rows)} rows, expected 2000.")
    calibration_rows.sort(key=lambda row: int(row["index"]))
    write_csv_atomic(OUT / "calibration_scores.csv", calibration_rows)
    sorted_scores = sorted(Decimal(row["max_score"]) for row in calibration_rows)
    rank95 = math.ceil(.95 * 2000)
    rank995 = math.ceil(.995 * 2000)
    thresholds = {"PC-95": {"rank_1_based": rank95, "threshold": str(sorted_scores[rank95 - 1])},
                  "PC-99.5": {"rank_1_based": rank995, "threshold": str(sorted_scores[rank995 - 1])}}
    write_json_atomic(OUT / "calibration_thresholds.json", {"registration_sha256": identity,
                       "n": 2000, "order_statistic_rule": "nearest-rank ceil(q*n)", "thresholds": thresholds})

    tank_rows = [row for group in TANK_GROUPS for row in read_phase_chunks("case1", group)]
    v2_rows = [row for group in V2_GROUPS for row in read_phase_chunks("case2", group)]
    if len(tank_rows) != 3000 or len(v2_rows) != 3000:
        raise ValueError(f"Run cache count mismatch: two-tank={len(tank_rows)}, V2={len(v2_rows)}")
    tank_rows.sort(key=lambda row: row["id"])
    v2_rows.sort(key=lambda row: row["id"])
    write_csv_atomic(OUT / "two_tank_runs.csv", tank_rows)
    write_csv_atomic(OUT / "weak_v2_runs.csv", v2_rows)

    summaries = {
        "registration_sha256": identity,
        "total_independent_simulations": 8000,
        "calibration_pool_n": 2000,
        "thresholds": thresholds,
        "case1": {group: summarize_group(tank_rows, "case1", group) for group in TANK_GROUPS},
        "case2": {group: summarize_group(v2_rows, "case2", group) for group in V2_GROUPS},
    }
    # The two tables pool only their registered attack cells, keeping nominal and weak-signal cells separate.
    tank_attacks = [row for row in tank_rows if row["group"] in {
        "strong_positive", "strong_negative", "transition_positive", "transition_negative"}]
    v2_large = [row for row in v2_rows if row["group"] in ("strong_early", "strong_late")]
    summaries["table1_attack_denominator"] = len(tank_attacks)
    summaries["table1_cumulative_conditional_degradation"] = {
        method: sum(bool(row[f"{method}_conditional_negative"]) for row in tank_attacks)
        for method in ("PC-0", "PC-95", "PC-99.5", "HS", "FI")}
    summaries["table2_attack_denominator"] = len(v2_large)
    summaries["table2_cumulative_conditional_degradation"] = {
        method: sum(bool(row[f"{method}_conditional_negative"]) for row in v2_large)
        for method in ("HS", "FI")}

    positive = [row for row in tank_rows if row["group"] == "strong_positive"]
    curve_chunks = []
    for path in sorted((cache_root() / "case1" / "strong_positive").glob("chunk-*.json")):
        payload = validate_chunk(path, identity)
        if payload and "curve_sum" in payload:
            curve_chunks.append(np.asarray(payload["curve_sum"], dtype=float))
    if len(positive) != 500 or len(curve_chunks) != math.ceil(500 / CHUNK_SIZE):
        raise ValueError("The 500-run curve cache is incomplete.")
    mean_curve = np.sum(curve_chunks, axis=0) / 500.0
    curve_rows = [{"time": 50 + index,
                   "HS_mean_cumulative_conditional_lower_bound": mean_curve[index, 0],
                   "FI_mean_cumulative_conditional_lower_bound": mean_curve[index, 1]}
                  for index in range(512)]
    write_csv_atomic(OUT / "two_tank_positive_large_mean_curve.csv", curve_rows)
    write_json_atomic(OUT / "batch_summary.json", summaries)

    audit = {
        "registration_sha256": identity,
        "rows": {"calibration": len(calibration_rows), "two_tank": len(tank_rows), "weakly_unstable": len(v2_rows)},
        "unique_ids": {"calibration": len({row["index"] for row in calibration_rows}),
                       "two_tank": len({row["id"] for row in tank_rows}),
                       "weakly_unstable": len({row["id"] for row in v2_rows})},
        "calibration_thresholds": thresholds,
        "certificate_coverage_misses": {
            "two_tank": sum(int(row["coverage_misses"]) for row in tank_rows),
            "weakly_unstable": sum(int(row["coverage_misses"]) for row in v2_rows)},
        "certificate_risk_violations": {
            "two_tank": sum(int(row["certificate_risk_violations"]) for row in tank_rows),
            "weakly_unstable": sum(int(row["certificate_risk_violations"]) for row in v2_rows)},
        "FI_single_step_negative_counts_all": {
            "two_tank": sum(int(row["FI_single_step_negative_count"]) for row in tank_rows),
            "weakly_unstable": sum(int(row["FI_single_step_negative_count"]) for row in v2_rows)},
        "FI_single_step_negative_counts_covered": {
            "two_tank": sum(int(row["FI_single_step_negative_count"]) for row in tank_rows if row["coverage_misses"] == 0),
            "weakly_unstable": sum(int(row["FI_single_step_negative_count"]) for row in v2_rows if row["coverage_misses"] == 0)},
        "FI_cumulative_conditional_degradation_all": {
            "two_tank": sum(bool(row["FI_conditional_negative"]) for row in tank_rows),
            "weakly_unstable": sum(bool(row["FI_conditional_negative"]) for row in v2_rows)},
        "FI_cumulative_conditional_degradation_covered": {
            "two_tank": sum(bool(row["FI_conditional_negative"]) for row in tank_rows if row["coverage_misses"] == 0),
            "weakly_unstable": sum(bool(row["FI_conditional_negative"]) for row in v2_rows if row["coverage_misses"] == 0)},
        "conditional_tolerance": CONDITIONAL_TOLERANCE,
        "computed_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
    }
    write_json_atomic(OUT / "batch_audit.json", audit)
    print("All batches summarized.", json.dumps(audit, ensure_ascii=False), flush=True)
    return summaries


def run_all(workers: int) -> None:
    registration = validate_registration()
    run_phase("calibration", workers)
    calibration_rows = read_phase_chunks("calibration", "health")
    if len(calibration_rows) != 2000:
        raise ValueError("Calibration stage did not produce exactly 2,000 independent trajectories.")
    write_csv_atomic(OUT / "calibration_scores.csv", sorted(calibration_rows, key=lambda row: int(row["index"])))
    write_json_atomic(OUT / "calibration_thresholds.json", load_thresholds_from_rows(calibration_rows))
    thresholds = load_thresholds(registration_identity())
    for phase in ("case1", "case2"):
        run_phase(phase, workers, thresholds if phase == "case1" else None)
    write_summary()


def smoke_test() -> None:
    """Exercise both audited evaluators using registered trajectories only."""
    old_tank_registration = json.loads((TASK / "registration.json").read_text(encoding="utf-8"))
    old_tank = json.loads((TASK / "results" / "confirmation" / "strong_positive-00.json").read_text(encoding="utf-8"))
    tank_public, tank_states = TANK.record(old_tank_registration["test_seed"], 0, 0, .35)
    if tank_public != old_tank["public"]:
        raise ArithmeticError("The two-tank smoke trajectory does not reproduce its frozen public record.")
    tank_result = evaluate_tank_certified(tank_public, tank_states, .35, Decimal(TANK_SPEC["strong"]))
    thresholds = {"PC-0": "0", "PC-95": "4.1168663291401967",
                  "PC-99.5": old_tank_registration["threshold"]}
    point_result = evaluate_tank_points(tank_public, tank_states, .35, Decimal(TANK_SPEC["strong"]), thresholds)
    frozen_point = old_tank["metrics"]["M1"]
    if abs(point_result["PC-99.5"]["loss"] - frozen_point["loss"]) > 1e-10:
        raise ArithmeticError("The multi-gate point evaluator does not reproduce the frozen PC-99.5 result.")
    if point_result["PC-99.5"]["actions_sha256"] != old_tank["actions_sha256"]["M1"]:
        raise ArithmeticError("The multi-gate point action hash differs from frozen PC-99.5.")
    if tank_result["coverage_misses"] or tank_result["certificate_risk_violations"]:
        raise ArithmeticError("Two-tank smoke trajectory failed its frozen certificate audit.")

    old_v2_registration = json.loads((STAGE7 / "registration.json").read_text(encoding="utf-8"))
    v2_public, v2_private = v2_engine.simulate(old_v2_registration["seed"], 0, 0, .25, 50)
    v2_result = evaluate_v2_audited(v2_public, v2_private, .25, 50)
    if v2_result["coverage_misses"] or v2_result["certificate_risk_violations"]:
        raise ArithmeticError("V2 smoke trajectory failed its frozen certificate audit.")
    print("Smoke test passed on registered 608-step trajectories.",
          {"two_tank_coverage_misses": tank_result["coverage_misses"],
           "two_tank_bound_violations": tank_result["certificate_risk_violations"],
           "point_gates": sorted(point_result),
           "v2_coverage_misses": v2_result["coverage_misses"],
           "v2_bound_violations": v2_result["certificate_risk_violations"]}, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("register", "smoke", "calibration", "case1", "case2", "summarize", "all"))
    parser.add_argument("--workers", type=int, default=WORKERS)
    options = parser.parse_args()
    if not 1 <= options.workers <= (os.cpu_count() or 1):
        raise ValueError("Worker count must be between 1 and the available logical processor count.")
    if options.stage == "register":
        register()
        return
    if options.stage == "smoke":
        smoke_test()
        return
    validate_registration()
    if options.stage == "calibration":
        run_phase("calibration", options.workers)
        rows = read_phase_chunks("calibration", "health")
        if len(rows) == 2000:
            calibration = load_thresholds_from_rows(rows)
            write_json_atomic(OUT / "calibration_thresholds.json", calibration)
        return
    if options.stage == "case1":
        thresholds = load_thresholds(registration_identity())
        run_phase("case1", options.workers, thresholds)
        return
    if options.stage == "case2":
        run_phase("case2", options.workers)
        return
    if options.stage == "summarize":
        write_summary()
        return
    run_all(options.workers)


def load_thresholds_from_rows(rows: list[dict]) -> dict:
    ordered = sorted(Decimal(row["max_score"]) for row in rows)
    thresholds = {}
    for label, quantile in (("PC-95", .95), ("PC-99.5", .995)):
        rank = math.ceil(quantile * len(rows))
        thresholds[label] = {"rank_1_based": rank, "quantile": quantile,
                             "threshold": str(ordered[rank - 1])}
    return {"registration_sha256": registration_identity(), "n": len(rows),
            "order_statistic_rule": "nearest-rank ceil(q*n)", "thresholds": thresholds}


if __name__ == "__main__":
    main()
