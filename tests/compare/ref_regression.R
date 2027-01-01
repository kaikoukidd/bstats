eval_regression <- function(req) {
  reg_req <- req$regression
  Xr <- to_mat(reg_req$ols_x)
  yr <- as.numeric(reg_req$ols_y)
  m_ols <- lm(yr ~ Xr[, 1] + Xr[, 2])
  sm_ols <- summary(m_ols)
  Xp_new <- to_mat(reg_req$ols_x_new)
  df_ols <- data.frame(y = yr, x1 = Xr[, 1], x2 = Xr[, 2])
  m_ols2 <- lm(y ~ x1 + x2, data = df_ols)
  ols_pred <- as.numeric(predict(m_ols2, newdata = data.frame(x1 = Xp_new[, 1], x2 = Xp_new[, 2])))

  px <- as.numeric(reg_req$poly_x)
  py <- as.numeric(reg_req$poly_y)
  m_poly <- lm(py ~ px + I(px^2))

  Xl <- to_mat(reg_req$log_x)
  yl <- as.numeric(reg_req$log_y)
  df_log <- data.frame(y = yl, x1 = Xl[, 1], x2 = Xl[, 2])
  m_log <- glm(y ~ x1 + x2, data = df_log, family = binomial(), control = glm.control(epsilon = 1e-14, maxit = 100))
  sm_log <- summary(m_log)
  Xl_new <- to_mat(reg_req$log_x_new)
  log_pred <- as.numeric(predict(m_log, newdata = data.frame(x1 = Xl_new[, 1], x2 = Xl_new[, 2]), type = "response"))

  list(
    ols = list(
      coefficients = as.numeric(coef(m_ols2)),
      se = as.numeric(sm_ols$coefficients[, 2]),
      t_stats = as.numeric(sm_ols$coefficients[, 3]),
      p_values = as.numeric(sm_ols$coefficients[, 4]),
      r_squared = sm_ols$r.squared,
      adj_r_squared = sm_ols$adj.r.squared,
      f_stat = as.numeric(sm_ols$fstatistic[1]),
      sigma = sm_ols$sigma,
      aic = AIC(m_ols2),
      bic = BIC(m_ols2),
      pred = ols_pred
    ),
    poly = list(
      coefficients = as.numeric(coef(m_poly)),
      r_squared = summary(m_poly)$r.squared
    ),
    logistic = list(
      coefficients = as.numeric(coef(m_log)),
      se = as.numeric(sm_log$coefficients[, 2]),
      z_stats = as.numeric(sm_log$coefficients[, 3]),
      p_values = as.numeric(sm_log$coefficients[, 4]),
      deviance = m_log$deviance,
      null_deviance = m_log$null.deviance,
      aic = AIC(m_log),
      pred_prob = log_pred
    ),
    econometrics = {
      Xe <- to_mat(reg_req$eco_x)
      ye <- as.numeric(reg_req$eco_y)
      dfe <- data.frame(y = ye, x1 = Xe[, 1], x2 = Xe[, 2], x3 = Xe[, 3])
      me <- lm(y ~ x1 + x2 + x3, data = dfe)
      cie <- confint(me, level = 0.95)
      hc0 <- vcovHC(me, type = "HC0")
      hc1 <- vcovHC(me, type = "HC1")
      hc2 <- vcovHC(me, type = "HC2")
      hc3 <- vcovHC(me, type = "HC3")
      nw0 <- NeweyWest(me, lag = 2, prewhite = FALSE, adjust = FALSE)
      nw1 <- NeweyWest(me, lag = 2, prewhite = FALSE, adjust = TRUE)
      cte <- coeftest(me, vcov = hc3, df = df.residual(me))
      list(
        vif = as.numeric(vif(me)),
        ci_lower = as.numeric(cie[, 1]),
        ci_upper = as.numeric(cie[, 2]),
        hc0_diag = as.numeric(diag(hc0)),
        hc1_diag = as.numeric(diag(hc1)),
        hc2_diag = as.numeric(diag(hc2)),
        hc3_diag = as.numeric(diag(hc3)),
        nw0_diag = as.numeric(diag(nw0)),
        nw1_diag = as.numeric(diag(nw1)),
        ct_se = as.numeric(cte[, 2]),
        ct_t = as.numeric(cte[, 3]),
        ct_p = as.numeric(cte[, 4])
      )
    }
  )
}

eval_regression_p9 <- function(p9) {
  Xp <- to_mat(p9$reg$x)
  yp <- as.numeric(p9$reg$y)
  wp <- as.numeric(p9$reg$weights)
  Om <- to_mat(p9$reg$omega)
  Xpn <- to_mat(p9$reg$x_new)
  Rm <- to_mat(p9$reg$r_mat)
  qv <- as.numeric(p9$reg$q_vec)
  Ziv <- to_mat(p9$reg$z_iv)
  ypois <- as.numeric(p9$reg$y_pois)
  yrlm <- as.numeric(p9$reg$y_rlm)

  dfp <- data.frame(y = yp, x1 = Xp[, 1], x2 = Xp[, 2], x3 = Xp[, 3])
  mp <- lm(y ~ x1 + x2 + x3, data = dfp)
  mp_r <- lm(y ~ x1 + x2, data = dfp)
  mwls <- lm(y ~ x1 + x2 + x3, data = dfp, weights = wp)
  swls <- summary(mwls)

  Lom <- t(chol(Om))
  Xdi <- cbind(1, Xp)
  Xt <- forwardsolve(Lom, Xdi)
  yt_g <- forwardsolve(Lom, yp)
  mgls <- lm.fit(Xt, yt_g)
  n_g <- nrow(Xdi); p_g <- ncol(Xdi)
  sig_gls <- sqrt(sum(mgls$residuals^2) / (n_g - p_g))
  se_gls <- sqrt(diag(solve(crossprod(Xt)))) * sig_gls

  ndp <- data.frame(x1 = Xpn[, 1], x2 = Xpn[, 2], x3 = Xpn[, 3])
  pic <- predict(mp, newdata = ndp, interval = "confidence", level = 0.95)
  pip <- predict(mp, newdata = ndp, interval = "prediction", level = 0.95)
  lh_r <- linearHypothesis(mp, Rm, qv)
  an_r <- anova(mp_r, mp)

  Zdi <- cbind(1, Ziv)
  Pz_X <- Zdi %*% solve(crossprod(Zdi), crossprod(Zdi, Xdi))
  b_iv <- as.numeric(solve(crossprod(Pz_X), crossprod(Pz_X, yp)))
  e_iv <- yp - as.numeric(Xdi %*% b_iv)
  s2_iv <- sum(e_iv^2) / (n_g - p_g)
  se_iv <- sqrt(diag(solve(crossprod(Pz_X)) * s2_iv))
  ess_iv <- sum((Zdi %*% solve(crossprod(Zdi), crossprod(Zdi, e_iv)))^2)
  sargan_r <- n_g * ess_iv / sum(e_iv^2)

  df_po <- data.frame(y = ypois, x1 = Xp[, 1], x2 = Xp[, 2], x3 = Xp[, 3])
  m_po <- glm(y ~ x1 + x2 + x3, data = df_po, family = poisson(), control = glm.control(epsilon = 1e-14, maxit = 100))
  sm_po <- summary(m_po)

  df_rl <- data.frame(y = yrlm, x1 = Xp[, 1], x2 = Xp[, 2], x3 = Xp[, 3])
  m_rl <- rlm(y ~ x1 + x2 + x3, data = df_rl, k = 1.345, acc = 1e-10, maxit = 200)
  sm_rl <- summary(m_rl)

  list(
    wls_coef = as.numeric(coef(mwls)),
    wls_se = as.numeric(swls$coefficients[, 2]),
    wls_r2 = swls$r.squared,
    wls_sigma = swls$sigma,
    gls_coef = as.numeric(mgls$coefficients),
    gls_se = as.numeric(se_gls),
    gls_sigma = sig_gls,
    kappa = kappa(Xdi, exact = TRUE),
    hatvalues = as.numeric(hatvalues(mp)),
    rstandard = as.numeric(rstandard(mp)),
    rstudent = as.numeric(rstudent(mp)),
    cooks_d = as.numeric(cooks.distance(mp)),
    dffits = as.numeric(dffits(mp)),
    ci_fit = as.numeric(pic[, "fit"]),
    ci_lo = as.numeric(pic[, "lwr"]),
    ci_hi = as.numeric(pic[, "upr"]),
    pi_lo = as.numeric(pip[, "lwr"]),
    pi_hi = as.numeric(pip[, "upr"]),
    lh_f = as.numeric(lh_r$F[2]),
    lh_p = as.numeric(lh_r$`Pr(>F)`[2]),
    anova_f = as.numeric(an_r$F[2]),
    anova_p = as.numeric(an_r$`Pr(>F)`[2]),
    iv_coef = b_iv,
    iv_se = as.numeric(se_iv),
    iv_sargan = sargan_r,
    pois_coef = as.numeric(coef(m_po)),
    pois_se = as.numeric(sm_po$coefficients[, 2]),
    pois_dev = m_po$deviance,
    pois_aic = AIC(m_po),
    rlm_coef = as.numeric(coef(m_rl)),
    rlm_se = as.numeric(sm_rl$coefficients[, 2]),
    rlm_scale = m_rl$s
  )
}
