"""Fixed-direction double-precision receiver for the two-state numerical example."""
import math
import sys
from pathlib import Path
import numpy as np

FORMAL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FORMAL.parent / "submission_evidence/fast"))
from method import Fast, GUARD, ideal, log_trigger


class Receiver(Fast):
    """Reuse the grid proposal and piecewise-concave search, not the old action path."""
    def __init__(self, plant, control):
        super().__init__(model=plant, control=control)
        self.direction = None

    def step(self, frame):
        t, sent, center, payload = frame
        variance = self.P[0, 0] + self.R
        silent_variance = variance + 1 / self.Z
        gain = self.P[:, 0] / (variance if sent else silent_variance)
        update = np.eye(2)
        update[:, 0] -= gain
        transition = update @ self.A
        self.P = self.A @ (update @ self.P) @ self.A.T + self.Q
        self.P = (self.P + self.P.T) / 2
        offset = center - self.prior[0]
        residual = payload - self.prior[0] if sent else offset
        self.monitor = self.prior + gain * residual
        self.prior = self.A @ self.monitor + self.B @ self.control(t)
        if sent:
            self.H = np.vstack((self.H, [0., 0.]))
            self.linear = np.append(self.linear, 0.)
            self.curvature = np.append(self.curvature, 0.)
            self.marks = np.append(self.marks, payload-center)
            self.log_den = np.append(self.log_den, log_trigger(payload-center, self.Z))
        predicted = self.H @ self.A.T
        eta = predicted[:, 0]
        reference_shift = -self.reference * (eta[0] if eta.size else 0.)
        if sent:
            reference_shift += self.reference
            log_ratio = ((residual * reference_shift - reference_shift**2 / 2) / variance
                         + log_trigger(payload-center-self.reference, self.Z) - self.log_den[-1])
            self.linear += (1-eta) * residual / variance
            self.curvature += (1-eta)**2 / variance
        else:
            log_ratio = (offset * reference_shift - reference_shift**2 / 2) / silent_variance
            self.linear -= offset * eta / silent_variance
            self.curvature += eta**2 / silent_variance
        self.log_mass = np.logaddexp(self.log_mass, -math.log((t+1)*(t+2))) + log_ratio
        self.H = predicted @ update.T
        if sent:
            self.H += gain

        log = None
        hold = False
        if t in self.queries:
            direction, witness = self.propose()
            cutoff = math.log(self.confidence) + np.logaddexp(
                -math.log(t+2), np.logaddexp.reduce(self.log_mass)-math.log(self.reference.size))
            levels = []
            if direction is not None and cutoff > GUARD:
                for level in self.levels:
                    target = level * np.abs(direction).sum()
                    try:
                        passed = self.certify(direction, target, cutoff, witness)
                    except (ValueError, ArithmeticError, RuntimeError):
                        passed = False
                    if not passed:
                        hold = True
                        break
                    old = self.intervals
                    if old is None:
                        old = dict.fromkeys(range(len(self.H)), self.prior_interval)
                    kept = {}
                    coefficients = self.H @ direction
                    for k, (low, high) in old.items():
                        q = coefficients[k]
                        if q > 0:
                            low = max(low, target/q)
                        elif q < 0:
                            high = min(high, target/q)
                        else:
                            continue
                        if low <= high:
                            kept[k] = (low, high)
                    self.intervals = kept
                    self.direction = direction.copy()
                    levels.append(level)
            log = dict(t=t, accepted=levels, hold=hold, direction=None if self.direction is None
                       else self.direction.tolist(), intervals=self.intervals)
        action = np.zeros(2)
        if self.intervals and self.direction is not None and not hold:
            keys = np.fromiter(self.intervals, dtype=int)
            boxes = np.asarray(list(self.intervals.values()))
            q = self.H[keys] @ self.direction
            lower = np.minimum(boxes[:, 0]*q, boxes[:, 1]*q).min()
            if lower > 0:
                action = ideal(self.direction, lower)
        return self.monitor, action, gain, transition, log
