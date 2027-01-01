eval_optim <- function(req) {
  rosen <- function(p) (1 - p[1])^2 + 100 * (p[2] - p[1]^2)^2
  rosen_gr <- function(p) c(-2 * (1 - p[1]) - 400 * p[1] * (p[2] - p[1]^2), 200 * (p[2] - p[1]^2))
  himmel <- function(p) (p[1]^2 + p[2] - 11)^2 + (p[1] + p[2]^2 - 7)^2
  himmel_gr <- function(p) c(
    4 * p[1] * (p[1]^2 + p[2] - 11) + 2 * (p[1] + p[2]^2 - 7),
    2 * (p[1]^2 + p[2] - 11) + 4 * p[2] * (p[1] + p[2]^2 - 7)
  )
  r_rosen_bfgs <- optim(as.numeric(req$optim$rosen_x0), rosen, gr = rosen_gr, method = "BFGS", control = list(maxit = 2000, reltol = 1e-15))
  r_rosen_nm <- optim(as.numeric(req$optim$rosen_x0), rosen, method = "Nelder-Mead", control = list(maxit = 2000, reltol = 1e-13))
  r_himmel_bfgs <- optim(as.numeric(req$optim$himmel_x0), himmel, gr = himmel_gr, method = "BFGS", control = list(maxit = 2000, reltol = 1e-15))
  list(
    rosen_bfgs = list(params = as.numeric(r_rosen_bfgs$par), value = r_rosen_bfgs$value),
    rosen_nm = list(params = as.numeric(r_rosen_nm$par), value = r_rosen_nm$value),
    himmel_bfgs = list(params = as.numeric(r_himmel_bfgs$par), value = r_himmel_bfgs$value)
  )
}

eval_preprocess <- function(req) {
  x_sc <- as.numeric(req$preprocess$scale_x)
  list(
    zscore_r = as.numeric(scale(x_sc))
  )
}

eval_descriptive <- function(req) {
  xd <- as.numeric(req$descriptive$x)
  probs <- as.numeric(req$descriptive$probs)
  n_d <- length(xd)
  m2 <- mean((xd - mean(xd))^2)
  m3 <- mean((xd - mean(xd))^3)
  m4 <- mean((xd - mean(xd))^4)
  sk1 <- m3 / m2^(3 / 2)
  sk2 <- sk1 * sqrt(n_d * (n_d - 1)) / (n_d - 2)
  ku1 <- m4 / m2^2 - 3
  ku2 <- ((n_d + 1) * ku1 + 6) * (n_d - 1) / ((n_d - 2) * (n_d - 3))
  Mc <- to_mat(req$descriptive$m)
  list(
    mean = mean(xd),
    geometric_mean = exp(mean(log(xd))),
    harmonic_mean = n_d / sum(1 / xd),
    median = median(xd),
    variance = var(xd),
    variance_pop = var(xd) * (n_d - 1) / n_d,
    sd = sd(xd),
    sd_pop = sqrt(var(xd) * (n_d - 1) / n_d),
    mad_raw = mad(xd, constant = 1),
    iqr = IQR(xd),
    skewness = sk1,
    skewness_unbiased = sk2,
    kurtosis = ku1,
    kurtosis_unbiased = ku2,
    q_type1 = as.numeric(quantile(xd, probs, type = 1, names = FALSE)),
    q_type7 = as.numeric(quantile(xd, probs, type = 7, names = FALSE)),
    q_type8 = as.numeric(quantile(xd, probs, type = 8, names = FALSE)),
    cov = as.numeric(t(cov(Mc))),
    pearson = as.numeric(t(cor(Mc, method = "pearson"))),
    spearman = as.numeric(t(cor(Mc, method = "spearman"))),
    kendall = as.numeric(t(cor(Mc, method = "kendall")))
  )
}

eval_distributions <- function(req) {
  dist_out <- list()
  for (dc in req$distributions) {
    nm <- dc$dist
    tag <- if (!is.null(dc$tag)) dc$tag else nm
    pr <- as.numeric(dc$params)
    if (nm == "norm") {
      x <- as.numeric(dc$x); q <- as.numeric(dc$q); p <- as.numeric(dc$p)
      dist_out[[tag]] <- list(d = dnorm(x, pr[1], pr[2]), p = pnorm(q, pr[1], pr[2]), q = qnorm(p, pr[1], pr[2]))
    } else if (nm == "t") {
      x <- as.numeric(dc$x); q <- as.numeric(dc$q); p <- as.numeric(dc$p)
      dist_out[[tag]] <- list(d = dt(x, pr[1]), p = pt(q, pr[1]), q = qt(p, pr[1]))
    } else if (nm == "chisq") {
      x <- as.numeric(dc$x); q <- as.numeric(dc$q); p <- as.numeric(dc$p)
      dist_out[[tag]] <- list(d = dchisq(x, pr[1]), p = pchisq(q, pr[1]), q = qchisq(p, pr[1]))
    } else if (nm == "f") {
      x <- as.numeric(dc$x); q <- as.numeric(dc$q); p <- as.numeric(dc$p)
      dist_out[[tag]] <- list(d = df(x, pr[1], pr[2]), p = pf(q, pr[1], pr[2]), q = qf(p, pr[1], pr[2]))
    } else if (nm == "exp") {
      x <- as.numeric(dc$x); q <- as.numeric(dc$q); p <- as.numeric(dc$p)
      dist_out[[tag]] <- list(d = dexp(x, pr[1]), p = pexp(q, pr[1]), q = qexp(p, pr[1]))
    } else if (nm == "gamma") {
      x <- as.numeric(dc$x); q <- as.numeric(dc$q); p <- as.numeric(dc$p)
      dist_out[[tag]] <- list(d = dgamma(x, pr[1], rate = pr[2]), p = pgamma(q, pr[1], rate = pr[2]), q = qgamma(p, pr[1], rate = pr[2]))
    } else if (nm == "beta") {
      x <- as.numeric(dc$x); q <- as.numeric(dc$q); p <- as.numeric(dc$p)
      dist_out[[tag]] <- list(d = dbeta(x, pr[1], pr[2]), p = pbeta(q, pr[1], pr[2]), q = qbeta(p, pr[1], pr[2]))
    } else if (nm == "unif") {
      x <- as.numeric(dc$x); q <- as.numeric(dc$q); p <- as.numeric(dc$p)
      dist_out[[tag]] <- list(d = dunif(x, pr[1], pr[2]), p = punif(q, pr[1], pr[2]), q = qunif(p, pr[1], pr[2]))
    } else if (nm == "binom") {
      k <- as.numeric(dc$k); p <- as.numeric(dc$p)
      dist_out[[tag]] <- list(d = dbinom(k, pr[1], pr[2]), p = pbinom(k, pr[1], pr[2]), q = as.numeric(qbinom(p, pr[1], pr[2])))
    } else if (nm == "pois") {
      k <- as.numeric(dc$k); p <- as.numeric(dc$p)
      dist_out[[tag]] <- list(d = dpois(k, pr[1]), p = ppois(k, pr[1]), q = as.numeric(qpois(p, pr[1])))
    }
  }
  dist_out
}

eval_metrics <- function(req) {
  act <- as.numeric(req$metrics$actual)
  prd <- as.numeric(req$metrics$predicted)
  acc <- accuracy(prd, act)
  ll_m <- req$metrics$loglik; k_m <- req$metrics$k; n_m <- length(act); rss_m <- req$metrics$rss
  list(
    rmse = as.numeric(acc[1, "RMSE"]),
    mae = as.numeric(acc[1, "MAE"]),
    mape = as.numeric(acc[1, "MAPE"]),
    smape = 100 * mean(2 * abs(act - prd) / (abs(act) + abs(prd))),
    aic = -2 * ll_m + 2 * k_m,
    aicc = -2 * ll_m + 2 * k_m + 2 * k_m * (k_m + 1) / (n_m - k_m - 1),
    bic = -2 * ll_m + k_m * log(n_m),
    aic_rss = n_m * log(rss_m / n_m) + n_m * (1 + log(2 * pi)) + 2 * k_m
  )
}

eval_tukey <- function(p9) {
  tk_q <- as.numeric(p9$tukey$q)
  tk_p <- as.numeric(p9$tukey$p)
  list(
    p = as.numeric(ptukey(tk_q, nmeans = p9$tukey$nmeans, df = p9$tukey$df)),
    q = as.numeric(qtukey(tk_p, nmeans = p9$tukey$nmeans, df = p9$tukey$df))
  )
}
