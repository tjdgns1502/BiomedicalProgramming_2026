# Reference results: rmstcompsens::diftimermst on the package example data (tau = 24),
# plus survRM2 conventional RMST at tau_srt. Writes data/example.csv and output/reference_r.csv.
.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
suppressPackageStartupMessages({ library(rmstcompsens); library(survRM2) })
time  <- c(0.7,1.6,3.1,4.5,7.6,11,13.5,18.6,22.7,26.5,0.4,2.2,2.9,3.8,5.2,8.6,9.8,10.1,13.3,14.9)
event <- c(0,1,1,0,0,1,0,1,0,0,0,1,0,1,0,1,0,1,1,0)
arm   <- c(1,1,1,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0)
d <- data.frame(time, event, arm)
write.csv(d, "data/example.csv", row.names = FALSE)
a <- diftimermst(d, 24)
sink("output/reference_r_print.txt"); print(a); cat("\n---- str\n"); str(a); sink()
# flatten every numeric element into key,value
flat <- list()
walk <- function(x, key) {
  if (is.list(x) && !is.data.frame(x)) { nms <- names(x); if (is.null(nms)) nms <- as.character(seq_along(x))
    for (i in seq_along(x)) walk(x[[i]], paste0(key, "/", nms[i])) }
  else if (is.data.frame(x) || is.matrix(x)) {
    m <- as.matrix(x); rn <- rownames(m); cn <- colnames(m)
    if (is.null(rn)) rn <- seq_len(nrow(m)); if (is.null(cn)) cn <- seq_len(ncol(m))
    for (i in seq_len(nrow(m))) for (j in seq_len(ncol(m))) flat[[paste0(key, "/", rn[i], "/", cn[j])]] <<- m[i, j]
  } else if (is.numeric(x)) { nm <- names(x); if (is.null(nm)) nm <- seq_along(x)
    for (i in seq_along(x)) flat[[paste0(key, "/", nm[i])]] <<- x[i] }
}
walk(a, "sens")
tsrt <- max(d$time[d$arm == 0])
r2 <- rmst2(d$time, d$event, d$arm, tau = tsrt)
walk(list(unadjusted = r2$unadjusted.result, arm1 = r2$RMST.arm1$result, arm0 = r2$RMST.arm0$result), "conv")
out <- data.frame(key = names(flat), value = format(unlist(flat), digits = 15), stringsAsFactors = FALSE)
write.csv(out, "output/reference_r.csv", row.names = FALSE)
cat("tau_srt =", tsrt, " keys =", nrow(out), "\n")
cat("top-level names:", paste(names(a), collapse = " | "), "\n")
