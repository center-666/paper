"""Create a relative-path SHA-256 manifest for the v12 reproducibility inputs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
PACKAGE = Path(__file__).resolve().parent


def add(files: dict[str, str], category: str, pattern: str) -> None:
    for path in sorted(ROOT.glob(pattern)):
        if path.is_file() and "__pycache__" not in path.parts:
            files[path.relative_to(ROOT).as_posix()] = category


def main() -> None:
    files: dict[str, str] = {}

    # Current manuscript and its exact cited assets.
    for path in (
        "reviews/paper2_stage8_deepening/manuscript_submission_v12.md",
        "reviews/paper2_stage8_deepening/manuscript_submission_v12.docx",
        "reviews/paper2_stage8_deepening/manuscript_submission_v12.pdf",
    ):
        add(files, "manuscript", path)
    add(files, "manuscript_figure", "reviews/paper2_stage8_deepening/submission_evidence/v12_figures/*")

    # Current large-sample submission and the complete registered 6,000-run batch.
    for path in (
        "reviews/paper2_stage8_deepening/manuscript_submission_final.md",
        "reviews/paper2_stage8_deepening/manuscript_submission_final.docx",
        "reviews/paper2_stage8_deepening/manuscript_submission_final.pdf",
        "reviews/paper2_stage8_deepening/final_audit.md",
        "reviews/paper2_stage8_deepening/code/prepare_submission_final.py",
        "reviews/paper2_stage8_deepening/code/build_final_figures.py",
        "reviews/paper2_stage8_deepening/code/build_submission_final.py",
        "reviews/paper2_stage8_deepening/submission_evidence/fast/method.py",
        "reviews/paper2_stage8_deepening/large_sample_6000/registration.json",
        "reviews/paper2_stage8_deepening/large_sample_6000/run_large_sample.py",
    ):
        add(files, "current_final_submission_or_6000_run", path)
    for pattern in (
        "reviews/paper2_stage8_deepening/submission_evidence/final_figures/*",
        "reviews/paper2_stage8_deepening/large_sample_6000/*.py",
        "reviews/paper2_stage8_deepening/large_sample_6000/*.json",
        "reviews/paper2_stage8_deepening/large_sample_6000/results/*.json",
        "reviews/paper2_stage8_deepening/large_sample_6000/results/*.csv",
    ):
        add(files, "current_final_submission_or_6000_run", pattern)

    # Two-tank main and supplement experiments.
    for path in (
        "reviews/paper2_stage8_deepening/registration.json",
        "reviews/paper2_stage8_deepening/config/plants.json",
        "reviews/paper2_stage8_deepening/config/confirmation_protocol.json",
        "reviews/paper2_stage8_deepening/code/experiment.py",
        "reviews/paper2_stage8_deepening/code/models.py",
        "reviews/paper2_stage8_deepening/code/propagation.py",
        "reviews/paper2_stage8_deepening/code/signed_certify.py",
        "reviews/paper2_stage8_deepening/code/run.py",
        "reviews/paper2_stage8_deepening/code/rebuild.py",
        "reviews/paper2_stage8_deepening/code/check.py",
        "reviews/paper2_stage8_deepening/code/check_signed.py",
        "reviews/paper2_stage8_deepening/code/build_v12_figures.py",
        "reviews/paper2_stage8_deepening/code/check_submission_v12.py",
        "reviews/paper2_stage8_deepening/results/calibration.json",
        "reviews/paper2_stage8_deepening/results/development_ladder.json",
        "reviews/paper2_stage8_deepening/results/development_weak.json",
        "reviews/paper2_stage8_deepening/results/signed_checks.json",
        "reviews/paper2_stage8_deepening/results/wp1_checks.json",
        "reviews/paper2_stage8_deepening/results/timing.json",
        "reviews/paper2_stage8_deepening/large_sample_6000/timing_registration.json",
        "reviews/paper2_stage8_deepening/large_sample_6000/runtime_benchmark.py",
        "reviews/paper2_stage8_deepening/reports/acceptance.md",
        "reviews/paper2_stage8_deepening/design.md",
        "reviews/paper2_stage8_deepening/final_audit.md",
        "reviews/paper2_stage8_deepening/reports/paired_trajectories.csv",
        "reviews/paper2_stage8_deepening/reports/tables/performance.tex",
        "reviews/paper2_stage8_deepening/reports/tables/timing.tex",
        "reviews/paper2_stage8_deepening/supplement/registration.json",
        "reviews/paper2_stage8_deepening/supplement/code/extend.py",
        "reviews/paper2_stage8_deepening/supplement/code/rebuild.py",
        "reviews/paper2_stage8_deepening/supplement/reports/acceptance.md",
        "reviews/paper2_stage8_deepening/supplement/reports/paired_trajectories.csv",
        "reviews/paper2_stage8_deepening/supplement/reports/audit.json",
        "reviews/paper2_stage8_deepening/supplement/reports/method_summary.csv",
        "reviews/paper2_stage8_deepening/supplement/reports/paired_comparisons.csv",
        "reviews/paper2_stage8_deepening/supplement/reports/transmission_rate.csv",
        "reviews/paper2_stage8_deepening/supplement/reports/tables/supplement.tex",
    ):
        add(files, "two_tank_source_or_report", path)
    for pattern in (
        "reviews/paper2_stage8_deepening/code/*.py",
        "reviews/paper2_stage8_deepening/supplement/code/*.py",
    ):
        add(files, "two_tank_experiment_code", pattern)
    add(files, "two_tank_confirmation", "reviews/paper2_stage8_deepening/results/confirmation/*.json")
    add(files, "two_tank_transition", "reviews/paper2_stage8_deepening/supplement/results/transition/*.json")
    add(files, "two_tank_supplement_ladder", "reviews/paper2_stage8_deepening/supplement/results/ladder/*.json")

    # Weakly unstable V2 independent comparison.
    for path in (
        "reviews/paper2_stage7_confirmation/registration.json",
        "reviews/paper2_stage7_confirmation/code/engine.py",
        "reviews/paper2_stage7_confirmation/code/common.py",
        "reviews/paper2_stage7_confirmation/code/run.py",
        "reviews/paper2_stage7_confirmation/code/report.py",
        "reviews/paper2_stage7_confirmation/code/manuscript.py",
        "reviews/paper2_stage7_confirmation/code/rebuild.py",
        "reviews/paper2_stage7_confirmation/results/engineering_replay.json",
        "reviews/paper2_stage7_confirmation/reports/acceptance.md",
        "reviews/paper2_stage7_confirmation/reports/decision.json",
    ):
        add(files, "v2_source_or_report", path)
    add(files, "v2_experiment_code", "reviews/paper2_stage7_confirmation/code/*.py")
    add(files, "v2_protocol", "reviews/paper2_stage7_confirmation/config/*.json")
    add(files, "v2_registered_results", "reviews/paper2_stage7_confirmation/results/**/*.json")
    add(files, "v2_confirmation", "reviews/paper2_stage7_confirmation/results/confirmation/*.json")
    add(files, "v2_report_data", "reviews/paper2_stage7_confirmation/reports/*.csv")

    # Robustness diagnostics cited by the latest manuscript.
    robustness = "reviews/paper2_stage8_deepening/robustness_exploration/"
    for path in (
        "registration.json", "registration_v1.json", "registration_v2.json",
        "registration_v3.json", "stable_registration.json", "prefix_registration.json",
        "source_layout.json", "run_exploration.py", "replay_registered.py",
        "rebuild_report_bundle.py", "reproduce.py", "audit_drift.py",
        "drift_oracle_audit.json", "drift_summary.csv", "robustness_report.md",
        "report_manifest.json",
    ):
        add(files, "robustness_source_or_report", robustness + path)
    for folder in (
        "data/quantization/*.json", "data_v2/drift/*.json",
        "data_v3/model_mismatch/*.json", "data_v4/model_mismatch/*.json",
        "stable_data/*.json",
    ):
        add(files, "robustness_registered_records", robustness + folder)
    for pattern in ("*.py", "*.json", "*.csv", "*.md", "figures/*.png"):
        add(files, "robustness_reproduction_asset", robustness + "**/" + pattern)
    add(files, "robustness_figure", robustness + "figures/fig_*.png")

    # Theory assets and the sources that implement the proof interfaces.
    for path in (
        "reviews/paper2_ercr_final_20261124/p1_theory_unification.md",
        "reviews/paper2_ercr_final_20261124/p1_proof_audit.json",
        "reviews/paper2_stage6_vector_correction_20261122/01_vector_kernel_and_pollution.md",
        "reviews/paper2_stage6_vector_correction_20261122/02_uniform_forgetting.md",
        "reviews/paper2_stage6_vector_correction_20261122/03_projection_and_directional_certificate.md",
        "reviews/paper2_stage6_vector_correction_20261122/04_functional_sets_and_measurement_dimension.md",
        "reviews/paper2_stage6_vector_correction_20261122/05_directional_algorithm_and_pilot.md",
        "reviews/paper2_stage6_vector_correction_20261122/06_novelty_and_claim_boundary.md",
        "reviews/paper2_stage6_vector_correction_20261122/07_pilot_results.md",
        "reviews/paper2_stage6_vector_correction_20261122/08_certificate_transport_information_loss.md",
        "reviews/paper2_stage6_vector_correction_20261122/model.json",
        "reviews/paper2_stage7_fixed_amplitude_20261122/01_fixed_parameter_theory.md",
        "reviews/paper2_stage7_fixed_amplitude_20261122/02_algorithm_and_validation.md",
        "reviews/paper2_stage6_vector_correction_20261122/exact_linear.py",
        "reviews/paper2_stage6_vector_correction_20261122/vector_record.py",
        "reviews/paper2_stage6_vector_correction_20261122/projection.py",
        "reviews/paper2_stage7_fixed_amplitude_20261122/fixed_amplitude.py",
        "reviews/paper2_stage4_certified_correction_20261122/certificate.py",
        "reviews/paper2_stage4_certified_correction_20261122/interval_arithmetic.py",
        "reviews/paper2_stage5_certification_acceleration_20261122/strong_concavity.py",
    ):
        add(files, "theory_or_proof_code", path)
    for pattern in (
        "reviews/paper2_stage6_vector_correction_20261122/*.py",
        "reviews/paper2_stage7_fixed_amplitude_20261122/*.py",
        "reviews/paper2_stage4_certified_correction_20261122/*.py",
        "reviews/paper2_stage5_certification_acceleration_20261122/*.py",
    ):
        add(files, "theory_implementation_code", pattern)

    entries = []
    for relative, category in sorted(files.items()):
        path = ROOT / Path(relative)
        if not path.is_file():
            raise FileNotFoundError(path)
        payload = path.read_bytes()
        entries.append({
            "path": relative,
            "category": category,
            "size_bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        })

    manifest = {
        "schema": 1,
        "basis": "reviews/paper2_stage8_deepening/manuscript_submission_v12.md",
        "hash": "SHA-256 over exact checked-out bytes",
        "entry_count": len(entries),
        "entries": entries,
    }
    (PACKAGE / "package_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote {manifest['entry_count']} entries")


if __name__ == "__main__":
    main()
