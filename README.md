# bstats

**`bstats`** is a statistical modeling and time-series forecasting **library** written in **Blood** (`>= 0.0.28`) for data analysts, econometricians, and Blood developers. Inspired by R (`stats`, `forecast`, `tseries`) and `SciPy.stats`, it leverages Blood's algebraic effect system to keep its mathematical, numerical, and SVG rendering core **100% pure** (`caps: []` / zero I/O), while isolating `csv` and `bsqlite` ingestion and `REPORT.md`/`.svg` export behind `std.sys.Fs` and compiling to fast native AOT binaries.

> **Early Development (`v0.2.0`)**: Public APIs and signatures may change without notice; validate before critical production use.

## Key Features

- **Pure mathematical core**: all statistical, numerical, modeling, and rendering functions are pure (no I/O or global mutable state). Only disk/SQLite loaders (`src/report/loaders.blood`) and exporters (`write_svg`, `export_report`, `run_auto_eda_*`) declare `needs { std.sys.Fs }`.
- **Time Series priority**: `diff`, ACF/PACF, classical and STL decomposition, ADF, KPSS, Ljung-Box, SMA/EMA/WMA, SES/Holt/Holt-Winters, full **ARIMA/SARIMA** models with confidence intervals, and **GARCH(p,q)** volatility modeling.
- **100% pure-Blood visualization**: 27 standalone vector `.svg` chart families (histogram + KDE, boxplot, Q-Q plot, ARIMA/GARCH forecasts with confidence bands, ACF/PACF correlograms, 4-panel decomposition, scatter + OLS line, residuals vs. fitted, 2D PCA/K-Means projection, and correlation heatmap).
- **Automated Analyst (`bstats.report`)**: end-to-end pipeline using Blood's native **`csv`** and **`bsqlite`** packages for data audit/imputation, normality tests with textual interpretation, significant correlations, deseasonalization, automatic forecast selection (AICc/RMSE), and export to `REPORT.md` + `charts/*.svg`.
- **Real numerical validation**: 125 Blood unit tests (`tests/unit/`), 299 comparative checks against **R `4.4.1`** and **Python `3.12` (`numpy`/`scipy`)** (`tests/compare/run_compare.py`), isolated SQLite QA harness (`tests/qa/qa_sqlite_harness.py`), and 12-workload multi-language benchmark (`BENCHMARK.md`).

## Installation & Requirements

- **Blood compiler**: `blood >= 0.0.28` + LLVM on `PATH`.
  - On Windows (PowerShell):
    ```powershell
    $env:PATH = "$env:LOCALAPPDATA\Programs\Blood\bin;C:\Program Files\LLVM\bin;" + $env:PATH
    ```
- **Library dependencies** (official Blood packages):
  - `csv` (pure) — CSV/TSV parsing in `bstats.report`.
  - `bsqlite` (`[.Clock, .Fs, .Random, .Stdio]`) — SQLite 3 access in `bstats.report`.
- **Only for `tests/compare/` & `benchmarks/`** (not required by the library):
  - R `4.4.1` (`Rscript.exe`), GCC (`gcc.exe`), and Python `3.12` with `numpy` and `scipy`.

### Download & Use `bstats` as a Dependency

**Option A — Directly from GitHub in `package.blood`** (then run `blood pkg lock`; for pure math/in-memory SVG only, set `caps: []` and omit `grants`):

```blood
Package {
    name: "my_app"
    version: "0.1.0"
    entry: "my_app.main"
    caps: [.Clock, .Fs, .Random, .Stdio]
    deps: [
        Dep { name: "bstats", source: .Git { url: "https://github.com/kaikoukidd/bstats.git", tag: "v0.2.0" }, caps: [.Clock, .Fs, .Random, .Stdio] }
    ]
    grants: [
        Grant { via: ["bstats", "bsqlite"], source: .Blood, caps: [.Clock, .Fs, .Random, .Stdio] }
    ]
}
```

**Option B — Clone locally:**

```powershell
git clone https://github.com/kaikoukidd/bstats.git
cd bstats
blood test
```

And reference it via `.Path { path: "../bstats" }` (or as a workspace member) in your `package.blood`:

```blood
Dep { name: "bstats", source: .Path { path: "../bstats" }, caps: [.Clock, .Fs, .Random, .Stdio] }
```

### Development & Verification Commands

```powershell
# Type, effect, and borrow checking
blood check

# Static linter
blood lint

# Run all 125 unit tests (R1-R9 + QA) without verdict cache
$env:BLOOD_NO_VERDICT_CACHE = "1"
blood test

# Run 299 comparative checks against R 4.4.1 and Python 3.12
python tests/compare/run_compare.py

# Run isolated SQLite QA harness
python tests/qa/qa_sqlite_harness.py

# Run multi-language benchmark (Blood vs C vs R vs Python)
python benchmarks/run_benchmarks.py

# Generate the 10 showcase SVG charts under examples/output/
blood run blood_stats_examples.main
```

## Namespace Structure

| Namespace | Source Files | Responsibility | Effects (`needs`) |
|---|---|---|---|
| `bstats.core` | `src/core/{types,rng}.blood` | `StatsError`, `Matrix`, `sort_f64`, `NaN`/finiteness helpers, pure PRNG `Rng` (SplitMix64 + Xoshiro256**) | None (pure) |
| `bstats.linalg` | `src/linalg/{vec_ops,mat_ops,decomp,eigen,svd}.blood` | Vectors/matrices, LU, Cholesky, QR, `solve`/`solve_cholesky_factor`/`lstsq`, `inv`/`det`/`log_det_spd`, symmetric & general eigen, column-major Jacobi SVD, `pinv` | None (pure) |
| `bstats.optim` | `src/optim/{nelder_mead,bfgs,mle}.blood` | Nelder-Mead, BFGS (FD & analytic gradient, reused scratch buffers), `mle_maximize`, `mle_se` | None (pure) |
| `bstats.metrics` | `src/metrics/metrics.blood` | `rmse`, `mae`, `mape`, `smape`, `aic`, `aicc`, `bic`, `aic_rss` | None (pure) |
| `bstats.preprocess` | `src/preprocess/{impute,outliers,scale}.blood` | Imputation (`NaN`/`Option<f64>` linear, ffill, bfill), outliers (IQR, Z, MAD), scaling (Min-Max, Z, log, log1p, Box-Cox) | None (pure) |
| `bstats.descriptive` | `src/descriptive/{summary,correlation}.blood` | Means (arithmetic/geometric/harmonic), median, mode, variance/SD/MAD/IQR, R quantiles `1..=9`, skewness, kurtosis, cov/cor (Pearson/Spearman/Kendall) | None (pure) |
| `bstats.distributions` | `src/distributions/{special,continuous,discrete}.blood` | Special functions (`erf`, `lgamma`, `digamma`, `gammainc`, `betainc`); PDF/PMF, CDF, quantiles, and samplers for 10 distributions | None (pure) |
| `bstats.tests` | `src/tests/{types,normality,compare_tests,contingency,diagnostics,econometric_tests,inference_tests}.blood` | Normality, parametric/non-parametric comparisons, contingency/GoF, homoscedasticity, DW, BG, RESET, ARCH-LM, GQ, Chow, CUSUM, `cor_test`, `var_test`, `p_adjust`, proportions, `tukey_hsd` | None (pure) |
| `bstats.timeseries` | `src/timeseries/{ops,decompose,stationarity,smoothing,arima,garch,econometrics_ts,arimax_auto,var_johansen}.blood` | `diff`, SMA/EMA/WMA, ACF/PACF/CCF, decomposition/STL, ADF/KPSS/PP/LB/BP, SES/Holt/HW, ARIMA/SARIMA/ARIMAX/`auto_arima`, GARCH, Granger, Engle-Granger, VAR/IRF/FEVD/Johansen | None (pure) |
| `bstats.regression` | `src/regression/{ols,logistic,regularized,econometrics,diagnostics,wls_gls_iv,glm_rlm}.blood` | OLS, WLS, GLS, polynomial, logistic, Poisson GLM, Huber `rlm`, Ridge, Lasso, 2SLS (`iv_2sls`), VIF, condition number, influence (`hatvalues`/`cooks_distance`/etc.), Wald/ANOVA, HC/HAC, PW/CO | None (pure) |
| `bstats.multivariate` | `src/multivariate/{pca,kmeans}.blood` | SVD-based PCA, `pca_transform`, K-Means++ | None (pure) |
| `bstats.resampling` | `src/resampling/resampling.blood` | Simple & stratified sampling, `bootstrap`, `kfold_splits`, `cross_validate` | None (pure) |
| `bstats.viz` | `src/viz/{svg_core,svg_charts,svg_charts_extra,svg_charts_stat,svg_lm_diagnostics}.blood` | 27 pure SVG chart families (incl. `svg_violin_plot`, `svg_ecdf`, `svg_roc_curve`, `svg_irf`, `svg_fevd`, themes/palettes/legend positioning in `PlotConfig`); isolated `write_svg` | Pure except `write_svg` (`std.sys.Fs`) |
| `bstats.report` | `src/report/{types,loaders,pipeline,markdown,export,regression_report}.blood` | **R7 Auto-EDA** & **R9 Auto-Regression**: `parse_csv`, CSV/SQLite loaders, `auto_eda`, `auto_regression_report`, `render_*`, `export_*` | Pure except disk/SQLite loaders & exporters (`std.sys.Fs`) |

## Available Functions & Validated Tolerances vs. R / Python

Exact tolerances verified by `python tests/compare/run_compare.py` against **R `4.4.1`** and **Python `3.12` (`numpy`/`scipy`)** (299 checks):

| Module | Key Functions | Reference | Checks | Validated Tolerance (`abs_tol` / `rel_tol`) |
|---|---|---|---:|---|
| `linalg` | `lu`, `cholesky`, `qr`, `solve`, `solve_cholesky_factor`, `det`, `inv`, `log_det_spd`, `svd`, `pinv`, `eigen_sym`, `eigenvalues_general`, `lstsq` | `numpy.linalg` / `scipy.linalg` | 12 | `1e-10` (LU/Chol/QR/solve/det/inv), `1e-9` (SVD/pinv/eigen/lstsq) |
| `optim` | `bfgs`, `nelder_mead`, `mle_maximize`, `mle_se` | R `stats::optim` / analytical MLE | 7 | `1e-6` (BFGS/MLE), `1e-5` (Nelder-Mead Rosenbrock) |
| `preprocess` | `impute_linear`, `impute_ffill_bfill`, `outliers_iqr`, `outliers_mad`, `scale_zscore`, `scale_zscore_pop`, `boxcox_auto` | R `stats::scale` / `scipy.stats.boxcox` | 7 | `1e-10` (imputation/outliers), `1e-8` / `1e-7` (`zscore`), `1e-5` (`boxcox_auto`) |
| `descriptive` | `mean`, `geometric_mean`, `harmonic_mean`, `median`, `variance`, `sd`, `mad_raw`, `iqr`, `quantile_type` (`1..=9`), `skewness`, `kurtosis`, `cov_matrix`, `cor_matrix` | R `stats` | 21 | `1e-10` / `1e-10` |
| `distributions` | `d*`/`p*`/`q*`/`r*` for Normal, t, $\chi^2$, F, Exponential, Gamma, Beta, Uniform, Binomial, Poisson, plus `ptukey`/`qtukey` | R `stats` + KS GoF (`scipy.stats`) | 42 | `1e-9` / `1e-8` (+ KS `p >= 0.005` on 2000 `r*` draws; `ptukey` `1e-4`, `qtukey` `1e-3`) |
| `metrics` | `rmse`, `mae`, `mape`, `smape`, `aic`, `aicc`, `bic`, `aic_rss` | R `forecast::accuracy` / `stats::AIC`, `BIC` | 8 | `1e-10` / `1e-10` |
| `tests` | `shapiro_wilk` (AS R94), `jarque_bera`, `ks_test_*`, `anderson_darling`, `t_test_*`, `anova_one_way`, `mann_whitney_u`, `wilcoxon_signed_rank`, `kruskal_wallis`, `chisq_*`, `fisher_exact`, `levene_test`, `bartlett_test`, `breusch_pagan`, `white_test`, `durbin_watson*`, `breusch_godfrey`, `reset_test`, `arch_lm_test`, `goldfeld_quandt`, `chow_test`, `cusum_test`, `cor_test`, `var_test`, `p_adjust`, `prop_test_*`, `binom_test`, `mcnemar_test`, `tukey_hsd` | R `stats` / `tseries` / `lmtest` / `car` + `scipy.stats.anderson` | 20 | Stat: `1e-7` (`1e-6` Shapiro-Wilk), p-val: `1e-5` / `1e-5` (`tukey_hsd` `1e-3`) |
| `timeseries` | `diff`, `acf`, `pacf`, `ccf`, `sma`, `decompose_classical`, `stl`, `adf_test`, `adf_test_with`, `pp_test`, `kpss_test`, `ljung_box`, `box_pierce`, `granger_test`, `engle_granger`, `ses`, `holt`, `holt_winters`, `arima_fit`, `sarima_fit`, `arimax_fit`, `auto_arima`, `var_fit`, `irf`, `fevd`, `johansen_test`, `garch_fit` | R `stats` / `forecast` / `tseries` / `lmtest` / `urca` + Python QML `GARCH(1,1)` | 33 | Ops/CCF/VAR/IRF/FEVD: `1e-10`–`1e-7`; STL/PP/Granger/Johansen: `1e-6`–`1e-5`; ARIMA/ARIMAX: `5e-3`–`2e-2`; GARCH(1,1): `5e-3` |
| `regression` | `ols`, `ols_simple`, `wls`, `gls`, `poly_fit`, `logistic_fit`, `ridge_fit`, `lasso_fit`, `vif`, `confint`, `vcov_hc`, `vcov_hac`, `coef_test`, `prais_winsten`, `cochrane_orcutt`, `condition_number`, `hatvalues`/`rstandard`/`rstudent`/`cooks_distance`/`dffits`, `ols_predict_interval`, `wald_test`/`linear_hypothesis`, `anova_models`, `iv_2sls`, `glm_poisson`, `rlm` | R `stats::lm`/`glm`, `car`, `sandwich`, `MASS::rlm` + Python Ridge/Lasso KKT | 32 | OLS/WLS/GLS/2SLS/influence/intervals/Wald/ANOVA: `1e-8`–`1e-7`; Logistic/Poisson/Lasso: `1e-6`; `rlm`: `1e-5` |
| `multivariate` | `pca`, `pca_transform`, `kmeans` | R `stats::prcomp` / exact SSE | 3 | PCA sdev & cosine alignment: `1e-8`; K-Means inertia: `1e-6` |
| `resampling` | `sample_indices`, `sample_f64`, `stratified_sample_indices`, `bootstrap`, `kfold_splits`, `cross_validate` | Exact mean / theoretical SE / exhaustive partition | 4 | Estimate: `1e-10`; bootstrap SE: `|Δ| <= 0.08` |
| `viz` | 27 SVG families (incl. `svg_forecast_xy`, `svg_arima_forecast_xy`, `svg_correlation_heatmap`, `svg_scatter_matrix`, `svg_lm_diagnostics`) | XML `ElementTree` + structural elements | 22 | Well-formed XML, no `NaN`/`Infinity`, panels/bands/dashed lines |
| `phase9_ext` | R9 extensions across `distributions` (`ptukey`/`qtukey`), `tests`, `timeseries` (`var_fit`/`irf`/`fevd`/`johansen_test`/`arimax_fit`/`auto_arima`), and `regression` (`wls`/`gls`/`iv_2sls`/`glm_poisson`/`rlm`/influence/Wald/ANOVA) | R `stats` / `car` / `MASS` / `urca` / `vars` | 88 | Same per-module tolerances as above |
| `report` (**R7/R9**) | `parse_csv`, `load_csv_file`, `load_sqlite_*`, `auto_eda`, `auto_eda_series`, `auto_regression_report`, `render_*`, `export_*`, `run_auto_eda_*` | Blood E2E tests (`MemFs`, `csv`, `bsqlite`) | — | Verified in `report_tests.blood` & `phase9_ext_tests.blood` (`REPORT.md` + valid XML SVGs) |

See all exact signatures in [API_REFERENCE.md](./API_REFERENCE.md) or the compact AI-agent index [llms.txt](./llms.txt).

## Complete Example: Load Data and Generate `REPORT.md` + `.svg` Charts

```blood
namespace my_analysis

priv fn run_report() -> u8 needs { std.sys.Fs, std.sys.Stdio } {
    let csv_opts = bstats.report.CsvLoadOptions {
        delimiter: ',',
        header: .FirstRow,
    }
    let cfg = bstats.report.AutoEdaConfig {
        target_col: 0,
        impute: .Linear,
        outlier_method: .Iqr { k: 1.5 },
        alpha: 0.05,
        seasonal_period: .Some(12),
        forecast_horizon: 12,
        criterion: .Aicc,
        confidence_levels: [80.0, 95.0],
        tol_profile: .Strict, // or .Fast for rapid exploratory runs (~1e-8)
    }

    // Option A: directly from CSV to REPORT.md + charts/*.svg
    let res: Result<bstats.report.ExportedReport, bstats.report.ReportError> = try {
        bstats.report.run_auto_eda_csv(
            "data/sales.csv",
            "monthly_sales",
            csv_opts,
            cfg,
            "report_output",
        )?
    }

    // Option B: from SQLite (using the native bsqlite package)
    // let res = try {
    //     bstats.report.run_auto_eda_sqlite(
    //         "data/metrics.db",
    //         "SELECT date, sales, price FROM sales ORDER BY date;",
    //         "sales_sql",
    //         cfg,
    //         "report_output",
    //     )?
    // }

    // Option C: in-memory (100% pure for auto_eda)
    // let ds = bstats.report.TabularDataset.from_series("demo", "y", series)?
    // let rep = bstats.report.auto_eda(ds, cfg)?
    // let exported = bstats.report.export_report(rep, "report_output")?

    match move res {
        .Ok(exported) => {
            std.sys.Stdio.println("Report written to: ${exported.markdown_path}")
            for p in exported.svg_paths {
                std.sys.Stdio.println("  SVG: ${p}")
            }
            0u8
        }
        .Err(err) => {
            std.sys.Stdio.eprintln("Error: ${std.text.show(err)}")
            1u8
        }
    }
}

pub fn main() -> u8 {
    provide { std.sys.Host } {
        run_report()
    }
}
```

Generated files under `report_output/`:
- `REPORT.md` (executive summary, audit tables, descriptive stats, normality, correlations, ADF/KPSS, candidate evaluation, and forecasts with confidence intervals).
- `charts/histograma_kde.svg`
- `charts/qq_plot.svg`
- `charts/correlacion.svg` (when `>= 2` numeric columns exist)
- `charts/descomposicion.svg` (when seasonality is detected or configured)
- `charts/pronostico.svg`

## Pure-Blood SVG Gallery

Generated directly by `bstats.viz` with zero external graphics dependencies (`examples/output/`):

| SARIMA Forecast (Light) | SARIMA Forecast (Dark) |
|---|---|
| ![SARIMA Forecast](./examples/output/ts_sarima_forecast.svg) | ![SARIMA Forecast Dark](./examples/output/ts_sarima_forecast_dark.svg) |

| GARCH Volatility | STL Decomposition |
|---|---|
| ![GARCH Volatility](./examples/output/ts_garch_volatility.svg) | ![STL Decomposition](./examples/output/ts_stl_decomposition.svg) |

## References & Acknowledgments

`bstats` is an independent implementation written in **Blood**. It does not copy or redistribute third-party source code; it takes inspiration from public APIs and standard statistical literature, and uses open-source libraries strictly as **numerical validation references** in `tests/compare/` and `benchmarks/`:

- **R Core Team** — [`stats`](https://www.r-project.org/) (API reference, distributions, hypothesis tests, OLS, decomposition, and ARIMA; GPL-2 / GPL-3).
- **`forecast`** (Rob J. Hyndman et al.) — exponential smoothing, ETS, ARIMA/SARIMA, `auto.arima`, and forecast accuracy metrics reference (GPL-3).
- **`tseries`** (Adrian Trapletti, Kurt Hornik) — ADF, KPSS, Jarque-Bera, and GARCH reference (GPL-2).
- **`lmtest`**, **`car`**, **`sandwich`**, **`MASS`**, **`urca`**, **`vars`** — econometric diagnostic tests (BG, GQ, RESET, Chow, HC/HAC, Wald/linearHypothesis, RLM, PP, Johansen, VAR/IRF/FEVD) reference (GPL-2 / GPL-3).
- **SciPy (`scipy.stats`, `scipy.optimize`, `scipy.linalg`)** — distributions, statistical tests, numerical optimization, and linear algebra reference (BSD-3-Clause).
- **statsmodels** — time series diagnostics, regression, and information criteria reference (BSD-3-Clause).
- **scikit-learn** — regularization (Ridge/Lasso), PCA, K-Means, and cross-validation reference (BSD-3-Clause).
- **Native Blood ecosystem packages** (used in `bstats.report` for ingestion): `csv` (pure CSV/TSV parser) and `bsqlite` (native SQLite 3 engine).
- **Cited classical algorithms & literature**:
  - Royston, P. (1995) — *Algorithm AS R94* (Shapiro-Wilk).
  - Cleveland, R. B. et al. (1990) — *STL: A Seasonal-Trend Decomposition Procedure Based on Loess*.
  - Box, G. E. P. & Jenkins, G. M. — ARIMA/SARIMA methodology.
  - Bollerslev, T. (1986) — GARCH models.
  - Durbin, J. & Watson, G. S. — Durbin-Watson serial correlation statistic.
  - Nelder, J. A. & Mead, R. (1965) — Nelder-Mead simplex optimization.

Any additional reference library or algorithm added to `tests/compare/` or documentation should be listed here with its authorship and license.

## Documentation

- [API_REFERENCE.md](./API_REFERENCE.md) — full human API reference (types, signatures, errors, effects, and tolerances).
- [VISUALIZATION.md](./VISUALIZATION.md) — catalog of all 27 SVG chart families with previews.
- [DOCUMENTATION.md](./DOCUMENTATION.md) — complete technical usage guide (352 public functions, 94 types/constants).
- [BENCHMARK.md](./BENCHMARK.md) — multi-language benchmark report (Blood vs C vs R vs Python).
- [llms.txt](./llms.txt) / [llms-full.txt](./llms-full.txt) — compact AI-agent index + recipes (`llms.txt`) and full 352-signature reference (`llms-full.txt`).
- [ARCHITECTURE.md](./ARCHITECTURE.md) — modular DAG design and repository layout.
- [CONTRIBUTING.md](./CONTRIBUTING.md) — code, testing, and commit conventions.

## Status

**`v0.2.0` (Performance & Hardening Release — R1–R9 + QA + Benchmarks + Technical Docs)**:
- `blood check`: `ok: check`
- `blood lint`: 0 errors, 0 warnings
- `blood test`: **125 / 125 PASS**
- `python tests/compare/run_compare.py`: **299 / 299 PASS** against R `4.4.1`, C, and Python `3.12`
- `python tests/qa/qa_sqlite_harness.py`: PASS (`16` checks, `9` negative errors, `rollback_verified: true`)
- `python benchmarks/run_benchmarks.py`: **12 / 12 workloads PASS** with verified cross-language parity
- **What's New (`v0.2.0`)**: Thin QR pre-reduction for tall rectangular `svd` (`m > 2*n`), `garch_fit_no_se` for fast point-estimate QML fits, Kalman/GARCH buffer reuse, and pre-reserved `auto_eda`/SVG/Markdown builders, on top of the `v0.1.2` security hardening.

## License

Licensed under the [MIT License](./LICENSE).

> Note: `bstats` itself contains 100% original Blood source code. External R (`stats`, `forecast`, `tseries`, `lmtest`, `car`, `sandwich`, `MASS`, `urca`, `vars`) and Python (`numpy`, `scipy`) packages are used strictly as optional local validation references under `tests/compare/` and `benchmarks/` and are not bundled or redistributed with `bstats`.
