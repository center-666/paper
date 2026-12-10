"""Diagnose queries from attacked runs with no frozen SIBC correction in the evaluation window."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import json
import math
import os
from pathlib import Path
import sys

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np


def inspect_block(job):
    formal, group, gid, bias, start = job
    sys.path.insert(0, str(formal / "concise_revision"))
    import replay
    from method import GUARD
    name = f"chunk_{start:04d}.npz"
    with np.load(formal / "concise_revision/replays" / group / name) as batch:
        inactive = ~batch["data"][:, 50:562, 4:6].any(axis=(1, 2))
        queries = json.loads(str(batch["queries"]))
    with np.load(formal / "results/main" / group / name) as archive:
        records = json.loads(str(archive["records"]))

    rows = []
    for local in np.flatnonzero(inactive):
        record = records[local]
        index = record["index"]
        events, _ = replay.generate(replay.SEED, gid, index, bias, 50, replay.PLANT)
        receiver = replay.Receiver(replay.PLANT, replay.control)
        errors = []
        certify = receiver.certify

        def observe_error(*args):
            try:
                return certify(*args)
            except (ValueError, ArithmeticError, RuntimeError) as exc:
                errors.append(type(exc).__name__)
                raise

        receiver.certify = observe_error
        for frame in events[:512]:
            t = frame[0]
            _, action, _, _, query = receiver.step(frame)
            assert not action.any()
            if query is None:
                continue
            position = receiver.queries.index(t)
            archived = queries[local][position]
            assert query["hold"] == archived["hold"] and not query["accepted"] and not archived["accepted"]
            d, score = receiver.propose()
            cutoff = math.log(receiver.confidence) + np.logaddexp(
                -math.log(t + 2), np.logaddexp.reduce(receiver.log_mass) - math.log(len(receiver.reference)))
            if cutoff <= 0:
                reason = "zero_admissible"
            elif not query["hold"]:
                reason = "no_search"
            elif errors:
                reason = "solver_exception"
            elif score <= cutoff + GUARD:
                reason = "missing_witness"
            else:
                point = record["query_log"][position]
                assert abs(score - float(point["score"])) < 1e-8
                candidate = float(point["amplitude"]) * receiver.H[point["onset"]]
                np.testing.assert_array_equal(np.round(candidate / max(abs(candidate)), 6), d)
                projection = candidate @ d
                floor = receiver.levels[0] * abs(d).sum()
                reason = "winner_below_floor" if projection <= floor else "continuous_search_rejected"
            rows.append((group, index, t, reason))
            errors.clear()
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("formal", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    groups = (("large_positive", 1, .35), ("large_negative", 2, -.35),
              ("medium_positive", 3, .25), ("medium_negative", 4, -.25))
    jobs = [(args.formal.resolve(), group, gid, bias, start)
            for group, gid, bias in groups for start in range(0, 500, 20)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = [row for result in pool.map(inspect_block, jobs) for row in result]
    with args.output.open("w", encoding="utf8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("group", "index", "time", "reason"))
        writer.writerows(rows)
    print(Counter(r[-1] for r in rows))


if __name__ == "__main__":
    main()
