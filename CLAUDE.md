# Biomedical Science Programming - weekly paper reproduction (Ubuntu 24.04)

## Layout
- weekNN/input/   notice + paper: read-only originals (PDFs git-ignored)
- weekNN/code/    numbered scripts (01_data.R, 02_model.c, xv_*.py, 95_report.py); binaries -> code/bin/ (ignored)
- weekNN/data/    downloaded/derived data (ignored; re-created by the 01_ script)
- weekNN/output/  full results + figures + results.csv (id,value,cause; written by code only)
- weekNN/.cache/  extracted paper text (ignored)
- weekNN/{SPEC,PLAN,RETRO}.md, weekNN/report.html
- Root: STATE.md ERRORS.md USAGE.md DECISIONS.md; scripts/verify.sh, scripts/usage.sh
- Procedure: .claude/skills/weekly-repro/SKILL.md; agents: .claude/agents/{plan-reviewer,doc-explorer}.md
- Older folders (2nd_weeks, 3rd_project, 4th_weeks, ...) are history.

## Toolchain
- C: gcc -O2 -Wall -o code/bin/x code/x.c -lm | C++: g++ -O2 -std=c++17 -o code/bin/x code/x.cpp
- Rust: rustc -O -o code/bin/x code/x.rs, or cargo project in code/<name>/ (target/ ignored)
- R: Rscript code/x.R; packages from CRAN into R_LIBS_USER (install.packages(p, lib=Sys.getenv("R_LIBS_USER")))
- Python: .venv/bin/python code/x.py; .venv/bin/pip install <pkg> (system pip is blocked, PEP 668)
- PDF: pdftotext -layout -f A -l B in.pdf weekNN/.cache/pA-B.txt; pdftoppm -png -r 100 -f N -l N for figures
- Run R/Python from script files, never long one-liners. Language when the notice is silent: C.

## Start / resume
- Start: /goal weekNN: run the weekly-repro skill until `bash scripts/verify.sh weekNN` prints VERDICT: PASS, weekNN/report.html exists and USAGE.md has a weekNN row
- Resume: same /goal line. Read STATE.md only, then the file its next action names.

## Report rules
- One self-contained Korean weekNN/report.html from code (95_report.*), starting from report_template.html
- Figures base64-embedded, no CDN; phone width without horizontal scroll
- Every number in the text comes from output files; look at every figure before using it

## Language
- Reply to the user, report.html and RETRO.md in Korean
- Code, file names, comments, ids, SPEC/PLAN/logs in English

## Token rules
- Never print data files, full tables, logs, or transcript content into the conversation;
  scripts print <= 20 summary lines and write full results to files
- Do not read the same file twice; copy what later steps need into SPEC.md or STATE.md
- Read PDFs by page range; never read a whole codebook yourself (use doc-explorer)
- Do not switch models with /model mid-session; subagent models live in .claude/agents/*.md
- Structure A (single agent) by default; B/C/D only with evidence logged in DECISIONS.md

## Prohibitions
- Never change numbers, code, or tolerances to match the paper or reference;
  report mismatches as they are, with a cause (EXPLAINED)
- Never edit results.csv by hand. Never tick a SPEC requirement before its proof file exists
- Never modify weekNN/input/ originals, scripts/verify.sh during a week, or earlier weeks' folders
- Never install plugins, MCP servers, or system packages without approval (R/Python packages are allowed)
- Never commit input/ PDFs, extracted paper text, data/, or binaries
