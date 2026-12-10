"""Check same-history send-only likelihoods against independent Gaussian quadrature."""
import json
from math import exp, expm1, pi, sqrt
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from flint import ctx

from conditional_ablation import GuardWithSendStatistics
from formal_experiment import plant_config
from interval_guard import ball
from simulate import control


def test():
    ctx.prec = 128
    plant = plant_config()
    filters = []
    amplitudes = (-.35, -.14, -.07, .07, .14, .35)
    frames = [(0, False, .01, None), (1, True, .02, .54), (2, False, -.04, None),
              (3, True, .12, -.67), (4, True, -.17, .33), (5, False, .05, None)]
    for onset, bias in [(0, 0.)] + [(0, b) for b in amplitudes] + [(3, .19), (4, -.24), (7, .22)]:
        filters.append(dict(onset=onset, b=bias, prior=np.zeros(2), lr=1.))
    A, B, Q, P = (np.array(plant[x], float) for x in ("A", "B", "Q", "P0"))
    z, r = float(plant["Z"]), float(plant["R"][0][0])
    guard = GuardWithSendStatistics(plant, .35, .001, control)
    weights = np.zeros(6)
    ref = 1.
    error = normalization_error = 0.
    for t, sent, c, data in frames:
        s = P[0, 0] + r
        gain = P[:, 0] / (s if sent else s+1/z)
        probs, densities = [], []
        for f in filters:
            prior, b = f["prior"], f["b"] if t >= f["onset"] else 0.
            mu = prior[0]
            def joint(x):
                return exp(-.5*(x-b-mu)**2/s)/sqrt(2*pi*s)*(-expm1(-z*(x-b-c)**2/2))
            send = quad(joint, -np.inf, np.inf, epsabs=3e-13)[0]
            normalization_error = max(normalization_error, abs(send + exp(-.5*(mu-c)**2/(s+1/z))/sqrt(1+z*s) - 1))
            probs.append(send)
            densities.append(joint(data) if sent else 1-send)
            f["prior"] = A @ (prior + gain*((data-b if sent else c)-mu)) + B @ control(t)
        weights += 1/((t+1)*(t+2))
        inactive = 1/(t+2)
        if sent:
            num = inactive*densities[0] + weights @ densities[1:7]/6
            mass = inactive*probs[0] + weights @ probs[1:7]/6
            ref *= (num/mass)/(densities[0]/probs[0])
            for f, density, prob in zip(filters, densities, probs):
                f["lr"] *= (density/prob)/(densities[0]/probs[0])
        weights *= np.array(densities[1:7])/densities[0]
        P = A @ (P - np.outer(gain, P[0])) @ A.T + Q
        guard.observe((t, sent, c, data))
        error = max(error, abs(float(guard.ref)-ref))
        for f in filters:
            index = int(np.searchsorted(guard.send_times, f["onset"]))
            if index < len(guard.onsets):
                onset = guard.onsets[index]
                b = ball(str(f["b"]))
                score = float(guard.likelihood(onset, b))
                ub = guard.likelihood(onset, (b-ball(".035")).union(b+ball(".035")), upper=True)
                assert ub >= guard.likelihood(onset, b) or ub.overlaps(guard.likelihood(onset, b))
            else:
                score = 1.
            error = max(error, abs(score-f["lr"])/max(1.,abs(f["lr"])))
    assert error < 2e-11 and normalization_error < 2e-12, (error, normalization_error)
    return {"frames": len(frames), "candidate_filters": len(filters),
            "max_probability_normalization_error": normalization_error,
            "maximum_scaled_discrepancy": error}


if __name__ == "__main__":
    result = test()
    print(json.dumps(result))
    Path(__file__).with_name("conditional_checks.json").write_text(json.dumps(result, indent=2)+"\n")
