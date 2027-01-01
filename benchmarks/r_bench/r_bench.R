args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 5) {
  stop("Usage: r_bench.R <db_path> <workload> <warmup> <batches> <repeats>")
}

db_path <- normalizePath(args[1], mustWork = TRUE)
workload <- args[2]
warmup <- as.integer(args[3])
batches <- as.integer(args[4])
repeats <- as.integer(args[5])

suppressPackageStartupMessages({
  library(jsonlite)
  library(tseries)
  library(lmtest)
  library(forecast)
  library(microbenchmark)
})

# Load r_sqlite_bridge.dll relative to script or known path
script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
script_dir <- if (length(script_arg) > 0) dirname(sub("^--file=", "", script_arg[1])) else "benchmarks/r_bench"
dll_path <- file.path(script_dir, "r_sqlite_bridge.dll")
dyn.load(dll_path)

sql_open <- function(p) .Call("r_sqlite_open", p)
sql_query <- function(db, q) .Call("r_sqlite_query", db, q)
sql_close <- function(db) .Call("r_sqlite_close", db)

now_ns <- function() microbenchmark::get_nanotime()

rosenbrock <- function(x) (1 - x[1])^2 + 100 * (x[2] - x[1]^2)^2

run_workload <- function(db, w) {
  if (w == "linalg_chol_solve") {
    qa <- sql_query(db, "SELECT row_idx, col_idx, val FROM spd_matrix ORDER BY row_idx, col_idx")
    qb <- sql_query(db, "SELECT idx, b FROM spd_rhs ORDER BY idx")
    qr_df <- sql_query(db, "SELECT row_idx, col_idx, val FROM rect_matrix ORDER BY row_idx, col_idx")
    A <- matrix(qa$val, nrow = 64, ncol = 64, byrow = TRUE)
    b <- qb$b
    R <- matrix(qr_df$val, nrow = 200, ncol = 12, byrow = TRUE)
    U <- chol(A)
    x <- backsolve(U, forwardsolve(t(U), b))
    sv <- svd(R)
    s <- sv$d
    return(list(q = 3L, parity = list(x_head = as.numeric(x[1:5]), s_head = as.numeric(s[1:5]), x_norm = sqrt(sum(x^2)), s_sum = sum(s))))
  }

  if (w == "optim_bfgs_rosen") {
    res <- optim(c(-1.2, 1.0), rosenbrock, method = "BFGS", control = list(maxit = 1000, reltol = 1e-12, ndeps = c(1e-6, 1e-6)))
    return(list(q = 0L, parity = list(params = as.numeric(res$par), value = res$value)))
  }

  if (w == "preprocess_pipeline") {
    d <- sql_query(db, "SELECT idx, val FROM preprocess_series ORDER BY idx")
    raw <- d$val
    idx <- seq_along(raw)
    valid <- !is.na(raw)
    imp <- approx(x = idx[valid], y = raw[valid], xout = idx, rule = 2)$y
    qs <- as.numeric(quantile(imp, c(0.25, 0.75), names = FALSE))
    iqr_v <- qs[2] - qs[1]
    mask <- (imp < qs[1] - 1.5 * iqr_v) | (imp > qs[2] + 1.5 * iqr_v)
    z <- as.numeric(scale(imp))
    return(list(q = 1L, parity = list(outlier_count = sum(mask), z_head = z[1:5], z_sum_abs = sum(abs(z)))))
  }

  if (w == "descriptive_stats_cor") {
    d <- sql_query(db, "SELECT y, x1, x2, x3, x4, x5 FROM panel_data ORDER BY idx")
    M <- cbind(d$y, d$x1, d$x2, d$x3, d$x4, d$x5)
    col0 <- M[, 1]
    m <- mean(col0)
    s <- sd(col0)
    q75 <- as.numeric(quantile(col0, 0.75, names = FALSE))
    cmat <- cor(M, method = "pearson")
    return(list(q = 1L, parity = list(mean = m, sd = s, q75 = q75, cor_row0 = as.numeric(cmat[1, ]))))
  }

  if (w == "dist_normal_batch") {
    d <- sql_query(db, "SELECT x, p FROM dist_inputs ORDER BY idx")
    dv <- dnorm(d$x, mean = 2.0, sd = 1.5)
    pv <- pnorm(d$x, mean = 2.0, sd = 1.5)
    qv <- qnorm(d$p, mean = 2.0, sd = 1.5)
    return(list(q = 1L, parity = list(d_sum = sum(dv), p_sum = sum(pv), q_sum = sum(qv))))
  }

  if (w == "metrics_eval_batch") {
    d <- sql_query(db, "SELECT y, y_pred FROM panel_data ORDER BY idx")
    act <- d$y
    prd <- d$y_pred
    err <- act - prd
    n <- length(act)
    rss <- sum(err^2)
    rmse <- sqrt(rss / n)
    mae <- mean(abs(err))
    denom <- abs(act) + abs(prd)
    smape <- 100.0 * mean(ifelse(denom > 0, 2.0 * abs(err) / denom, 0.0))
    ll <- -0.5 * n * (log(2 * pi) + log(rss / n) + 1.0)
    k <- 6
    aic <- -2 * ll + 2 * k
    bic <- -2 * ll + k * log(n)
    return(list(q = 1L, parity = list(rmse = rmse, mae = mae, smape = smape, aic = aic, bic = bic)))
  }

  if (w == "tests_suite") {
    dts <- sql_query(db, "SELECT grp, val FROM twosample_data ORDER BY grp, idx")
    dpan <- sql_query(db, "SELECT y, x1, x2, x3, x4, x5 FROM panel_data WHERE idx < 200 ORDER BY idx")
    g1 <- dts$val[dts$grp == 0]
    g2 <- dts$val[dts$grp == 1]
    sw <- shapiro.test(g1)
    tt <- t.test(g1, g2, var.equal = FALSE, alternative = "two.sided")
    m_ols <- lm(dpan$y ~ dpan$x1 + dpan$x2 + dpan$x3 + dpan$x4 + dpan$x5)
    dw <- dwtest(m_ols, alternative = "two.sided")
    return(list(q = 2L, parity = list(
      sw_stat = as.numeric(sw$statistic), sw_p = sw$p.value,
      t_stat = as.numeric(tt$statistic), t_p = tt$p.value,
      dw_stat = as.numeric(dw$statistic), dw_p = as.numeric(dw$p.value)
    )))
  }

  if (w == "reg_ols_ridge") {
    d <- sql_query(db, "SELECT y, x1, x2, x3, x4, x5 FROM panel_data ORDER BY idx")
    y <- d$y
    X <- cbind(d$x1, d$x2, d$x3, d$x4, d$x5)
    n <- length(y)
    m_ols <- lm(y ~ X)
    r2 <- summary(m_ols)$r.squared

    xm <- colMeans(X)
    ym <- mean(y)
    Xc <- sweep(X, 2, xm, "-")
    yc <- y - ym
    xs <- sqrt(colMeans(Xc^2))
    Xs <- sweep(Xc, 2, xs, "/")
    lam <- 0.5
    b_ridge <- as.numeric(solve(crossprod(Xs) + n * lam * diag(ncol(X)), crossprod(Xs, yc))) / xs
    b0_ridge <- ym - sum(xm * b_ridge)
    return(list(q = 1L, parity = list(
      ols_coef = as.numeric(coef(m_ols)),
      ols_r2 = r2,
      ridge_intercept = b0_ridge,
      ridge_coef = b_ridge
    )))
  }

  if (w == "ts_stl_arima") {
    d <- sql_query(db, "SELECT y FROM timeseries_monthly ORDER BY t")
    y <- d$y
    acf_v <- as.numeric(acf(y, lag.max = 24, plot = FALSE)$acf)
    st <- stl(ts(y, frequency = 12), s.window = 7, robust = FALSE)
    seas <- as.numeric(st$time.series[, "seasonal"])
    trnd <- as.numeric(st$time.series[, "trend"])
    fit <- arima(y, order = c(1, 0, 1), include.mean = TRUE, method = "ML")
    fc <- predict(fit, n.ahead = 12)
    return(list(q = 1L, parity = list(
      acf_head = acf_v[1:6],
      stl_seas_head = seas[1:6],
      stl_trend_head = trnd[1:6],
      ar = as.numeric(coef(fit)[1]),
      ma = as.numeric(coef(fit)[2]),
      intercept = as.numeric(coef(fit)[3]),
      loglik = fit$loglik,
      fc_head = as.numeric(fc$pred)[1:4]
    )))
  }

  if (w == "ts_garch_11") {
    d <- sql_query(db, "SELECT ret FROM garch_returns ORDER BY t")
    eps <- d$ret
    eps2 <- eps^2
    n <- length(eps2)
    v0 <- mean(eps2)
    ln2pi <- log(2 * pi)

    unpack_eta <- function(eta) {
      e0 <- max(-50, min(30, eta[1]))
      om <- exp(e0)
      e1 <- max(-40, min(40, eta[2]))
      e2 <- max(-40, min(40, eta[3]))
      mx <- max(0, e1, e2)
      den <- exp(-mx) + exp(e1 - mx) + exp(e2 - mx)
      c(om, exp(e1 - mx) / den, exp(e2 - mx) / den)
    }

    nll <- function(eta) {
      pars <- unpack_eta(eta)
      om <- pars[1]; a1 <- pars[2]; b1 <- pars[3]
      s2 <- v0
      ll <- 0
      for (t in 1:n) {
        e2_lag <- if (t == 1) v0 else eps2[t - 1]
        s2 <- om + a1 * e2_lag + b1 * s2
        if (!is.finite(s2) || s2 <= 1e-30) return(1e30)
        ll <- ll - 0.5 * (ln2pi + log(s2) + eps2[t] / s2)
      }
      -ll
    }

    pack_eta <- function(om, a1, b1) {
      rem <- max(1e-6, 1 - a1 - b1)
      c(log(om), log(a1 / rem), log(b1 / rem))
    }

    starts <- list(
      pack_eta(0.05 * v0, 0.05, 0.90),
      pack_eta(0.15 * v0, 0.15, 0.70),
      pack_eta(0.50 * v0, 0.10, 0.40),
      pack_eta(0.10 * v0, 0.10, 0.80)
    )
    best <- NULL
    for (st in starts) {
      cand <- optim(st, nll, method = "BFGS", control = list(maxit = 1000, reltol = 1e-10))
      if (is.null(best) || cand$value < best$value) best <- cand
    }
    pars <- unpack_eta(best$par)
    om <- pars[1]; a1 <- pars[2]; b1 <- pars[3]
    ll <- -best$value
    s2 <- v0
    for (t in 1:n) {
      e2_lag <- if (t == 1) v0 else eps2[t - 1]
      s2 <- om + a1 * e2_lag + b1 * s2
    }
    v_cur <- om + a1 * eps2[n] + b1 * s2
    return(list(q = 1L, parity = list(omega = om, alpha = a1, beta = b1, loglik = ll, vol0 = sqrt(v_cur))))
  }

  if (w == "multi_pca_kmeans_boot") {
    d <- sql_query(db, "SELECT y, x1, x2, x3, x4, x5 FROM panel_data ORDER BY idx")
    M <- cbind(d$y, d$x1, d$x2, d$x3, d$x4, d$x5)
    pc <- prcomp(M, center = TRUE, scale. = TRUE)
    scores <- pc$x[, 1:3, drop = FALSE]
    set.seed(42)
    km <- kmeans(scores, centers = 3, iter.max = 50, nstart = 3)
    col0 <- M[, 1]
    n <- length(col0)
    boot_est <- mean(col0)
    reps <- replicate(200, mean(col0[sample.int(n, n, replace = TRUE)]))
    boot_se <- sd(reps)
    return(list(q = 1L, parity = list(
      sdev = as.numeric(pc$sdev[1:3]),
      inertia = km$tot.withinss,
      boot_est = boot_est,
      boot_se = boot_se
    )))
  }

  if (w == "viz_report_e2e") {
    d <- sql_query(db, "SELECT y, x_cov FROM timeseries_monthly ORDER BY t")
    cols <- list(y = d$y, x_cov = d$x_cov)
    n <- length(d$y)
    # Stage 1: Column audit (linear impute + IQR 1.5 outlier detection + aligned re-impute)
    audits <- list()
    summaries <- list()
    for (nm in names(cols)) {
      raw <- cols[[nm]]
      idx_all <- seq_len(n)
      fin <- is.finite(raw)
      imp <- if (all(fin)) raw else approx(idx_all[fin], raw[fin], xout = idx_all, rule = 2)$y
      qs <- as.numeric(quantile(imp, c(0.25, 0.75), names = FALSE))
      iqr_v <- qs[2] - qs[1]
      mask <- (imp < qs[1] - 1.5 * iqr_v) | (imp > qs[2] + 1.5 * iqr_v)
      clean <- if (any(!mask)) imp[!mask] else imp
      aligned <- if (!any(mask) || all(mask)) imp else approx(idx_all[!mask], imp[!mask], xout = idx_all, rule = 2)$y
      # Stage 2: Summary & normality
      mc <- mean(clean); sdc <- sd(clean)
      qsc <- as.numeric(quantile(clean, c(0, 0.25, 0.5, 0.75, 1), names = FALSE))
      m2 <- mean((clean - mc)^2); m3 <- mean((clean - mc)^3); m4 <- mean((clean - mc)^4)
      sk <- m3 / (m2^1.5); ku <- m4 / (m2^2) - 3
      sw <- shapiro.test(clean)
      jb <- jarque.bera.test(clean)
      audits[[nm]] <- list(n_miss = sum(!fin), n_out = sum(mask), clean = clean, aligned = aligned)
      summaries[[nm]] <- list(mean = mc, sd = sdc, min = qsc[1], q1 = qsc[2], med = qsc[3], q3 = qsc[4], max = qsc[5], iqr = qsc[4] - qsc[2], skew = sk, kurt = ku, sw_w = as.numeric(sw$statistic), sw_p = sw$p.value, jb_s = as.numeric(jb$statistic), jb_p = jb$p.value)
    }
    # Stage 3: Pearson & Spearman correlations + p-values
    M_al <- cbind(audits$y$aligned, audits$x_cov$aligned)
    cor_p <- cor(M_al, method = "pearson")
    cor_s <- cor(M_al, method = "spearman")
    ct_p <- cor.test(audits$y$aligned, audits$x_cov$aligned, method = "pearson")
    ct_s <- suppressWarnings(cor.test(audits$y$aligned, audits$x_cov$aligned, method = "spearman"))
    cor_yx <- cor_p[1, 2]

    # Stage 4: Robust STL (period=12, s.window=7) + ADF + KPSS
    y_al <- audits$y$aligned
    st <- stl(ts(y_al, frequency = 12), s.window = 7, robust = TRUE, inner = 2, outer = 15)
    tr_v <- as.numeric(st$time.series[, "trend"])
    se_v <- as.numeric(st$time.series[, "seasonal"])
    rm_v <- as.numeric(st$time.series[, "remainder"])
    adf_r <- suppressWarnings(adf.test(y_al))
    kp_r <- suppressWarnings(kpss.test(y_al, null = "Level", lshort = TRUE))

    # Stage 5: Multi-candidate forecast selection (10 candidates matching Blood Auto-EDA)
    h <- 12
    cands <- list()
    add_cand <- function(nm, aicc_v, aic_v, rmse_v, mae_v, mean_v, lo80, hi80, lo95, hi95) {
      cands[[length(cands) + 1]] <<- list(name = nm, aicc = aicc_v, aic = aic_v, rmse = rmse_v, mae = mae_v, mean = mean_v, lo80 = lo80, hi80 = hi80, lo95 = lo95, hi95 = hi95)
    }
    aicc_calc <- function(aic_v, n_obs, k_p) if (n_obs > k_p + 1) aic_v + 2 * k_p * (k_p + 1) / (n_obs - k_p - 1) else Inf
    try({ f1 <- ses(y_al, h = h); e1 <- y_al - as.numeric(fitted(f1)); add_cand("SES", aicc_calc(f1$model$aic, n, 3), f1$model$aic, sqrt(mean(e1^2)), mean(abs(e1)), as.numeric(f1$mean), as.numeric(f1$lower[,1]), as.numeric(f1$upper[,1]), as.numeric(f1$lower[,2]), as.numeric(f1$upper[,2])) }, silent = TRUE)
    try({ f2 <- holt(y_al, h = h, damped = FALSE); e2 <- y_al - as.numeric(fitted(f2)); add_cand("Holt", aicc_calc(f2$model$aic, n, 5), f2$model$aic, sqrt(mean(e2^2)), mean(abs(e2)), as.numeric(f2$mean), as.numeric(f2$lower[,1]), as.numeric(f2$upper[,1]), as.numeric(f2$lower[,2]), as.numeric(f2$upper[,2])) }, silent = TRUE)
    try({ f3 <- holt(y_al, h = h, damped = TRUE); e3 <- y_al - as.numeric(fitted(f3)); add_cand("Holt (Damped)", aicc_calc(f3$model$aic, n, 6), f3$model$aic, sqrt(mean(e3^2)), mean(abs(e3)), as.numeric(f3$mean), as.numeric(f3$lower[,1]), as.numeric(f3$upper[,1]), as.numeric(f3$lower[,2]), as.numeric(f3$upper[,2])) }, silent = TRUE)
    try({
      hw_m <- HoltWinters(ts(y_al, frequency = 12), seasonal = "additive")
      hw_p <- predict(hw_m, n.ahead = h, prediction.interval = TRUE, level = 0.95)
      hw_e <- as.numeric(residuals(hw_m)); hw_sig <- sqrt(mean(hw_e^2))
      hw_aic <- n * log(mean(hw_e^2)) + n * (1 + log(2 * pi)) + 2 * 16
      hw_m_v <- as.numeric(hw_p[, "fit"])
      z80 <- qnorm(0.9); z95 <- qnorm(0.975); sq_s <- sqrt(seq_len(h))
      add_cand("Holt-Winters (Additive)", aicc_calc(hw_aic, n, 16), hw_aic, hw_sig, mean(abs(hw_e)), hw_m_v, hw_m_v - z80 * hw_sig * sq_s, hw_m_v + z80 * hw_sig * sq_s, as.numeric(hw_p[, "lwr"]), as.numeric(hw_p[, "upr"]))
    }, silent = TRUE)
    ar_specs <- list(
      list(nm = "ARIMA(1,0,0)", ord = c(1, 0, 0), seas = c(0, 0, 0), inc = TRUE),
      list(nm = "ARIMA(0,1,1)", ord = c(0, 1, 1), seas = c(0, 0, 0), inc = FALSE),
      list(nm = "ARIMA(1,1,0)", ord = c(1, 1, 0), seas = c(0, 0, 0), inc = FALSE),
      list(nm = "ARIMA(1,1,1)", ord = c(1, 1, 1), seas = c(0, 0, 0), inc = FALSE),
      list(nm = "SARIMA(1,1,0)(1,0,0)[12]", ord = c(1, 1, 0), seas = c(1, 0, 0), inc = FALSE),
      list(nm = "SARIMA(0,1,1)(0,1,1)[12]", ord = c(0, 1, 1), seas = c(0, 1, 1), inc = FALSE)
    )
    for (sp in ar_specs) {
      try({
        am <- arima(ts(y_al, frequency = 12), order = sp$ord, seasonal = list(order = sp$seas, period = 12), include.mean = sp$inc, method = "ML")
        pr <- predict(am, n.ahead = h)
        rs <- as.numeric(am$residuals)
        k_p <- length(coef(am)) + 1
        m_v <- as.numeric(pr$pred); se_f <- as.numeric(pr$se)
        add_cand(sp$nm, aicc_calc(am$aic, n - sp$ord[2] - 12 * sp$seas[2], k_p), am$aic, sqrt(mean(rs^2)), mean(abs(rs)), m_v, m_v - 1.28155 * se_f, m_v + 1.28155 * se_f, m_v - 1.95996 * se_f, m_v + 1.95996 * se_f)
      }, silent = TRUE)
    }
    best_i <- which.min(sapply(cands, function(c) c$aicc))
    win <- cands[[best_i]]

    # Stage 6: 5 SVG strings + full Markdown report string
    hs <- hist(y_al, breaks = 12, plot = FALSE); kd <- density(y_al)
    pts_kde <- paste(sprintf("%.1f,%.1f", 60 + 680 * (kd$x - min(kd$x)) / (max(kd$x) - min(kd$x)), 380 - 300 * kd$y / max(kd$y)), collapse = " ")
    svg_hist <- paste0('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="800" height="440">', paste(sprintf('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#4c78a8"/>', 60 + 680 * (hs$breaks[-length(hs$breaks)] - min(hs$breaks)) / diff(range(hs$breaks)), 380 - 300 * hs$density / max(kd$y, hs$density), 680 / length(hs$counts) * 0.9, 300 * hs$density / max(kd$y, hs$density)), collapse = ""), '<polyline fill="none" stroke="#e45756" stroke-width="2" points="', pts_kde, '"/></svg>')
    qq <- qqnorm(y_al, plot.it = FALSE)
    svg_qq <- paste0('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="760" height="440">', paste(sprintf('<circle cx="%.1f" cy="%.1f" r="2.5" fill="#4c78a8"/>', 60 + 640 * (qq$x - min(qq$x)) / diff(range(qq$x)), 380 - 320 * (qq$y - min(qq$y)) / diff(range(qq$y))), collapse = ""), '</svg>')
    svg_corr <- sprintf('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="480" height="420"><rect x="80" y="60" width="120" height="120" fill="#2166ac"/><rect x="200" y="60" width="120" height="120" fill="#4393c3"/><rect x="80" y="180" width="120" height="120" fill="#4393c3"/><rect x="200" y="180" width="120" height="120" fill="#2166ac"/><text x="260" y="120">%.3f</text></svg>', cor_yx)
    pts_tr <- paste(sprintf("%.1f,%.1f", 60 + 680 * (0:(n - 1)) / (n - 1), 200 - 120 * (tr_v - min(tr_v)) / max(1e-9, diff(range(tr_v)))), collapse = " ")
    pts_se <- paste(sprintf("%.1f,%.1f", 60 + 680 * (0:(n - 1)) / (n - 1), 360 - 120 * (se_v - min(se_v)) / max(1e-9, diff(range(se_v)))), collapse = " ")
    pts_rm <- paste(sprintf("%.1f,%.1f", 60 + 680 * (0:(n - 1)) / (n - 1), 520 - 120 * (rm_v - min(rm_v)) / max(1e-9, diff(range(rm_v)))), collapse = " ")
    svg_dec <- paste0('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="800" height="580"><polyline fill="none" stroke="#1f77b4" points="', pts_tr, '"/><polyline fill="none" stroke="#2ca02c" points="', pts_se, '"/><polyline fill="none" stroke="#d62728" points="', pts_rm, '"/></svg>')
    all_y_fc <- c(y_al, win$lo95, win$hi95); yr <- range(all_y_fc)
    pts_obs <- paste(sprintf("%.1f,%.1f", 60 + 680 * (0:(n - 1)) / (n + h - 1), 380 - 300 * (y_al - yr[1]) / diff(yr)), collapse = " ")
    pts_fc <- paste(sprintf("%.1f,%.1f", 60 + 680 * (n:(n + h - 1)) / (n + h - 1), 380 - 300 * (win$mean - yr[1]) / diff(yr)), collapse = " ")
    svg_fc <- paste0('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="800" height="440"><polyline fill="none" stroke="#333333" stroke-width="1.5" points="', pts_obs, '"/><polyline fill="none" stroke="#d62728" stroke-width="2" points="', pts_fc, '"/></svg>')

    cand_rows <- paste(sapply(cands, function(c) sprintf("| %s | %.2f | %.2f | %.4f | %.4f |", c$name, c$aicc, c$aic, c$rmse, c$mae)), collapse = "\n")
    md <- paste0(
      "# Informe Automático: timeseries_monthly\n\n",
      "## 1. Resumen Ejecutivo\nFilas: ", n, ", Columnas: 2. Modelo seleccionado: ", win$name, ".\n\n",
      "## 2. Auditoría y Limpieza de Datos\n- y: faltantes=", audits$y$n_miss, ", outliers=", audits$y$n_out, "\n- x_cov: faltantes=", audits$x_cov$n_miss, ", outliers=", audits$x_cov$n_out, "\n\n",
      "## 3. Diagnóstico Distribucional y Normalidad\n- y: media=", sprintf("%.4f", summaries$y$mean), ", sd=", sprintf("%.4f", summaries$y$sd), ", SW W=", sprintf("%.4f", summaries$y$sw_w), ", JB=", sprintf("%.4f", summaries$y$jb_s), "\n\n",
      "## 4. Análisis de Relaciones y Correlaciones\n- Pearson r=", sprintf("%.4f", cor_yx), " (p=", sprintf("%.4g", ct_p$p.value), "), Spearman rho=", sprintf("%.4f", cor_s[1, 2]), " (p=", sprintf("%.4g", ct_s$p.value), ")\n\n",
      "## 5. Series Temporales y Desestacionalización\n- Periodo=12 (STL robusto), ADF=", sprintf("%.4f", as.numeric(adf_r$statistic)), ", KPSS=", sprintf("%.4f", as.numeric(kp_r$statistic)), "\n\n",
      "## 6. Auto-Selección de Modelo y Pronóstico\n| Modelo | AICc | AIC | RMSE | MAE |\n|---|---:|---:|---:|---:|\n", cand_rows, "\n"
    )
    return(list(q = 1L, parity = list(
      mean = summaries$y$mean, sd = summaries$y$sd, cor = cor_yx,
      adf_stat = as.numeric(adf_r$statistic), kpss_stat = as.numeric(kp_r$statistic),
      fc0 = win$mean[1], n_candidates = length(cands), n_svgs = 5L,
      svg_len = nchar(svg_fc), md_len = nchar(md)
    )))
  }

  stop(paste("Unknown workload:", w))
}

db <- sql_open(db_path)
tryCatch({
  if (warmup > 0) {
    for (i in seq_len(warmup)) {
      res <- run_workload(db, workload)
    }
  }
  batch_ms <- numeric(batches)
  last_res <- NULL
  for (b in seq_len(batches)) {
    t0 <- now_ns()
    for (r in seq_len(repeats)) {
      last_res <- run_workload(db, workload)
    }
    t1 <- now_ns()
    batch_ms[b] <- ((t1 - t0) / 1e6) / repeats
  }
  avg_ms <- mean(batch_ms)
  max_ms <- max(batch_ms)
  ops_per_sec <- if (avg_ms > 0) 1000.0 / avg_ms else 0.0
  out <- list(
    language = "R",
    workload = workload,
    warmup = warmup,
    batches = batches,
    repeats = repeats,
    avg_ms = avg_ms,
    max_ms = max_ms,
    ops_per_sec = ops_per_sec,
    db_queries = last_res$q,
    parity = last_res$parity
  )
  cat(toJSON(out, digits = 16, auto_unbox = TRUE), "\n")
}, finally = {
  sql_close(db)
})
