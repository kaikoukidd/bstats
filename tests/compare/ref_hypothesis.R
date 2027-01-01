eval_tests <- function(req) {
  t_req <- req$tests
  t_out <- list()
  sw <- shapiro.test(as.numeric(t_req$x_norm))
  t_out$shapiro_wilk <- list(stat = as.numeric(sw$statistic), p = sw$p.value)
  jb <- jarque.bera.test(as.numeric(t_req$x_skew))
  t_out$jarque_bera <- list(stat = as.numeric(jb$statistic), p = jb$p.value)
  ks1 <- ks.test(as.numeric(t_req$x_norm), "pnorm", mean = t_req$ks_mean, sd = t_req$ks_sd)
  t_out$ks_test_normal <- list(stat = as.numeric(ks1$statistic), p = ks1$p.value)
  ks2 <- ks.test(as.numeric(t_req$ks_x_untied), as.numeric(t_req$ks_y_untied), exact = TRUE)
  t_out$ks_test_two_sample <- list(stat = as.numeric(ks2$statistic), p = ks2$p.value)

  g1 <- as.numeric(t_req$g1); g2 <- as.numeric(t_req$g2); g3 <- as.numeric(t_req$g3)
  t1 <- t.test(g1, mu = t_req$mu)
  t_out$t_test_one_sample <- list(stat = as.numeric(t1$statistic), p = t1$p.value, df1 = as.numeric(t1$parameter), ci_l = t1$conf.int[1], ci_u = t1$conf.int[2])
  tw <- t.test(g1, g2, var.equal = FALSE, alternative = "less")
  t_out$t_test_two_sample <- list(stat = as.numeric(tw$statistic), p = tw$p.value, df1 = as.numeric(tw$parameter))
  tp <- t.test(as.numeric(t_req$px), as.numeric(t_req$py), paired = TRUE, alternative = "greater")
  t_out$t_test_paired <- list(stat = as.numeric(tp$statistic), p = tp$p.value, df1 = as.numeric(tp$parameter))

  av_df <- data.frame(y = c(g1, g2, g3), grp = factor(c(rep("A", length(g1)), rep("B", length(g2)), rep("C", length(g3)))))
  av <- summary(aov(y ~ grp, data = av_df))[[1]]
  t_out$anova_one_way <- list(stat = av[["F value"]][1], p = av[["Pr(>F)"]][1], df1 = av$Df[1], df2 = av$Df[2])

  mw <- suppressWarnings(wilcox.test(as.numeric(t_req$mw_x), as.numeric(t_req$mw_y), exact = FALSE, correct = TRUE))
  t_out$mann_whitney_u <- list(stat = as.numeric(mw$statistic), p = mw$p.value)
  wsr <- wilcox.test(as.numeric(t_req$wsr_x), as.numeric(t_req$wsr_y), paired = TRUE, exact = TRUE)
  t_out$wilcoxon_signed_rank <- list(stat = as.numeric(wsr$statistic), p = wsr$p.value)
  kw <- kruskal.test(list(g1, g2, g3))
  t_out$kruskal_wallis <- list(stat = as.numeric(kw$statistic), p = kw$p.value, df1 = as.numeric(kw$parameter))

  cg <- chisq.test(as.numeric(t_req$obs), p = as.numeric(t_req$exp_probs))
  t_out$chisq_gof <- list(stat = as.numeric(cg$statistic), p = cg$p.value, df1 = as.numeric(cg$parameter))
  tab2 <- to_mat(t_req$table2)
  ci <- chisq.test(tab2, correct = TRUE)
  t_out$chisq_independence <- list(stat = as.numeric(ci$statistic), p = ci$p.value, df1 = as.numeric(ci$parameter))
  fe <- fisher.test(tab2, alternative = "two.sided")
  t_out$fisher_exact <- list(p = fe$p.value)

  lev <- leveneTest(y ~ grp, data = av_df, center = median)
  t_out$levene_test <- list(stat = lev[["F value"]][1], p = lev[["Pr(>F)"]][1], df1 = lev$Df[1], df2 = lev$Df[2])
  bt <- bartlett.test(list(g1, g2, g3))
  t_out$bartlett_test <- list(stat = as.numeric(bt$statistic), p = bt$p.value, df1 = as.numeric(bt$parameter))

  X_diag <- to_mat(t_req$diag_x)
  m_diag <- lm(as.numeric(t_req$diag_y) ~ X_diag[, 2] + X_diag[, 3])
  bp <- bptest(m_diag, studentize = TRUE)
  t_out$breusch_pagan <- list(stat = as.numeric(bp$statistic), p = bp$p.value, df1 = as.numeric(bp$parameter), residuals = as.numeric(residuals(m_diag)))
  dw <- dwtest(m_diag, alternative = "two.sided")
  t_out$durbin_watson <- list(stat = as.numeric(dw$statistic), p = dw$p.value)
  df_wt <- data.frame(y = as.numeric(t_req$diag_y), x1 = X_diag[, 2], x2 = X_diag[, 3])
  m_wt <- lm(y ~ x1 + x2, data = df_wt)
  wt_full <- bptest(m_wt, ~ x1 + x2 + I(x1^2) + I(x2^2) + I(x1 * x2), data = df_wt)
  t_out$white_test <- list(stat = as.numeric(wt_full$statistic), p = wt_full$p.value)
  t_out
}

eval_tests_p9 <- function(p9) {
  Xp <- to_mat(p9$reg$x)
  yp <- as.numeric(p9$reg$y)
  dfp <- data.frame(y = yp, x1 = Xp[, 1], x2 = Xp[, 2], x3 = Xp[, 3])
  mp <- lm(y ~ x1 + x2 + x3, data = dfp)

  res_p <- as.numeric(residuals(mp))
  bg_r <- bgtest(mp, order = 2, type = "Chisq", fill = 0)
  rst_r <- resettest(mp, power = 2:3, type = "fitted")
  e2 <- res_p^2
  m_arch <- lm(e2[3:length(e2)] ~ e2[2:(length(e2) - 1)] + e2[1:(length(e2) - 2)])
  arch_stat <- (length(e2) - 2) * summary(m_arch)$r.squared
  arch_p <- pchisq(arch_stat, df = 2, lower.tail = FALSE)
  gq_r <- gqtest(mp, point = 0.5, fraction = 0, alternative = "greater")
  m_c1 <- lm(y ~ x1 + x2 + x3, data = dfp[1:6, ])
  m_c2 <- lm(y ~ x1 + x2 + x3, data = dfp[7:12, ])
  rss_p <- sum(residuals(mp)^2); rss_u <- sum(residuals(m_c1)^2) + sum(residuals(m_c2)^2)
  chow_f <- ((rss_p - rss_u) / 4) / (rss_u / (12 - 8))
  chow_p <- pf(chow_f, 4, 4, lower.tail = FALSE)

  cx <- as.numeric(p9$tests$cx); cy <- as.numeric(p9$tests$cy)
  cp_r <- cor.test(cx, cy, method = "pearson")
  cs_r <- suppressWarnings(cor.test(cx, cy, method = "spearman", exact = FALSE))
  ck_r <- suppressWarnings(cor.test(cx, cy, method = "kendall", exact = FALSE))
  g1p <- as.numeric(p9$tests$g1); g2p <- as.numeric(p9$tests$g2); g3p <- as.numeric(p9$tests$g3)
  vt_r <- var.test(g1p, g2p)
  pin <- as.numeric(p9$tests$p_in)
  pt1_r <- prop.test(18, 30, p = 0.5, correct = TRUE)
  pt2_r <- prop.test(c(18, 12), c(30, 30), correct = TRUE)
  bt_r <- binom.test(18, 30, p = 0.5)
  mc_r <- mcnemar.test(matrix(c(20, 15, 5, 10), nrow = 2, byrow = TRUE), correct = TRUE)
  tk_df <- data.frame(y = c(g1p, g2p, g3p), g = factor(c(rep("A", length(g1p)), rep("B", length(g2p)), rep("C", length(g3p)))))
  tk_r <- TukeyHSD(aov(y ~ g, data = tk_df), conf.level = 0.95)$g

  list(
    bg_stat = as.numeric(bg_r$statistic), bg_p = as.numeric(bg_r$p.value),
    reset_stat = as.numeric(rst_r$statistic), reset_p = as.numeric(rst_r$p.value),
    arch_stat = arch_stat, arch_p = arch_p,
    gq_stat = as.numeric(gq_r$statistic), gq_p = as.numeric(gq_r$p.value),
    chow_stat = chow_f, chow_p = chow_p,
    cor_p_stat = as.numeric(cp_r$statistic), cor_p_p = as.numeric(cp_r$p.value),
    cor_s_stat = as.numeric(cs_r$statistic), cor_s_p = as.numeric(cs_r$p.value),
    cor_k_stat = as.numeric(ck_r$statistic), cor_k_p = as.numeric(ck_r$p.value),
    var_stat = as.numeric(vt_r$statistic), var_p = as.numeric(vt_r$p.value),
    pa_bonf = as.numeric(p.adjust(pin, method = "bonferroni")),
    pa_holm = as.numeric(p.adjust(pin, method = "holm")),
    pa_bh = as.numeric(p.adjust(pin, method = "BH")),
    pa_by = as.numeric(p.adjust(pin, method = "BY")),
    prop1_stat = as.numeric(pt1_r$statistic), prop1_p = as.numeric(pt1_r$p.value),
    prop2_stat = as.numeric(pt2_r$statistic), prop2_p = as.numeric(pt2_r$p.value),
    binom_p = as.numeric(bt_r$p.value),
    mcnemar_stat = as.numeric(mc_r$statistic), mcnemar_p = as.numeric(mc_r$p.value),
    tukey_diff = as.numeric(tk_r[, "diff"]),
    tukey_p = as.numeric(tk_r[, "p adj"])
  )
}
