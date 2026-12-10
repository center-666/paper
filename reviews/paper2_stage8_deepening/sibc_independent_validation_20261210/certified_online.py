"""Outward-rounded online guard for fixed-direction SIBC output."""
from __future__ import annotations

from fractions import Fraction
import sys
from pathlib import Path

from flint import ctx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code"))
from binary_query import TwoTank, ball
from run_independent import FixedDirectionSIBC


class CertifiedFixedDirectionSIBC:
    """Apply interval checks to every accepted constraint and published action.

    A failed or unresolved check yields zero output. All inputs are current
    public frames. The verification state contains only accepted constraints.
    """

    def __init__(self, use_bisection=False, precision_bits=128):
        ctx.prec = precision_bits
        self.candidate = FixedDirectionSIBC(use_bisection)
        self.guard = TwoTank()
        self.available = True

    def step(self, frame):
        if not self.available:
            return (Fraction(0), Fraction(0)), {"reason": "guard_unavailable"}
        try:
            self.guard.observe(frame)
            action, _, query, _, _ = self.candidate.step(frame)
            accepted = []
            if query and query["direction"]:
                direction = tuple(Fraction(value) for value in query["direction"])
                for result in query["levels"]:
                    if not result["certified"]:
                        continue
                    target = Fraction(result["target"])
                    passed = self.guard.certify(direction, target, query["onset"],
                                                Fraction(query["amplitude"]))
                    accepted.append({"target": str(target), "verified": passed})
                    if passed:
                        self.guard.accept(direction, target)
                        # Only interval endpoints are needed for this method.
                        self.guard.old = None
                        self.guard.directions = []
            if not any(action):
                return action, {"reason": "zero_candidate", "accepted": accepted}
            if any(not item["verified"] for item in accepted) or not self.guard.intervals:
                return (Fraction(0), Fraction(0)), {"reason": "unverified_constraint", "accepted": accepted}
            action = tuple(Fraction(value) for value in action)
            if sum(map(abs, action)) > 1:
                return (Fraction(0), Fraction(0)), {"reason": "output_limit", "accepted": accepted}
            supports = []
            for onset, (lo, hi) in self.guard.intervals.items():
                response = self.guard.onsets[onset].response
                projection = sum(ball(component) * value for component, value in zip(action, response))
                supports.extend(((ball(lo) * projection).lower(), (ball(hi) * projection).lower()))
            monitor_difference = sum(ball(component) * error for component, error in
                                     zip(action, self.guard.monitor_error))
            guaranteed = 2 * (min(supports) + monitor_difference.lower()) - ball(sum(v * v for v in action))
            if not guaranteed > 0:
                return (Fraction(0), Fraction(0)), {"reason": "unverified_output", "accepted": accepted}
            return action, {"reason": "verified", "accepted": accepted, "bound": str(guaranteed)}
        except (ArithmeticError, ValueError, OverflowError):
            self.available = False
            return (Fraction(0), Fraction(0)), {"reason": "guard_unavailable"}
