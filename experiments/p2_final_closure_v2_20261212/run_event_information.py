"""Decompose frozen joint evidence on identical public records (E6)."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
from pathlib import Path
import sys

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np
from scipy.integrate import quad
from scipy.special import logsumexp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAIR = ROOT / "experiments/p2_fair_comparison_20261211"
STAGE = "reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210"
PROTOCOL = json.loads((HERE / "E6_PROTOCOL.json").read_text(encoding="utf8"))
CONFIG = json.loads((FAIR / "CONFIGS.json").read_text(encoding="utf8"))
MANIFEST = json.loads((FAIR / "DATA_MANIFEST.json").read_text(encoding="utf8"))
GRID_CONFIG = PROTOCOL["amplitude_grid_cm"]
GRID = np.round(np.linspace(GRID_CONFIG["minimum"], GRID_CONFIG["maximum"],
                            GRID_CONFIG["count"]), 12)


def sha256(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load_frozen():
    formal = Path(os.environ.get("P2_FORMAL", str(ROOT.parent / "paper2" / STAGE)))
    bundled = HERE / "frozen_source" / STAGE
    if "P2_FORMAL" not in os.environ and bundled.is_dir():
        formal = bundled
    hashes = {}
    for path, expected in MANIFEST["hashes"]["formal_inputs_relative_to_formal"].items():
        hashes[path] = sha256(formal / path)
        if hashes[path] != expected:
            raise ValueError(f"Frozen source hash mismatch: {path}")
    source = FAIR / "PER_TRIAL.csv"
    if sha256(source) != MANIFEST["hashes"]["experiment"]["PER_TRIAL.csv"]:
        raise ValueError("Formal trajectory table hash differs from the existing run manifest")
    if sha256(FAIR / "CONFIGS.json") != MANIFEST["hashes"]["experiment"]["CONFIGS.json"]:
        raise ValueError("Formal scenario settings differ from the existing run manifest")
    sys.path.insert(0, str(formal / "concise_revision"))
    import replay
    from method import GUARD, log_trigger
    plant = {**replay.PLANT, "quantization_half_width": CONFIG["offset"]}
    if (PROTOCOL["source_seed"] != CONFIG["confirm_seed"] or float(plant["Z"]) != CONFIG["Z"]
            or CONFIG["offset"] != 0 or PROTOCOL["risk"] != CONFIG["risk"]):
        raise ValueError("E6 data generation differs from the formal configuration")
    return replay, plant, GUARD, log_trigger, hashes


def log_silence(offset, eta, b, variance, z):
    return -0.5 * np.log1p(z * variance) - 0.5 * np.square(offset + eta * b) / (variance + 1 / z)


def log_event(sent, offset, eta, b, variance, z):
    log_not_send = log_silence(offset, eta, b, variance, z)
    return np.log(-np.expm1(log_not_send)) if sent else log_not_send


def condition_scores(sent, offset, payload, center, residual, eta, amplitudes,
                     variance, z, log_trigger):
    event = log_event(sent, offset, eta, amplitudes, variance, z)
    marginal = event - log_event(sent, offset, 0, 0, variance, z)
    if sent:
        shift = (1 - eta) * amplitudes
        joint = (residual * shift - 0.5 * shift**2) / variance
        joint += log_trigger(payload - center - amplitudes, z) - log_trigger(payload - center, z)
        conditional = joint - marginal
    else:
        joint = marginal
        conditional = np.zeros(np.shape(marginal))
    return joint, marginal, conditional, event


def grid_fit(values, cutoff):
    if not values.size:
        return 0.0, "", 0, "", "", "", 0.0
    best_group, best_amplitude = np.unravel_index(values.argmax(), values.shape)
    best_score = float(values[best_group, best_amplitude])
    columns = np.flatnonzero((values >= cutoff).any(axis=0))
    width = GRID[columns[-1]] - GRID[columns[0]] if columns.size else ""
    return (
        float(GRID[best_amplitude]) if best_score > 0 else 0.0,
        int(best_group) if best_score > 0 else "",
        int(columns.size),
        GRID[columns[0]] if columns.size else "",
        GRID[columns[-1]] if columns.size else "",
        width,
        max(0.0, best_score),
    )


def frame_hash(frames, truth):
    public = np.array([(t, float(sent), c, y if sent else 0.0)
                       for t, sent, c, y in frames], dtype="<f8")
    return hashlib.sha256(public.tobytes() + np.asarray(truth, dtype="<f8").tobytes()).hexdigest()


def audit_trial(replay, plant, guard, log_trigger, group_id, group, index, bias, expected):
    onset = CONFIG["onset"]
    frames, truth = replay.generate(PROTOCOL["source_seed"], group_id, index, bias, onset, plant)
    fingerprint = frame_hash(frames, truth)
    if fingerprint != expected:
        raise ValueError(f"Regenerated history mismatch: {group} {index}")
    receiver = replay.Receiver(plant, replay.control)
    receiver.queries = ()
    joint = np.zeros((0, GRID.size))
    event_sum = joint.copy()
    sent_event_sum = joint.copy()
    conditional = joint.copy()
    risk_levels = PROTOCOL["risk"]
    gates = {risk: [None, None] for risk in risk_levels}
    log_ref_joint = 0.0
    log_ref_event = 0.0
    log_ref_cond = 0.0
    max_reference_error = 0.0
    max_grid_error = 0.0
    true_group = sum(bool(f[1]) for f in frames[:onset])
    if bias != 0:
        b_column = int(np.flatnonzero(GRID == bias)[0])
        opposite_column = int(np.flatnonzero(GRID == -bias)[0])
    rows = []
    for frame in frames:
        t, sent, center, payload = frame
        variance = receiver.P[0, 0] + receiver.R
        offset = center - receiver.prior[0]
        residual = payload - receiver.prior[0] if sent else offset
        eta = (receiver.H @ receiver.A.T)[:, 0]
        if sent:
            eta = np.r_[eta, 0.0]
            zero = np.zeros((1, GRID.size))
            joint = np.vstack([joint, zero])
            event_sum = np.vstack([event_sum, zero])
            sent_event_sum = np.vstack([sent_event_sum, zero])
            conditional = np.vstack([conditional, zero])
        block = condition_scores(sent, offset, payload, center, residual, eta[:, None],
                                 GRID, variance, receiver.Z, log_trigger)
        joint += block[0]
        event_sum += block[1]
        if sent:
            sent_event_sum += block[1]
        conditional += block[2]

        # The pre-frame R0 weights define a full normalized predictor. To use only
        # the send-conditioned payload contribution, normalize the mixture *after*
        # weighting each component by its probability of sending.
        null_weight = -math.log(t + 2)
        component_weights = np.logaddexp(receiver.log_mass, -math.log((t + 1) * (t + 2)))
        component_weights -= math.log(receiver.reference.size)
        r0_ratios, _, _, event = condition_scores(
            sent, offset, payload, center, residual, eta[0] if eta.size else 0,
            receiver.reference, variance, receiver.Z, log_trigger)
        null_event = log_event(sent, offset, 0, 0, variance, receiver.Z)
        log_q_event = float(logsumexp(np.r_[null_weight + null_event, component_weights + event]))
        reconstructed_log_ref = float(logsumexp(np.r_[null_weight, component_weights + r0_ratios]))
        log_ref_event += log_q_event - log_ref_joint - float(null_event)
        if sent:
            log_ref_cond += reconstructed_log_ref + float(null_event) - log_q_event
        receiver.step(frame)
        log_ref_joint = float(np.logaddexp(null_weight, logsumexp(receiver.log_mass)
                                          - math.log(receiver.reference.size)))
        max_reference_error = max(max_reference_error, abs(log_ref_joint - reconstructed_log_ref),
                                  abs(log_ref_joint - log_ref_event - log_ref_cond))
        for risk in risk_levels:
            if sent:
                for arm, log_ref in enumerate((log_ref_joint, log_ref_cond)):
                    if gates[risk][arm] is None and log_ref + math.log(risk) > guard:
                        gates[risk][arm] = t
        if t not in PROTOCOL["checkpoints"]:
            continue

        # Independent comparison against the joint scores of the frozen receiver.
        trigger = log_trigger(receiver.marks - GRID[:, None], receiver.Z) - receiver.log_den
        suffix = np.cumsum(trigger[:, ::-1], axis=1)[:, ::-1]
        frozen_joint = (receiver.linear * GRID[:, None]
                        - 0.5 * receiver.curvature * GRID[:, None]**2 + suffix).T
        max_grid_error = max(max_grid_error, np.max(abs(joint - frozen_joint), initial=0),
                             np.max(abs(joint - event_sum - conditional), initial=0))
        if bias != 0 and true_group < len(joint):
            true_event = event_sum[true_group, b_column]
            true_send_event = sent_event_sum[true_group, b_column]
            true_payload = conditional[true_group, b_column]
            opposite_event = true_event - event_sum[true_group, opposite_column]
            opposite_payload = true_payload - conditional[true_group, opposite_column]
        else:
            true_event = true_send_event = true_payload = opposite_event = opposite_payload = 0.0
        for risk in risk_levels:
            full_cut = log_ref_joint + math.log(risk)
            reduced_cut = log_ref_cond + math.log(risk)
            row = {
                "group": group, "index": index, "frame_sha256": fingerprint, "time": t,
                "epsilon": risk, "bias_cm_offline": bias,
                "affected_group_present": int(bias != 0 and true_group < len(joint)),
                "packets_through_time": len(receiver.H),
                "true_vs_null_event_log_lr": float(true_event),
                "true_vs_null_send_event_log_lr": float(true_send_event),
                "true_vs_null_silence_event_log_lr": float(true_event - true_send_event),
                "true_vs_null_payload_log_lr": float(true_payload),
                "true_vs_opposite_event_log_lr": float(opposite_event),
                "true_vs_opposite_payload_log_lr": float(opposite_payload),
                "reference_joint_log_e": log_ref_joint,
                "reference_event_log_lr": log_ref_event,
                "reference_payload_log_e": log_ref_cond,
                "joint_first_gate_send_time": gates[risk][0],
                "payload_first_gate_send_time": gates[risk][1],
            }
            for label, scores, cutoff in (("joint", joint, full_cut),
                                          ("payload", conditional, reduced_cut)):
                estimate, fitted_onset, count, lower, upper, width, max_score = grid_fit(scores, cutoff)
                row.update({
                    f"{label}_threshold": cutoff,
                    f"{label}_unaffected_class_retained": int(cutoff <= 0),
                    f"{label}_grid_point_b_cm": estimate,
                    f"{label}_grid_point_group": fitted_onset,
                    f"{label}_grid_abs_b_error_cm": abs(estimate - bias),
                    f"{label}_arrived_groups_grid_count": count,
                    f"{label}_arrived_groups_grid_low_cm": lower,
                    f"{label}_arrived_groups_grid_high_cm": upper,
                    f"{label}_arrived_groups_grid_width_cm": width,
                    f"{label}_max_grid_log_lr": max_score,
                })
            rows.append(row)
    if max(max_grid_error, max_reference_error) > 1e-10:
        raise ArithmeticError(f"Joint score identity failed: {group} {index}")
    return rows, max_grid_error, max_reference_error


def curvature_counterexample(replay, plant):
    """Three possible sends suffice to invalidate joint-tangent reuse."""
    receiver = replay.Receiver(plant, replay.control)
    receiver.queries = ()
    bias, mark = 0.34, 1.5
    curvature_joint = curvature_payload = 0.0
    parameters = []
    for t in range(3):
        variance = receiver.P[0, 0] + receiver.R
        eta = (receiver.H @ receiver.A.T)[0, 0] if len(receiver.H) else 0.0
        z = receiver.Z
        x = mark - bias
        h = 0.5 * z * x*x
        trigger_curvature = z / np.expm1(h) - (z*x)**2 * np.exp(h) / np.expm1(h)**2
        joint = -(1-eta)**2 / variance + trigger_curvature
        nu = eta**2 / (variance + 1/z)
        silent_prob = (1+z*variance)**-0.5 * np.exp(-0.5*nu*bias*bias)
        additional = nu*silent_prob*(nu*bias*bias - 1 + silent_prob)/(1-silent_prob)**2
        curvature_joint += joint
        curvature_payload += joint + additional
        parameters.append({"time": t, "S": float(variance), "eta": float(eta),
                           "joint_second_derivative": float(joint),
                           "negative_log_mass_second_derivative": float(additional)})
        center = receiver.prior[0]
        receiver.step((t, True, center, center + mark))
    if not curvature_joint < 0 < curvature_payload:
        raise ArithmeticError("Nonconcavity counterexample failed")
    return {"candidate_onset": 0, "evaluation_b_cm": bias, "all_packet_marks_cm": mark,
            "per_step": parameters, "full_log_lr_second_derivative": float(curvature_joint),
            "conditional_payload_log_lr_second_derivative": float(curvature_payload)}


def normalization_checks():
    cases = ((0.0, 0.00, 0.08, -0.14), (0.07, 0.00, 0.12, 0.35),
             (-0.11, 0.024, 0.06, 0.07))
    z = 2.0
    checks = []
    for mean, center, variance, shift in cases:
        components = ((mean, shift), (0.02, -0.07), (0.0, 0.0))
        weights = (0.1, 0.55, 0.35)
        silent = [math.exp(float(log_silence(center - m, 0, 0, variance, z)))
                  for m, _ in components]
        masses = [1 - s for s in silent]
        pred_send = sum(w * p for w, p in zip(weights, masses, strict=True))

        def joint_density(y, m, b):
            clean = y - b
            return (math.exp(-(clean-m)**2/(2*variance)) / math.sqrt(2*math.pi*variance)
                    * -math.expm1(-z*(clean-center)**2/2))

        def q_conditional(y):
            return sum(w * joint_density(y, m, b)
                       for w, (m, b) in zip(weights, components, strict=True)) / pred_send

        # For each fixed parameter, multiply its send-conditioned likelihood
        # ratio by its send density. The parameter density cancels a.e.; its
        # instantaneous conditional expectation is silence plus send mass.
        integrals = [quad(lambda y: joint_density(y, m, b)/p, -np.inf, np.inf,
                          epsabs=1e-11, epsrel=1e-11)[0]
                     for (m, b), p in zip(components, masses, strict=True)]
        q_integral = quad(q_conditional, -np.inf, np.inf, epsabs=1e-11, epsrel=1e-11)[0]
        error = max(abs(q_integral - 1), *(abs(x - 1) for x in integrals),
                    *(abs(q_integral * p + s - 1)
                      for p, s in zip(masses, silent, strict=True)))
        checks.append({"mean": mean, "center": center, "variance": variance, "bias": shift,
                       "normalized_predictor_integral": q_integral, "max_mass_error": error})
    if max(c["max_mass_error"] for c in checks) > 1e-10:
        raise ArithmeticError("Conditional-density integrity check failed")
    return checks


def write_csv(name, records):
    with (HERE / name).open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def summarize(rows):
    out = []
    rng = np.random.default_rng(PROTOCOL["bootstrap_seed"])
    for group in CONFIG["groups"]:
        for time in PROTOCOL["checkpoints"]:
            count = PROTOCOL["counts"][CONFIG["groups"].index(group)]
            indices = rng.integers(count, size=(PROTOCOL["bootstrap_draws"], count))
            for risk in PROTOCOL["risk"]:
                sample = [row for row in rows if row["group"] == group and row["epsilon"] == risk
                          and row["time"] == time]
                joint_times = [r["joint_first_gate_send_time"] for r in sample
                               if r["joint_first_gate_send_time"] is not None]
                payload_times = [r["payload_first_gate_send_time"] for r in sample
                                 if r["payload_first_gate_send_time"] is not None]
                paired_gate = [r["payload_first_gate_send_time"] - r["joint_first_gate_send_time"]
                               for r in sample if r["joint_first_gate_send_time"] is not None
                               and r["payload_first_gate_send_time"] is not None]
                origin = 0 if group == "normal" else CONFIG["onset"]
                mae_delta = np.array([r["payload_grid_abs_b_error_cm"] - r["joint_grid_abs_b_error_cm"]
                                      for r in sample])
                interval = np.quantile(mae_delta[indices].mean(axis=1), [.025, .975])
                if paired_gate:
                    pair_rng = np.random.default_rng(
                        [PROTOCOL["bootstrap_seed"], CONFIG["groups"].index(group), time, int(risk*1000)])
                    gate_indices = pair_rng.integers(len(paired_gate),
                                                     size=(PROTOCOL["bootstrap_draws"], len(paired_gate)))
                    gate_boot = np.asarray(paired_gate)[gate_indices].mean(axis=1)
                    gate_mean = float(np.mean(paired_gate))
                    gate_low, gate_high = np.quantile(gate_boot, [.025, .975])
                else:
                    gate_mean = gate_low = gate_high = ""
                out.append({
                    "group": group, "epsilon": risk, "time": time, "N": len(sample),
                    "mean_event_true_vs_null": np.mean([r["true_vs_null_event_log_lr"] for r in sample]),
                    "mean_send_event_true_vs_null": np.mean([r["true_vs_null_send_event_log_lr"] for r in sample]),
                    "mean_silence_event_true_vs_null": np.mean([r["true_vs_null_silence_event_log_lr"] for r in sample]),
                    "mean_payload_true_vs_null": np.mean([r["true_vs_null_payload_log_lr"] for r in sample]),
                    "mean_event_true_vs_opposite": np.mean([r["true_vs_opposite_event_log_lr"] for r in sample]),
                    "mean_payload_true_vs_opposite": np.mean([r["true_vs_opposite_payload_log_lr"] for r in sample]),
                    "mean_joint_log_e": np.mean([r["reference_joint_log_e"] for r in sample]),
                    "mean_payload_log_e": np.mean([r["reference_payload_log_e"] for r in sample]),
                    "joint_gate_n": len(joint_times), "payload_gate_n": len(payload_times),
                    "joint_gate_conditional_median": np.median(joint_times)-origin if joint_times else "",
                    "payload_gate_conditional_median": np.median(payload_times)-origin if payload_times else "",
                    "both_crossing_n": len(paired_gate),
                    "payload_gate_earlier_n": sum(wait < 0 for wait in paired_gate),
                    "payload_gate_equal_n": sum(wait == 0 for wait in paired_gate),
                    "payload_gate_later_n": sum(wait > 0 for wait in paired_gate),
                    "payload_minus_joint_paired_gate_median": np.median(paired_gate) if paired_gate else "",
                    "payload_minus_joint_paired_gate_mean": gate_mean,
                    "paired_gate_mean_ci95_low": gate_low, "paired_gate_mean_ci95_high": gate_high,
                    "joint_b_mae_cm": np.mean([r["joint_grid_abs_b_error_cm"] for r in sample]),
                    "payload_b_mae_cm": np.mean([r["payload_grid_abs_b_error_cm"] for r in sample]),
                    "payload_minus_joint_b_mae_cm": float(mae_delta.mean()),
                    "b_mae_difference_ci95_low": interval[0], "b_mae_difference_ci95_high": interval[1],
                    "joint_unaffected_class_retained_n": sum(r["joint_unaffected_class_retained"] for r in sample),
                    "payload_unaffected_class_retained_n": sum(r["payload_unaffected_class_retained"] for r in sample),
                    "joint_mean_arrived_groups_grid_count": np.mean([r["joint_arrived_groups_grid_count"] for r in sample]),
                    "payload_mean_arrived_groups_grid_count": np.mean([r["payload_arrived_groups_grid_count"] for r in sample]),
                })
    return out


def main():
    replay, plant, guard, log_trigger, hashes = load_frozen()
    inputs = {}
    with (FAIR / "PER_TRIAL.csv").open(encoding="utf8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["method"] == "NOM":
                inputs[row["group"], int(row["index"])] = row["frame_sha256"]
    records, grid_errors, reference_errors = [], [], []
    fixtures = zip(CONFIG["groups"], CONFIG["bias"], PROTOCOL["counts"], strict=True)
    for group_id, (group, bias, count) in enumerate(fixtures):
        for index in range(count):
            rows, grid_error, reference_error = audit_trial(
                replay, plant, guard, log_trigger, group_id, group, index, bias, inputs[group, index])
            records.extend(rows)
            grid_errors.append(grid_error)
            reference_errors.append(reference_error)
        print(f"{group}: {count} frozen trajectory hashes verified", flush=True)
    write_csv("EVENT_INFORMATION_ABLATION.csv", records)
    write_csv("EVENT_INFORMATION_SUMMARY.csv", summarize(records))
    verification = {
        "physical_paths": len(grid_errors),
        "formal_inputs_lf_normalized_sha256": hashes,
        "formal_table_lf_normalized_sha256": sha256(FAIR / "PER_TRIAL.csv"),
        "source_lf_normalized_sha256": sha256(Path(__file__)),
        "protocol_lf_normalized_sha256": sha256(HERE / "E6_PROTOCOL.json"),
        "row_count": len(records),
        "max_joint_candidate_log_lr_error": float(max(grid_errors)),
        "max_joint_reference_log_e_error": float(max(reference_errors)),
        "conditional_density_quadrature": normalization_checks(),
        "nonconcavity": curvature_counterexample(replay, plant),
        "online_payload_only_run": False,
    }
    (HERE / "EVENT_INFORMATION_VERIFICATION.json").write_text(
        json.dumps(verification, indent=2, allow_nan=False)+"\n", encoding="utf8", newline="\n")
    print(json.dumps({key: verification[key] for key in (
        "row_count", "max_joint_candidate_log_lr_error", "max_joint_reference_log_e_error")}))


if __name__ == "__main__":
    main()
