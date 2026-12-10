"""Replay frozen receiver records; no plant simulation or baseline estimation experiment."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","scipy==1.18.1"]
# ///
import os
for var in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS"):
    os.environ[var]="1"
import csv
import hashlib
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
from time import perf_counter_ns
import numpy as np

OUT=Path(__file__).resolve().parents[1]/"submission_evidence/fi_final"
CASES=(("normal",0.,3000),("large_positive",.35,500),("large_negative",-.35,500),
       ("medium_positive",.25,500),("medium_negative",-.25,500))
SEED=202612103202
WIN=slice(50,562)
# Import only the registered likelihood grid and continuous scalar search.
source=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(source.parent.parent/"submission_evidence/fast"))
from method import Fast, GUARD, log_trigger
plant=json.loads((source.parent.parent/"config/plants.json").read_text())["plants"]["industrial_two_tank"]
def control(t):
    return np.array([.15 if t%120<60 else .08,.05])

def correction(H, intervals, direction, valid):
    if not valid or not intervals or direction is None:
        return np.zeros(2),0.
    keys=np.fromiter(intervals,dtype=int)
    boxes=np.asarray(list(intervals.values()))
    q=H[keys]@direction
    s=np.minimum(boxes[:,0]*q,boxes[:,1]*q).min()
    if s<=0:
        return np.zeros(2),0.
    norm2=direction@direction
    step=min(s/norm2,1/abs(direction).sum())
    return step*direction, step*(2*s-step*norm2)

class Receiver(Fast):
    """Reuse the grid proposal and piecewise-concave search, not the old action path."""
    def __init__(self, plant, control, period=128):
        super().__init__(model=plant, control=control)
        self.direction = None
        self.queries = tuple(range(period-1,512,period))

    def step(self, frame):
        t, sent, center, payload = frame
        variance = self.P[0, 0] + self.R
        silent_variance = variance + 1 / self.Z
        gain = self.P[:, 0] / (variance if sent else silent_variance)
        update = np.eye(2)
        update[:, 0] -= gain
        transition = update @ self.A
        self.P = self.A @ (update @ self.P) @ self.A.T + self.Q
        self.P = (self.P + self.P.T) / 2
        offset = center - self.prior[0]
        residual = payload - self.prior[0] if sent else offset
        self.monitor = self.prior + gain * residual
        self.prior = self.A @ self.monitor + self.B @ self.control(t)
        if sent:
            self.H = np.vstack((self.H, [0., 0.]))
            self.linear = np.append(self.linear, 0.)
            self.curvature = np.append(self.curvature, 0.)
            self.marks = np.append(self.marks, payload-center)
            self.log_den = np.append(self.log_den, log_trigger(payload-center, self.Z))
        predicted = self.H @ self.A.T
        eta = predicted[:, 0]
        reference_shift = -self.reference * (eta[0] if eta.size else 0.)
        if sent:
            reference_shift += self.reference
            log_ratio = ((residual * reference_shift - reference_shift**2 / 2) / variance
                         + log_trigger(payload-center-self.reference, self.Z) - self.log_den[-1])
            self.linear += (1-eta) * residual / variance
            self.curvature += (1-eta)**2 / variance
        else:
            log_ratio = (offset * reference_shift - reference_shift**2 / 2) / silent_variance
            self.linear -= offset * eta / silent_variance
            self.curvature += eta**2 / silent_variance
        self.log_mass = np.logaddexp(self.log_mass, -math.log((t+1)*(t+2))) + log_ratio
        self.H = predicted @ update.T
        if sent:
            self.H += gain

        levels = []
        if t in self.queries:
            direction, witness = self.propose()
            cutoff = math.log(self.confidence) + np.logaddexp(
                -math.log(t+2), np.logaddexp.reduce(self.log_mass)-math.log(self.reference.size))
            if direction is not None and cutoff > GUARD:
                for level in self.levels:
                    target = level * np.abs(direction).sum()
                    try:
                        passed = self.certify(direction, target, cutoff, witness)
                    except (ValueError, ArithmeticError, RuntimeError):
                        passed = False
                    if not passed:
                        break
                    old = self.intervals
                    if old is None:
                        old = dict.fromkeys(range(len(self.H)), self.prior_interval)
                    kept = {}
                    coefficients = self.H @ direction
                    for k, (low, high) in old.items():
                        q = coefficients[k]
                        if q > 0:
                            low = max(low, target/q)
                        elif q < 0:
                            high = min(high, target/q)
                        else:
                            continue
                        if low <= high:
                            kept[k] = (low, high)
                    self.intervals = kept
                    self.direction = direction.copy()
                    levels.append(level)
        if self.direction is not None and not levels:
            self.direction = np.linalg.solve(transition.T,self.direction)
        valid = bool(levels) or t not in self.queries
        action, lower = correction(self.H,self.intervals,self.direction,valid)
        return self.monitor, action, lower, gain, transition, levels, valid

def observations(gid,index,errors,sent,bias):
    """Recover innovations directly from stored nominal errors and registered noise streams."""
    physical,trigger,phase=[np.random.default_rng(c) for c in np.random.SeedSequence([SEED,gid,index]).spawn(3)]
    prior0=-.5*physical.normal(size=2)
    draws=physical.normal(size=(608,3))
    A=np.asarray(plant["A"],float)
    prior_error=np.vstack((prior0,errors[:-1]@A.T-.05*draws[:-1,1:]))
    clean=np.sqrt(.02)*draws[:,0]-prior_error[:,0]
    offset=np.r_[0.,.011628232298833967*.999999999*(2*phase.random(607)-1)]
    np.testing.assert_array_equal(sent,trigger.random(608)>np.exp(-(clean-offset)**2))
    return offset, clean+bias*(np.arange(608)>=50), prior_error

def simulate(gid,idx,trace,sent,queries,period):
    group,bias,_=CASES[gid]
    nominal_error=trace[:,:2]
    offsets,values,prior_error=observations(gid,idx,nominal_error,sent,bias)
    rx=Receiver(plant,control,period)
    delta=np.zeros(2)
    history=np.zeros((608,5))
    frames=[]
    qref={q["t"]:q for q in queries}
    for t,event in enumerate(sent):
        center=rx.prior[0]+offsets[t]
        payload=rx.prior[0]+values[t] if event else None
        frame=(t,event,center,payload)
        m,a,lb,K,F,levels,valid=rx.step(frame)
        if period==128 and t in qref:
            ref=qref[t]
            assert list(levels)==ref["accepted"]
            if levels:
                np.testing.assert_array_equal(rx.direction,ref["direction"])
                assert set(rx.intervals)==set(map(int,ref["intervals"]))
                np.testing.assert_allclose(list(rx.intervals.values()),list(ref["intervals"].values()),atol=1e-12,rtol=0)
        delta=F@delta+(K*bias if event and t>=50 else 0.)
        applied=m-(m-a)
        gain=2*delta@applied-applied@applied
        e=nominal_error[t]
        history[t]=(*applied,gain,lb,(e-applied)@(e-applied))
        if gid in (1,2) and idx<11 and period==128:
            frames.append(frame)
        reproduced=prior_error[t]+K*(values[t] if event else offsets[t])
        if np.max(abs(e-reproduced))>1e-12:
            raise ValueError("Nominal error differs from archive")
    nom=np.square(nominal_error).sum(axis=1)
    active=history[:,:2].any(axis=1)
    steps=np.flatnonzero(active[WIN])
    window=history[WIN,4]
    gains=history[WIN,2]
    first=int(steps[0]) if steps.size else None
    row=(group,idx,period,"FI",nom[WIN].mean(),window.mean(),int(active.any()),len(steps),
         first if first is not None else "",int(gains.min() < -1e-10),int(gains.sum() < -1e-10))
    if gid==1 and idx==0 and period==128:
        np.testing.assert_array_less(history[:,3]-history[:,2],np.full(608,1e-12))
        np.savetxt(OUT/"first.csv",np.column_stack((np.arange(608),sent,nominal_error,nominal_error-history[:,:2],
                   history[:,:2],history[:,2],history[:,3])),delimiter=",",comments="",fmt="%.17g",
                   header="t,sent,eM1,eM2,eR1,eR2,a1,a2,delta_risk,lower")
    return row,history[:,4],frames

def chunk(job):
    gid,start=job
    group,bias,n=CASES[gid]
    path=source/"replays"/group/f"chunk_{start:04}.npz"
    with np.load(path) as arc:
        trace,sent=arc["data"],arc["sent"]
        qs=json.loads(str(arc["queries"]))
        original=source.parent/"results/main"/group/path.name
        assert str(arc["input_sha256"])==hashlib.sha256(original.read_bytes()).hexdigest()
    all_rows=[]
    total=np.zeros(608)
    for j,(data,events,queries) in enumerate(zip(trace,sent,qs,strict=True)):
        idx=start+j
        rows, curve, _ = simulate(gid, idx, data, events, queries, 128)
        all_rows.append(rows)
        total += curve
    return group,all_rows,total

def timing():
    results=[]
    for gid in (1,2):
        group=CASES[gid][0]
        with np.load(source/"replays"/group/"chunk_0000.npz") as arc:
            traces,events,queries=arc["data"],arc["sent"],json.loads(str(arc["queries"]))
        for idx in [10,*range(10)]:
            _,_,frames=simulate(gid,idx,traces[idx],events[idx],queries[idx],128)
            rx=Receiver(plant,control,128)
            for frame in frames:
                tick=perf_counter_ns()
                m,a,*_=rx.step(frame)
                output=m-a
                ns=perf_counter_ns()-tick
                if idx!=10:
                    results.append((group,idx,frame[0],"FI",int(frame[0] in rx.queries),ns))
    write("timing.csv","group,index,t,method,update,ns",results)

def write(file,header,rows):
    with (OUT/file).open("w",encoding="utf8",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(header.split(","))
        writer.writerows(rows)

if __name__=="__main__":
    if "--timing" in sys.argv:
        timing()
    else:
        jobs=[(g,i) for g,(_,_,n) in enumerate(CASES) for i in range(0,n,20)]
        rows=[]
        curves={case:np.zeros(608) for case,_,_ in CASES}
        with ProcessPoolExecutor(12) as pool:
            for group,block,total in pool.map(chunk,jobs):
                rows.extend(block)
                curves[group]+=total
        write("runs.csv","group,index,period,method,nom,mse,full,steps,wait,single,cumulative",rows)
        for case in ("large_positive","large_negative"):
            write(case+".csv","t,FI",enumerate(curves[case]/500))
