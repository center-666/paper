"""Reproducible, checkpointed long-horizon calibration and paired experiment."""
import os
for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
import time
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments/p2_final_closure_v2_20261212"))
import closure_runtime as runtime

CFG = json.loads((HERE / "CONFIG.json").read_text(encoding="utf-8"))
EXP = None


def init():
    global EXP
    EXP = runtime.setup()


def save_csv(path, rows):
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temporary, path)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def generate(seed, group, index):
    return EXP.frozen.replay.generate(seed, group, index, CFG["bias_cm"][group],
                                      CFG["onset"], EXP.frozen.plant, steps=CFG["steps"])


def calibration_block(start):
    path = HERE / "calibration_chunks" / f"{start:05d}.csv"
    if path.exists():
        return start
    rows = []
    for index in range(start, min(start + CFG["chunk_size"], CFG["calibration_trials"])):
        frames, _ = generate(CFG["calibration_seed"], 0, index)
        model = EXP.Online({"pc": ("PC-MC", .001)}, {"0.001": 1e100})
        peak = 0.
        for frame in frames:
            model.step(frame)
            if frame[1]:
                peak = max(peak, float(model.stats[3]))
        rows.append({"index": index, "maximum_log_glr": peak})
    save_csv(path, rows)
    return start


def make_thresholds():
    rows = []
    for start in range(0, CFG["calibration_trials"], CFG["chunk_size"]):
        rows.extend(read_csv(HERE / "calibration_chunks" / f"{start:05d}.csv"))
    assert [int(row["index"]) for row in rows] == list(range(CFG["calibration_trials"]))
    peaks = np.sort([float(row["maximum_log_glr"]) for row in rows])
    cuts = {risk: float(peaks[rank - 1]) for risk, rank in CFG["calibration_rank"].items()}
    save_csv(HERE / "CALIBRATION.csv", rows)
    (HERE / "THRESHOLDS.json").write_text(json.dumps(cuts, indent=2) + "\n", encoding="utf-8")
    return cuts


def trial_block(job):
    group, start = job
    path = HERE / "trial_chunks" / f"{group}_{start:05d}.csv"
    curve_path = path.with_suffix(".npz")
    if path.exists() and curve_path.exists():
        return job
    cuts = json.loads((HERE / "THRESHOLDS.json").read_text(encoding="utf-8"))
    thresholds = {f"long{r}": value for r, value in cuts.items()}
    thresholds.update({f"old{r}": value for r, value in CFG["old_pc_thresholds"].items()})
    methods = {"NOM": ("NOM", 0), "AF": ("AF", 1e-4)}
    for risk in CFG["risk"]:
        methods[f"PC-long-{risk}"] = ("PC-MC", f"long{risk}")
        methods[f"PC-old-{risk}"] = ("PC-MC", f"old{risk}")
        methods[f"SIBC-{risk}"] = ("SIBC", risk)
    names = list(methods)
    rows = []
    curve_sum = np.zeros((CFG["steps"], len(names)))
    num = min(CFG["chunk_size"], CFG["trials_per_group"][group] - start)
    for index in range(start, start + num):
        frames, truth = generate(CFG["trial_seed"], group, index)
        model = EXP.Online(methods, thresholds)
        actual = np.zeros((len(frames), len(names), 2))
        nominal = np.zeros_like(truth)
        bias = np.zeros_like(truth)
        true_prior = np.zeros(2)
        true_delta = np.zeros(2)
        reference_first = {risk: None for risk in CFG["risk"]}
        true_candidate = None
        excluded = {risk: False for risk in CFG["risk"]}
        for t, frame in enumerate(frames):
            nominal[t], gain, transition, actual[t] = model.step(frame)
            sent, center, payload = frame[1:]
            if group and sent and t >= CFG["onset"] and true_candidate is None:
                true_candidate = len(model.r.H) - 1
            for risk in CFG["risk"]:
                box = model.boxes[f"SIBC-{risk}"].box
                if box is not None:
                    if true_candidate is None:
                        excluded[risk] = True
                    else:
                        ids, lower, upper = box
                        match = np.flatnonzero(ids == true_candidate)
                        if not len(match) or not (lower[match[0]] - 1e-12 <= CFG["bias_cm"][group] <= upper[match[0]] + 1e-12):
                            excluded[risk] = True
            true_delta = transition @ true_delta + (CFG["bias_cm"][group] * gain if sent and t >= CFG["onset"] else 0.)
            bias[t] = true_delta
            if index == 0:
                corrected = payload - (CFG["bias_cm"][group] if t >= CFG["onset"] else 0.) if sent else center
                posterior = true_prior + gain * (corrected - true_prior[0])
                true_prior = model.r.A @ posterior + model.r.B @ EXP.frozen.replay.control(t)
                np.testing.assert_allclose(nominal[t] - posterior, true_delta, atol=2e-12, rtol=2e-12)
            for risk in reference_first:
                if reference_first[risk] is None and model.crossed[risk]:
                    reference_first[risk] = t
        if np.max(np.abs(actual).sum(axis=2)) > 1 + 1e-12 or not np.isfinite(actual).all():
            raise ArithmeticError("Invalid published action")
        if model.af["AF"].numerical_failures:
            raise ArithmeticError("AF numerical failure")
        error = np.square(nominal[:, None, :] - actual - truth[:, None, :]).sum(axis=2)
        improvement = ((2 * bias[:, None, :] - actual) * actual).sum(axis=2)
        curve_sum += error
        sent_count = sum(frame[1] for frame in frames)
        sent_mask = np.asarray([frame[1] for frame in frames], dtype=bool)
        for j, name in enumerate(names):
            active = np.any(actual[:, j] != 0, axis=1)
            firsts = np.flatnonzero(active[CFG["onset"]:])
            first = int(firsts[0] + CFG["onset"]) if firsts.size else None
            for window, (lo, hi) in CFG["windows"].items():
                change = improvement[lo:hi, j]
                row = {"group": CFG["groups"][group], "group_id": group, "index": index,
                       "method": name, "window": window, "mse": float(error[lo:hi, j].mean()),
                       "min_delta": float(change.min()), "cum_delta": float(change.sum()),
                       "single_degraded": int(change.min() < -CFG["risk_tolerance"]),
                       "cumulative_degraded": int(change.sum() < -CFG["risk_tolerance"]),
                       "active_steps": int(active[lo:hi].sum()), "first_after_onset": first if first is not None else "",
                       "packets_after_onset_through_first": int(sent_mask[CFG["onset"]:(first + 1 if first is not None else CFG["steps"])].sum()),
                       "active_any_full": int(active.any()), "sent": int(sent_count)}
                for risk in CFG["risk"]:
                    row[f"reference_first_{risk}"] = reference_first[risk] if reference_first[risk] is not None else ""
                    row[f"true_excluded_{risk}"] = int(excluded[risk])
                    sfirst = np.flatnonzero(np.any(actual[CFG["onset"]:, names.index(f"SIBC-{risk}")] != 0, axis=1))
                    boundary = int(sfirst[0] + CFG["onset"]) if sfirst.size else CFG["steps"]
                    row[f"pre_sibc_{risk}_sum"] = float(error[CFG["onset"]:boundary, j].sum())
                    row[f"post_sibc_{risk}_sum"] = float(error[boundary:, j].sum())
                    row[f"pre_sibc_{risk}_steps"] = boundary - CFG["onset"]
                rows.append(row)
    temp = curve_path.with_suffix(".tmp.npz")
    np.savez_compressed(temp, sum=curve_sum, names=np.array(names), count=num)
    os.replace(temp, curve_path)
    save_csv(path, rows)
    return job


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("calibrate", "trials"))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    (HERE / "calibration_chunks").mkdir(exist_ok=True)
    (HERE / "trial_chunks").mkdir(exist_ok=True)
    if args.stage == "calibrate":
        jobs = list(range(0, CFG["calibration_trials"], CFG["chunk_size"]))
        worker = calibration_block
    else:
        jobs = [(g, start) for g, count in enumerate(CFG["trials_per_group"])
                for start in range(0, count, CFG["chunk_size"])]
        worker = trial_block
    begin = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers, initializer=init) as pool:
        for done, job in enumerate(pool.map(worker, jobs), 1):
            if done % 10 == 0 or done == len(jobs):
                print(f"{args.stage} {done}/{len(jobs)} chunks, {time.perf_counter()-begin:.1f}s", flush=True)
    if args.stage == "calibrate":
        print("long-horizon thresholds", make_thresholds(), flush=True)


if __name__ == "__main__":
    main()
