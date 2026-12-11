"""Check continuous PC adaptation, subset identities and complete paired populations."""
from run_experiments import *
from scipy.optimize import brentq
import ast
import subprocess
import re

def continuous_reference(r):
    best=0.
    for k in range(len(r.H)):
        marks=r.marks[k:]
        cuts=sorted(set([-.35,.35,*marks[(marks>-.35)&(marks<.35)]]))
        def value(b):
            q=marks-b
            if (q==0).any():return -np.inf
            return float(r.linear[k]*b-.5*r.curvature[k]*b*b+
                np.log(-np.expm1(-.5*r.Z*q*q)).sum()-r.log_den[k:].sum())
        def slope(b):
            x=marks-b
            with np.errstate(over="ignore",divide="ignore"):
                return float(r.linear[k]-r.curvature[k]*b-(r.Z*x/np.expm1(.5*r.Z*x*x)).sum())
        for l,h in zip(cuts,cuts[1:]):
            candidates=[l,h]
            left=np.nextafter(l,h);right=np.nextafter(h,l)
            a,b=slope(left),slope(right)
            if a>0 and b<0:
                candidates.append(brentq(slope,left,right,xtol=1e-14))
            for x in candidates:best=max(best,value(x))
    return best

def kernel_check():
    setup()
    records=[]
    for gid in range(5):
        common_state=None
        for z in CFG["Z"]:
            frames,x=generate(CFG["sensitivity_confirm_seed"],gid,0,z)
            if common_state is None:common_state=x
            np.testing.assert_array_equal(x,common_state)
            times,stats=prefix(frames,z)
            receiver=frozen.replay.Receiver(plant(z),frozen.replay.control)
            receiver.queries=()
            error=0.;idx=0
            for f in frames:
                receiver.step(f)
                if f[1]:
                    ref=continuous_reference(receiver)
                    error=max(error,abs(ref-stats[idx,3]))
                    idx+=1
            assert error<1e-9,(gid,z,error)
            records.append(dict(group=GROUPS[gid],Z=z,packet_prefixes=idx,max_log_glr_error=error))
    write(HERE/"CONTINUOUS_CHECK.csv",records)

def verify():
    main=rows(BASE/"PER_TRIAL.csv")
    run=rows(HERE/"SENSITIVITY_PER_TRIAL.csv")
    identities={}
    methods={"NOM","AF","PC-0.001","PC-0.01","SIBC-0.001","SIBC-0.01"}
    for r in run:
        key=(int(r["Z"]),r["group"],int(r["index"]))
        identity,seen=identities.setdefault(key,(r["frame_sha256"],set()))
        assert identity==r["frame_sha256"] and r["method"] not in seen
        seen.add(r["method"])
        for h in ("w","f"):
            assert int(r[h+"_single"])==int(float(r[h+"_min_delta"])<-CFG["tolerance"])
            assert int(r[h+"_cumulative"])==int(float(r[h+"_cum_delta"])<-CFG["tolerance"])
            assert (r[h+"_first"]!="")==(int(r[h+"_active_steps"])>0)
    assert len(identities)==2700
    assert all(m==methods for _,m in identities.values())
    for z in CFG["Z"]:
        assert [sum(key[:2]==(z,g) for key in identities) for g in GROUPS]==CFG["sensitivity_group_n"]
    cal=rows(HERE/"SENSITIVITY_CALIBRATION.csv")
    cuts=json.loads((HERE/"SENSITIVITY_LOCK.json").read_text())["cuts"]
    for z in CFG["Z"]:
        a=[r for r in cal if int(r["Z"])==z]
        assert sorted(int(r["index"]) for r in a)==list(range(10000))
        v=np.sort([float(r["peak"]) for r in a])
        for eps in CFG["risk"]:assert cuts[str(z)][str(eps)]==v[int(np.ceil((1-eps)*len(v)))-1]
    subset=rows(HERE/"CALIBRATION_SUBSETS.csv")
    with np.load(HERE/"SUBSET_INDICES.npz") as arc:
        offset,indices=arc["offsets"],arc["indices"]
        original=rows(BASE/"CALIBRATION.csv")
        for i in range(500):
            ids=indices[offset[i]:offset[i+1]]
            for j in (2*i,2*i+1):
                row=subset[j]
                assert len(ids)==int(row["n"]) and len(np.unique(ids))==len(ids)
                assert hashlib.sha256(ids.astype("<u2").tobytes()).hexdigest()==row["subset_hash"]
                values=sorted(float(original[k]["continuous"]) for k in ids)
                assert values[int(row["rank"])-1]==float(row["threshold"])
            if i%5:
                prev=indices[offset[i-1]:offset[i]]
                np.testing.assert_array_equal(prev,ids[:len(prev)])
    scale=rows(HERE/"CALIBRATION_SIZE_RESULTS.csv")
    gold={(r["group"],r["method"],r["horizon"]):r for r in rows(BASE/"SUMMARY.csv")}
    for r in scale:
        if int(r["n"])!=10000:continue
        old=gold[r["group"],"PC-MC-"+r["risk"],r["horizon"]]
        assert abs(float(r["mse"])-float(old["mse"]))<1e-12
        assert int(r["single_n"])==int(old["single_n"])
        assert int(r["cumulative_n"])==int(old["cumulative_n"])
        assert int(r["activated_n"])==int(old["activated_n"])
    assert len(scale)==100*5*2*5*2
    selected=lambda name:name in ("NOM","AF-original") or name.startswith(("PC-MC-","SIBC-"))
    expected=[r for r in rows(BASE/"SUMMARY.csv") if selected(r["method"])]
    assert rows(HERE/"MAIN_PRECISION_RISK.csv")==expected
    expected=[r for r in rows(BASE/"COST.csv") if selected(r["method"])]
    assert rows(HERE/"MAIN_COST.csv")==expected
    selected_trials=[r for r in main if selected(r["method"])]
    loss=rows(HERE/"LOSS_PER_TRIAL.csv")
    assert len(loss)==2*len(selected_trials)==60000
    source={(r["group"],r["index"],r["method"]):r for r in selected_trials}
    for r in loss:
        original=source[r["group"],r["index"],r["method"]]
        h=r["horizon"]
        assert float(r["mse"])==float(original[h+"_mse"])
        assert float(r["negative_mass"])==float(original[h+"_negative_mass"])
        assert float(r["max_single_loss"])==float(original[h+"_max_loss"])
        assert float(r["net_loss"])==max(0.,-float(original[h+"_cum_delta"]))
    assert set(CFG["Z"])=={1,2,4}
    assert len({CFG[k] for k in ("subset_seed","sensitivity_cal_seed","sensitivity_confirm_seed")})==3
    for p in HERE.glob("*.py"):ast.parse(p.read_text(encoding="utf8"),filename=str(p))
    for p in HERE.glob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)",p.read_text(encoding="utf8")):
            if "://" not in target:assert (p.parent/target).exists(),(p.name,target)
    print(json.dumps(dict(new_confirm_records=len(identities),new_calibration_records=len(cal),
                         subset_comparisons=len(scale),main_method_rows=len(main)),indent=2))
    return dict(new_confirm_records=len(identities),new_calibration_records=len(cal),subset_comparisons=len(scale))

def digest(path):
    content=path.read_bytes()
    if path.suffix in (".py",".cpp",".md",".json",".csv",".txt"):content=content.replace(b"\r\n",b"\n")
    return hashlib.sha256(content).hexdigest()

def manifest(register):
    source=[BASE/name for name in ("PER_TRIAL.csv","SUMMARY.csv","COST.csv","TIMING.csv","CALIBRATION.csv","AF_SELECTION.csv","PAIRED_COMPARISONS.csv","experiment.py","prefix.cpp","LOCK.json","PROTOCOL.md","CONFIGS.json")]
    source += [previous.EVIDENCE/name for name in ("fixed_direction_final/path_a/projection.cpp","fixed_direction_final/path_a/run_path_a.py","fixed_direction_final/path_a_rt0/run.py","stage9_audit/glr.cpp","sibc_upper_bound_20261211/sets.cpp","fast/method.py")]
    source += [previous.FORMAL/name for name in ("simulate.py","augmented_filter.py","concise_revision/replay.py","concise_revision/double_sibc.py")]
    source += [previous.FORMAL.parent/"submission_evidence/fast/method.py",previous.FORMAL.parent/"config/plants.json"]
    source += [previous.STAGE/("manuscript_submission_final."+ext) for ext in ("md","docx","pdf")]
    identity={"inputs":{os.path.relpath(p,previous.ROOT).replace(os.sep,"/"):digest(p) for p in source},
              "artifacts":{p.name:digest(p) for p in sorted(HERE.iterdir()) if p.is_file() and p.name!="DATA_MANIFEST.json"}}
    dest=HERE/"DATA_MANIFEST.json"
    if register:
        obj=dict(baseline_commit="210baf62",hash_rule="SHA256 LF-normalized text; binary unchanged",
                 seeds=CFG,identity=identity,scope="900 old dev; 10000 old calibration; 5000 old confirmation reused. New Z calibration 30000; new confirmation 2700. All seeds distinct by role.")
        dest.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf8")
    else:assert json.loads(dest.read_text())["identity"]==identity

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--kernel",action="store_true")
    parser.add_argument("--register",action="store_true")
    args=parser.parse_args()
    if args.kernel:kernel_check()
    verify()
    if not args.kernel or args.register:manifest(args.register)
