# Final Manuscript Audit

- Final outputs: `manuscript_submission_final.md`, `.docx`, `.pdf`, and `submission_evidence/final_figures/`.
- The frozen v12 source and all 27 references remain unchanged. Equations and registered experiment values are preserved.
- Figure 1 is a vector control diagram with labeled sensor, channel and receiver regions, the authenticated event path, post-trigger payload attack, shared-center feedback, FI history input and compensated estimate.
- Added short reading guides explain the unit bias response, compatibility likelihood, simultaneous coverage argument, amplitude-interval projection, HS/FI difference and safe compensation step size.
- Experiment sections state the independent trajectory as the sample unit and define comparison rules and metrics before interpreting results. Table notes explain the denominators, paired intervals and end-of-window persistence.
- The drift audit denominator is explicit: over 12 trajectories, static FI and FI-d each have 1,202 nonzero compensation steps in the evaluation window; exceedances are 28/1,202 (2.3%) and 0/1,202.
- The final PDF is 11 A4 pages. The page count was allowed to grow to keep the added explanations and figure captions readable. The English abstract follows the references in a single full-width block. The closing page contains the abstract and keywords without splitting the abstract heading from its text.
- Figure 2 combines the representative residual-bias trace and its certified lower bound on aligned time axes. Figure 3 is recomputed from the twenty frozen positive-large-bias records. The obsolete two-panel separation figure was removed, and its negative-bias case is described in the text.
- Table 2 contains only the early- and late-onset large-bias groups. Zero-start results for weak-bias and nominal conditions are stated in its note. Table 1 labels its 64-run column as cumulative conditional-MSE degradation and distinguishes it from actual cumulative error improvement.
- The drift figure note and Section 4.3 both state that static FI and FI-d each have 1,202 checks. The counts are 28/1,202 and 0/1,202, respectively.
- The final PDF and representative figure pages were rendered to PNG and visually checked for chart labels, caption order, table content, overlap and unexpected page breaks. The last page keeps the English title, author fields and abstract together in a single full-width block. Some lower-page space remains because these end-matter items do not fill a page.

Validation commands:

```text
uv run --script reviews/paper2_stage8_deepening/code/build_final_figures.py
uv run --python 3.14 python reviews/paper2_stage8_deepening/code/prepare_submission_final.py
uv run --script reviews/paper2_stage8_deepening/code/build_submission_final.py
pdfinfo reviews/paper2_stage8_deepening/manuscript_submission_final.pdf
pdftotext reviews/paper2_stage8_deepening/manuscript_submission_final.pdf -
uv run --python 3.14 python -B tools/verify_paper2_workspace.py
git diff --check
```
