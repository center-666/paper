# Final Manuscript Audit

- Final outputs are `manuscript_submission_final.md`, `.docx`, `.pdf`, and three figure pairs in `submission_evidence/final_figures/`. The PDF contains 10 A4 pages.
- Figure 4 and Section 4.3 were removed from the manuscript and document layout. The figure builder now generates only Figures 1–3, and the final-figure directory contains no decay-test figure assets. An automated manuscript check rejects residual Section 4.3, Figure 4, FI-d, drift-relaxation or 1,202-check references.
- The numeral substring `4.3` still occurs inside preserved DOI data such as `2024.3427005`; the removal check targets section headings and figure citations and leaves DOI metadata unchanged.
- The 27 bibliography entries retain the frozen v12 bibliographic content. Their numbering is tab-aligned with a hanging indent in DOCX and PDF. PDF entries are left-aligned, and DOI strings are emitted as breakable URL tokens.
- The Chinese abstract ends with the 29.75 ms result. The English abstract contains 190 words and reports the same retained-case claims.
- Auxiliary notation precedes Lemma 1. Lemma 1, Lemma 2, Property 1, Theorems 1–2 and Corollaries 1–2 separate statements, proofs and explanatory remarks. Section 3.1 explicitly defines the interval endpoints and orders adjoint propagation, HS and FI.
- Figure 2 uses the verified residual trace and frozen bounds. Its vertical range includes the 511–514 drop, the 511 update is visually distinguished from transmission markers, subplot labels sit in clear corners and the η label points to the threshold line. Figure 3 uses the 20 frozen positive-large-bias records, with its legend above the axes.
- The 116-run and 130-run sample counts and reported results were checked against the existing records. The second case states the large-bias magnitude 0.25, and the 200-run threshold calibration is described as offline normal-condition simulation.
- All three figures, two tables, reference pages and English title block were rendered and inspected. The PDF build log contains no overfull boxes or missing-character warnings. The DOCX contains three figures and two tables. The final output contains no `??` placeholder.

Validation commands

```text
uv run --script reviews/paper2_stage8_deepening/code/build_final_figures.py
uv run --python 3.14 python reviews/paper2_stage8_deepening/code/prepare_submission_final.py
uv run --script reviews/paper2_stage8_deepening/code/build_submission_final.py
pdfinfo reviews/paper2_stage8_deepening/manuscript_submission_final.pdf
pdftotext reviews/paper2_stage8_deepening/manuscript_submission_final.pdf -
uv run --python 3.14 python -B tools/verify_paper2_workspace.py
git diff --check
```
