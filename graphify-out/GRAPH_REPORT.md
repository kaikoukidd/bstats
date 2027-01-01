# Graph Report - Blood_Stats  (2027-01-01)

## Corpus Check
- 57 files · ~86,184 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1062 nodes · 1927 edges · 78 communities (34 shown, 44 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 103 edges (avg confidence: 0.83)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
- Community 6
- Community 7
- Community 8
- Community 9
- Community 10
- Community 11
- Community 12
- Community 13
- Community 14
- Community 15
- Community 16
- Community 17
- Community 18
- Community 19
- Community 20
- Community 21
- Community 22
- Community 23
- Community 24
- Community 25
- Community 26
- Community 27
- Community 28
- Community 29
- Community 30
- Community 31
- Community 32
- Community 34
- Community 35
- Community 37
- Community 38
- Community 39
- Community 40
- Community 41
- Community 46
- Community 47
- Community 51
- Community 52
- Community 53
- Community 54
- Community 55
- Community 56
- Community 57
- Community 58
- Community 59
- Community 60
- Community 61
- Community 62
- Community 63
- Community 66
- Community 67
- Community 68
- Community 69
- Community 70
- Community 71
- Community 72
- Community 75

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
- `Multicollinearity Analysis (Pearson Matrix & VIF)` --references--> `bstats.regression`  [EXTRACTED]
  examples/laboratorio2/INFORME_LABORATORIO_2.md → DOCUMENTATION.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **bstats Core & Modeling API Namespaces** — api_reference_core, api_reference_linalg, api_reference_optim, api_reference_metrics, api_reference_preprocess, api_reference_descriptive, api_reference_distributions, api_reference_tests, api_reference_timeseries, api_reference_regression, api_reference_multivariate, api_reference_resampling, api_reference_viz, api_reference_report [EXTRACTED 1.00]
- **Classical Statistical Algorithms & R/SciPy References** — readme_bstats, readme_r_stats, readme_forecast_pkg, readme_tseries_pkg, readme_scipy, readme_royston_1995, readme_cleveland_1990, readme_box_jenkins, readme_bollerslev_1986, readme_durbin_watson, readme_nelder_mead_1965 [EXTRACTED 1.00]
- **Auto-EDA Report Pipeline Dependencies** — architecture_preproc, architecture_desc, architecture_dist, architecture_tests, architecture_metrics, architecture_reg, architecture_ts, architecture_viz, architecture_report [EXTRACTED 1.00]
- **Auto-EDA 6-Stage Pipeline Modules** — documentation_mod_preprocess, documentation_mod_descriptive, documentation_mod_tests, documentation_bstats_timeseries, documentation_bstats_viz, documentation_mod_report [EXTRACTED 1.00]
- **Time Series Analysis & Forecasting Stack** — documentation_stl_decomposition, documentation_stationarity_tests, documentation_exponential_smoothing, documentation_sarima_kalman, documentation_garch_qml [EXTRACTED 1.00]
- **Core Numerical & Statistical Inference Foundation** — documentation_bstats_core, documentation_bstats_linalg, documentation_mod_optim, documentation_mod_distributions [EXTRACTED 1.00]

## Communities (78 total, 44 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.06
Nodes (56): main(), run_workload(), betacf(), betainc_val(), bfgs_minimize(), cholesky_decomp(), dnorm_val(), eval_poly_rev() (+48 more)

### Community 1 - "Community 1"
Cohesion: 0.06
Nodes (58): bstats.distributions, bstats.distributions_tests, betainc (fn), dbeta (fn), dbinom (fn), dchisq (fn), dexp (fn), df (fn) (+50 more)

### Community 2 - "Community 2"
Cohesion: 0.06
Nodes (42): cap:std.sys.Fs, pkg:bsqlite, pkg:csv, blood_stats_examples, bstats.report, bstats.viz, bstats.viz_tests, main (fn) (+34 more)

### Community 3 - "Community 3"
Cohesion: 0.06
Nodes (52): Auto-EDA 6-Stage Pipeline & Report Export, Percentile Bootstrap & k-Fold Cross-Validation, Box-Cox Transformation & Auto-Lambda, Blood csv & bsqlite Official Packages, bstats.core, bstats.linalg, bstats.timeseries, bstats.viz (+44 more)

### Community 4 - "Community 4"
Cohesion: 0.06
Nodes (47): bstats.linalg, bstats.linalg_tests, cholesky (fn), CholeskyResult (struct), ComplexPair (struct), det (fn), dot (fn), eigen_sym (fn) (+39 more)

### Community 5 - "Community 5"
Cohesion: 0.14
Nodes (20): approx_ok(), call_blood(), call_r_bundle(), check_scalar(), check_vec(), ensure_runner_built(), to_np(), run_suite() (+12 more)

### Community 6 - "Community 6"
Cohesion: 0.09
Nodes (25): generate_dataset(), verify_dataset(), main(), run_workload(), approx_ok(), build_env(), calibrate_repeats(), check_parity_workload() (+17 more)

### Community 7 - "Community 7"
Cohesion: 0.05
Nodes (24): args, avg_ms, batch_ms, batches, db, db_path, dll_path, last_res (+16 more)

### Community 8 - "Community 8"
Cohesion: 0.07
Nodes (40): bstats.descriptive, bstats.descriptive_tests, cor_kendall (fn), cor_matrix (fn), cor_pearson (fn), cor_spearman (fn), CorMethod (enum), cov (fn) (+32 more)

### Community 9 - "Community 9"
Cohesion: 0.07
Nodes (34): bstats.tests, bstats.tests_tests, Alternative (enum), anderson_darling (fn), anova_one_way (fn), bartlett_test (fn), breusch_pagan (fn), chisq_gof (fn) (+26 more)

### Community 10 - "Community 10"
Cohesion: 0.15
Nodes (23): adf_test_py(), _expand_poly_ar(), _expand_poly_ma(), fit_arma11_ml(), nll(), unpack(), fit_sarima_py(), nll() (+15 more)

### Community 11 - "Community 11"
Cohesion: 0.10
Nodes (31): bstats.preprocess, bstats.preprocess_tests, boxcox (fn), boxcox_auto (fn), BoxCoxResult (struct), drop_nan (fn), drop_non_finite (fn), filter_by_mask (fn) (+23 more)

### Community 12 - "Community 12"
Cohesion: 0.10
Nodes (27): bstats.metrics, bstats.metrics_tests, bstats.resampling, bstats.resampling_tests, aic (fn), aic_rss (fn), aicc (fn), bic (fn) (+19 more)

### Community 13 - "Community 13"
Cohesion: 0.06
Nodes (4): ArimaForecast, ArimaModel, ArimaOrder, SeasonalOrder

### Community 14 - "Community 14"
Cohesion: 0.07
Nodes (25): API Reference — bstats (0.1.2), bstats.viz API (Pure SVG), Layered Modular DAG Architecture, BENCHMARK — Blood_Stats vs C vs R vs Python, Synthetic SQLite Benchmark Dataset (bench_dataset.db), Contributing to bstats, Blood 0.0.28 Language & Effect Conventions, Compact API Reference for AI Agents (llms.txt) (+17 more)

### Community 15 - "Community 15"
Cohesion: 0.15
Nodes (25): bstats.core, approx_eq (fn), check_finite (fn), check_matrix_finite (fn), check_min_len (fn), check_non_empty (fn), EPS (const), is_finite (fn) (+17 more)

### Community 16 - "Community 16"
Cohesion: 0.14
Nodes (8): run_descriptive_stats_cor(), run_dist_normal_batch(), run_metrics_eval_batch(), run_preprocess_pipeline(), dw_pvalue_normal(), run_multi_pca_kmeans_boot(), run_reg_ols_ridge(), run_tests_suite()

### Community 17 - "Community 17"
Cohesion: 0.14
Nodes (19): bstats.regression, bstats.regression_tests, lasso_fit (fn), logistic_fit (fn), logistic_predict_class (fn), logistic_predict_prob (fn), LogisticResult (struct), ols (fn) (+11 more)

### Community 18 - "Community 18"
Cohesion: 0.11
Nodes (22): Pearson Correlation Heatmap (intdef): i3, inf, rec, def, intdef Dataset, Pearson Correlation Matrix (i3-inf 0.68, i3-rec 0.56, i3-def 0.51, inf-rec 0.37, inf-def 0.05, rec-def 0.24), Variable def, Variable i3, Variable inf, Variable rec, Scatterplot Matrix (pairs) of Model Variables (i3, inf, rec, def) (+14 more)

### Community 19 - "Community 19"
Cohesion: 0.10
Nodes (19): AutoEdaConfig, AutoEdaReport, AutoForecastResult, ColumnAudit, ColumnSummary, CorrelationAnalysis, CsvHeader, CsvLoadOptions (+11 more)

### Community 21 - "Community 21"
Cohesion: 0.34
Nodes (15): bstats.core (StatsError, Matrix, Rng, EPS), Core Layer (Types, Constants, Pure PRNG), Descriptive Statistics Layer, Distributions Layer, Linalg Layer (LU, Cholesky, QR, SVD, Eigen), Metrics Layer (RMSE, MAE, MAPE, sMAPE, AIC/AICc/BIC), Multivariate Layer (PCA, K-Means), Optim Layer (Nelder-Mead, BFGS, MLE) (+7 more)

### Community 22 - "Community 22"
Cohesion: 0.14
Nodes (12): 14-Module Strict Dependency DAG, bstats (0.1.0), bstats (0.1.1) Statistical Library Manual, R Statistical Packages (stats, forecast, tseries, lmtest, car, sandwich, nortest), R (stats, forecast, tseries, lmtest, car, sandwich), SciPy.stats & NumPy, Python SciPy.stats & NumPy.linalg, intdef.txt US Interest Rate & Fiscal Dataset (1948-1996, n=49) (+4 more)

### Community 24 - "Community 24"
Cohesion: 0.24
Nodes (9): bstats.multivariate, bstats.multivariate_tests, kmeans (fn), KmeansResult (struct), pca (fn), pca_transform (fn), PcaResult (struct), test: kmeans clustering convergence, determinism, iner (+1 more)

### Community 26 - "Community 26"
Cohesion: 0.36
Nodes (8): bstats.optim, bfgs (fn), bfgs_fallible (fn), bfgs_grad (fn), grad_fd (fn), hessian_fd (fn), nelder_mead (fn), nelder_mead_fallible (fn)

### Community 27 - "Community 27"
Cohesion: 0.22
Nodes (8): 1. Entorno de Ejecución y Toolchains, 2. Dataset Sintético Reproducible y Protocolo SQLite, 3. Tabla Comparativa por Función y Lenguaje, 4. Análisis de Resultados, Cuellos de Botella y Conclusiones, BENCHMARK — bstats vs C vs R vs Python, Paridad Numérica Verificada, Principales Cuellos de Botella Detectados y Diferencias Algorítmicas, Protocolo de Medición

### Community 28 - "Community 28"
Cohesion: 0.31
Nodes (3): rosenbrock(), run_linalg_chol_solve(), run_optim_bfgs_rosen()

### Community 29 - "Community 29"
Cohesion: 0.22
Nodes (8): Rng (struct), Rng.from_seed (fn), Rng.next_below (fn), Rng.next_f64 (fn), Rng.next_normal (fn), Rng.next_open01 (fn), Rng.next_u64 (fn), Rng.shuffle (fn)

### Community 30 - "Community 30"
Cohesion: 0.39
Nodes (4): db_finalizer(), r_sqlite_close(), r_sqlite_open(), r_sqlite_query()

### Community 32 - "Community 32"
Cohesion: 0.25
Nodes (7): args_all, file_arg, out, p9, raw_in, req, script_dir

### Community 34 - "Community 34"
Cohesion: 0.33
Nodes (3): OptimOptions, OptimResult, ToleranceProfile

### Community 35 - "Community 35"
Cohesion: 0.33
Nodes (5): bstats.core_tests, test: Matrix constructors, accessors, row/col/diag, an, test: sort_f64 sorts ascending and rejects NaN, test: Rng determinism, bounds, normal moments, and shu, test: Matrix and validation StatsError edge cases

### Community 38 - "Community 38"
Cohesion: 0.40
Nodes (4): decompose_classical (fn), DecomposeResult (struct), DecomposeType (enum), stl (fn)

### Community 39 - "Community 39"
Cohesion: 0.40
Nodes (4): garch_fit (fn), garch_forecast (fn), GarchForecast (struct), GarchModel (struct)

### Community 40 - "Community 40"
Cohesion: 0.40
Nodes (4): holt (fn), holt_winters (fn), ses (fn), SmoothingForecast (struct)

## Knowledge Gaps
- **99 isolated node(s):** `bstats.distributions_tests`, `bstats.preprocess_tests`, `bstats.metrics_tests`, `bstats.resampling_tests`, `pkg:bsqlite` (+94 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 410 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **44 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `bstats.core` connect `Community 15` to `Community 1`, `Community 2`, `Community 35`, `Community 4`, `Community 38`, `Community 39`, `Community 8`, `Community 9`, `Community 40`, `Community 11`, `Community 12`, `Community 17`, `Community 24`, `Community 26`, `Community 29`, `Community 31`?**
  _High betweenness centrality (0.131) - this node is a cross-community bridge._
- **What connects `bstats.distributions_tests`, `bstats.preprocess_tests`, `bstats.metrics_tests` to the rest of the system?**
  _99 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.05906553041434029 - nodes in this community are weakly interconnected._
- **Why does `bstats.distributions` connect `Community 1` to `Community 2`, `Community 39`, `Community 40`, `Community 9`, `Community 17`, `Community 31`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.058699101004759384 - nodes in this community are weakly interconnected._
- **Why does `bstats.descriptive` connect `Community 8` to `Community 2`, `Community 39`, `Community 9`, `Community 12`, `Community 17`, `Community 31`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.05593220338983051 - nodes in this community are weakly interconnected._