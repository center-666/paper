# Final Manuscript Audit

- Final outputs: `manuscript_submission_final.md`, `.docx`, `.pdf`, and `submission_evidence/final_figures/`.
- The frozen v12 source and all 27 references remain unchanged. Equations and registered experiment values are preserved.
- Figure 1 is a vector control diagram with labeled sensor, channel and receiver regions, the authenticated event path, post-trigger payload attack, shared-center feedback, FI history input and compensated estimate.
- Added short reading guides explain the unit bias response, compatibility likelihood, simultaneous coverage argument, amplitude-interval projection, HS/FI difference and safe compensation step size.
- Experiment sections state the independent trajectory as the sample unit and define comparison rules and metrics before interpreting results. Table notes explain the denominators, paired intervals and end-of-window persistence.
- The drift audit denominator is explicit: over 12 trajectories, static FI and FI-d each have 1,202 nonzero compensation steps in the evaluation window; exceedances are 28/1,202 (2.3%) and 0/1,202.
- The final PDF is 10 A4 pages; page count was allowed to grow to accommodate reader guidance and clear type. The English abstract follows references in two columns. The English abstract follows references in two columns. Figures, tables, captions and page breaks were visually inspected.

Validation commands:

```text
uv run --python 3.14 --with matplotlib --with numpy --with pillow python -B reviews/paper2_stage8_deepening/code/build_final_figures.py
uv run --python 3.11 --with pypandoc-binary --with python-docx python -B reviews/paper2_stage8_deepening/code/build_submission_final.py
pdfinfo reviews/paper2_stage8_deepening/manuscript_submission_final.pdf
uv run --python 3.14 python -B tools/verify_paper2_workspace.py
git diff --check
```
