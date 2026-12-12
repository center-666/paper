"""Independent unmerged-path checks for R1/R2 and conditional-kernel mass."""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.integrate import quad
from scipy.special import logsumexp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "experiments/p2_final_baselines_20261212"))
sys.path.insert(0, str(ROOT / "reviews/paper2_stage8_deepening/submission_evidence/fast"))
sys.path.insert(0, str(Path("D:/wenxian/paper2/reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/concise_revision")))

import run_experiments as fair
from double_sibc import Receiver
from reference_models import PathReferenceTracker, log_trigger


def direct_check(gid, index):
    cfg = json.loads((HERE / "REFERENCE_CONFIG.json").read_text(encoding="utf-8"))
    amplitudes = np.asarray(cfg["reference_comparison"]["R1"]["amplitude_prior_cm"], dtype=float)
    horizon = int(cfg["horizon"])
    null_weight = float(cfg["reference_comparison"]["R1"]["null_path_weight"])
    seed = int(cfg["reference_comparison"]["seed"])
    bias = float(cfg["groups"][gid]["bias_cm"])
    frames, _ = fair.generate(seed, gid, index, 2.0, bias)
    receiver = Receiver(fair.frozen.plant, fair.frozen.replay.control)
    tracker = PathReferenceTracker(amplitudes, horizon, null_weight, float(receiver.Z))
    log_lr = np.zeros((horizon, amplitudes.size), dtype=float)
    H_post = np.zeros((horizon, 2), dtype=float)
    r2_log_e = 0.0
    max_r1_error = 0.0
    max_r2_error = 0.0
    candidate_weight = (1.0-null_weight)/(horizon*amplitudes.size)

    for frame in frames:
        t, sent, center, payload = frame
        prior = receiver.prior.copy()
        covariance = receiver.P.copy()
        result = tracker.step(frame, prior, covariance, receiver.A, receiver.R)
        H_prior = H_post @ receiver.A.T
        if np.max(log_lr) > 0.0:
            flat = int(np.argmax(log_lr))
            onset, amp_index = np.unravel_index(flat, log_lr.shape)
            b = amplitudes[amp_index]
            h = H_prior[onset, 0]
            S = covariance[0, 0] + receiver.R
            V = S + 1.0 / receiver.Z
            if sent:
                shift = b*(1.0-h)
                mark = payload-center
                r2_increment = ((payload-prior[0])*shift-.5*shift*shift)/S
                r2_increment += log_trigger(mark-b, receiver.Z)-log_trigger(mark, receiver.Z)
            else:
                r = center-prior[0]
                r2_increment = (-r*b*h-.5*b*b*h*h)/V
        else:
            r2_increment = 0.0
        r2_log_e += float(r2_increment)

        active = np.arange(horizon) <= t
        S = float(covariance[0, 0] + receiver.R)
        V = S + 1.0/receiver.Z
        if sent:
            mark = float(payload-center)
            u = float(payload-prior[0])
            eta = H_prior[:, 0]
            shift = (1.0-eta[:, None])*amplitudes[None, :]
            increment = (u*shift-.5*shift*shift)/S
            increment += log_trigger(mark-amplitudes, receiver.Z)-log_trigger(mark, receiver.Z)
            log_lr[active] += increment[active]
        else:
            residual = float(center-prior[0])
            eta = H_prior[:, 0]
            increment = (-residual*eta[:, None]*amplitudes[None, :]
                         -.5*eta[:, None]**2*amplitudes[None, :]**2)/V
            log_lr[active] += increment[active]

        if sent:
            gain = covariance[:, 0]/S
        else:
            gain = covariance[:, 0]/V
        update = np.eye(2)
        update[:, 0] -= gain
        H_post = H_prior @ update.T
        if sent:
            H_post[active] += gain[None, :]

        direct_log_e_r1 = float(np.logaddexp(math.log(null_weight),
                                             math.log(candidate_weight)+logsumexp(log_lr)))
        max_r1_error = max(max_r1_error, abs(direct_log_e_r1-result["log_e_r1"]))
        max_r2_error = max(max_r2_error, abs(r2_log_e-result["log_e_r2"]))
        receiver.step(frame)

    return {"group": cfg["groups"][gid]["name"], "index": index,
            "max_abs_log_e_r1_error_unmerged": max_r1_error,
            "max_abs_log_e_r2_error_unmerged": max_r2_error,
            "passed": max(max_r1_error, max_r2_error) < 2e-10}


def kernel_mass_checks():
    z = 2.0
    cases = ((0.0, 0.013, 0.08, -0.14),
             (0.07, -0.021, 0.12, 0.35),
             (-0.11, 0.024, 0.06, 0.07))
    rows = []
    for mean, center, variance, bias in cases:
        silence = (1.0+z*variance)**-.5 * math.exp(
            -z*(mean-center)**2/(2.0*(1.0+z*variance)))

        def sent_density(value):
            clean = value-bias
            gaussian = math.exp(-(clean-mean)**2/(2.0*variance)) / math.sqrt(2*math.pi*variance)
            trigger = -math.expm1(-z*(clean-center)**2/2.0)
            return gaussian*trigger

        sent_mass, error = quad(sent_density, -math.inf, math.inf,
                                epsabs=1e-11, epsrel=1e-11, limit=250)
        rows.append({"mean": mean, "center": center, "variance": variance,
                     "bias": bias, "silence_mass": silence,
                     "sent_mass_quad": sent_mass, "quad_error_bound": error,
                     "total_mass_error": abs(silence+sent_mass-1.0)})
    return rows


def main():
    fair.setup()
    rows = [direct_check(0, 0), direct_check(1, 0), direct_check(4, 13)]
    mass = kernel_mass_checks()
    passed = all(r["passed"] for r in rows) and max(r["total_mass_error"] for r in mass) < 1e-9
    result = {"direct_unmerged_path_checks": rows,
              "conditional_kernel_mass_checks": mass,
              "passed": passed,
              "interpretation": "R1 onset-cohort merge and causal R2 recursion match direct discrete-path updates; send/silence kernels integrate to one numerically in the checked cases."}
    (HERE / "REFERENCE_VERIFICATION.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
