"""Outward-rounded likelihood and response bounds for scalar measurements."""
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=2", "python-flint==0.9.0"]
# ///
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
import sys

import numpy as np
from flint import arb, ctx, fmpq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "paper2_stage6_vector_correction_20261122"))
from exact_linear import add, asfloat, matmul, matrix, transpose, update


def ball(value):
    x = Fraction(value)
    return arb(fmpq(x.numerator, x.denominator))


def mv(rows, vec):
    return [sum(a*b for a, b in zip(row, vec)) for row in rows]


def trigger(distance, z):
    return -(-z * distance**2 / 2).expm1()


def rational_endpoint(endpoint):
    mantissa, exponent = endpoint.man_exp()
    return Fraction(int(mantissa)) * Fraction(2)**int(exponent)


@dataclass
class Onset:
    first_send: int
    response: list = field(default_factory=lambda: [arb(0), arb(0)])
    linear: arb = field(default_factory=arb)
    quadratic: arb = field(default_factory=arb)


class IntervalGuard:
    def __init__(self, plant, cap, epsilon, control):
        self.A, self.C, self.Q, self.P = [matrix(plant[k]) for k in ("A", "C", "Q", "P0")]
        if self.C != [[1, 0]] or matrix(plant["W"]) != [[1, 0], [0, 1]]:
            raise ValueError("This two-tank replay requires C=[1,0] and W=I")
        self.R, self.Z = Fraction(plant["R"][0][0]), Fraction(plant["Z"])
        self.cap = Fraction(str(cap))
        self.epsilon = Fraction(str(epsilon))
        self.reference = [self.cap * j / 5 for j in (-1, -2, -5, 1, 2, 5)]
        self.control = control
        self.A_ball = [[ball(v) for v in row] for row in self.A]
        self.A_float = np.array(asfloat(self.A))
        self.B_float = np.array(plant["B"], float)
        self.B_ball = [[ball(v) for v in row] for row in plant["B"]]
        self.prior = np.zeros(2)
        self.nominal_prior = [arb(0), arb(0)]
        self.onsets, self.sends = [], []
        self.send_times = []
        self.intervals = None
        self.mass = [arb(0) for _ in self.reference]
        self.ref = arb(1)

    def observe(self, frame):
        t, sent, center, payload = frame
        posterior, gain, transition = update(self.P, self.C, self.R + (0 if sent else 1/self.Z))
        variance = ball(self.P[0][0] + self.R)
        silent_variance = variance + ball(1/self.Z)
        self.P = add(matmul(matmul(self.A, posterior), transpose(self.A)), self.Q)
        # Interpret the publicly logged binary64 observations as exact real
        # inputs. Carry the mathematical nominal mean separately from the
        # frozen binary64 monitor that publishes the estimate.
        offset = arb(center) - self.nominal_prior[0]
        observation = payload if sent else center
        residual = observation - self.prior[0]
        self.monitor = self.prior + np.asarray(asfloat(gain)).ravel() * residual
        control = self.control(t)
        self.prior = self.A_float @ self.monitor + self.B_float @ control
        K = [ball(row[0]) for row in gain]
        u = arb(observation) - self.nominal_prior[0]
        # (I-KC) times the prior avoids double-counting its interval radius.
        T = [[ball(v) for v in row] for row in transition]
        corrected = mv(T, self.nominal_prior)
        nominal = [x + k*arb(observation) for x, k in zip(corrected, K)]
        self.monitor_error = [arb(float(x))-y for x, y in zip(self.monitor, nominal)]
        inputs = mv(self.B_ball, [ball(str(x)) for x in control])
        self.nominal_prior = [x+y for x, y in zip(mv(self.A_ball, nominal), inputs)]
        z = ball(self.Z)
        if sent:
            mark = arb(payload) - arb(center)
            denominator = trigger(mark, z)
            if not denominator > 0:
                raise ArithmeticError("Unresolved nominal send density")
            self.onsets.append(Onset(len(self.sends)))
            self.send_times.append(t)
            self.sends.append((mark, denominator))
        # Prior response to a unit bias active since time zero (shared by
        # the six predictable reference kernels).
        eta = mv(self.A_ball, self.onsets[0].response)[0] if self.onsets else arb(0)
        weight = ball(Fraction(1, (t+1)*(t+2)))
        for j, amplitude in enumerate(self.reference):
            b = ball(amplitude)
            shift = -b*eta
            if sent:
                shift += b
                ratio = ((u*shift - shift**2/2)/variance).exp() * trigger(mark-b, z)/denominator
            else:
                ratio = ((offset*shift - shift**2/2)/silent_variance).exp()
            self.mass[j] = (self.mass[j]+weight)*ratio
        self.ref = ball(Fraction(1, t+2)) + sum(self.mass)/len(self.mass)
        for onset in self.onsets:
            prior = mv(self.A_ball, onset.response)
            eta = prior[0]
            if sent:
                onset.linear += (1-eta)*u/variance
                onset.quadratic += (1-eta)**2/variance
            else:
                onset.linear -= offset*eta/silent_variance
                onset.quadratic += eta**2/silent_variance
            onset.response = mv(T, prior)
            if sent:
                onset.response = [x+k for x, k in zip(onset.response, K)]

    def likelihood(self, onset, amplitude, upper=False):
        gaussian = onset.linear*amplitude - onset.quadratic*amplitude**2/2
        value = (gaussian.upper() if upper else gaussian).exp()
        for mark, denominator in self.sends[onset.first_send:]:
            distance = mark-amplitude
            # Send probability increases with the absolute distance.
            if upper:
                distance = distance.abs_upper()
            value *= trigger(distance, ball(self.Z))/denominator
        return value

    def certify(self, direction, target, witness_index, witness_b):
        cutoff = self.ref*ball(self.epsilon)
        if not cutoff > 1:
            return False
        if witness_index is None or not (0 <= witness_index < len(self.onsets) and abs(witness_b) <= self.cap):
            return False
        if not self.likelihood(self.onsets[witness_index], ball(witness_b)) > cutoff:
            return False
        for onset in self.onsets:
            coefficient = sum(x*ball(d) for x, d in zip(onset.response, direction))
            pending = [(-self.cap, self.cap, 0)]
            while pending:
                lo, hi, depth = pending.pop()
                interval = ball(lo).union(ball(hi))
                if coefficient*interval > ball(target):
                    continue
                if self.likelihood(onset, interval, upper=True) < cutoff:
                    continue
                # A compatible point with insufficient support suffices to
                # refuse this proposal. An unresolved box also yields no action.
                mid = (lo+hi)/2
                if (coefficient*ball(mid) <= ball(target)
                        and self.likelihood(onset, ball(mid)) >= cutoff):
                    return False
                if depth == 16:
                    return False
                pending.extend([(lo, mid, depth+1), (mid, hi, depth+1)])
        return True

    def accept(self, direction, target):
        direction = tuple(direction)
        if self.intervals is None:
            self.intervals = {k: (-self.cap, self.cap) for k in range(len(self.onsets))}
        kept = {}
        for k, (lo, hi) in self.intervals.items():
            q = sum(ball(d)*h for d, h in zip(direction, self.onsets[k].response))
            left, right = rational_endpoint(q.lower()), rational_endpoint(q.upper())
            pieces = []
            if right > 0 and target/right <= hi:
                pieces.append((max(lo, target/right), hi))
            if left < 0 and target/left >= lo:
                pieces.append((lo, min(hi, target/left)))
            if pieces:
                kept[k] = min(x for x, _ in pieces), max(y for _, y in pieces)
        self.intervals = kept

