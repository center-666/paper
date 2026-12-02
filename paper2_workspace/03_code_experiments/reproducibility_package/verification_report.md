# Reproducibility package verification

Verification date: 2026-12-02. All repository paths are relative to the repository root.

## Included evidence

The bundle contains the final and historical v12 manuscripts, their source code, figures, registration files, theory mapping, and archived experiment records. The registered evaluation batch comprises 3000 two-tank trajectories and 3000 weakly unstable-system trajectories, including 1200 nominal evaluations. A separate pool of 2000 independent nominal trajectories is used to calibrate the point-compensation baselines.

The independent FI timing files contain 200 fixed-ID two-tank trajectories and 100 fixed-ID weakly unstable-system trajectories. A separate binary64 timing file contains measurements for the same 200 two-tank trajectories. The corresponding comparison covered 3000 archived two-tank evaluations and checked effective-step counts, nonzero-step counts, and realized cumulative gains. Each timing study uses one process and single-thread numerical libraries.

## Verification performed

- The manifest records the byte counts and SHA-256 digests. The v12 manuscript links to four figures and two tables. The final manuscript links to three figures and two tables.
- The archived data contain 2000 calibration rows, 3000 two-tank rows, and 3000 weakly unstable-system rows. Registration, summary, and audit JSON share the same registration hash. The archived audit records zero omissions of the true parameters in the stored propagation intervals and constraints and zero risk-bound violations.
- The registration's SHA-256 for `large_sample_6000/run_large_sample.py` does not match the current repository file. The registered value is `4204feb7…b6003`. The registration's `source_commit` is `ad655c0`, which predates the addition of that runner. The CSV records and derived summaries can be audited, but seed-by-seed reproduction of this batch is not closed against the current runner.
- Historical v12 report reconstruction was performed in temporary copies. Five main two-tank outputs, seven supplementary outputs, six V2 outputs, and seven robustness outputs matched the archived files, for 29 outputs. The main set had 9,413 risk-bound checks and the supplement had 1,376. Both had zero coverage omissions, risk-bound violations, and action-cap violations.
- The four historical v12 PNG figures matched byte-for-byte. Their vector PDFs were regenerated in isolated copies and passed PDF-header checks.
- Exact linear-response and signed-mirror implementation checks matched their frozen audit records. The supplementary set's maximum direct-filter error was approximately `7.91e-16`.
- The ZIP passed CRC validation. Extraction to a temporary directory and verification of all manifest hashes succeeded.

## Rebuild commands

Update the file manifest, create the archive, and run the fast checks:

```powershell
python -B paper2_workspace/03_code_experiments/reproducibility_package/build_manifest.py
python -B paper2_workspace/03_code_experiments/reproducibility_package/build_bundle.py
python -B paper2_workspace/03_code_experiments/reproducibility_package/verify_and_rebuild.py
```

The historical v12 statistical rebuild uses the registered Anaconda Python 3.14.9 runtime and dependencies in `requirements-reproduce.txt`:

```powershell
python -B paper2_workspace/03_code_experiments/reproducibility_package/verify_and_rebuild.py --rebuild
```

The large-sample summaries were constructed from the archived CSV and JSON files. A full seed rerun uses `reviews/paper2_stage8_deepening/large_sample_6000/run_large_sample.py all --workers 12`. The registered source hash mismatch must be resolved before describing that rerun as an exact reproduction of the archived batch.

## Scope and incomplete work

The bundle preserves the completed 6,000 attack trajectories, 2,000 calibration trajectories, and historical v12 evidence. The new FI online timing extension has only its registration and runner in the bundle. Its 140 partial local checkpoints are not complete timing results. The fixed-bias theorem, downstream drift relaxation, and model-mismatch findings retain the limitations stated in their registered reports.
