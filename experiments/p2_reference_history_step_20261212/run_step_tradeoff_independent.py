"""Evaluate frozen rho=1/.5/.25 steps on an independent paired seed."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BOTTLENECK = ROOT / "experiments/p2_sibc_bottleneck_20261212"
sys.path.insert(0, str(BOTTLENECK))
import run_diagnostics as diagnostics


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def source_bytes(path):
    data = path.read_bytes()
    if path.suffix.lower() in {".py", ".cpp", ".csv", ".md", ".json", ".txt"}:
        data = data.replace(b"\r\n", b"\n")
    return data


def main():
    base = json.loads((BOTTLENECK / "CONFIGS.json").read_text(encoding="utf-8"))
    local = json.loads((HERE / "REFERENCE_CONFIG.json").read_text(encoding="utf-8"))
    seed = int(local["step_tradeoff_independent"]["seed"])
    counts = [int(group["n"]) for group in local["groups"]]
    risks = [float(value) for value in local["epsilon"]]
    rhos = [float(value) for value in local["step_tradeoff_independent"]["rho"]]
    diagnostics.NEW = dict(base)
    diagnostics.NEW["selection_seed"] = seed
    diagnostics.NEW["selection_n"] = counts
    diagnostics.NEW["rho"] = rhos
    diagnostics.NEW["risks"] = risks
    diagnostics.fair.setup()

    rows = []
    started = perf_counter()
    for risk_index, risk in enumerate(diagnostics.NEW["risks"]):
        for group_id, count in enumerate(counts):
            group = diagnostics.GROUPS[group_id]
            for index in range(count):
                rows.extend(diagnostics.trial((group, group_id, index, "select", risk)))
            print(f"completed {risk} {group}: {count} physical trials", flush=True)

    write_csv(HERE / "STEP_TRADEOFF_INDEPENDENT.csv", rows)
    manifest = {
        "seed": seed,
        "counts_by_group": counts,
        "risk_levels": risks,
        "rho_candidates": diagnostics.NEW["rho"],
        "n_physical_trials": sum(counts),
        "n_physical_risk_pairs": len(risks) * sum(counts),
        "n_method_trial_runs": len(risks) * sum(counts) * len(rhos),
        "runtime_seconds": perf_counter() - started,
        "runner_sha256": hashlib.sha256(source_bytes(Path(__file__))).hexdigest(),
        "diagnostic_source_sha256": hashlib.sha256(source_bytes(BOTTLENECK / "run_diagnostics.py")).hexdigest(),
        "frozen_base_config_sha256": hashlib.sha256(source_bytes(BOTTLENECK / "CONFIGS.json")).hexdigest(),
        "local_experiment_config_sha256": hashlib.sha256(source_bytes(HERE / "REFERENCE_CONFIG.json")).hexdigest(),
        "interpretation": "Independent paired development tradeoff evaluation only. No candidate is promoted or used to replace the frozen algorithm.",
    }
    (HERE / "STEP_TRADEOFF_INDEPENDENT_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2), flush=True)


if __name__ == "__main__":
    main()
