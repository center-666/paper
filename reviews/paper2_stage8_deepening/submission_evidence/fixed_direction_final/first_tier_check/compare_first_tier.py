"""Paired diagnostic: add a single lower tier before the first accepted direction only."""
import argparse
import csv
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np

CASES = (("normal", 0, 0., 3000), ("large_positive", 1, .35, 500),
         ("large_negative", 2, -.35, 500), ("medium_positive", 3, .25, 500),
         ("medium_negative", 4, -.25, 500))
WINDOW = slice(50, 562)


VALIDATION_SEED = 2026121007011537


def run_receiver(replay, frames, states, bias, add_first_tier):
    receiver = replay.Receiver(replay.PLANT, replay.control)
    old_levels = receiver.levels
    delta = np.zeros(2)
    values = []
    for t, event, center, payload in frames:
        if add_first_tier:
            receiver.levels = (.0125, *old_levels) if receiver.direction is None else old_levels
        nominal, action, gain, transition, _ = receiver.step((t, event, center, payload))
        compensated = nominal - action
        correction = nominal - compensated
        delta = transition @ delta
        if event and t >= 50:
            delta += gain * bias
        improvement = (2 * delta - correction) @ correction
        values.append((* (nominal - states[t]), * (compensated - states[t]), *correction, improvement))
    return np.asarray(values)


def replay_case(job):
    formal, group, gid, bias, index, validation = job
    sys.path.insert(0, str(formal / "concise_revision"))
    import replay
    seed = VALIDATION_SEED if validation else replay.SEED
    frames, states = replay.generate(seed, gid, index, bias, 50, replay.PLANT)
    if validation:
        fixed = run_receiver(replay, frames, states, bias, False)
    else:
        file = formal / "concise_revision/replays" / group / f"chunk_{index // 20 * 20:04d}.npz"
        with np.load(file) as batch:
            fixed = batch["data"][index % 20]
            np.testing.assert_array_equal([f[1] for f in frames], batch["sent"][index % 20])
    trial = run_receiver(replay, frames, states, bias, True)
    np.testing.assert_allclose(trial[:, :2], fixed[:, :2], rtol=0, atol=1e-13)
    record = dict(group=group, index=index, seed=seed, nominal=np.square(fixed[WINDOW, :2]).sum(axis=1).mean())
    for name, trajectory in (("fixed", fixed), ("trial", trial)):
        window = trajectory[WINDOW]
        active = window[:, 4:6].any(axis=1)
        record[name] = np.square(window[:, 2:4]).sum(axis=1).mean()
        record["enabled_" + name] = int(active.any())
        record["wait_" + name] = int(np.flatnonzero(active)[0]) if active.any() else ""
        record["worse_" + name] = int(window[:, 6].min() < -1e-10)
        record["cumulative_worse_" + name] = int(window[:, 6].sum() < -1e-10)
        record["full_enabled_" + name] = int(trajectory[:, 4:6].any())
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("formal", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--pilot", action="store_true", help="Use 40 evenly spaced samples per group")
    parser.add_argument("--validation", action="store_true", help="Replay both methods on an independent seed")
    args = parser.parse_args()
    jobs = [(args.formal.resolve(), group, gid, bias, i, args.validation)
            for group, gid, bias, n in CASES
            for i in ([j * n // 40 for j in range(40)] if args.pilot else range(n))]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(replay_case, jobs, chunksize=2))
    with args.output.open("w", encoding="utf8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for group, *_ in CASES:
        part = [r for r in rows if r["group"] == group]
        nom = sum(r["nominal"] for r in part)
        for version in ("fixed", "trial"):
            enabled = sum(r["enabled_" + version] for r in part)
            negative = sum(r["worse_" + version] for r in part)
            reduction = 100 * (1 - sum(r[version] for r in part) / nom)
            print(group, version, len(part), enabled, negative, round(reduction, 3))
    print("Normal nonzero over 608 samples:", sum(r["full_enabled_trial"] for r in rows if r["group"] == "normal"))


if __name__ == "__main__":
    main()
