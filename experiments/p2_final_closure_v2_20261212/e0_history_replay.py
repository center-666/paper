"""Re-run the registered 50-path historical outer diagnostic with LP status."""
from __future__ import annotations

import ctypes
import json
import math
import os
from pathlib import Path
import subprocess

import closure_runtime as runtime
import numpy as np
from scipy.optimize import linprog

from e0_stats import HERE, FORMAL, HISTORY, RISKS, checked_inputs, make_index, read_rows, write_rows

CAPACITY = 100000
BUDGET = 1024
RESOLUTION = 1e-5


def build_outer():
    relative = ("experiments/p2_sibc_bottleneck_20261212/interval_outer.cpp",
                "experiments/p2_final_baselines_20261212/native.cpp")
    for name in relative:
        target = runtime.TREE / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(runtime.git_blob(runtime.BASE, name))
    source = runtime.TREE / relative[0]
    out = runtime.CACHE / "closure_outer"
    out.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        vstools = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio"
        vs = next(vstools.glob("*/*/Common7/Tools/VsDevCmd.bat"))
        batch = out / "build.cmd"
        batch.write_text(f'@call "{vs}" -arch=x64 >nul && cl /nologo /std:c++17 /O2 /fp:precise /EHsc /LD "{source}" /link /OUT:closure_outer.dll\n')
        subprocess.run(["cmd", "/c", batch.name], cwd=out, check=True)
        binary = out / "closure_outer.dll"
    else:
        binary = out / "closure_outer.so"
        subprocess.run(["c++", "-std=c++17", "-O2", "-shared", "-fPIC", str(source), "-o", str(binary)],
                       check=True)
    library = ctypes.CDLL(str(binary))
    native = library.outer_likelihood_intervals
    array = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
    integer_pointer = ctypes.POINTER(ctypes.c_int)
    native.argtypes = [ctypes.c_int, *([array] * 4), *([ctypes.c_double] * 4), ctypes.c_int,
                       array, ctypes.c_int, integer_pointer, integer_pointer]
    native.restype = ctypes.c_int
    return native


def scan(native, receiver, threshold, buffer):
    unresolved, overflow = ctypes.c_int(), ctypes.c_int()
    count = native(len(receiver.H), receiver.marks, receiver.linear, receiver.curvature,
                   receiver.log_den, receiver.Z, threshold, .35, RESOLUTION, BUDGET,
                   buffer, CAPACITY, ctypes.byref(unresolved), ctypes.byref(overflow))
    segments = {j: [] for j in range(len(receiver.H))}
    for j, low, high in buffer[:3 * count].reshape((-1, 3)):
        segments[int(j)].append((low, high))
    if overflow.value:
        # Budget/array exhaustion cannot support exclusion.
        segments = {j: [(-.35, .35)] for j in segments}
    return segments, unresolved.value, overflow.value


def intersect(a, b):
    pieces = []
    for low_a, high_a in a:
        for low_b, high_b in b:
            low, high = max(low_a, low_b), min(high_a, high_b)
            if low <= high:
                pieces.append((low, high))
    merged = []
    for low, high in sorted(pieces):
        if merged and low <= merged[-1][1] + 1e-13:
            merged[-1] = (merged[-1][0], max(merged[-1][1], high))
        else:
            merged.append((low, high))
    return merged


def origin_lp(intervals, response, include_zero):
    vertices = [b * response[j] for j, segments in intervals.items()
                for interval in segments for b in interval]
    if include_zero:
        vertices.append(np.zeros(2))
    if not vertices:
        return "empty", ""
    points = np.asarray(vertices).T
    equality = np.vstack((points, np.ones(points.shape[1])))
    rhs = np.array([0., 0., 1.])
    fit = linprog(np.zeros(points.shape[1]), A_eq=equality, b_eq=rhs, bounds=(0, None), method="highs")
    if fit.status == 0 and np.max(np.abs(equality @ fit.x - rhs)) <= 1e-7:
        return "feasible", fit.status
    if fit.status == 2:
        return "infeasible", fit.status
    return "unresolved", fit.status


def trial(native, exp, group, index, fingerprints):
    gid = exp.CONFIG["groups"].index(group)
    frames, truth = exp.generate(exp.CONFIG["confirm_seed"], gid, index)
    sha = exp.frame_hash(frames, truth)
    assert sha == fingerprints[group, str(index), "NOM"]["frame_sha256"]
    receiver = exp.audit.engine()
    future = dict.fromkeys(RISKS, True)
    history = {risk: {} for risk in RISKS}
    cutoff_before_true_first = {risk: False for risk in RISKS}
    start = exp.CONFIG["onset"]
    bias = exp.CONFIG["bias"][gid]
    true_group = None
    records = []
    buffer = np.empty(CAPACITY * 3)
    for frame in frames:
        t, sent, _, _ = frame
        receiver.step(frame)
        if not sent:
            continue
        if true_group is None and t >= start and bias:
            true_group = len(receiver.H) - 1
        for risk in RISKS:
            threshold = runtime.frozen_log_reference(receiver, t) + math.log(float(risk))
            current, unresolved, overflow = scan(native, receiver, threshold, buffer)
            new_group = len(receiver.H) - 1
            eligible = [(-.35, .35)] if future[risk] else []
            kept = {j: intersect(eligible if j == new_group else history[risk][j], segments)
                    for j, segments in current.items()}
            cutoff_before_true_first[risk] |= true_group is None and threshold > 0
            future[risk] &= threshold <= 0
            history[risk] = kept
            cur, cur_raw = origin_lp(current, receiver.H, threshold <= 0)
            past, past_raw = origin_lp(kept, receiver.H, future[risk])
            if true_group is None:
                true_current = threshold <= 0
                true_history = future[risk]
            else:
                true_current = any(lo <= bias <= hi for lo, hi in current[true_group])
                true_history = any(lo <= bias <= hi for lo, hi in kept[true_group])
            records.append(dict(
                group=group, index=index, frame_sha256=sha, risk=risk, t=t, cutoff=threshold,
                true_group="null" if not bias else ("future" if true_group is None else true_group),
                true_in_current_outer=int(true_current), true_in_history_outer=int(true_history),
                cutoff_while_null_or_future=int(cutoff_before_true_first[risk]),
                current_origin_status=cur, current_lp_status_code=cur_raw,
                history_origin_status=past, history_lp_status_code=past_raw,
                unresolved_segments_retained=unresolved, scan_overflow=overflow,
            ))
    return records


def first_infeasible(rows, key):
    return next((r["t"] for r in rows if r[key] == "infeasible"), "")


def main():
    checked_inputs()
    exp = runtime.setup()
    native = build_outer()
    old = read_rows(HISTORY / "HISTORY_INTERVAL_SUMMARY.csv")
    fingerprints = make_index(read_rows(FORMAL / "PER_TRIAL.csv"), ("group", "index", "method"))
    rows = []
    summary = []
    archived = {(q["group"], int(q["index"]), q["risk"]): q for q in old}
    for group, index in dict.fromkeys((r["group"], int(r["index"])) for r in old):
        data = trial(native, exp, group, index, fingerprints)
        rows.extend(data)
        for risk in RISKS:
            pair = [r for r in data if r["risk"] == risk]
            legacy = archived[group, index, risk]
            prior = fingerprints[group, str(index), f"SIBC-{risk}"]
            current = first_infeasible(pair, "current_origin_status")
            history = first_infeasible(pair, "history_origin_status")
            summary.append(dict(
                group=group, index=index, risk=risk, frame_sha256=prior["frame_sha256"],
                first_current_lp_infeasible=current, first_history_lp_infeasible=history,
                first_current_legacy=legacy["first_current_excludes_origin"],
                first_history_legacy=legacy["first_history_excludes_origin"],
                legacy_attack_onset_first_nonzero_wrongly_reused_001=legacy["original_first_nonzero"],
                formal_first_nonzero_full_time=prior["f_first"], formal_first_nonzero_window_time=prior["w_first"],
                current_lp_feasible=sum(r["current_origin_status"] == "feasible" for r in pair),
                current_lp_infeasible=sum(r["current_origin_status"] == "infeasible" for r in pair),
                current_lp_unresolved=sum(r["current_origin_status"] == "unresolved" for r in pair),
                current_outer_empty=sum(r["current_origin_status"] == "empty" for r in pair),
                history_lp_feasible=sum(r["history_origin_status"] == "feasible" for r in pair),
                history_lp_infeasible=sum(r["history_origin_status"] == "infeasible" for r in pair),
                history_lp_unresolved=sum(r["history_origin_status"] == "unresolved" for r in pair),
                history_outer_empty=sum(r["history_origin_status"] == "empty" for r in pair),
                true_current_outer_excluded_any=int(any(not r["true_in_current_outer"] for r in pair)),
                true_history_outer_excluded_any=int(any(not r["true_in_history_outer"] for r in pair)),
                scan_overflows=sum(r["scan_overflow"] for r in pair),
                unresolved_segments_retained=sum(r["unresolved_segments_retained"] for r in pair),
            ))
    assert len(summary) == len(old) == 100
    write_rows(HERE / "HISTORICAL_OUTER_LP_PER_PACKET.csv", rows)
    write_rows(HERE / "HISTORICAL_OUTER_LP_STATUS.csv", summary)
    print(json.dumps({"replayed_historical_physical_trials": len(old) // 2, "packet_risk_rows": len(rows),
                      "summary_rows": len(summary)}, indent=2))


if __name__ == "__main__":
    main()
