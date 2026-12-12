"""Causal reference likelihoods for R1 and R2 development comparisons.

The candidate likelihoods use the complete received symbol: silence, or a
transmitted payload together with its event-trigger factor. Onset candidates
that have not yet affected a transmitted payload have likelihood ratio one.
Candidates with the same first affected transmission have identical histories
and are merged with their prior weights.
"""
from __future__ import annotations

import math
import numpy as np
from scipy.special import logsumexp


def log_trigger(value: np.ndarray | float, z: float) -> np.ndarray | float:
    """Log of 1-exp(-z*x^2/2), evaluated without cancellation."""
    x = np.asarray(value, dtype=float)
    with np.errstate(divide="ignore", invalid="raise", over="raise"):
        result = np.log(-np.expm1(-z * x * x / 2.0))
    return float(result) if result.ndim == 0 else result


class PathReferenceTracker:
    """Track fixed-onset mixture R1 and a causal plug-in predictive process R2."""

    def __init__(self, amplitudes, horizon, null_weight, z):
        self.amplitudes = np.asarray(amplitudes, dtype=float)
        self.horizon = int(horizon)
        self.null_weight = float(null_weight)
        self.attack_weight = 1.0 - self.null_weight
        self.z = float(z)
        if not (0.0 < self.null_weight < 1.0):
            raise ValueError("null_weight must lie strictly between zero and one")
        if self.horizon <= 0 or self.amplitudes.ndim != 1 or not self.amplitudes.size:
            raise ValueError("invalid onset horizon or amplitude grid")

        # Rows correspond to the first transmitted time at which a fixed onset
        # can affect the payload. H_post is the unit-bias posterior response.
        self.cohort_times = np.empty(0, dtype=int)
        self.cohort_counts = np.empty(0, dtype=int)
        self.H_post = np.empty((0, 2), dtype=float)
        self.log_likelihood = np.empty((0, self.amplitudes.size), dtype=float)
        self.last_send = -1
        self.r2_log_e = 0.0
        self.r2_previous_choice = None
        self.r1_log_e = 0.0

    def _increment(self, sent, center, payload, nominal_prior, covariance,
                   H_prior, amplitudes, r, z):
        """Return complete-symbol log likelihood increments for candidates."""
        S = float(covariance[0, 0] + r)
        V = S + 1.0 / z
        if sent:
            u = float(payload - nominal_prior[0])
            mark = float(payload - center)
            eta = np.asarray(H_prior, dtype=float)[..., 0]
            b = np.asarray(amplitudes, dtype=float)
            shift = (1.0 - eta[..., None]) * b
            gaussian = (u * shift - 0.5 * shift * shift) / S
            trigger = log_trigger(mark - b, z) - log_trigger(mark, z)
            return gaussian + trigger
        residual = float(center - nominal_prior[0])
        eta = np.asarray(H_prior, dtype=float)[..., 0]
        b = np.asarray(amplitudes, dtype=float)
        return (-residual * eta[..., None] * b
                - 0.5 * eta[..., None] ** 2 * b * b) / V

    def step(self, frame, nominal_prior, covariance, A, r):
        """Update both reference processes from one causal public frame.

        R2 selects a fixed-onset/amplitude model using only likelihoods through
        t-1, then scores the current complete symbol under that model.
        """
        t, sent, center, payload = frame
        if t >= self.horizon:
            raise ValueError("frame lies outside the frozen reference horizon")
        nominal_prior = np.asarray(nominal_prior, dtype=float)
        covariance = np.asarray(covariance, dtype=float)
        A = np.asarray(A, dtype=float)

        # Choose R2's model before inspecting this frame. Ties at log LR <= 0
        # select the null predictor, whose log increment is exactly zero.
        selected = None
        selected_score = 0.0
        if self.log_likelihood.size:
            flat_index = int(np.argmax(self.log_likelihood))
            selected_score = float(self.log_likelihood.flat[flat_index])
            if selected_score > 0.0:
                cohort, amp_index = np.unravel_index(flat_index, self.log_likelihood.shape)
                selected = (int(cohort), int(amp_index))

        # Predict the unit response for all already affected onset cohorts.
        H_prior = self.H_post @ A.T

        if selected is None:
            r2_increment = 0.0
        else:
            cohort, amp_index = selected
            increment = self._increment(
                sent, center, payload, nominal_prior, covariance,
                H_prior[cohort:cohort + 1],
                self.amplitudes[amp_index:amp_index + 1], r, self.z)
            r2_increment = float(increment[0, 0])
        self.r2_log_e += r2_increment
        self.r2_previous_choice = selected

        # Update every existing fixed-path likelihood using the observed
        # send/silence branch. The covariance is common to all bias values.
        if self.log_likelihood.size:
            self.log_likelihood += self._increment(
                sent, center, payload, nominal_prior, covariance,
                H_prior, self.amplitudes[None, :], r, self.z)

        # Every onset between the previous transmitted time and this one has
        # the same first affected symbol and hence the same conditional path.
        S = float(covariance[0, 0] + r)
        if sent:
            new_count = int(t - self.last_send)
            if new_count <= 0:
                raise ArithmeticError("onset cohort has nonpositive prior mass")
            zero_response = np.zeros((1, 2), dtype=float)
            new_log_lr = self._increment(
                True, center, payload, nominal_prior, covariance,
                zero_response, self.amplitudes[None, :], r, self.z)[0]
            self.cohort_times = np.append(self.cohort_times, int(t))
            self.cohort_counts = np.append(self.cohort_counts, new_count)
            self.H_post = np.vstack((self.H_post, np.zeros((1, 2), dtype=float)))
            self.log_likelihood = np.vstack((self.log_likelihood, new_log_lr))
            self.last_send = int(t)

        # Advance all posterior response states through the current update.
        if self.H_post.size:
            if sent:
                gain = covariance[:, 0] / S
                update = np.eye(2)
                update[:, 0] -= gain
                self.H_post = self.H_post @ A.T @ update.T + gain[None, :]
            else:
                S_silent = S + 1.0 / self.z
                gain = covariance[:, 0] / S_silent
                update = np.eye(2)
                update[:, 0] -= gain
                self.H_post = self.H_post @ A.T @ update.T

        active_onsets = int(self.cohort_counts.sum())
        inactive_onsets = self.horizon - active_onsets
        if inactive_onsets < 0:
            raise ArithmeticError("merged onset weights exceed frozen horizon")
        terms = [math.log(self.null_weight)]
        if inactive_onsets:
            terms.append(math.log(self.attack_weight * inactive_onsets / self.horizon))
        if self.log_likelihood.size:
            log_weights = (math.log(self.attack_weight)
                           + np.log(self.cohort_counts[:, None]
                                    / (self.horizon * self.amplitudes.size)))
            terms.extend((log_weights + self.log_likelihood).ravel().tolist())
        self.r1_log_e = float(logsumexp(np.asarray(terms, dtype=float)))

        return {
            "log_e_r1": self.r1_log_e,
            "log_e_r2": self.r2_log_e,
            "r2_increment": r2_increment,
            "r2_selected_score": selected_score,
            "r2_selected_cohort": "" if selected is None else selected[0],
            "r2_selected_amplitude": "" if selected is None else float(self.amplitudes[selected[1]]),
            "active_onset_count": active_onsets,
        }
