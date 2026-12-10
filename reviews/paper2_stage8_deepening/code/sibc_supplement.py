"""Paired secondary analyses of the frozen two-tank experiment. No main-table inputs are written."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","scipy==1.18.1"]
# ///
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "submission_evidence/sibc_review/data"
CASES = ("normal", "large_positive", "large_negative", "medium_positive", "medium_negative")
WIN = slice(50, 562)

def setup(source):
    sys.path.insert(0, str(source))
    import replay
    return replay

def change_period(job):
    source, index = job
    engine = setup(source)
    frames, truth = engine.generate(engine.SEED, 1, index, .35, 50, engine.PLANT)
    rows = []
    for period in (128, 64, 32):
        receiver = engine.Receiver(engine.PLANT, engine.control)
        receiver.queries = tuple(range(period-1, 512, period))
        delta = np.zeros(2)
        losses, active, risk = [], [], []
        for frame in frames[:562]:
            t, sent, _, _ = frame
            nominal, action, gain, transition, query = receiver.step(frame)
            if query and not query["accepted"] and not query["hold"]:
                assert not np.any(action), "Frozen skip produced a correction"
            delta = transition @ delta
            if sent and t >= 50:
                delta += gain * .35
            if t >= 50:
                err = nominal - truth[t]
                losses.append((err@err, (err-action)@(err-action)))
                active.append(np.any(action))
                risk.append(2*delta@action-action@action)
        nominal, mse = np.mean(losses, axis=0)
        wait = np.flatnonzero(active)
        if period == 128:
            file = source/"replays"/"large_positive"/f"chunk_{index//20*20:04}.npz"
            with np.load(file) as arc:
                ref = arc["data"][index%20, WIN]
            np.testing.assert_allclose(mse, np.square(ref[:,2:4]).sum(axis=1).mean(), atol=1e-14, rtol=0)
            np.testing.assert_array_equal(active, ref[:,4:6].any(axis=1))
        rows.append((index, period, nominal, mse, int(wait[0]) if len(wait) else "", int(min(risk)<-1e-10)))
    return rows

def inspect_block(job):
    source, case, start = job
    engine = setup(source)
    from augmented_filter import AugmentedBiasFilter
    formal = source.parent
    path = formal/"results/main"/case/f"chunk_{start:04}.npz"
    with np.load(path) as arc:
        records = json.loads(str(arc["records"]))
    audit = json.loads((formal/"results/action_audit"/case/path.with_suffix(".json").name).read_text())
    version = sha256((source/"double_sibc.py").read_bytes()+(source/"replay.py").read_bytes()).hexdigest()
    with np.load(source/"replays"/case/path.name) as archive:
        assert str(archive["input_sha256"]) == audit["input_sha256"] == sha256(path.read_bytes()).hexdigest()
        assert str(archive["version"]) == version
        paired = archive["data"]
        updates = json.loads(str(archive["queries"]))
    threshold = Decimal(str(json.loads((formal/"results/calibration_summary.json").read_text())["threshold"]))
    cfg = engine.PLANT
    rows = []
    for rec, trace, queries, check in zip(records, paired, updates, audit["records"], strict=True):
        idx, bias, onset = rec["index"], rec["bias"], rec["onset"]
        skipped = [q for q in queries if not q["accepted"] and not q["hold"]]
        assert all(not q["intervals"] and not trace[q["t"],4:6].any() for q in skipped)
        obs = trace[WIN]
        actions = np.flatnonzero(obs[:,4:6].any(axis=1))
        post = np.square(obs[actions[0]:,:4]).mean(axis=0) if len(actions) else None
        frames, states = engine.generate(rec["seed"],rec["group_id"],idx,bias,onset,cfg)
        A,B,Q,P = (np.array(cfg[k],float) for k in ("A","B","Q","P0"))
        C = np.array([1.,0.])
        R, Z = float(cfg["R"][0][0]), float(cfg["Z"])
        af = AugmentedBiasFilter(A,B,C,Q,R,P,Z)
        prior, clean_prior, point = np.zeros((3,2))
        responses = np.empty((0,2))
        amplitude = 0.
        logs = {q["time"]:q for q in rec["query_log"]}
        risks, losses = [], []
        for t, sent, center, payload in frames[:562]:
            gain = P[:,0]/(P[0,0]+R+(0 if sent else 1/Z))
            update = np.eye(2)-np.outer(gain,C)
            transition = update@A
            P = A@(update@P)@A.T+Q
            P = (P+P.T)/2
            value = payload if sent else center
            nominal = prior+gain*(value-prior[0])
            clean = clean_prior+gain*(value-(bias if sent and t>=onset else 0.)-clean_prior[0])
            control = engine.control(t)
            prior, clean_prior = A@nominal+B@control, A@clean+B@control
            responses = responses@transition.T
            if sent:
                responses = np.vstack((responses+gain,gain))
            point = transition@point+(gain*amplitude if sent else 0.)
            if t in logs:
                q = logs[t]
                if Decimal(q["score"]) > threshold:
                    amplitude = float(q["amplitude"])
                    point = responses[q["onset"]]*amplitude
                else:
                    amplitude = 0.
                    point = np.zeros(2)
            point /= max(1.,abs(point).sum())
            a_af = nominal-af.step(sent,center,payload,control)
            a_af /= max(1.,abs(a_af).sum())
            if t>=50:
                delta = nominal-clean
                risks.append([2*delta@a-a@a for a in (point,a_af)])
                errors = nominal-states[t]-np.array([point,a_af])
                losses.append(np.square(errors).sum(axis=1))
        risks = np.array(risks)
        for j,method in enumerate(("PC-window","Augmented")):
            frozen = check["metrics"][method]
            np.testing.assert_allclose(risks[:,j].sum(), frozen["conditional_sum_512"], atol=1e-9, rtol=0)
            assert (risks[:,j]<-1e-10).sum()==frozen["negative_risk_steps_512"]
            np.testing.assert_allclose(np.mean(losses,axis=0)[j],frozen["window_loss"],atol=1e-12,rtol=0)
        rows.append((case,idx,*np.maximum(0.,-risks.min(axis=0)),
                     *(("", "") if post is None else (post[:2].sum(),post[2:].sum())),len(skipped)))
    return rows

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Frozen concise_revision checkout with replay caches and registered results")
    parser.add_argument("mode",choices=("period","risk"))
    parser.add_argument("--workers",type=int,default=8)
    args=parser.parse_args()
    source=args.source.resolve()
    if args.mode=="period":
        jobs=[(source,i) for i in range(200)]
        fn=change_period
        header=("index","period","nominal","sibc","delay","increased")
    else:
        jobs=[(source,case,i) for case in CASES for i in range(0,3000 if case=="normal" else 500,20)]
        fn=inspect_block
        header=("group","index","pc_peak","af_peak","post_nominal","post_sibc","skips")
    with ProcessPoolExecutor(args.workers) as pool:
        rows=[row for block in pool.map(fn,jobs) for row in block]
    with (OUT/("supplement_"+args.mode+".csv")).open("w",encoding="utf8",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)

if __name__=="__main__":
    main()
