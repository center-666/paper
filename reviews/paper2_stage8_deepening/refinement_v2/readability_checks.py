"""Read-only checks against stored confirmation records and the registered input hashes."""
import hashlib
import json
from pathlib import Path
import numpy as np

def check(stage, final, previous, rows, stats, loss, trials):
    root=stage.parents[1]
    identity=json.loads((final/"DATA_MANIFEST.json").read_text())["identity"]
    for file in [previous/"PER_TRIAL.csv",previous/"ACTIVATION.csv",previous/"COST.csv",
                 previous/"LOCK.json",previous/"CONFIGS.json",previous/"AF_SELECTION.csv",
                 stage/"manuscript_submission_final.md",stage/"manuscript_submission_final.pdf",
                 final/"LOSS_PER_TRIAL.csv",final/"MAIN_PRECISION_RISK.csv",final/"MAIN_COST.csv",
                 final/"CALIBRATION_SIZE_SUMMARY.csv",final/"SENSITIVITY_SUMMARY.csv",final/"LOSS_SUMMARY.csv",final/"MAIN_PAIRED.csv",final/"COMMUNICATION_CHART.csv"]:
        data=file.read_bytes()
        digest=hashlib.sha256(data if file.suffix==".pdf" else data.replace(b"\r\n",b"\n")).hexdigest()
        expected=(identity["artifacts"].get(file.name) if file.parent==final
                  else identity["inputs"].get(file.relative_to(root).as_posix()))
        if expected is not None:
            assert expected==digest,file
    index={(r["group"],r["index"],r["method"]):r for r in trials}
    assert len(index)==len(trials)
    for r in loss:
        t=index[r["group"],r["index"],r["method"]];h=r["horizon"]
        for field,original in [("mse","mse"),("cumulative_delta","cum_delta"),("single","single"),("cumulative","cumulative"),("max_single_loss","max_loss")]:
            assert float(r[field])==float(t[h+"_"+original])
    for (g,m,h),stat in stats.items():
        batch=[r for r in trials if r["group"]==g and r["method"]==m]
        assert {int(r["index"]) for r in batch}==set(range(int(stat["N"])))
        assert abs(np.mean([float(r[h+"_mse"]) for r in batch])-float(stat["mse"]))<1e-12
        assert sum(bool(r[h+"_first"]) for r in batch)==int(stat["activated_n"])
    example=np.genfromtxt(stage/"submission_evidence/packet_rt0_final/first.csv",delimiter=",",names=True)
    reference=rows(previous/"HISTORICAL_REPLAY.csv")
    for method,prefix in [("NOM","eM"),("S01","eR")]:
        err=(example[prefix+"1"]**2+example[prefix+"2"]**2)[50:562].mean()
        gold=next(r for r in reference if r["group"]=="large_positive" and r["index"]=="0" and r["method"]==method)
        assert abs(err-float(gold["replayed"]))<1e-12

    # Cross-check published loss magnitudes and comparator-minus-SIBC paired means.
    for r in rows(final/"LOSS_SUMMARY.csv"):
        stat=stats[r["group"],r["method"],r["horizon"]]
        assert int(r["single_n"])==int(stat["single_n"])
        assert abs(float(r["max_single_loss_max"])-float(stat["max_loss"]))<1e-12
    for r in rows(final/"MAIN_PAIRED.csv"):
        h=r["horizon"]; g=r["group"]
        diff=float(stats[g,r["comparator"],h]["mse"])-float(stats[g,"SIBC-"+r["epsilon"],h]["mse"])
        assert abs(diff-float(r["difference"]))<1e-12
