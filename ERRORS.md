# ERRORS - AI mistakes caught (one row per mistake, appended at once)

| week | what was wrong | how it was caught | how it was fixed | effect on results |
|---|---|---|---|---|
| week08 | Assumed the rmstcompsens main function was rmstSens (invented name); real export is diftimermst | R error "'rmstSens' is not an exported object" in 00_inspect_pkg.R | Listed getNamespaceExports first and used diftimermst | none (caught before any analysis) |
| week08 | Flattening code in 01_reference.R iterated names(x) on an unnamed list so the 28 diftimermst reference values were silently dropped | key count 28 instead of 56 and no sens/* keys in reference_r.csv | Iterate by index with fallback names | none (caught before SPEC targets were written) |
