# DECISIONS (date - decision - reason - revisit when)

## Carried over from the Windows setup (not re-reviewed)
- D1 - Structure A (single agent) by default; B/C/D only with logged evidence - token cost - when a week's evidence meets the SKILL thresholds
- D2 - Machine-checkable SPEC + scripts/verify.sh as the /goal stop condition; EXPLAINED instead of bending numbers - honest, automatic stop - if verify.sh misses a real requirement
- D3 - Subagent models fixed: plan-reviewer sonnet, doc-explorer haiku (in .claude/agents frontmatter) - cost/quality balance - if a reviewer misses method errors twice
- D4/D5 - Local model as reviewer and fine-tuning: not adopted - reviewer value is catching method errors; hand-off cost; no training data; task changes weekly - only if reviewer/explorer calls exceed 30% of weekly tokens for 3 weeks
- D6 - External plugins (TokenEconomizer, Headroom, efficient-claude, Claude Advisor, EGM, Deputy, pharma-skills, andrej-karpathy-skills, Superpowers, hallmark, analysis-workflow, sci-figures, claude-mem, jevfetch) reviewed 2026-11-15: install none - not needed - TokenEconomizer only as a 1-week trial after 2 weeks of USAGE.md baseline, with user approval
- D7 - GPU server only for heavy compute (simulation, bootstrap, deep learning; CPU > ~10 min), not for hosting models - no GPU locally - access details: TBD, ask the user once when first needed
- D8 - One self-contained Korean HTML report per week; no slides - course requirement - if the course changes it
- week08 lessons - check tools at setup; reference code can be the target; cross-validate with an independent implementation; run R/Python from script files, not long one-liners; look at every figure before using it

## Linux setup
- 2026-11-22 - Moved to Ubuntu 24.04.5 LTS (WSL2) at /home/tjdgns1502/biomed-repro, branch SeongHun - new machine - n/a
- 2026-11-22 - Toolchain: gcc/g++ 13.3.0, GNU Make 4.3, gfortran 13.3.0, R 4.3.3 (user lib ~/R/x86_64-pc-linux-gnu-library/4.3), Python 3.12.3 (.venv), cargo/rustc 1.75.0, poppler pdftotext/pdftoppm 24.02.0, git 2.43.0; awk -> gawk 5.2.1 (mawk 1.3.4 also installed) - verified by hello-world C/C++/Rust, R, venv Python, pdftotext page 1 - when a week needs a newer toolchain
- 2026-11-22 - verify.sh is tested under both mawk and gawk - Ubuntu default may be mawk - if awk changes
- 2026-11-22 - New week folders are named weekNN; older folders (2nd_weeks, 3rd_project, ...) left untouched - one naming scheme for scripts - n/a
- 2026-11-22 - .claude/ (skills, agents, templates) is now tracked in git; .claude/settings.local.json stays ignored - a machine change lost it once - n/a
- 2026-11-22 - .gitignore converted: removed the Windows "repo root is an R install" block; ignore .venv/, weekNN/input PDFs, .cache/, data/, code/bin/, cargo target/ - Linux layout - n/a
- 2026-11-22 - usage.sh counts transcripts of the workspace slug only; start Claude Code from the workspace root so the week is counted - slug rule - if sessions start elsewhere

## week08
- 2026-11-22 - week08 Structure A (no subagents) - n = 20 example data, one analysis family, reference code available; no B/C/D evidence - n/a
- 2026-11-22 - week08 reference = R rmstcompsens::diftimermst / survRM2 output (notice), tolerance abs 1e-6; paper Table 1 marked not reproducible (reconstructed data not released) - notice names the R reference - n/a
- 2026-11-22 - week08 cross-validation = pure-Python standard-library implementation (different integration scheme, NormalDist) - independent of both C and R code - n/a
- 2026-11-22 - week08 usage end run with USAGE_TRANSCRIPT_DIR=~/.claude/projects/-home-tjdgns1502 because this session was started in ~ - otherwise the workspace slug has no transcripts - start sessions in ~/biomed-repro from week09
