"""Verify provenance, stage identities and publication statistics."""
import argparse
import ast
import csv
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEXT = {".csv", ".md", ".cpp", ".py", ".json", ".txt", ".jsonl", ".gitignore"}
EXCLUDE = {"cache", "__pycache__"}


def digest(path):
    data = path.read_bytes()
    if path.suffix in TEXT or path.name == ".gitignore":
        data = data.replace(b"\r\n",b"\n")
    return hashlib.sha256(data).hexdigest()


def read(name):
    with (HERE/name).open(encoding="utf8",newline="") as stream:
        return list(csv.DictReader(stream))


def write_once(name, value):
    with (HERE/name).open("x",encoding="utf8",newline="\n") as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2)
        stream.write("\n")


def verify_tables():
    coverage = read("COVERAGE_AUDIT.csv")
    assert len(coverage)==10000
    assert len({(r["group"],r["index"],r["epsilon"]) for r in coverage})==10000
    assert len({r["frame_sha256"] for r in coverage})==5000
    total_accepts = sum(int(r["accepted_search"]) for r in coverage)
    assert total_accepts==61373
    counts = Counter((r["epsilon"],r["group"]=="normal") for r in coverage if int(r["like_query_fail"]))
    assert counts=={("0.001",True):2,("0.01",True):11,("0.01",False):7}
    assert sum(int(r["future_query_fail"])>0 for r in coverage)==1
    assert not any(int(r["action_when_interval_excluded"]) for r in coverage if r["group"]!="normal")
    for data,n in (("STEP_ABLATION_PER_TRIAL.csv",80000),("ACTIVATION_RISK_TIMING.csv",20000),
                   ("ORACLE_GAP_DECOMPOSITION.csv",20000),("REFERENCE_ALIGNED_RESULTS.csv",5040),
                   ("RANDOM_ONSET.csv",2400),("WIDE_PRIOR_PAIRED.csv",1000)):
        rows=read(data)
        assert len(rows)==n,(data,len(rows))
    for row in read("STEP_ABLATION_PER_TRIAL.csv"):
        if row["method"] in ("SIBC","rho_0.5") and row["min_covered_gain_margin"]:
            assert float(row["min_covered_gain_margin"])>=-1e-12,row
        if row["method"]=="PE" and row["group"]!="normal":
            assert float(row["common_negative_mass_increase"])==0.0,row
    numeric=json.loads((HERE/"NUMERIC_AUDIT_STATUS.json").read_text())
    assert numeric["selected"]==177 and numeric["segments"]==32610
    assert numeric["wrong_acceptances"]==numeric["unresolved"]==0
    assert numeric["minimum_margin_against_native_cut"]>0.
    assert len(read("NUMERIC_CHECKS.csv"))==numeric["segments"]
    for path in HERE.glob("*.md"):
        for link in re.findall(r"\]\(([^)]+)\)",path.read_text(encoding="utf8")):
            if not link.startswith(("http", "#")):
                target = HERE/link.split("#",1)[0]
                assert target.is_file() or target in (HERE/"RUN_IDENTITY.json", HERE/"DELIVERY_SHA256.json"), (path.name,link)
    for path in HERE.glob("*.py"):
        ast.parse(path.read_text(encoding="utf8"),filename=str(path))
    return dict(formal_paths=5000, formal_accepted_tests=total_accepts, audited_accepted_tests=177,
                audit_segments=numeric["segments"], reference_development_paths=420, random_onset_paths=400)


def source_identity(checks):
    import numpy
    import scipy
    primary=ROOT/"experiments/p2_fair_comparison_20261211"
    final=ROOT/"experiments/p2_final_baselines_20261212"
    old=ROOT/"experiments/p2_reference_history_step_20261212"
    preserved = {
        "experiments/p2_fair_comparison_20261211/DATA_MANIFEST.json": digest(primary/"DATA_MANIFEST.json"),
        "experiments/p2_final_baselines_20261212/DATA_MANIFEST.json": digest(final/"DATA_MANIFEST.json"),
        "experiments/p2_reference_history_step_20261212/REFERENCE_RUN_MANIFEST.json": digest(old/"REFERENCE_RUN_MANIFEST.json"),
    }
    for name, expected in preserved.items():
        before = subprocess.check_output(["git","show",f"4d3c7286:{name}"],cwd=ROOT)
        assert hashlib.sha256(before.replace(b"\r\n",b"\n")).hexdigest()==expected,name
    published = {
        "experiment": "4d3c72868bbb0d597038611f894c384420226643",
        "formal_statistics": "1cf0b84e",
        "formal_replay": "210baf62",
        "frozen_source": "e9eda19ab2c9e7ee140641587336d860e54256c2",
    }
    frozen = json.loads((HERE/"cache/source_identity.json").read_text())
    config=json.loads((primary/"CONFIGS.json").read_text())
    cuts=json.loads((primary/"LOCK.json").read_text())["cuts"]
    plant=json.loads((HERE/"frozen_source/reviews/paper2_stage8_deepening/config/plants.json").read_text())["plants"]["industrial_two_tank"]
    plant["quantization_half_width"]=0.
    keys = ("PER_TRIAL.csv","LOCK.json","CALIBRATION.csv","CONFIGS.json")
    file_hashes = {(primary/name).relative_to(ROOT).as_posix():digest(primary/name) for name in keys}
    for name in ("LOSS_PER_TRIAL.csv","MAIN_COST.csv","MAIN_PRECISION_RISK.csv","SENSITIVITY_SUMMARY.csv","CALIBRATION_SIZE_SUMMARY.csv"):
        file_hashes[(final/name).relative_to(ROOT).as_posix()] = digest(final/name)
    return dict(commits=published, frozen_sources=frozen, source_manifests_sha256=preserved,
                raw_inputs_sha256=file_hashes, model=plant, experiment_config=config, cuts=cuts,
                checks=checks,
                environment=dict(python=platform.python_version(), platform=platform.platform(),numpy=numpy.__version__,
                                 scipy=scipy.__version__,mpmath="1.4.1",matplotlib="3.11.2",
                                 cpu="Intel Core Ultra 9 285H", native="MSVC /O2 /fp:precise", numerical_threads=1),
                identity_note="LF-normalized SHA-256 for text. Prior manifests were checked read-only. Source archives preserve their verification identity independently of later Git commits.")


def make_delivery():
    paths = sorted(path for path in HERE.rglob("*") if path.is_file()
                   and not EXCLUDE.intersection(path.relative_to(HERE).parts) and path.name!="DELIVERY_SHA256.json")
    return {path.relative_to(HERE).as_posix():digest(path) for path in paths}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register",action="store_true")
    args=parser.parse_args()
    checks=verify_tables()
    if args.register:
        if not (HERE/"RUN_IDENTITY.json").exists():
            write_once("RUN_IDENTITY.json", source_identity(checks))
        write_once("DELIVERY_SHA256.json", make_delivery())
    run=json.loads((HERE/"RUN_IDENTITY.json").read_text(encoding="utf8"))
    for name,expected in (run["source_manifests_sha256"] | run["raw_inputs_sha256"]).items():
        assert digest(ROOT/name)==expected,name
    assert json.loads((HERE/"DELIVERY_SHA256.json").read_text(encoding="utf8"))==make_delivery()
    print(checks)


if __name__=="__main__":
    main()
