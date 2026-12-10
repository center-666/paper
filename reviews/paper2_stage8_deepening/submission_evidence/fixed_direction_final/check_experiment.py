"""Check paired, frozen fixed-direction trajectories without changing the receiver or manuscript.

Usage: python check_experiment.py PATH/TO/sibc_frozen_formal_20261210
Dependencies: NumPy and a frozen checkout with results/main and concise_revision/replays.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np


DATA = Path(__file__).resolve().parents[1] / "sibc_review/data"
WINDOW = slice(50, 562)
QUERY_TIMES = (127, 255, 383, 511)
GROUPS = (("normal", 0, 3000), ("large_positive", .35, 500),
          ("large_negative", -.35, 500), ("medium_positive", .25, 500),
          ("medium_negative", -.25, 500))


def reconstruct(plant, bias, sent, logs, data):
    """Rebuild each correction and its true conditional gain from the frozen event stream."""
    size, steps = sent.shape
    matrix, process, initial = [np.asarray(plant[key], dtype=float) for key in ("A", "Q", "P0")]
    noise, trigger = float(plant["R"][0][0]), float(plant["Z"])
    cov = np.broadcast_to(initial, (size, 2, 2)).copy()
    packets = np.arange(sent.sum(axis=1).max())
    classes = np.zeros(size, dtype=int)
    responses = np.zeros((size, len(packets), 2))
    included = np.zeros(responses.shape[:2], dtype=bool)
    low = np.zeros_like(included, dtype=float)
    high = low.copy()
    direction = np.zeros((size, 2))
    true_bias = np.zeros_like(direction)
    loss_change = 0.
    for t in range(steps):
        fired = sent[:, t]
        gain = cov[:, :, 0] / (cov[:, 0, 0] + noise + (~fired) / trigger)[:, None]
        update = np.broadcast_to(np.eye(2), cov.shape).copy()
        update[:, :, 0] -= gain
        transition = update @ matrix
        cov = matrix @ (update @ cov) @ matrix.T + process
        cov = (cov + cov.swapaxes(1, 2)) / 2
        classes += fired
        injection = fired[:, None] & (packets[None, :] < classes[:, None])
        responses = responses @ transition.swapaxes(1, 2) + injection[:, :, None] * gain[:, None, :]
        true_bias = (transition @ true_bias[:, :, None])[:, :, 0]
        if t >= 50:
            true_bias += bias * fired[:, None] * gain

        hold = np.zeros(size, dtype=bool)
        partial = np.zeros_like(hold)
        if t in QUERY_TIMES:
            for i, history in enumerate(logs):
                query = history[QUERY_TIMES.index(t)]
                assert query["t"] == t
                hold[i] = query["hold"]
                partial[i] = hold[i] and bool(query["accepted"])
                if query["direction"] is not None:
                    direction[i] = query["direction"]
                included[i] = False
                for key, interval in (query["intervals"] or {}).items():
                    low[i, int(key)], high[i, int(key)] = interval
                    included[i, int(key)] = True

        projection = np.einsum("nki,ni->nk", responses, direction)
        endpoints = np.minimum(low * projection, high * projection)
        bound = np.min(np.where(included, endpoints, np.inf), axis=1)
        valid = np.isfinite(bound) & (bound > 0)
        action = np.zeros_like(direction)
        vectors = direction[valid]
        scale = np.minimum(bound[valid] / np.square(vectors).sum(axis=1), 1 / abs(vectors).sum(axis=1))
        action[valid] = scale[:, None] * vectors
        if partial.any():
            # Only replace the current output on partial acceptance. The receiver has no output feedback.
            nominal_error = data[partial, t, :2]
            loss_change += np.sum(np.square(nominal_error - action[partial]) - np.square(nominal_error))
        action[hold] = 0.
        np.testing.assert_allclose(action, data[:, t, 4:6], atol=1e-13, rtol=0)
        gain_actual = np.sum((2 * true_bias - action) * action, axis=1)
        np.testing.assert_allclose(gain_actual, data[:, t, 6], atol=1e-13, rtol=0)
    return loss_change


def check_group(formal, plant, group, bias, count, version, table):
    totals = np.zeros(4)  # NOM, SIBC, PC, AF
    gap = np.zeros((2, 2))  # PC/AF by inactive/active
    difference = 0.
    for start in range(0, count, 20):
        name = f"chunk_{start:04d}.npz"
        raw = formal / "results/main" / group / name
        with np.load(raw) as baseline, np.load(formal / "concise_revision/replays" / group / name) as fixed:
            assert str(fixed["input_sha256"]) == hashlib.sha256(raw.read_bytes()).hexdigest()
            assert str(fixed["version"]) == version
            records = json.loads(str(baseline["records"]))
            assert [r["index"] for r in records] == list(range(start, start + 20))
            assert all(r["bias"] == bias and r["onset"] == 50 for r in records)
            data, sent = fixed["data"], fixed["sent"]
            logs = json.loads(str(fixed["queries"]))
            curves = baseline["curves"]
        np.testing.assert_allclose(data[:, :, :2] - data[:, :, 2:4], data[:, :, 4:6], atol=1e-14, rtol=0)
        nominal = np.square(data[:, :, :2]).sum(axis=2)
        np.testing.assert_allclose(nominal, curves[:, :, 0], rtol=6e-8, atol=1e-13)
        fixed_loss = np.square(data[:, WINDOW, 2:4]).sum(axis=2)
        active = data[:, WINDOW, 4:6].any(axis=2)
        totals[:2] += [nominal[:, WINDOW].sum(), fixed_loss.sum()]
        for j, col in enumerate((2, 3)):
            other = curves[:, WINDOW, col].astype(float)
            totals[2 + j] += other.sum()
            delta = fixed_loss - other
            gap[j] += [delta[~active].sum(), delta[active].sum()]
        difference += reconstruct(plant, bias, sent, logs, data)

    for i, method in enumerate(("NOM", "SIBC", "PC-window", "Augmented")):
        np.testing.assert_allclose(totals[i] / (count * 512), float(table[group, method]["mse"]),
                                   rtol=0, atol=1e-9)
    reduction = 100 * (1 - totals[1:] / totals[0])
    release = 100 * (1 - (totals[1] + difference) / totals[0])
    print(group, "SIBC/PC/AF (%)", reduction.round(4).tolist(), "partial acceptance (%)", round(release, 4))
    if bias:
        print("  gap occurring at zero SIBC action, PC/AF (%)", (100 * gap[:, 0] / gap.sum(axis=1)).round(2).tolist())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("formal", type=Path)
    formal = parser.parse_args().formal.resolve()
    plant = json.loads((formal.parent / "config/plants.json").read_text())["plants"]["industrial_two_tank"]
    calibration = []
    for chunk in sorted((formal / "results/calibration").glob("scores_*.json")):
        record = json.loads(chunk.read_text())
        assert record["start"] == len(calibration)
        calibration.extend(record["scores"])
    settings = json.loads((formal / "results/calibration_summary.json").read_text())
    assert len(calibration) == settings["count"] == 10000
    threshold = sorted(calibration)[settings["one_based_rank"] - 1]
    assert threshold == settings["threshold"]
    print("PC calibration threshold", threshold)
    revision = formal / "concise_revision"
    version = hashlib.sha256((revision / "double_sibc.py").read_bytes() + (revision / "replay.py").read_bytes()).hexdigest()
    with (DATA / "summary.csv").open(encoding="utf8") as handle:
        table = {(r["group"], r["method"]): r for r in csv.DictReader(handle)}
    for group, bias, count in GROUPS:
        check_group(formal, plant, group, bias, count, version, table)


if __name__ == "__main__":
    main()
