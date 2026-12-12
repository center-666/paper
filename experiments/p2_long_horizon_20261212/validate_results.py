"""Check the registered sample, calibration and stored aggregate identities."""
from collections import Counter, defaultdict
import json
import numpy as np
from run import CFG, HERE, read_csv


def main():
    peaks = np.sort([float(row["maximum_log_glr"]) for row in read_csv(HERE / "CALIBRATION.csv")])
    assert len(peaks) == CFG["calibration_trials"] and np.isfinite(peaks).all()
    cuts = json.loads((HERE / "THRESHOLDS.json").read_text(encoding="utf-8"))
    for risk, rank in CFG["calibration_rank"].items():
        assert cuts[risk] == peaks[rank-1]
    rows = read_csv(HERE / "PER_TRIAL.csv")
    samples = Counter((r["group"], r["window"], r["method"]) for r in rows)
    for group, count in zip(CFG["groups"], CFG["trials_per_group"]):
        assert all(n == count for (g, _, _), n in samples.items() if g == group)
        assert sum(g == group for g, _, _ in samples) == 8*len(CFG["windows"])
    aggregate = defaultdict(list)
    for row in rows:
        aggregate[row["group"], row["window"], row["method"]].append(float(row["mse"]))
        assert np.isfinite(float(row["mse"])) and float(row["mse"]) >= 0
        assert 0 <= int(row["sent"]) <= CFG["steps"]
    for row in read_csv(HERE / "SUMMARY.csv"):
        key = row["group"], row["window"], row["method"]
        np.testing.assert_allclose(float(row["mse"]), np.mean(aggregate[key]), atol=1e-15)
    curves = defaultdict(list)
    for row in read_csv(HERE / "CURVES.csv"):
        curves[row["group"], row["method"]].append(float(row["mse"]))
    for (group, method), values in curves.items():
        assert len(values) == CFG["steps"]
        for window, (lo, hi) in CFG["windows"].items():
            np.testing.assert_allclose(np.mean(values[lo:hi]), np.mean(aggregate[group, window, method]), atol=1e-14)
    print(f"Verified {len(peaks)} calibration maxima, {len(rows)} per-trial rows, {len(curves)} time curves")


if __name__ == "__main__":
    main()
