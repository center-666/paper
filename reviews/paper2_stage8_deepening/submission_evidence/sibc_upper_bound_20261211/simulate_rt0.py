"""Reconstruct registered rt0 trajectories from the frozen random streams."""
import numpy as np
from method import PLANT as BASE_PLANT

PLANT = {**BASE_PLANT, "quantization_half_width": "0"}


def control(t):
    return np.array([.15 if t % 120 < 60 else .08, .05])


def generate(seed, group, index, bias, onset, plant=PLANT, steps=608):
    physical, trigger, _ = [np.random.default_rng(child) for child in
                            np.random.SeedSequence([seed, group, index]).spawn(3)]
    A, B, Q, covariance = (np.asarray(plant[key], dtype=float) for key in ("A", "B", "Q", "P0"))
    C = np.asarray(plant["C"], dtype=float).reshape(-1)
    R, Z = float(plant["R"][0][0]), float(plant["Z"])
    state = np.linalg.cholesky(covariance) @ physical.normal(size=2)
    process_factor = np.linalg.cholesky(Q)
    prior = np.zeros(2)
    frames, states = [], []
    for t in range(steps):
        measurement = float(C @ state + np.sqrt(R) * physical.normal())
        center = float(C @ prior)
        sent = bool(trigger.random() > np.exp(-Z*(measurement-center)**2/2))
        payload = measurement+(bias if t >= onset else 0.) if sent else None
        gain = covariance@C/(float(C@covariance@C)+R+(0 if sent else 1/Z))
        posterior = prior+gain*((payload if sent else center)-float(C@prior))
        posterior_covariance=(np.eye(2)-np.outer(gain,C))@covariance
        covariance=A@posterior_covariance@A.T+Q
        covariance=(covariance+covariance.T)/2
        frames.append((t,sent,center,payload))
        states.append(state.copy())
        prior=A@posterior+B@control(t)
        state=A@state+B@control(t)+process_factor@physical.normal(size=2)
    return frames,np.asarray(states)
