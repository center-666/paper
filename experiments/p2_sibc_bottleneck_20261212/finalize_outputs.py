"""Build task-facing deliverables from locked bottleneck diagnostics and rho selection."""
import csv,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
def read(name):
 with (HERE/name).open(encoding="utf8",newline="") as f:return list(csv.DictReader(f))
def write(name,items):
 with (HERE/name).open("w",encoding="utf8",newline="") as f:
  w=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator="\n");w.writeheader();w.writerows(items)

# Per-step headroom and selected-seed output changes, paired by risk/group/id.
head=read("HEADROOM_SELECT.csv");step=[]
for risk in ("0.001","0.01"):
 for group in ("large_positive","large_negative","medium_positive","medium_negative","normal"):
  a=[r for r in head if r["risk"]==risk and r["group"]==group]
  for rho,suffix in ((.5,"05"),(.25,"025")):
   steps=[int(r[f"accepted_expand_steps_{suffix}"]) for r in a]
   proposed=[int(r[f"proposed_expand_steps_{suffix}"]) for r in a]
   fallback=[int(r[f"fallback_steps_{suffix}"]) for r in a]
   gains=np.array([float(r[f"MSE_reduction_{suffix}"]) for r in a])
   step.append(dict(risk=risk,group=group,N=len(a),rho=rho,
      accepted_expand_steps_total=sum(steps),accepted_expand_steps_mean=np.mean(steps),
      proposed_expand_steps_total=sum(proposed),fallback_steps_total=sum(fallback),
      lambda_increase_mean=np.mean([float(r[f"mean_lambda_increase_{suffix}"]) for r in a if r[f"mean_lambda_increase_{suffix}"]!=""]) if any(r[f"mean_lambda_increase_{suffix}"]!="" for r in a) else "",
      paired_MSE_decrease_mean=gains.mean(),paired_MSE_decrease_median=np.median(gains),
      paired_MSE_decrease_min=gains.min(),paired_MSE_decrease_max=gains.max()))
write("STEP_HEADROOM.csv",step)

# The current interval table is the MSE contribution decomposition for PC vs SIBC.
base=Path(HERE.parent/"p2_fair_comparison_20261211")
write("MSE_GAP_DECOMPOSITION.csv",read("../p2_fair_comparison_20261211/OVERLAP.csv"))

# Direction contrasts, paired by physical selection seed and independent record.
refs=read("DIRECTION_REFERENCES.csv")
rng=np.random.default_rng(202612126204);direction=[]
for group in ("large_positive","large_negative","medium_positive","medium_negative","ALL_ATTACKS"):
 selected=[r for r in refs if (r["group"]!="normal" if group=="ALL_ATTACKS" else r["group"]==group)]
 ids=sorted({(r["group"],r["index"]) for r in selected})
 lookup={(r["group"],r["index"],r["method"]):float(r["mse"]) for r in selected}
 for method in ("mle_direction","adjoint"):
  diff=np.array([lookup[g,i,method]-lookup[g,i,"fixed"] for g,i in ids])
  draws=np.array([diff[rng.integers(len(diff),size=len(diff))].mean() for _ in range(2000)])
  direction.append(dict(group=group,N=len(diff),contrast=f"{method}-fixed",
       mean_mse_difference=diff.mean(),ci95_low=np.quantile(draws,.025),ci95_high=np.quantile(draws,.975),
       single_degradation_runs=sum(int(r["single"]) for r in selected if r["method"]==method)))
write("DIRECTION_PAIRED.csv",direction)

# Per-trial risk ledger, retaining historical and development stages distinctly.
history=read("BOTTLENECK_HISTORY.csv")
selection=read("RHO_SELECT.csv")
risk=[]
for source,phase,records in (("historical_confirm","history",history),("new_step_development","select",selection)):
 for record in records:
  if record["group"]=="normal":continue
  risk.append(dict(source=source,phase=phase,group=record["group"],index=record["index"],
      epsilon=record["risk"],rho=record["rho"],N_group=sum(1 for r in records if r["group"]==record["group"] and r["risk"]==record["risk"] and r["rho"]==record["rho"]),
      single_window=int(record["single_window"]),cumulative_window=int(record["cumulative_window"]),
      single_full=int(record["single_full"]),cumulative_full=int(record["cumulative_full"]),
      min_delta_full=float(record["min_delta_full"]),negative_mass_window=float(record["negative_mass_window"]),
      max_loss_full=float(record["max_loss_full"]),numeric_fallback_steps=int(record["numeric_fallback_steps"])))
write("CONDITIONAL_RISK.csv",risk)

# Explicit selection lock and status-only independent confirmation.
lock=json.loads((HERE/"RHO_SELECTION.json").read_text())
confirmation=[dict(status="NOT_RUN",seed=json.loads((HERE/"CONFIGS.json").read_text())["confirmation_seed"],
    planned_physical_records=sum(json.loads((HERE/"CONFIGS.json").read_text())["confirmation_n"]),
    selected_rho=lock["selected_rho"],
    reason="No rho<1 passed the pre-registered safety-loss gate at both epsilon levels. The existing rho=1 method remains selected.")]
write("INDEPENDENT_CONFIRMATION.csv",confirmation)

# Register this final report snapshot, data and executable diagnostic paths.
source_names=("CONFIGS.json","PROTOCOL.md","run_diagnostics.py","summarize_rho.py","timing_rho.py",
              "BOTTLENECK_HISTORY.csv","BOTTLENECK_SUMMARY.csv","RHO_SELECT.csv","RHO_SELECT_SUMMARY.csv",
              "RHO_SELECTION_TABLE.csv","RHO_SELECTION.json","RHO_TIMING.csv","DIRECTION_REFERENCES.csv",
              "HEADROOM_SELECT.csv","HISTORY_INTERVAL_DIAGNOSTIC.csv","HISTORY_INTERVAL_SUMMARY.csv",
              "PARAMETER_RETENTION.csv","coverage_check.py","direction_diagnostic.py",
              "headroom_diagnostic.py","scan_history_intervals.py","finalize_outputs.py")
def hashfile(p):
 b=p.read_bytes()
 if p.suffix in (".py",".cpp",".csv",".md",".json",".txt"):b=b.replace(b"\r\n",b"\n")
 return hashlib.sha256(b).hexdigest()
manifest=dict(baseline_commit="1cf0b84e91cb20e6d711af8c075c2560f82eb72e",
   selected_method="fixed-direction SIBC rho=1, no altered candidate confirmed",
   hash_rule="SHA-256 of LF-normalized text, binary bytes verbatim",
   frozen_inputs={name:hashfile(HERE/name) for name in source_names if (HERE/name).exists()},
   prior_formal_report_hash=hashfile(base/"REPORT.md"),
   preserved_pre_guard_hashes={p.name:hashfile(p) for p in (HERE/"pre_final_guard_selection").glob("*")})
(HERE/"DATA_MANIFEST.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf8")
print(json.dumps({"step_headroom_rows":len(step),"direction_paired_rows":len(direction),
                  "conditional_risk_rows":len(risk),"rho_selected":lock["selected_rho"]},indent=2))
