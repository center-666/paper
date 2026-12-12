"""Align R0, R1 and R2 to the verified formal packetwise SIBC entry."""
import argparse
import json
import math
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter_ns

from closure_runtime import ClosureOnline, FAIR, HERE, ROOT, OLD, setup
from replay_closure import RISKS, WINDOW, loss_stats
import numpy as np


def init():
    global exp, cfg, cuts
    exp = setup()
    cfg = json.loads((ROOT / OLD / "REFERENCE_CONFIG.json").read_text())
    cuts = json.loads((ROOT / FAIR / "LOCK.json").read_text())["cuts"]


def online(frames, reference):
    methods = {f"SIBC-{risk}": ("SIBC", risk) for risk in RISKS}
    model = ClosureOnline(methods, cuts, reference=reference, inject_r0=(reference == "R0"))
    gate = [None, None]
    any_gate = [None, None]
    actions, nominal, gain, transition = [], [], [], []
    for frame in frames:
        t, sent, _, _ = frame
        m, K, F, a = model.step(frame)
        actions.append(a)
        nominal.append(m)
        gain.append(K)
        transition.append(F)
        for j,risk in enumerate(RISKS):
            if model.log_e > -math.log(risk):
                if any_gate[j] is None:
                    any_gate[j] = t
                if sent and gate[j] is None and model.log_e+math.log(risk)>1e-9:
                    gate[j] = t
            if a[j].any() and gate[j] is None:
                raise ArithmeticError("First output precedes the packetwise gate")
    return np.asarray(nominal), np.asarray(gain), np.asarray(transition), np.asarray(actions), gate, any_gate


def trial(job):
    gid, index = job
    group = cfg["groups"][gid]
    bias = group["bias_cm"]
    seed = cfg["reference_comparison"]["seed"]
    frames, truth = exp.generate(seed, gid, index)
    identity = exp.frame_hash(frames, truth)
    output = []
    for reference in ("R0", "R1", "R2"):
        m, K, F, a, gate, any_gate = online(frames, reference)
        if reference == "R0":
            methods = {f"SIBC-{risk}": ("SIBC", risk) for risk in RISKS}
            original = exp.Online(methods, cuts)
            for t, frame in enumerate(frames):
                expected = original.step(frame)
                for actual, comparison in zip((m[t], K[t], F[t], a[t]), expected, strict=True):
                    np.testing.assert_array_equal(actual, comparison)
        delta = np.zeros_like(m)
        d = np.zeros(2)
        for t, sent, _, _ in frames:
            d = F[t]@d + (bias*K[t] if sent and t>=50 else 0.)
            delta[t] = d
        nom_se = np.square(m-truth).sum(axis=1)
        for j,risk in enumerate(RISKS):
            se = np.square(m-a[:,j]-truth).sum(axis=1)
            gain = ((2*delta-a[:,j])*a[:,j]).sum(axis=1)
            first = np.flatnonzero(a[:,j].any(axis=1))
            attack_first = first[first >= 50]
            for horizon, sl in (("w", WINDOW), ("f", slice(None))):
                output.append(dict(group=group["name"], index=index, seed=seed, frame_sha256=identity,
                                   epsilon=risk, reference=reference, horizon=horizon,
                                   first_packet_gate=gate[j], first_gate_full=any_gate[j],
                                   first_action=int(first[0]) if first.size else "",
                                   first_action_from_onset=int(attack_first[0]) if attack_first.size and gid else "",
                                   preattack_action=int(bool(gid and (first<50).any())),
                                   **loss_stats(se[sl],nom_se[sl],gain[sl],a[sl,j])))
    return output


def timing():
    """Run each risk/reference separately without parallel competitors."""
    rows = []
    for gid, group in enumerate(cfg["groups"]):
        for index in range(6):
            frames, _ = exp.generate(cfg["reference_comparison"]["seed"],gid,index)
            for risk in RISKS:
                for reference in ("R0", "R1", "R2"):
                    model = ClosureOnline({f"SIBC-{risk}": ("SIBC",risk)}, cuts, reference=reference)
                    packets, silence = [], []
                    for frame in frames:
                        start = perf_counter_ns()
                        model.step(frame)
                        elapsed = (perf_counter_ns()-start)/1e6
                        (packets if frame[1] else silence).append(elapsed)
                    if index == 0:
                        continue
                    for kind, values in (("send",packets),("silence",silence),("complete",[sum(packets)+sum(silence)])):
                        rows.extend(dict(group=group["name"],index=index,epsilon=risk,
                                         reference=reference,kind=kind,elapsed_ms=x) for x in values)
    exp.write(HERE/"REFERENCE_ALIGNED_COST_SAMPLES.csv", rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timing", action="store_true")
    opts=parser.parse_args()
    init()
    if opts.timing:
        timing()
        return
    jobs=[(gid,i) for gid,g in enumerate(cfg["groups"]) for i in range(g["n"])]
    output=[]
    with ProcessPoolExecutor(opts.workers,initializer=init) as pool:
        for n, rows in enumerate(pool.map(trial,jobs,chunksize=5),1):
            output.extend(rows)
            if n%100==0 or n==len(jobs):
                print(f"Packetwise reference {n}/{len(jobs)}",flush=True)
    exp.write(HERE/"REFERENCE_ALIGNED_RESULTS.csv",output)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
