"""Run a finite, paired development comparison of R0, R1, and R2 SIBC."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import sys
from pathlib import Path
from time import perf_counter_ns

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SIBC_DIR = ROOT / "experiments/p2_sibc_bottleneck_20261212"
sys.path.insert(0, str(ROOT / "experiments/p2_final_baselines_20261212"))
sys.path.insert(0, str(ROOT / "reviews/paper2_stage8_deepening/submission_evidence/fixed_direction_final/path_a_rt0"))
sys.path.insert(0, str(ROOT / "reviews/paper2_stage8_deepening/submission_evidence/fast"))
FORMAL = Path("D:/wenxian/paper2/reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/concise_revision")
sys.path.insert(0, str(FORMAL))

import run_experiments as fair
from double_sibc import Receiver as FrozenReceiver
from method import GUARD, ideal

from reference_models import PathReferenceTracker


CFG = json.loads((HERE / "REFERENCE_CONFIG.json").read_text(encoding="utf-8"))
REF_CFG = {
    "seed": int(CFG["reference_comparison"]["seed"]),
    "n": [int(group["n"]) for group in CFG["groups"]],
    "amplitudes": [float(x) for x in CFG["reference_comparison"]["R1"]["amplitude_prior_cm"]],
    "null_weight": float(CFG["reference_comparison"]["R1"]["null_path_weight"]),
    "bootstrap_seed": int(CFG["reference_comparison"]["bootstrap_seed"]),
    "bootstrap_replicates": int(CFG["reference_comparison"]["bootstrap_replicates"]),
    "epsilons": [float(x) for x in CFG["epsilon"]],
    "horizon": int(CFG["horizon"]),
    "onset": int(CFG["attack_onset"]),
    "window": [int(x) for x in CFG["mse_window_inclusive"]],
}
GROUPS = tuple(group["name"] for group in CFG["groups"])
BIAS = tuple(float(group["bias_cm"]) for group in CFG["groups"])
METHODS = ("R0", "R1", "R2")
WINDOW = slice(REF_CFG["window"][0], REF_CFG["window"][1] + 1)


class BenchmarkReceiver(FrozenReceiver):
    """Frozen SIBC receiver with an optional external reference e-process."""

    def step(self, frame, log_e_override=None):
        # This is the frozen Receiver.step implementation, with only the
        # reference-process value at the continuous test made injectable.
        t, sent, center, payload = frame
        variance = self.P[0, 0] + self.R
        silent_variance = variance + 1 / self.Z
        gain = self.P[:, 0] / (variance if sent else silent_variance)
        update = np.eye(2)
        update[:, 0] -= gain
        transition = update @ self.A
        self.P = self.A @ (update @ self.P) @ self.A.T + self.Q
        self.P = (self.P + self.P.T) / 2
        offset = center - self.prior[0]
        residual = payload - self.prior[0] if sent else offset
        self.monitor = self.prior + gain * residual
        self.prior = self.A @ self.monitor + self.B @ self.control(t)
        if sent:
            self.H = np.vstack((self.H, [0., 0.]))
            self.linear = np.append(self.linear, 0.)
            self.curvature = np.append(self.curvature, 0.)
            self.marks = np.append(self.marks, payload-center)
            self.log_den = np.append(self.log_den, self.log_trigger(payload-center, self.Z))
        predicted = self.H @ self.A.T
        eta = predicted[:, 0]
        reference_shift = -self.reference * (eta[0] if eta.size else 0.)
        if sent:
            reference_shift += self.reference
            log_ratio = ((residual * reference_shift - reference_shift**2 / 2) / variance
                         + self.log_trigger(payload-center-self.reference, self.Z) - self.log_den[-1])
            self.linear += (1-eta) * residual / variance
            self.curvature += (1-eta)**2 / variance
        else:
            log_ratio = (offset * reference_shift - reference_shift**2 / 2) / silent_variance
            self.linear -= offset * eta / silent_variance
            self.curvature += eta**2 / silent_variance
        self.log_mass = np.logaddexp(self.log_mass, -math.log((t+1)*(t+2))) + log_ratio
        self.H = predicted @ update.T
        if sent:
            self.H += gain

        log = None
        hold = False
        if t in self.queries:
            direction, witness = self.propose()
            log_reference = (float(log_e_override) if log_e_override is not None else
                             float(np.logaddexp(-math.log(t+2),
                                                np.logaddexp.reduce(self.log_mass)
                                                - math.log(self.reference.size))))
            cutoff = math.log(self.confidence) + log_reference
            levels = []
            if direction is not None and cutoff > GUARD:
                for level in self.levels:
                    target = level * np.abs(direction).sum()
                    try:
                        passed = self.certify(direction, target, cutoff, witness)
                    except (ValueError, ArithmeticError, RuntimeError):
                        passed = False
                    if not passed:
                        hold = True
                        break
                    old = self.intervals
                    if old is None:
                        old = dict.fromkeys(range(len(self.H)), self.prior_interval)
                    kept = {}
                    coefficients = self.H @ direction
                    for k, (low, high) in old.items():
                        q = coefficients[k]
                        if q > 0:
                            low = max(low, target/q)
                        elif q < 0:
                            high = min(high, target/q)
                        else:
                            continue
                        if low <= high:
                            kept[k] = (low, high)
                    self.intervals = kept
                    self.direction = direction.copy()
                    levels.append(level)
            log = dict(t=t, accepted=levels, hold=hold,
                       direction=None if self.direction is None else self.direction.tolist(),
                       intervals=self.intervals,
                       log_reference=log_reference,
                       cutoff=cutoff)
        action = np.zeros(2)
        if self.intervals and self.direction is not None and not hold:
            keys = np.fromiter(self.intervals, dtype=int)
            boxes = np.asarray(list(self.intervals.values()))
            q = self.H[keys] @ self.direction
            lower = np.minimum(boxes[:, 0]*q, boxes[:, 1]*q).min()
            if lower > 0:
                action = ideal(self.direction, lower)
        return self.monitor, action, gain, transition, log

    @staticmethod
    def log_trigger(value, z):
        with np.errstate(divide="ignore"):
            return np.log(-np.expm1(-z * np.asarray(value) ** 2 / 2))


def log_r0(receiver, t):
    return float(np.logaddexp(-math.log(t+2),
                              np.logaddexp.reduce(receiver.log_mass)
                              - math.log(receiver.reference.size)))


def step_limits(receiver):
    """Return realized-bound old and maximum exact-arithmetic safe steps."""
    if not receiver.intervals or receiver.direction is None:
        return None
    keys = np.fromiter(receiver.intervals, dtype=int)
    boxes = np.asarray(list(receiver.intervals.values()), dtype=float)
    direction = np.asarray(receiver.direction, dtype=float)
    q = receiver.H[keys] @ direction
    support = float(np.minimum(boxes[:, 0]*q, boxes[:, 1]*q).min())
    if not support > 0:
        return None
    norm_sq = float(direction @ direction)
    norm_one = float(np.abs(direction).sum())
    old = min(support / norm_sq, 1.0 / norm_one)
    safe = min(2.0 * support / norm_sq, 1.0 / norm_one)
    return old, safe, support


def run_trial(gid, index, epsilon):
    group = GROUPS[gid]
    bias = float(BIAS[gid])
    frames, truth = fair.generate(REF_CFG["seed"], gid, index, 2.0, bias)
    plant = fair.frozen.plant
    z = float(plant["Z"])
    tracker = PathReferenceTracker(REF_CFG["amplitudes"], REF_CFG["horizon"],
                                   REF_CFG["null_weight"], z)
    receivers = {name: BenchmarkReceiver(plant, fair.frozen.replay.control)
                 for name in METHODS}
    for receiver in receivers.values():
        receiver.queries = (127, 255, 383, 511)
        receiver.confidence = epsilon

    first_cross = {name: None for name in METHODS}
    first_certificate = {name: None for name in METHODS}
    first_action = {name: None for name in METHODS}
    estimates = {name: [] for name in METHODS}
    actions = {name: [] for name in METHODS}
    conditional = {name: [] for name in METHODS}
    query_differences = {name: [] for name in METHODS}
    step_deltas = {name: [] for name in METHODS}
    query_records = []
    step_records = []
    reference_times = {name: 0 for name in METHODS}
    receiver_times = {name: 0 for name in METHODS}
    last_reference = {"R1": 0.0, "R2": 0.0}
    delta = np.zeros(2)
    sent_count = 0

    for frame in frames:
        t, sent, center, payload = frame
        base = receivers["R0"]
        prior_before = base.prior.copy()
        covariance_before = base.P.copy()

        started = perf_counter_ns()
        reference_result = tracker.step(frame, prior_before, covariance_before,
                                        base.A, base.R)
        reference_times["R1"] += perf_counter_ns() - started
        last_reference["R1"] = reference_result["log_e_r1"]
        last_reference["R2"] = reference_result["log_e_r2"]

        started = perf_counter_ns()
        nominal, action0, gain, transition, query0 = base.step(frame)
        receiver_times["R0"] += perf_counter_ns() - started
        log_e0 = log_r0(base, t)
        if first_cross["R0"] is None and log_e0 > -math.log(epsilon):
            first_cross["R0"] = int(t)

        for name in ("R1", "R2"):
            started = perf_counter_ns()
            log_e = reference_result["log_e_r1" if name == "R1" else "log_e_r2"]
            candidate = receivers[name]
            candidate_prior = candidate.prior.copy()
            if not np.allclose(candidate_prior, prior_before, rtol=0, atol=2e-14):
                raise ArithmeticError("method receiver lost the common nominal prior")
            _, action, _, _, query = candidate.step(frame, log_e_override=log_e)
            receiver_times[name] += perf_counter_ns() - started
            if first_cross[name] is None and log_e > -math.log(epsilon):
                first_cross[name] = int(t)
            if sent_count and not np.allclose(candidate.P, base.P, rtol=0, atol=2e-14):
                raise ArithmeticError("method covariance differs from the common filter")
            actions[name].append(action.copy())
            estimates[name].append(nominal.copy())
            if query is not None:
                _, score = candidate.propose()
                query_differences[name].append((float(score), float(log_e), float(score-log_e)))
                query_records.append({
                    "group": group,
                    "index": int(index),
                    "epsilon": epsilon,
                    "reference": name,
                    "query_time": int(t),
                    "maximum_grid_log_glr": float(score),
                    "log_reference_e": float(query["log_reference"]),
                    "max_glr_minus_log_reference": float(score-query["log_reference"]),
                    "accepted_levels": json.dumps(query["accepted"], separators=(",", ":")),
                    "held_at_query": bool(query["hold"]),
                })
                if first_certificate[name] is None and query["accepted"]:
                    first_certificate[name] = int(t)
            limits = step_limits(candidate)
            if np.any(action != 0.0) and limits is not None:
                step_deltas[name].append((limits[0], limits[1], limits[2]))
                step_records.append({
                    "group": group,
                    "index": int(index),
                    "epsilon": epsilon,
                    "reference": name,
                    "time": int(t),
                    "lambda_original": limits[0],
                    "lambda_safe_upper": limits[1],
                    "lambda_headroom": limits[1]-limits[0],
                    "headroom_ratio": limits[1]/limits[0] if limits[0] > 0 else "",
                    "endpoint_projection_lower_bound": limits[2],
                    "actual_l1_action_norm": float(np.abs(action).sum()),
                    "action_active": True,
                })

        actions["R0"].append(action0.copy())
        estimates["R0"].append(nominal.copy())
        if query0 is not None:
            _, score0 = base.propose()
            query_differences["R0"].append((float(score0), float(log_e0), float(score0-log_e0)))
            query_records.append({
                "group": group,
                "index": int(index),
                "epsilon": epsilon,
                "reference": "R0",
                "query_time": int(t),
                "maximum_grid_log_glr": float(score0),
                "log_reference_e": float(query0["log_reference"]),
                "max_glr_minus_log_reference": float(score0-query0["log_reference"]),
                "accepted_levels": json.dumps(query0["accepted"], separators=(",", ":")),
                "held_at_query": bool(query0["hold"]),
            })
            if first_certificate["R0"] is None and query0["accepted"]:
                first_certificate["R0"] = int(t)
        limits0 = step_limits(base)
        if np.any(action0 != 0.0) and limits0 is not None:
            step_deltas["R0"].append((limits0[0], limits0[1], limits0[2]))
            step_records.append({
                "group": group,
                "index": int(index),
                "epsilon": epsilon,
                "reference": "R0",
                "time": int(t),
                "lambda_original": limits0[0],
                "lambda_safe_upper": limits0[1],
                "lambda_headroom": limits0[1]-limits0[0],
                "headroom_ratio": limits0[1]/limits0[0] if limits0[0] > 0 else "",
                "endpoint_projection_lower_bound": limits0[2],
                "actual_l1_action_norm": float(np.abs(action0).sum()),
                "action_active": True,
            })

        delta = transition @ delta
        if sent and t >= REF_CFG["onset"]:
            delta += gain * bias
        sent_count += int(sent)
        for name in METHODS:
            a = actions[name][-1]
            conditional[name].append(float(2.0 * delta @ a - a @ a))
            if first_action[name] is None and np.any(a != 0.0):
                first_action[name] = int(t)

    records = []
    max_wait = REF_CFG["horizon"]
    for name in METHODS:
        act = np.asarray(actions[name], dtype=float)
        nom = np.asarray(estimates[name], dtype=float)
        cond = np.asarray(conditional[name], dtype=float)
        err = nom - act - truth
        sq = np.square(err).sum(axis=1)
        win_cond = cond[WINDOW]
        first_ref = first_cross[name]
        first_cert = first_certificate[name]
        first_act = first_action[name]
        qdiff = np.asarray(query_differences[name], dtype=float).reshape(-1, 3)
        steps = np.asarray(step_deltas[name], dtype=float).reshape(-1, 3)
        records.append({
            "group": group,
            "index": int(index),
            "epsilon": epsilon,
            "reference": name,
            "sent_rate_percent": 100.0 * sent_count / REF_CFG["horizon"],
            "reference_cross_time": "" if first_ref is None else first_ref,
            "reference_cross_wait": ("" if bias == 0 or first_ref is None
                                     else first_ref-REF_CFG["onset"]),
            "positive_certificate_time": "" if first_cert is None else first_cert,
            "positive_certificate_wait": ("" if bias == 0 or first_cert is None
                                          else first_cert-REF_CFG["onset"]),
            "certificate_minus_reference_steps": ("" if bias == 0 or first_ref is None or first_cert is None
                                                  else first_cert-first_ref),
            "first_action_time": "" if first_act is None else first_act,
            "first_action_wait": ("" if bias == 0 or first_act is None
                                  else first_act-REF_CFG["onset"]),
            "window_mse": float(sq[WINDOW].mean()),
            "full_mse": float(sq.mean()),
            "normal_nonzero": int(bool(act.any())) if bias == 0 else "",
            "window_single_condition_degradation": int(bool(np.any(win_cond < -1e-10))) if bias else "",
            "window_cumulative_condition_degradation": int(bool(win_cond.sum() < -1e-10)) if bias else "",
            "window_negative_condition_mass": float(-np.minimum(win_cond, 0.0).sum()) if bias else "",
            "window_max_single_condition_loss": float(max(0.0, -win_cond.min())) if bias else "",
            "mean_normal_extra_mse": float(np.square(act).sum(axis=1).mean()) if bias == 0 else "",
            "mean_query_max_glr": float(qdiff[:, 0].mean()) if qdiff.size else "",
            "mean_query_log_reference": float(qdiff[:, 1].mean()) if qdiff.size else "",
            "mean_query_glr_minus_log_reference": float(qdiff[:, 2].mean()) if qdiff.size else "",
            "active_step_count": int(len(steps)),
            "mean_original_safe_step_gap": float((steps[:, 1]-steps[:, 0]).mean()) if steps.size else "",
            "mean_original_step": float(steps[:, 0].mean()) if steps.size else "",
            "mean_safe_step_upper": float(steps[:, 1].mean()) if steps.size else "",
            "reference_process_cpu_ms_per_trial": reference_times["R1"] / 1e6,
            "receiver_cpu_ms_per_trial": receiver_times[name] / 1e6,
        })
    return records, query_records, step_records


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def source_bytes(path):
    data = path.read_bytes()
    if path.suffix.lower() in {".py", ".cpp", ".csv", ".md", ".json", ".txt"}:
        data = data.replace(b"\r\n", b"\n")
    return data


def paired_bootstrap(rows, seed, replicates):
    grouped = {}
    for row in rows:
        key = (row["group"], int(row["index"]), float(row["epsilon"]))
        grouped.setdefault(key, {})[row["reference"]] = float(row["window_mse"])
    rng = np.random.default_rng(seed)
    out = []
    attack_out = []
    for group in GROUPS:
        for epsilon in REF_CFG["epsilons"]:
            values = [v for (g, _, e), v in grouped.items() if g == group and e == epsilon]
            if not values:
                continue
            for candidate in ("R1", "R2"):
                diffs = np.asarray([v[candidate]-v["R0"] for v in values], dtype=float)
                indices = rng.integers(0, len(diffs), size=(replicates, len(diffs)))
                boot = diffs[indices].mean(axis=1)
                out.append({
                    "group": group,
                    "epsilon": epsilon,
                    "comparison": f"{candidate}-R0",
                    "N": len(diffs),
                    "mean_paired_mse_difference": float(diffs.mean()),
                    "mean_candidate_mse": float(np.mean([v[candidate] for v in values])),
                    "mean_R0_mse": float(np.mean([v["R0"] for v in values])),
                    "relative_mse_change_percent": float(100.0 * diffs.mean() / np.mean([v["R0"] for v in values])),
                    "paired_bootstrap_95_low": float(np.quantile(boot, .025)),
                    "paired_bootstrap_95_high": float(np.quantile(boot, .975)),
                })
    for epsilon in REF_CFG["epsilons"]:
        for candidate in ("R1", "R2"):
            group_diffs = []
            group_candidate = []
            group_r0 = []
            for group in GROUPS[1:]:
                values = [v for (g, _, e), v in grouped.items() if g == group and e == epsilon]
                diffs = np.asarray([v[candidate]-v["R0"] for v in values], dtype=float)
                group_diffs.append(diffs)
                group_candidate.append(np.asarray([v[candidate] for v in values], dtype=float))
                group_r0.append(np.asarray([v["R0"] for v in values], dtype=float))
            if any(array.size == 0 for array in group_diffs):
                continue
            point = float(np.mean([array.mean() for array in group_diffs]))
            boot_groups = []
            for values in group_diffs:
                indices = rng.integers(0, len(values), size=(replicates, len(values)))
                boot_groups.append(values[indices].mean(axis=1))
            boot = np.mean(np.vstack(boot_groups), axis=0)
            candidate_mean = float(np.mean([values.mean() for values in group_candidate]))
            r0_mean = float(np.mean([values.mean() for values in group_r0]))
            attack_out.append({
                "group": "four_attack_conditions_equal_weight",
                "epsilon": epsilon,
                "comparison": f"{candidate}-R0",
                "N_per_group": ";".join(str(len(values)) for values in group_diffs),
                "mean_paired_mse_difference": point,
                "mean_candidate_mse": candidate_mean,
                "mean_R0_mse": r0_mean,
                "relative_mse_change_percent": 100.0*point/r0_mean,
                "paired_group_stratified_bootstrap_95_low": float(np.quantile(boot, .025)),
                "paired_group_stratified_bootstrap_95_high": float(np.quantile(boot, .975)),
            })
    return out, attack_out


def summarize(rows):
    out = []
    for group in GROUPS:
        for epsilon in REF_CFG["epsilons"]:
            subset = [row for row in rows if row["group"] == group
                      and float(row["epsilon"]) == epsilon]
            for method in METHODS:
                selected = [row for row in subset if row["reference"] == method]
                if not selected:
                    continue
                reference_waits = [int(row["reference_cross_wait"]) for row in selected
                                   if row["reference_cross_wait"] != ""]
                cert_waits = [int(row["positive_certificate_wait"]) for row in selected
                              if row["positive_certificate_wait"] != ""]
                action_waits = [int(row["first_action_wait"]) for row in selected
                                if row["first_action_wait"] != ""]
                gaps = [int(row["certificate_minus_reference_steps"]) for row in selected
                        if row["certificate_minus_reference_steps"] != ""]
                out.append({
                    "group": group,
                    "epsilon": epsilon,
                    "reference": method,
                    "N": len(selected),
                    "reference_cross_n": sum(r["reference_cross_time"] != "" for r in selected),
                    "reference_cross_time_median": float(np.median([
                        int(r["reference_cross_time"]) for r in selected
                        if r["reference_cross_time"] != ""])) if any(
                            r["reference_cross_time"] != "" for r in selected) else "",
                    "reference_cross_wait_median": float(np.median(reference_waits)) if reference_waits else "",
                    "positive_certificate_n": len(cert_waits),
                    "positive_certificate_wait_median": float(np.median(cert_waits)) if cert_waits else "",
                    "first_action_n": len(action_waits),
                    "first_action_wait_median_if_active": float(np.median(action_waits)) if action_waits else "",
                    "paired_gap_n": len(gaps),
                    "certificate_minus_reference_median_paired": float(np.median(gaps)) if gaps else "",
                    "certificate_minus_reference_mean_paired": float(np.mean(gaps)) if gaps else "",
                    "certificate_minus_reference_q25": float(np.quantile(gaps, .25)) if gaps else "",
                    "certificate_minus_reference_q75": float(np.quantile(gaps, .75)) if gaps else "",
                    "mean_window_mse": float(np.mean([float(r["window_mse"]) for r in selected])),
                    "mean_full_mse": float(np.mean([float(r["full_mse"]) for r in selected])),
                    "normal_nonzero_n": sum(int(r["normal_nonzero"]) for r in selected
                                             if r["normal_nonzero"] != ""),
                    "normal_nonzero_rate": (sum(int(r["normal_nonzero"]) for r in selected
                                                  if r["normal_nonzero"] != "")
                                             / max(1, sum(r["normal_nonzero"] != "" for r in selected)))
                                            if group == "normal" else "",
                    "mean_normal_extra_mse": float(np.mean([
                        float(r["mean_normal_extra_mse"]) for r in selected
                        if r["mean_normal_extra_mse"] != ""])) if group == "normal" else "",
                    "window_single_degradation_n": sum(int(r["window_single_condition_degradation"])
                                                        for r in selected
                                                        if r["window_single_condition_degradation"] != ""),
                    "window_cumulative_degradation_n": sum(int(r["window_cumulative_condition_degradation"])
                                                            for r in selected
                                                            if r["window_cumulative_condition_degradation"] != ""),
                    "mean_query_glr_minus_log_reference": float(np.mean([
                        float(r["mean_query_glr_minus_log_reference"]) for r in selected
                        if r["mean_query_glr_minus_log_reference"] != ""])),
                    "mean_reference_process_cpu_ms": float(np.mean([
                        float(r["reference_process_cpu_ms_per_trial"]) for r in selected])),
                    "mean_receiver_cpu_ms": float(np.mean([
                        float(r["receiver_cpu_ms_per_trial"]) for r in selected])),
                })
    return out


def main():
    fair.setup()

    # Verify the injectable receiver reproduces the frozen R0 action path.
    check_frames, _ = fair.generate(REF_CFG["seed"], 1, 0, 2.0, .35)
    frozen_check = FrozenReceiver(fair.frozen.plant, fair.frozen.replay.control)
    injected_check = BenchmarkReceiver(fair.frozen.plant, fair.frozen.replay.control)
    for frame in check_frames[:160]:
        a = frozen_check.step(frame)
        b = injected_check.step(frame, None)
        np.testing.assert_allclose(a[0], b[0], rtol=0, atol=0)
        np.testing.assert_allclose(a[1], b[1], rtol=0, atol=0)
        if a[4] is not None:
            if a[4]["accepted"] != b[4]["accepted"]:
                raise AssertionError("R0 receiver does not reproduce frozen certificates")

    rows = []
    query_rows = []
    step_rows = []
    timings = []
    for gid, group in enumerate(GROUPS):
        for index in range(REF_CFG["n"][gid]):
            for epsilon in REF_CFG["epsilons"]:
                started = perf_counter_ns()
                trial, queries, steps = run_trial(gid, index, epsilon)
                timings.append(perf_counter_ns() - started)
                rows.extend(trial)
                query_rows.extend(queries)
                step_rows.extend(steps)
        print(f"completed {group}: {REF_CFG['n'][gid]} trajectories", flush=True)

    paired, attack_paired = paired_bootstrap(
        rows, REF_CFG["bootstrap_seed"], REF_CFG["bootstrap_replicates"])
    summary = summarize(rows)
    write_csv(HERE / "REFERENCE_COMPARISON.csv", rows)
    write_csv(HERE / "REFERENCE_PAIRED.csv", paired)
    write_csv(HERE / "REFERENCE_ATTACK_PAIRED.csv", attack_paired)
    write_csv(HERE / "REFERENCE_QUERIES.csv", query_rows)
    write_csv(HERE / "REFERENCE_STEP_HEADROOM.csv", step_rows)
    write_csv(HERE / "REFERENCE_SUMMARY.csv", summary)
    runtime = {
        "n_trial_risk_runs": len(timings),
        "mean_trial_risk_runtime_ms": float(np.mean(timings) / 1e6),
        "p95_trial_risk_runtime_ms": float(np.quantile(timings, .95) / 1e6),
        "max_trial_risk_runtime_ms": float(np.max(timings) / 1e6),
        "reference_config": REF_CFG,
    }
    (HERE / "REFERENCE_TIMING.json").write_text(json.dumps(runtime, indent=2), encoding="utf-8")
    source_hash = hashlib.sha256(source_bytes(Path(__file__))
                                 + source_bytes(Path(__file__).with_name("reference_models.py"))
                                 + source_bytes(HERE / "REFERENCE_CONFIG.json")).hexdigest()
    (HERE / "REFERENCE_RUN_MANIFEST.json").write_text(json.dumps({
        "source_sha256": source_hash,
        "reference_config_sha256": hashlib.sha256(source_bytes(HERE / "REFERENCE_CONFIG.json")).hexdigest(),
        "frozen_base_config_sha256": hashlib.sha256(source_bytes(SIBC_DIR / "CONFIGS.json")).hexdigest(),
        "seed": REF_CFG["seed"],
        "counts": REF_CFG["n"],
        "epsilons": REF_CFG["epsilons"],
        "reference_amplitudes": REF_CFG["amplitudes"],
        "null_weight": REF_CFG["null_weight"],
        "trials": len(rows) // len(METHODS),
        "receiver_reproduction_check": "passed, bitwise-equal nominal/action outputs on 160 frames",
    }, indent=2), encoding="utf-8")
    print(f"wrote {len(rows)} per-method rows", flush=True)


if __name__ == "__main__":
    main()
