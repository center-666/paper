"""Load pinned research sources in an isolated import tree."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STAGE = "reviews/paper2_stage8_deepening"
EVIDENCE = f"{STAGE}/submission_evidence"
FORMAL = f"{STAGE}/sibc_frozen_formal_20261210"
FAIR = "experiments/p2_fair_comparison_20261211"
OLD = "experiments/p2_reference_history_step_20261212"
BASE = "4d3c72868bbb0d597038611f894c384420226643"
FORMAL_COMMIT = "e9eda19ab2c9e7ee140641587336d860e54256c2"
CACHE = HERE / "cache"
TREE = CACHE / "pinned"
SOURCE = HERE / "frozen_source"
WORKTREE_FILES = (
    f"{FAIR}/experiment.py", f"{FAIR}/CONFIGS.json", f"{FAIR}/prefix.cpp",
    f"{EVIDENCE}/stage9_audit/audit.py", f"{EVIDENCE}/stage9_audit/glr.cpp",
    f"{EVIDENCE}/stage9_audit/build.py", f"{EVIDENCE}/sibc_upper_bound_20261211/sets.cpp",
    f"{EVIDENCE}/fixed_direction_final/path_a/run_path_a.py",
    f"{EVIDENCE}/fixed_direction_final/path_a/projection.cpp",
    f"{EVIDENCE}/fixed_direction_final/path_a/build_native.py",
    f"{EVIDENCE}/fixed_direction_final/path_a_rt0/run.py",
    f"{EVIDENCE}/fixed_direction_final/path_a/time_receiver.py",
    f"{OLD}/reference_models.py", f"{OLD}/REFERENCE_CONFIG.json",
)
FORMAL_FILES = (
    f"{FORMAL}/simulate.py", f"{FORMAL}/augmented_filter.py",
    f"{FORMAL}/concise_revision/replay.py", f"{FORMAL}/concise_revision/double_sibc.py",
    f"{EVIDENCE}/fast/method.py", f"{STAGE}/config/plants.json",
)


def digest(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def git_blob(commit, path):
    return subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=ROOT)


def prepare():
    """Export exact Git trees needed by the numerical entry points and build."""
    manifest = json.loads((ROOT / FAIR / "DATA_MANIFEST.json").read_text(encoding="utf-8"))
    formal_digests = manifest["hashes"]["formal_inputs_relative_to_formal"]
    identity = {}
    for commit, files in ((BASE, WORKTREE_FILES), (FORMAL_COMMIT, FORMAL_FILES)):
        for path in files:
            archived = SOURCE / path
            data = archived.read_bytes() if archived.is_file() else git_blob(commit, path)
            expected = manifest["hashes"]["worktree_inputs"].get(path)
            if commit == FORMAL_COMMIT:
                relative = os.path.relpath(path, FORMAL).replace("\\", "/")
                expected = formal_digests[relative]
            if expected is None:
                expected = manifest["hashes"]["experiment"].get(Path(path).name) if path.startswith(FAIR + "/") else None
            if expected is not None and digest(data) != expected:
                raise ValueError(f"Frozen source hash mismatch for {path}")
            dest = TREE / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            identity[path] = dict(commit=commit if not archived.is_file() or commit == FORMAL_COMMIT else None,
                                  origin="archived copy" if archived.is_file() else "git blob",
                                  sha256_lf=digest(data), registered_match=(expected == digest(data)) if expected else None)
    binary = TREE / FAIR / "cache"
    subprocess.run([sys.executable, str(TREE / EVIDENCE / "stage9_audit/build.py"), str(binary)], check=True)
    src = TREE / FAIR / "prefix.cpp"
    if os.name == "nt":
        vs = next((Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio").glob("*/*/Common7/Tools/VsDevCmd.bat"))
        batch = binary / "build_prefix.cmd"
        batch.write_text(f'@call "{vs}" -arch=x64 >nul && cl /nologo /std:c++17 /O2 /fp:precise /EHsc /LD "{src}" /link /OUT:prefix.dll\n')
        subprocess.run(["cmd", "/c", batch.name], cwd=binary, check=True)
    else:
        subprocess.run(["c++", "-std=c++17", "-O2", "-shared", "-fPIC", str(src), "-o", str(binary / "prefix.so")], check=True)
    (CACHE / "source_identity.json").write_text(json.dumps(identity, indent=2) + "\n", encoding="utf-8")


_experiment = None


def setup():
    global _experiment
    if _experiment is None:
        sys.path[:0] = [str(TREE / FAIR), str(TREE / OLD)]
        os.environ["P2_FORMAL"] = str(TREE / FORMAL)
        import experiment
        experiment.setup()
        for module in ("experiment", "audit", "run", "run_path_a", "method", "double_sibc", "replay", "simulate"):
            source = Path(sys.modules[module].__file__).resolve()
            if not source.is_relative_to(TREE.resolve()):
                raise RuntimeError(f"Unexpected import for {module}: {source}")
        _experiment = experiment
    return _experiment


def frozen_log_reference(receiver, time):
    import math
    return float(np.logaddexp(-math.log(time+2), np.logaddexp.reduce(receiver.log_mass)
                              - math.log(len(receiver.reference))))


class ClosureOnline:
    """Trace the frozen packetwise rule and inject reference evidence or prior bounds."""

    def __init__(self, methods, cuts, *, reference="R0", prior_cap=.35, inject_r0=False):
        self.exp = setup()
        self.base = self.exp.Online(methods, cuts)
        self.r = self.base.r
        self.boxes = self.base.boxes
        self.reference = reference
        self.inject_r0 = inject_r0
        self.prior_cap = prior_cap
        self.r.bias_cap = prior_cap
        self.v = np.zeros(2)
        self.tracker = None
        if reference != "R0":
            from reference_models import PathReferenceTracker
            config = json.loads((TREE / OLD / "REFERENCE_CONFIG.json").read_text(encoding="utf-8"))
            spec = config["reference_comparison"]["R1"]
            self.tracker = PathReferenceTracker(spec["amplitude_prior_cm"], config["horizon"],
                                                spec["null_path_weight"], self.r.Z)

    def step(self, frame):
        import math
        time, sent, center, payload = frame
        base = self.base
        receiver = self.r
        self.allow = dict.fromkeys(self.boxes, True)
        self.levels = {}
        self.direction = None
        if self.tracker is not None:
            result = self.tracker.step(frame, receiver.prior, receiver.P, receiver.A, receiver.R)
            self.log_e = result["log_e_" + self.reference.lower()]
        nominal, _, gain, transition, _ = receiver.step(frame)
        if self.tracker is None:
            self.log_e = frozen_log_reference(receiver, time) if self.boxes else 0.
        self.v = transition @ self.v
        if base.points:
            self.exp.prefix.step_prefix(base.native_state, int(sent), payload-center if sent else 0., base.stats)
        if sent:
            if base.points:
                self.v = base.stats[1:3].copy()
            if self.boxes:
                receiver.time = time

                search = self.exp.frozen.search
                if self.tracker is None and not self.inject_r0:
                    self.direction, self.levels = self.exp.pa.decision(receiver, search, False, base.risks)
                else:
                    self.direction, self.levels = self._decision_with_reference(search)
        actions = {}
        for name, (kind, value) in base.methods.items():
            action = np.zeros(2)
            if kind == "PC-MC":
                action = transition @ base.points[name] if not sent else (
                    base.stats[4:6] if base.stats[3] > base.cuts[str(value)] else action)
                base.points[name] = action = self.exp.frozen.clipped(action)
            elif kind == "PC-E":
                action = transition @ base.points[name] if not sent else (
                    base.stats[4:6] if self.log_e > -math.log(value) else action)
                base.points[name] = action = self.exp.frozen.clipped(action)
            elif kind == "AF":
                action = self.exp.frozen.clipped(nominal - base.af[name].step(
                    sent, center, payload, self.exp.frozen.replay.control(time)))
            elif kind == "SIBC":
                box = self.boxes[name]
                if sent:
                    level = self.levels[value][0]
                    if level and box.box is None and self.prior_cap != .35:
                        projections = receiver.H @ self.direction
                        target = level * self.exp.pa.DX * abs(self.direction).sum()
                        valid = ((projections > 0) & (target <= self.prior_cap * projections)
                                 | (projections < 0) & (target <= -self.prior_cap * projections))
                        self.allow[name] = bool(valid.any())
                        if self.allow[name]:
                            box.box = (np.arange(len(projections)), np.full(len(projections), -self.prior_cap),
                                       np.full(len(projections), self.prior_cap))
                    if self.allow[name]:
                        self.allow[name] = box.update(receiver.H, self.direction, level)
                if self.allow[name]:
                    action = box.action(receiver.H)[0]
            elif kind != "NOM":
                raise ValueError(kind)
            actions[name] = nominal - (nominal - action)
        return nominal, gain, transition, np.array(list(actions.values()))

    def _decision_with_reference(self, search):
        # Use the original decision body with its first logsum replaced by the
        # candidate log E and its remaining arithmetic and native search intact.
        return decision_with_reference()(self.r, search, False, self.base.risks, self.log_e)


_injected_decision = None


def decision_with_reference():
    global _injected_decision
    if _injected_decision is None:
        import ast
        import inspect
        source = setup().pa.decision
        tree = ast.parse(inspect.getsource(source))
        function = tree.body[0]
        function.args.args.append(ast.arg(arg="reference_log_e"))
        function.args.defaults.append(ast.Constant(value=None))
        assignment = next(node for node in function.body if isinstance(node, ast.Assign)
                          and any(isinstance(target, ast.Name) and target.id == "log_ref" for target in node.targets))
        assignment.value = ast.Name(id="reference_log_e", ctx=ast.Load())
        env = dict(source.__globals__)
        exec(compile(ast.fix_missing_locations(tree), str(TREE / "reference_injection"), "exec"), env)
        _injected_decision = env["decision"]
    return _injected_decision


if __name__ == "__main__":
    prepare()
