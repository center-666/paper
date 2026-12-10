"""Re-run registered inputs through the guarded online entry point."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from certified_online import CertifiedFixedDirectionSIBC
from run_independent import GROUPS, SEED, record

HERE = Path(__file__).resolve().parent


def trial(job):
    group, group_id, bias, index = job
    identifier = f"{group}_{index:03d}"
    registered = json.loads((HERE / "checkpoints" / (identifier + ".json")).read_text(encoding="utf-8"))
    frames, states = record(SEED, group_id, index, bias)
    output = {}
    for label, binary, method in (("grid", False, "SIBC-fixed"), ("bisection", True, "SIBC-bisection")):
        estimator = CertifiedFixedDirectionSIBC(use_bisection=binary)
        errors, outcomes, queries = [], {}, []
        started = perf_counter()
        for frame, state in zip(frames, states, strict=True):
            action, decision = estimator.step(frame)
            outcomes[decision["reason"]] = outcomes.get(decision["reason"], 0) + 1
            if decision.get("accepted"):
                queries.extend(decision["accepted"])
            if 50 <= frame[0] <= 561:
                difference = state - estimator.candidate.monitor + np.asarray(action, dtype=float)
                errors.append(float(difference @ difference))
        elapsed = perf_counter() - started
        mse = float(np.mean(errors))
        expected = registered["metrics"][method]["actual_window_MSE"]
        output[label] = {"window_MSE": mse, "registered_window_MSE": expected,
                         "absolute_MSE_difference": abs(mse - expected),
                         "decisions": outcomes, "certificates": len(queries),
                         "unverified_certificates": sum(not q["verified"] for q in queries),
                         "elapsed_seconds": elapsed}
    return {"id": identifier, "variants": output}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    jobs = [(name, gid, bias, index) for name, gid, bias in GROUPS for index in range(5)]
    records = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(trial, job): job for job in jobs}
        for future in as_completed(futures):
            result = future.result()
            records.append(result)
            print(result["id"], flush=True)
    records.sort(key=lambda row: row["id"])
    (HERE / "guard_verification.json").write_text(
        json.dumps(records, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
