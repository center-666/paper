"""Record source and numerical environment identities for this experiment."""
import hashlib
import json
import platform
from pathlib import Path
import subprocess
import sys
import numpy
import scipy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
paths = [HERE / name for name in ("CONFIG.json", "PROTOCOL.md", "run.py", "summarize.py", "verify.py")]
paths.append(ROOT / "experiments/p2_final_closure_v2_20261212/closure_runtime.py")
data = {
    "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    "python": sys.version,
    "platform": platform.platform(),
    "processor": platform.processor(),
    "numpy": numpy.__version__,
    "scipy": scipy.__version__,
    "native_identity": "experiments/p2_final_closure_v2_20261212/RUN_IDENTITY.json",
    "numerical_threads_per_worker": 1,
    "sha256_lf": {str(path.relative_to(ROOT)).replace("\\", "/"):
                  hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                  for path in paths},
}
(HERE / "ENVIRONMENT.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(data, indent=2, ensure_ascii=False))
