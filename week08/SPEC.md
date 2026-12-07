# week08 SPEC

## Context
- Paper: Ueno K, Morita S. Sensitivity Analysis for Restricted Mean Survival Time When Survival Curves Have Divergent Tails. Ther Innov Regul Sci 2023;57:467-471. doi:10.1007/s43441-022-00484-z (commentary, 5 pages)
- Notice (input/과제 notice.png): week 8, C: survival analysis and RMST. Stats: right censoring, risk set, Kaplan-Meier, RMST, two-group difference and ratio, SE and CI.
  Data: official example of R package rmstcompsens (two groups; time, event/censor, arm; tau = 24).
  Figures/tables: KM curves with area up to tau; two-group RMST table; effect estimates and CI under tail-handling assumptions.
  Language: C (arrays and sorting, risk-set traversal, cumulative product, area).
  Verification: compare with R reference results (RMST, difference and ratio, CI, p); show how results change with the tail assumption.
- Language: C (main, code/02_rmst.c); cross-validation: Python from scratch (code/xv_rmst.py, standard library only)
- Data: rmstcompsens 0.1.5 help example, n = 20 (10 per arm), saved by code/01_reference.R to data/example.csv
- Reference: R output of rmstcompsens::diftimermst(data, 24) and survRM2::rmst2(tau = tau_srt) -> output/reference_r.csv (full precision)
- Public code: rmstcompsens on CRAN (paper p.469 says R code is in the supplement); checked once by install.

## Analysis choices
| choice | value | page / basis |
|---|---|---|
| tau_srt | largest observed time in the shorter arm (arm 0) = 14.9, censored | p.469 col 1; package doc |
| tau | 24 | notice |
| Method 1 | censored case at tau_srt is treated as an event at tau_srt | p.469 col 2 |
| Method 2 | censored case at tau_srt is moved to tau and treated as an event | p.469 col 2; package doc "extend observation time up to tau" |
| KM ties | events before censorings at the same time | our assumption: standard KM convention |
| RMST variance | sum over event times t_j <= tau of A_j^2 d_j / (Y_j (Y_j - d_j)), A_j = area under KM from t_j to tau; term = 0 when Y_j = d_j | our assumption: survRM2 convention (reference uses survRM2 internals) |
| CI / p (difference) | est +- z_{0.975} sqrt(V1 + V0); two-sided normal p | survRM2 convention |
| CI / p (ratio) | on log scale, SE = sqrt(V1/R1^2 + V0/R0^2) | survRM2 convention |
| Conventional analysis | survRM2-style RMST at tau = tau_srt = 14.9 | p.469 Results |
| Tail sweep (extra) | censored case at tau_srt replaced by an event at s, s = 14.9..24 by 0.1 | p.469 col 2 "any timepoint within the interval" |

## Requirements
- [x] Cross-validation of >= 1 key number in a second language/package
- [x] Korean HTML report (report.html) with process diagram, paper/reference vs ours vs teammates, prompt/orchestration vs results, glossary
- [x] AI errors this week logged in ERRORS.md (or a row stating none found)
- [x] C implementation of KM (sorting, risk-set traversal, cumulative product) and RMST area (code/02_rmst.c)
- [x] RMST per arm, difference and ratio with SE/CI/p for Method 1 and Method 2 at tau = 24 compared with R reference
- [x] Conventional RMST comparison at tau_srt compared with survRM2
- [x] Figure: KM curves with shaded area up to tau (output/fig_km_area.png)
- [x] Table: two-group RMST comparison (output/rmst_table.csv)
- [x] Figure: effect estimate and CI by tail assumption (output/fig_tail_sweep.png)

## Required outputs
- SPEC.md
- PLAN.md
- output/results.csv
- report.html
- RETRO.md
- code/02_rmst.c
- output/rmst_table.csv
- output/fig_km_area.png
- output/fig_tail_sweep.png

## Targets
Default tolerances: counts abs 0; % abs 0.5; OR/HR/beta and CI bounds rel 0.05; "p < 0.001" -> lt 0.001;
reference-code targets abs at the printed precision (R print shows >= 6 decimals -> abs 1e-6).
Types: abs |ours-ref| <= tol; rel |ours-ref| <= tol*|ref|; lt ours < ref. Source `xv:<id>` compares with our value for <id>.

| id | source | paper | tol | type |
|---|---|---|---|---|
| tau_srt | data (arm 0 max time) | 14.9 | 0 | abs |
| rmst1 | R diftimermst | 16.0466666666666669 | 1e-6 | abs |
| rmst1_se | R diftimermst | 3.0387398297791832 | 1e-6 | abs |
| rmst0_m1 | R diftimermst | 9.8190476190476179 | 1e-6 | abs |
| rmst0_m1_se | R diftimermst | 1.5925471118980816 | 1e-6 | abs |
| rmst0_m2 | R diftimermst | 11.6679365079365081 | 1e-6 | abs |
| rmst0_m2_se | R diftimermst | 2.8502847863060539 | 1e-6 | abs |
| diff_m1 | R diftimermst | 6.2276190476190489 | 1e-6 | abs |
| diff_m1_lo | R diftimermst | -0.4965560981050361 | 1e-6 | abs |
| diff_m1_hi | R diftimermst | 12.9517941933431331 | 1e-6 | abs |
| diff_m1_p | R diftimermst | 0.0694889231797227 | 1e-6 | abs |
| diff_m2 | R diftimermst | 4.3787301587301588 | 1e-6 | abs |
| diff_m2_lo | R diftimermst | -3.7870695368072553 | 1e-6 | abs |
| diff_m2_hi | R diftimermst | 12.5445298542675729 | 1e-6 | abs |
| diff_m2_p | R diftimermst | 0.2932643308049580 | 1e-6 | abs |
| ratio_m1 | R diftimermst | 1.6342386032977694 | 1e-6 | abs |
| ratio_m1_lo | R diftimermst | 1.0024999781957418 | 1e-6 | abs |
| ratio_m1_hi | R diftimermst | 2.6640756813933546 | 1e-6 | abs |
| ratio_m1_p | R diftimermst | 0.0488408680491391 | 1e-6 | abs |
| ratio_m2 | R diftimermst | 1.3752788812102079 | 1e-6 | abs |
| ratio_m2_lo | R diftimermst | 0.7504039092123542 | 1e-6 | abs |
| ratio_m2_hi | R diftimermst | 2.5204985979991243 | 1e-6 | abs |
| ratio_m2_p | R diftimermst | 0.3025599269123203 | 1e-6 | abs |
| conv_diff | R survRM2 tau=14.9 | 1.6853968253968254 | 1e-6 | abs |
| conv_diff_lo | R survRM2 tau=14.9 | -2.9132026999670915 | 1e-6 | abs |
| conv_diff_hi | R survRM2 tau=14.9 | 6.2839963507607424 | 1e-6 | abs |
| conv_diff_p | R survRM2 tau=14.9 | 0.4725531556807203 | 1e-6 | abs |
| conv_ratio | R survRM2 tau=14.9 | 1.1716456514710638 | 1e-6 | abs |
| conv_ratio_lo | R survRM2 tau=14.9 | 0.7601207743112817 | 1e-6 | abs |
| conv_ratio_hi | R survRM2 tau=14.9 | 1.8059676554095718 | 1e-6 | abs |
| conv_ratio_p | R survRM2 tau=14.9 | 0.4730322438940054 | 1e-6 | abs |
| claim_m1_max_diff | p.469 claim: max sweep difference minus Method 1 difference | 0 | 1e-9 | abs |
| claim_m2_min_diff | p.469 claim: Method 2 difference minus min sweep difference | 0 | 1e-9 | abs |
| claim_m1_min_p | p.469 claim: Method 1 p minus min sweep p | 0 | 1e-9 | abs |
| claim_m2_max_p | p.469 claim: max sweep p minus Method 2 p | 0 | 1e-9 | abs |
| xv_rmst0_m2 | xv:rmst0_m2 | - | 1e-9 | abs |
| xv_diff_m1_p | xv:diff_m1_p | - | 1e-9 | abs |
| xv_ratio_m2_hi | xv:ratio_m2_hi | - | 1e-9 | abs |
| xv_conv_diff | xv:conv_diff | - | 1e-9 | abs |

## Mismatch notes

## Not reproducible
- Paper Table 1 (p.470) numbers for Example 1 (TTD, atezolizumab, tau 18.7/28.7) and Example 2 (PFS, nivolumab+IPI, tau 7.5/13.8): patient data were reconstructed from published KM curves (Guyot algorithm) and are not released; the notice replaces them with the package example data. Paper values are shown in the report for context only.
