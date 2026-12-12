"""Reproduce and locate the two observed retained-parameter exclusions."""
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments/p2_final_closure_v2_20261212"))
import closure_runtime as runtime

exp = runtime.setup()
config = json.loads((HERE / "CONFIG.json").read_text(encoding="utf-8"))
lines = []
for group, index in ((0, 286), (3, 196)):
    bias = config["bias_cm"][group]
    frames, _ = exp.frozen.replay.generate(config["trial_seed"], group, index, bias, 50,
                                            exp.frozen.plant, steps=config["steps"])
    methods = {f"SIBC-{risk}": ("SIBC", risk) for risk in config["risk"]}
    model = exp.Online(methods, {})
    candidate = None
    remaining = set(config["risk"])
    for t, frame in enumerate(frames):
        model.step(frame)
        if group and frame[1] and t >= 50 and candidate is None:
            candidate = len(model.r.H)-1
        for risk in list(remaining):
            box = model.boxes[f"SIBC-{risk}"].box
            if box is None:
                continue
            if candidate is None:
                reason = "null path excluded by a positive-direction constraint"
            else:
                ids, low, high = box
                matched = np.flatnonzero(ids == candidate)
                if not len(matched):
                    reason = f"candidate {candidate} removed"
                elif not low[matched[0]]-1e-12 <= bias <= high[matched[0]]+1e-12:
                    j = matched[0]
                    reason = f"true bias {bias} outside [{low[j]}, {high[j]}]"
                else:
                    continue
            lines.append(f"{config['groups'][group]} index={index} epsilon={risk} t={t}: {reason}")
            remaining.remove(risk)
    lines.append(f"{config['groups'][group]} index={index}: no exclusion observed for {sorted(remaining)}")
(HERE / "COVERAGE_CHECK.txt").write_text("\n".join(lines)+"\n", encoding="utf-8")
print("\n".join(lines))
