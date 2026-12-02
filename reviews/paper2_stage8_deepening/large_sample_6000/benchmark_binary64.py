# /// script
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Compare the binary64 two-tank implementation with archived results and time FI."""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import fmean
from time import perf_counter
import csv
import json
import os
import sys

for variable in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[variable] = "1"

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "submission_evidence" / "fast"),
    str(HERE.parent / "code"),
]
from method import Fast, np
import experiment as tank

REGISTRATION = json.loads((HERE / "registration.json").read_text(encoding="utf8"))
RESULTS = HERE / "results"


def replay(group, index):
    spec = REGISTRATION["two_tank"][group]
    return tank.record(
        REGISTRATION["root_seeds"]["two_tank"], spec["rng_group"], index, spec["amplitude"],
    )


def compare(row):
    public, states = replay(row["group"], int(row["index"]))
    online = Fast()
    useful, nonzero, gains = [0, 0], [0, 0], [0.0, 0.0]
    for time, frame in enumerate(public):
        outputs, _, _, _ = online.step(frame)
        if time in tank.WINDOW:
            error = states[time] - online.monitor
            for index, (action, bound) in enumerate(outputs):
                useful[index] += int(bound >= float(tank.USEFUL))
                nonzero[index] += int(np.any(action))
                corrected = error + action
                gains[index] += error @ error - corrected @ corrected
    for index, method in enumerate(("HS", "FI")):
        if (useful[index] != int(row[f"{method}_useful_steps"])
                or nonzero[index] != int(row[f"{method}_nonzero_steps"])
                or abs(gains[index] - float(row[f"{method}_actual_gain"])) > 1e-9):
            raise ValueError(f"Binary64 replay differs in {row['id']} for {method}.")


def main():
    with (RESULTS / "two_tank_runs.csv").open(encoding="utf8", newline="") as stream:
        archive = list(csv.DictReader(stream))
    if len(archive) != 3000 or len({row["id"] for row in archive}) != 3000:
        raise ValueError("Expected 3000 unique two-tank trajectories.")
    with ProcessPoolExecutor(max_workers=6) as pool:
        list(pool.map(compare, archive, chunksize=4))

    design = json.loads((HERE / "timing_registration.json").read_text(encoding="utf8"))
    rows = []
    for group, spec in design["two_tank"].items():
        for index in range(*spec["index_range"]):
            public, _ = replay(group, index)
            online = Fast()
            elapsed, updates = [], []
            for frame in public:
                start = perf_counter()
                _, query, _, _ = online.step(frame)
                elapsed.append(perf_counter() - start)
                if query is not None:
                    updates.append(query[2])
            if len(elapsed) != 608 or len(updates) != 4:
                raise ValueError(f"Unexpected replay length for {group} {index}.")
            rows.append(dict(group=group, index=index, online_seconds=sum(elapsed), update_seconds=updates))

    report = dict(
        compared_two_tank_trajectories=len(archive),
        compared_metrics=["HS and FI effective-step count", "HS and FI nonzero-step count",
                          "HS and FI realized cumulative gain (absolute tolerance 1e-9)"],
        differing_trajectories=0,
        measured_trajectories=len(rows),
        mean_608_step_online_seconds=fmean(row["online_seconds"] for row in rows),
        mean_single_step_ms=1000 * fmean(row["online_seconds"] / 608 for row in rows),
        mean_update_ms=1000 * fmean(value for row in rows for value in row["update_seconds"]),
        rows=rows,
    )
    output = RESULTS / "fi_binary64_two_tank_timing.json"
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    temporary.replace(output)
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}))


if __name__ == "__main__":
    main()
