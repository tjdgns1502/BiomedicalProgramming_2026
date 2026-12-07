lib <- Sys.getenv("R_LIBS_USER")
.libPaths(c(lib, .libPaths()))
need <- c("rmstcompsens", "survRM2", "survival")
miss <- need[!vapply(need, requireNamespace, logical(1), quietly = TRUE)]
if (length(miss)) install.packages(miss, lib = lib, repos = "https://cloud.r-project.org", quiet = TRUE)
for (p in need) cat(p, if (requireNamespace(p, quietly = TRUE)) as.character(packageVersion(p)) else "MISSING", "\n")
