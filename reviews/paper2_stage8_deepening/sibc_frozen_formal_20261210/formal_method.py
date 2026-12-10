"""Fixed-direction interval compensation with an outward-rounded online guard."""
from __future__ import annotations

from decimal import Decimal, localcontext
from fractions import Fraction
import math
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from flint import ctx

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
sys.path.insert(0, str(STAGE / "code"))
import experiment
from experiment import ScoredGrid, choose_point, update, asfloat, matmul
from fixed_amplitude import capped_halfspace_action
from signed_certify import SignedRecord, certify, restrict
from vector_record import I
from interval_guard import IntervalGuard, ball


def decimal_fraction(value):
    with localcontext() as context:
        context.prec = 80
        result = Decimal(value.numerator) / Decimal(value.denominator)
    if Fraction(result) != value:
        raise ArithmeticError("Projection target is not exactly representable")
    return result


class FixedDirectionSIBC:
    """Maintain historical amplitude intervals and a fixed certified direction."""

    def __init__(self, plant, cap, epsilon, queries, control, use_bisection=False):
        ctx.prec = 128
        self.cap = Fraction(str(cap))
        self.decimal_cap = Decimal(str(cap))
        self.epsilon = str(epsilon)
        self.queries = frozenset(queries)
        self.control = control
        self.use_bisection = use_bisection
        self.A = np.asarray(plant["A"], dtype=float)
        self.B = np.asarray(plant["B"], dtype=float)
        self.model = dict(A=plant["A"], C=plant["C"], Q=plant["Q"], P0_prior=plant["P0"],
                          R=plant["R"][0][0], Z=plant["Z"], W=plant["W"],
                          quantization_half_width=plant["quantization_half_width"])
        self.core = SignedRecord(self.model, Decimal(str(cap)))
        self.guard = IntervalGuard(plant, cap, epsilon, control)
        self.grid = [str(Decimal(str(cap)) * Decimal(i) / 5)
                     for i in (-5, -4, -3, -2, -1, 1, 2, 3, 4, 5)]
        self.intervals = None
        self.direction = None
        self.prior = np.zeros(2)
        self.monitor = np.zeros(2)
        self.radius = (Fraction(0), Fraction(0))
        self.available = True

    def _accept(self, view, direction, target):
        intervals = self.intervals
        if intervals is None:
            intervals = {k: (-self.cap, self.cap) for k in range(view.n)}
        kept = {}
        for k, box in intervals.items():
            updated = restrict(box, view.support_coefficient(k, direction), target)
            if updated is not None:
                kept[k] = updated
        self.intervals = kept
        self.direction = direction
        self.guard.accept(direction, target)

    def step(self, frame):
        started = perf_counter()
        t, sent, center, payload = frame
        if not self.available:
            return {"action": (Fraction(0), Fraction(0)), "reason": "unavailable", "query": None,
                    "elapsed": perf_counter() - started}
        try:
            self.guard.observe(frame)
            _, gain, transition = update(self.core.P, self.core.C,
                                         self.core.R + (0 if sent else 1 / self.core.Z))
            kalman_gain = np.asarray(asfloat(gain)).ravel()
            transition_exact = matmul(transition, self.core.A)
            transition_float = np.asarray(asfloat(transition_exact))
            offset = center - self.prior[0]
            residual = payload - self.prior[0] if sent else offset
            self.monitor = self.prior + kalman_gain * residual
            self.prior = self.A @ self.monitor + self.B @ np.asarray(self.control(t))
            self.core.append(sent, repr(float(residual)) if sent else None, repr(float(offset)))
            self.radius = tuple(Fraction(math.ceil(2**48 * (sum(abs(x) * y for x, y in zip(row, self.radius))
                                                          + (abs(g[0]) * self.cap if sent else 0))), 2**48)
                                for row, g in zip(transition_exact, gain))
            query = None
            unresolved = False
            query_elapsed = 0.0
            if t in self.queries:
                query_start = perf_counter()
                view = self.core.view()
                scored = ScoredGrid(view)
                direction, point, amplitude = choose_point(scored, self.grid)
                query = {"time": t, "score": str(scored.score), "onset": scored.onset,
                         "amplitude": str(amplitude), "point": point.tolist(), "levels": []}
                if direction:
                    witness = view.likelihood(scored.onset, I.exact(amplitude))
                    scale = sum(map(abs, direction))
                    accepted = None
                    for level in (Fraction(1, 40), Fraction(1, 20), Fraction(1, 10)):
                        target = level * scale
                        result = certify(view, direction, decimal_fraction(target), self.decimal_cap,
                                         self.epsilon, 64, witness)
                        if result["certified"]:
                            verified = self.guard.certify(direction, target, scored.onset, Fraction(amplitude))
                            result["arb_verified"] = bool(verified)
                            if not verified:
                                unresolved = True
                                query["levels"].append(result)
                                break
                            self._accept(view, direction, target)
                            accepted = target
                        query["levels"].append(result)
                        if not result["certified"]:
                            if result["reason"] in ("node_budget", "feasible_or_unresolved", "no_verified_witness"):
                                unresolved = True
                            break
                    if accepted is not None and self.use_bisection and not unresolved:
                        low, high = accepted, self.cap * scale
                        for _ in range(4):
                            target = (low + high) / 2
                            result = certify(view, direction, decimal_fraction(target), self.decimal_cap,
                                             self.epsilon, 64, witness)
                            if result["certified"]:
                                verified = self.guard.certify(direction, target, scored.onset, Fraction(amplitude))
                                result["arb_verified"] = bool(verified)
                                if not verified:
                                    unresolved = True
                                    query["levels"].append(result)
                                    break
                                self._accept(view, direction, target)
                                low = target
                            else:
                                high = target
                                if result["reason"] in ("node_budget", "feasible_or_unresolved", "no_verified_witness"):
                                    unresolved = True
                            query["levels"].append(result)
                            if unresolved:
                                break
                query_elapsed = perf_counter() - query_start
            action = (Fraction(0), Fraction(0))
            reason = "zero"
            if self.direction and self.intervals and not unresolved:
                lower = None
                for k, box in self.intervals.items():
                    response = self.core.support_coefficient(k, self.direction)
                    candidate = min(Fraction(q) * endpoint for q in (response.lo, response.hi) for endpoint in box)
                    lower = candidate if lower is None else min(lower, candidate)
                if lower is not None and lower > 0:
                    ideal, _ = capped_halfspace_action((self.direction, lower), self.core.W, Fraction(1))
                    action = experiment.publish(self.monitor, ideal, self.radius)[:2][0]
                    if any(action):
                        action = tuple(Fraction(value) for value in action)
                        supports = []
                        for onset, (lo, hi) in self.guard.intervals.items():
                            response = self.guard.onsets[onset].response
                            projection = sum(ball(a) * h for a, h in zip(action, response))
                            supports.extend(((ball(lo) * projection).lower(), (ball(hi) * projection).lower()))
                        discrepancy = sum(ball(a) * error for a, error in zip(action, self.guard.monitor_error))
                        bound = 2 * (min(supports) + discrepancy.lower()) - ball(sum(a * a for a in action))
                        if sum(map(abs, action)) > 1 or not bound > 0:
                            action = (Fraction(0), Fraction(0))
                            reason = "unresolved_output"
                        else:
                            reason = "verified"
            if unresolved:
                reason = "unresolved_certificate"
            return {"monitor": self.monitor.copy(), "action": action, "reason": reason, "query": query,
                    "gain": kalman_gain, "transition": transition_float,
                    "elapsed": perf_counter() - started, "query_elapsed": query_elapsed}
        except (ArithmeticError, ValueError, OverflowError) as error:
            self.available = False
            return {"monitor": self.monitor.copy(), "action": (Fraction(0), Fraction(0)),
                    "reason": "unavailable", "error": str(error), "query": None,
                    "elapsed": perf_counter() - started, "query_elapsed": 0.0}
