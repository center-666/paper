"""Verify published fixed-direction actions using independent outward-rounded balls."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from fractions import Fraction
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "code"))
from flint import arb, ctx
from binary_query import TwoTank, ball
from run_independent import GROUPS, SEED, FixedDirectionSIBC, record


def verify(job):
    group, group_id, bias, index = job
    ctx.prec = 128
    frames, _ = record(SEED, group_id, index, bias)
    return {"id": f"{group}_{index:03d}", "precision_bits": ctx.prec,
            "grid": verify_variant(frames, False), "bisection": verify_variant(frames, True)}


def verify_variant(frames, use_bisection):
    actual = FixedDirectionSIBC(use_bisection)
    exact = TwoTank()
    accepted = 0
    unverified_certificates = []
    unverified_actions = []
    checked_actions = 0
    for frame in frames:
        exact.observe(frame)
        action, _, query, _, _ = actual.step(frame)
        if query and query["direction"]:
            direction = tuple(Fraction(value) for value in query["direction"])
            for result in query["levels"]:
                if not result["certified"]:
                    continue
                target = Fraction(result["target"])
                passed = exact.certify(direction, target, query["onset"], Fraction(query["amplitude"]))
                accepted += 1
                if passed:
                    exact.accept(direction, target)
                else:
                    unverified_certificates.append({"time": frame[0], "target": str(target)})
        if not any(action):
            continue
        checked_actions += 1
        if not exact.intervals or unverified_certificates:
            unverified_actions.append({"time": frame[0], "reason": "certificate_not_verified"})
            continue
        rational_action = tuple(Fraction(value) for value in action)
        supports = []
        for onset, (lo, hi) in exact.intervals.items():
            response = exact.onsets[onset].response
            projection = sum(ball(component) * value for component, value in zip(rational_action, response))
            supports.extend(((ball(lo) * projection).lower(), (ball(hi) * projection).lower()))
        monitor_difference = sum(ball(component) * error for component, error in
                                 zip(rational_action, exact.monitor_error))
        guaranteed = 2 * (min(supports) + monitor_difference.lower()) - ball(sum(v * v for v in rational_action))
        if not guaranteed > 0:
            unverified_actions.append({"time": frame[0], "reason": "positive_bound_unresolved",
                                       "bound": str(guaranteed)})
    return {"accepted_certificates": accepted, "unverified_certificates": unverified_certificates,
            "checked_nonzero_actions": checked_actions, "unverified_actions": unverified_actions}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--only")
    args = parser.parse_args()
    jobs = [(name, gid, bias, index) for name, gid, bias in GROUPS for index in range(5)]
    if args.only:
        jobs = [job for job in jobs if f"{job[0]}_{job[3]:03d}" == args.only]
        if len(jobs) != 1:
            parser.error("Unknown registered ID")
    output_dir = HERE / "checkpoints" / "binary64"
    output_dir.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pending = {pool.submit(verify, job): job for job in jobs}
        for future in as_completed(pending):
            result = future.result()
            (output_dir / (result["id"] + ".json")).write_text(
                json.dumps(result, indent=2) + "\n", encoding="utf-8")
            print(result["id"], flush=True)
    if not args.only:
        records = [json.loads((output_dir / f"{name}_{index:03d}.json").read_text(encoding="utf-8"))
                   for name, _, _, index in jobs]
        (HERE / "binary64_verification.json").write_text(
            json.dumps(records, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
