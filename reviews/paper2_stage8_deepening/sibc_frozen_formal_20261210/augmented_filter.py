"""Moment-matched augmented bias filter for trusted event information."""
from __future__ import annotations

import math
import numpy as np


class AugmentedBiasFilter:
    """Estimate state and a random-walk payload bias with an unknown onset.

    The state prior is approximated by a Gaussian after every update. A silent
    event yields an exact Gaussian update under that prior. A transmitted value
    yields a difference of two Gaussians, whose first two moments are matched.
    """

    def __init__(self, A, B, C, Q, R, P0, Z, bias_variance=1e-4, bias_process_variance=1e-4):
        self.A = np.asarray(A, dtype=float)
        self.B = np.asarray(B, dtype=float)
        self.C = np.asarray(C, dtype=float).reshape(1, -1)
        self.R = float(R)
        self.Z = float(Z)
        self.n = self.A.shape[0]
        self.transition = np.eye(self.n + 1)
        self.transition[:self.n, :self.n] = self.A
        self.process_noise = np.zeros((self.n + 1, self.n + 1))
        self.process_noise[:self.n, :self.n] = Q
        self.process_noise[-1, -1] = bias_process_variance
        self.mean = np.zeros(self.n + 1)
        self.covariance = np.zeros((self.n + 1, self.n + 1))
        self.covariance[:self.n, :self.n] = P0
        self.covariance[-1, -1] = bias_variance
        self.numerical_failures = 0

    def step(self, sent, center, payload, control):
        measurement = np.zeros(self.n + 1)
        measurement[:self.n] = self.C[0]
        if sent:
            measurement[-1] = 1.0
            value = float(payload)
            observation_noise = self.R
        else:
            value = float(center)
            observation_noise = self.R + 1.0 / self.Z
        innovation = value - float(measurement @ self.mean)
        variance = float(measurement @ self.covariance @ measurement + observation_noise)
        cross = self.covariance @ measurement
        gaussian_mean = self.mean + cross * (innovation / variance)
        gaussian_covariance = self.covariance - np.outer(cross, cross) / variance

        if sent:
            bias_innovation = value - float(center) - gaussian_mean[-1]
            bias_noise = float(gaussian_covariance[-1, -1] + 1.0 / self.Z)
            log_silence = (-0.5 * math.log1p(self.Z * gaussian_covariance[-1, -1])
                           - 0.5 * bias_innovation**2 / bias_noise)
            event_probability = -math.expm1(log_silence)
            if event_probability <= 1e-12:
                self.numerical_failures += 1
                raise ArithmeticError("Transmitted-event moment update is unresolved")
            silence_probability = math.exp(log_silence)
            cross_bias = gaussian_covariance[:, -1]
            displacement = cross_bias * (bias_innovation / bias_noise)
            ratio = silence_probability / event_probability
            posterior_mean = gaussian_mean - ratio * displacement
            posterior_covariance = (gaussian_covariance
                                    + ratio * np.outer(cross_bias, cross_bias) / bias_noise
                                    - (ratio / event_probability) * np.outer(displacement, displacement))
        else:
            posterior_mean = gaussian_mean
            posterior_covariance = gaussian_covariance

        posterior_covariance = (posterior_covariance + posterior_covariance.T) / 2
        if not np.isfinite(posterior_mean).all() or not np.isfinite(posterior_covariance).all():
            self.numerical_failures += 1
            raise ArithmeticError("Augmented filter produced nonfinite moments")
        if np.linalg.eigvalsh(posterior_covariance).min() < -1e-10:
            self.numerical_failures += 1
            raise ArithmeticError("Augmented filter covariance is not positive semidefinite")
        output = posterior_mean[:self.n].copy()
        self.mean = self.transition @ posterior_mean
        self.mean[:self.n] += self.B @ np.asarray(control, dtype=float)
        self.covariance = self.transition @ posterior_covariance @ self.transition.T + self.process_noise
        return output
