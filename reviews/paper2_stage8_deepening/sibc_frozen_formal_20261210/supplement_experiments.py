"""Frozen-factor sensitivity, supplemental dynamics, and event-likelihood ablation."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
from formal_experiment import evaluate, plant_config
from conditional_ablation import conditional_trial
from register_formal import verify

HERE = Path(__file__).resolve().parent
GROUPS = (("normal", 0, 0.), ("large_positive", 1, .35), ("large_negative", 2, -.35))


def settings():
    cases = [("baseline", {}, {})]
    cases += [(f"epsilon_{eps}", {}, {"epsilon": eps}) for eps in (.005, .01, .05)]
    cases += [(f"trigger_{z}", {"Z": str(z)}, {}) for z in (.5, 1, 4)]
    cases += [(f"period_{p}", {}, {"queries": tuple(range(p-1, 608, p))}) for p in (64, 192)]
    cases += [(f"prior_{cap}", {}, {"cap": cap}) for cap in (.50, .70)]
    cases += [(f"onset_{onset}", {}, {"onset": onset}) for onset in (25, 100)]
    return cases


def trial(job):
    phase, case, plant_changes, options, group, gid, bias, index, seed = job
    root = HERE / "results" / phase / case / group
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"trial_{index:04d}.npz"
    identity = hashlib.sha256((HERE/"supplement_registration.json").read_bytes()).hexdigest()
    if path.exists():
        with np.load(path, allow_pickle=False) as data:
            if str(data["registration_sha256"]) != identity:
                raise ValueError(f"Foreign supplemental row {path}")
        return phase, case, group, index
    plant = plant_config()
    plant.update(plant_changes)
    threshold = json.loads((HERE / "results/calibration_summary.json").read_text())["threshold"]
    if phase == "event_ablation":
        row, curves, _ = conditional_trial(evaluate, seed, gid, index, bias, threshold, plant=plant, **options)
    else:
        row, curves, _ = evaluate(seed, gid, index, bias, threshold, plant=plant, **options)
    row.update({"group": group, "case": case, "phase": phase})
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, records=json.dumps([row], allow_nan=False), curves=curves.astype(np.float32),
                        registration_sha256=identity)
    os.replace(tmp, path)
    return phase, case, group, index


def jobs(phase):
    registration = json.loads((HERE / "supplement_registration.json").read_text())
    if phase in ("sensitivity_development", "sensitivity_confirmation"):
        count = 40 if phase.endswith("development") else 120
        seed = 202612103203 if phase.endswith("development") else 202612103204
        return [(phase, case, changes, options, group, gid, bias, i, seed)
                for case, changes, options in settings() for group, gid, bias in GROUPS for i in range(count)]
    if phase == "weakly_unstable":
        changes = {"A": [["1.02", "0.10"], ["0", "0.97"]]}
        return [(phase, "weakly_unstable", changes, {}, group, gid, bias, i, 202612103205)
                for group, gid, bias in GROUPS for i in range(100)]
    if phase == "event_ablation":
        return [(phase, "send_conditional", {}, {}, group, gid, bias, i, 202612103204)
                for group, gid, bias in GROUPS for i in range(registration["event_ablation_count_per_group"])]
    raise ValueError(phase)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("sensitivity_development", "sensitivity_confirmation", "weakly_unstable", "event_ablation"))
    parser.add_argument("--workers", type=int, default=14)
    args = parser.parse_args()
    verify()
    reg = json.loads((HERE / "supplement_registration.json").read_text())
    for name, expected in reg["source_sha256"].items():
        content = (HERE / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError(f"Frozen supplemental source changed: {name}")
    todo = jobs(args.phase)
    with ProcessPoolExecutor(args.workers) as pool:
        results = [pool.submit(trial, job) for job in todo]
        for n, future in enumerate(as_completed(results), 1):
            row = future.result()
            if n % 50 == 0:
                print(f"{args.phase} {n}/{len(todo)} {row}", flush=True)


if __name__ == "__main__":
    main()
