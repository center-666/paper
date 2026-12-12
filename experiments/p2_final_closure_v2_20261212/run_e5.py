"""Frozen per-packet SIBC comparisons at random onsets and wider prior bounds."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import os
from pathlib import Path
from time import perf_counter

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np
import closure_runtime as runtime

HERE = Path(__file__).resolve().parent
FAIR_DIR = HERE.parent / "p2_fair_comparison_20261211"
PROTOCOL_PATH = HERE / "E5_PROTOCOL.json"
PROTOCOL = json.loads(PROTOCOL_PATH.read_text(encoding="utf8"))
LOCK_PATH = FAIR_DIR / "LOCK.json"
LOCK = json.loads(LOCK_PATH.read_text(encoding="utf8"))
CONFIG = json.loads((FAIR_DIR / "CONFIGS.json").read_text(encoding="utf8"))
RANDOM = PROTOCOL["random_onset"]
WIDE = PROTOCOL["paired_wide_prior"]
TOL = PROTOCOL["degradation_tolerance_cm2"]
GROUPS = CONFIG["groups"]
METHODS = {
    "NOM": ("NOM", 0),
    **{f"PC-MC-{e}": ("PC-MC", e) for e in CONFIG["risk"]},
    "AF-original": ("AF", LOCK["tuned"]),
    **{f"SIBC-{e}": ("SIBC", e) for e in CONFIG["risk"]},
}


def file_hash(path):
    data = path.read_bytes()
    if path.suffix in {".py", ".csv", ".json", ".cpp", ".md"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def setup():
    global fair
    fair = runtime.setup()
    if fair.CONFIG != CONFIG:
        raise RuntimeError("The pinned formal experiment config does not match the registered source")


def receiver(cap=None):
    if cap is None:
        return fair.Online(METHODS, LOCK["cuts"])
    epsilon = WIDE["epsilon"]
    name = f"SIBC-{epsilon}"
    method = fair.Online({name: METHODS[name]}, LOCK["cuts"])
    if cap == WIDE["baseline_prior"][1]:
        return method

    class WideInterval(fair.frozen.Interval):
        def update(self, H, d, level):
            if not level or self.box is not None:
                return super().update(H, d, level)
            n = len(H)
            self.box = (np.arange(n), np.full(n, -cap), np.full(n, cap))
            if super().update(H, d, level):
                return True
            self.box = None
            return False

    method.r.bias_cap = cap
    method.r.prior_interval = (-cap, cap)
    method.boxes[name] = WideInterval()
    return method


def replay(model, frames, states, bias, onset, window):
    sent = np.asarray([sent for _, sent, _, _ in frames], dtype=bool)
    actions = np.empty((len(frames), len(model.methods), 2))
    nominal = np.empty_like(states)
    gains = np.empty_like(nominal)
    transitions = np.empty((len(frames), 2, 2))
    wide_initialization = False
    for t, frame in enumerate(frames):
        nominal[t], gains[t], transitions[t], actions[t] = model.step(frame)
        if sent[t]:
            if abs(frame[2] - (0.0 if t == 0 else (model.r.A @ nominal[t-1]
                   + model.r.B @ fair.frozen.replay.control(t-1))[0])) > 3e-14:
                raise ArithmeticError("Public center changed from the frozen zero-offset nominal predictor")
        if any(box.box is not None and np.abs(np.r_[box.box[1], box.box[2]]).max() > WIDE["baseline_prior"][1]
               for box in model.boxes.values()):
            wide_initialization = True

    if not np.isfinite(actions).all() or np.abs(actions).sum(axis=2).max() > (
            1 + PROTOCOL["publication_l1_tolerance_cm"]):
        raise ArithmeticError("Invalid actual published displacement")
    posterior_prior = np.zeros(2)
    discrepancy = np.zeros(2)
    delta = np.empty_like(nominal)
    for t, _, center, payload in frames:
        injected = bias if sent[t] and t >= onset else 0.0
        obs = payload - injected if sent[t] else center
        posterior = posterior_prior + gains[t] * (obs-posterior_prior[0])
        posterior_prior = model.r.A @ posterior + model.r.B @ fair.frozen.replay.control(t)
        discrepancy = transitions[t] @ discrepancy + injected * gains[t]
        np.testing.assert_allclose(nominal[t]-posterior, discrepancy, rtol=1e-13, atol=3e-14)
        delta[t] = discrepancy

    condition = ((2 * delta[:, None, :] - actions) * actions).sum(axis=2)
    squared_error = np.square(nominal[:, None, :] - actions - states[:, None, :]).sum(axis=2)
    nominal_se = np.square(nominal - states).sum(axis=1)
    active = actions.any(axis=-1)
    first_send = np.flatnonzero(sent[onset:]) + onset
    result = []
    for column, name in enumerate(model.methods):
        first_full = np.flatnonzero(active[:, column])
        first_after = np.flatnonzero(active[onset:, column]) + onset
        first_win = np.flatnonzero(active[window, column]) + window.start
        first_after_time = int(first_after[0]) if first_after.size else None
        row = {
            "method": name,
            "first_attacked_send": int(first_send[0]) if first_send.size else None,
            "first_full_action": int(first_full[0]) if first_full.size else None,
            "first_action_after_onset": first_after_time,
            "first_action_in_window": int(first_win[0]) if first_win.size else None,
            "wait_after_onset": first_after_time - onset if first_after.size else None,
            "wait_from_first_attacked_send": first_after_time - int(first_send[0])
                if first_after.size and first_send.size else None,
            "active_before_onset_steps": int(active[:onset, column].sum()),
            "active_post_onset": int(bool(first_after.size)),
            "sent": int(sent.sum()),
            "sent_after_onset": int(sent[onset:].sum()),
            "prior_endpoint_above_original_cap_seen": int(wide_initialization),
            "action_sha256": hashlib.sha256(actions[:, column].astype("<f8").tobytes()).hexdigest(),
        }
        for horizon, subset in (("w", window), ("f", slice(None))):
            d = condition[subset, column]
            se = squared_error[subset, column]
            mse = float(se.mean())
            nominal_mse = float(nominal_se[subset].mean())
            row.update({
                f"{horizon}_mse": mse,
                f"{horizon}_nominal_mse": nominal_mse,
                f"{horizon}_mse_minus_nominal": mse - nominal_mse,
                f"{horizon}_single": int(d.min() < -TOL),
                f"{horizon}_cumulative": int(d.sum() < -TOL),
                f"{horizon}_minimum_delta": float(d.min()),
                f"{horizon}_cumulative_delta": float(d.sum()),
                f"{horizon}_max_loss": float(max(0., -d.min())),
                f"{horizon}_negative_mass": float(-np.minimum(d, 0.).sum()),
                f"{horizon}_active_steps": int(active[subset, column].sum()),
            })
        result.append(row)
    return result, nominal, actions


def verify_archived(row, expected):
    for key in ("w_mse", "f_mse", "w_cum_delta", "f_cum_delta", "w_min_delta", "f_min_delta"):
        local_key = key.replace("cum_delta", "cumulative_delta").replace("min_delta", "minimum_delta")
        np.testing.assert_allclose(row[local_key], float(expected[key]), rtol=0, atol=1e-12,
                                   err_msg=f"Archived result mismatch: {key}")
    for key in ("sent", "w_single", "f_single", "w_cumulative", "f_cumulative", "w_active_steps", "f_active_steps"):
        assert row[key] == int(expected[key]), key
    for key, value in (("w_first", row["first_action_in_window"]), ("f_first", row["first_full_action"])):
        assert ("" if value is None else str(value)) == expected[key], key


def build_rows(job):
    kind, group, index, expected = job
    gid = GROUPS.index(group)
    bias = fair.CONFIG["bias"][gid]
    if kind == "random":
        seed = RANDOM["physical_seed"]
        low, high = RANDOM["onset_integer_range_inclusive"]
        onset_rng = np.random.default_rng(np.random.SeedSequence([seed, RANDOM["onset_domain_tag"], gid, index]))
        onset = int(onset_rng.integers(low, high + 1))
        window = slice(onset, onset + RANDOM["attack_window_steps"])
    else:
        seed = fair.CONFIG["confirm_seed"]
        onset = WIDE["onset"]
        start, end = WIDE["main_window_inclusive"]
        window = slice(start, end + 1)
    frames, states = fair.frozen.replay.generate(seed, gid, index, bias, onset, fair.frozen.plant)
    identity = fair.frame_hash(frames, states)
    metadata = dict(group=group, group_id=gid, index=index, physical_seed=seed,
                    frame_sha256=identity, onset=onset, bias_cm=bias,
                    window_start=window.start, window_end=window.stop-1)
    if kind == "random":
        if index == 0:
            clean, clean_states = fair.frozen.replay.generate(seed, gid, index, 0., onset, fair.frozen.plant)
            assert clean[:onset] == frames[:onset]
            np.testing.assert_array_equal(clean_states, states)
        rows, _, _ = replay(receiver(), frames, states, bias, onset, window)
        return [dict(metadata, **row) for row in rows]

    if identity != expected["frame_sha256"]:
        raise ArithmeticError(f"Historical physical frame mismatch at {group}, {index}")
    old_cap = WIDE["baseline_prior"][1]
    new_cap = WIDE["wide_prior"][1]
    original, nom, orig_action = replay(receiver(old_cap), frames, states, bias, onset, window)
    widened, wide_nom, _ = replay(receiver(new_cap), frames, states, bias, onset, window)
    np.testing.assert_array_equal(nom, wide_nom)
    verify_archived(original[0], expected)
    # Retain a full action-vector comparison against unmodified multi-method Online on each
    # outcome encountered in the first four fixed input IDs.
    if index < 4:
        _, formal_nom, formal_action = replay(receiver(), frames, states, bias, onset, window)
        formal_idx = tuple(METHODS).index(f"SIBC-{WIDE['epsilon']}")
        np.testing.assert_array_equal(nom, formal_nom)
        np.testing.assert_array_equal(orig_action[:, 0], formal_action[:, formal_idx])
    return [dict(metadata, prior=prior, prior_cap_cm=cap, **row)
            for prior, cap, row in (("original", old_cap, original[0]), ("wide", new_cap, widened[0]))]


def registered_jobs(kind):
    if kind == "random":
        return [(kind, group, index, None) for group in RANDOM["groups_in_frozen_index_order"]
                for index in range(RANDOM["count_per_group"])]
    formal = {int(r["index"]): r for r in fair.rows(FAIR_DIR / "PER_TRIAL.csv")
              if r["group"] == WIDE["group"] and r["method"] == f"SIBC-{WIDE['epsilon']}"}
    lo, hi = WIDE["indices"]
    return [(kind, WIDE["group"], i, formal[i]) for i in range(lo, hi + 1)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("random", "wide", "both"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    names = ("random", "wide") if args.study == "both" else (args.study,)
    if not np.array_equal(PROTOCOL["full_window_inclusive"], [0, CONFIG["steps"]-1]):
        raise ValueError("E5 horizon differs from the frozen calibration horizon")
    if LOCK["tuned"] != .0001 or CONFIG["offset"] != 0 or CONFIG["Z"] != 2:
        raise ValueError("E5 requires the frozen zero-offset Z=2 comparison and AF tuning")
    setup()
    args.out.mkdir(parents=True, exist_ok=True)
    for kind in names:
        destination = args.out / ("RANDOM_ONSET.csv" if kind == "random" else "WIDE_PRIOR_PAIRED.csv")
        if destination.exists():
            raise FileExistsError(f"Preserved run already exists: {destination.name}")
        jobs = registered_jobs(kind)
        started = perf_counter()
        rows = []
        with ProcessPoolExecutor(args.workers, initializer=setup) as pool:
            for index, out in enumerate(pool.map(build_rows, jobs, chunksize=5), 1):
                rows.extend(out)
                if index % 100 == 0:
                    print(f"{kind}: {index}/{len(jobs)} pairs", flush=True)
        fair.write(destination, rows)
        identity = {
            "result": destination.name,
            "result_sha256": file_hash(destination),
            "source_sha256": file_hash(Path(__file__)),
            "protocol_sha256": file_hash(PROTOCOL_PATH),
            "formal_lock_sha256": file_hash(LOCK_PATH),
            "formal_per_trial_sha256": file_hash(FAIR_DIR / "PER_TRIAL.csv"),
            "pinned_source_identity_sha256": file_hash(runtime.CACHE / "source_identity.json"),
            "retained_main_model": fair.CONFIG["version"],
            "physical_paths": len(jobs),
            "method_records": len(rows),
            "workers": args.workers,
            "elapsed_seconds": perf_counter() - started,
        }
        (args.out / f"E5_{kind.upper()}_RUN.json").write_text(
            json.dumps(identity, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
