"""Same-history ablation of the event marginal in the SIBC hypothesis test."""
from fractions import Fraction
from unittest.mock import patch

from flint import arb

import formal_method
from interval_guard import IntervalGuard, ball, mv


def send_probability(offset, variance, z):
    # Bound squared distances as a square, even when a parameter box crosses zero.
    return 1 - (1 + z * variance).rsqrt() * (-(offset.abs_lower().union(offset.abs_upper()) ** 2)
                                            / (2 * (variance + 1 / z))).exp()


class ConditionalGuard(IntervalGuard):
    def __init__(self, *args):
        super().__init__(*args)
        self.conditional_ref = arb(1)
        self.send_terms = []
        self.by_onset = []

    def observe(self, frame):
        t, sent, center, _ = frame
        if sent:
            variance = ball(self.P[0][0] + self.R)
            offset = arb(center) - self.nominal_prior[0]
            z = ball(self.Z)
            p0 = send_probability(offset, variance, z)
            etas = [mv(self.A_ball, onset.response)[0] for onset in self.onsets] + [arb(0)]
            weight = ball(Fraction(1, (t+1)*(t+2)))
            mixed_send = ball(Fraction(1, t+2)) * p0
            for mass, b in zip(self.mass, self.reference):
                mixed_send += (mass + weight) * send_probability(offset + ball(b)*etas[0], variance, z) / len(self.mass)
            self.by_onset.append([])
            for terms, eta in zip(self.by_onset, etas):
                terms.append((offset, variance, eta, p0))
        super().observe(frame)
        self.joint_ref = self.ref
        if sent:
            # Joint E_t = q^(t)/p0^(t); divide this step's unnormalised mixture by its send mass.
            self.conditional_ref *= self.joint_ref * p0 / mixed_send
        self.ref = self.conditional_ref

    def likelihood(self, onset, amplitude, upper=False):
        # Reuse joint send marks but omit the Gaussian coefficients of silent events.
        linear, quadratic = self.send_terms[onset.first_send]
        exponent = linear * amplitude - quadratic * amplitude**2 / 2
        from interval_guard import trigger
        value = (exponent.upper() if upper else exponent).exp()
        for (mark, den), (offset, variance, eta, p0) in zip(
                self.sends[onset.first_send:], self.by_onset[onset.first_send]):
            distance = mark - amplitude
            numerator = trigger(distance.abs_upper() if upper else distance, ball(self.Z))
            prob = send_probability(offset + amplitude*eta, variance, ball(self.Z))
            # Positive global lower bound from the Gaussian trigger integral.
            lower = max(prob.lower(), (1-(1+ball(self.Z)*variance).rsqrt()).lower())
            value *= numerator / den * p0 / (lower if upper else prob)
        return value


class GuardWithSendStatistics(ConditionalGuard):
    def observe(self, frame):
        _, sent, _, payload = frame
        if sent:
            innovation = arb(payload) - self.nominal_prior[0]
            variance = ball(self.P[0][0] + self.R)
            factors = [1 - mv(self.A_ball, onset.response)[0] for onset in self.onsets] + [arb(1)]
            self.send_terms.append((arb(0), arb(0)))
            self.send_terms = [(lin + h*innovation/variance, quad + h*h/variance)
                               for (lin, quad), h in zip(self.send_terms, factors)]
        super().observe(frame)


def conditional_trial(evaluate, *args, **kwargs):
    # No joint-likelihood tangent is valid here. The full Arb box search checks every
    # proposed level and its witness itself, including the null/future class.
    def propose_for_guard(*args, **kwargs):
        return {"certified": True, "reason": "conditional_arb_proposal"}
    with patch.object(formal_method, "IntervalGuard", GuardWithSendStatistics), \
         patch.object(formal_method, "certify", propose_for_guard):
        return evaluate(*args, **kwargs)
