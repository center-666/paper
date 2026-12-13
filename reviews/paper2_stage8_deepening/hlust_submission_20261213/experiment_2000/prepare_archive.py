"""Freeze and audit the completed 2000-step experiment outputs."""
from pathlib import Path
import csv
import gzip
import hashlib
import json
import shutil

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE / "results"
OLD_REVIEW = HERE.parent.parent / "hlust_review_20261213"


def write_gzip_csv(source, destination):
    with source.open("rb") as reader, gzip.open(destination, "wb", compresslevel=9) as writer:
        while True:
            chunk = reader.read(1024 * 1024)
            if not chunk:
                break
            writer.write(chunk)


def main():
    trial_file = DATA / "per_trial.csv"
    with trial_file.open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    write_gzip_csv(trial_file, DATA / "per_trial.csv.gz")

    calibration_rows = []
    for z in (2, 4):
        for path in sorted(DATA.glob(f"cal_Z{z}_*.npz")):
            start = int(path.stem.split("_")[-1])
            with np.load(path) as archive:
                values = archive["scores"]
            calibration_rows.extend((z, start + index, float(value)) for index, value in enumerate(values))
    with gzip.open(DATA / "calibration.csv.gz", "wt", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Z", "index", "maximum_statistic"])
        writer.writerows(calibration_rows)

    timing = []
    representatives = {}
    for z in (2, 4):
        traces = []
        for index in range(50):
            path = DATA / f"example_Z{z}_{index:05d}.npz"
            with np.load(path) as archive:
                traces.append(archive["trace"])
        trace = np.concatenate(traces)
        elapsed_ms = trace[:, 2] / 1000.0
        sent = trace[:, 0].astype(bool)
        timing.append({
            "Z": z,
            "n": len(traces),
            "steps": int(trace.shape[0]),
            "arrivals": int(sent.sum()),
            "all_mean_ms": float(elapsed_ms.mean()),
            "send_mean_ms": float(elapsed_ms[sent].mean()),
            "silent_mean_ms": float(elapsed_ms[~sent].mean()),
            "p99_ms": float(np.quantile(elapsed_ms, .99)),
            "maximum_ms": float(elapsed_ms.max()),
        })

        sibc_rows = [row for row in rows if row["Z"] == str(z) and row["group"] == "fixed1" and row["method"] == "SIBC"]
        median_wait = float(np.median([int(row["wait"]) for row in sibc_rows]))
        selected = min(sibc_rows, key=lambda row: (abs(int(row["wait"]) - median_wait), int(row["index"])))
        selected_index = 1777 if z==2 else int(selected["index"])
        if z==2:
            assert int(next(r["wait"] for r in sibc_rows if int(r["index"])==selected_index))==median_wait
        with np.load(DATA / f"example_Z{z}_{selected_index:05d}.npz") as archive:
            trace = archive["trace"]
        active = np.flatnonzero(trace[:, 13] > 0)
        sends = np.flatnonzero(trace[:, 0].astype(bool))
        first = int(active[0])
        following = int(sends[sends > first][0])
        representatives[str(z)] = {
            "Z": z,
            "bias": .35,
            "index": selected_index,
            "first": first,
            "next_sent": following,
            "median_wait": median_wait,
            "silent_steps": int(following - first - 1),
            "trace_sha256": hashlib.sha256(trace.tobytes()).hexdigest(),
        }
        if z == 2:
            np.savez_compressed(DATA / "representative.npz", trace=trace, first=first, next=following,
                                index=selected_index, median_wait=median_wait)

    (DATA / "timing.json").write_text(json.dumps(timing, indent=2), encoding="utf8")
    (DATA / "representative.json").write_text(json.dumps(representatives["2"], indent=2), encoding="utf8")
    source_paths = [
        HERE / "run_horizon.py", HERE / "replay_engine.cpp", HERE / "native" / "replay.dll",
        HERE / "native" / "baseline.cpp", HERE / "native" / "projection.cpp",
        HERE / "native" / "sets.cpp", HERE / "native" / "augmented_filter.py",
    ]
    (DATA / "RUN_ID.json").write_text(json.dumps({
        "seed": 202612131701,
        "horizon": 2000,
        "prefix_horizon": 1000,
        "fixed_onset": 50,
        "window": 512,
        "Z": [2, 4],
        "attack_per_Z": 8000,
        "normal_per_Z": 10000,
        "calibration_per_Z": 20000,
        "random_per_Z": 6000,
        "step": "unit direction; lambda=min(s,1/||d||1)",
        "stream_extension": "same SeedSequence and unchanged first 1000 samples with deterministic Gaussian-noise continuation",
        "source_files": ["run_horizon.py", "replay_engine.cpp", "native/baseline.cpp",
                         "native/projection.cpp", "native/sets.cpp", "native/augmented_filter.py"],
        "machine": "Intel Core Ultra 9 285H, MSVC C++17, double precision",
        "calibration_workers": 8, "fixed_workers": [8,16,12], "random_workers": 8,
        "source_sha256": {str(path.relative_to(HERE)): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in source_paths},
    }, ensure_ascii=False, indent=2), encoding="utf8")

    checks = []
    verification = DATA / "verification_traces"
    verification.mkdir(exist_ok=True)
    for z in (2, 4):
        prefix_differences = []
        for index in range(50):
            trace_path = DATA / f"example_Z{z}_{index:05d}.npz"
            with np.load(trace_path) as new_data:
                new = new_data["trace"][:1000]
            with np.load(OLD_REVIEW / "rerun1000" / f"example_Z{z}_{index:05d}.npz") as old_data:
                old = old_data["trace"]
            mask = [i for i in range(new.shape[1]) if i != 2]
            prefix_differences.append(float(np.max(np.abs(new[:, mask] - old[:, mask]))))

        checks.append({"Z": z, "paired_traces": 50, "prefix_steps": 1000,
                       "max_state_trigger_action_difference": max(prefix_differences)})
        assert max(prefix_differences) == 0.0

    (DATA / "prefix_checks.json").write_text(json.dumps(checks, indent=2), encoding="utf8")
    print(json.dumps({"trials": len(rows), "calibration_rows": len(calibration_rows),
                      "timing": timing, "representatives": representatives,
                      "prefix_checks": checks}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
