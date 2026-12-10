"""Freeze additional trial implementations before the independent sweep."""
from pathlib import Path
import hashlib
import json
HERE = Path(__file__).resolve().parent

def main():
    path = HERE / "supplement_registration.json"
    if path.exists():
        raise FileExistsError(path)
    sources = ("supplement_experiments.py", "conditional_ablation.py", "registration.json",
               "formal_experiment.py", "formal_method.py", "interval_guard.py", "augmented_filter.py", "simulate.py")
    result = {
        "main_registration_sha256": hashlib.sha256((HERE/"registration.json").read_bytes()).hexdigest(),
        "sensitivity_development_seed": 202612103203, "sensitivity_confirmation_seed": 202612103204,
        "development_count_per_group": 40, "confirmation_count_per_group": 120,
        "event_ablation_seed": 202612103204, "event_ablation_count_per_group": 120,
        "event_ablation_comparison": "baseline sensitivity-confirmation histories paired by seed, group, and index",
        "conditional_reference": "full reference predictive mixture conditioned on send",
        "weakly_unstable_seed": 202612103205, "weakly_unstable_count_per_group": 100,
        "same_history_scalar_measurement": True,
        "source_sha256": {name:hashlib.sha256((HERE/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest() for name in sources},
    }
    path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print("registered sensitivity and same-history conditional ablation")
if __name__ == "__main__":
    main()
