"""Exclusive single-core sample of the online path (no physical process or offline scoring)."""
import argparse
import csv
from pathlib import Path
import sys
from time import perf_counter_ns
from run_path_a import DX, WINDOW, decision, load_search, np


def run(engine, frames, search, schedule):
    engine.queries = ()
    samples = []
    output = []
    valid = None
    d = None
    for frame in frames:
        begin = perf_counter_ns()
        t, sent, _, _ = frame
        nominal = engine.step(frame)[0]
        due = sent if schedule == "send" else (t+1)%int(schedule) == 0
        hold = False
        if due:
            engine.time = t
            candidate, levels = decision(engine, search, False, (.01,))
            level, _ = levels[.01]
            if level:
                n=len(engine.H)
                idx,lo,hi = (np.arange(n),np.full(n,-.35),np.full(n,.35)) if valid is None else valid
                q = engine.H[idx] @ candidate
                target = level*DX*abs(candidate).sum()
                lo,hi = lo.copy(),hi.copy()
                pos,neg = q>0,q<0
                lo[pos] = np.maximum(lo[pos],target/q[pos])
                hi[neg] = np.minimum(hi[neg],target/q[neg])
                kept = (pos|neg)&(lo<=hi)
                if kept.any():
                    valid = idx[kept],lo[kept],hi[kept]
                    d = candidate
                else:
                    hold = True
        estimate = nominal
        if valid is not None and not hold:
            idx,lo,hi=valid
            q = engine.H[idx]@d
            s = np.minimum(lo*q,hi*q).min()
            if s > 0:
                estimate = nominal-d*min(s/(d@d),1/abs(d).sum())
        ns=perf_counter_ns()-begin
        output.append(estimate)
        samples.append((bool(due),ns))
    return np.asarray(output),samples


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("formal","cache","chunks"):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    sys.path.insert(0,str(args.formal.resolve()/"concise_revision"))
    import replay
    search=load_search(args.cache)
    rows=[]
    for sched in ("128","32","16","send"):
        ms={False:[],True:[]}
        for group,gid,b in (("large_positive",1,.35),("large_negative",2,-.35)):
            with (args.chunks/f"{group}_0000.csv").open(encoding="utf8") as f:
                expected={int(r["index"]):float(r["mse"]) for r in csv.DictReader(f)
                          if r["epsilon"]=="0.01" and r["period"]==sched and r["scheme"]=="bisect"}
            for i in (25,*range(10)):
                frames,states=replay.generate(replay.SEED,gid,i,b,50,replay.PLANT)
                engine=replay.Receiver(replay.PLANT,replay.control)
                estimates,samples=run(engine,frames,search,sched)
                if i==25:
                    continue
                mse=np.square((estimates-states)[WINDOW]).sum(axis=1).mean()
                assert abs(mse-expected[i]) < 1e-13
                for due,ns in samples:
                    ms[due].append(ns/1e6)
        for due,values in ms.items():
            rows.append(dict(schedule=sched,epsilon=.01,step="update" if due else "ordinary",n=len(values),
                             mean_ms=np.mean(values),p95_ms=np.percentile(values,95),max_ms=max(values)))
    with Path(__file__).with_name("timing.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__=="__main__":
    main()
