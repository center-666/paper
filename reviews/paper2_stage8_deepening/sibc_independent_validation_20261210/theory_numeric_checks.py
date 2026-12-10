"""Finite checks for the fixed-direction proof and mixed observation kernel."""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad

HERE = Path(__file__).resolve().parent


def gaussian(x, mean, variance):
    return math.exp(-((x - mean) ** 2) / (2 * variance)) / math.sqrt(2 * math.pi * variance)


kernel_errors = []
for variance, z, mean, center, bias in ((.27, 2., .12, .01, .35), (.07, 130., -.08, -.01, -.25),
                                         (.4, .5, 0., 0., 0.)):
    silent = (1 + z * variance) ** -.5 * math.exp(-(mean - center) ** 2 / (2 * (variance + 1 / z)))
    transmitted = quad(lambda y: gaussian(y, mean, variance) * (-math.expm1(-z * (y - center) ** 2 / 2)),
                       -np.inf, np.inf, epsabs=1e-12)[0]
    kernel_errors.append(abs(silent + transmitted - 1))

# A finite tree verifies the joint stopping-event calculation with rational masses.
from fractions import Fraction
epsilon = Fraction(1, 5)
probability_true = Fraction(1, 5)
probability_reference = Fraction(9, 10)
missing = Fraction(0)
first_exits = [Fraction(0)] * 6
for events in itertools.product((0, 1), repeat=6):
    p = q = Fraction(1)
    first = None
    for time, event in enumerate(events):
        p *= probability_true if event else 1 - probability_true
        q *= probability_reference if event else 1 - probability_reference
        if first is None and p < epsilon * q:
            first = time
    path_probability = probability_true ** sum(events) * (1 - probability_true) ** (6 - sum(events))
    if first is not None:
        missing += path_probability
        first_exits[first] += path_probability

# Singular transitions are valid for forward responses and fixed-direction support.
rng = np.random.default_rng(202612103111)
minimum_margin = float("inf")
cases = 0
for code in range(256):
    response = np.zeros(2)
    delta = np.zeros(2)
    bias = .3
    for time in range(8):
        event = (code >> time) & 1
        transition = np.array([[.8, .1], [0., 0.]]) if time == 3 else np.array([[.9, .1], [.0, .85]])
        injection = np.array([.3, .08]) * event * (time >= 2)
        response = transition @ response + injection
        delta = transition @ delta + bias * injection
        assert np.max(np.abs(delta - bias * response)) < 1e-12
        direction = rng.normal(size=2)
        q = float(direction @ response)
        lower = min(.2 * q, .4 * q)
        if lower <= 0:
            continue
        step = min(lower / float(direction @ direction), 1 / float(np.abs(direction).sum()))
        action = step * direction
        bound = 2 * step * lower - step * step * float(direction @ direction)
        actual = float(2 * delta @ action - action @ action)
        minimum_margin = min(minimum_margin, actual - bound)
        assert actual + 1e-12 >= bound > 0
        assert np.abs(action).sum() <= 1 + 1e-12
        cases += 1

checks = {"mixed_kernel_max_normalization_error": max(kernel_errors),
          "toy_finite_tree_miss_probability": float(missing),
          "toy_finite_tree_epsilon": float(epsilon),
          "toy_tree_first_exit_masses": [float(value) for value in first_exits],
          "singular_transition_event_sequences": 256,
          "positive_support_cases": cases,
          "minimum_actual_minus_certified_bound": minimum_margin}
assert max(kernel_errors) < 1e-10 and 0 < missing <= epsilon and cases > 0
(HERE / "theory_checks.json").write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8")
print(json.dumps(checks, indent=2))
