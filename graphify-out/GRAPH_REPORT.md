# Graph Report - Blood_Stats  (2027-01-01)

## Corpus Check
- 57 files · ~86,184 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1062 nodes · 1927 edges · 78 communities (34 shown, 44 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 103 edges (avg confidence: 0.83)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- timeseries/arima.blood
- report/types.blood
- report/pipeline.blood
- timeseries/arimax_auto.blood
- optim/mle.blood
- benchmarks/run_benchmarks.py
- C Benchmark (common.c)
- Python Benchmark (timeseries.py)
- Python Benchmark (descriptive_dist.py)
- Comparative Validation (ref_descriptive_dist.R)
- Python Benchmark (core_linalg_optim.py)
- R Benchmark (r_sqlite_bridge.c)
- Comparative Validation (bundle.py)
- Comparative Validation (timeseries.py)
- Comparative Validation (compare_common.py)
- R Benchmark (r_bench.R)
- bstats.distributions (continuous.blood)
- bstats.preprocess (impute.blood)
- bstats.metrics (metrics.blood)
- bstats.core (types.blood)
- bstats.regression (ols.blood)
- bstats.report (svg_charts.blood)
- bstats.multivariate (kmeans.blood)
- bstats.optim (bfgs.blood)
- BENCHMARK.md: BENCHMARK.md
- core/rng.blood
- Comparative Validation (cmd_hypothesis.blood)
- Comparative Validation (ref_stats.R)
- bstats.core_tests (core_tests.blood)
- timeseries/decompose.blood
- timeseries/garch.blood
- bstats.linalg (decomp.blood)
- timeseries/smoothing.blood
- bstats.descriptive (summary.blood)
- bstats.tests (compare_tests.blood)
- DOCUMENTATION.md: intdef.txt US Interest Rate & Fiscal Dat
- Laboratorio 2 Example (correlacion_heatmap.svg)
- bstats.descriptive (DOCUMENTATION.md)
- Cleveland et al. (1990) STL Loess Decomposition
- Deterministic Pure PRNG (SplitMix64 + Xoshiro256**)
- Combined ADF + KPSS Stationarity Diagnosis
- Typed Algebraic Error Handling (StatsError & ReportError)
- ACF/PACF & Box-Pierce/Ljung-Box Autocorrelation Diagnosis
- Laboratorio 2 Diagnostic SVG Charts (charts/*.svg)
- bstats.viz API (Pure SVG) (README.md)
- bstats.core (StatsError, Matrix, Rng, EPS) (ARCHITECTURE.md)
- bstats.linalg API (API_REFERENCE.md)
- bstats.timeseries API (Primary Priority) (API_REFERENCE.md)
- VISUALIZATION.md: PlotConfig, PlotTheme, ColorPalette & Le
- bstats.descriptive API
- bstats.distributions API
- bstats.metrics API
- bstats.multivariate API (PCA, K-Means)
- bstats.optim API
- bstats.preprocess API
- bstats.regression API
- bstats.report API (R7 Auto-EDA & REPORT.md)
- bstats.resampling API (Bootstrap, CV)
- bstats.tests API (21 Statistical Tests)
- 4-Tier Verification Strategy
- Native AOT Peak RAM Advantage (6.80 MB Median)
- Blood 0.0.28 Language Conventions
- Security & Hardening Release v0.1.2

## God Nodes (most connected - your core abstractions)
1. `bstats.core` - 87 edges
2. `bstats.distributions` - 66 edges
3. `bstats.linalg` - 51 edges
4. `bstats.descriptive` - 44 edges
5. `bstats.viz` - 33 edges
6. `bstats.preprocess` - 31 edges
7. `bstats.tests` - 30 edges
8. `call_blood()` - 24 edges
9. `check_scalar()` - 21 edges
10. `bstats.regression` - 20 edges

## Surprising Connections (you probably didn't know these)
- `Robust Variance-Covariance Estimation (Huber-White HC0/HC1/HC3 & Newey-West HAC)` --semantically_similar_to--> `bstats.regression`  [INFERRED] [semantically similar]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → DOCUMENTATION.md
- `AR(1) Verification & FGLS Correction (Prais-Winsten & Cochrane-Orcutt)` --references--> `bstats.regression`  [INFERRED]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → DOCUMENTATION.md
- `Laboratorio 2 — Econometría Aplicada Report` --references--> `bstats (0.1.0)`  [EXTRACTED]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → DOCUMENTATION.md
- `OLS Multiple Regression Model (i3 ~ inf + rec + def)` --references--> `bstats.regression`  [EXTRACTED]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → DOCUMENTATION.md
- `Multicollinearity Analysis (Pearson Matrix & VIF)` --references--> `bstats.descriptive`  [EXTRACTED]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → DOCUMENTATION.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Auto-EDA 6-Stage Pipeline Modules** — documentation_mod_preprocess, documentation_mod_descriptive, documentation_mod_tests, documentation_bstats_timeseries, documentation_bstats_viz, documentation_mod_report [EXTRACTED 1.00]
- **Classical Statistical Algorithms & R/SciPy References** — readme_bstats, readme_r_stats, readme_forecast_pkg, readme_tseries_pkg, readme_scipy, readme_royston_1995, readme_cleveland_1990, readme_box_jenkins, readme_bollerslev_1986, readme_durbin_watson, readme_nelder_mead_1965 [EXTRACTED 1.00]
- **bstats Core & Modeling API Namespaces** — api_reference_core, api_reference_linalg, api_reference_optim, api_reference_metrics, api_reference_preprocess, api_reference_descriptive, api_reference_distributions, api_reference_tests, api_reference_timeseries, api_reference_regression, api_reference_multivariate, api_reference_resampling, api_reference_viz, api_reference_report [EXTRACTED 1.00]
- **Auto-EDA Report Pipeline Dependencies** — architecture_preproc, architecture_desc, architecture_dist, architecture_tests, architecture_metrics, architecture_reg, architecture_ts, architecture_viz, architecture_report [EXTRACTED 1.00]
- **Core Numerical & Statistical Inference Foundation** — documentation_bstats_core, documentation_bstats_linalg, documentation_mod_optim, documentation_mod_distributions [EXTRACTED 1.00]
- **Time Series Analysis & Forecasting Stack** — documentation_stl_decomposition, documentation_stationarity_tests, documentation_exponential_smoothing, documentation_sarima_kalman, documentation_garch_qml [EXTRACTED 1.00]

## Communities (78 total, 44 thin omitted)

### Community 13 - "timeseries/arima.blood"
Cohesion: 0.06
Nodes (4): ArimaForecast, ArimaModel, ArimaOrder, SeasonalOrder

### Community 19 - "report/types.blood"
Cohesion: 0.10
Nodes (19): AutoEdaConfig, AutoEdaReport, AutoForecastResult, ColumnAudit, ColumnSummary, CorrelationAnalysis, CsvHeader, CsvLoadOptions (+11 more)

### Community 34 - "optim/mle.blood"
Cohesion: 0.33
Nodes (3): OptimOptions, OptimResult, ToleranceProfile

### Community 6 - "benchmarks/run_benchmarks.py"
Cohesion: 0.09
Nodes (25): FILETIME, PROCESS_MEMORY_COUNTERS, generate_dataset(), verify_dataset(), main(), run_workload(), approx_ok(), build_env() (+17 more)

### Community 0 - "C Benchmark (common.c)"
Cohesion: 0.06
Nodes (56): main(), run_workload(), betacf(), betainc_val(), bfgs_minimize(), cholesky_decomp(), dnorm_val(), eval_poly_rev() (+48 more)

### Community 10 - "Python Benchmark (timeseries.py)"
Cohesion: 0.15
Nodes (23): adf_test_py(), _expand_poly_ar(), _expand_poly_ma(), fit_arma11_ml(), nll(), unpack(), fit_sarima_py(), nll() (+15 more)

### Community 16 - "Python Benchmark (descriptive_dist.py)"
Cohesion: 0.14
Nodes (8): run_descriptive_stats_cor(), run_dist_normal_batch(), run_metrics_eval_batch(), run_preprocess_pipeline(), dw_pvalue_normal(), run_multi_pca_kmeans_boot(), run_reg_ols_ridge(), run_tests_suite()

### Community 28 - "Python Benchmark (core_linalg_optim.py)"
Cohesion: 0.31
Nodes (3): rosenbrock(), run_linalg_chol_solve(), run_optim_bfgs_rosen()

### Community 30 - "R Benchmark (r_sqlite_bridge.c)"
Cohesion: 0.39
Nodes (4): db_finalizer(), r_sqlite_close(), r_sqlite_open(), r_sqlite_query()

### Community 5 - "Comparative Validation (compare_common.py)"
Cohesion: 0.14
Nodes (20): approx_ok(), call_blood(), call_r_bundle(), check_scalar(), check_vec(), ensure_runner_built(), to_np(), run_suite() (+12 more)

### Community 7 - "R Benchmark (r_bench.R)"
Cohesion: 0.05
Nodes (24): now_ns(), run_workload(), nll(), unpack_eta(), sql_query(), args, avg_ms, batch_ms (+16 more)

### Community 1 - "bstats.distributions (continuous.blood)"
Cohesion: 0.06
Nodes (58): bstats.distributions, bstats.distributions_tests, betainc (fn), dbeta (fn), dbinom (fn), dchisq (fn), dexp (fn), df (fn) (+50 more)

### Community 11 - "bstats.preprocess (impute.blood)"
Cohesion: 0.10
Nodes (31): bstats.preprocess, bstats.preprocess_tests, boxcox (fn), boxcox_auto (fn), BoxCoxResult (struct), drop_nan (fn), drop_non_finite (fn), filter_by_mask (fn) (+23 more)

### Community 12 - "bstats.metrics (metrics.blood)"
Cohesion: 0.10
Nodes (27): bstats.metrics, bstats.metrics_tests, bstats.resampling, bstats.resampling_tests, aic (fn), aic_rss (fn), aicc (fn), bic (fn) (+19 more)

### Community 15 - "bstats.core (types.blood)"
Cohesion: 0.15
Nodes (25): bstats.core, approx_eq (fn), check_finite (fn), check_matrix_finite (fn), check_min_len (fn), check_non_empty (fn), EPS (const), is_finite (fn) (+17 more)

### Community 17 - "bstats.regression (ols.blood)"
Cohesion: 0.14
Nodes (19): bstats.regression, bstats.regression_tests, lasso_fit (fn), logistic_fit (fn), logistic_predict_class (fn), logistic_predict_prob (fn), LogisticResult (struct), ols (fn) (+11 more)

### Community 2 - "bstats.report (svg_charts.blood)"
Cohesion: 0.06
Nodes (42): cap:std.sys.Fs, pkg:bsqlite, pkg:csv, blood_stats_examples, bstats.report, bstats.viz, bstats.viz_tests, main (fn) (+34 more)

### Community 24 - "bstats.multivariate (kmeans.blood)"
Cohesion: 0.24
Nodes (9): bstats.multivariate, bstats.multivariate_tests, kmeans (fn), KmeansResult (struct), pca (fn), pca_transform (fn), PcaResult (struct), test: kmeans clustering convergence, determinism, iner (+1 more)

### Community 26 - "bstats.optim (bfgs.blood)"
Cohesion: 0.36
Nodes (8): bstats.optim, bfgs (fn), bfgs_fallible (fn), bfgs_grad (fn), grad_fd (fn), hessian_fd (fn), nelder_mead (fn), nelder_mead_fallible (fn)

### Community 27 - "BENCHMARK.md: BENCHMARK.md"
Cohesion: 0.22
Nodes (8): 1. Entorno de Ejecución y Toolchains, 2. Dataset Sintético Reproducible y Protocolo SQLite, 3. Tabla Comparativa por Función y Lenguaje, 4. Análisis de Resultados, Cuellos de Botella y Conclusiones, BENCHMARK — bstats vs C vs R vs Python, Paridad Numérica Verificada, Principales Cuellos de Botella Detectados y Diferencias Algorítmicas, Protocolo de Medición

### Community 29 - "core/rng.blood"
Cohesion: 0.22
Nodes (8): Rng (struct), Rng.from_seed (fn), Rng.next_below (fn), Rng.next_f64 (fn), Rng.next_normal (fn), Rng.next_open01 (fn), Rng.next_u64 (fn), Rng.shuffle (fn)

### Community 32 - "Comparative Validation (ref_stats.R)"
Cohesion: 0.25
Nodes (7): args_all, file_arg, out, p9, raw_in, req, script_dir

### Community 35 - "bstats.core_tests (core_tests.blood)"
Cohesion: 0.33
Nodes (5): bstats.core_tests, test: Matrix constructors, accessors, row/col/diag, an, test: sort_f64 sorts ascending and rejects NaN, test: Rng determinism, bounds, normal moments, and shu, test: Matrix and validation StatsError edge cases

### Community 38 - "timeseries/decompose.blood"
Cohesion: 0.40
Nodes (4): decompose_classical (fn), DecomposeResult (struct), DecomposeType (enum), stl (fn)

### Community 39 - "timeseries/garch.blood"
Cohesion: 0.40
Nodes (4): garch_fit (fn), garch_forecast (fn), GarchForecast (struct), GarchModel (struct)

### Community 4 - "bstats.linalg (decomp.blood)"
Cohesion: 0.06
Nodes (47): bstats.linalg, bstats.linalg_tests, cholesky (fn), CholeskyResult (struct), ComplexPair (struct), det (fn), dot (fn), eigen_sym (fn) (+39 more)

### Community 40 - "timeseries/smoothing.blood"
Cohesion: 0.40
Nodes (4): holt (fn), holt_winters (fn), ses (fn), SmoothingForecast (struct)

### Community 8 - "bstats.descriptive (summary.blood)"
Cohesion: 0.07
Nodes (40): bstats.descriptive, bstats.descriptive_tests, cor_kendall (fn), cor_matrix (fn), cor_pearson (fn), cor_spearman (fn), CorMethod (enum), cov (fn) (+32 more)

### Community 9 - "bstats.tests (compare_tests.blood)"
Cohesion: 0.07
Nodes (34): bstats.tests, Alternative (enum), anderson_darling (fn), anova_one_way (fn), bartlett_test (fn), breusch_pagan (fn), chisq_gof (fn), chisq_independence (fn) (+26 more)

### Community 22 - "DOCUMENTATION.md: intdef.txt US Interest Rate & Fiscal Dat"
Cohesion: 0.14
Nodes (12): intdef.txt US Interest Rate & Fiscal Dataset (1948-1996, n=49), Laboratorio 2 — Econometría Aplicada Report, 14-Module Strict Dependency DAG, Exact Fiscal Accounting Identity (def = out - rec), Economic Interpretation (Fisher Effect, Balanced-Budget Multiplier, Crowding-Out), OLS Multiple Regression Model (i3 ~ inf + rec + def), bstats (0.1.0), R Statistical Packages (stats, forecast, tseries, lmtest, car, sandwich, nortest) (+4 more)

### Community 18 - "Laboratorio 2 Example (correlacion_heatmap.svg)"
Cohesion: 0.11
Nodes (22): intdef Dataset, Pearson Correlation Matrix (i3-inf 0.68, i3-rec 0.56, i3-def 0.51, inf-rec 0.37, inf-def 0.05, rec-def 0.24), Variable def, Variable i3, Variable inf, Variable rec, Model Variable Ranges (i3 [0.95, 14.03], inf [-1.20, 13.50], rec [14.50, 19.70], def [-4.70, 6.00]), Autocorrelation Function (ACF) with 95% Confidence Bounds (+14 more)

### Community 3 - "bstats.descriptive (DOCUMENTATION.md)"
Cohesion: 0.06
Nodes (52): bstats.descriptive, bstats.distributions, bstats.multivariate, bstats.preprocess, bstats.report, bstats.resampling, bstats.tests, Tabular CSV & SQLite Ingestion Rules (+44 more)

### Community 14 - "bstats.viz API (Pure SVG) (README.md)"
Cohesion: 0.07
Nodes (25): R tseries Package (Trapletti & Hornik), Box & Jenkins ARIMA/SARIMA Methodology, Nelder & Mead (1965) Simplex Optimization, Durbin & Watson Serial Correlation Statistic, Royston (1995) Algorithm AS R94 (Shapiro-Wilk), R Core Team stats Package, Cleveland et al. (1990) STL Decomposition, R forecast Package (Hyndman et al.) (+17 more)

### Community 21 - "bstats.core (StatsError, Matrix, Rng, EPS) (ARCHITECTURE.md)"
Cohesion: 0.34
Nodes (15): bstats.core (StatsError, Matrix, Rng, EPS), Core Layer (Types, Constants, Pure PRNG), Descriptive Statistics Layer, Distributions Layer, Linalg Layer (LU, Cholesky, QR, SVD, Eigen), Metrics Layer (RMSE, MAE, MAPE, sMAPE, AIC/AICc/BIC), Multivariate Layer (PCA, K-Means), Optim Layer (Nelder-Mead, BFGS, MLE) (+7 more)

## Knowledge Gaps
- **99 isolated node(s):** `bstats.distributions_tests`, `bstats.preprocess_tests`, `bstats.metrics_tests`, `bstats.resampling_tests`, `bstats.regression_tests` (+94 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 410 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **44 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `bstats.core` connect `bstats.core (types.blood)` to `bstats.distributions (continuous.blood)`, `bstats.report (svg_charts.blood)`, `bstats.core_tests (core_tests.blood)`, `bstats.linalg (decomp.blood)`, `timeseries/decompose.blood`, `timeseries/garch.blood`, `bstats.descriptive (summary.blood)`, `bstats.tests (compare_tests.blood)`, `timeseries/smoothing.blood`, `bstats.preprocess (impute.blood)`, `bstats.metrics (metrics.blood)`, `bstats.regression (ols.blood)`, `bstats.multivariate (kmeans.blood)`, `bstats.optim (bfgs.blood)`, `core/rng.blood`, `Comparative Validation (cmd_hypothesis.blood)`?**
  _High betweenness centrality (0.125) - this node is a cross-community bridge._
- **What connects `bstats.distributions_tests`, `bstats.preprocess_tests`, `bstats.metrics_tests` to the rest of the system?**
  _99 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `timeseries/arima.blood` be split into smaller, more focused modules?**
  _Cohesion score 0.06451612903225806 - nodes in this community are weakly interconnected._
- **Why does `bstats.distributions` connect `bstats.distributions (continuous.blood)` to `bstats.report (svg_charts.blood)`, `timeseries/garch.blood`, `timeseries/smoothing.blood`, `bstats.tests (compare_tests.blood)`, `bstats.regression (ols.blood)`, `Comparative Validation (cmd_hypothesis.blood)`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `report/types.blood` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Why does `bstats.descriptive` connect `bstats.descriptive (summary.blood)` to `bstats.report (svg_charts.blood)`, `timeseries/garch.blood`, `bstats.tests (compare_tests.blood)`, `bstats.metrics (metrics.blood)`, `bstats.regression (ols.blood)`, `Comparative Validation (cmd_hypothesis.blood)`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._
- **Should `report/pipeline.blood` be split into smaller, more focused modules?**
  _Cohesion score 0.11764705882352941 - nodes in this community are weakly interconnected._