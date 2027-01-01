# Graph Report - bstats  (2026-12-31)

## Corpus Check
- 56 files · ~84,997 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 99 file(s) not represented in the graph (top: .blood 94, (none) 3, .db 1)
- WARNING: 99 of 155 files seen (64%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 1337 nodes · 2205 edges · 74 communities (53 shown, 21 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 101 edges (avg confidence: 0.83)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- C Benchmark Workloads
- Probability Distributions
- Pure SVG Visualization & Examples
- Linear Algebra
- compare_common
- R Benchmark Suite
- Descriptive Statistics & Correlation
- Documentation
- Python Benchmark Workloads
- types
- Preprocessing & Imputation
- Documentation
- metrics
- Time Series & ARIMA/GARCH
- Documentation
- run_benchmarks
- Python Benchmark Workloads
- Documentation
- Documentation
- Hypothesis & Diagnostic Tests
- Documentation
- Documentation
- Regression & Econometrics
- Documentation
- Pure SVG Visualization & Examples
- qa_sqlite_harness
- Documentation
- Optimization & MLE
- Auto-EDA & Reporting Pipeline
- Documentation
- Auto-EDA & Reporting Pipeline
- README
- Time Series & ARIMA/GARCH
- Multivariate (PCA & K-Means)
- README
- Documentation
- Documentation
- R Reference: Descriptive & Dist
- Documentation
- Documentation
- Documentation
- ROADMAP
- Documentation
- BENCHMARK
- Documentation
- Documentation
- Documentation
- tests_tests
- Documentation
- Documentation
- cmd_hypothesis
- R Reference Dispatcher
- Documentation
- Optimization & MLE
- core_tests
- Python Compare Runner & Workloads
- Time Series & ARIMA/GARCH
- Time Series & ARIMA/GARCH
- ARCHITECTURE

## God Nodes (most connected - your core abstractions)
1. `bstats.core` - 87 edges
2. `bstats.distributions` - 66 edges
3. `bstats.linalg` - 51 edges
4. `bstats.descriptive` - 44 edges
5. `Distribuciones Continuas (`continuous.blood` — 34 funciones)` - 43 edges
6. `bstats.viz` - 33 edges
7. `bstats.preprocess` - 31 edges
8. `Funciones Públicas (`bstats.linalg` — 30 funciones)` - 31 edges
9. `bstats.tests` - 30 edges
10. `Funciones Públicas (`bstats.core` — 28 funciones)` - 29 edges

## Surprising Connections (you probably didn't know these)
- `Robust Variance-Covariance Estimation (Huber-White HC0/HC1/HC3 & Newey-West HAC)` --semantically_similar_to--> `bstats.regression`  [INFERRED] [semantically similar]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → DOCUMENTATION.md
- `AR(1) Verification & FGLS Correction (Prais-Winsten & Cochrane-Orcutt)` --references--> `bstats.timeseries`  [EXTRACTED]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → API_REFERENCE.md
- `AR(1) Verification & FGLS Correction (Prais-Winsten & Cochrane-Orcutt)` --references--> `bstats.regression`  [INFERRED]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → DOCUMENTATION.md
- `Multicollinearity Analysis (Pearson Matrix & VIF)` --references--> `bstats.regression`  [EXTRACTED]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → DOCUMENTATION.md
- `Laboratorio 2 — Econometría Aplicada Report` --references--> `bstats (0.1.0)`  [EXTRACTED]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → DOCUMENTATION.md

## Import Cycles
- None detected.

## Communities (74 total, 21 thin omitted)

### Community 0 - "C Benchmark Workloads"
Cohesion: 0.05
Nodes (60): main(), run_workload(), betacf(), betainc_val(), bfgs_minimize(), cholesky_decomp(), dnorm_val(), eval_poly_rev() (+52 more)

### Community 1 - "Probability Distributions"
Cohesion: 0.06
Nodes (58): bstats.distributions, bstats.distributions_tests, betainc (fn), dbeta (fn), dbinom (fn), dchisq (fn), dexp (fn), df (fn) (+50 more)

### Community 2 - "Pure SVG Visualization & Examples"
Cohesion: 0.06
Nodes (42): cap:std.sys.Fs, pkg:bsqlite, pkg:csv, blood_stats_examples, bstats.report, bstats.viz, bstats.viz_tests, main (fn) (+34 more)

### Community 3 - "Linear Algebra"
Cohesion: 0.06
Nodes (47): bstats.linalg, bstats.linalg_tests, cholesky (fn), CholeskyResult (struct), ComplexPair (struct), det (fn), dot (fn), eigen_sym (fn) (+39 more)

### Community 4 - "compare_common"
Cohesion: 0.13
Nodes (21): approx_ok(), call_blood(), call_r_bundle(), check_scalar(), check_vec(), ensure_runner_built(), to_np(), run_suite() (+13 more)

### Community 5 - "R Benchmark Suite"
Cohesion: 0.05
Nodes (24): args, avg_ms, batch_ms, batches, db, db_path, dll_path, last_res (+16 more)

### Community 6 - "Descriptive Statistics & Correlation"
Cohesion: 0.07
Nodes (40): bstats.descriptive, bstats.descriptive_tests, cor_kendall (fn), cor_matrix (fn), cor_pearson (fn), cor_spearman (fn), CorMethod (enum), cov (fn) (+32 more)

### Community 7 - "Documentation"
Cohesion: 0.05
Nodes (43): 10. `dnorm`, 11. `pnorm`, 12. `pnorm_upper`, 13. `qnorm`, 14. `rnorm`, 15. `dt`, 16. `pt`, 17. `qt` (+35 more)

### Community 8 - "Python Benchmark Workloads"
Cohesion: 0.15
Nodes (23): adf_test_py(), _expand_poly_ar(), _expand_poly_ma(), fit_arma11_ml(), nll(), unpack(), fit_sarima_py(), nll() (+15 more)

### Community 9 - "types"
Cohesion: 0.11
Nodes (33): bstats.core, approx_eq (fn), check_finite (fn), check_matrix_finite (fn), check_min_len (fn), check_non_empty (fn), EPS (const), is_finite (fn) (+25 more)

### Community 10 - "Preprocessing & Imputation"
Cohesion: 0.10
Nodes (31): bstats.preprocess, bstats.preprocess_tests, boxcox (fn), boxcox_auto (fn), BoxCoxResult (struct), drop_nan (fn), drop_non_finite (fn), filter_by_mask (fn) (+23 more)

### Community 11 - "Documentation"
Cohesion: 0.06
Nodes (33): 10. `matvec`, 11. `mat_add`, 12. `mat_sub`, 13. `mat_scale`, 14. `trace`, 15. `frobenius_norm`, 16. `xtx`, 17. `lu` (+25 more)

### Community 12 - "metrics"
Cohesion: 0.10
Nodes (27): bstats.metrics, bstats.metrics_tests, bstats.resampling, bstats.resampling_tests, aic (fn), aic_rss (fn), aicc (fn), bic (fn) (+19 more)

### Community 13 - "Time Series & ARIMA/GARCH"
Cohesion: 0.06
Nodes (4): ArimaForecast, ArimaModel, ArimaOrder, SeasonalOrder

### Community 14 - "Documentation"
Cohesion: 0.07
Nodes (29): 10. `Matrix.identity`, 11. `Matrix.from_vec`, 12. `Matrix.from_rows`, 13. `Matrix.from_diag`, 14. `Matrix.get`, 15. `Matrix.get_checked`, 16. `Matrix.set`, 17. `Matrix.row` (+21 more)

### Community 15 - "run_benchmarks"
Cohesion: 0.14
Nodes (17): approx_ok(), build_env(), calibrate_repeats(), check_parity_workload(), chk_s(), chk_v(), ensure_artifacts(), FILETIME (+9 more)

### Community 16 - "Python Benchmark Workloads"
Cohesion: 0.14
Nodes (11): rosenbrock(), run_linalg_chol_solve(), run_optim_bfgs_rosen(), run_descriptive_stats_cor(), run_dist_normal_batch(), run_metrics_eval_batch(), run_preprocess_pipeline(), dw_pvalue_normal() (+3 more)

### Community 17 - "Documentation"
Cohesion: 0.07
Nodes (28): 10. `impute_ffill_bfill_opt`, 11. `outliers_iqr`, 12. `outliers_zscore`, 13. `outliers_mad`, 14. `filter_by_mask`, 15. `filter_outliers_iqr`, 16. `filter_outliers_zscore`, 17. `filter_outliers_mad` (+20 more)

### Community 18 - "Documentation"
Cohesion: 0.07
Nodes (28): 10. `mad_raw`, 11. `mad`, 12. `quantile_type`, 13. `quantile`, 14. `quantiles`, 15. `iqr`, 16. `skewness`, 17. `skewness_unbiased` (+20 more)

### Community 19 - "Hypothesis & Diagnostic Tests"
Cohesion: 0.13
Nodes (22): bstats.tests, Alternative (enum), anderson_darling (fn), anova_one_way (fn), bartlett_test (fn), breusch_pagan (fn), chisq_gof (fn), chisq_independence (fn) (+14 more)

### Community 20 - "Documentation"
Cohesion: 0.08
Nodes (25): 1.1 Requisitos del entorno y dependencias, 1.2 Configuración de `package.blood` y `workspace.blood`, 1.3 Pureza matemática vs. efectos algebraicos (`needs`), 1.4 Arquitectura modular (DAG estricto de 14 módulos), 1.5 Convenciones de Blood `0.0.28` en `bstats`, 1. Introducción, Instalación, Arquitectura y Convenciones de Blood, 2.1 Catálogo completo de errores, 2.2 Normas transversales de validación numérica (+17 more)

### Community 21 - "Documentation"
Cohesion: 0.08
Nodes (24): 10. `stl`, 11. `adf_test`, 12. `kpss_test`, 13. `ljung_box`, 14. `ses`, 15. `holt`, 16. `holt_winters`, 17. `arima_fit` (+16 more)

### Community 22 - "Regression & Econometrics"
Cohesion: 0.14
Nodes (19): bstats.regression, bstats.regression_tests, lasso_fit (fn), logistic_fit (fn), logistic_predict_class (fn), logistic_predict_prob (fn), LogisticResult (struct), ols (fn) (+11 more)

### Community 23 - "Documentation"
Cohesion: 0.09
Nodes (22): 10. `mann_whitney_u`, 11. `wilcoxon_signed_rank`, 12. `kruskal_wallis`, 13. `chisq_gof`, 14. `chisq_independence`, 15. `fisher_exact`, 16. `levene_test`, 17. `bartlett_test` (+14 more)

### Community 24 - "Pure SVG Visualization & Examples"
Cohesion: 0.11
Nodes (22): Pearson Correlation Heatmap (intdef): i3, inf, rec, def, intdef Dataset, Pearson Correlation Matrix (i3-inf 0.68, i3-rec 0.56, i3-def 0.51, inf-rec 0.37, inf-def 0.05, rec-def 0.24), Variable def, Variable i3, Variable inf, Variable rec, Scatterplot Matrix (pairs) of Model Variables (i3, inf, rec, def) (+14 more)

### Community 25 - "qa_sqlite_harness"
Cohesion: 0.18
Nodes (8): generate_dataset(), verify_dataset(), main(), run_workload(), build_runner(), main(), populate_fixtures(), verify_python_rollback()

### Community 26 - "Documentation"
Cohesion: 0.10
Nodes (20): 10. `svg_garch_forecast`, 11. `svg_garch_volatility`, 12. `svg_correlogram`, 13. `svg_decomposition`, 14. `svg_scatter_regression`, 15. `svg_residuals_fitted`, 16. `svg_cluster_2d`, 17. `svg_correlation_heatmap` (+12 more)

### Community 27 - "Optimization & MLE"
Cohesion: 0.14
Nodes (16): bstats.optim, bfgs (fn), bfgs_fallible (fn), bfgs_grad (fn), grad_fd (fn), hessian_fd (fn), nelder_mead (fn), nelder_mead_fallible (fn) (+8 more)

### Community 28 - "Auto-EDA & Reporting Pipeline"
Cohesion: 0.10
Nodes (19): AutoEdaConfig, AutoEdaReport, AutoForecastResult, ColumnAudit, ColumnSummary, CorrelationAnalysis, CsvHeader, CsvLoadOptions (+11 more)

### Community 29 - "Documentation"
Cohesion: 0.11
Nodes (18): 10. `auto_eda`, 11. `auto_eda_series`, 12. `render_markdown`, 13. `export_report`, 14. `run_auto_eda_csv`, 15. `run_auto_eda_sqlite`, 1. `TabularDataset.from_columns`, 2. `TabularDataset.from_series` (+10 more)

### Community 31 - "README"
Cohesion: 0.18
Nodes (11): bstats.linalg, bstats.timeseries, Cleveland et al. (1990) STL Loess Decomposition, bstats.optim, Combined ADF + KPSS Stationarity Diagnosis, ACF/PACF & Box-Pierce/Ljung-Box Autocorrelation Diagnosis, Robust Variance-Covariance Estimation (Huber-White HC0/HC1/HC3 & Newey-West HAC), Bollerslev (1986) GARCH Models (+3 more)

### Community 33 - "Multivariate (PCA & K-Means)"
Cohesion: 0.24
Nodes (9): bstats.multivariate, bstats.multivariate_tests, kmeans (fn), KmeansResult (struct), pca (fn), pca_transform (fn), PcaResult (struct), test: kmeans clustering convergence, determinism, iner (+1 more)

### Community 34 - "README"
Cohesion: 0.18
Nodes (9): llms.txt Compact Signature Index & Recipes, bstats Library (bstats 0.1.0), bsqlite (Native SQLite 3 Blood Package), R forecast Package (Hyndman et al.), R stats Package (Reference), SciPy (scipy.stats, optimize, linalg), scikit-learn (Reference), statsmodels (Reference) (+1 more)

### Community 35 - "Documentation"
Cohesion: 0.18
Nodes (11): 10. `lasso_fit`, 1. `ols`, 2. `ols_simple`, 3. `ols_predict`, 4. `poly_fit`, 5. `poly_predict`, 6. `logistic_fit`, 7. `logistic_predict_prob` (+3 more)

### Community 36 - "Documentation"
Cohesion: 0.18
Nodes (11): 43. `dbinom`, 44. `pbinom`, 45. `qbinom`, 46. `rbinom`, 47. `dpois`, 48. `ppois`, 49. `qpois`, 50. `rpois` (+3 more)

### Community 38 - "Documentation"
Cohesion: 0.20
Nodes (9): 14-Module Strict Dependency DAG, bstats (0.1.0), R Statistical Packages (stats, forecast, tseries, lmtest, car, sandwich, nortest), Python SciPy.stats & NumPy.linalg, intdef.txt US Interest Rate & Fiscal Dataset (1948-1996, n=49), Exact Fiscal Accounting Identity (def = out - rec), Economic Interpretation (Fisher Effect, Balanced-Budget Multiplier, Crowding-Out), OLS Multiple Regression Model (i3 ~ inf + rec + def) (+1 more)

### Community 39 - "Documentation"
Cohesion: 0.20
Nodes (10): 1. `erf`, 2. `erfc`, 3.7 `bstats.distributions`, 3. `lgamma`, 4. `lbeta`, 5. `digamma`, 6. `gammainc_lower`, 7. `gammainc_upper` (+2 more)

### Community 40 - "Documentation"
Cohesion: 0.20
Nodes (10): 1. `grad_fd`, 2. `hessian_fd`, 3. `nelder_mead`, 4. `nelder_mead_fallible`, 5. `bfgs`, 6. `bfgs_grad`, 7. `bfgs_fallible`, 8. `mle_maximize` (+2 more)

### Community 41 - "ROADMAP"
Cohesion: 0.28
Nodes (9): bstats.report (R7/R9 Auto-EDA & Auto-Regression), bstats.metrics, bstats.regression, AR(1) Verification & FGLS Correction (Prais-Winsten & Cochrane-Orcutt), csv (Pure Blood Package), INFORME.md Auto-EDA Report Output, Panel Data Models (plm FE/RE - Future Scope), Phases 1-8 (Foundations through Auto-EDA & Benchmarks) (+1 more)

### Community 42 - "Documentation"
Cohesion: 0.22
Nodes (7): bstats.viz, bstats.distributions, bstats.multivariate, bstats.report, Tabular CSV & SQLite Ingestion Rules, Wichura AS 241 (1988) Normal Quantile, Laboratorio 2 Diagnostic SVG Charts (charts/*.svg)

### Community 43 - "BENCHMARK"
Cohesion: 0.22
Nodes (8): 1. Entorno de Ejecución y Toolchains, 2. Dataset Sintético Reproducible y Protocolo SQLite, 3. Tabla Comparativa por Función y Lenguaje, 4. Análisis de Resultados, Cuellos de Botella y Conclusiones, BENCHMARK — bstats vs C vs R vs Python, Paridad Numérica Verificada, Principales Cuellos de Botella Detectados y Diferencias Algorítmicas, Protocolo de Medición

### Community 44 - "Documentation"
Cohesion: 0.22
Nodes (9): 1. `rmse`, 2. `mae`, 3. `mape`, 4. `smape`, 5. `aic`, 6. `aicc`, 7. `bic`, 8. `aic_rss` (+1 more)

### Community 45 - "Documentation"
Cohesion: 0.22
Nodes (9): 1. `sample_indices`, 2. `sample_f64`, 3.12 `bstats.resampling`, 3. `stratified_sample_indices`, 4. `bootstrap`, 5. `kfold_splits`, 6. `cross_validate`, Funciones Públicas (`bstats.resampling` — 6 funciones) (+1 more)

### Community 46 - "Documentation"
Cohesion: 0.25
Nodes (9): Imhof (1961) Exact Quadratic-Form CDF, bstats.tests, Royston AS R94 (1995) Shapiro-Wilk, Step-by-Step Durbin-Watson Test (d = 0.9424, Savin-White & Imhof), Heteroscedasticity Tests (Breusch-Pagan & White Step-by-Step), OLS Residual Normality Diagnosis (Shapiro-Wilk, Jarque-Bera, Anderson-Darling), Durbin & Watson Serial Correlation Statistic, Royston (1995) Algorithm AS R94 (Shapiro-Wilk) (+1 more)

### Community 47 - "tests_tests"
Cohesion: 0.22
Nodes (8): bstats.tests_tests, test: normality: anderson_darling vs SciPy and Stephen, test: parametric and non-parametric comparison tests v, test: contingency tests: chisq_gof, chisq_independence, test: diagnostic tests: levene, bartlett, breusch_paga, test: normality: shapiro_wilk vs R shapiro.test, test: normality: jarque_bera vs R tseries, test: normality: ks_test_normal and ks_test_two_sample

### Community 48 - "Documentation"
Cohesion: 0.29
Nodes (7): bstats.core, Deterministic Pure PRNG (SplitMix64 + Xoshiro256**), bstats.descriptive, bstats.preprocess, bstats.resampling, Typed Algebraic Error Handling (StatsError & ReportError), Multicollinearity Analysis (Pearson Matrix & VIF)

### Community 49 - "Documentation"
Cohesion: 0.25
Nodes (8): 3.10 `bstats.regression`, 3.1 `bstats.core`, 3.3 `bstats.optim`, 3.4 `bstats.metrics`, 3. Referencia Completa por Módulo, Constantes, Enums y Structs, Structs Públicos, Structs Públicos

### Community 51 - "R Reference Dispatcher"
Cohesion: 0.25
Nodes (7): args_all, file_arg, out, p9, raw_in, req, script_dir

### Community 53 - "Documentation"
Cohesion: 0.33
Nodes (6): 1. `pca`, 2. `pca_transform`, 3.11 `bstats.multivariate`, 3. `kmeans`, Funciones Públicas (`bstats.multivariate` — 3 funciones), Structs Públicos

### Community 54 - "Optimization & MLE"
Cohesion: 0.33
Nodes (3): OptimOptions, OptimResult, ToleranceProfile

### Community 55 - "core_tests"
Cohesion: 0.33
Nodes (5): bstats.core_tests, test: Matrix constructors, accessors, row/col/diag, an, test: sort_f64 sorts ascending and rejects NaN, test: Rng determinism, bounds, normal moments, and shu, test: Matrix and validation StatsError edge cases

### Community 58 - "Time Series & ARIMA/GARCH"
Cohesion: 0.40
Nodes (4): decompose_classical (fn), DecomposeResult (struct), DecomposeType (enum), stl (fn)

### Community 59 - "Time Series & ARIMA/GARCH"
Cohesion: 0.40
Nodes (4): adf_test (fn), kpss_test (fn), KpssNull (enum), ljung_box (fn)

## Knowledge Gaps
- **56 isolated node(s):** `bstats.distributions_tests`, `bstats.preprocess_tests`, `bstats.metrics_tests`, `bstats.resampling_tests`, `pkg:bsqlite` (+51 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 668 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `bstats.core` connect `types` to `Probability Distributions`, `Multivariate (PCA & K-Means)`, `Linear Algebra`, `Pure SVG Visualization & Examples`, `Descriptive Statistics & Correlation`, `Time Series & ARIMA/GARCH`, `Preprocessing & Imputation`, `metrics`, `tests_tests`, `cmd_hypothesis`, `Hypothesis & Diagnostic Tests`, `Regression & Econometrics`, `core_tests`, `Time Series & ARIMA/GARCH`, `Optimization & MLE`?**
  _High betweenness centrality (0.074) - this node is a cross-community bridge._
- **What connects `bstats.distributions_tests`, `bstats.preprocess_tests`, `bstats.metrics_tests` to the rest of the system?**
  _56 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `C Benchmark Workloads` be split into smaller, more focused modules?**
  _Cohesion score 0.05293383270911361 - nodes in this community are weakly interconnected._
- **Why does `3. Referencia Completa por Módulo` connect `Documentation` to `Documentation`, `Documentation`, `Documentation`, `Documentation`, `Documentation`, `Documentation`, `Documentation`, `Documentation`, `Documentation`, `Documentation`, `Documentation`?**
  _High betweenness centrality (0.073) - this node is a cross-community bridge._
- **Should `Probability Distributions` be split into smaller, more focused modules?**
  _Cohesion score 0.058699101004759384 - nodes in this community are weakly interconnected._
- **Why does `3.7 `bstats.distributions`` connect `Documentation` to `Documentation`, `Documentation`, `Documentation`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Should `Pure SVG Visualization & Examples` be split into smaller, more focused modules?**
  _Cohesion score 0.05593220338983051 - nodes in this community are weakly interconnected._