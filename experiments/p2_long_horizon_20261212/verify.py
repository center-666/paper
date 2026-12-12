"""Check historical replay and extension prefix without changing historical files."""
import csv
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CFG = json.loads((HERE / "CONFIG.json").read_text(encoding="utf-8"))
sys.path.insert(0, str(ROOT / "experiments/p2_final_closure_v2_20261212"))
import closure_runtime as runtime


def main():
    exp = runtime.setup()
    with (ROOT / "experiments/p2_fair_comparison_20261211/PER_TRIAL.csv").open(encoding="utf-8", newline="") as stream:
        historical = list(csv.DictReader(stream))
    cuts = CFG["old_pc_thresholds"]
    methods = {"NOM": ("NOM", 0), "AF-original": ("AF", 1e-4)}
    for risk in CFG["risk"]:
        methods[f"PC-MC-{risk}"] = ("PC-MC", risk)
        methods[f"SIBC-{risk}"] = ("SIBC", risk)
    lines = []
    for group, bias in enumerate(CFG["bias_cm"]):
        short, xshort = exp.frozen.replay.generate(202612117331, group, 0, bias, 50, exp.frozen.plant, steps=608)
        long, xlong = exp.frozen.replay.generate(202612117331, group, 0, bias, 50, exp.frozen.plant, steps=2400)
        assert short == long[:608]
        np.testing.assert_array_equal(xshort, xlong[:608])
        output, _ = exp.evaluate(short, xshort, bias, methods, cuts, check=True)
        expected = {r["method"]: r for r in historical if r["group"] == CFG["groups"][group] and r["index"] == "0"}
        for result in output:
            old = expected[result["method"]]
            assert exp.frame_hash(short, xshort) == old["frame_sha256"]
            for column in ("w_mse", "w_min_delta", "w_cum_delta", "f_mse", "f_cum_delta"):
                np.testing.assert_allclose(result[column], float(old[column]), atol=2e-12, rtol=2e-12)
        lines.append(f"{CFG['groups'][group]}: physical prefix and six historical method outputs verified")
    (HERE / "VERIFICATION.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
