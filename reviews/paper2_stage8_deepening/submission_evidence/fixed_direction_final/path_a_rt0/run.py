"""Zero-offset check. Run from a new output directory; never replace frozen results."""
import os
for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "path_a"))
import run_path_a as pa
from time_receiver import run as timed_run

CAL_SEED = 202612103201
METHODS = ("NOM", "PC", "AF", "S001", "S01")
W = pa.WINDOW


def setup(formal, cache):
    global replay, plant, search, AF, log_trigger
    sys.path.insert(0, str(formal / "concise_revision"))
    import replay
    from augmented_filter import AugmentedBiasFilter as AF
    from method import log_trigger
    plant = {**replay.PLANT, "quantization_half_width": 0.0}
    search = pa.load_search(cache)


def grid_max(r):
    b = r.grid[:, None]
    marks = log_trigger(r.marks-b, r.Z)-r.log_den
    score = b*r.linear - .5*b*b*r.curvature + np.cumsum(marks[:, ::-1], axis=1)[:, ::-1]
    j, k = np.unravel_index(score.argmax(), score.shape)
    return score[j, k], r.grid[j], k


def observations(frames):
    return [(t,c,z) for t,s,c,z in frames if s]


def save_packets(path, histories):
    # Run offsets + sent times encode all 608 indicators, including runs with no packets.
    # The common NOM recursion reconstructs each untransmitted reference value exactly.
    lengths = np.asarray([len(h) for h in histories])
    arr = np.asarray([row for h in histories for row in h]).reshape(-1,3)
    np.savez_compressed(path, offset=np.r_[0,lengths.cumsum()], t=arr[:,0].astype("uint16"),
                        center=arr[:,1], z=arr[:,2])


def calibrate(job):
    out, start = job
    rows, records = [], []
    for i in range(start, start+100):
        frames, _ = replay.generate(CAL_SEED, 0, i, 0., 50, plant)
        r = replay.Receiver(plant, replay.control)
        r.queries = ()
        peak = 0.
        for frame in frames:
            r.step(frame)
            if frame[1]:
                peak = max(peak, grid_max(r)[0])
        records.append(observations(frames))
        rows.append((i,peak))
    save_packets(out/"records"/f"cal_{start:05d}.npz",records)
    return rows


class Interval:
    def __init__(self):
        self.box = self.d = None

    def update(self, H, d, level):
        if not level:
            return True
        n = len(H)
        ids, lo, hi = (np.arange(n), np.full(n,-.35), np.full(n,.35)) if self.box is None else self.box
        q = H[ids] @ d
        target = level*pa.DX*abs(d).sum()
        pos, neg = q>0, q<0
        lo, hi = lo.copy(), hi.copy()
        lo[pos] = np.maximum(lo[pos], target/q[pos])
        hi[neg] = np.minimum(hi[neg], target/q[neg])
        keep = (pos|neg) & (lo<=hi)
        if not keep.any():
            return False
        self.box = ids[keep], lo[keep], hi[keep]
        self.d = d
        return True

    def action(self,H):
        if self.box is None:
            return np.zeros(2), 0.
        ids,lo,hi = self.box
        q = H[ids] @ self.d
        s = np.minimum(lo*q,hi*q).min()
        l = min(max(0., s/(self.d@self.d)),1/abs(self.d).sum())
        return l*self.d, 2*l*s-l*l*(self.d@self.d)


def clipped(v):
    return v/max(1.,abs(v).sum())


def evaluate(job):
    out, group, gid, b, start, threshold = job
    rows, records = [], []
    for i in range(start,start+20):
        frames,x = replay.generate(replay.SEED,gid,i,b,50,plant)
        r = replay.Receiver(plant,replay.control)
        r.queries = ()
        af = AF(r.A,r.B,[1,0],r.Q,r.R,r.P.copy(),r.Z)
        boxes = [Interval(),Interval()]
        point = np.zeros(2)
        bias = np.zeros(2)
        acts = np.zeros((608,5,2))
        lower = np.zeros((608,2))
        delta = np.zeros((608,5))
        nominal = np.empty_like(x)
        sent = np.array([f[1] for f in frames])
        for frame in frames:
            t,event,c,z = frame
            prior = r.prior
            if abs(c-prior[0])>2e-14:
                raise ArithmeticError("Nonzero trigger offset")
            if not event and i==0:
                P = r.P
                K0 = P[:,0]/(P[0,0]+r.R+1/r.Z)
                Pnext = r.A @ (P-np.outer(K0,P[0])) @ r.A.T + r.Q
            nom,_,K,F,_ = r.step(frame)
            if not event and i==0:
                np.testing.assert_allclose(nom,prior,atol=2e-14,rtol=0)
                np.testing.assert_allclose(r.P,Pnext,atol=2e-14,rtol=0)
            nominal[t] = nom
            bias = F@bias + (b*K if event and t>=50 else 0.)
            point = F@point
            allow = [True, True]
            if event:
                score,amp,k = grid_max(r)
                point = amp*r.H[k] if score>threshold else np.zeros(2)
                r.time=t
                d,levels=pa.decision(r,search,i==0)
                allow=[box.update(r.H,d,levels[e][0]) for box,e in zip(boxes,pa.EPS)]
            point = clipped(point)
            acts[t,1] = point
            acts[t,2] = clipped(nom-af.step(event,c,z,replay.control(t)))
            for n,box in enumerate(boxes):
                if allow[n]:
                    acts[t,3+n],lower[t,n] = box.action(r.H)
            # Output displacement measured on the published estimate.
            acts[t] = nom-(nom-acts[t])
            delta[t] = ((2*bias-acts[t])*acts[t]).sum(axis=1)
        assert not af.numerical_failures
        mse = np.square(nominal[:,None,:]-acts-x[:,None,:]).sum(axis=2)[W].mean(axis=0)
        active = acts.any(axis=2)
        if b>0 and gid==1 and i==0:
            np.savetxt(out/"example.csv",np.column_stack((np.arange(608),sent,acts[:,4],delta[:,4],lower[:,1])),
                       header="t,sent,a1,a2,delta,lower",delimiter=",",comments="",fmt="%.17g")
        records.append(observations(frames))
        for m,name in enumerate(METHODS):
            win = np.flatnonzero(active[W,m])
            g = delta[W,m]
            rows.append(dict(group=group,index=i,method=name,sent=int(sent.sum()),mse=mse[m],
                             active=int(bool(win.size)),full=int(active[:,m].any()),single=int(g.min() < -1e-10),
                             cumulative=int(g.sum() < -1e-10),peak=max(0.,-g.min()),wait=int(win[0]) if win.size else ""))
    save_packets(out/"records"/f"{group}_{start:04d}.npz",records)
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("formal",type=Path)
    p.add_argument("cache",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--workers",type=int,default=10)
    args=p.parse_args()
    formal,cache,out=[k.resolve() for k in (args.formal,args.cache,args.out)]
    out.mkdir(parents=True,exist_ok=False)
    (out/"records").mkdir()
    with ProcessPoolExecutor(args.workers,initializer=setup,initargs=(formal,cache)) as pool:
        rows=[r for block in pool.map(calibrate,[(out,i) for i in range(0,10000,100)]) for r in block]
        assert [i for i,s in rows]==list(range(10000))
        threshold=sorted(s for i,s in rows)[9989]
        np.savetxt(out/"calibration.csv",rows,header="index,peak",delimiter=",",comments="",fmt=("%d","%.17g"))
        print("rt0 PC threshold",threshold,flush=True)
        jobs=[(out,g,gid,b,i,threshold) for g,gid,b,n in pa.CASES for i in range(0,n,20)]
        with (out/"runs.csv").open("w",newline="") as f:
            writer=None
            for k,block in enumerate(pool.map(evaluate,jobs)):
                if writer is None:
                    writer=csv.DictWriter(f,fieldnames=list(block[0]))
                    writer.writeheader()
                writer.writerows(block)
                if (k+1)%50==0:
                    print("formal blocks",k+1,"/250",flush=True)
    setup(formal,cache)
    with (out/"runs.csv").open() as f:
        expected={(r["group"],int(r["index"])):float(r["mse"]) for r in csv.DictReader(f) if r["method"]=="S01"}
    times=[[],[]]
    for g,gid,b,n in pa.CASES[1:3]:
        for i in (25,*range(10)):
            frames,x=replay.generate(replay.SEED,gid,i,b,50,plant)
            est,steps=timed_run(replay.Receiver(plant,replay.control),frames,search,"send")
            assert abs(np.square((est-x)[W]).sum(axis=1).mean()-expected[g,i])<1e-13
            if i!=25:
                for event,ns in steps:
                    times[int(event)].append(ns*1e-6)
    (out/"timing.json").write_text(json.dumps([dict(kind=k,n=len(v),mean_ms=np.mean(v)) for k,v in zip(("no_packet","packet"),times)],indent=2))
    print("complete",flush=True)


if __name__=="__main__":
    main()
