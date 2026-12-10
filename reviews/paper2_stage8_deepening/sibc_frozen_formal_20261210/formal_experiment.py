"""Paired formal two-tank simulations with fixed-direction SIBC."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from concurrent.futures import ProcessPoolExecutor, as_completed
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
from time import perf_counter

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
from flint import arb

from augmented_filter import AugmentedBiasFilter
from formal_method import FixedDirectionSIBC
from interval_guard import ball
from register_formal import verify
from simulate import control, generate

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
METHODS = ("NOM", "PC-0", "PC-window", "Augmented", "SIBC", "Oracle")
SEED = 202612103202
GROUPS = (("normal", 0, 0., 3000), ("large_positive", 1, .35, 500),
          ("large_negative", 2, -.35, 500), ("medium_positive", 3, .25, 500),
          ("medium_negative", 4, -.25, 500), ("weak_positive", 5, .032, 200),
          ("weak_negative", 6, -.032, 200))
TIMES = (127, 255, 383, 511)
CHUNK = 20


def plant_config():
    plant = json.loads((STAGE / "config/plants.json").read_text(encoding="utf-8"))["plants"]["industrial_two_tank"]
    plant["quantization_half_width"] = "0.011628232298833967"
    return plant


def clip_l1(vector):
    size = float(np.abs(vector).sum())
    return vector if size <= 1 else vector / size


def evaluate(seed, group_id, index, bias, threshold, *, plant=None, onset=50, epsilon=.001,
             queries=TIMES, cap=.35, use_bisection=False, retain_states=False):
    plant = plant_config() if plant is None else plant
    frames, states = generate(seed, group_id, index, bias, onset, plant)
    A, B, Q, covariance = (np.asarray(plant[name], dtype=float) for name in ("A", "B", "Q", "P0"))
    C = np.asarray(plant["C"], dtype=float).reshape(-1)
    R, Z = float(plant["R"][0][0]), float(plant["Z"])
    estimator = FixedDirectionSIBC(plant, cap, epsilon, queries, control, use_bisection=use_bisection)
    augmented = AugmentedBiasFilter(A, B, C, Q, R, covariance, Z)
    nominal_prior = np.zeros(2)
    true_prior = np.zeros(2)
    point_states = {"PC-0": np.zeros(2), "PC-window": np.zeros(2)}
    point_bias = {"PC-0": 0., "PC-window": 0.}
    arrays = np.zeros((len(frames), len(METHODS)), dtype=np.float64)
    conditional_gains = {name: [] for name in METHODS}
    activations = {name: [] for name in METHODS}
    estimates = np.zeros((len(frames), len(METHODS), 2), dtype=np.float64) if retain_states else None
    coverage_failures = coverage_unresolved = interval_failures = 0
    reasons = {}
    events = []
    timings = []
    query_times = []
    qlog = []
    nominal_discrepancy = 0.
    augmented_failures = 0
    for t, sent, center, payload in frames:
        gain = covariance @ C / (float(C @ covariance @ C) + R + (0 if sent else 1 / Z))
        transition = (np.eye(2) - np.outer(gain, C)) @ A
        posterior_covariance = (np.eye(2) - np.outer(gain, C)) @ covariance
        covariance = A @ posterior_covariance @ A.T + Q
        covariance = (covariance + covariance.T) / 2
        observation = payload if sent else center
        nominal = nominal_prior + gain * (observation - C @ nominal_prior)
        true_observation = payload - (bias if t >= onset else 0.) if sent else center
        true_posterior = true_prior + gain * (true_observation - C @ true_prior)
        nominal_prior = A @ nominal + B @ control(t)
        true_prior = A @ true_posterior + B @ control(t)
        delta = nominal - true_posterior

        online = estimator.step((t, sent, center, payload))
        reasons[online["reason"]] = reasons.get(online["reason"], 0) + 1
        timings.append(online["elapsed"])
        if t in queries:
            query_times.append(online.get("query_elapsed", 0.))
        if online["reason"] == "unavailable":
            raise ArithmeticError(f"SIBC unavailable at {t}: {online.get('error', '')}")
        nominal_discrepancy = max(nominal_discrepancy, float(np.max(np.abs(online["monitor"] - nominal))))
        if nominal_discrepancy > 1e-9:
            raise ArithmeticError("SIBC and nominal filter diverged")
        for name in point_states:
            point_states[name] = transition @ point_states[name] + (gain * point_bias[name] if sent else 0.)
        query = online["query"]
        if query is not None:
            qlog.append({"time": t, "score": query["score"], "onset": query["onset"],
                         "amplitude": query["amplitude"], "levels": query["levels"]})
            score = Decimal(query["score"])
            for name, limit in (("PC-0", 0.), ("PC-window", threshold)):
                if score > Decimal(str(limit)):
                    point_states[name] = np.asarray(query["point"], dtype=float)
                    point_bias[name] = float(query["amplitude"])
                else:
                    point_states[name] = np.zeros(2)
                    point_bias[name] = 0.
            guard = estimator.guard
            true_onset = bisect_left(guard.send_times, onset)
            likelihood = arb(1) if bias == 0 or true_onset >= len(guard.onsets) else guard.likelihood(guard.onsets[true_onset], ball(str(bias)))
            cutoff = guard.ref * ball(str(epsilon))
            if likelihood < cutoff:
                coverage_failures += 1
            elif not likelihood >= cutoff:
                coverage_unresolved += 1
        if estimator.guard.intervals is not None:
            key = bisect_left(estimator.guard.send_times, onset)
            retained = (bias != 0 and key in estimator.guard.intervals and
                        estimator.guard.intervals[key][0] <= Fraction(str(bias)) <= estimator.guard.intervals[key][1])
            interval_failures += int(not retained)
        try:
            augmented_state = augmented.step(sent, center, payload, control(t))
        except ArithmeticError:
            augmented_failures += 1
            augmented_state = nominal
        actions = {"NOM": np.zeros(2), "PC-0": clip_l1(point_states["PC-0"]),
                   "PC-window": clip_l1(point_states["PC-window"]),
                   "Augmented": clip_l1(nominal - augmented_state),
                   "SIBC": np.asarray(online["action"], dtype=float), "Oracle": clip_l1(delta)}
        for name in point_states:
            point_states[name] = actions[name].copy()
        for method_index, name in enumerate(METHODS):
            action = actions[name]
            estimate = nominal - action
            error = estimate - states[t]
            arrays[t, method_index] = float(error @ error)
            if estimates is not None:
                estimates[t, method_index] = estimate
            if 50 <= t <= 561:
                conditional_gains[name].append(float(2 * delta @ action - action @ action))
                activations[name].append(bool(np.any(action)))
        events.append(bool(sent))
    metric = {}
    for method_index, name in enumerate(METHODS):
        gains = np.asarray(conditional_gains[name])
        active = np.asarray(activations[name])
        positions = np.flatnonzero(active)
        first = int(positions[0] + 50) if len(positions) else None
        run_length = longest = 0
        for value in active:
            run_length = run_length + 1 if value else 0
            longest = max(longest, run_length)
        metric[name] = {"window_MSE": float(np.mean(arrays[50:562, method_index])),
                        "conditional_improvement": float(gains.sum()),
                        "single_step_degradation": bool(np.any(gains < -1e-10)),
                        "cumulative_degradation": bool(gains.sum() < -1e-10),
                        "active_steps": int(active.sum()), "longest_active_run": longest,
                        "first_compensation": first,
                        "waiting_time": max(0, first - onset) if first is not None and bias != 0 else None,
                        "received_before_first": sum(events[onset:first + 1]) if first is not None and bias != 0 and first >= onset else None}
    result = {"seed": seed, "group_id": group_id, "index": index, "bias": bias, "onset": onset,
              "metrics": metric, "communications": int(sum(events)),
              "coverage_failures": coverage_failures, "coverage_unresolved": coverage_unresolved,
              "interval_failure_steps": interval_failures, "reasons": reasons,
              "query_log": qlog, "augmented_failures": augmented_failures,
              "max_nominal_discrepancy": nominal_discrepancy,
              "step_times": timings, "query_times": query_times}
    return result, arrays, (states, estimates, np.asarray(events)) if retain_states else None


def chunk(job):
    name, group_id, bias, start, stop, threshold = job
    folder = HERE / "results" / "main" / name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"chunk_{start:04d}.npz"
    identity = hashlib.sha256((HERE / "registration.json").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if path.exists():
        with np.load(path, allow_pickle=False) as existing:
            records = json.loads(str(existing["records"]))
            if (str(existing["registration_sha256"]) == identity and len(records) == stop - start
                    and all(row["seed"] == SEED for row in records)):
                return name, start
        raise ValueError(f"Invalid result chunk {path}")
    records, curves = [], []
    for index in range(start, stop):
        row, curve, representative = evaluate(SEED, group_id, index, bias, threshold,
                                              retain_states=(name == "large_positive" and index == 0))
        records.append(row)
        curves.append(curve.astype(np.float32))
        if representative is not None:
            np.savez_compressed(HERE / "results" / "representative.npz", states=representative[0],
                                estimates=representative[1], events=representative[2])
    temporary = path.with_suffix(".tmp.npz")
    np.savez_compressed(temporary, records=json.dumps(records, allow_nan=False), curves=np.asarray(curves),
                        registration_sha256=identity)
    os.replace(temporary, path)
    return name, start


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    threshold = json.loads((HERE / "results/calibration_summary.json").read_text(encoding="utf-8"))["threshold"]
    if args.pilot:
        pilot = []
        for name, gid, bias, _ in GROUPS[:5]:
            row, _, _ = evaluate(202612103210, gid, 0, bias, threshold)
            pilot.append({"group": name, **row})
            print(f"pilot {name} complete", flush=True)
        (HERE / "results/pilot.json").write_text(json.dumps(pilot, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        return
    verify()
    jobs = [(name, gid, bias, start, min(start + CHUNK, count), threshold)
            for name, gid, bias, count in GROUPS for start in range(0, count, CHUNK)]
    started = perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(chunk, job) for job in jobs]
        for future in as_completed(futures):
            name, start = future.result()
            print(f"main {name} {start} complete, {perf_counter() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
