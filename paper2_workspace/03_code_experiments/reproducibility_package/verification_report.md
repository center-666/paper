# Reproducibility package verification

Verification date: 2026-12-02. All repository paths are relative to the repository root.

## Included evidence

The bundle contains the current final manuscript and the historical v12 manuscript, their source code, figures, registration files, theory mapping, and archived experiment records. The current manuscript reports the registered `large_sample_6000_v1` batch: 2,000 independent healthy calibration trajectories, 3,000 two-tank trajectories, and 3,000 weakly unstable-system trajectories. The latter two sets include 6,000 attack trajectories.

A separate FI online timing extension is preregistered for 200 fixed-ID trajectories per system. The run was stopped after 140 of 400 records. It has not produced the registered aggregate CSV and JSON. Partial checkpoints remain local and are excluded from the reproducibility bundle and manuscript claims. The current modified manuscript-preparation script requires the completed timing aggregate, so it cannot yet rebuild the archived final manuscript.

## Verification performed

- The manifest verifies 1,635 files, including SHA-256 and byte count. The v12 manuscript links to four figures and two tables. The final manuscript links to three figures and two tables.
- The archived data contain 2,000 calibration rows, 3,000 two-tank rows, and 3,000 weakly unstable-system rows. Registration, summary, and audit JSON share the same registration hash. The archived audit records zero coverage misses and zero risk-bound violations.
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
