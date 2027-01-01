# Architecture — bstats

`bstats` follows a layered modular architecture with a strict directed acyclic graph (DAG) to guarantee mathematical purity, maintainability, and clean compilation in Blood.

## Layer Diagram

```mermaid
flowchart TD
    Core["Core / Numeric Types / Pure PRNG"]
    Linalg["Linear Algebra (LU, Cholesky, QR, SVD, Eigen)"]
    Optim["Numerical Optimization (Nelder-Mead, BFGS, MLE)"]
    Preproc["Preprocessing & Cleaning"]
    Desc["Descriptive Statistics"]
    Dist["Distributions (PDF, CDF, Quantiles, RNG)"]
    Metrics["Metrics (RMSE, MAE, MAPE, sMAPE, AIC/AICc/BIC)"]
    Tests["Hypothesis & Diagnostic Tests"]
    Reg["Regression (OLS, Polynomial, Logistic, Ridge, Lasso)"]
    TS["Time Series (ACF/PACF, STL, ADF/KPSS, ETS, ARIMA/SARIMA, GARCH)"]
    Multi["Multivariate (PCA, K-Means)"]
    Resamp["Sampling & Resampling (Bootstrap, k-fold)"]
    Viz["Pure Visualization (SVG + Heatmap)"]
    Report["Report / Auto-EDA (CSV, SQLite, REPORT.md)"]

    Core --> Linalg
    Core --> Preproc
    Core --> Desc
    Core --> Dist
    Core --> Metrics
    Core --> Resamp
    Linalg --> Optim
    Linalg --> Tests
    Desc --> Tests
    Dist --> Tests
    Desc --> Reg
    Dist --> Reg
    Linalg --> Reg
    Metrics --> Reg
    Desc --> TS
    Linalg --> TS
    Optim --> TS
    Dist --> TS
    Tests --> TS
    Metrics --> TS
    Linalg --> Multi
    Desc --> Resamp
    Desc --> Viz
    Dist --> Viz
    Reg --> Viz
    TS --> Viz
    Optim --> Report
    Preproc --> Report
    Desc --> Report
    Dist --> Report
    Tests --> Report
    Metrics --> Report
    Reg --> Report
    TS --> Report
    Viz --> Report
```

## Directory Structure

```text
bstats/
├── src/
│   ├── core/            # Base types, constants, NaN/None helpers, pure PRNG
│   ├── linalg/          # Vectors, matrices, LU, Cholesky, QR, SVD, eigenvalues
│   ├── optim/           # Nelder-Mead, BFGS, MLE helpers
│   ├── preprocess/      # Imputation (linear, ffill), outliers (IQR, Z, MAD), scaling (Min-Max, Z, log, Box-Cox)
│   ├── descriptive/     # Means, median, mode, variance, IQR, quantiles, skewness, kurtosis, correlations
│   ├── distributions/   # Normal, t, Chi2, F, Binomial, Poisson, Exp, Gamma, Beta, Uniform
│   ├── tests/           # Normality, mean/median comparisons, contingency, homoscedasticity, Durbin-Watson
│   ├── metrics/         # RMSE, MAE, MAPE, sMAPE, AIC, AICc, BIC
│   ├── regression/      # OLS, polynomial, logistic, Ridge, Lasso
│   ├── timeseries/      # ACF, PACF, diff, STL/classical, ADF, KPSS, Ljung-Box, MA, ETS, ARIMA/SARIMA, GARCH
│   ├── multivariate/    # PCA, K-Means
│   ├── resampling/      # Simple/stratified sampling, Bootstrap, k-fold
│   ├── viz/             # 27 pure SVG chart families (incl. correlation heatmap, LM diagnostics) + write_svg
│   └── report/          # R7 Auto-EDA & R9 Auto-Regression: types, CSV/SQLite loaders, pipelines, markdown, export
├── tests/
│   ├── unit/            # Unit & QA suites in Blood (125 tests) validated against R and E2E
│   ├── compare/         # Automated comparative suite (299 checks) against R 4.4.1 and Python 3.12
│   └── qa/              # Isolated SQLite QA harness with fixtures and rollback verification
├── benchmarks/          # Multi-language benchmark harness (Blood, C, R, Python) on shared SQLite
├── examples/            # Executable examples and sample SVG outputs
├── API_REFERENCE.md     # Detailed human API reference
├── ARCHITECTURE.md
├── BENCHMARK.md         # Measured multi-language benchmark report
├── CONTRIBUTING.md
├── DOCUMENTATION.md     # Complete technical usage guide
├── LICENSE
├── llms.txt             # Compact signature index and recipes for AI agents
├── package.blood
├── README.md
├── VISUALIZATION.md     # Catalog of all 27 SVG chart families
├── workspace.blood
└── .gitignore
```

## Design Principles

- **Pure core**: every function in `src/` (except explicit `.svg`/`REPORT.md` writers and disk/SQLite loaders in `report/loaders.blood`) is pure: same inputs → same output, no mutable global state.
- **Separation of computation and output**: `viz/` builds a pure SVG or ASCII string first; writing to disk is optional and isolated.
- **Single numerical engine**: regression, ARIMA/SARIMA, GARCH, and PCA reuse `linalg/` and `optim/` instead of duplicating matrix routines.
- **Explicit PRNG**: stochastic functions (`rnorm`, sampling, Bootstrap, K-Means) accept an explicit state/seed and thread state deterministically.
- **Numerical stability**: prefer log-space formulations (`log-gamma`, `log-likelihood`), QR/Cholesky decompositions over direct matrix inversion, and explicit tolerances.

## Verification Strategy

1. **Unit & QA tests (`tests/unit/`, `tests/qa/`)**: mathematical identities (PDF/CDF/quantiles, $A = LU$, $A = QR$, $A = U\Sigma V^T$), edge cases (`NaN`, constant series, small samples), negative error coverage, isolated SQLite fixtures with `ROLLBACK`, and exact R reference values.
2. **Comparative tests (`tests/compare/`)**: reproducible scripts running live references in R (`stats`, `forecast`, `tseries`, `lmtest`, `car`) and Python (`scipy.stats`, `numpy`) and asserting `bstats` matches within documented numerical tolerances.
3. **Visualization verification**: well-formed XML validation of every SVG with expected structural elements (axes, labels, grids, legends, confidence bands, significance lines, multi-panels, 2D projections, heatmap) and non-empty ASCII/Unicode outputs.
4. **Multi-language benchmarks (`benchmarks/`)**: isolated subprocess runs over a shared SQLite database measuring latency, throughput, Win32 peak RAM/CPU%, query counts, and cross-language output parity.
