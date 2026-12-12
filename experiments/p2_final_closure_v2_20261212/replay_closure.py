"""Replay the registered main histories for coverage, step ablation and oracle gaps."""
import argparse
import csv
import json
import math
import multiprocessing
from concurrent.futures import ProcessPoolExecutor

from closure_runtime import ClosureOnline, FAIR, HERE, ROOT, frozen_log_reference, setup
import numpy as np

RISKS = (.001, .01)
WINDOW = slice(50, 562)
TOL = 1e-10
METHODS = {"NOM": ("NOM", 0), "AF-original": ("AF", 1e-4),
           **{f"{method}-{risk}": (method, risk) for method in ("PC-MC", "SIBC") for risk in RISKS}}
STEPS = ("SIBC", "PE", "rho_0.5", "Oracle")
ORACLES = ("O0", "O1", "O2", "O3", "O4", "SIBC")


def initialize():
    global exp, cuts, archive
    exp = setup()
    cuts = json.loads((ROOT / FAIR / "LOCK.json").read_text())["cuts"]
    archive = {(r["group"], int(r["index"]), r["method"]): r
               for r in exp.rows(ROOT / FAIR / "PER_TRIAL.csv") if r["method"] in METHODS}


def displacement(nominal, action):
    return nominal - (nominal - action)


def projection_l1(vector):
    values = abs(vector)
    if values.sum() <= 1.:
        return vector
    ordered = np.sort(values)[::-1]
    thresholds = (np.cumsum(ordered) - 1.) / np.arange(1, len(ordered)+1)
    threshold = thresholds[ordered > thresholds][-1]
    return np.sign(vector) * np.maximum(values - threshold, 0.)


def loss_stats(mse, nom_mse, delta, action):
    active = np.flatnonzero(np.any(action != 0., axis=1))
    negative = np.maximum(-delta, 0.)
    return dict(mse=mse.mean(), nom_mse=nom_mse.mean(), mse_difference=(mse-nom_mse).mean(),
                single=int(delta.min() < -TOL), cumulative=int(delta.sum() < -TOL),
                raw_negative_steps=int((delta < 0).sum()), negative_mass=negative.sum(),
                maximum_loss=negative.max(), min_delta=delta.min(), cumulative_gain=delta.sum(),
                active_steps=len(active), norm1_mean=np.mean(np.abs(action).sum(axis=1)),
                norm2_mean=np.mean(np.sum(action**2, axis=1)))


def step_bounds(box, receiver):
    ids, lo, hi = box.box
    q = receiver.H[ids] @ box.d
    support = np.minimum(lo*q, hi*q).min()
    endpoints = np.concatenate((lo[:, None]*receiver.H[ids], hi[:, None]*receiver.H[ids]))
    return support, endpoints


def verify_template(model, reference, frame, output, expected_output):
    for actual, expected in zip(output, expected_output, strict=True):
        np.testing.assert_array_equal(actual, expected)
    for field in ("prior", "P", "H", "linear", "curvature", "marks", "log_den", "log_mass"):
        np.testing.assert_array_equal(getattr(model.r, field), getattr(reference.r, field))
    for name, box in model.boxes.items():
        other = reference.boxes[name]
        assert (box.box is None) == (other.box is None)
        if box.box is not None:
            np.testing.assert_array_equal(box.d, other.d)
            for actual, expected in zip(box.box, other.box, strict=True):
                np.testing.assert_array_equal(actual, expected)
    np.testing.assert_equal(model.log_e, frozen_log_reference(reference.r, frame[0]))
    if frame[1]:
        direction, levels = model.exp.pa.decision(reference.r, model.exp.frozen.search, False, RISKS)
        np.testing.assert_array_equal(direction, model.direction)
        assert levels == model.levels


def trial(job):
    gid, index = job
    group = exp.CONFIG["groups"][gid]
    bias = exp.CONFIG["bias"][gid]
    onset = 50
    frames, truth = exp.generate(exp.CONFIG["confirm_seed"], gid, index)
    identity = exp.frame_hash(frames, truth)
    model = ClosureOnline(METHODS, cuts)
    probes = {(0, 2267), (0, 908)}
    gold = exp.Online(METHODS, cuts) if index in (0, 1) or job in probes else None
    step_action = np.zeros((2, 4, 608, 2))
    oracle_action = np.zeros((2, 6, 608, 2))
    estimates, states, outputs = np.empty((608,2)), np.empty((608,2)), np.empty((608,len(METHODS),2))
    lambda_log = np.zeros((2, 4, 608))
    lower_min = np.full((2, 4), np.inf)
    margins = np.full((2, 4), np.inf)
    first_gate = [None, None]
    affected = None
    true_prior = np.zeros(2)
    true_delta = np.zeros(2)
    coverage = [dict(group=group, index=index, epsilon=e, frame_sha256=identity, like_full_fail=0,
                     like_query_fail=0, first_like_full="", first_like_query="", future_full_fail=0,
                     future_query_fail=0, first_partition_exclusion="", interval_excluded=0,
                     interval_uninitialized=0, interval_future_excluded=0, action_when_interval_excluded=0,
                     coverage_joint_fail=0, null_or_future_nonzero=0, empty_intersection=0,
                     accepted_search=0, positive_updates=0, min_accepted_truth_margin="",
                     numerical_warning=0) for e in RISKS]
    numeric = []
    boundaries = []
    prior_group_count = 0
    for frame in frames:
        time, sent, center, payload = frame
        output = model.step(frame)
        if gold is not None:
            verify_template(model, gold, frame, output, gold.step(frame))
        nominal, gain, transition, actions = output
        estimates[time], outputs[time] = nominal, actions
        if affected is None and sent and time >= onset and bias:
            affected = prior_group_count
        if sent:
            prior_group_count += 1
        true_delta = transition @ true_delta + (gain*bias if sent and time >= onset else 0.)
        states[time] = true_delta
        if gold is not None:
            obs = payload - (bias if time >= onset else 0.) if sent else center
            posterior = true_prior + gain*(obs-true_prior[0])
            np.testing.assert_allclose(nominal-posterior, true_delta, atol=3e-14, rtol=1e-13)
            true_prior = model.r.A@posterior + model.r.B@exp.frozen.replay.control(time)

        curve = model.r
        true_lr = 0.0
        if affected is not None:
            from method import log_trigger
            true_lr = (curve.linear[affected]*bias - .5*curve.curvature[affected]*bias**2
                       + (log_trigger(curve.marks[affected:]-bias, curve.Z)-curve.log_den[affected:]).sum())
        ideal = projection_l1(true_delta)
        for j, risk in enumerate(RISKS):
            item = coverage[j]
            threshold = model.log_e + math.log(risk)
            like_failure = true_lr < threshold
            if like_failure:
                if not item["like_full_fail"]:
                    item["first_like_full"] = time
                item["like_full_fail"] += 1
                item["future_full_fail"] += int(affected is None and bool(bias))
                if sent:
                    if not item["like_query_fail"]:
                        item["first_like_query"] = time
                    item["like_query_fail"] += 1
                    item["future_query_fail"] += int(affected is None and bool(bias))
            if first_gate[j] is None and sent and threshold > 1e-9:
                first_gate[j] = time
            name = f"SIBC-{risk}"
            box = model.boxes[name]
            level = model.levels[risk][0] if sent else 0
            action = actions[list(METHODS).index(name)]
            active = bool(action.any())
            if gold is not None and sent:
                boundaries.append(dict(group=group,index=index,time=time,epsilon=risk,
                                       cutoff=threshold,level=level,attempted=model.levels[risk][1],
                                       allow=model.allow[name],output_l1=np.abs(action).sum(),
                                       candidate_count=len(curve.H),interval_count=0 if box.box is None else len(box.box[0])))
            if sent and level:
                item["accepted_search"] += 1
                item["empty_intersection"] += int(not model.allow[name])
                item["positive_updates"] += int(model.allow[name])
                q = np.ascontiguousarray(curve.H @ model.direction)
                unit = exp.pa.DX * abs(model.direction).sum()
                args = (len(q), curve.marks, curve.linear, curve.curvature, curve.log_den,
                        q, curve.bias_cap, curve.Z, unit, level)
                warning = exp.frozen.search(*args, threshold-1e-9-1e-7) < level
                item["numerical_warning"] += int(warning)
                if like_failure or warning or not model.allow[name] or index < 2 or job in probes or (gid == 0 and active):
                    numeric.append(dict(group=group, index=index, time=time, epsilon=risk, level=level,
                                        cap=curve.bias_cap, z=curve.Z, guard=1e-9, threshold=threshold,
                                        q=q.tolist(), marks=curve.marks.tolist(), linear=curve.linear.tolist(),
                                        curvature=curve.curvature.tolist(), log_den=curve.log_den.tolist(),
                                        direction=model.direction.tolist(), unit=unit, allowed=model.allow[name],
                                        warning=bool(warning), truth_excluded=bool(like_failure),
                                        published=action.tolist(), b=bias, true_group=affected))
            if box.box is None:
                item["interval_uninitialized"] += 1
                retained = True
            elif affected is None:
                retained = False
                item["interval_future_excluded"] += 1
            else:
                ids, lo, hi = box.box
                hit = np.flatnonzero(ids == affected)
                retained = bool(hit.size and lo[hit[0]] <= bias <= hi[hit[0]])
            if sent and level and affected is not None:
                slack = bias*q[affected] - level*unit
                previous = item["min_accepted_truth_margin"]
                item["min_accepted_truth_margin"] = min(previous, slack) if previous != "" else slack
            if not retained:
                if item["first_partition_exclusion"] == "":
                    item["first_partition_exclusion"] = time
                item["interval_excluded"] += 1
                item["action_when_interval_excluded"] += int(active)
            item["coverage_joint_fail"] |= int(like_failure or not retained)
            item["null_or_future_nonzero"] += int(active and affected is None)
            oracle_action[j, 0, time] = displacement(nominal, ideal)
            if first_gate[j] is not None:
                oracle_action[j, 1, time] = oracle_action[j, 0, time]
            if not active:
                continue
            assert first_gate[j] is not None and box.box is not None
            support, endpoints = step_bounds(box, curve)
            direction = box.d
            D = direction@direction
            cap = 1./np.abs(direction).sum()
            old = min(support/D, cap)
            point = direction@model.v/D
            upper = min(2*support/D, cap)
            expanded = np.clip(point, old, min(1.5*support/D, cap))
            oracle_step = np.clip(direction@true_delta/D, 0., upper)
            steps = np.array([old, np.clip(point, 0., cap), expanded, oracle_step])
            proposed = np.array([displacement(nominal, a*direction) for a in steps])
            np.testing.assert_array_equal(proposed[0], action)
            endpoint_gain = 2*endpoints @ proposed.T - np.sum(proposed**2, axis=1)
            if expanded > old+1e-14 and (endpoint_gain[:,2].min() <= 1e-12
                                          or np.abs(proposed[2]).sum() > 1.):
                proposed[2], steps[2] = action, old
                endpoint_gain[:,2] = endpoint_gain[:,0]
            lower_min[j] = np.minimum(lower_min[j], endpoint_gain.min(axis=0))
            if retained and not like_failure:
                actual_gains = (2*true_delta-proposed)*proposed
                margins[j] = np.minimum(margins[j], actual_gains.sum(axis=1)
                                         - steps*support*np.array([1., 0., .5, 0.]))
            step_action[j,:,time] = proposed
            lambda_log[j,:,time] = steps
            oracle_action[j, 2, time] = oracle_action[j, 0, time]
            oracle_action[j, 3, time] = displacement(nominal, np.clip(direction@true_delta/D, 0., cap)*direction)
            oracle_action[j, 4:, time] = proposed[[3, 0]]
    nom_se = np.sum(np.square(estimates-truth), axis=1)
    baseline_gain = ((2*states[:, None, :]-outputs)*outputs).sum(axis=-1)
    baseline_error = np.square(estimates[:, None, :]-outputs-truth[:, None, :]).sum(axis=-1)
    for m, method in enumerate(METHODS):
        registered = archive[group, index, method]
        assert registered["frame_sha256"] == identity
        for horizon, sl in (("w", WINDOW), ("f", slice(None))):
            observed = loss_stats(baseline_error[sl,m], nom_se[sl], baseline_gain[sl,m], outputs[sl,m])
            for field, src in (("mse", "mse"), ("single", "single"), ("cumulative", "cumulative"),
                               ("active_steps", "active_steps"), ("negative_mass", "negative_mass"),
                               ("maximum_loss", "max_loss"), ("cumulative_gain", "cum_delta")):
                np.testing.assert_allclose(observed[field], float(registered[f"{horizon}_{src}"]), rtol=1e-12, atol=1e-12)

    entries, gaps, timing = [], [], []
    for j, risk in enumerate(RISKS):
        a = step_action[j]
        assert np.isfinite(a).all() and np.max(np.abs(a).sum(axis=-1)) <= 1.+1e-12
        gain = ((2*states-a)*a).sum(axis=-1)
        error = np.square(estimates-a-truth).sum(axis=-1)
        oracle = oracle_action[j]
        cost = np.square(states-oracle).sum(axis=-1)
        differences = np.diff(cost, axis=0)
        if differences.min() < -1e-12:
            raise ArithmeticError(f"Oracle nesting violated: {job}, {risk}, {differences.min()}")
        pc_idx = list(METHODS).index(f"PC-MC-{risk}")
        first = np.flatnonzero(a[0].any(axis=1))
        pc_first = np.flatnonzero(outputs[:,pc_idx].any(axis=1))
        boundary = int(first[0]) if first.size else 608
        pc_boundary = int(pc_first[0]) if pc_first.size else 608
        coverage[j].update(first_gate=first_gate[j], first_action=boundary if first.size else "",
                           first_affected_send=next((f[0] for f in frames if f[1] and f[0]>=onset), "") if bias else "",
                           nominal_mse=nom_se[WINDOW].mean())
        for horizon, sl in (("w", WINDOW), ("f", slice(None))):
            common = dict(group=group, index=index, epsilon=risk, horizon=horizon, frame_sha256=identity)
            for m, method in enumerate(STEPS):
                method_first = np.flatnonzero(a[m].any(axis=1))
                entries.append(dict(**common, method=method, **loss_stats(error[m,sl], nom_se[sl], gain[m,sl], a[m,sl]),
                                    common_first_action=int(first[0]) if first.size else "",
                                    first_action=int(method_first[0]) if method_first.size else "",
                                    mean_lambda_at_common_steps=lambda_log[j,m,sl].sum()/max(1,a[0,sl].any(axis=1).sum()),
                                    min_endpoint_gain=lower_min[j,m] if np.isfinite(lower_min[j,m]) else "",
                                    min_covered_gain_margin=margins[j,m] if np.isfinite(margins[j,m]) else "",
                                    common_negative_mass_increase=(np.maximum(-gain[m,sl],0.)-np.maximum(-gain[0,sl],0.)).sum()))
            delta = differences[:,sl].mean(axis=1)
            ideal_gain = np.square(states[sl]).sum(axis=1).mean()-cost[0,sl].mean()
            actual = np.square(estimates-oracle-truth).sum(axis=-1)[:,sl].mean(axis=1)
            gaps.append(dict(**common, **dict(zip(("gate_wait", "remaining_enable", "direction", "interval_range", "step_choice"),delta)),
                             minimum_step_gap=differences[:,sl].min(), total_gap=cost[-1,sl].mean()-cost[0,sl].mean(),
                             ideal_gain=ideal_gain, realized_gain=gain[0,sl].mean(),
                             **{f"conditional_bias_cost_{method}": cost[m,sl].mean() for m,method in enumerate(ORACLES)},
                             **{f"actual_mse_{method}": actual[m] for m,method in enumerate(ORACLES)}))
            pc_negative = np.maximum(-baseline_gain[:,pc_idx], 0.)
            times = np.arange(608)[sl]
            before = times < boundary
            timing.append(dict(**common, pc_first=pc_boundary if pc_first.size else "",
                               sibc_first=boundary if first.size else "",
                               order="neither" if min(boundary,pc_boundary)==608 else
                               "pc_first" if pc_boundary<boundary else "sibc_first" if boundary<pc_boundary else "tie",
                               pc_loss_before=pc_negative[times[before]].sum(),
                               pc_loss_from_sibc_first=pc_negative[times[~before]].sum(),
                               pc_loss_steps_before=int((pc_negative[times[before]]>TOL).sum()),
                               pc_loss_steps_from_sibc_first=int((pc_negative[times[~before]]>TOL).sum()),
                               pc_loss_during_sibc_activity=pc_negative[times[a[0,sl].any(axis=1)]].sum()))
    return coverage, entries, gaps, timing, numeric, boundaries


def block(jobs):
    return [trial(job) for job in jobs]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--limit", type=int, help="Check a fixed prefix per group without writing final data")
    options = parser.parse_args()
    initialize()
    jobs = [(g,i) for g,n in enumerate(exp.CONFIG["confirm_n"]) for i in range(min(n,options.limit or n))]
    batches = [jobs[i:i+20] for i in range(0,len(jobs),20)]
    tables = [[], [], [], [], [], []]
    with ProcessPoolExecutor(options.workers, initializer=initialize) as pool:
        for count, results in enumerate(pool.map(block, batches), 1):
            for result in results:
                for table, records in zip(tables, result, strict=True):
                    table.extend(records)
            if count % 25 == 0 or count == len(batches):
                print(f"Main replay {min(count*20,len(jobs))}/{len(jobs)}", flush=True)
    if options.limit is None:
        for filename, table in zip(("COVERAGE_AUDIT.csv", "STEP_ABLATION_PER_TRIAL.csv",
                                    "ORACLE_GAP_DECOMPOSITION.csv", "ACTIVATION_RISK_TIMING.csv"), tables[:4], strict=True):
            exp.write(HERE / filename, table)
        exp.write(HERE / "REPLAY_BOUNDARY_CHECKS.csv", tables[5])
        with (HERE / "NUMERIC_CASES.jsonl").open("w",encoding="utf8",newline="\n") as stream:
            for record in tables[4]:
                stream.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
