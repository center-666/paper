"""Freeze and verify the formal trial's implementation and input hashes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREFIX = "reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/"
SOURCES = [PREFIX + name for name in ("FORMAL_EXPERIMENT_PROTOCOL.md", "formal_method.py", "interval_guard.py",
           "simulate.py", "augmented_filter.py", "formal_experiment.py", "calibrate_pc.py", "register_formal.py",
           "results/calibration_summary.json")]
SOURCES += [
    "reviews/paper2_stage8_deepening/config/plants.json",
    "reviews/paper2_stage8_deepening/code/experiment.py",
    "reviews/paper2_stage8_deepening/code/signed_certify.py",
    "reviews/paper2_stage6_vector_correction_20261122/exact_linear.py",
    "reviews/paper2_stage6_vector_correction_20261122/vector_record.py",
    "reviews/paper2_stage6_vector_correction_20261122/projection.py",
    "reviews/paper2_stage6_vector_correction_20261122/pilot_v2.py",
    "reviews/paper2_stage4_certified_correction_20261122/interval_arithmetic.py",
    "reviews/paper2_stage5_certification_acceleration_20261122/strong_concavity.py",
    "reviews/paper2_stage7_confirmation/code/engine.py",
    "reviews/paper2_stage7_confirmation/code/common.py",
    "reviews/paper2_stage7_fixed_amplitude_20261122/fixed_amplitude.py",
    "reviews/paper2_stage7_fixed_amplitude_20261122/direction_cache_corrected.py",
    "reviews/paper2_stage8_deepening/submission_evidence/fast/method.py",
]


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def verify():
    registration = json.loads((HERE / "registration.json").read_text(encoding="utf-8"))
    for name, expected in registration["source_sha256"].items():
        actual = digest(ROOT / name)
        if actual != expected:
            raise ValueError(f"Frozen source changed: {name}")
    return registration


def main():
    path = HERE / "registration.json"
    if path.exists():
        raise FileExistsError("Formal registration already exists")
    registration = {"baseline": "16240c66b4cd5dab52f1a96bfd78ac70bb97b8a9",
                    "calibration_registration": "26b9c5f6", "main_seed": 202612103202,
                    "main_counts": {"normal": 3000, "large_positive": 500, "large_negative": 500,
                                    "medium_positive": 500, "medium_negative": 500,
                                    "weak_positive": 200, "weak_negative": 200},
                    "versions": {"python": "3.15", "numpy": "2.5.5", "scipy": "1.18.1", "python-flint": "0.9.0"},
                    "hash_rule": "SHA-256 of UTF-8 text normalized from CRLF to LF",
                    "source_sha256": {name: digest(ROOT / name) for name in SOURCES}}
    path.write_text(json.dumps(registration, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Frozen {len(SOURCES)} inputs in {path}")


if __name__ == "__main__":
    main()
