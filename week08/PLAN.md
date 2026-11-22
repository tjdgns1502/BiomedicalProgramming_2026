Structure: A
Reason: one small dataset (n = 20), one analysis family, reference code available; no B/C/D evidence (no exclusions, weights, imputation, or long codebook).

1. 00_install.R / 00_inspect_pkg.R: install rmstcompsens, survRM2; save package help to output/ (done).
2. 01_reference.R: write data/example.csv; R reference values -> output/reference_r.csv (done).
3. 02_rmst.c: read CSV, qsort by time (events first at ties), KM by risk-set traversal, RMST area, survRM2 variance;
   arm 1 at tau = 24; arm 0 Method 1 / Method 2; difference, ratio, CI, p; conventional at tau_srt;
   tail sweep s = 14.9..24 -> output/c_main.csv, output/km_steps.csv, output/sweep.csv.
4. xv_rmst.py: independent pure-Python implementation (no numpy, no lifelines) -> output/xv_main.csv.
5. 03_results.py: assemble output/results.csv (one row per SPEC id), output/rmst_table.csv, claim rows from the sweep.
6. 04_figures.py: fig_km_area.png, fig_tail_sweep.png (matplotlib in .venv).
7. verify.sh week08; mismatch hypotheses if any FAIL.
8. 95_report.py -> report.html; RETRO.md; logs; usage end; commit.
