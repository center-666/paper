"""Independent-seed online comparison with freshly computed interval certificates."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from concurrent.futures import ProcessPoolExecutor, as_completed
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np
import scipy

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
sys.path.insert(0, str(STAGE / "code"))
sys.path.insert(0, str(STAGE / "sibc_method_audit_20261210"))
import experiment
from experiment import A, B, CAP, MODEL, TIMES, W, control, record
from experiment import ScoredGrid, choose_point, update, asfloat
from fixed_amplitude import capped_halfspace_action
from signed_certify import SignedRecord, certify, restrict
from vector_record import I
from run_methods import pure_sibc_action, robust_optimal_action, support_minimum, summarize

SEED = 202612103100
GROUPS = (("health", 0, 0.0), ("strong_positive", 1, 0.35),
          ("strong_negative", 2, -0.35), ("transition_positive", 3, 0.25),
          ("transition_negative", 4, -0.25))
TOLERANCE = 1e-10


def decimal_fraction(value):
    with localcontext() as context:
        context.prec = 80
        result = Decimal(value.numerator) / Decimal(value.denominator)
    if Fraction(result) != value:
        raise ArithmeticError("Projection target is not exactly representable")
    return result


class FixedDirectionSIBC:
    """Online likelihood, interval updates and fixed-direction output without HS."""

    def __init__(self, use_bisection):
        self.core = SignedRecord(MODEL, Decimal("0.35"))
        self.intervals = None
        self.direction = None
        self.prior = np.zeros(2)
        self.monitor = np.zeros(2)
        self.radius = experiment.ZERO
        self.use_bisection = use_bisection

    def _accept(self, view, direction, target):
        intervals = self.intervals
        if intervals is None:
            intervals = {k: (-Fraction(35, 100), Fraction(35, 100))
                         for k in range(view.n)}
        kept = {}
        for k, box in intervals.items():
            updated = restrict(box, view.support_coefficient(k, direction), target)
            if updated is not None:
                kept[k] = updated
        self.intervals = kept
        self.direction = direction

    def step(self, frame):
        t, sent, center, payload = frame
        _, gain, transition = update(self.core.P, self.core.C,
                                     self.core.R + (0 if sent else 1 / self.core.Z))
        kalman_gain = np.asarray(asfloat(gain)).ravel()
        transition_matrix = np.asarray(asfloat(experiment.matmul(transition, self.core.A)))
        offset = center - self.prior[0]
        residual = payload - self.prior[0] if sent else offset
        self.monitor = self.prior + kalman_gain * residual
        self.prior = A @ self.monitor + B @ control(t)
        self.core.append(sent, repr(float(residual)) if sent else None, repr(float(offset)))
        self.radius = tuple(
            Fraction(int(np.ceil(2**48 * (sum(abs(x) * y for x, y in zip(row, self.radius))
                                              + (abs(g[0]) * Fraction(35, 100) if sent else 0)))), 2**48)
            for row, g in zip(experiment.matmul(transition, self.core.A), gain)
        )
        query = None
        if t in TIMES:
            start = perf_counter()
            view = self.core.view()
            scored = ScoredGrid(view)
            direction, _, amplitude = choose_point(scored, experiment.grid(Decimal("0.35")))
            query = {"time": t, "direction": [str(v) for v in direction] if direction else None,
                     "onset": scored.onset, "amplitude": str(amplitude), "levels": []}
            if direction:
                witness = view.likelihood(scored.onset, I.exact(amplitude))
                scale = sum(map(abs, direction))
                accepted = None
                for level in (Fraction(1, 40), Fraction(1, 20), Fraction(1, 10)):
                    target = level * scale
                    result = certify(view, direction, decimal_fraction(target), Decimal("0.35"),
                                     ".001", 64, witness)
                    query["levels"].append(result)
                    if not result["certified"]:
                        break
                    self._accept(view, direction, target)
                    accepted = target
                if accepted is not None and self.use_bisection:
                    low, high = accepted, Fraction(35, 100) * scale
                    for _ in range(4):
                        target = (low + high) / 2
                        result = certify(view, direction, decimal_fraction(target), Decimal("0.35"),
                                         ".001", 64, witness)
                        query["levels"].append(result)
                        if result["certified"]:
                            self._accept(view, direction, target)
                            low = target
                        else:
                            high = target
            query["seconds"] = perf_counter() - start
        action = experiment.ZERO
        bound = Fraction(0)
        if self.direction and self.intervals:
            lower = support_minimum(self, self.direction)
            if lower > 0:
                ideal, _ = capped_halfspace_action((self.direction, lower), W, CAP)
                action, bound = experiment.publish(self.monitor, ideal, self.radius)[:2]
        return action, bound, query, kalman_gain, transition_matrix


def trial(job):
    group, group_id, bias, index = job
    public, states = record(SEED, group_id, index, bias)
    original = experiment.Methods(Decimal("0.35"), Decimal(0), mode="M3")
    fixed = FixedDirectionSIBC(False)
    binary = FixedDirectionSIBC(True)
    methods = ("FI", "SIBC-adjoint", "SIBC-fixed", "robust-QP", "SIBC-bisection")
    samples = {name: {"loss": [], "gain": [], "action": [], "lower": []} for name in methods}
    elapsed = {name: 0.0 for name in ("original_common", "fixed_online", "bisection_online", "robust_selection")}
    queries = {name: [] for name in ("original", "fixed", "bisection")}
    true_prior = np.zeros(2)
    nominal_loss = []
    coverage = {"fixed": True, "bisection": True}
    qp_failures = qp_calls = 0
    max_mean_discrepancy = 0.0

    for frame, state in zip(public, states, strict=True):
        t, sent, center, payload = frame
        started = perf_counter()
        original_outputs, original_query, _, _ = original.step(frame)
        elapsed["original_common"] += perf_counter() - started
        started = perf_counter()
        fixed_action, fixed_bound, fixed_query, gain, _ = fixed.step(frame)
        elapsed["fixed_online"] += perf_counter() - started
        started = perf_counter()
        binary_action, binary_bound, binary_query, _, _ = binary.step(frame)
        elapsed["bisection_online"] += perf_counter() - started
        for key, query in (("original", original_query), ("fixed", fixed_query), ("bisection", binary_query)):
            if query:
                queries[key].append(query)
        if not np.array_equal(original.monitor, fixed.monitor) or not np.array_equal(fixed.monitor, binary.monitor):
            raise ArithmeticError("Nominal estimator outputs disagree")
        if original_query and original_query["levels"] != fixed_query["levels"]:
            raise ArithmeticError("Fresh fixed and original certification results disagree")

        started = perf_counter()
        robust_action, robust_bound, meta = robust_optimal_action(fixed)
        elapsed["robust_selection"] += perf_counter() - started
        qp_calls += int(meta["status"] != "empty")
        qp_failures += int(not meta["success"])
        adjoint_action, adjoint_bound = pure_sibc_action(original)
        candidates = {
            "FI": original_outputs["M3"],
            "SIBC-adjoint": (adjoint_action, adjoint_bound),
            "SIBC-fixed": (fixed_action, fixed_bound),
            "robust-QP": (robust_action, robust_bound),
            "SIBC-bisection": (binary_action, binary_bound),
        }
        measurement = payload - (bias if t >= 50 else 0.0) if sent else center
        posterior = true_prior + gain * (measurement - true_prior[0])
        delta = fixed.monitor - posterior
        true_prior = A @ posterior + B @ control(t)
        error = state - fixed.monitor
        if 50 <= t <= 561:
            nominal_loss.append(float(error @ error))
        for key, model in (("fixed", fixed), ("bisection", binary)):
            if model.intervals is not None:
                onset = bisect_left(model.core.send_times, 50)
                retained = onset in model.intervals and model.intervals[onset][0] <= Fraction(str(bias)) <= model.intervals[onset][1]
                coverage[key] = coverage[key] and retained
        for name, (action, lower) in candidates.items():
            action = np.asarray(action, dtype=float)
            if np.abs(action).sum() > 1 + 1e-12:
                raise ArithmeticError("Compensation exceeds its l1 limit")
            if 50 <= t <= 561:
                output_error = error + action
                samples[name]["loss"].append(float(output_error @ output_error))
                samples[name]["gain"].append(float(2 * delta @ action - action @ action))
                samples[name]["action"].append(bool(np.any(action)))
                samples[name]["lower"].append(float(lower))
        max_mean_discrepancy = max(max_mean_discrepancy, float(np.max(np.abs(original.monitor - fixed.monitor))))

    metrics = {}
    nominal_mse = float(np.mean(nominal_loss))
    for name, values in samples.items():
        active = np.asarray(values["action"], dtype=bool)
        gains = np.asarray(values["gain"])
        mse = float(np.mean(values["loss"]))
        positions = np.flatnonzero(active)
        metrics[name] = {
            "actual_window_MSE": mse,
            "actual_MSE_reduction_percent": 100 * (nominal_mse - mse) / nominal_mse,
            "conditional_MSE_improvement": float(np.sum(gains)),
            "negative_single_steps": int(np.count_nonzero(gains < -TOLERANCE)),
            "negative_cumulative_window": bool(np.sum(gains) < -TOLERANCE),
            "nonzero_steps": int(active.sum()),
            "first_nonzero_time": int(positions[0] + 50) if len(positions) else None,
            "window_guaranteed_improvement": float(sum(values["lower"])),
        }
    metrics["robust-QP"].update(solver_calls=qp_calls, solver_failures=qp_failures)
    return {"id": f"{group}_{index:03d}", "group": group, "index": index, "bias": bias,
            "seed": SEED, "group_id": group_id, "nominal_window_MSE": nominal_mse,
            "communication_rate": sum(frame[1] for frame in public) / len(public),
            "public_sha256": hashlib.sha256(json.dumps(public, separators=(",", ":")).encode()).hexdigest(),
            "metrics": metrics, "queries": queries, "coverage": coverage,
            "elapsed_seconds": elapsed, "nominal_mean_max_discrepancy": max_mean_discrepancy}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--only", help="Run one preregistered group_index for diagnostics")
    args = parser.parse_args()
    jobs = [(name, gid, bias, index) for name, gid, bias in GROUPS for index in range(5)]
    if args.only:
        jobs = [job for job in jobs if f"{job[0]}_{job[3]:03d}" == args.only]
        if len(jobs) != 1:
            parser.error("Unknown registered ID")
    out = HERE / "checkpoints"
    out.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pending = {pool.submit(trial, job): job for job in jobs}
        for future in as_completed(pending):
            result = future.result()
            path = out / (result["id"] + ".json")
            path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
            print(result["id"], flush=True)
    if not args.only:
        records = [json.loads((out / f"{name}_{index:03d}.json").read_text(encoding="utf-8"))
                   for name, _, _, index in jobs]
        output = {"protocol": "PROTOCOL.md", "seed": SEED, "python": sys.version,
                  "numpy": np.__version__, "scipy": scipy.__version__, "platform": platform.platform(),
                  "records": records, "summary": summarize(records)}
        (HERE / "independent_results.json").write_text(
            json.dumps(output, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
