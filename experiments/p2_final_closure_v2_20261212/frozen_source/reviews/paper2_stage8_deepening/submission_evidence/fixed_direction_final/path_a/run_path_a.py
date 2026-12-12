"""Single-process paired replay. The physical history and nominal residuals are checked against the archive."""
import os
for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"

import argparse
import csv
import ctypes
import hashlib
import json
import math
from pathlib import Path
import sys
from time import perf_counter
import numpy as np

EPS = (.001, .01)
DX = .00025  # cm, projection normalized by ||d||_1
GRID_LEVELS = (100, 200, 400)  # units of DX
PERIODS = (128, 32, 16, "send")
WINDOW = slice(50, 562)
CASES = (("normal",0,0.,3000), ("large_positive",1,.35,500), ("large_negative",2,-.35,500),
         ("medium_positive",3,.25,500), ("medium_negative",4,-.25,500))


def load_search(cache):
    ext = "dll" if os.name == "nt" else "so"
    fn = ctypes.CDLL(str(cache.resolve()/f"projection.{ext}")).maximum_level
    vector = np.ctypeslib.ndpointer(np.float64, ndim=1, flags="C_CONTIGUOUS")
    fn.argtypes = [ctypes.c_int, *([vector]*5), ctypes.c_double, ctypes.c_double,
                   ctypes.c_double, ctypes.c_int, ctypes.c_double]
    fn.restype = ctypes.c_int
    return fn


def decision(receiver, search, verify, risks=EPS):
    from method import GUARD, log_trigger
    no_search = {eps: (0, False) for eps in risks}
    log_ref = np.logaddexp(-math.log(receiver.time+2),
                           np.logaddexp.reduce(receiver.log_mass)-math.log(len(receiver.reference)))
    if log_ref + math.log(max(risks)) <= GUARD or not len(receiver.H):
        return None, no_search
    amplitudes = receiver.grid[:, None]
    increments = log_trigger(receiver.marks-amplitudes,receiver.Z)-receiver.log_den
    scores = (receiver.linear*amplitudes - .5*receiver.curvature*amplitudes**2
              + np.cumsum(increments[:, ::-1], axis=1)[:, ::-1])
    j, k = np.unravel_index(scores.argmax(), scores.shape)
    point = receiver.grid[j]*receiver.H[k]
    norm = abs(point).max()
    if scores[j,k] <= 0 or norm < 1e-14:
        return None, no_search
    d = np.round(point/norm, 6)
    q = receiver.H @ d
    unit = DX*abs(d).sum()
    bounds = {}
    for eps in risks:
        h = log_ref + math.log(eps)
        if h <= GUARD:
            bounds[eps] = (0, False)
            continue
        witnesses = scores > h+GUARD
        level = 0
        if witnesses.any():
            upper = (amplitudes*q)[witnesses].min()
            top = max(0, math.floor(upper/unit)+1)
            level = search(len(q), receiver.marks, receiver.linear, receiver.curvature,
                           receiver.log_den, q, receiver.bias_cap, receiver.Z, unit, top, h-GUARD)
        if verify and witnesses.any():
            if level and not receiver.certify(d,level*unit,h,scores[j,k]):
                raise ValueError("Frozen continuous predicate rejected accepted bisection level")
            if receiver.certify(d,(level+1)*unit,h,scores[j,k]):
                raise ValueError("Next lattice point also passed the frozen predicate")
        bounds[eps] = (level, True)
    return d, bounds


def extract_history(replay, group_id, i, b, fixed, sent, search):
    frames, states = replay.generate(replay.SEED, group_id, i, b, 50, replay.PLANT)
    np.testing.assert_array_equal([f[1] for f in frames], sent)
    engine = replay.Receiver(replay.PLANT, replay.control)
    engine.queries = ()  # only use frozen causal filter/response/likelihood recursions here
    count = int(sent.sum())
    responses = np.zeros((len(sent), count, 2))
    delta = np.zeros(2)
    true_bias = np.zeros((len(sent), 2))
    nominal = np.zeros_like(true_bias)
    decisions = {}
    for frame in frames:
        t, event, _, _ = frame
        estimate, _, gain, F, _ = engine.step(frame)
        nominal[t] = estimate
        responses[t,:len(engine.H)] = engine.H
        delta = F@delta + (gain*b if event and t >= 50 else 0.)
        true_bias[t] = delta
        if event or (t+1)%16 == 0:
            engine.time = t
            d, levels = decision(engine, search, i == 0)
            decisions[t] = (len(engine.H), d, levels)
    np.testing.assert_allclose(nominal-states, fixed[:,:2], rtol=0, atol=1e-13)
    return responses, true_bias, nominal, states, decisions


def evaluate(history, sent, fixed, period, eps, scheme, *, return_trace=False):
    H, bias, nominal, states, decisions = history
    steps = len(sent)
    checks = np.flatnonzero(sent) if period == "send" else np.arange(period-1, steps, period)
    action = np.zeros_like(bias)
    lower_gain = np.zeros(steps)
    direction = None
    intervals = None
    successes = empty = 0
    for j,t in enumerate(checks):
        n,d,levels = decisions[t]
        limit, attempted = levels[eps]
        level = limit if scheme == "bisect" else max((k for k in GRID_LEVELS if k <= limit), default=0)
        hold = scheme == "grid" and attempted and level < GRID_LEVELS[-1]
        if level:
            keys,lo,hi = (np.arange(n), np.full(n,-.35), np.full(n,.35)) if intervals is None else intervals
            q = H[t,keys]@d
            v = level*DX*abs(d).sum()
            positive, negative = q>0, q<0
            lo,hi = lo.copy(),hi.copy()
            lo[positive] = np.maximum(lo[positive], v/q[positive])
            hi[negative] = np.minimum(hi[negative], v/q[negative])
            keep = (lo<=hi) & (positive|negative)
            if keep.any():
                intervals = keys[keep],lo[keep],hi[keep]
                direction = d
                successes += 1
            else:
                empty += 1
                hold = True
        if intervals is None:
            continue
        stop = checks[j+1] if j+1<len(checks) else steps
        span = slice(t+int(hold), stop)
        keys,lo,hi = intervals
        q = H[span][:,keys]@direction
        support = np.minimum(lo*q,hi*q).min(axis=1)
        norm2 = direction@direction
        lam = np.clip(support/norm2,0.,1/abs(direction).sum())
        action[span] = lam[:,None]*direction
        lower_gain[span] = 2*lam*support-lam*lam*norm2
    actual = nominal-(nominal-action)
    if period == 128 and scheme == "grid" and eps == .001:
        np.testing.assert_allclose(actual,fixed[:,4:6],atol=1e-13,rtol=0)
    assert np.isfinite(action).all() and abs(actual).sum(axis=1).max() <= 1+1e-12
    active = actual.any(axis=1)
    gains = np.sum((2*bias-actual)*actual, axis=1)
    if return_trace:
        return nominal-action, actual, gains, lower_gain
    win = active[WINDOW]
    started = np.flatnonzero(win)
    return dict(period=period,scheme=scheme,epsilon=eps,
                mse=np.square((nominal-action-states)[WINDOW]).sum(axis=1).mean(),
                active=int(win.any()),full=int(active.any()),active_steps=int(win.sum()),
                wait=int(started[0]) if len(started) else "",single=int(min(gains[WINDOW]) < -1e-10),
                cumulative=int(gains[WINDOW].sum() < -1e-10),risk_sum=gains[WINDOW].sum(),
                below_bound=int(np.any(gains[WINDOW]+1e-10 < lower_gain[WINDOW])),
                queries=len(checks),accepted=successes,empty=empty)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("formal",type=Path)
    p.add_argument("cache",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--limit",type=int)
    args=p.parse_args()
    root=args.formal.resolve()
    sys.path.insert(0,str(root/"concise_revision"))
    import replay
    search=load_search(args.cache)
    args.out.mkdir(parents=True,exist_ok=True)
    identity=hashlib.sha256((root/"concise_revision/double_sibc.py").read_bytes()+
                            (root/"concise_revision/replay.py").read_bytes()).hexdigest()
    tick=perf_counter()
    for group,gid,bias,n in CASES:
        for start in range(0,min(n,args.limit or n),20):
            filename=f"chunk_{start:04d}.npz"
            dest=args.out/f"{group}_{start:04d}.csv"
            if dest.exists():
                continue
            raw=root/"results/main"/group/filename
            with np.load(root/"concise_revision/replays"/group/filename) as z:
                assert str(z["input_sha256"])==hashlib.sha256(raw.read_bytes()).hexdigest()
                assert str(z["version"])==identity
                chunk,events=z["data"],z["sent"]
            rows=[]
            for local,(fixed,sent) in enumerate(zip(chunk,events,strict=True)):
                i=start+local
                if args.limit and i>=args.limit:
                    break
                history=extract_history(replay,gid,i,bias,fixed,sent,search)
                nominal=np.square(fixed[WINDOW,:2]).sum(axis=1).mean()
                for eps in EPS:
                    for period in PERIODS:
                        for scheme in (("grid","bisect") if period in (128,32) else ("bisect",)):
                            r=evaluate(history,sent,fixed,period,eps,scheme)
                            rows.append(dict(group=group,index=i,nominal=nominal,**r))
            tmp=dest.with_suffix(".tmp")
            with tmp.open("w",newline="",encoding="utf8") as f:
                writer=csv.DictWriter(f,fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            tmp.replace(dest)
            if start%500==0:
                print(group,start,"seconds",round(perf_counter()-tick,1),flush=True)


if __name__=="__main__":
    main()
