# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5"]
# ///
"""Read-only summary of frozen 2000 s experiments. No simulator import."""
from pathlib import Path
from collections import defaultdict
import csv, gzip, json, hashlib
import numpy as np

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"hlust_submission_20261213"
DATA=HERE/"data"
TRACES=OLD/"experiment_2000/results"
with gzip.open(DATA/"per_trial.csv.gz","rt",encoding="utf8") as stream:
    rows=list(csv.DictReader(stream))
groups=defaultdict(list)
for r in rows: groups[int(r["Z"]),r["group"],r["method"]].append(r)
normal=[]
for z in (2,4):
    for method,label in (("NOM","NOM"),("PC","PC (99%)"),("PC_strict","PC (99.95%)"),("AF","AF"),("SIBC","SIBC")):
        rr=groups[z,"fixed0",method]
        assert len(rr)==10000
        normal.append(dict(Z=z,method=method,label=label,n=len(rr),
            nonzero=sum(int(r["active"]) for r in rr),
            window_mse=float(np.mean([float(r["mse"]) for r in rr])),
            maximum_loss=max(float(r["peak"]) for r in rr)))
# Only fixed1 (+0.35) full traces have been archived, for both trigger settings.
bound=[]
for z in (2,4):
    n=negative=bound_bad=0
    minimum_margin=float("inf")
    manifest=hashlib.sha256()
    for path in sorted(TRACES.glob(f"example_Z{z}_*.npz")):
        with np.load(path) as a: trace=a["trace"]
        assert trace.shape==(2000,20)
        action=trace[:,9:11]
        delta=trace[:,5:7]
        gain=((2*delta-action)*action).sum(axis=1)
        lower=np.square(action).sum(axis=1)
        margin=gain-lower
        n+=1
        negative+=int(gain.min() < -1e-10)
        bound_bad+=int(margin.min() < -1e-10)
        minimum_margin=min(minimum_margin,float(margin.min()))
        manifest.update(path.name.encode()); manifest.update(trace.tobytes())
    assert n==2000
    bound.append(dict(Z=z,bias=.35,n=n,samples=n*2000,
                      negative_improvement=negative,below_theorem_bound=bound_bad,
                      minimum_margin=minimum_margin,trace_manifest_sha256=manifest.hexdigest()))
failure=[]
for r in rows:
    if r["method"]=="SIBC" and r["group"].startswith("random") and int(r["preactive"]):
        assert int(r["full_single"])
        loss=float(r["peak"])
        bad=int(r["full_harm_steps"])
        # Count records use a strict comparison at -1e-10. The rest may
        # contribute up to 1e-10 per instant to total negative improvement.
        failure.append(dict(Z=int(r["Z"]),group=r["group"],index=int(r["index"]),
             maximum_loss=loss,negative_instants=bad,
             cumulative_negative_improvement=None,
             cumulative_negative_improvement_upper_bound=bad*loss+(2000-bad)*1e-10,
             duration_of_above_tolerance_negative_loss_s=bad))
assert len(failure)==5
raw=np.load(next(TRACES.glob("random_*.npz")))
assert set(raw.files)=={"rows","curves","count"}
assert "Lcum" not in rows[0] and "cumulative_negative_improvement" not in rows[0]
result=dict(normal=normal,bound_checks=bound,false_start_costs=failure,
    evidence_gaps=[
        "Full-time traces exist for +0.35 only. The theorem lower bound was checked for 2000 simulations per trigger, not all 8000 fixed-onset or 6000 random-onset simulations.",
        "The five random-onset false starts have peak/count metrics but no archived cumulative negative improvement. Its upper bound is computed from peak and above-tolerance count, with a 1e-10 remainder bound."
    ],source_hash=hashlib.sha256((DATA/"per_trial.csv.gz").read_bytes()).hexdigest())
(DATA/"archive_audit.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps(result,ensure_ascii=False,indent=2))
