# Large-sample submission audit

## Registered simulation batch

- Protocol `large_sample_6000_v1`, registration SHA-256 `e2103aee216d7a647a1d084bb0e701059bddc0ad8c671c34481d576ea28ceeeb`.
- Runtime Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1. Fixed root seeds are 202612020101 for the two-tank case, 202612020102 for the weakly unstable case, and 202612020103 for normal-data calibration. Each trajectory is generated from its group ID and episode index.
- Calibration uses 2,000 independent normal-condition trajectories. The nearest-rank thresholds are 4.3962088101422809305992535515941372344927786745945 at rank 1,900 for PC-95 and 6.7420055906875085273987349900225325000728590845715 at rank 1,990 for PC-99.5.
- The two-tank case contains 600 normal, 500 each positive and negative large-bias, 500 each positive and negative medium-bias, and 200 each positive and negative weak-bias trajectories. Bias magnitudes are 0.35, 0.25, and 0.032 cm.
- The weakly unstable case contains 600 normal trajectories, 1,000 early and 1,000 late large-bias trajectories at magnitude 0.25, and 200 each early and late weak-bias trajectories at magnitude 0.10.
- The calibration CSV has 2,000 unique rows. The two simulation CSVs each have 3,000 unique trajectory IDs, all group counts match registration, and batch summary and audit hashes match the registration file.

## Results reproduced in the manuscript

- Simultaneous-coverage misses are zero in both 3,000-trajectory cases. Certificate-risk violations are zero in both cases.
- FI single-step conditional-MSE degradation counts are zero in both the full samples and their simultaneous-coverage subsets. Cumulative conditional-MSE degradation is zero in the 2,000 two-tank large- and medium-bias trajectories and the 2,000 weakly unstable large-bias trajectories.
- The mean effective-step ratios FI/HS are 3.42 and 3.86 for positive and negative large biases in the two-tank case, and 26.79 and 33.96 for early and late large biases in the weakly unstable case.
- FI has zero false compensation among the 600 normal trajectories in each case. The comparison point compensators use the independent 2,000-trajectory threshold calibration pool.
- Mean end-to-end CPU time, including simulation and paired method evaluation, is 24.52 s per two-tank trajectory and 102.16 s per weakly unstable trajectory. Mean set-update time is 0.91 ms and 14.97 ms, respectively. These values come from the registered run CSVs.
- Figure 3 averages the cumulative nonnegative conditional-MSE lower-bound curves over all 500 positive large-bias two-tank trajectories.

## Deliverables and visual checks

- `manuscript_submission_final.md`, `.docx`, and `.pdf` were rebuilt from the source script and registered CSV/JSON outputs. The PDF has 10 A4 pages.
- The DOCX contains three embedded figures, two tables, and 327 editable Word math objects. Its package structure was checked for figures, tables, font declarations, and equation objects. Microsoft Word is not installed in the build environment, so DOCX pagination was checked structurally, while page-level visual inspection was performed on the PDF.
- The final PDF was rendered at 120 dpi. All 10 pages were visually inspected. Particular checks covered the system diagram, the 511–514 residual dip, the 500-trajectory cumulative plot, both tables, the 27-item bibliography, and the final English title/abstract block. The title stays above the author line, each reference entry remains together within a column, and the PDF has no additional overflow page.
- Figure 2 shows the 511 update label in panel (b), the complete 511–514 response dip, the 515 HS-bound collapse, and the effective-threshold label without text/curve overlap. Figure 3 uses the registered 500-run curve.
- Bibliography numbering remains [1]–[27]. DOI strings are intact in the source. Final PDF extraction contains all entries and no `??` placeholders.
- The original bias-decay scripts and data remain in the repository. The submitted manuscript has no Section 4.3, Figure 4, FI-d, or drift-relaxation claim.

## Reproduction commands

```text
uv run --python 3.15 --with numpy==2.5.5 --with scipy==1.18.1 python reviews/paper2_stage8_deepening/large_sample_6000/run_large_sample.py all --workers 12
uv run --python 3.14 --with matplotlib==3.11.2 --with numpy==2.5.5 --with pillow==12.1.0 python reviews/paper2_stage8_deepening/code/build_final_figures.py
python3.15 reviews/paper2_stage8_deepening/code/prepare_submission_final.py
uv run --python 3.14 --with pypandoc-binary --with python-docx python reviews/paper2_stage8_deepening/code/build_submission_final.py
pdfinfo reviews/paper2_stage8_deepening/manuscript_submission_final.pdf
pdftotext reviews/paper2_stage8_deepening/manuscript_submission_final.pdf -
git diff --check
```
