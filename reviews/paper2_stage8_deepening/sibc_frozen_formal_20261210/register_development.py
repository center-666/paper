"""Freeze the separately seeded SIBC bisection development and timing design."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCES = [
    "reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/FORMAL_EXPERIMENT_PROTOCOL.md",
    "reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/registration.json",
    "reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/development_bisection.py",
    "reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/formal_experiment.py",
    "reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/formal_method.py",
    "reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/interval_guard.py",
    "reviews/paper2_stage8_deepening/sibc_frozen_formal_20261210/simulate.py",
    "reviews/paper2_stage8_deepening/code/experiment.py",
    "reviews/paper2_stage8_deepening/code/signed_certify.py",
    "reviews/paper2_stage7_confirmation/code/engine.py",
]


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main():
    output = HERE / "development_bisection_registration.json"
    if output.exists():
        raise FileExistsError(f"Already registered: {output}")
    data = {
        "protocol": "sibc_fixed_direction_bisection_development_v1",
        "formal_registration_sha256": sha(HERE / "registration.json"),
        "development_seed": 202612103210,
        "groups": {name: {"group_id": group_id, "bias": bias, "count": 20}
                   for name, group_id, bias in (("large_positive", 1, .35),
                       ("large_negative", 2, -.35), ("medium_positive", 3, .25),
                       ("medium_negative", 4, -.25))},
        "methods": ["three_level_default", "three_level_plus_at_most_four_bisections"],
        "paired_public_history": "same SeedSequence([seed, group_id, index]) and same generated public history for each method pair",
        "sample_size": {"per_stratum": 20, "total_paired_trajectories": 80},
        "adoption_gate": {
            "paired_window_MSE_difference_bisection_minus_grid_t_95_upper_below_zero": True,
            "relative_mean_window_MSE_gain_at_least": .005,
            "activation_episode_fraction_not_reduced": True,
            "unresolved_episode_count_not_increased": True,
            "no_coverage_or_interval_failures": True,
            "separate_exclusive_timing_query_P95_at_most_seconds": 1.0,
            "decision": "all conditions required; otherwise keep three-level grid as default",
        },
        "source_sha256": {name: sha(ROOT / name) for name in SOURCES},
        "runtime": {"python": "3.15.2", "numpy": "2.5.5", "scipy": "1.18.1", "python-flint": "0.9.0"},
    }
    output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"registered {len(SOURCES)} sources: {output}")


if __name__ == "__main__":
    main()
