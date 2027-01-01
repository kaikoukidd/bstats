# Dispatcher/entrypoint for R 4.4.1 comparative reference evaluations.
# Reads a single JSON bundle from stdin and emits reference outputs as JSON on stdout.

args_all <- commandArgs(trailingOnly = FALSE)
file_arg <- args_all[grepl("^--file=", args_all)]
script_dir <- if (length(file_arg) > 0) dirname(sub("^--file=", "", file_arg[1])) else "tests/compare"

source(file.path(script_dir, "ref_common.R"), local = FALSE)
source(file.path(script_dir, "ref_descriptive_dist.R"), local = FALSE)
source(file.path(script_dir, "ref_hypothesis.R"), local = FALSE)
source(file.path(script_dir, "ref_timeseries.R"), local = FALSE)
source(file.path(script_dir, "ref_regression.R"), local = FALSE)
source(file.path(script_dir, "ref_multivariate_resamp.R"), local = FALSE)

load_ref_packages()

raw_in <- paste(readLines(file("stdin"), warn = FALSE), collapse = "\n")
req <- fromJSON(raw_in, simplifyVector = TRUE, simplifyDataFrame = FALSE)

out <- list(
  optim = eval_optim(req),
  preprocess = eval_preprocess(req),
  descriptive = eval_descriptive(req),
  distributions = eval_distributions(req),
  metrics = eval_metrics(req),
  tests = eval_tests(req),
  timeseries = eval_timeseries(req),
  regression = eval_regression(req),
  multivariate = eval_multivariate(req)
)

p9 <- req$phase9
if (!is.null(p9)) {
  out$tukey <- eval_tukey(p9)
  out$reg_p9 <- eval_regression_p9(p9)
  out$test_p9 <- eval_tests_p9(p9)
  out$ts_p9 <- eval_timeseries_p9(p9)
}

cat(toJSON(out, digits = 16, auto_unbox = TRUE, na = "null", null = "null"), "\n")
