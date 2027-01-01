# API Reference — bstats (`0.2.0`)

Structured reference for the complete public API of `bstats` (14 modules, 94 public types/constants, 352 public functions). For a compact format optimized for AI agents, see [llms.txt](./llms.txt) and for the full technical manual see [DOCUMENTATION.md](./DOCUMENTATION.md).

> **Purity & effects**: **343 of 352** public functions are **pure** (no `needs` clause). Only 9 explicit I/O helpers declare `needs { std.sys.Fs }`.

---

## `bstats.core`

Constants, error types, dense matrices, numerical helpers, and deterministic pure PRNG (SplitMix64 + Xoshiro256**).

- **Constants**: `pub const EPS: f64 = 2.220446049250313e-16`, `pub const MAX_SAMPLE_ALLOC: u64 = 10000000`
- **Errors**:
  ```blood
  pub enum StatsError {
      EmptyInput { context: str }
      InvalidLength { expected: u64, got: u64, context: str }
      DimensionMismatch { rows_a: u64, cols_a: u64, rows_b: u64, cols_b: u64 }
      OutOfRange { param: str, message: str }
      ContainsNan { context: str }
      NonFinite { context: str }
      SingularMatrix { context: str }
      NotPositiveDefinite { context: str }
      ZeroVariance { context: str }
      ConvergenceFailed { method: str, iterations: u64 }
      InsufficientData { min_required: u64, got: u64, context: str }
  }
  ```
- **Structs**:
  - `Matrix { pub rows: u64, pub cols: u64, pub data: Vec<f64> }` (row-major)
  - `Rng { priv s0..s3: u64 }`
- **`Rng` methods**: `from_seed(seed: u64) -> Rng`, `next_u64(mut r) -> u64`, `next_f64(mut r) -> f64`, `next_open01(mut r) -> f64`, `next_below(mut r, bound: u64) -> u64 fails { StatsError }`, `next_normal(mut r) -> f64`, `shuffle<T: ?Discard>(mut r, mut xs: [T])`.
- **`Matrix` methods**: `zeros`, `filled`, `identity`, `from_vec(rows, cols, move data) fails { StatsError }`, `from_rows(rows_data: [Vec<f64>]) fails { StatsError }`, `from_diag(diag: [f64])`, `get`, `get_checked fails { StatsError }`, `set`, `row fails { StatsError }`, `col fails { StatsError }`, `diag`, `is_square`, `validate fails { StatsError }`.
- **Helpers**: `is_nan`, `is_finite`, `approx_eq(a, b, abs_tol, rel_tol)`, `check_non_empty`, `check_finite`, `check_min_len`, `check_matrix_finite`, `check_sample_count`, `checked_mul_u64`, `mul_u64_or_abort`, `sort_f64`.

---

## `bstats.linalg`

Matrix engine validated against `numpy.linalg` / `scipy.linalg` (`1e-10` for LU/Cholesky/QR/solve/det/inv; `1e-9` for SVD/pinv/eigen/lstsq).

- **Types**:
  - `LuResult { pub l: Matrix, pub u: Matrix, pub perm: Vec<u64>, pub sign: i64 }`
  - `CholeskyResult { pub l: Matrix }`
  - `QrResult { pub q: Matrix, pub r: Matrix }`
  - `EigenSymResult { pub values: Vec<f64>, pub vectors: Matrix }`
  - `ComplexPair { pub re: f64, pub im: f64 }`
  - `SvdResult { pub u: Matrix, pub s: Vec<f64>, pub vt: Matrix }`
- **Vectors**: `dot`, `norm2`, `norm1`, `vec_add`, `vec_sub`, `vec_scale`, `outer`.
- **Matrices**: `transpose`, `matmul`, `matvec`, `mat_add`, `mat_sub`, `mat_scale`, `trace`, `frobenius_norm`, `xtx`.
- **Decompositions & solvers**: `lu`, `cholesky`, `qr`, `solve`, `solve_mat`, `solve_cholesky`, `solve_cholesky_factor`, `lstsq`, `inv`, `det`, `log_det_spd`, `eigen_sym`, `eigenvalues_general`, `svd` *(Thin QR pre-reduction when `m > 2*n`)*, `pinv(a, rcond)`.

---

## `bstats.optim`

Numerical optimizers and MLE validated against R `stats::optim` (`1e-6` BFGS/MLE; `1e-5` Nelder-Mead).

- `ToleranceProfile { Strict, Fast }`
- `OptimOptions { pub max_iter: u64 = 1000, pub tol: f64 = 1e-8, pub grad_tol: f64 = 1e-7, pub step_size: f64 = 1e-6 }` (`OptimOptions.for_profile(profile)`)
- `OptimResult { pub params: Vec<f64>, pub value: f64, pub iterations: u64, pub converged: bool }`
- Functions: `grad_fd`, `hessian_fd`, `nelder_mead`, `nelder_mead_fallible`, `bfgs`, `bfgs_grad`, `bfgs_fallible`, `mle_maximize`, `mle_se`.

---

## `bstats.metrics`

Validated against `forecast::accuracy` and `stats::AIC`/`BIC` (`1e-10`).

- `rmse(actual, predicted) -> f64 fails { StatsError }`
- `mae(actual, predicted) -> f64 fails { StatsError }`
- `mape(actual, predicted) -> f64 fails { StatsError }`
- `smape(actual, predicted) -> f64 fails { StatsError }`
- `aic(loglik, k) -> f64`
- `aicc(loglik, k, n) -> f64 fails { StatsError }`
- `bic(loglik, k, n) -> f64 fails { StatsError }`
- `aic_rss(rss, n, k) -> f64 fails { StatsError }`

---

## `bstats.preprocess`

Validated against R `stats::scale` (`1e-8`/`1e-7`) and `scipy.stats.boxcox` (`1e-5`).

- `BoxCoxResult { pub transformed: Vec<f64>, pub lambda: f64, pub loglik: f64 }`
- Imputation: `from_options`, `drop_nan`, `drop_non_finite`, `impute_linear`, `impute_linear_opt`, `impute_ffill`, `impute_ffill_opt`, `impute_bfill`, `impute_ffill_bfill`, `impute_ffill_bfill_opt`.
- Outliers: `outliers_iqr(xs, k)`, `outliers_zscore(xs, threshold)`, `outliers_mad(xs, threshold)`, `filter_by_mask(xs, mask_remove)`, `filter_outliers_iqr`, `filter_outliers_zscore`, `filter_outliers_mad`.
- Scaling & transforms: `scale_minmax_range(xs, lo, hi)`, `scale_minmax`, `scale_zscore`, `scale_zscore_pop`, `transform_log`, `transform_log1p`, `boxcox(xs, lambda)`, `boxcox_auto(xs) -> BoxCoxResult`.

---

## `bstats.descriptive`

Validated against R `stats` (`1e-10`).

- `pub enum CorMethod { Pearson, Spearman, Kendall }`
- Summary: `mean`, `geometric_mean`, `harmonic_mean`, `trimmed_mean(xs, proportion)`, `median`, `mode`, `variance`, `variance_pop`, `sd`, `sd_pop`, `mad_raw`, `mad`, `quantile_type(xs, p, r_type)` (R types `1..=9`), `quantile(xs, p)`, `quantiles(xs, probs)`, `iqr`, `skewness`, `skewness_unbiased`, `kurtosis`, `kurtosis_unbiased`.
- Covariance & correlation: `cov`, `cov_matrix`, `cor_pearson`, `cor_spearman`, `cor_kendall`, `cor_matrix(x, method)`.

---

## `bstats.distributions`

Validated against R `stats` (`1e-9` / `1e-8`) + KS GoF (`p >= 0.005`) for random samplers `r*`.

- Special functions: `erf`, `erfc`, `lgamma`, `lbeta`, `digamma`, `gammainc_lower`, `gammainc_upper`, `betainc`.
- Continuous (`d*`, `p*`, `q*`, `r*`):
  - Normal: `dnorm_log`, `dnorm`, `pnorm`, `pnorm_upper`, `qnorm`, `rnorm` (`x/q/p, mean, sd`)
  - Student-t: `dt`, `pt`, `qt`, `rt` (`df`)
  - Chi-squared: `dchisq`, `pchisq`, `qchisq`, `rchisq` (`df`)
  - Fisher F: `df`, `pf`, `qf`, `rf` (`df1, df2`)
  - Exponential: `dexp`, `pexp`, `qexp`, `rexp` (`rate`)
  - Gamma: `dgamma`, `pgamma`, `qgamma`, `rgamma` (`shape, rate`)
  - Beta: `dbeta`, `pbeta`, `qbeta`, `rbeta` (`shape1, shape2`)
  - Uniform: `dunif`, `punif`, `qunif`, `runif` (`min, max`)
  - Studentized Range (Tukey): `ptukey`, `qtukey` (`nmeans, df`)
- Discrete (`d*`, `p*`, `q*`, `r*`):
  - Binomial: `dbinom`, `pbinom`, `qbinom`, `rbinom` (`size: u64, prob: f64`)
  - Poisson: `dpois`, `ppois`, `qpois`, `rpois` (`lambda: f64`)

---

## `bstats.tests`

35 public test, diagnostic, and post-hoc functions validated against R (`stat: 1e-7`, Shapiro-Wilk `1e-6`, `p_value: 1e-5`) and `scipy.stats.anderson`.

- `pub enum Alternative { TwoSided, Less, Greater }`
- `pub enum PAdjustMethod { Bonferroni, Holm, BH, BY, None }`
- `pub struct TestResult { pub statistic: f64, pub p_value: f64, pub df1: Option<f64>, pub df2: Option<f64>, pub estimate: Option<f64>, pub ci_lower: Option<f64>, pub ci_upper: Option<f64>, pub method: str }`
- `pub struct DwBounds { pub dl: f64, pub du: f64, pub n: u64, pub k: u64, pub alpha: f64 }`
- `pub struct CusumResult { pub recursive_residuals: Vec<f64>, pub cusum: Vec<f64>, pub upper_bound_5pct: Vec<f64>, pub lower_bound_5pct: Vec<f64>, pub statistic: f64, pub p_value: f64 }`
- `pub struct TukeyPair { pub group_i: u64, pub group_j: u64, pub diff: f64, pub ci_lower: f64, pub ci_upper: f64, pub p_adj: f64 }`
- `pub struct TukeyHsdResult { pub pairs: Vec<TukeyPair>, pub conf_level: f64, pub df_within: f64, pub mse: f64 }`
- Normality: `shapiro_wilk` (AS R94), `jarque_bera`, `ks_test_normal(xs, mean, sd)`, `ks_test_two_sample(x, y)`, `anderson_darling`.
- Comparison: `t_test_one_sample(xs, mu, alt, conf_level)`, `t_test_two_sample(x, y, var_equal, alt, conf_level)`, `t_test_paired(x, y, alt, conf_level)`, `anova_one_way(groups)`, `mann_whitney_u(x, y, alt, exact)`, `wilcoxon_signed_rank(x, y, alt, exact)`, `kruskal_wallis(groups)`.
- Contingency & goodness-of-fit: `chisq_gof(observed, expected_probs)`, `chisq_independence(table, yates)`, `fisher_exact(a, b, c, d, alt)`.
- Homoscedasticity & serial correlation: `levene_test(groups, use_median)`, `bartlett_test(groups)`, `breusch_pagan(x, residuals, studentize)`, `white_test(x, residuals, include_cross_products)`, `durbin_watson(x, residuals, alt)`, `durbin_watson_bounds(n, k, alpha)`, `breusch_godfrey(x, residuals, order, add_intercept)`, `reset_test(x, y, max_power, add_intercept)`, `arch_lm_test(residuals, lags)`, `goldfeld_quandt(x, y, fraction, add_intercept, alt)`, `chow_test(x, y, split_index, add_intercept)`, `cusum_test(x, y, add_intercept)`.
- Association, variance, proportions & post-hoc: `cor_test(x, y, method, alt, conf_level)`, `var_test(x, y, ratio, alt, conf_level)`, `p_adjust(p_values, method)`, `prop_test_one(successes, trials, p0, alt, conf_level, correct)`, `prop_test_two(x1, n1, x2, n2, alt, conf_level, correct)`, `binom_test(successes, trials, p0, alt, conf_level)`, `mcnemar_test(a, b, c, d, correct)`, `tukey_hsd(groups, conf_level)`.

---

## `bstats.timeseries` (Primary Priority)

Validated against R `stats` / `forecast` / `tseries` and Python QML `GARCH(1,1)`.

- **Types**: `DecomposeType { Additive, Multiplicative }`, `KpssNull { Level, Trend }`, `AdfType { None, Drift, Trend }`, `PpType { ZAlpha, ZTAlpha }`, `MannKendallTrend { Increasing, Decreasing, NoTrend }`, `MannKendallResult`, `JohansenDet { None, Const, Trend }`, `DecomposeResult`, `CcfResult`, `SmoothingForecast`, `ArimaOrder { p, d, q }`, `SeasonalOrder { p, d, q, period }`, `ArimaModel`, `ArimaForecast`, `ArimaxModel`, `AutoArimaConfig` (incl. `allow_drift: bool = true`), `EngleGrangerOptions`, `EngleGrangerResult`, `VarModel`, `IrfResult`, `FevdResult`, `JohansenResult`, `GarchModel`, `GarchForecast`.
- **Operators & autocorrelation** (`1e-10`): `diff(x, lag, differences)`, `sma(x, window)`, `sma_valid(x, window)`, `ema(x, window)`, `ema_alpha(x, alpha)`, `wma(x, weights)`, `acf(x, max_lag)`, `pacf(x, max_lag)`, `ccf(x, y, max_lag)`.
- **Decomposition**: `decompose_classical(x, period, kind)` (`1e-8`), `stl(x, period, s_window, t_window, robust)` (`1e-6`).
- **Stationarity, unit root & causality**: `adf_test(x, max_lag)` (`1e-6`), `adf_test_with(x, kind, max_lag)`, `pp_test(x, kind, lshort)` (`1e-6`), `kpss_test(x, null_type, lshort)` (`1e-7`), `mann_kendall(x)`, `mann_kendall_with(x, alpha)`, `ljung_box(x, lag, fitdf)` (`1e-7`), `box_pierce(x, lag, fitdf)` (`1e-7`), `granger_test(x, y, order)`, `engle_granger(y, x, opts)`.
- **Exponential smoothing**: `ses(x, h, alpha)`, `holt(x, h, damped, alpha, beta)`, `holt_winters(x, period, h, kind)`.
- **ARIMA / SARIMA / ARIMAX**: `arima_fit(x, order, include_mean)`, `arima_fit_with_profile(x, order, include_mean, profile)`, `arima_fit_no_se(x, order, include_mean)`, `arima_fit_no_se_with_profile(x, order, include_mean, profile)`, `sarima_fit(x, order, seasonal, include_mean)`, `sarima_fit_with_profile(x, order, seasonal, include_mean, profile)`, `sarima_fit_no_se(x, order, seasonal, include_mean)`, `sarima_fit_no_se_with_profile(x, order, seasonal, include_mean, profile)`, `arima_forecast(model, h, levels)`, `arimax_fit(y, xreg, order, seasonal, include_mean)`, `arimax_fit_with_profile(y, xreg, order, seasonal, include_mean, profile)`, `arimax_forecast(model, xreg_new, h, levels)`, `auto_arima(x, cfg)`.
- **Multivariate VAR & cointegration**: `var_fit(y, lags, include_const)`, `var_forecast(model, h)`, `irf(model, horizon, orthogonalized)`, `fevd(model, horizon)`, `johansen_test(y, lags, det)`.
- **GARCH volatility**: `garch_fit(x, p, q, demean)`, `garch_fit_no_se(x, p, q, demean)`, `garch_forecast(model, h)`.

---

## `bstats.regression`

Validated against R `lm`/`glm` and Ridge/Lasso KKT conditions (`1e-8` OLS/poly; `1e-6` logistic/Lasso; `1e-7` Ridge).

- `OlsResult`, `RegularizedOptions`, `LogisticResult`, `RegularizedResult`, `VifResult`, `ConfIntResult`, `HcType { HC0, HC1, HC2, HC3 }`, `HacCorrection { None, SmallSample }`, `CoefTestResult`, `Ar1FglsResult`, `ConditionResult`, `IntervalKind { Confidence, Prediction }`, `PredictIntervalResult`, `WaldTestResult`, `AnovaModelsResult`, `Iv2slsResult`, `PoissonGlmResult`, `RlmResult`.
- `ols(x, y, add_intercept)`, `ols_simple(x, y)`, `ols_predict(model, x_new)`.
- `poly_fit(x, y, degree)`, `poly_predict(model, x_new, degree)`.
- `logistic_fit(x, y, add_intercept, max_iter, tol)`, `logistic_predict_prob(model, x_new)`, `logistic_predict_class(model, x_new, threshold)`.
- `ridge_fit(x, y, lambda, opts: RegularizedOptions)`.
- `lasso_fit(x, y, lambda, opts: RegularizedOptions, max_iter, tol)`.
- Econometrics & robust inference: `vif(x)`, `confint(model, level)`, `vcov_hc(x, residuals, add_intercept, kind)`, `vcov_hac(x, residuals, add_intercept, max_lag, correction)`, `coef_test(model, vcov)`, `prais_winsten(x, y, max_iter, tol)`, `cochrane_orcutt(x, y, max_iter, tol)`.
- Extended Phase 9 regression: `wls(x, y, weights, add_intercept)`, `gls(x, y, omega, add_intercept)`, `condition_number(x, add_intercept)`, `hatvalues(x, add_intercept)`, `rstandard(x, model)`, `rstudent(x, model)`, `cooks_distance(x, model)`, `dffits(x, model)`, `ols_predict_interval(model, x_new, level, kind)`, `wald_test(coefficients, vcov, r_mat, q, df_resid)`, `linear_hypothesis(model, r_mat, q)`, `anova_models(m_restricted, m_full)`, `iv_2sls(x, z, y, add_intercept)`, `glm_poisson(x, y, add_intercept, max_iter, tol)`, `glm_poisson_predict(model, x_new)`, `rlm(x, y, add_intercept, k, max_iter, tol)`.

---

## `bstats.multivariate`

Validated against R `prcomp` (`1e-8`) and exact K-Means SSE (`1e-6`).

- `PcaResult { components, explained_variance, explained_variance_ratio, sdev, scores, mean, scale_factors }`
- `KmeansResult { centroids, labels, inertia, iterations }`
- `pca(x, opts: PcaOptions) -> PcaResult`
- `pca_transform(model, x_new) -> Matrix`
- `kmeans(x, k, max_iter, n_init, tol, mut rng) -> KmeansResult`

---

## `bstats.resampling`

- `BootstrapResult { estimate, bias, se, ci_lower, ci_upper, replicates }`
- `CvFold { train: Vec<u64>, r#test: Vec<u64> }`
- `sample_indices(n, k, replace, mut rng)`
- `sample_f64(xs, k, replace, mut rng)`
- `stratified_sample_indices(strata, frac, replace, mut rng)`
- `bootstrap(xs, n_boot, conf_level, mut rng, stat_fn)`
- `kfold_splits(n, k, shuffle, mut rng)`
- `cross_validate(x, y, k, shuffle, mut rng, eval_fn)`

---

## `bstats.viz`

27 standalone SVG chart families (29 public functions total) in 100% pure Blood with zero external dependencies. Only `write_svg` requires `needs { std.sys.Fs }`. See [VISUALIZATION.md](./VISUALIZATION.md) for previews and full signatures.

- `PlotTheme { Light, Dark, Minimal }`, `ColorPalette { Default, OkabeIto, Viridis, Monochrome }`, `LegendPos { TopRight, TopLeft, BottomRight, BottomLeft, OutsideRight }`.
- `PlotConfig { width: f64 = 800.0, height: f64 = 500.0, title: str = "", subtitle: str = "", x_label: str = "", y_label: str = "", show_grid: bool = true, show_legend: bool = true, legend_pos: LegendPos = .TopRight, legend_title: str = "", theme: PlotTheme = .Light, palette: ColorPalette = .Default, colors: Vec<str> = [], line_width: f64 = 2.0, point_radius: f64 = 3.5, fill_alpha: f64 = 0.22, x_min: Option<f64> = .None, x_max: Option<f64> = .None, x_step: Option<f64> = .None, y_min: Option<f64> = .None, y_max: Option<f64> = .None, y_step: Option<f64> = .None, max_data_labels: Option<u64> = .None, max_outlier_labels: Option<u64> = .None, show_outliers: Option<bool> = .None, custom_theme: Option<CustomTheme> = .None }`, `CustomTheme { bg, title, subtitle, label, axis, tick, grid, legend_bg, legend_border, legend_text, panel_bg, panel_border, ink, history, fitted, forecast, forecast_text, outlier, outlier_stroke, outlier_text, ci_fill, divider }` (all `Option<str> = .None`).
- Utilities: `escape_xml(s) -> str`, `write_svg(path, svg) needs { std.sys.Fs } fails { std.sys.IoError }`, `calc_max_labels(span_px, avg_label_w, user_max, default_cap) -> u64`, `label_placer_new(pad)`, `place_point_label(...)`. `PlotConfig.colors` and `CustomTheme` colors are validated against safe CSS hex/ASCII color names and XML-escaped on emission; `svg_scatter_matrix` enforces `k <= 12` and caps total `<circle>` elements at `20_000`.
- Vector SVG: `svg_histogram_kde`, `svg_boxplot`, `svg_violin_plot`, `svg_ecdf`, `svg_qq_plot`, `svg_forecast`, `svg_forecast_xy`, `svg_forecast_with_fitted`, `svg_forecast_with_fitted_xy`, `svg_arima_forecast`, `svg_arima_forecast_xy`, `svg_garch_forecast`, `svg_garch_volatility`, `svg_irf`, `svg_fevd`, `svg_correlogram`, `svg_decomposition`, `svg_scatter_regression`, `svg_residuals_fitted`, `svg_roc_curve`, `svg_cluster_2d`, `svg_correlation_heatmap(cor, labels, cfg)`, `svg_scatter_matrix(columns, labels, cfg)`, `svg_lm_diagnostics(x, model, cfg)`, `svg_line_series(x, y, cfg)`, `svg_bar_chart(labels, values, ref_line, cfg)`, `svg_multi_line(x, series, labels, cfg)`, `svg_coef_plot(labels, estimates, ci_lower, ci_upper, cfg)`, `svg_scree_plot(explained_ratio, cfg)`.

---

## `bstats.report` (R7 — Auto-EDA & `REPORT.md`)

High-level pipeline with native ingestion (`csv`, `bsqlite`), 6-stage Auto-EDA + Auto-Regression diagnostics, and export to `REPORT.md` + `charts/*.svg`.

- **Errors**: `ReportError { Stats(StatsError), Io(std.sys.IoError), DataFormat { source: str, message: str } }`.
- **Configuration**:
  - `CsvHeader { FirstRow, None }`, `CsvLoadOptions { delimiter: u8 = ',', header: CsvHeader = .FirstRow }`.
  - `ImputeMethod { Linear, ForwardFillBackwardFill, Drop }`.
  - `OutlierMethod { Iqr { k: f64 }, Mad { threshold: f64 }, None }`.
  - `ForecastCriterion { Aicc, Rmse }`.
  - `AutoEdaConfig { target_col = 0, impute = .Linear, outlier_method = .Iqr { k: 1.5 }, alpha = 0.05, seasonal_period = .None, forecast_horizon = 12, criterion = .Aicc, confidence_levels = [80.0, 95.0], tol_profile = .Strict }`.
- **Data**: `TabularDataset` (`from_columns`, `from_series`, `from_matrix`, `col_index`, `col_by_name`), `validate_tabular_dataset(ds, context)`.
- **Report Types**: `ColumnAudit`, `NormalityDiagnosis`, `ColumnSummary`, `SignificantCorrelation`, `CorrelationAnalysis`, `TimeSeriesDiagnosis`, `ModelEvaluation`, `AutoForecastResult`, `ReportArtifacts`, `AutoEdaReport`, `ExportedReport`, `AutoRegressionConfig`, `RegressionReportArtifacts`, `RegressionReport`.
- **Loaders** *(hardened: `parse_csv` capped at 64 MiB / 1M rows / 10M cells; `load_sqlite_query` enforces read-only `SELECT`/`WITH`; `export_*` rejects `..` traversal in `output_dir`; `render_*` escapes HTML/Markdown and sanitizes `svg_dir_rel`)*:
  - `parse_csv(name, content, opts) -> TabularDataset fails { ReportError }` *(pure)*
  - `load_csv_file(path, name, opts) needs { std.sys.Fs } fails { ReportError }`
  - `load_sqlite_from_db(mut db: bsqlite.Database, query, dataset_name) needs { std.sys.Fs } fails { ReportError }`
  - `load_sqlite_query(db_path, query, dataset_name) needs { std.sys.Fs } fails { ReportError }`
  - `load_sqlite_table(db_path, table_name) needs { std.sys.Fs } fails { ReportError }`
- **Pure pipeline & rendering**:
  - `auto_eda(dataset, cfg) -> AutoEdaReport fails { StatsError }`
  - `auto_eda_series(name, values, cfg) -> AutoEdaReport fails { StatsError }`
  - `render_markdown(report, svg_dir_rel) -> str`
  - `auto_regression_report(dataset, cfg: AutoRegressionConfig) -> RegressionReport fails { StatsError }`
  - `render_regression_markdown(report, svg_dir_rel) -> str`
- **Export (`needs { std.sys.Fs }`)**:
  - `export_report(report, output_dir) -> ExportedReport fails { std.sys.IoError }`
  - `export_regression_report(report, output_dir) -> ExportedReport fails { std.sys.IoError }`
  - `run_auto_eda_csv(csv_path, dataset_name, csv_opts, cfg, output_dir) -> ExportedReport fails { ReportError }`
  - `run_auto_eda_sqlite(db_path, query, dataset_name, cfg, output_dir) -> ExportedReport fails { ReportError }`
