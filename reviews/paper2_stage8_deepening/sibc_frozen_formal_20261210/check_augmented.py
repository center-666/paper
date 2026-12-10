"""Check the augmented transmitted-event moments against numerical quadrature."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad_vec

from augmented_filter import AugmentedBiasFilter


def check():
    rng = np.random.default_rng(202612103211)
    errors = []
    for _ in range(25):
        matrix = rng.normal(size=(3, 3))
        covariance = matrix @ matrix.T * .03 + np.eye(3) * .01
        mean = rng.normal(size=3) * .1
        payload = float(rng.normal() * .2)
        center = float(rng.normal() * .05)
        observation = np.array([1., 0., 1.])
        variance = float(observation @ covariance @ observation + .02)
        cross = covariance @ observation
        gaussian_mean = mean + cross * (payload - observation @ mean) / variance
        gaussian_cov = covariance - np.outer(cross, cross) / variance
        standard_deviation = math.sqrt(gaussian_cov[-1, -1])
        projection = gaussian_cov[:, -1] / gaussian_cov[-1, -1]
        conditional_cov = gaussian_cov - np.outer(gaussian_cov[:, -1], gaussian_cov[-1, :]) / gaussian_cov[-1, -1]

        def integrand(beta):
            density = math.exp(-.5 * ((beta - gaussian_mean[-1]) / standard_deviation) ** 2) / (math.sqrt(2 * math.pi) * standard_deviation)
            event = -math.expm1(-((payload - center - beta) ** 2))
            conditional_mean = gaussian_mean + projection * (beta - gaussian_mean[-1])
            second = conditional_cov + np.outer(conditional_mean, conditional_mean)
            return density * event * np.r_[1., conditional_mean, second.ravel()]

        moments = quad_vec(integrand, -np.inf, np.inf, epsabs=1e-11, epsrel=1e-11)[0]
        reference_mean = moments[1:4] / moments[0]
        reference_covariance = moments[4:].reshape(3, 3) / moments[0] - np.outer(reference_mean, reference_mean)
        baseline = AugmentedBiasFilter(np.eye(2), np.zeros((2, 1)), [[1., 0.]], np.zeros((2, 2)),
                                       .02, np.eye(2), 2., bias_process_variance=0.)
        baseline.mean = mean.copy()
        baseline.covariance = covariance.copy()
        baseline.step(True, center, payload, [0.])
        errors.append(max(float(np.max(np.abs(baseline.mean - reference_mean))),
                          float(np.max(np.abs(baseline.covariance - reference_covariance)))))
    assert max(errors) < 1e-9, max(errors)
    result = {"random_sent_cases": len(errors), "maximum_moment_error": max(errors)}
    path = Path(__file__).resolve().parent / "augmented_checks.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))


if __name__ == "__main__":
    check()
