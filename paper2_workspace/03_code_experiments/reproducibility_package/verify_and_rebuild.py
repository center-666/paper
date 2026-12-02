"""Verify registered paper assets and optionally rebuild reports in temp copies."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[3]
PACKAGE = Path(__file__).resolve().parent
MANIFEST = PACKAGE / "package_manifest.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_manifest() -> int:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    failures = []
    for entry in data["entries"]:
        path = ROOT / Path(entry["path"])
        if not path.is_file():
            failures.append(f"missing {entry['path']}")
        elif path.stat().st_size != entry["size_bytes"]:
            failures.append(f"size mismatch {entry['path']}")
        elif digest(path) != entry["sha256"]:
            failures.append(f"SHA-256 mismatch {entry['path']}")
    if failures:
        raise RuntimeError("\n".join(failures))
    print(f"manifest: {data['entry_count']} files verified")
    return data["entry_count"]


def verify_submission_links() -> None:
    manuscript = ROOT / "reviews/paper2_stage8_deepening/manuscript_submission_v12.md"
    text = manuscript.read_text(encoding="utf-8")
    images = re.findall(r"!\[\]\(([^)]+)\)", text)
    missing = [name for name in images if not (manuscript.parent / name).is_file()]
    if missing:
        raise RuntimeError(f"missing manuscript image assets: {missing}")
    tables = re.findall(r"^\*\*Table ([12])", text, re.MULTILINE)
    if tables != ["1", "2"]:
        raise RuntimeError(f"expected manuscript tables 1 and 2, found {tables}")
    final_manuscript = ROOT / "reviews/paper2_stage8_deepening/manuscript_submission_final.md"
    final_text = final_manuscript.read_text(encoding="utf-8")
    final_images = re.findall(r"!\[\]\(([^)]+)\)", final_text)
    final_missing = [name for name in final_images if not (final_manuscript.parent / name).is_file()]
    if final_missing:
        raise RuntimeError(f"missing final manuscript image assets: {final_missing}")
    final_tables = re.findall(r"^\*\*Table ([12])", final_text, re.MULTILINE)
    if final_tables != ["1", "2"]:
        raise RuntimeError(f"expected final manuscript tables 1 and 2, found {final_tables}")
    counts = {
        "two_tank_main": len(list((manuscript.parent / "results/confirmation").glob("*.json"))),
        "two_tank_transition": len(list((manuscript.parent / "supplement/results/transition").glob("*.json"))),
        "v2_confirmation": len(list((ROOT / "reviews/paper2_stage7_confirmation/results/confirmation").glob("*.json"))),
    }
    expected = {"two_tank_main": 92, "two_tank_transition": 24, "v2_confirmation": 130}
    if counts != expected:
        raise RuntimeError(f"registered record counts differ: {counts}, expected {expected}")
    print(f"v12 manuscript: {len(images)} assets and tables {tables}; final manuscript: {len(final_images)} assets and tables {final_tables}")
    print("frozen cohorts:", json.dumps(counts, ensure_ascii=False))


def verify_large_sample() -> None:
    task = ROOT / "reviews/paper2_stage8_deepening/large_sample_6000"
    registration_path = task / "registration.json"
    registration = json.loads(registration_path.read_text(encoding="utf-8"))
    expected_hash = hashlib.sha256(registration_path.read_bytes()).hexdigest()
    source_mismatches = []
    for relative, expected in registration["inputs_sha256"].items():
        source = ROOT / "reviews" / Path(relative)
        normalized_hash = hashlib.sha256(source.read_bytes().replace(b"\r\n", b"\n")).hexdigest() if source.is_file() else None
        if normalized_hash != expected:
            source_mismatches.append(relative)
    audit = json.loads((task / "results/batch_audit.json").read_text(encoding="utf-8"))
    summary = json.loads((task / "results/batch_summary.json").read_text(encoding="utf-8"))
    if audit["registration_sha256"] != expected_hash or summary["registration_sha256"] != expected_hash:
        raise RuntimeError("large-sample summary/audit registration hash mismatch")
    expected = {
        "calibration_scores.csv": registration["calibration"]["normal_trajectories"],
        "two_tank_runs.csv": sum(row["count"] for row in registration["two_tank"].values()),
        "weak_v2_runs.csv": sum(row["count"] for row in registration["weakly_unstable"].values()),
    }
    checked = {}
    for filename, count in expected.items():
        with (task / "results" / filename).open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if len(rows) != count:
            raise RuntimeError(f"{filename}: expected {count} registered rows, found {len(rows)}")
        if filename.endswith("_runs.csv") and len({row["id"] for row in rows}) != count:
            raise RuntimeError(f"{filename}: trajectory IDs are not unique")
        checked[filename] = count
    if summary["total_independent_simulations"] != sum(expected.values()):
        raise RuntimeError("large-sample total differs from registered data")
    misses = audit["certificate_coverage_misses"]
    violations = audit["certificate_risk_violations"]
    print("large-sample batch:", json.dumps({
        "rows": checked,
        "registration_sha256": expected_hash,
        "coverage_misses": misses,
        "risk_violations": violations,
        "registered_source_mismatches": source_mismatches,
    }, ensure_ascii=False))

    timing_registration = task / "timing_registration.json"
    timing_csv = task / "results/fi_online_timing.csv"
    timing_summary = task / "results/fi_online_timing.json"
    if timing_registration.is_file() and timing_csv.is_file() and timing_summary.is_file():
        design = json.loads(timing_registration.read_text(encoding="utf-8"))
        report = json.loads(timing_summary.read_text(encoding="utf-8"))
        if design["source_registration_sha256"] != expected_hash:
            raise RuntimeError("FI timing design does not match the 6,000-run registration")
        if report["source_registration_sha256"] != expected_hash:
            raise RuntimeError("FI timing summary does not match the 6,000-run registration")
        with timing_csv.open(encoding="utf-8", newline="") as stream:
            timing_rows = list(csv.DictReader(stream))
        identities = {(row["case"], row["group"], int(row["index"])) for row in timing_rows}
        expected_ids = {
            (case, group, index)
            for case in design["episodes_per_system"]
            for group, spec in design[case].items()
            for index in range(*spec["index_range"])
        }
        if len(timing_rows) != len(expected_ids) or identities != expected_ids:
            raise RuntimeError("FI timing records do not match the registered trajectory IDs")
        print(f"FI timing extension: {len(identities)} registered rows verified")
    else:
        print("FI timing extension: registered code/design present, results pending")


def copy_task(source: Path, destination: Path, ignore: set[str] | None = None) -> None:
    shutil.copytree(source, destination, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(*(ignore or set())))


def compare_outputs(source: Path, rebuilt: Path, relatives: list[str], label: str) -> int:
    checked = 0
    for relative in relatives:
        original = source / relative
        generated = rebuilt / relative
        if not original.is_file() or not generated.is_file():
            raise FileNotFoundError(f"{label}: expected output missing: {relative}")
        if original.suffix.lower() in {".csv", ".md", ".json", ".tex"}:
            original_payload = original.read_text(encoding="utf-8-sig").replace("\r\n", "\n").encode("utf-8")
            generated_payload = generated.read_text(encoding="utf-8-sig").replace("\r\n", "\n").encode("utf-8")
        else:
            original_payload = original.read_bytes()
            generated_payload = generated.read_bytes()
        if original_payload != generated_payload:
            raise AssertionError(f"{label}: rebuilt output differs: {relative}")
        checked += 1
    print(f"{label}: {checked} rebuilt files match archive")
    return checked


def run_stage_rebuild(task_relative: str, companions: tuple[str, ...], script: str,
                      outputs: list[str], temporary_root: Path, label: str) -> int:
    source = ROOT / task_relative
    clone_root = temporary_root / "reviews"
    clone_root.mkdir(exist_ok=True)
    for relative in (task_relative, *companions):
        src = ROOT / relative
        dst = temporary_root / relative
        dst.parent.mkdir(parents=True, exist_ok=True)
        copy_task(src, dst, {"__pycache__", "_pdfcheck", "_pdfcheck_v3_final", "_review_v3", "_v3_render"})
    cloned = temporary_root / task_relative
    command = [sys.executable, "-B", str(cloned / script)]
    subprocess.run(command, cwd=cloned / Path(script).parent, check=True)
    return compare_outputs(source, cloned, outputs, label)


def run_robustness_rebuild(temporary_root: Path) -> int:
    original = ROOT / "reviews/paper2_stage8_deepening/robustness_exploration"
    cloned = temporary_root / "robustness_exploration"
    copy_task(original, cloned, {"__pycache__", "verification_runs", "stable_replay_*"})

    sys.path.insert(0, str(original))
    try:
        replay = importlib.import_module("replay_registered")
        bundle = importlib.import_module("rebuild_report_bundle")
        replay.REPO = ROOT
        replay.ROOT = original
        bundle.ROOT = cloned
        bundle.main()
    finally:
        sys.path.remove(str(original))
        for name in ("replay_registered", "rebuild_report_bundle"):
            sys.modules.pop(name, None)

    return compare_outputs(original, cloned, [
        "robustness_report.md", "quantization_summary.csv", "drift_summary.csv",
        "model_mismatch_summary.csv", "trajectory_metrics.csv",
        "incremental_comparisons.csv", "report_manifest.json",
    ], "robustness")


def rebuild_all() -> None:
    totals = 0
    with tempfile.TemporaryDirectory(prefix="paper2-v12-rebuild-") as temporary:
        temp = Path(temporary)
        totals += run_stage_rebuild(
            "reviews/paper2_stage8_deepening",
            ("reviews/paper2_stage6_vector_correction_20261122",
             "reviews/paper2_stage7_fixed_amplitude_20261122",
             "reviews/paper2_stage7_confirmation",
             "reviews/paper2_stage4_certified_correction_20261122",
             "reviews/paper2_stage5_certification_acceleration_20261122"),
            "code/rebuild.py",
            ["reports/acceptance.md", "reports/paired_trajectories.csv",
             "reports/tables/performance.tex", "reports/tables/timing.tex", "reports/audit.json"],
            temp, "two-tank",
        )
        cloned_stage8 = temp / "reviews/paper2_stage8_deepening"
        subprocess.run(
            [sys.executable, "-B", str(cloned_stage8 / "code/run.py"), "confirmation"],
            cwd=cloned_stage8 / "code", check=True,
        )
        subprocess.run(
            [sys.executable, "-B", str(temp / "reviews/paper2_stage7_confirmation/code/run.py"), "confirmation"],
            cwd=temp / "reviews/paper2_stage7_confirmation/code", check=True,
        )
        print("registered confirmation inputs and result identities verified")

        for script, output in (("check.py", "wp1_checks.json"),
                               ("check_signed.py", "signed_checks.json")):
            subprocess.run([sys.executable, "-B", str(cloned_stage8 / "code" / script)],
                           cwd=cloned_stage8 / "code", check=True, stdout=subprocess.DEVNULL)
            rebuilt = cloned_stage8 / "results" / output
            archived = ROOT / "reviews/paper2_stage8_deepening/results" / output
            if rebuilt.read_bytes() != archived.read_bytes():
                raise AssertionError(f"theory/implementation check differs from archive: {output}")
        print("exact linear-response and signed-mirror checks match archive")

        subprocess.run(
            [sys.executable, "-B", str(cloned_stage8 / "code/build_v12_figures.py")],
            cwd=cloned_stage8 / "code", check=True,
        )
        figure_files = [f"submission_evidence/v12_figures/{stem}.png"
                        for stem in ("architecture", "two_tank_dynamics", "separation_bounds", "decay_2panel")]
        totals += compare_outputs(
            ROOT / "reviews/paper2_stage8_deepening",
            cloned_stage8,
            figure_files,
            "v12 figures",
        )
        for stem in ("architecture", "two_tank_dynamics", "separation_bounds", "decay_2panel"):
            pdf = cloned_stage8 / f"submission_evidence/v12_figures/{stem}.pdf"
            if not pdf.is_file() or not pdf.read_bytes().startswith(b"%PDF"):
                raise AssertionError(f"v12 figure builder did not produce a readable PDF: {stem}")
        print("v12 figures: all four vector PDFs were generated")
        subprocess.run(
            [sys.executable, "-B", str(cloned_stage8 / "supplement/code/rebuild.py")],
            cwd=cloned_stage8 / "supplement/code", check=True,
        )
        totals += compare_outputs(
            ROOT / "reviews/paper2_stage8_deepening/supplement",
            cloned_stage8 / "supplement",
            ["reports/acceptance.md", "reports/audit.json", "reports/method_summary.csv",
             "reports/paired_comparisons.csv", "reports/paired_trajectories.csv",
             "reports/transmission_rate.csv", "reports/tables/supplement.tex"],
            "two-tank supplement",
        )
        totals += run_stage_rebuild(
            "reviews/paper2_stage7_confirmation",
            ("reviews/paper2_stage6_vector_correction_20261122",
             "reviews/paper2_stage7_fixed_amplitude_20261122",
             "reviews/paper2_stage4_certified_correction_20261122",
             "reviews/paper2_stage5_certification_acceleration_20261122"),
            "code/rebuild.py",
            ["reports/acceptance.md", "reports/decision.json", "reports/method_by_case.csv",
             "reports/paired_comparisons.csv", "reports/query_cost.csv", "reports/query_outcomes.csv"],
            temp, "V2",
        )
        totals += run_robustness_rebuild(temp)
    print(f"all archived report rebuilds match ({totals} files)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild", action="store_true", help="rebuild reports in temporary copies")
    args = parser.parse_args()
    verify_manifest()
    verify_submission_links()
    verify_large_sample()
    if args.rebuild:
        rebuild_all()


if __name__ == "__main__":
    main()
