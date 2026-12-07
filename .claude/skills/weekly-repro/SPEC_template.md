# weekNN SPEC

## Context
- Paper: <authors, year, journal, doi>
- Notice: <one-line summary>; language: <C|C++|Rust|R|Python>; cross-validation language/package: <...>
- Data: <source, size, access>; public code: <link or none>; reference: <paper | named code/package>

## Analysis choices
| choice | value | page / basis |
|---|---|---|
| example: exclusion | age < 20 removed | p.3 |
| example: model | logistic regression, survey weights | our assumption: weights not stated |

## Requirements
- [ ] Cross-validation of >= 1 key number in a second language/package
- [ ] Korean HTML report (report.html) with process diagram, paper/reference vs ours vs teammates, prompt/orchestration vs results, glossary
- [ ] AI errors this week logged in ERRORS.md (or a row stating none found)

## Required outputs
- SPEC.md
- PLAN.md
- output/results.csv
- report.html
- RETRO.md

## Targets
Default tolerances: counts abs 0; % abs 0.5; OR/HR/beta and CI bounds rel 0.05; "p < 0.001" -> lt 0.001;
reference-code targets abs at the printed precision (e.g. 0.005 for 2 decimals).
Types: abs |ours-ref| <= tol; rel |ours-ref| <= tol*|ref|; lt ours < ref. Source `xv:<id>` compares with our value for <id>.

| id | source | paper | tol | type |
|---|---|---|---|---|

## Mismatch notes

## Not reproducible
