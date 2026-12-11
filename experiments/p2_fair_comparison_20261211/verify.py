"""Validate paired identities, calibration and published figures' source data."""
from experiment import *
import argparse
import platform
import subprocess
import scipy

def verify():
    lock=json.loads((HERE/"LOCK.json").read_text())
    assert len({CONFIG[k] for k in ("dev_seed","confirm_seed","cal_seed")})==3
    per=rows(HERE/"PER_TRIAL.csv")
    methods=specs(lock["tuned"])
    physical={}
    for a in per:
        key=(a["group"],int(a["index"]))
        identity,names=physical.setdefault(key,(a["frame_sha256"],set()))
        assert identity==a["frame_sha256"] and a["method"] not in names
        names.add(a["method"])
        for h in ("w","f"):
            assert int(a[h+"_single"])==(float(a[h+"_min_delta"]) < -CONFIG["tol"])
            assert int(a[h+"_cumulative"])==(float(a[h+"_cum_delta"]) < -CONFIG["tol"])
            assert (int(a[h+"_active_steps"])>0)==(a[h+"_first"]!="")
        if a["group"]=="normal":
            assert abs(float(a["f_cum_delta"])+608*float(a["f_norm2_mean"]))<1e-12
    assert len(physical)==len({a for a,_ in physical.values()})==5000
    assert all(n==set(methods) for _,n in physical.values())
    assert list(map(lambda g:sum(key[0]==g for key in physical),CONFIG["groups"]))==CONFIG["confirm_n"]
    cal=rows(HERE/"CALIBRATION.csv")
    assert [int(r["index"]) for r in cal]==list(range(10000))
    peaks=np.array([float(r["continuous"]) for r in cal])
    for eps,rank in zip(CONFIG["risk"],CONFIG["threshold_ranks"]):
        assert np.sort(peaks)[rank-1]==lock["cuts"][str(eps)]
        assert sum(peaks>lock["cuts"][str(eps)])==10000-rank
    pairs={(r["group"],r["epsilon"],r["comparator"]):float(r["difference"]) for r in rows(HERE/"PAIRED_COMPARISONS.csv") if r["horizon"]=="w"}
    for r in rows(HERE/"OVERLAP.csv"):
        contribution=sum(float(r[k+"_contribution"]) for k in ("neither","point_only","sibc_only","both"))
        assert abs(contribution+pairs[r["group"],r["risk"],r["pc"]+"-"+r["risk"]])<1e-13
    curves=rows(HERE/"ACTIVATION.csv");summary=rows(HERE/"SUMMARY.csv")
    endpoints={(r["group"],r["method"]):int(r["n"]) for r in curves if r["t"]=="607"}
    assert len(curves)==608*len(methods)*5
    assert all(int(r["activated_n"])==endpoints[r["group"],r["method"]] for r in summary if r["horizon"]=="f")
    assert len(rows(HERE/"DISTRIBUTION.csv"))==len(per)
    return {"physical_trials":len(physical),"method_trial_rows":len(per),"bootstrap_rows":len(rows(HERE/"PAIRED_COMPARISONS.csv")),"calibration_trials":len(cal),"development_trials":len(rows(HERE/"DEVELOPMENT.csv"))//5,"historical_metrics":len(rows(HERE/"HISTORICAL_REPLAY.csv"))}

def sha(path):
    content=path.read_bytes()
    if path.suffix.lower() in (".py",".cpp",".csv",".md",".json",".txt"):
        content=content.replace(b"\r\n",b"\n")
    return hashlib.sha256(content).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--register",action="store_true")
    args=p.parse_args()
    checked=verify()
    # When registering, record the source baseline independently of manuscript changes.
    src=[STAGE/("manuscript_submission_final."+s) for s in ("md","pdf","docx")]
    src.extend(STAGE/"code"/s for s in ("prepare_submission_final.py","build_final_figures.py","build_submission_final.py","manuscript_submission_final.template.md"))
    src.extend(EVIDENCE/s for s in ("fixed_direction_final/path_a_rt0/run.py","fixed_direction_final/path_a/run_path_a.py","fixed_direction_final/path_a/projection.cpp","fixed_direction_final/path_a/build_native.py","sibc_upper_bound_20261211/sets.cpp","stage9_audit/glr.cpp","stage9_audit/audit.py","stage9_audit/build.py","stage9_audit/summarize.py","stage9_audit/report.py","stage9_audit/calibration_peaks.csv","stage9_audit/thresholds.json","fixed_direction_final/path_a_rt0/results/calibration.csv","fixed_direction_final/path_a_rt0/results/runs.csv","fixed_direction_final/path_a_rt0/results/observations.zip"))
    external=[FORMAL/s for s in ("simulate.py","augmented_filter.py","concise_revision/replay.py","concise_revision/double_sibc.py")]
    external += [FORMAL.parent/"submission_evidence/fast/method.py",FORMAL.parent/"config/plants.json"]
    snap={"worktree_inputs":{str(p.relative_to(ROOT).as_posix()):sha(p) for p in src},
          "formal_inputs_relative_to_formal":{os.path.relpath(p,FORMAL).replace(os.sep,"/"):sha(p) for p in external},
          "experiment":{p.name:sha(p) for p in sorted(HERE.iterdir()) if p.is_file() and p.name!="DATA_MANIFEST.json"}}
    path=HERE/"DATA_MANIFEST.json"
    if args.register:
        manifest=dict(start_commit="bc965b02b7545f8d134fbed907c6791a3566fd93",branch="paper2-tenpage-sibc-review",
                      formal_commit="e9eda19ab2c9e7ee140641587336d860e54256c2",formal_path=str(FORMAL),runtime=[sys.version,platform.platform(),np.__version__,scipy.__version__],
                      cpu="Intel Core Ultra 9 285H, 16 logical CPUs",build="MSVC /O2 /fp:precise, C++17",hash_rule="SHA-256, LF-normalized text, binary files verbatim",
                      data="PER_TRIAL.frame_sha256 hashes the 608 rows [t,event,center,payload_or_zero] then the two state columns as little-endian float64. Seeds, group IDs (ordered from zero) and indices regenerate complete histories.",
                      seeds={k:CONFIG[k] for k in ("dev_seed","confirm_seed","cal_seed","bootstrap_seed")},checks=checked,hashes=snap)
        path.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf8")
    else:
        assert json.loads(path.read_text())["hashes"]==snap
    print(checked)
if __name__=="__main__":main()
