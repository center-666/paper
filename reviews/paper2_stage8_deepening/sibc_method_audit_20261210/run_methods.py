# /// script
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Paired diagnosis of four compensation rules on frozen two-tank frames."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sys
from time import perf_counter

for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
from scipy.optimize import minimize
from scipy.stats import t as student_t

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CODE = ROOT / "code"
sys.path.insert(0, str(CODE))
import experiment  # noqa: E402
from experiment import (A as PLANT_A, B as PLANT_B, CAP, D, F, MODEL, Methods, TIMES,
                        W, control, publish, record)  # noqa: E402
from fixed_amplitude import capped_halfspace_action  # noqa: E402
from vector_record import I  # noqa: E402

WINDOW = (50, 561)
TOL = 1e-10


def convex_hull(points: np.ndarray, tolerance: float = 1e-12) -> np.ndarray:
    unique = sorted(set((float(x), float(y)) for x, y in np.asarray(points)))
    if len(unique) <= 1:
        return np.asarray(unique, dtype=float).reshape((-1, 2))

    def cross(origin, left, right):
        return ((left[0] - origin[0]) * (right[1] - origin[1])
                - (left[1] - origin[1]) * (right[0] - origin[0]))

    lower = []
    for point in unique:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= tolerance:
            lower.pop()
        lower.append(point)
    upper = []
    for point in reversed(unique):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= tolerance:
            upper.pop()
        upper.append(point)
    return np.asarray(lower[:-1] + upper[:-1], dtype=float)


def support_minimum(method: Methods, direction, *, intervals=None) -> F:
    intervals = method.intervals if intervals is None else intervals
    if not intervals:
        return F(0)
    support = None
    for index, box in intervals.items():
        response_projection = method.core.support_coefficient(index, direction)
        q_bounds = (F(response_projection.lo), F(response_projection.hi))
        products = [endpoint * q for endpoint in box for q in q_bounds]
        candidate = min(products)
        support = candidate if support is None else min(support, candidate)
    return support if support is not None else F(0)


def pure_sibc_action(method: Methods):
    """Retain the certified adjoint directions and remove the HS candidate."""
    best = (np.zeros(2), F(0))
    if not method.intervals:
        return best
    for direction in method.directions:
        support = support_minimum(method, direction)
        if support <= 0:
            continue
        action, _certificate = capped_halfspace_action((direction, support), W, CAP)
        candidate = publish(method.monitor, action, method.radius)[:2]
        if candidate[1] > best[1]:
            best = candidate
    return best


def fixed_sibc_action(method: Methods, direction):
    """Hold the latest certified direction in state coordinates between updates."""
    if direction is None or not method.intervals:
        return np.zeros(2), F(0)
    support = support_minimum(method, direction)
    if support <= 0:
        return np.zeros(2), F(0)
    action, _certificate = capped_halfspace_action((direction, support), W, CAP)
    return publish(method.monitor, action, method.radius)[:2]


def deviation_boxes(method: Methods):
    """Outward response intervals at both amplitude endpoints."""
    if not method.intervals:
        return np.empty((0, 2), dtype=float)
    corners = []
    for index, (lower, upper) in method.intervals.items():
        response = method.core.candidates[index]["H"]
        for amplitude in (lower, upper):
            coordinate_intervals = []
            for h in response:
                products = [amplitude * F(endpoint) for endpoint in (h.lo, h.hi)]
                coordinate_intervals.append((min(products), max(products)))
            (xlo, xhi), (ylo, yhi) = coordinate_intervals
            corners.extend(((xlo, ylo), (xlo, yhi), (xhi, ylo), (xhi, yhi)))
    return np.asarray([[float(x), float(y)] for x, y in corners], dtype=float)


def robust_optimal_action(method: Methods):
    """Maximize the worst-case conditional-MSE improvement on the l1 ball."""
    vertices = deviation_boxes(method)
    if vertices.size == 0:
        return np.zeros(2), F(0), {"success": True, "status": "empty"}
    hull = convex_hull(vertices)
    count = len(hull)

    # Variables are [a_1, a_2, s, u_1, u_2], with |a_i| <= u_i.
    def objective(value):
        action = value[:2]
        return float(action @ action - value[2])

    def objective_jac(value):
        return np.asarray([2.0 * value[0], 2.0 * value[1], -1.0, 0.0, 0.0])

    def endpoint_margin(value):
        return 2.0 * hull @ value[:2] - value[2]

    def endpoint_jac(_value):
        return np.column_stack((2.0 * hull, -np.ones(count), np.zeros((count, 2))))

    constraints = (
        {"type": "ineq", "fun": endpoint_margin, "jac": endpoint_jac},
        {"type": "ineq", "fun": lambda x: x[3:5] - x[:2],
         "jac": lambda x: np.asarray([[-1., 0., 0., 1., 0.], [0., -1., 0., 0., 1.]])},
        {"type": "ineq", "fun": lambda x: x[3:5] + x[:2],
         "jac": lambda x: np.asarray([[1., 0., 0., 1., 0.], [0., 1., 0., 0., 1.]])},
        {"type": "ineq", "fun": lambda x: CAP - x[3] - x[4],
         "jac": lambda x: np.asarray([0., 0., 0., -1., -1.])},
    )
    result = minimize(
        objective, np.zeros(5), jac=objective_jac, method="SLSQP",
        bounds=((None, None), (None, None), (None, None), (0., None), (0., None)),
        constraints=constraints, options={"ftol": 1e-11, "maxiter": 200, "disp": False},
    )
    desired = np.asarray(result.x[:2], dtype=float)
    actual = method.monitor - (method.monitor - desired)
    rational_action = tuple(F(float(value)) for value in actual)
    exact_bound = 2 * support_minimum(method, rational_action) - sum(
        value * value for value in rational_action
    )
    guaranteed = float(exact_bound)
    if not result.success or np.abs(actual).sum() > CAP + 1e-10 or guaranteed <= TOL:
        actual = np.zeros(2)
        guaranteed = 0.0
    return actual, F(str(guaranteed)), {
        "success": bool(result.success), "status": str(result.message),
        "verified_lower_bound": guaranteed, "iterations": int(result.nit),
        "hull_vertices": count,
    }


def source_rows():
    main = ROOT / "results" / "confirmation"
    supplement = ROOT / "supplement" / "results" / "transition"
    return sorted(main.glob("*.json")) + sorted(supplement.glob("*.json"))


def record_trial(path: Path):
    archived = json.loads(path.read_text(encoding="utf-8"))
    certificate_queue = iter([
        (query["direction"], level)
        for query in archived["queries"] for level in query["levels"]
    ])
    original_certify = experiment.certify

    def archived_certificate(view, direction, target, *args):
        expected_direction, certificate = next(certificate_queue)
        if tuple(F(value) for value in expected_direction) != tuple(direction):
            raise AssertionError("Archived and replayed certificate directions differ.")
        if D(certificate["target"]) != target:
            raise AssertionError("Archived and replayed certificate thresholds differ.")
        if (view.ref * args[1]).ln().json() != certificate["cutoff"]:
            raise AssertionError("Archived and replayed causal likelihood thresholds differ.")
        return certificate

    experiment.certify = archived_certificate
    registration = json.loads((ROOT / "registration.json").read_text(encoding="utf-8"))
    if archived["group"].startswith("transition"):
        supplement = json.loads((ROOT / "supplement" / "registration.json").read_text(encoding="utf-8"))
        spec = supplement["transition_groups"][archived["group"]]
        seed, group_id = supplement["new_seed"], spec["rng_group"]
    else:
        seed = registration["test_seed"]
        group_id = list(registration["groups"]).index(archived["group"])
    reproduced, states = record(seed, group_id, archived["index"], archived["b"])
    if reproduced != archived["public"]:
        raise AssertionError("Seed replay does not reproduce the frozen public frames.")
    method = Methods(D("0.35"), D("0"), mode="M3")
    fixed_direction = None
    true_prior = np.zeros(2, dtype=float)
    methods = ("FI", "SIBC-adjoint", "SIBC-fixed", "robust-QP")
    improvements = {name: [] for name in methods}
    actions = {name: [] for name in methods}
    first_activation = {name: None for name in methods}
    qp_failures = qp_calls = 0
    qp_iterations = []
    qp_bound_shortfalls = 0
    maximum_qp_bound_shortfall = 0.0
    lower_bounds = {name: [] for name in methods}
    solver_seconds = {name: 0.0 for name in methods[1:]}
    fi_hash = hashlib.sha256()
    action_hashes = {name: hashlib.sha256() for name in methods}
    squared_errors = {name: [] for name in (*methods, "NOM")}

    for frame in archived["public"]:
        time, sent, center, payload = frame
        outputs, query, kalman_gain, _transition = method.step(frame)
        if query is not None:
            direction = query["direction"]
            if direction and any(level["certified"] for level in query["levels"]):
                fixed_direction = tuple(F(value) for value in direction)

        clock = perf_counter()
        pure_sibc = pure_sibc_action(method)
        solver_seconds["SIBC-adjoint"] += perf_counter() - clock
        clock = perf_counter()
        fixed = fixed_sibc_action(method, fixed_direction)
        solver_seconds["SIBC-fixed"] += perf_counter() - clock
        clock = perf_counter()
        robust, _robust_bound, qp_meta = robust_optimal_action(method)
        solver_seconds["robust-QP"] += perf_counter() - clock
        qp_calls += int(qp_meta["status"] != "empty")
        qp_failures += int(not qp_meta["success"])
        if "iterations" in qp_meta:
            qp_iterations.append(qp_meta["iterations"])

        candidate_actions = {
            "FI": np.asarray(outputs["M3"][0], dtype=float),
            "SIBC-adjoint": np.asarray(pure_sibc[0], dtype=float),
            "SIBC-fixed": np.asarray(fixed[0], dtype=float),
            "robust-QP": np.asarray(robust, dtype=float),
        }
        observation = payload - (archived["b"] if time >= 50 else 0.0) if sent else center
        true_posterior = true_prior + kalman_gain * (observation - true_prior[0])
        conditional_error = method.monitor - true_posterior
        nominal_error = np.asarray(states[time]) - method.monitor
        squared_errors["NOM"].append(float(nominal_error @ nominal_error))
        for name, action in candidate_actions.items():
            action_hashes[name].update(np.asarray(action, dtype=">f8").tobytes())
            gain = float(2.0 * conditional_error @ action - action @ action)
            improvements[name].append(gain)
            actions[name].append(action)
            rational_action = tuple(F(float(value)) for value in action)
            exact_lower = 2 * support_minimum(method, rational_action) - sum(
                value * value for value in rational_action
            )
            lower_bounds[name].append(float(exact_lower))
            corrected_error = nominal_error + action
            squared_errors[name].append(float(corrected_error @ corrected_error))
            if first_activation[name] is None and np.any(action != 0.0):
                first_activation[name] = int(time)
        fi_hash.update(np.asarray(candidate_actions["FI"], dtype=">f8").tobytes())
        shortfall = max(lower_bounds[name][-1] for name in ("SIBC-adjoint", "SIBC-fixed")) - lower_bounds["robust-QP"][-1]
        maximum_qp_bound_shortfall = max(maximum_qp_bound_shortfall, shortfall)
        qp_bound_shortfalls += int(shortfall > 1e-9)
        true_prior = PLANT_A @ true_posterior + PLANT_B @ control(time)

    step_gains = {name: np.asarray(values, dtype=float) for name, values in improvements.items()}
    step_actions = {name: np.asarray(values, dtype=float) for name, values in actions.items()}
    window = np.arange(WINDOW[0], WINDOW[1] + 1)
    metrics = {}
    nominal_mse = float(np.mean(np.asarray(squared_errors["NOM"])[window]))
    for name in methods:
        in_window = step_gains[name][window]
        total = float(in_window.sum())
        metrics[name] = {
            "actual_window_MSE": float(np.mean(np.asarray(squared_errors[name])[window])),
            "actual_MSE_reduction_percent": 100.0 * (
                nominal_mse - float(np.mean(np.asarray(squared_errors[name])[window]))
            ) / nominal_mse,
            "conditional_MSE_improvement": total,
            "negative_single_steps": int(np.count_nonzero(in_window < -TOL)),
            "negative_cumulative_window": bool(total < -TOL),
            "nonzero_steps": int(np.count_nonzero(np.any(step_actions[name][window] != 0., axis=1))),
            "first_nonzero_time": first_activation[name],
            "window_guaranteed_improvement": float(np.asarray(lower_bounds[name])[window].sum()),
            "output_selection_total_ms": 1000.0 * solver_seconds.get(name, 0.0),
        }
    metrics["FI"]["archived_action_hash_match"] = (
        fi_hash.hexdigest() == archived["actions_sha256"]["M3"]
    )
    if not metrics["FI"]["archived_action_hash_match"]:
        raise AssertionError("Exact FI action hash differs from the frozen record.")
    metrics["FI"]["action_sha256"] = action_hashes["FI"].hexdigest()
    for name in methods[1:]:
        metrics[name]["action_sha256"] = action_hashes[name].hexdigest()
        metrics[name]["same_actions_as_FI"] = action_hashes[name].hexdigest() == action_hashes["FI"].hexdigest()
    experiment.certify = original_certify
    metrics["robust-QP"].update({
        "solver_calls": qp_calls,
        "solver_failures": qp_failures,
        "mean_iterations": float(np.mean(qp_iterations)) if qp_iterations else 0.0,
        "bound_dominance_violations_gt_1e_9": qp_bound_shortfalls,
        "maximum_bound_shortfall": maximum_qp_bound_shortfall,
    })
    return {
        "id": archived["id"], "group": archived["group"],
        "index": int(archived["index"]), "bias": float(archived["b"]),
        "nominal_window_MSE": nominal_mse,
        "metrics": metrics,
    }


def paired_interval(values):
    values = np.asarray(values, dtype=float)
    n = len(values)
    mean = float(values.mean()) if n else 0.0
    if n < 2:
        return {"n": n, "mean": mean, "ci95": [None, None]}
    half = float(student_t.ppf(0.975, n - 1) * values.std(ddof=1) / math.sqrt(n))
    return {"n": n, "mean": mean, "ci95": [mean - half, mean + half]}


def summarize(records):
    methods = ("FI", "SIBC-adjoint", "SIBC-fixed", "robust-QP")
    groups = {}
    for group in sorted({row["group"] for row in records}):
        subset = [row for row in records if row["group"] == group]
        item = {"runs": len(subset), "methods": {}}
        nominal_mse = float(np.mean([row["nominal_window_MSE"] for row in subset]))
        item["mean_nominal_window_MSE"] = nominal_mse
        for method_name in methods:
            values = [row["metrics"][method_name] for row in subset]
            item["methods"][method_name] = {
                "mean_actual_window_MSE": float(np.mean([value["actual_window_MSE"] for value in values])),
                "pooled_MSE_reduction_percent": 100.0 * (
                    nominal_mse - float(np.mean([value["actual_window_MSE"] for value in values]))
                ) / nominal_mse,
                "mean_conditional_MSE_improvement": float(np.mean(
                    [value["conditional_MSE_improvement"] for value in values])),
                "median_conditional_MSE_improvement": float(np.median(
                    [value["conditional_MSE_improvement"] for value in values])),
                "negative_single_step_trials": int(sum(value["negative_single_steps"] > 0 for value in values)),
                "negative_cumulative_trials": int(sum(value["negative_cumulative_window"] for value in values)),
                "trials_with_nonzero_compensation": int(sum(value["nonzero_steps"] > 0 for value in values)),
                "mean_nonzero_steps": float(np.mean([value["nonzero_steps"] for value in values])),
                "mean_guaranteed_window_improvement": float(np.mean([value["window_guaranteed_improvement"] for value in values])),
            }
        contrasts = {}
        for left, right in (("SIBC-adjoint", "FI"), ("SIBC-fixed", "SIBC-adjoint"),
                            ("robust-QP", "SIBC-adjoint")):
            differences = [row["metrics"][left]["conditional_MSE_improvement"]
                           - row["metrics"][right]["conditional_MSE_improvement"] for row in subset]
            contrasts[f"{left}_minus_{right}"] = paired_interval(differences)
        item["paired_conditional_MSE_contrasts"] = contrasts
        item["paired_actual_MSE_decreases"] = {
            f"{left}_over_{right}": paired_interval([
                row["metrics"][right]["actual_window_MSE"]
                - row["metrics"][left]["actual_window_MSE"] for row in subset
            ])
            for left, right in (("SIBC-adjoint", "FI"), ("SIBC-fixed", "SIBC-adjoint"),
                                ("robust-QP", "SIBC-adjoint"))
        }
        if group == "health":
            item["false_compensation_trials"] = {
                name: item["methods"][name]["trials_with_nonzero_compensation"] for name in methods
            }
        groups[group] = item
    return {"runs": len(records), "window": list(WINDOW), "groups": groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--per-group", type=int, default=0)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    paths = source_rows()
    if args.per_group > 0:
        paths = [path for path in paths if json.loads(path.read_text(encoding="utf-8"))["index"] < args.per_group]
    if args.limit:
        paths = paths[:args.limit]
    checkpoint_dir = HERE / "checkpoints"
    checkpoint_dir.mkdir(exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool:
        records = []
        for result in pool.map(record_trial, paths):
            records.append(result)
            (checkpoint_dir / (result["id"] + ".json")).write_text(
                json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
            )
            print(result["id"], flush=True)
    output = {
        "protocol": "paired_compensation_rules_on_frozen_two_tank_frames_v1",
        "per_group": args.per_group,
        "certificate_source": "Stored outward-rounded continuous-interval certificates, checked for direction/target identity during exact replay.",
        "source_paths": [str(path.relative_to(ROOT)) for path in paths],
        "source_sha256": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                           for path in paths},
        "source_script_sha256": hashlib.sha256((CODE / "experiment.py").read_bytes()).hexdigest(),
        "python": sys.version, "numpy": np.__version__,
        "scipy": __import__("scipy").__version__, "platform": platform.platform(),
        "methods": {
            "FI": "Exact registered M3 output with its original HS fallback.",
            "SIBC-adjoint": "Same exact registered direction certificates and amplitude intervals; HS fallback removed.",
            "SIBC-fixed": "Same intervals; hold the latest certified direction fixed between accepted updates.",
            "robust-QP": "Maximize worst-case conditional-MSE improvement over outer endpoint boxes, with the l1 output limit.",
        },
        "records": records, "summary": summarize(records),
    }
    name = "pilot.json" if args.limit else "paired_results.json"
    (HERE / name).write_text(json.dumps(output, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                              encoding="utf-8")
    print(f"Saved {len(records)} paired records to {name}")


if __name__ == "__main__":
    main()
