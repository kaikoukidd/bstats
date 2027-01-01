load_ref_packages <- function() {
  suppressPackageStartupMessages({
    library(jsonlite)
    library(forecast)
    library(tseries)
    library(lmtest)
    library(car)
    library(sandwich)
    library(MASS)
    library(TTR)
    library(urca)
  })
}

to_mat <- function(obj) {
  matrix(as.numeric(obj$data), nrow = obj$rows, ncol = obj$cols, byrow = TRUE)
}
