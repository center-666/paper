"""Exercise trial output and numerical checks in a disposable directory."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments/p2_final_closure_v2_20261212"))
import closure_runtime as runtime

runtime.setup()
spec = importlib.util.spec_from_file_location("long_horizon_runner", HERE / "run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
runner.init()
runner.CFG = dict(runner.CFG, steps=100, trials_per_group=[1, 1, 1, 1, 1], chunk_size=1,
                  windows={"test": [50, 100]})
with tempfile.TemporaryDirectory() as tmp:
    runner.HERE = Path(tmp)
    (runner.HERE / "trial_chunks").mkdir()
    (runner.HERE / "THRESHOLDS.json").write_text(json.dumps(runner.CFG["old_pc_thresholds"]))
    for group in range(5):
        runner.trial_block((group, 0))
    print("Five groups passed full output, truth-response, and storage checks")
