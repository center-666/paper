"""Generate paired two-tank event histories from independent random streams."""
from __future__ import annotations

import math
import numpy as np


def control(t):
    return np.array([.15 if t % 120 < 60 else .08, .05])


def generate(seed, group, index, bias, onset, plant, steps=608):
    physical, trigger, phase = [np.random.default_rng(child) for child in
                                np.random.SeedSequence([seed, group, index]).spawn(3)]
    A, B, Q, P = (np.asarray(plant[key], dtype=float) for key in ("A", "B", "Q", "P0"))
    C = np.asarray(plant["C"], dtype=float).reshape(-1)
    R = float(plant["R"][0][0])
    Z = float(plant["Z"])
    half_width = float(plant["quantization_half_width"])
    state = np.linalg.cholesky(P) @ physical.normal(size=2)
    process_factor = np.linalg.cholesky(Q)
    prior = np.zeros(2)
    frames, states = [], []
    for t in range(steps):
        measurement = float(C @ state + math.sqrt(R) * physical.normal())
        offset = 0. if t == 0 else half_width * .999999999 * (2 * phase.random() - 1)
        center = float(C @ prior + offset)
        sent = bool(trigger.random() > math.exp(-Z * (measurement - center)**2 / 2))
        payload = measurement + (bias if t >= onset else 0.) if sent else None
        gain = P @ C / (float(C @ P @ C) + R + (0 if sent else 1 / Z))
        posterior = prior + gain * ((payload if sent else center) - C @ prior)
        posterior_covariance = (np.eye(2) - np.outer(gain, C)) @ P
        P = A @ posterior_covariance @ A.T + Q
        P = (P + P.T) / 2
        frames.append((t, sent, center, payload))
        states.append(state.copy())
        prior = A @ posterior + B @ control(t)
        state = A @ state + B @ control(t) + process_factor @ physical.normal(size=2)
    return frames, np.asarray(states)
