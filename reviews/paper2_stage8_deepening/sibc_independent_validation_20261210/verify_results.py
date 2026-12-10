"""Validate registered results, independent numeric checks and input identities."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


for relative, expected in manifest["inputs"].items():
    assert digest(ROOT / relative) == expected, relative
for relative, expected in manifest["artifacts"].items():
    assert digest(HERE / relative) == expected, relative

data = json.loads((HERE / "independent_results.json").read_text(encoding="utf-8"))
numerical = json.loads((HERE / "binary64_verification.json").read_text(encoding="utf-8"))
guards = json.loads((HERE / "guard_verification.json").read_text(encoding="utf-8"))
summary = json.loads((HERE / "summary.json").read_text(encoding="utf-8"))
by_id = {row["id"]: row for row in data["records"]}
assert len(by_id) == len(numerical) == len(guards) == 25
assert len({row["id"] for row in numerical}) == len({row["id"] for row in guards}) == 25
for row in numerical:
    source = by_id[row["id"]]
    for variant, query_name in (("grid", "fixed"), ("bisection", "bisection")):
        audited = row[variant]
        expected = sum(level["certified"] for query in source["queries"][query_name] for level in query["levels"])
        assert audited["accepted_certificates"] == expected
        assert not audited["unverified_certificates"] and not audited["unverified_actions"]
for row in guards:
    source = by_id[row["id"]]
    for variant, method in (("grid", "SIBC-fixed"), ("bisection", "SIBC-bisection")):
        checked = row["variants"][variant]
        assert checked["window_MSE"] == source["metrics"][method]["actual_window_MSE"]
        assert not checked["unverified_certificates"]
        assert set(checked["decisions"]).issubset({"verified", "zero_candidate"})
        assert sum(checked["decisions"].values()) == 608
assert summary["bisection_selection"]["meets_preregistered_criteria"]
assert summary["coverage_failures_fixed"] == summary["coverage_failures_bisection"] == 0
assert summary["binary64_audit"]["grid"]["accepted_certificates"] == 33
assert summary["binary64_audit"]["bisection"]["accepted_certificates"] == 42
for row in data["records"]:
    assert len(row["queries"]["fixed"]) == len(row["queries"]["bisection"]) == 4
    assert row["metrics"]["robust-QP"]["solver_failures"] == 0
    for method in row["metrics"].values():
        assert method["negative_single_steps"] == 0 and not method["negative_cumulative_window"]

for path in HERE.glob("*.py"):
    ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
links = 0
for path in HERE.glob("*.md"):
    for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
        if "://" in target or target.startswith("#"):
            continue
        assert (path.parent / target.split("#")[0]).exists(), (path, target)
        links += 1

backup_path = ROOT / "paper2_workspace/local_only/sibc_method_audit_baseline/sha256.json"
protected = None
if backup_path.exists():
    baseline = json.loads(backup_path.read_text(encoding="utf-8"))
    for name, expected in baseline["files"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    protected = len(baseline["files"])
print(json.dumps({"registered_trials": len(by_id), "numeric_audit_trials": len(numerical),
                  "guarded_trials": len(guards), "manifest_inputs": len(manifest["inputs"]),
                  "manifest_artifacts": len(manifest["artifacts"]), "local_links": links,
                  "protected_starting_files": protected}, indent=2))
