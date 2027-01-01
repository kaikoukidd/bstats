eval_timeseries <- function(req) {
  ts_req <- req$timeseries
  x_ops <- as.numeric(ts_req$ops_x)
  x_dec <- as.numeric(ts_req$dec_x)
  x_stl <- as.numeric(ts_req$stl_x)
  y_stat <- as.numeric(ts_req$y_stat)
  x_sm <- as.numeric(ts_req$sm_x)
  lh_v <- as.numeric(ts_req$lh)
  ap_v <- as.numeric(ts_req$log_ap)
  g_eps <- as.numeric(ts_req$garch_eps)

  ts_dec <- ts(x_dec, frequency = 4)
  dec_add <- decompose(ts_dec, type = "additive")
  dec_mul <- decompose(ts_dec, type = "multiplicative")
  st_nr <- stl(ts(x_stl, frequency = 4), s.window = 7, robust = FALSE)
  st_rb <- stl(ts(x_stl, frequency = 4), s.window = 7, robust = TRUE, inner = 2, outer = 15)

  adf_r <- suppressWarnings(adf.test(y_stat))
  kp_r <- suppressWarnings(kpss.test(y_stat, null = "Level", lshort = TRUE))
  lb_r <- Box.test(y_stat, lag = 6, type = "Ljung-Box", fitdf = 0)
  bp_r <- Box.test(y_stat, lag = 6, type = "Box-Pierce", fitdf = 0)

  f_ses <- ses(x_sm, h = 4)
  f_holt <- holt(x_sm, h = 4, damped = FALSE)
  hw_add <- HoltWinters(ts_dec, seasonal = "additive")
  hw_mul <- HoltWinters(ts_dec, seasonal = "multiplicative")

  ar21 <- arima(lh_v, order = c(2, 0, 1), method = "ML")
  ar21_pr <- predict(ar21, n.ahead = 4)
  sar <- arima(ts(ap_v, frequency = 12), order = c(0, 1, 1), seasonal = list(order = c(0, 1, 1), period = 12), method = "ML")
  sar_pr <- predict(sar, n.ahead = 6)

  g_fit <- suppressWarnings(garch(g_eps, order = c(1, 1), trace = FALSE))

  list(
    diff1 = as.numeric(diff(x_ops, lag = 1, differences = 1)),
    acf = as.numeric(acf(x_ops, lag.max = 5, plot = FALSE)$acf),
    pacf = as.numeric(pacf(x_ops, lag.max = 5, plot = FALSE)$acf),
    sma = as.numeric(SMA(x_ops, n = 3)),
    dec_add_seasonal = as.numeric(dec_add$seasonal),
    dec_add_trend = as.numeric(dec_add$trend),
    dec_mul_seasonal = as.numeric(dec_mul$seasonal),
    stl_nr_seasonal = as.numeric(st_nr$time.series[, "seasonal"]),
    stl_nr_trend = as.numeric(st_nr$time.series[, "trend"]),
    stl_rb_seasonal = as.numeric(st_rb$time.series[, "seasonal"]),
    stl_rb_remainder = as.numeric(st_rb$time.series[, "remainder"]),
    adf = list(stat = as.numeric(adf_r$statistic), p = adf_r$p.value),
    kpss = list(stat = as.numeric(kp_r$statistic), p = kp_r$p.value),
    ljung_box = list(stat = as.numeric(lb_r$statistic), p = lb_r$p.value),
    box_pierce = list(stat = as.numeric(bp_r$statistic), p = bp_r$p.value),
    ses_mean = as.numeric(f_ses$mean),
    holt_mean = as.numeric(f_holt$mean),
    hw_add_mean = as.numeric(predict(hw_add, n.ahead = 4)),
    hw_mul_mean = as.numeric(predict(hw_mul, n.ahead = 4)),
    ar21 = list(
      ar = as.numeric(coef(ar21)[1:2]),
      ma = as.numeric(coef(ar21)[3]),
      intercept = as.numeric(coef(ar21)[4]),
      loglik = ar21$loglik,
      aic = ar21$aic,
      sigma2 = ar21$sigma2,
      pred = as.numeric(ar21_pr$pred),
      se = as.numeric(ar21_pr$se)
    ),
    sarima = list(
      ma = as.numeric(coef(sar)[1]),
      sma = as.numeric(coef(sar)[2]),
      loglik = sar$loglik,
      aic = sar$aic,
      sigma2 = sar$sigma2,
      pred = as.numeric(sar_pr$pred),
      se = as.numeric(sar_pr$se)
    ),
    garch = list(
      coef = as.numeric(coef(g_fit)),
      loglik = as.numeric(logLik(g_fit))
    )
  )
}

eval_timeseries_p9 <- function(p9) {
  tsx <- as.numeric(p9$ts$x)
  tsy <- as.numeric(p9$ts$y)
  ts_xm <- to_mat(p9$ts$x_mat)
  vy <- to_mat(p9$ts$var_y)
  ax_y <- as.numeric(p9$ts$ax_y)
  ax_x <- to_mat(p9$ts$ax_x)
  ax_new <- to_mat(p9$ts$ax_new)

  ccf_r <- ccf(tsx, tsy, lag.max = 4, plot = FALSE)
  ppa_r <- suppressWarnings(pp.test(tsy, type = "Z(alpha)", lshort = TRUE))
  ppt_r <- suppressWarnings(pp.test(tsy, type = "Z(t_alpha)", lshort = TRUE))
  gr_r <- grangertest(tsy ~ tsx, order = 2)
  po_r <- suppressWarnings(po.test(cbind(tsy, ts_xm), demean = TRUE, lshort = TRUE))
  ax_r <- arima(ax_y, order = c(1, 0, 0), xreg = ax_x, include.mean = TRUE, method = "ML")
  ax_fc <- predict(ax_r, n.ahead = 3, newxreg = ax_new)

  Tn <- nrow(vy); K <- ncol(vy)
  Z_v <- cbind(vy[1:(Tn - 1), ], 1)
  Y_v <- vy[2:Tn, ]
  B_v <- solve(crossprod(Z_v), crossprod(Z_v, Y_v))
  A1_v <- t(B_v[1:K, ])
  c_v <- as.numeric(B_v[K + 1, ])
  U_v <- Y_v - Z_v %*% B_v
  Sig_v <- crossprod(U_v) / (Tn - 1 - K - 1)
  P_v <- t(chol(Sig_v))
  y1 <- as.numeric(c_v + A1_v %*% vy[Tn, ])
  y2 <- as.numeric(c_v + A1_v %*% y1)
  irf0 <- P_v
  irf1 <- A1_v %*% P_v
  c0 <- irf0^2; c1 <- c0 + irf1^2
  fevd1 <- c1 / rowSums(c1)

  colnames(vy) <- paste0("y", seq_len(K))
  jo_r <- ca.jo(vy, type = "trace", ecdet = "const", K = 2, spec = "longrun")
  jo_me <- ca.jo(vy, type = "eigen", ecdet = "const", K = 2, spec = "longrun")

  list(
    ccf = as.numeric(ccf_r$acf),
    pp_za = as.numeric(ppa_r$statistic), pp_za_p = as.numeric(ppa_r$p.value),
    pp_zt = as.numeric(ppt_r$statistic), pp_zt_p = as.numeric(ppt_r$p.value),
    granger_f = as.numeric(gr_r$F[2]), granger_p = as.numeric(gr_r$`Pr(>F)`[2]),
    po_stat = as.numeric(po_r$statistic), po_p = as.numeric(po_r$p.value),
    arimax_ar = as.numeric(coef(ax_r)[1]),
    arimax_intercept = as.numeric(coef(ax_r)[2]),
    arimax_xreg = as.numeric(coef(ax_r)[3:(ncol(ax_x) + 2)]),
    arimax_fc = as.numeric(ax_fc$pred),
    var_a1 = as.numeric(t(A1_v)),
    var_intercept = c_v,
    var_fc = as.numeric(t(rbind(y1, y2))),
    irf_0 = as.numeric(t(irf0)),
    irf_1 = as.numeric(t(irf1)),
    fevd_1 = as.numeric(t(fevd1)),
    jo_eig = as.numeric(jo_r@lambda[1:K]),
    jo_trace = rev(as.numeric(jo_r@teststat)),
    jo_max = rev(as.numeric(jo_me@teststat))
  )
}
