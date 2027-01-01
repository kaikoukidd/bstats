# Complete Technical Manual — `bstats` (`0.2.0`)

**`bstats`** is a production-grade statistical and numerical modeling library written entirely in **Blood** (`>= 0.0.28`), inspired by R's core (`stats`, `forecast`, `tseries`) and `SciPy.stats`, with a primary focus on **Time Series**, standalone SVG visualization, and an **Auto-EDA** pipeline (`bstats.report`) capable of ingesting arrays, CSV, and SQLite to generate `REPORT.md` reports and `.svg` charts with no external graphics dependencies.

> **Source of truth**: all documentation of signatures, preconditions, numerical limits, effects, and error variants in this manual has been verified directly against the source code in `src/**/*.blood` (14 modules, 94 public types/constants, and 352 public functions).

---

## Table of Contents

1. [Introduction, Installation, Architecture, and Blood Conventions](#1-introduction-installation-architecture-and-blood-conventions)
2. [Cross-Cutting Validation Rules, Data Types, and Formats](#2-cross-cutting-validation-rules-data-types-and-formats)
3. [Complete Module Reference](#3-complete-module-reference)
   - [3.1 `bstats.core`](#31-bstatscore)
   - [3.2 `bstats.linalg`](#32-bstatslinalg)
   - [3.3 `bstats.optim`](#33-bstatsoptim)
   - [3.4 `bstats.metrics`](#34-bstatsmetrics)
   - [3.5 `bstats.preprocess`](#35-bstatspreprocess)
   - [3.6 `bstats.descriptive`](#36-bstatsdescriptive)
   - [3.7 `bstats.distributions`](#37-bstatsdistributions)
   - [3.8 `bstats.tests`](#38-bstatstests)
   - [3.9 `bstats.timeseries`](#39-bstatstimeseries)
   - [3.10 `bstats.regression`](#310-bstatsregression)
   - [3.11 `bstats.multivariate`](#311-bstatsmultivariate)
   - [3.12 `bstats.resampling`](#312-bstatsresampling)
   - [3.13 `bstats.viz`](#313-bstatsviz)
   - [3.14 `bstats.report`](#314-bstatsreport)
4. [Best Practices, End-to-End Patterns, and Common Error Troubleshooting](#4-best-practices-end-to-end-patterns-and-common-error-troubleshooting)

---

## 1. Introduction, Installation, Architecture, and Blood Conventions

### 1.1 Environment requirements and dependencies

| Component | Requirement / Version | Role |
|---|---|---|
| Blood compiler | `blood >= 0.0.28` | AOT compilation, type/effect checking (`blood check`), linter (`blood lint`), and tests (`blood test`) |
| LLVM | LLVM in `PATH` (`C:\Program Files\LLVM\bin` on Windows) | Native code generation backend |
| `csv` | Official Blood package (pure) | RFC-4180 CSV/TSV parsing in `bstats.report.parse_csv` |
| `bsqlite` | Official Blood package (`caps: [.Clock, .Fs, .Random, .Stdio]`) | Native SQLite 3 database access in `bstats.report.load_sqlite_*` |

On **Windows (PowerShell)**, make sure to add Blood and LLVM to `PATH` before compiling:

```powershell
$env:PATH = "$env:LOCALAPPDATA\Programs\Blood\bin;C:\Program Files\LLVM\bin;" + $env:PATH
```

### 1.2 Configuring `package.blood` and `workspace.blood`

In Blood `0.0.28`, the root manifest `package.blood` of `bstats` declares:

```blood
Package {
    name: "bstats"
    version: "0.2.0"
    caps: [.Clock, .Fs, .Random, .Stdio]
    batches: [
        Batch { name: "lib", include: ["src/*"] },
        Batch { name: "tests", marks: [.Test, .Leaf], include: ["tests/unit/*"] },
    ]
    deps: [
        Dep { name: "csv", source: .Blood },
        Dep { name: "bsqlite", source: .Blood, caps: [.Clock, .Fs, .Random, .Stdio] },
    ]
}
```

To consume `bstats` from an application or workspace member package (`workspace.blood`), declare the dependency with the required capabilities:

```blood
Package {
    name: "mi_aplicacion"
    version: "0.1.0"
    entry: "mi_aplicacion.main"
    deps: [
        Dep { name: "bstats", caps: [.Clock, .Fs, .Random, .Stdio] }
    ]
}
```

> **Note on workspaces in Blood `0.0.28`**: local consumer packages must be listed in the `members` field of `workspace.blood` alongside `"."` to share dependency resolution and `package.lock`.

Standard development and verification commands:

```powershell
$env:BLOOD_NO_VERDICT_CACHE = "1"
blood check                    # Static verification of types, effects, and borrows
blood lint                     # Static analysis (detects silent catches, unnecessary clones, etc.)
blood test --show-output       # Full execution of unit and QA tests
blood build mi_app.main --release -o mi_app.exe
```

### 1.3 Mathematical purity vs. algebraic effects (`needs`)

A core architectural guarantee of `bstats` is the **strict separation between pure computation and system effects**:

- **343 of the 352 public functions are 100% pure** (no `needs` clause, no I/O, no mutable global state). This includes all routines in `core`, `linalg`, `optim`, `metrics`, `preprocess`, `descriptive`, `distributions`, `tests`, `timeseries`, `regression`, `multivariate`, `resampling`, all SVG string generation in `viz` (`svg_*`, `escape_xml`), the `report.parse_csv` parser, the `TabularDataset.*` constructors, the `report.auto_eda` / `report.auto_eda_series` / `report.auto_regression_report` analytical pipelines, and `report.render_markdown` / `report.render_regression_markdown`.
- **Only 9 public functions declare effects (`needs { std.sys.Fs }`)**:
  1. `bstats.viz.write_svg`
  2. `bstats.report.load_csv_file`
  3. `bstats.report.load_sqlite_from_db`
  4. `bstats.report.load_sqlite_query`
  5. `bstats.report.load_sqlite_table`
  6. `bstats.report.export_report`
  7. `bstats.report.export_regression_report`
  8. `bstats.report.run_auto_eda_csv`
  9. `bstats.report.run_auto_eda_sqlite`

In real application entry points, the `std.sys.Fs` effect (and optionally `std.sys.Stdio`) is provided by the host runtime:

```blood
pub fn main() -> u8 {
    provide { std.sys.Host } {
        ejecutar_analisis()
    }
}
```

In in-memory unit tests, the filesystem can be isolated without touching disk using `std.sys.MemFs()`:

```blood
provide { std.sys.MemFs() } {
    bstats.viz.write_svg("out/grafico.svg", svg)?
}
```

### 1.4 Modular architecture (strict 14-module DAG)

Dependencies between modules form a strict **Directed Acyclic Graph (DAG)** with no cycles or reverse coupling:

```mermaid
flowchart TD
    Core["1. core (Types, Matrix, Rng, StatsError)"]
    Linalg["2. linalg (LU, Cholesky, QR, SVD, Eigen)"]
    Optim["3. optim (Nelder-Mead, BFGS, MLE)"]
    Metrics["4. metrics (RMSE, MAE, MAPE, sMAPE, AIC/BIC)"]
    Preproc["5. preprocess (Imputation, Outliers, Scaling)"]
    Desc["6. descriptive (Summary, Quantiles, Correlations)"]
    Dist["7. distributions (Special, 10 distributions)"]
    Tests["8. tests (35 hypothesis & diagnostic functions)"]
    TS["9. timeseries (Ops, STL, ADF/PP/KPSS, ETS, ARIMA/ARIMAX, VAR, GARCH)"]
    Reg["10. regression (OLS, WLS/GLS/2SLS, Poly, Logistic, Poisson, RLM, Ridge/Lasso)"]
    Multi["11. multivariate (PCA, K-Means++)"]
    Resamp["12. resampling (Sampling, Bootstrap, k-fold CV)"]
    Viz["13. viz (27 Pure SVG Chart Families)"]
    Report["14. report (Auto-EDA: CSV, SQLite, REPORT.md)"]

    Core --> Linalg
    Core --> Preproc
    Core --> Desc
    Core --> Dist
    Core --> Metrics
    Linalg --> Optim
    Linalg --> Tests
    Desc --> Tests
    Dist --> Tests
    Linalg --> Reg
    Optim --> Reg
    Desc --> Reg
    Dist --> Reg
    Tests --> Reg
    Metrics --> Reg
    Desc --> TS
    Linalg --> TS
    Optim --> TS
    Dist --> TS
    Tests --> TS
    Metrics --> TS
    Linalg --> Multi
    Desc --> Multi
    Core --> Resamp
    Desc --> Resamp
    Desc --> Viz
    Dist --> Viz
    Reg --> Viz
    TS --> Viz
    Multi --> Viz
    Preproc --> Report
    Desc --> Report
    Dist --> Report
    Tests --> Report
    Metrics --> Report
    TS --> Report
    Viz --> Report
```

### 1.5 Blood `0.0.28` conventions in `bstats`

1. **Typed error handling (`fails { ... }`)**:
   - Fallible functions declare `fails { bstats.core.StatsError }`, `fails { bstats.report.ReportError }`, or `fails { std.sys.IoError }`.
   - Inside another function with the same `fails` clause, propagate errors with the `?` operator.
   - To inspect or recover from an error without triggering the compiler's `lint[silent_catch]` warning, convert the effect to `Result<T, E>` with `try { ... }` and use `match move`:

   ```blood
   let res: Result<f64, bstats.core.StatsError> = try {
       bstats.descriptive.mean(datos)?
   }
   match move res {
       .Ok(m) => { /* use m */ }
       .Err(bstats.core.StatsError.EmptyInput { context }) => { /* handle empty */ }
       .Err(e) => { /* other StatsError */ }
   }
   ```

2. **Shorthand `enum` literals**:
   - In typed contexts, enums use leading-dot syntax: `.Some(12)`, `.None`, `.Pearson`, `.Spearman`, `.Kendall`, `.Additive`, `.Multiplicative`, `.TwoSided`, `.Less`, `.Greater`, `.Level`, `.Trend`, `.Linear`, `.ForwardFillBackwardFill`, `.Drop`, `.Iqr { k: 1.5 }`, `.Mad { threshold: 3.5 }`, `.Aicc`, `.Rmse`, `.FirstRow`.
3. **Ownership, moves, and borrows**:
   - Slice parameters `[f64]`, `[str]`, `[Vec<f64>]`, `[u64]` accept both `Vec<T>` and fixed arrays `[T; N]` by read-only borrow (avoid unnecessary `.clone()` when passing them).
   - The constructors `Matrix.from_vec(..., move data: Vec<f64>)`, `TabularDataset.from_columns(..., move columns, move data)`, and `TabularDataset.from_matrix(..., move columns, m)` **consume** vector ownership via `move`.
   - Mutable parameters are passed explicitly with `mut` at the call site: `mut rng`, `mut db`, `mut m`, `mut xs`.
4. **Linear resources (`bsqlite.Database`)**:
   - A `bsqlite.Database` handle is linear: **it must be closed with `db.close()` on every execution path**. The safe pattern when calling `load_sqlite_from_db` is to wrap the query in `try { ... }` and call `db.close()` before propagating the result:

   ```blood
   let db = bsqlite.Database.open_rw("datos.db")?
   let res: Result<bstats.report.TabularDataset, bstats.report.ReportError> = try {
       bstats.report.load_sqlite_from_db(mut db, "SELECT y, x FROM tabla;", "tabla")?
   }
   db.close()
   let ds = res?
   ```

5. **Stochastic reproducibility (`Rng`)**:
   - There is no global random state. Every stochastic function (`distributions.r*`, `multivariate.kmeans`, `resampling.*`) takes `mut rng: bstats.core.Rng`.
   - Always initialize with `let rng = bstats.core.Rng.from_seed(semilla)` (**SplitMix64** algorithm for seed expansion + **Xoshiro256\*\*** for 64-bit generation). With the same seed and the same sequence of calls, results are bit-for-bit identical across runs.

---

## 2. Cross-Cutting Validation Rules, Data Types, and Formats

### 2.1 Complete error catalog

#### A. `bstats.core.StatsError` (11 variants)

```blood
@derive(Eq, Show)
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

| Variant | Fields | Exact trigger conditions | Representative functions |
|---|---|---|---|
| `EmptyInput` | `context: str` | Empty array (`len == 0`) or matrix with `rows == 0 || cols == 0`. | `check_non_empty`, `Matrix.from_rows`, `mean`, `lu`, `ols`, `pca`, `auto_eda` |
| `InvalidLength` | `expected: u64, got: u64, context: str` | Mismatched lengths between two vectors, ragged rows, or number of labels/bands/data incompatible with the expected dimension. | `Matrix.from_vec`, `Matrix.from_rows`, `dot`, `vec_add`, `rmse`, `cov`, `ols_simple`, `svg_boxplot`, `TabularDataset.from_columns` |
| `DimensionMismatch` | `rows_a, cols_a, rows_b, cols_b: u64` | Incompatible matrix dimensions (`A.cols != B.rows`, non-square matrix where `r == c` is required, `x_new.cols != expected_cols`, `X.rows != y.len()`). | `matmul`, `matvec`, `mat_add`, `trace`, `lu`, `cholesky`, `solve`, `ols`, `ols_predict`, `pca_transform`, `svg_correlation_heatmap` |
| `OutOfRange` | `param: str, message: str` | Parameter outside its valid domain (`p` outside `[0,1]`, `conf_level` or `alpha` outside `(0,1)`, `r_type` outside `1..=9`, `sd <= 0`, `rate <= 0`, `df <= 0`, `min >= max`, `lag == 0`, `h == 0`, asymmetric matrix in `eigen_sym`, overflow in `Matrix.from_vec`, `n > 5000` in `shapiro_wilk`, values `<= 0` in `transform_log`/`boxcox`/`geometric_mean`, non-binary response in `logistic_fit`). | `Rng.next_below`, `Matrix.get_checked`, `distributions.*`, `quantile_type`, `arima_forecast`, `garch_fit`, `eigen_sym`, `auto_eda` |
| `ContainsNan` | `context: str` | A vector or matrix inspected by `check_finite`, `check_matrix_finite`, or `sort_f64` contains at least one `NaN` (IEEE-754). | All functions validating arrays/matrices via `check_finite` / `check_matrix_finite` / `sort_f64` |
| `NonFinite` | `context: str` | An array/matrix contains `+Inf` or `-Inf` (detected by `check_finite`), or a scalar parameter (`x`, `mean`, `sd`, `k`, `threshold`, `tol`, `loglik`, `rss`, etc.) is `NaN` or `±Inf`, or an objective/gradient evaluation fails due to non-finiteness. | `check_finite`, `distributions.*`, `optim.bfgs_fallible`, `optim.nelder_mead_fallible`, `metrics.aicc`/`bic`, `impute_*` (if containing `±Inf`) |
| `SingularMatrix` | `context: str` | Numerically singular matrix (pivot `<= 1e-14 * ||A||_F` or zero norm in `lu`/`solve`/`inv`), rank-deficient design matrix (`min_diag <= 1e-12 * max_diag` in `ols`/`logistic_fit`/`breusch_pagan`), or singular `R` matrix in `adf_test`. | `lu`, `solve`, `solve_mat`, `inv`, `ols`, `logistic_fit`, `breusch_pagan`, `adf_test`, `mle_se` |
| `NotPositiveDefinite` | `context: str` | Non-symmetric matrix (`|A_ij - A_ji| > 1e-12 * ||A||_F`), Cholesky pivot `<= 0` / non-finite, or diagonal variance `<= 0` when inverting the observed information matrix in `mle_se`. | `cholesky`, `solve_cholesky`, `log_det_spd`, `mle_se` |
| `ZeroVariance` | `context: str` | Constant sample or column (variance/MAD/SS = 0 or `tx >= total_pairs`) in methods that divide by spread or require nonzero variability. | `outliers_zscore`, `outliers_mad`, `scale_minmax_range`, `scale_zscore`, `boxcox_auto`, `skewness`, `kurtosis`, `cor_*`, `shapiro_wilk`, `t_test_*`, `acf`, `pacf`, `sarima_fit`, `garch_fit`, `pca(..., scale=true)` |
| `ConvergenceFailed` | `method: str, iterations: u64` | Iterative algorithm exceeds its budget or fails to produce a valid state (`eigenvalues_general` with `its >= 60`, `holt_winters` with invalid multiplicative state, `sarima_fit` if final Kalman evaluation fails, `garch_fit` if final QML evaluation fails, `select_best_forecast` with no candidates). | `eigenvalues_general`, `holt_winters`, `sarima_fit`, `garch_fit`, `auto_eda` |
| `InsufficientData` | `min_required: u64, got: u64, context: str` | Sample size, group count, or row count below the mathematical minimum required (e.g., `n < 2` in `variance`/`sd`, `n < 3` in `shapiro_wilk`/`holt`, `n < 2*period` in `stl`, `n <= p_eff` in `ols`, `all-NaN` in `impute_*`, `0` nonzero differences in `wilcoxon_signed_rank`). | `check_min_len`, `impute_*`, `variance`, `sd`, `skewness_unbiased`, `kurtosis_unbiased`, `shapiro_wilk`, `decompose_classical`, `stl`, `adf_test`, `arima_fit`, `garch_fit`, `ols`, `pca`, `kfold_splits` |

#### B. `bstats.report.ReportError` (3 variants) and `std.sys.IoError`

```blood
@derive(Show)
pub enum ReportError {
    Stats(bstats.core.StatsError)
    Io(std.sys.IoError)
    DataFormat { source: str, message: str }
}
```

| Error / Variant | When triggered | Origin |
|---|---|---|
| `ReportError.Stats(StatsError)` | The `auto_eda` pipeline inside `run_auto_eda_csv` or `run_auto_eda_sqlite` fails statistical validation (e.g., `target_col` out of range, column with no finite values after `Drop`, invalid `alpha`). | `run_auto_eda_csv`, `run_auto_eda_sqlite` |
| `ReportError.Io(std.sys.IoError)` | Filesystem I/O failure (missing CSV file, insufficient permissions, error creating `output_dir/charts` or writing `REPORT.md`/`.svg`). | `load_csv_file`, `run_auto_eda_csv`, `run_auto_eda_sqlite` |
| `ReportError.DataFormat { source, message }` | Ingestion format or schema error: empty CSV, RFC-4180 syntax error, inconsistent column count in a row, invalid UTF-8, invalid SQLite table name (`![A-Za-z0-9_]+` or empty), SQL/`bsqlite` open error, query with 0 columns, dataset with 0 rows or 0 valid numeric columns. | `parse_csv`, `load_csv_file`, `load_sqlite_from_db`, `load_sqlite_query`, `load_sqlite_table`, `run_auto_eda_*` |
| `std.sys.IoError` (direct) | Pure file-writing functions without a `ReportError` wrapper. | `viz.write_svg`, `report.export_report` |

### 2.2 Cross-cutting numerical validation rules

1. **Special IEEE-754 values (`NaN`, `+Inf`, `-Inf`)**:
   - **No** statistical, matrix, optimization, or SVG visualization function accepts `NaN` or `±Inf` as valid data, **except** the explicit routines designed to clean or tolerate missing values:
     - `core.is_nan`, `core.is_finite`, `core.approx_eq` (accepts `NaN`/`±Inf` with IEEE-safe semantics).
     - `core.sort_f64` (rejects `NaN` with `ContainsNan`, allows `±Inf`).
     - `preprocess.drop_nan` (preserves `±Inf`, removes `NaN`), `preprocess.drop_non_finite` (removes `NaN` and `±Inf`), `preprocess.from_options` (`None` -> `NaN`).
     - `preprocess.impute_*` (treats `NaN` as missing to impute, but rejects `±Inf` with `NonFinite` and all-`NaN` inputs with `InsufficientData`).
     - `viz.svg_decomposition` (skips non-finite points in `trend`/`remainder` produced by `decompose_classical` by segmenting polylines).
     - `report.TabularDataset` and `report.auto_eda` (convert non-finite values to `NaN` during auditing and impute/drop them according to `AutoEdaConfig.impute`).
     - `distributions.d*` and `distributions.p*` (accept `±Inf` in the evaluation argument `x`/`q` returning the mathematical limits `0.0` or `1.0`, while rejecting `NaN` with `NonFinite`; in shape/scale/location parameters they reject `NaN` and `±Inf`).
2. **Standard check order**:
   - `EmptyInput` (empty) → `InvalidLength` / `DimensionMismatch` (shape) → `ContainsNan` / `NonFinite` (finiteness) → `InsufficientData` (minimum sample size) → `OutOfRange` (parameters) → `ZeroVariance` / `SingularMatrix` / `NotPositiveDefinite` (algebraic properties).
3. **`ContainsNan` vs. `NonFinite` distinction for scalar parameters**:
   - Vectors/matrices checked with `core.check_finite` / `core.check_matrix_finite` distinguish `NaN` (`ContainsNan`) from `±Inf` (`NonFinite`).
   - In scalar parameters of `distributions` (for example `x`, `q`, `mean`, `sd`, `df`, `rate`), `NaN` or `±Inf` produce `NonFinite`, whereas in probability parameters (`p`, `prob`) `NaN` or values `< 0` / `> 1` produce `OutOfRange`.

### 2.3 Formats accepted by tabular ingestion (`bstats.report`)

#### A. CSV loading options and rules (`parse_csv`, `load_csv_file`)

- **Encoding**: valid UTF-8 (`std.sys.Fs.read_text` in `load_csv_file`; invalid UTF-8 produces `ReportError.DataFormat`).
- **Delimiter**: configurable via `CsvLoadOptions.delimiter: u8` (`,` by default; use `'\t' as u8` or `9u8` for TSV, `';' as u8`, etc.). Standard `"` quotes (RFC-4180, `strict_quotes: false`, `16 MiB` limit per field and `65 536` fields per row).
- **Headers (`CsvHeader`)**:
  - `.FirstRow` (default): the first non-empty row defines the column names (whitespace trimmed via `.trim()`). If a header is empty or invalid UTF-8, `"col_0"`, `"col_1"`, etc. is assigned.
  - `.None`: all non-empty rows are data and columns are named `"col_0"`, `"col_1"`, etc.
- **Empty rows and consistency**: rows with `0` fields are skipped; any data row with a column count differing from the first row fails with `ReportError.DataFormat { source: "csv", message: "inconsistent column count in CSV row" }`.

#### B. Recognized missing-value tokens (CSV and SQLite `TEXT` columns)

After `.trim()`, any of the following tokens is interpreted as a missing value (`std.f64.NAN`):

`""` (empty string), `"na"`, `"NA"`, `"NaN"`, `"nan"`, `"null"`, `"NULL"`, `"none"`, `"None"`, `"N/A"`, `"n/a"`.

Any other text is parsed with `std.num.parse_f64`. If parsing fails (categorical text such as `"Norte"`, `"2026-01-01"`, or `"abc"`), **the column is marked as non-numeric** and will be automatically dropped when loading completes.

#### C. SQLite type mapping (`load_sqlite_from_db`, `load_sqlite_query`, `load_sqlite_table`)

| SQLite type (`bsqlite.Value`) | Handling in `bstats` |
|---|---|
| `.Null` | Stored as `std.f64.NAN` (missing; does not invalidate the column). |
| `.Int(iv)` | Converted via `iv.to_f64()` and marks the column as having a finite value (`has_value = true`). |
| `.Real(rv)` | Kept as `rv`; if finite, marks `has_value = true`. |
| `.Text(bs)` | Decoded as UTF-8 and evaluated using the same missing-token / `parse_f64` rule as CSV. If invalid UTF-8 or neither numeric nor a missing token, marks the column as non-numeric. |
| `.Blob(_)` | Marks the column as non-numeric (dropped). |

- **Column filtering rule (`select_numeric_columns`)**: only columns that are numeric across **all** rows (`is_numeric == true`) **and** contain at least one finite value (`has_value == true`, i.e., all-`NULL`/`NA` columns are dropped) survive in the resulting `TabularDataset`.
- **Schema errors**: if `n_rows == 0`, if the SQL query returns 0 columns (e.g., a columnless `PRAGMA` or DDL/DML statement), or if no column survives numeric filtering, `ReportError.DataFormat` is returned.
- **Table name safety (`load_sqlite_table`)**: the `table_name` parameter may only contain ASCII `[A-Za-z0-9_]+` characters and must be non-empty; any other character (spaces, `;`, quotes, hyphens) fails immediately with `ReportError.DataFormat` before constructing `SELECT * FROM "<table_name>"`.

---

## 3. Complete Module Reference

---

### 3.1 `bstats.core`

- **Source files**: `src/core/types.blood`, `src/core/rng.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: base layer (no internal dependencies).
- **Inventory summary**: 5 public types/constants, 32 public functions.

#### Constants, Enums, and Structs

1. **`pub const EPS: f64 = 2.220446049250313e-16`**
   Machine epsilon for IEEE-754 `f64` ($2^{-52}$).
2. **`pub const MAX_SAMPLE_ALLOC: u64 = 10000000`**
   Maximum allowed sample allocation count enforced by `check_sample_count`.
3. **`pub enum StatsError`** (`@derive(Eq, Show)`)
   11-variant enum described in [Section 2.1.A](#a-bstatscorestatserror-11-variants).
3. **`pub struct Matrix`** (`@derive(Show)`)
   Dense matrix in *row-major* storage (`data[r * cols + c]`).
   - `pub rows: u64`: number of rows.
   - `pub cols: u64`: number of columns.
   - `pub data: Vec<f64>`: linear buffer of length `rows * cols`.
4. **`pub struct Rng`** (`@derive(Copy, Eq, Show)`)
   Deterministic **Xoshiro256\*\*** pseudorandom number generator with 256 bits of internal state (`priv s0..s3: u64`), seeded via **SplitMix64**.

#### Public Functions (`bstats.core` — 32 functions)

##### 1. `Rng.from_seed`
- **Signature**: `pub fn Rng.from_seed(seed: u64) -> Rng`
- **Description**: Builds a deterministic `Rng` state by expanding `seed` through 4 steps of SplitMix64. Guarantees non-zero state (`s0 = 1` if all 4 registers are zero).
- **Parameters**: `seed: u64` — any 64-bit integer.
- **Returns**: `Rng` ready for pure use by passing `mut rng`.
- **Errors**: none.
- **Example**:
  ```blood
  let rng = bstats.core.Rng.from_seed(42)
  ```

##### 2. `Rng.next_u64`
- **Signature**: `pub fn Rng.next_u64(mut r: Rng) -> u64`
- **Description**: Generates the next uniform 64-bit pseudorandom integer using Xoshiro256\*\* and advances state `r`.
- **Parameters**: `mut r: Rng` — mutable borrow of the generator.
- **Returns**: `u64` in `[0, 2^64 - 1]`.
- **Errors**: none.
- **Example**:
  ```blood
  let rng = bstats.core.Rng.from_seed(7)
  let x = rng.next_u64()
  ```

##### 3. `Rng.next_f64`
- **Signature**: `pub fn Rng.next_f64(mut r: Rng) -> f64`
- **Description**: Generates a uniform `f64` in the half-open interval `[0.0, 1.0)` using the top 53 bits of `next_u64()`.
- **Parameters**: `mut r: Rng`.
- **Returns**: `f64` in `[0.0, 1.0)`.
- **Errors**: none.
- **Example**:
  ```blood
  let rng = bstats.core.Rng.from_seed(7)
  let u = rng.next_f64()
  ```

##### 4. `Rng.next_open01`
- **Signature**: `pub fn Rng.next_open01(mut r: Rng) -> f64`
- **Description**: Generates a strictly positive uniform `f64` in `(0.0, 1.0)`, retrying if `next_f64()` yields exactly `0.0` (safe for `ln(u)`).
- **Parameters**: `mut r: Rng`.
- **Returns**: `f64` in `(0.0, 1.0)`.
- **Errors**: none.
- **Example**:
  ```blood
  let rng = bstats.core.Rng.from_seed(7)
  let u = rng.next_open01()
  ```

##### 5. `Rng.next_below`
- **Signature**: `pub fn Rng.next_below(mut r: Rng, bound: u64) -> u64 fails { StatsError }`
- **Description**: Generates a uniform integer without modulo bias (via Lemire/threshold rejection sampling) in `0..bound`.
- **Parameters**: `mut r: Rng`; `bound: u64` — must satisfy `bound >= 1`.
- **Returns**: `u64` in `[0, bound - 1]`.
- **Errors**: `OutOfRange { param: "bound" }` if `bound == 0`.
- **Example**:
  ```blood
  let rng = bstats.core.Rng.from_seed(7)
  let idx = rng.next_below(10)?
  ```

##### 6. `Rng.next_normal`
- **Signature**: `pub fn Rng.next_normal(mut r: Rng) -> f64`
- **Description**: Generates a standard normal variate $\mathcal{N}(0, 1)$ using the Box-Muller transform over `next_open01()` and `next_f64()`.
- **Parameters**: `mut r: Rng`.
- **Returns**: finite `f64` sampled from $\mathcal{N}(0, 1)$.
- **Errors**: none.
- **Example**:
  ```blood
  let rng = bstats.core.Rng.from_seed(7)
  let z = rng.next_normal()
  ```

##### 7. `Rng.shuffle`
- **Signature**: `pub fn Rng.shuffle<T: ?Discard>(mut r: Rng, mut xs: [T])`
- **Description**: Randomly permutes the elements of a generic slice *in-place* using Fisher-Yates. No-op if `xs.len() <= 1`.
- **Parameters**: `mut r: Rng`; `mut xs: [T]` — mutable slice of any type `T: ?Discard`.
- **Returns**: `()` (mutates `xs`).
- **Errors**: none.
- **Example**:
  ```blood
  let rng = bstats.core.Rng.from_seed(42)
  let arr: Vec<u64> = [1, 2, 3, 4]
  rng.shuffle(mut arr.view_of_mut())
  ```

##### 8. `Matrix.zeros`
- **Signature**: `pub fn Matrix.zeros(rows: u64, cols: u64) -> Matrix`
- **Description**: Creates a `rows x cols` matrix filled with `0.0`.
- **Parameters**: `rows: u64`, `cols: u64`.
- **Returns**: `Matrix`.
- **Errors**: none.
- **Example**:
  ```blood
  let m = bstats.core.Matrix.zeros(3, 4)
  ```

##### 9. `Matrix.filled`
- **Signature**: `pub fn Matrix.filled(rows: u64, cols: u64, val: f64) -> Matrix`
- **Description**: Creates a `rows x cols` matrix with every entry set to `val`.
- **Parameters**: `rows: u64`, `cols: u64`, `val: f64`.
- **Returns**: `Matrix`.
- **Errors**: none.
- **Example**:
  ```blood
  let m = bstats.core.Matrix.filled(2, 2, 1.5)
  ```

##### 10. `Matrix.identity`
- **Signature**: `pub fn Matrix.identity(n: u64) -> Matrix`
- **Description**: Constructs the `n x n` identity matrix $I_n$.
- **Parameters**: `n: u64`.
- **Returns**: square `n x n` `Matrix`.
- **Errors**: none.
- **Example**:
  ```blood
  let eye = bstats.core.Matrix.identity(3)
  ```

##### 11. `Matrix.from_vec`
- **Signature**: `pub fn Matrix.from_vec(rows: u64, cols: u64, move data: Vec<f64>) -> Matrix fails { StatsError }`
- **Description**: Constructs a *row-major* matrix transferring ownership of `data` without copying.
- **Parameters**: `rows: u64`; `cols: u64`; `move data: Vec<f64>` — must satisfy `data.len() == rows * cols` (without `u64` overflow).
- **Returns**: `Matrix`.
- **Errors**: `OutOfRange { param: "dimensions" }` if `rows * cols` overflows `u64`; `InvalidLength` if `data.len() != rows * cols`.
- **Example**:
  ```blood
  let d: Vec<f64> = [1.0, 2.0, 3.0, 4.0]
  let m = bstats.core.Matrix.from_vec(2, 2, move d)?
  ```

##### 12. `Matrix.from_rows`
- **Signature**: `pub fn Matrix.from_rows(rows_data: [Vec<f64>]) -> Matrix fails { StatsError }`
- **Description**: Constructs a matrix by copying rows from a slice of vectors. All rows must have the same length as `rows_data[0]`.
- **Parameters**: `rows_data: [Vec<f64>]` — at least 1 row; all of equal length.
- **Returns**: `Matrix`.
- **Errors**: `EmptyInput` if `rows_data.len() == 0`; `OutOfRange { param: "dimensions" }` if `nrows * ncols` overflows `u64`; `InvalidLength` if any row differs in length from row 0.
- **Example**:
  ```blood
  let rows: Vec<Vec<f64>> = [[1.0, 2.0], [3.0, 4.0]]
  let m = bstats.core.Matrix.from_rows(rows)?
  ```

##### 13. `Matrix.from_diag`
- **Signature**: `pub fn Matrix.from_diag(diag: [f64]) -> Matrix`
- **Description**: Constructs a square `n x n` diagonal matrix (`n = diag.len()`) with `diag` on the main diagonal.
- **Parameters**: `diag: [f64]`.
- **Returns**: `Matrix`.
- **Errors**: none.
- **Example**:
  ```blood
  let d = bstats.core.Matrix.from_diag([2.0, 5.0, 1.0])
  ```

##### 14. `Matrix.get`
- **Signature**: `pub fn Matrix.get(m: Matrix, r: u64, c: u64) -> f64`
- **Description**: Fast access to `m[r, c]`. Uses `assert r < m.rows && c < m.cols` (aborts at runtime if out of bounds; use `get_checked` for fallible handling).
- **Parameters**: `m: Matrix`; `r: u64` (`< m.rows`); `c: u64` (`< m.cols`).
- **Returns**: `f64`.
- **Errors**: none (assertion on invalid index).
- **Example**:
  ```blood
  let v = m.get(0, 1)
  ```

##### 15. `Matrix.get_checked`
- **Signature**: `pub fn Matrix.get_checked(m: Matrix, r: u64, c: u64) -> f64 fails { StatsError }`
- **Description**: Bounds-checked safe access to `m[r, c]`.
- **Parameters**: `m: Matrix`; `r: u64` (`< m.rows`); `c: u64` (`< m.cols`).
- **Returns**: `f64`.
- **Errors**: `OutOfRange { param: "r" }` if `r >= m.rows`; `OutOfRange { param: "c" }` if `c >= m.cols`.
- **Example**:
  ```blood
  let v = m.get_checked(1, 1)?
  ```

##### 16. `Matrix.set`
- **Signature**: `pub fn Matrix.set(mut m: Matrix, r: u64, c: u64, val: f64)`
- **Description**: Assigns `val` to entry `(r, c)` through a mutable borrow of `m`. Asserts `r < m.rows && c < m.cols`.
- **Parameters**: `mut m: Matrix`, `r: u64`, `c: u64`, `val: f64`.
- **Returns**: `()`.
- **Errors**: none (assertion on invalid index).
- **Example**:
  ```blood
  let m = bstats.core.Matrix.zeros(2, 2)
  m.set(0, 1, 3.5)
  ```

##### 17. `Matrix.row`
- **Signature**: `pub fn Matrix.row(m: Matrix, r: u64) -> Vec<f64> fails { StatsError }`
- **Description**: Extracts a copy of row `r` as a `Vec<f64>`.
- **Parameters**: `m: Matrix`; `r: u64` (`< m.rows`).
- **Returns**: `Vec<f64>` of length `m.cols`.
- **Errors**: `OutOfRange { param: "r" }` if `r >= m.rows`.
- **Example**:
  ```blood
  let fila0 = m.row(0)?
  ```

##### 18. `Matrix.col`
- **Signature**: `pub fn Matrix.col(m: Matrix, c: u64) -> Vec<f64> fails { StatsError }`
- **Description**: Extracts a copy of column `c` as a `Vec<f64>`.
- **Parameters**: `m: Matrix`; `c: u64` (`< m.cols`).
- **Returns**: `Vec<f64>` of length `m.rows`.
- **Errors**: `OutOfRange { param: "c" }` if `c >= m.cols`.
- **Example**:
  ```blood
  let col0 = m.col(0)?
  ```

##### 19. `Matrix.diag`
- **Signature**: `pub fn Matrix.diag(m: Matrix) -> Vec<f64>`
- **Description**: Extracts the main diagonal of length `min(m.rows, m.cols)`.
- **Parameters**: `m: Matrix`.
- **Returns**: `Vec<f64>`.
- **Errors**: none.
- **Example**:
  ```blood
  let d = m.diag()
  ```

##### 20. `Matrix.is_square`
- **Signature**: `pub fn Matrix.is_square(m: Matrix) -> bool`
- **Description**: Returns `true` if and only if `m.rows == m.cols`.
- **Parameters**: `m: Matrix`.
- **Returns**: `bool`.
- **Errors**: none.
- **Example**:
  ```blood
  let sq = m.is_square()
  ```

##### 21. `is_nan`
- **Signature**: `pub fn is_nan(x: f64) -> bool`
- **Description**: Reports whether `x` is IEEE-754 `NaN`.
- **Parameters**: `x: f64`.
- **Returns**: `bool`.
- **Errors**: none.
- **Example**:
  ```blood
  let flag = bstats.core.is_nan(std.f64.NAN)
  ```

##### 22. `is_finite`
- **Signature**: `pub fn is_finite(x: f64) -> bool`
- **Description**: Returns `true` if `x` is neither `NaN` nor `±Inf`.
- **Parameters**: `x: f64`.
- **Returns**: `bool`.
- **Errors**: none.
- **Example**:
  ```blood
  let ok = bstats.core.is_finite(3.14)
  ```

##### 23. `approx_eq`
- **Signature**: `pub fn approx_eq(a: f64, b: f64, abs_tol: f64, rel_tol: f64) -> bool`
- **Description**: Compares `a` and `b` with combined absolute and relative tolerance: returns `false` if either is `NaN`, `true` if `a == b` (including equal infinities), `false` if only one is non-finite or infinities differ, and otherwise `|a - b| <= abs_tol || |a - b| <= rel_tol * max(|a|, |b|)`.
- **Parameters**: `a: f64`, `b: f64`, `abs_tol: f64`, `rel_tol: f64`.
- **Returns**: `bool`.
- **Errors**: none.
- **Example**:
  ```blood
  let eq = bstats.core.approx_eq(1.0, 1.0 + 1e-12, 1e-10, 1e-10)
  ```

##### 24. `check_non_empty`
- **Signature**: `pub fn check_non_empty(xs: [f64], context: str) fails { StatsError }`
- **Description**: Validates that `xs.len() > 0`.
- **Parameters**: `xs: [f64]`, `context: str`.
- **Returns**: `()`.
- **Errors**: `EmptyInput { context }` if `xs.len() == 0`.
- **Example**:
  ```blood
  bstats.core.check_non_empty(xs, "mi_funcion")?
  ```

##### 25. `check_finite`
- **Signature**: `pub fn check_finite(xs: [f64], context: str) fails { StatsError }`
- **Description**: Scans `xs` checking that no `NaN` or `±Inf` values are present.
- **Parameters**: `xs: [f64]`, `context: str`.
- **Returns**: `()`.
- **Errors**: `ContainsNan { context }` on the first `NaN`; `NonFinite { context }` on the first `±Inf`.
- **Example**:
  ```blood
  bstats.core.check_finite(xs, "mi_funcion")?
  ```

##### 26. `check_min_len`
- **Signature**: `pub fn check_min_len(xs: [f64], min_len: u64, context: str) fails { StatsError }`
- **Description**: Validates that `xs.len() >= min_len`.
- **Parameters**: `xs: [f64]`, `min_len: u64`, `context: str`.
- **Returns**: `()`.
- **Errors**: `InsufficientData { min_required: min_len, got: xs.len(), context }` if `xs.len() < min_len`.
- **Example**:
  ```blood
  bstats.core.check_min_len(xs, 3, "mi_funcion")?
  ```

##### 27. `check_matrix_finite`
- **Signature**: `pub fn check_matrix_finite(m: Matrix, context: str) fails { StatsError }`
- **Description**: Verifies that all elements of `m.data` are finite.
- **Parameters**: `m: Matrix`, `context: str`.
- **Returns**: `()`.
- **Errors**: `ContainsNan` or `NonFinite`.
- **Example**:
  ```blood
  bstats.core.check_matrix_finite(m, "mi_funcion")?
  ```

##### 28. `sort_f64`
- **Signature**: `pub fn sort_f64(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Returns an ascending sorted copy of `xs` after rejecting any `NaN`. Allows empty arrays and `±Inf` values.
- **Parameters**: `xs: [f64]`.
- **Returns**: ascending sorted `Vec<f64>`.
- **Errors**: `ContainsNan { context: "sort_f64" }` if any element is `NaN`.
- **Example**:
  ```blood
  let s = bstats.core.sort_f64([3.0, 1.0, 2.0])?
  ```

##### 29. `Matrix.validate`
- **Signature**: `pub fn Matrix.validate(m: Matrix) fails { StatsError }`
- **Description**: Verifies that `m.rows * m.cols` does not overflow `u64` and matches `m.data.len()`.
- **Errors**: `OutOfRange`, `InvalidLength`.

##### 30. `check_sample_count`
- **Signature**: `pub fn check_sample_count(n: u64, param: str) fails { StatsError }`
- **Description**: Rejects sample counts exceeding `MAX_SAMPLE_ALLOC` (`10_000_000`).
- **Errors**: `OutOfRange`.

##### 31. `checked_mul_u64`
- **Signature**: `pub fn checked_mul_u64(a: u64, b: u64, context: str) -> u64 fails { StatsError }`
- **Description**: Overflow-checked `u64` multiplication returning `StatsError.OutOfRange` on overflow.

##### 32. `mul_u64_or_abort`
- **Signature**: `pub fn mul_u64_or_abort(a: u64, b: u64) -> u64`
- **Description**: Overflow-checked `u64` multiplication that aborts on overflow (used for internal invariants).

---

### 3.2 `bstats.linalg`

- **Source files**: `src/linalg/{vec_ops,mat_ops,decomp,eigen,svd}.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`.
- **Tolerances validated vs. `numpy.linalg` / `scipy.linalg`**: `1e-10` in `lu`, `cholesky`, `qr`, `solve`, `det`, `inv`, `log_det_spd`; `1e-9` in `svd`, `pinv`, `eigen_sym`, `eigenvalues_general`, `lstsq`.
- **Inventory summary**: 6 public structs, 31 public functions.

#### Public Structs

1. **`pub struct LuResult`**: `{ pub l: Matrix, pub u: Matrix, pub perm: Vec<u64>, pub sign: i64 }`
   Factorization $PA = LU$ where `perm` is the row permutation (`P`), `l` is unit lower triangular, `u` is upper triangular, and `sign` $\in \{-1, +1\}$.
2. **`pub struct CholeskyResult`**: `{ pub l: Matrix }`
   Lower triangular factor `L` such that $A = L L^T$.
3. **`pub struct QrResult`**: `{ pub q: Matrix, pub r: Matrix }`
   Reduced QR (`Q` is `m x k` with orthonormal columns, `R` is `k x n` upper triangular, $k = \min(m, n)$).
4. **`pub struct EigenSymResult`**: `{ pub values: Vec<f64>, pub vectors: Matrix }`
   Eigenvalues sorted descending and an `n x n` matrix whose columns are the corresponding orthonormal eigenvectors.
5. **`pub struct ComplexPair`**: `@derive(Copy, Eq, Show) { pub re: f64, pub im: f64 }`
   Complex eigenvalue $\text{re} + i\,\text{im}$.
6. **`pub struct SvdResult`**: `{ pub u: Matrix, pub s: Vec<f64>, pub vt: Matrix }`
   Thin SVD $A = U \operatorname{diag}(s) V^T$: `u` is `m x k`, `s` has length `k = min(m, n)` (sorted descending $\ge 0$), and `vt` is `k x n`.

#### Public Functions (`bstats.linalg` — 31 functions)

##### 1. `dot`
- **Signature**: `pub fn dot(a: [f64], b: [f64]) -> f64 fails { StatsError }`
- **Description**: Dot product $\sum_i a_i b_i$. Accepts empty vectors of equal length (returns `0.0`).
- **Parameters**: `a: [f64]`, `b: [f64]` — equal length and all values finite.
- **Returns**: `f64`.
- **Errors**: `InvalidLength` if `a.len() != b.len()`; `ContainsNan` / `NonFinite`.
- **Example**:
  ```blood
  let d = bstats.linalg.dot([1.0, 2.0], [3.0, 4.0])?
  ```

##### 2. `norm2`
- **Signature**: `pub fn norm2(a: [f64]) -> f64 fails { StatsError }`
- **Description**: Euclidean norm $\|a\|_2$ scaled by $\max |a_i|$ to avoid *overflow/underflow*. For `[]` returns `0.0`.
- **Parameters**: `a: [f64]` — finite elements.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `ContainsNan` / `NonFinite`.
- **Example**:
  ```blood
  let n = bstats.linalg.norm2([3.0, 4.0])?
  ```

##### 3. `norm1`
- **Signature**: `pub fn norm1(a: [f64]) -> f64 fails { StatsError }`
- **Description**: $L_1$ norm ($\sum_i |a_i|$). For `[]` returns `0.0`.
- **Parameters**: `a: [f64]` — finite elements.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `ContainsNan` / `NonFinite`.
- **Example**:
  ```blood
  let n = bstats.linalg.norm1([-3.0, 4.0])?
  ```

##### 4. `vec_add`
- **Signature**: `pub fn vec_add(a: [f64], b: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Element-wise addition $a + b$.
- **Parameters**: `a: [f64]`, `b: [f64]` — equal length, finite elements.
- **Returns**: `Vec<f64>`.
- **Errors**: `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let s = bstats.linalg.vec_add([1.0, 2.0], [3.0, 4.0])?
  ```

##### 5. `vec_sub`
- **Signature**: `pub fn vec_sub(a: [f64], b: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Element-wise subtraction $a - b$.
- **Parameters**: `a: [f64]`, `b: [f64]` — equal length, finite elements.
- **Returns**: `Vec<f64>`.
- **Errors**: `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let r = bstats.linalg.vec_sub([5.0, 2.0], [1.0, 4.0])?
  ```

##### 6. `vec_scale`
- **Signature**: `pub fn vec_scale(a: [f64], s: f64) -> Vec<f64>`
- **Description**: Multiplies each element of `a` by scalar `s`.
- **Parameters**: `a: [f64]`, `s: f64`.
- **Returns**: `Vec<f64>`.
- **Errors**: none.
- **Example**:
  ```blood
  let v = bstats.linalg.vec_scale([1.0, 2.0], 2.5)
  ```

##### 7. `outer`
- **Signature**: `pub fn outer(a: [f64], b: [f64]) -> Matrix`
- **Description**: Outer product $a b^T$ of dimension `a.len() x b.len()`.
- **Parameters**: `a: [f64]`, `b: [f64]`.
- **Returns**: `Matrix`.
- **Errors**: none.
- **Example**:
  ```blood
  let m = bstats.linalg.outer([1.0, 2.0], [3.0, 4.0])
  ```

##### 8. `transpose`
- **Signature**: `pub fn transpose(a: Matrix) -> Matrix`
- **Description**: Returns $A^T$ of dimensions `a.cols x a.rows`.
- **Parameters**: `a: Matrix`.
- **Returns**: `Matrix`.
- **Errors**: none.
- **Example**:
  ```blood
  let at = bstats.linalg.transpose(a)
  ```

##### 9. `matmul`
- **Signature**: `pub fn matmul(a: Matrix, b: Matrix) -> Matrix fails { StatsError }`
- **Description**: Matrix product $A B$ of size `a.rows x b.cols`.
- **Parameters**: `a: Matrix`, `b: Matrix` — `a.cols == b.rows` and finite entries.
- **Returns**: `Matrix`.
- **Errors**: `DimensionMismatch` if `a.cols != b.rows`; `ContainsNan` / `NonFinite`.
- **Example**:
  ```blood
  let c = bstats.linalg.matmul(a, b)?
  ```

##### 10. `matvec`
- **Signature**: `pub fn matvec(a: Matrix, x: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Matrix-vector product $A x$ of length `a.rows`.
- **Parameters**: `a: Matrix`, `x: [f64]` — `a.cols == x.len()` and finite values.
- **Returns**: `Vec<f64>`.
- **Errors**: `DimensionMismatch` if `a.cols != x.len()`; `ContainsNan` / `NonFinite`.
- **Example**:
  ```blood
  let y = bstats.linalg.matvec(a, [1.0, 2.0])?
  ```

##### 11. `mat_add`
- **Signature**: `pub fn mat_add(a: Matrix, b: Matrix) -> Matrix fails { StatsError }`
- **Description**: Element-wise matrix addition $A + B$.
- **Parameters**: `a: Matrix`, `b: Matrix` — same dimensions and finite entries.
- **Returns**: `Matrix`.
- **Errors**: `DimensionMismatch` if `a.rows != b.rows || a.cols != b.cols`; `ContainsNan` / `NonFinite`.
- **Example**:
  ```blood
  let c = bstats.linalg.mat_add(a, b)?
  ```

##### 12. `mat_sub`
- **Signature**: `pub fn mat_sub(a: Matrix, b: Matrix) -> Matrix fails { StatsError }`
- **Description**: Element-wise matrix subtraction $A - B$.
- **Parameters**: `a: Matrix`, `b: Matrix` — same dimensions and finite entries.
- **Returns**: `Matrix`.
- **Errors**: `DimensionMismatch`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let c = bstats.linalg.mat_sub(a, b)?
  ```

##### 13. `mat_scale`
- **Signature**: `pub fn mat_scale(a: Matrix, s: f64) -> Matrix`
- **Description**: Multiplies all entries of `a` by scalar `s`.
- **Parameters**: `a: Matrix`, `s: f64`.
- **Returns**: `Matrix`.
- **Errors**: none.
- **Example**:
  ```blood
  let b = bstats.linalg.mat_scale(a, 0.5)
  ```

##### 14. `trace`
- **Signature**: `pub fn trace(a: Matrix) -> f64 fails { StatsError }`
- **Description**: Sum of the main diagonal of a square matrix. For a `0 x 0` matrix returns `0.0`.
- **Parameters**: `a: Matrix` — square and finite.
- **Returns**: `f64`.
- **Errors**: `DimensionMismatch` if `a.rows != a.cols`; `ContainsNan` / `NonFinite`.
- **Example**:
  ```blood
  let tr = bstats.linalg.trace(bstats.core.Matrix.identity(4))?
  ```

##### 15. `frobenius_norm`
- **Signature**: `pub fn frobenius_norm(a: Matrix) -> f64`
- **Description**: Frobenius norm $\|A\|_F = \sqrt{\sum_{i,j} A_{ij}^2}$ scaled against *overflow/underflow*.
- **Parameters**: `a: Matrix`.
- **Returns**: `f64`.
- **Errors**: none.
- **Example**:
  ```blood
  let fnrm = bstats.linalg.frobenius_norm(a)
  ```

##### 16. `xtx`
- **Signature**: `pub fn xtx(x: Matrix) -> Matrix`
- **Description**: Directly computes the symmetric cross-product matrix $X^T X$ of size `x.cols x x.cols`, exploiting symmetry.
- **Parameters**: `x: Matrix`.
- **Returns**: square `x.cols x x.cols` `Matrix`.
- **Errors**: none.
- **Example**:
  ```blood
  let gram = bstats.linalg.xtx(x)
  ```

##### 17. `lu`
- **Signature**: `pub fn lu(a: Matrix) -> LuResult fails { StatsError }`
- **Description**: $PA = LU$ factorization with partial column pivoting.
- **Parameters**: `a: Matrix` — non-empty, square, finite, and non-singular (pivots $> 10^{-14} \|A\|_F$).
- **Returns**: `LuResult`.
- **Errors**: `EmptyInput`, `DimensionMismatch` (non-square), `ContainsNan`, `NonFinite`, `SingularMatrix`.
- **Tolerance**: `1e-10` against `scipy.linalg.lu`.
- **Example**:
  ```blood
  let res = bstats.linalg.lu(a)?
  ```

##### 18. `cholesky`
- **Signature**: `pub fn cholesky(a: Matrix) -> CholeskyResult fails { StatsError }`
- **Description**: $A = L L^T$ factorization for symmetric positive definite (SPD) matrices. Averages $(A_{ij} + A_{ji})/2$ after checking symmetry within $10^{-12} \|A\|_F$.
- **Parameters**: `a: Matrix` — non-empty, square, finite, symmetric, and strictly positive definite.
- **Returns**: `CholeskyResult { l }`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `NotPositiveDefinite` (asymmetric or diagonal $\le 0$).
- **Tolerance**: `1e-10` against `numpy.linalg.cholesky`.
- **Example**:
  ```blood
  let chol = bstats.linalg.cholesky(spd_a)?
  ```

##### 19. `qr`
- **Signature**: `pub fn qr(a: Matrix) -> QrResult fails { StatsError }`
- **Description**: Reduced QR factorization using scaled Householder reflections. Supports rectangular `m x n` matrices of any rank (including rank-deficient).
- **Parameters**: `a: Matrix` — non-empty (`rows > 0 && cols > 0`) and finite.
- **Returns**: `QrResult { q, r }`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Tolerance**: `1e-10` against `numpy.linalg.qr`.
- **Example**:
  ```blood
  let qrr = bstats.linalg.qr(a)?
  ```

##### 20. `solve`
- **Signature**: `pub fn solve(a: Matrix, b: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Solves the linear system $Ax = b$ via `lu` decomposition.
- **Parameters**: `a: Matrix` (square, non-empty, finite, non-singular); `b: [f64]` (`b.len() == a.rows`, finite).
- **Returns**: `Vec<f64>` solution $x$.
- **Errors**: `EmptyInput`, `DimensionMismatch` (non-square or `a.rows != b.len()`), `ContainsNan`, `NonFinite`, `SingularMatrix`.
- **Tolerance**: `1e-10` against `numpy.linalg.solve`.
- **Example**:
  ```blood
  let x = bstats.linalg.solve(a, [1.0, 2.0])?
  ```

##### 21. `solve_mat`
- **Signature**: `pub fn solve_mat(a: Matrix, b: Matrix) -> Matrix fails { StatsError }`
- **Description**: Solves $AX = B$ for multiple right-hand sides reusing a single `lu(a)` factorization.
- **Parameters**: `a: Matrix` (square, non-empty, finite, non-singular); `b: Matrix` (`b.rows == a.rows`, `b.cols > 0`, finite).
- **Returns**: `Matrix` of size `a.rows x b.cols`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `SingularMatrix`.
- **Example**:
  ```blood
  let x_mat = bstats.linalg.solve_mat(a, b_mat)?
  ```

##### 22. `solve_cholesky`
- **Signature**: `pub fn solve_cholesky(a: Matrix, b: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Solves $Ax = b$ by forward/backward substitution over `cholesky(a)`.
- **Parameters**: `a: Matrix` (SPD, non-empty, finite); `b: [f64]` (`b.len() == a.rows`, finite).
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `NotPositiveDefinite`.
- **Example**:
  ```blood
  let x = bstats.linalg.solve_cholesky(spd_a, b)?
  ```

##### 23. `lstsq`
- **Signature**: `pub fn lstsq(a: Matrix, b: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Solves $\min_x \|Ax - b\|_2$. Uses `qr` when `m >= n` and `R` is well-conditioned (`min_diag > 1e-12 * max_diag`); for underdetermined or rank-deficient systems it automatically falls back to the pseudoinverse `pinv(a, 1e-12)`.
- **Parameters**: `a: Matrix` (non-empty, finite); `b: [f64]` (`b.len() == a.rows`, finite).
- **Returns**: `Vec<f64>` of length `a.cols`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`.
- **Tolerance**: `1e-9` against `numpy.linalg.lstsq`.
- **Example**:
  ```blood
  let beta = bstats.linalg.lstsq(x_mat, y)?
  ```

##### 24. `inv`
- **Signature**: `pub fn inv(a: Matrix) -> Matrix fails { StatsError }`
- **Description**: Computes $A^{-1}$ by solving $AX = I_n$ via `solve_mat`.
- **Parameters**: `a: Matrix` — non-empty, square, finite, invertible.
- **Returns**: `n x n` `Matrix`.
- **Errors**: `EmptyInput`, `DimensionMismatch` (non-square), `ContainsNan`, `NonFinite`, `SingularMatrix`.
- **Tolerance**: `1e-10` against `numpy.linalg.inv`.
- **Example**:
  ```blood
  let a_inv = bstats.linalg.inv(a)?
  ```

##### 25. `det`
- **Signature**: `pub fn det(a: Matrix) -> f64 fails { StatsError }`
- **Description**: Computes $\det(A) = \text{sign} \prod_i U_{ii}$ via `lu`. If `lu` fails with `SingularMatrix`, catches the error and returns `0.0`.
- **Parameters**: `a: Matrix` — non-empty, square, and finite.
- **Returns**: `f64` (`0.0` if singular).
- **Errors**: `EmptyInput`, `DimensionMismatch` (non-square), `ContainsNan`, `NonFinite`.
- **Tolerance**: `1e-10` against `numpy.linalg.det`.
- **Example**:
  ```blood
  let d = bstats.linalg.det(a)?
  ```

##### 26. `log_det_spd`
- **Signature**: `pub fn log_det_spd(a: Matrix) -> f64 fails { StatsError }`
- **Description**: Computes numerically stable $\ln\det(A) = 2 \sum_i \ln L_{ii}$ via `cholesky(a)`.
- **Parameters**: `a: Matrix` — SPD, square, non-empty, finite.
- **Returns**: `f64`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `NotPositiveDefinite`.
- **Tolerance**: `1e-10` against NumPy `slogdet`.
- **Example**:
  ```blood
  let ld = bstats.linalg.log_det_spd(spd_a)?
  ```

##### 27. `eigen_sym`
- **Signature**: `pub fn eigen_sym(a: Matrix) -> EigenSymResult fails { StatsError }`
- **Description**: Spectral decomposition of a symmetric matrix via Jacobi rotations (`max_sweeps = 100`, symmetry tolerance `1e-12 * ||A||_F`). Sorts eigenvalues from largest to smallest.
- **Parameters**: `a: Matrix` — non-empty, square, finite, and symmetric.
- **Returns**: `EigenSymResult`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "a" }` if not symmetric.
- **Tolerance**: `1e-9` against `numpy.linalg.eigh`.
- **Example**:
  ```blood
  let eig = bstats.linalg.eigen_sym(cov_mat)?
  ```

##### 28. `eigenvalues_general`
- **Signature**: `pub fn eigenvalues_general(a: Matrix) -> Vec<ComplexPair> fails { StatsError }`
- **Description**: Computes the `n` eigenvalues (real or complex conjugate) of a general square matrix via Householder reduction to upper Hessenberg form and Francis double-shift QR iteration (`max 60` iterations per deflation).
- **Parameters**: `a: Matrix` — non-empty, square, finite.
- **Returns**: `Vec<ComplexPair>` of length `a.rows`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `ConvergenceFailed { method: "eigenvalues_general" }`.
- **Tolerance**: `1e-9` against `numpy.linalg.eigvals`.
- **Example**:
  ```blood
  let ev = bstats.linalg.eigenvalues_general(a)?
  ```

##### 29. `svd`
- **Signature**: `pub fn svd(a: Matrix) -> SvdResult fails { StatsError }`
- **Description**: Thin singular value decomposition via one-sided Jacobi (`max_sweeps = 60`, orthonormalization of zero columns of `U`). Singular values sorted descending.
- **Parameters**: `a: Matrix` — non-empty and finite.
- **Returns**: `SvdResult` with `u: (m x k)`, `s: Vec<f64>(k)`, `vt: (k x n)` where `k = min(m, n)`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Tolerance**: `1e-9` against `numpy.linalg.svd`.
- **Example**:
  ```blood
  let s = bstats.linalg.svd(a)?
  ```

##### 30. `pinv`
- **Signature**: `pub fn pinv(a: Matrix, rcond: f64) -> Matrix fails { StatsError }`
- **Description**: Moore-Penrose pseudoinverse $A^+ = V \Sigma^+ U^T$, zeroing singular values $\sigma_j \le \text{rcond} \cdot \sigma_0$.
- **Parameters**: `a: Matrix` (non-empty, finite); `rcond: f64` (`>= 0.0` and finite).
- **Returns**: `Matrix` of dimensions `a.cols x a.rows`.
- **Errors**: `OutOfRange { param: "rcond" }`, `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Tolerance**: `1e-9` against `numpy.linalg.pinv`.
- **Example**:
  ```blood
  let ap = bstats.linalg.pinv(a, 1e-12)?
  ```

##### 31. `solve_cholesky_factor`
- **Signature**: `pub fn solve_cholesky_factor(chol: CholeskyResult, b: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Solves $Ax = b$ from a precomputed `CholeskyResult` ($A = L L^T$) via forward and backward substitution without refactoring $A$.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`.


---

### 3.3 `bstats.optim`

- **Source files**: `src/optim/{nelder_mead,bfgs,mle}.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`, `bstats.linalg`.
- **Tolerances validated vs. R `stats::optim`**: `1e-6` (`bfgs`, `mle_maximize`, `mle_se`); `1e-5` (`nelder_mead`).
- **Inventory summary**: 3 public types, 10 public functions.

#### Public Types and Structs

1. **`pub enum ToleranceProfile`** (`@derive(Copy, Eq, Show)`): `Strict`, `Fast`.
2. **`pub struct OptimOptions`** (`@derive(Copy, Show)`)
   - `pub max_iter: u64 = 1000`: maximum iterations.
   - `pub tol: f64 = 1e-8`: convergence tolerance on function value / step or simplex size (`> 0` and finite).
   - `pub grad_tol: f64 = 1e-7`: tolerance on the infinity norm of the gradient in BFGS (`> 0` and finite).
   - `pub step_size: f64 = 1e-6`: base relative step size for finite differences in BFGS (`> 0` and finite).
2. **`pub struct OptimResult`** (`@derive(Show)`)
   - `pub params: Vec<f64>`: optimal point found.
   - `pub value: f64`: objective function value (or maximum log-likelihood in `mle_maximize`) at `params`.
   - `pub iterations: u64`: iterations executed.
   - `pub converged: bool`: `true` if a stopping criterion was met before exhausting `max_iter`.

#### Public Functions (`bstats.optim` — 10 functions)

##### 1. `grad_fd`
- **Signature**: `pub fn grad_fd(x: [f64], eps: f64, f: [f64] -> f64) -> Vec<f64>`
- **Description**: Computes the gradient via centered finite differences with adaptive step $h_i = \varepsilon \max(1, |x_i|)$.
- **Parameters**: `x: [f64]` (evaluation point), `eps: f64` (base step size, typically `1e-6`), `f: [f64] -> f64`.
- **Returns**: `Vec<f64>` of length `x.len()`.
- **Errors**: none.
- **Example**:
  ```blood
  let g = bstats.optim.grad_fd([1.0, 2.0], 1e-6, { p => p[0] * p[0] + p[1] * p[1] })
  ```

##### 2. `hessian_fd`
- **Signature**: `pub fn hessian_fd(x: [f64], eps: f64, f: [f64] -> f64) -> Matrix`
- **Description**: Approximates the symmetric `n x n` Hessian matrix via second-order centered finite differences.
- **Parameters**: `x: [f64]`, `eps: f64` (typically `1e-5` or `1e-4`), `f: [f64] -> f64`.
- **Returns**: square `x.len() x x.len()` `Matrix`.
- **Errors**: none.
- **Example**:
  ```blood
  let h = bstats.optim.hessian_fd([1.0, 2.0], 1e-5, { p => p[0] * p[0] + p[1] * p[1] })
  ```

##### 3. `nelder_mead`
- **Signature**: `pub fn nelder_mead(x0: [f64], opts: OptimOptions, f: [f64] -> f64) -> OptimResult fails { StatsError }`
- **Description**: Derivative-free minimization using the Nelder-Mead simplex method ($\alpha=1, \gamma=2, \rho=0.5, \sigma=0.5$). If `opts.max_iter` is reached without converging, returns `OptimResult` with `converged: false` (does not fail).
- **Parameters**: `x0: [f64]` (non-empty, finite); `opts: OptimOptions` (`opts.tol > 0` and finite); `f: [f64] -> f64`.
- **Returns**: `OptimResult`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite` (in `x0` or if all initial vertices are non-finite), `OutOfRange { param: "tol" }`.
- **Example**:
  ```blood
  let opts = bstats.optim.OptimOptions {}
  let res = bstats.optim.nelder_mead([-1.2, 1.0], opts, { p =>
      let a = 1.0 - p[0]
      let b = p[1] - p[0] * p[0]
      a * a + 100.0 * b * b
  })?
  ```

##### 4. `nelder_mead_fallible`
- **Signature**: `pub fn nelder_mead_fallible(x0: [f64], opts: OptimOptions, f: [f64] -> Result<f64, StatsError>) -> OptimResult fails { StatsError }`
- **Description**: Variant of `nelder_mead` where the objective may return `.Err(...)` (treated as `+Inf` for rejected out-of-domain vertices). If all initial vertices fail or are non-finite, fails with `NonFinite`.
- **Parameters**: `x0: [f64]`, `opts: OptimOptions`, `f: [f64] -> Result<f64, StatsError>`.
- **Returns**: `OptimResult`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "tol" }`.
- **Example**:
  ```blood
  let res = bstats.optim.nelder_mead_fallible([1.0], bstats.optim.OptimOptions {}, { p =>
      if p[0] <= 0.0 { .Err(bstats.core.StatsError.OutOfRange { param: "x", message: "x>0" }) }
      else { .Ok(p[0] + 1.0 / p[0]) }
  })?
  ```

##### 5. `bfgs`
- **Signature**: `pub fn bfgs(x0: [f64], opts: OptimOptions, f: [f64] -> f64) -> OptimResult fails { StatsError }`
- **Description**: Quasi-Newton BFGS minimization with Armijo line search and centered finite-difference gradient (`step_size`).
- **Parameters**: `x0: [f64]` (non-empty, finite); `opts: OptimOptions` (`tol > 0`, `grad_tol > 0`, `step_size > 0`, all finite); `f: [f64] -> f64`.
- **Returns**: `OptimResult`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite` (in `x0`, initial value, or FD gradient failure), `OutOfRange` (`tol`, `grad_tol`, `step_size`).
- **Example**:
  ```blood
  let res = bstats.optim.bfgs([0.0, 0.0], bstats.optim.OptimOptions {}, { p =>
      (p[0] - 3.0) * (p[0] - 3.0) + (p[1] + 2.0) * (p[1] + 2.0)
  })?
  ```

##### 6. `bfgs_grad`
- **Signature**: `pub fn bfgs_grad(x0: [f64], opts: OptimOptions, f: [f64] -> f64, grad: [f64] -> Vec<f64>) -> OptimResult fails { StatsError }`
- **Description**: BFGS with a user-supplied analytical gradient.
- **Parameters**: same as `bfgs`, plus `grad: [f64] -> Vec<f64>` (must return a finite vector of length `x0.len()`).
- **Returns**: `OptimResult`.
- **Errors**: same as `bfgs`, plus `InvalidLength` if `grad(x).len() != x0.len()`.
- **Example**:
  ```blood
  let res = bstats.optim.bfgs_grad([0.0], bstats.optim.OptimOptions {}, { p => (p[0] - 2.0) * (p[0] - 2.0) }, { p => [2.0 * (p[0] - 2.0)] })?
  ```

##### 7. `bfgs_fallible`
- **Signature**: `pub fn bfgs_fallible(x0: [f64], opts: OptimOptions, f: [f64] -> Result<f64, StatsError>) -> OptimResult fails { StatsError }`
- **Description**: Variant of `bfgs` for objectives returning `Result<f64, StatsError>`. Propagates errors at `x0` and uses one-sided/reduced-step finite differences if a perturbed point leaves the domain.
- **Parameters**: `x0: [f64]`, `opts: OptimOptions`, `f: [f64] -> Result<f64, StatsError>`.
- **Returns**: `OptimResult`.
- **Errors**: same as `bfgs` plus any `StatsError` returned by `f(x0)`.
- **Example**:
  ```blood
  let res = bstats.optim.bfgs_fallible([2.0], bstats.optim.OptimOptions {}, { p =>
      if p[0] <= 0.0 { .Err(bstats.core.StatsError.OutOfRange { param: "p", message: "p>0" }) }
      else { .Ok(p[0] - std.f64.ln(p[0])) }
  })?
  ```

##### 8. `mle_maximize`
- **Signature**: `pub fn mle_maximize(x0: [f64], opts: OptimOptions, loglik: [f64] -> f64) -> OptimResult fails { StatsError }`
- **Description**: Maximizes `loglik(p)` by minimizing `-loglik(p)` via BFGS, falling back to or refining with Nelder-Mead if BFGS does not converge or fails. The returned `value` field is the **maximized log-likelihood** (`+loglik`).
- **Parameters**: `x0: [f64]` (non-empty, finite); `opts: OptimOptions`; `loglik: [f64] -> f64`.
- **Returns**: `OptimResult`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange`.
- **Example**:
  ```blood
  let res = bstats.optim.mle_maximize([0.0], bstats.optim.OptimOptions {}, { p => -0.5 * (p[0] - 4.0) * (p[0] - 4.0) })?
  ```

##### 9. `mle_se`
- **Signature**: `pub fn mle_se(params: [f64], loglik: [f64] -> f64) -> Vec<f64> fails { StatsError }`
- **Description**: Estimates asymptotic standard errors as $\sqrt{\operatorname{diag}((-H_{\log L}(\hat{\theta}))^{-1})}$ using `hessian_fd(..., 1e-5, -loglik)` and matrix inversion `linalg.inv`.
- **Parameters**: `params: [f64]` (non-empty, finite); `loglik: [f64] -> f64`.
- **Returns**: `Vec<f64>` of standard errors.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `SingularMatrix` (singular Hessian), `NotPositiveDefinite` (covariance diagonal $\le 0$ or non-finite).
- **Example**:
  ```blood
  let se = bstats.optim.mle_se([4.0], { p => -0.5 * (p[0] - 4.0) * (p[0] - 4.0) })?
  ```

##### 10. `OptimOptions.for_profile`
- **Signature**: `pub fn OptimOptions.for_profile(profile: ToleranceProfile) -> OptimOptions`
- **Description**: Returns preset `OptimOptions` for `.Strict` (`tol = 1e-12`, `grad_tol = 1e-10`, `max_iter = 1000`) or `.Fast` (`tol = 1e-8`, `grad_tol = 1e-7`, `max_iter = 400`).

---

### 3.4 `bstats.metrics`

- **Source files**: `src/metrics/metrics.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`.
- **Tolerances validated vs. R `forecast::accuracy` / `stats::AIC`, `BIC`**: `1e-10`.
- **Inventory summary**: 0 public types, 8 public functions.

#### Public Functions (`bstats.metrics` — 8 functions)

##### 1. `rmse`
- **Signature**: `pub fn rmse(actual: [f64], predicted: [f64]) -> f64 fails { StatsError }`
- **Description**: Root mean squared error $\sqrt{\frac{1}{n}\sum (y_i - \hat{y}_i)^2}$.
- **Parameters**: `actual: [f64]`, `predicted: [f64]` — non-empty, equal length, finite.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let err = bstats.metrics.rmse([1.0, 2.0, 3.0], [1.1, 1.9, 3.2])?
  ```

##### 2. `mae`
- **Signature**: `pub fn mae(actual: [f64], predicted: [f64]) -> f64 fails { StatsError }`
- **Description**: Mean absolute error $\frac{1}{n}\sum |y_i - \hat{y}_i|$.
- **Parameters**: `actual: [f64]`, `predicted: [f64]` — non-empty, equal length, finite.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let err = bstats.metrics.mae([1.0, 2.0, 3.0], [1.1, 1.9, 3.2])?
  ```

##### 3. `mape`
- **Signature**: `pub fn mape(actual: [f64], predicted: [f64]) -> f64 fails { StatsError }`
- **Description**: Mean absolute percentage error $100 \cdot \frac{1}{n}\sum \left|\frac{y_i - \hat{y}_i}{y_i}\right|$ (in percent, e.g., `5.0` = 5%).
- **Parameters**: `actual: [f64]` (no value may be `0.0`), `predicted: [f64]` — non-empty, equal length, finite.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "actual" }` if `actual` contains `0.0`.
- **Example**:
  ```blood
  let p = bstats.metrics.mape([100.0, 200.0], [110.0, 190.0])?
  ```

##### 4. `smape`
- **Signature**: `pub fn smape(actual: [f64], predicted: [f64]) -> f64 fails { StatsError }`
- **Description**: Symmetric mean absolute percentage error $100 \cdot \frac{1}{n}\sum \frac{2|y_i - \hat{y}_i|}{|y_i| + |\hat{y}_i|}$. When $|y_i| + |\hat{y}_i| = 0$, the term contributes `0.0`.
- **Parameters**: `actual: [f64]`, `predicted: [f64]` — non-empty, equal length, finite.
- **Returns**: `f64` in `[0.0, 200.0]`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let s = bstats.metrics.smape([100.0, 0.0], [110.0, 0.0])?
  ```

##### 5. `aic`
- **Signature**: `pub fn aic(loglik: f64, k: u64) -> f64`
- **Description**: Akaike information criterion $-2\ell + 2k$.
- **Parameters**: `loglik: f64`, `k: u64` (total number of estimated parameters).
- **Returns**: `f64`.
- **Errors**: none.
- **Example**:
  ```blood
  let val = bstats.metrics.aic(-120.5, 4)
  ```

##### 6. `aicc`
- **Signature**: `pub fn aicc(loglik: f64, k: u64, n: u64) -> f64 fails { StatsError }`
- **Description**: Finite-sample corrected AIC $\text{AIC} + \frac{2k(k+1)}{n - k - 1}$.
- **Parameters**: `loglik: f64` (finite), `k: u64`, `n: u64` (must satisfy `n >= k + 2`).
- **Returns**: `f64`.
- **Errors**: `NonFinite` if `loglik` is not finite; `InsufficientData { min_required: k + 2, got: n }` if `n == 0 || n - 1 <= k`.
- **Example**:
  ```blood
  let val = bstats.metrics.aicc(-120.5, 4, 50)?
  ```

##### 7. `bic`
- **Signature**: `pub fn bic(loglik: f64, k: u64, n: u64) -> f64 fails { StatsError }`
- **Description**: Bayesian information criterion $-2\ell + k\ln(n)$.
- **Parameters**: `loglik: f64` (finite), `k: u64`, `n: u64` (`n >= 1`).
- **Returns**: `f64`.
- **Errors**: `NonFinite`, `OutOfRange { param: "n" }` if `n == 0`.
- **Example**:
  ```blood
  let val = bstats.metrics.bic(-120.5, 4, 50)?
  ```

##### 8. `aic_rss`
- **Signature**: `pub fn aic_rss(rss: f64, n: u64, k: u64) -> f64 fails { StatsError }`
- **Description**: Gaussian AIC from residual sum of squares: $n\ln(\text{RSS}/n) + n(1 + \ln(2\pi)) + 2k$ (matches R `stats::AIC(lm(...))` when passing `k = p_eff + 1`).
- **Parameters**: `rss: f64` (`> 0.0` and finite), `n: u64` (`>= 1`), `k: u64`.
- **Returns**: `f64`.
- **Errors**: `OutOfRange { param: "n" }` if `n == 0`; `NonFinite` if `rss` is not finite; `OutOfRange { param: "rss" }` if `rss <= 0.0`.
- **Example**:
  ```blood
  let val = bstats.metrics.aic_rss(12.4, 30, 3)?
  ```

---

### 3.5 `bstats.preprocess`

- **Source files**: `src/preprocess/{impute,outliers,scale}.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`.
- **Tolerances validated vs. R `stats::scale` / `scipy.stats.boxcox`**: `1e-10` (imputation/outliers), `1e-8` / `1e-7` (`scale_zscore`), `1e-5` (`boxcox_auto`).
- **Inventory summary**: 1 public struct, 25 public functions.

#### Public Struct

1. **`pub struct BoxCoxResult`** (`@derive(Show)`)
   - `pub transformed: Vec<f64>`: series transformed with $\hat{\lambda}$.
   - `pub lambda: f64`: parameter $\hat{\lambda} \in [-5.0, 5.0]$ maximizing the Box-Cox profile log-likelihood.
   - `pub loglik: f64`: maximum value of the profile log-likelihood.

#### Public Functions (`bstats.preprocess` — 25 functions)

##### 1. `from_options`
- **Signature**: `pub fn from_options(xs: [Option<f64>]) -> Vec<f64>`
- **Description**: Converts `.Some(v) -> v` and `.None -> std.f64.NAN`.
- **Parameters**: `xs: [Option<f64>]`.
- **Returns**: `Vec<f64>`.
- **Errors**: none.
- **Example**:
  ```blood
  let v = bstats.preprocess.from_options([.Some(1.0), .None, .Some(3.0)])
  ```

##### 2. `drop_nan`
- **Signature**: `pub fn drop_nan(xs: [f64]) -> Vec<f64>`
- **Description**: Removes `NaN` elements while preserving finite and infinite values.
- **Parameters**: `xs: [f64]`.
- **Returns**: `Vec<f64>`.
- **Errors**: none.
- **Example**:
  ```blood
  let clean = bstats.preprocess.drop_nan([1.0, std.f64.NAN, 2.0])
  ```

##### 3. `drop_non_finite`
- **Signature**: `pub fn drop_non_finite(xs: [f64]) -> Vec<f64>`
- **Description**: Keeps only strictly finite elements (removes `NaN`, `+Inf`, and `-Inf`).
- **Parameters**: `xs: [f64]`.
- **Returns**: `Vec<f64>`.
- **Errors**: none.
- **Example**:
  ```blood
  let clean = bstats.preprocess.drop_non_finite([1.0, std.f64.INFINITY, std.f64.NAN, 2.0])
  ```

##### 4. `impute_linear`
- **Signature**: `pub fn impute_linear(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Linearly interpolates internal `NaN` gaps and extends leading/trailing edges with the first/last observed finite value (leaving no `NaN` in the result).
- **Parameters**: `xs: [f64]` — non-empty, no `±Inf`, at least 1 finite value.
- **Returns**: `Vec<f64>` of the same length as `xs`.
- **Errors**: `EmptyInput`, `NonFinite` (if `±Inf` present), `InsufficientData` (if all values are `NaN`).
- **Example**:
  ```blood
  let y = bstats.preprocess.impute_linear([std.f64.NAN, 2.0, std.f64.NAN, 6.0])?
  ```

##### 5. `impute_linear_opt`
- **Signature**: `pub fn impute_linear_opt(xs: [Option<f64>]) -> Vec<f64> fails { StatsError }`
- **Description**: Converts `Option<f64>` via `from_options` and applies `impute_linear`.
- **Parameters**: `xs: [Option<f64>]` — at least 1 finite `.Some(v)`, no `±Inf`.
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `NonFinite`, `InsufficientData`.
- **Example**:
  ```blood
  let y = bstats.preprocess.impute_linear_opt([.Some(1.0), .None, .Some(3.0)])?
  ```

##### 6. `impute_ffill`
- **Signature**: `pub fn impute_ffill(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Forward fill (*last observation carried forward*). `NaN`s before the first valid value remain `NaN`.
- **Parameters**: `xs: [f64]` — non-empty, no `±Inf`, at least 1 finite value.
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `NonFinite`, `InsufficientData`.
- **Example**:
  ```blood
  let y = bstats.preprocess.impute_ffill([1.0, std.f64.NAN, std.f64.NAN, 4.0])?
  ```

##### 7. `impute_ffill_opt`
- **Signature**: `pub fn impute_ffill_opt(xs: [Option<f64>]) -> Vec<f64> fails { StatsError }`
- **Description**: `impute_ffill` variant over `[Option<f64>]`.
- **Parameters**: `xs: [Option<f64>]`.
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `NonFinite`, `InsufficientData`.
- **Example**:
  ```blood
  let y = bstats.preprocess.impute_ffill_opt([.Some(2.0), .None])?
  ```

##### 8. `impute_bfill`
- **Signature**: `pub fn impute_bfill(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Backward fill (*next observation carried backward*). `NaN`s after the last valid value remain `NaN`.
- **Parameters**: `xs: [f64]` — non-empty, no `±Inf`, at least 1 finite value.
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `NonFinite`, `InsufficientData`.
- **Example**:
  ```blood
  let y = bstats.preprocess.impute_bfill([std.f64.NAN, 5.0, 6.0])?
  ```

##### 9. `impute_ffill_bfill`
- **Signature**: `pub fn impute_ffill_bfill(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Applies `impute_ffill` followed by `impute_bfill`, guaranteeing all `NaN`s are removed even at the edges.
- **Parameters**: `xs: [f64]` — non-empty, no `±Inf`, at least 1 finite value.
- **Returns**: `Vec<f64>` with no `NaN`.
- **Errors**: `EmptyInput`, `NonFinite`, `InsufficientData`.
- **Example**:
  ```blood
  let y = bstats.preprocess.impute_ffill_bfill([std.f64.NAN, 3.0, std.f64.NAN])?
  ```

##### 10. `impute_ffill_bfill_opt`
- **Signature**: `pub fn impute_ffill_bfill_opt(xs: [Option<f64>]) -> Vec<f64> fails { StatsError }`
- **Description**: `impute_ffill_bfill` variant over `[Option<f64>]`.
- **Parameters**: `xs: [Option<f64>]`.
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `NonFinite`, `InsufficientData`.
- **Example**:
  ```blood
  let y = bstats.preprocess.impute_ffill_bfill_opt([.None, .Some(4.0), .None])?
  ```

##### 11. `outliers_iqr`
- **Signature**: `pub fn outliers_iqr(xs: [f64], k: f64) -> Vec<bool> fails { StatsError }`
- **Description**: Detects outliers outside $[Q_1 - k \cdot \text{IQR},\; Q_3 + k \cdot \text{IQR}]$ using R type-7 quantiles. Typically `k = 1.5` (standard Tukey) or `3.0` (extreme).
- **Parameters**: `xs: [f64]` (non-empty, finite); `k: f64` (`>= 0.0` and finite).
- **Returns**: `Vec<bool>` (`true` indicates an outlier).
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "k" }`.
- **Example**:
  ```blood
  let mask = bstats.preprocess.outliers_iqr([1.0, 2.0, 2.5, 3.0, 100.0], 1.5)?
  ```

##### 12. `outliers_zscore`
- **Signature**: `pub fn outliers_zscore(xs: [f64], threshold: f64) -> Vec<bool> fails { StatsError }`
- **Description**: Marks elements as `true` where $|x_i - \bar{x}| / s > \text{threshold}$, where $s$ is the sample standard deviation ($n-1$).
- **Parameters**: `xs: [f64]` (`len >= 2`, finite, nonzero variance); `threshold: f64` (`> 0.0` and finite).
- **Returns**: `Vec<bool>`.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`), `OutOfRange { param: "threshold" }`, `ZeroVariance`.
- **Example**:
  ```blood
  let mask = bstats.preprocess.outliers_zscore([10.0, 10.5, 9.8, 10.2, 50.0], 1.5)?
  ```

##### 13. `outliers_mad`
- **Signature**: `pub fn outliers_mad(xs: [f64], threshold: f64) -> Vec<bool> fails { StatsError }`
- **Description**: Iglewicz & Hoaglin robust Z-score: marks `true` if $\frac{0.6744897501960817 \cdot |x_i - \operatorname{med}(x)|}{\operatorname{MAD}_{\text{raw}}(x)} > \text{threshold}$ (classic value `threshold = 3.5`).
- **Parameters**: `xs: [f64]` (non-empty, finite, $\text{MAD}_{\text{raw}} > 0$); `threshold: f64` (`> 0.0` and finite).
- **Returns**: `Vec<bool>`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "threshold" }`, `ZeroVariance` (if `mad_raw <= 0.0`, e.g., >50% identical values).
- **Example**:
  ```blood
  let mask = bstats.preprocess.outliers_mad([1.0, 1.1, 0.9, 1.2, 40.0], 3.5)?
  ```

##### 14. `filter_by_mask`
- **Signature**: `pub fn filter_by_mask(xs: [f64], mask_remove: [bool]) -> Vec<f64> fails { StatsError }`
- **Description**: Keeps elements `xs[i]` where `mask_remove[i] == false`.
- **Parameters**: `xs: [f64]`, `mask_remove: [bool]` — equal length.
- **Returns**: filtered `Vec<f64>`.
- **Errors**: `InvalidLength` if `xs.len() != mask_remove.len()`.
- **Example**:
  ```blood
  let clean = bstats.preprocess.filter_by_mask([1.0, 99.0, 2.0], [false, true, false])?
  ```

##### 15. `filter_outliers_iqr`
- **Signature**: `pub fn filter_outliers_iqr(xs: [f64], k: f64) -> Vec<f64> fails { StatsError }`
- **Description**: Shorthand for `outliers_iqr` + `filter_by_mask`.
- **Parameters**: same as `outliers_iqr`.
- **Returns**: `Vec<f64>` without outliers.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange`.
- **Example**:
  ```blood
  let clean = bstats.preprocess.filter_outliers_iqr([1.0, 2.0, 3.0, 100.0], 1.5)?
  ```

##### 16. `filter_outliers_zscore`
- **Signature**: `pub fn filter_outliers_zscore(xs: [f64], threshold: f64) -> Vec<f64> fails { StatsError }`
- **Description**: Shorthand for `outliers_zscore` + `filter_by_mask`.
- **Parameters**: same as `outliers_zscore`.
- **Returns**: `Vec<f64>` without outliers.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange`, `ZeroVariance`.
- **Example**:
  ```blood
  let clean = bstats.preprocess.filter_outliers_zscore([1.0, 2.0, 3.0, 100.0], 1.4)?
  ```

##### 17. `filter_outliers_mad`
- **Signature**: `pub fn filter_outliers_mad(xs: [f64], threshold: f64) -> Vec<f64> fails { StatsError }`
- **Description**: Shorthand for `outliers_mad` + `filter_by_mask`.
- **Parameters**: same as `outliers_mad`.
- **Returns**: `Vec<f64>` without outliers.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange`, `ZeroVariance`.
- **Example**:
  ```blood
  let clean = bstats.preprocess.filter_outliers_mad([1.0, 2.0, 3.0, 100.0], 3.5)?
  ```

##### 18. `scale_minmax_range`
- **Signature**: `pub fn scale_minmax_range(xs: [f64], lo: f64, hi: f64) -> Vec<f64> fails { StatsError }`
- **Description**: Linearly scales $x$ to `[lo, hi]`: $\text{lo} + \frac{x - \min}{\max - \min}(\text{hi} - \text{lo})$.
- **Parameters**: `xs: [f64]` (non-empty, finite, non-constant); `lo: f64`, `hi: f64` (finite with `lo < hi`).
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "lo/hi" }`, `ZeroVariance`.
- **Example**:
  ```blood
  let z = bstats.preprocess.scale_minmax_range([10.0, 20.0, 30.0], -1.0, 1.0)?
  ```

##### 19. `scale_minmax`
- **Signature**: `pub fn scale_minmax(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Linearly scales to `[0.0, 1.0]` (`scale_minmax_range(xs, 0.0, 1.0)`).
- **Parameters**: `xs: [f64]` (non-empty, finite, non-constant).
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `ZeroVariance`.
- **Example**:
  ```blood
  let z = bstats.preprocess.scale_minmax([10.0, 20.0, 30.0])?
  ```

##### 20. `scale_zscore`
- **Signature**: `pub fn scale_zscore(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Sample standardization $(x_i - \bar{x}) / s$ (denominator $n-1$, equivalent to `scale(x)` in R).
- **Parameters**: `xs: [f64]` (`len >= 2`, finite, nonzero variance).
- **Returns**: `Vec<f64>`.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`), `ZeroVariance`.
- **Example**:
  ```blood
  let z = bstats.preprocess.scale_zscore([2.0, 4.0, 6.0])?
  ```

##### 21. `scale_zscore_pop`
- **Signature**: `pub fn scale_zscore_pop(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Population standardization $(x_i - \bar{x}) / \sigma$ (denominator $n$, equivalent to `(x - mean(x)) / std(x)` in NumPy/scikit-learn).
- **Parameters**: `xs: [f64]` (non-empty, finite, non-constant).
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `ZeroVariance`.
- **Example**:
  ```blood
  let z = bstats.preprocess.scale_zscore_pop([2.0, 4.0, 6.0])?
  ```

##### 22. `transform_log`
- **Signature**: `pub fn transform_log(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Element-wise natural logarithm $\ln(x_i)$.
- **Parameters**: `xs: [f64]` — non-empty, finite, all values `> 0.0`.
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "xs" }` if any `x <= 0.0`.
- **Example**:
  ```blood
  let lx = bstats.preprocess.transform_log([1.0, 2.718281828])?
  ```

##### 23. `transform_log1p`
- **Signature**: `pub fn transform_log1p(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Computes $\ln(1 + x_i)$ accurately near zero.
- **Parameters**: `xs: [f64]` — non-empty, finite, all values `> -1.0`.
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "xs" }` if any `x <= -1.0`.
- **Example**:
  ```blood
  let lx = bstats.preprocess.transform_log1p([0.0, 0.5, 1.0])?
  ```

##### 24. `boxcox`
- **Signature**: `pub fn boxcox(xs: [f64], lambda: f64) -> Vec<f64> fails { StatsError }`
- **Description**: Box-Cox transformation: $\ln(x)$ if $|\lambda| < 10^{-12}$, or $\frac{x^\lambda - 1}{\lambda}$ otherwise (computed via `expm1(lambda * ln(x)) / lambda`).
- **Parameters**: `xs: [f64]` (non-empty, finite, all `> 0.0`); `lambda: f64` (finite).
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "xs" }`.
- **Example**:
  ```blood
  let bc = bstats.preprocess.boxcox([1.0, 4.0, 9.0], 0.5)?
  ```

##### 25. `boxcox_auto`
- **Signature**: `pub fn boxcox_auto(xs: [f64]) -> BoxCoxResult fails { StatsError }`
- **Description**: Estimates $\hat{\lambda} \in [-5, 5]$ maximizing the Box-Cox profile log-likelihood via grid search (41 points) followed by 1D Brent optimization (`tol = 1e-11`).
- **Parameters**: `xs: [f64]` — `len >= 2`, finite, nonzero variance, and all `> 0.0`.
- **Returns**: `BoxCoxResult`.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`), `ZeroVariance`, `OutOfRange { param: "xs" }`.
- **Tolerance**: `1e-5` against `scipy.stats.boxcox`.
- **Example**:
  ```blood
  let bc = bstats.preprocess.boxcox_auto([1.0, 2.0, 4.0, 8.0, 16.0])?
  ```

---

### 3.6 `bstats.descriptive`

- **Source files**: `src/descriptive/{summary,correlation}.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`.
- **Tolerances validated vs. R `stats`**: `1e-10` (`abs_tol` and `rel_tol`).
- **Inventory summary**: 1 public enum, 25 public functions.

#### Public Enum

1. **`pub enum CorMethod`** (`@derive(Copy, Eq, Show)`)
   Variants: `Pearson`, `Spearman`, `Kendall`.

#### Public Functions (`bstats.descriptive` — 25 functions)

##### 1. `mean`
- **Signature**: `pub fn mean(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Compensated two-pass arithmetic mean to minimize rounding error.
- **Parameters**: `xs: [f64]` — non-empty, finite.
- **Returns**: `f64`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let m = bstats.descriptive.mean([2.0, 4.0, 6.0])?
  ```

##### 2. `geometric_mean`
- **Signature**: `pub fn geometric_mean(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Geometric mean $\exp\left(\frac{1}{n}\sum \ln(x_i)\right)$ computed in log space.
- **Parameters**: `xs: [f64]` — non-empty, finite, all `> 0.0`.
- **Returns**: `f64`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "xs" }` if any `x <= 0.0`.
- **Example**:
  ```blood
  let gm = bstats.descriptive.geometric_mean([1.0, 4.0, 16.0])?
  ```

##### 3. `harmonic_mean`
- **Signature**: `pub fn harmonic_mean(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Harmonic mean $\frac{n}{\sum 1/x_i}$.
- **Parameters**: `xs: [f64]` — non-empty, finite, all `> 0.0`.
- **Returns**: `f64`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "xs" }` if any `x <= 0.0`.
- **Example**:
  ```blood
  let hm = bstats.descriptive.harmonic_mean([2.0, 6.0])?
  ```

##### 3b. `trimmed_mean`
- **Signature**: `pub fn trimmed_mean(xs: [f64], proportion: f64) -> f64 fails { StatsError }`
- **Description**: Robust trimmed mean, removing `floor(n * proportion)` observations from each tail (`0.0 <= proportion < 0.5`).
- **Parameters**: `xs: [f64]` (non-empty, finite); `proportion: f64` (`0.0 <= proportion < 0.5`).
- **Returns**: `f64`.
- **Example**: `let tm = bstats.descriptive.trimmed_mean([1.0, 2.0, 3.0, 4.0, 100.0], 0.2)?`

##### 4. `median`
- **Signature**: `pub fn median(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Exact sample median.
- **Parameters**: `xs: [f64]` — non-empty, finite.
- **Returns**: `f64`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let med = bstats.descriptive.median([5.0, 1.0, 3.0, 9.0])?
  ```

##### 5. `mode`
- **Signature**: `pub fn mode(xs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Returns all modes (values with maximum absolute frequency) sorted ascending. Normalizes `-0.0` to `0.0`.
- **Parameters**: `xs: [f64]` — non-empty, finite.
- **Returns**: `Vec<f64>` (multiple elements if multimodal).
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let modas = bstats.descriptive.mode([1.0, 2.0, 2.0, 3.0, 3.0])?
  ```

##### 6. `variance`
- **Signature**: `pub fn variance(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Unbiased sample variance with denominator $n-1$ (compensated sum of squared deviations). For constant arrays with `n >= 2` returns `0.0`.
- **Parameters**: `xs: [f64]` — `len >= 2`, finite.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`).
- **Example**:
  ```blood
  let v = bstats.descriptive.variance([2.0, 4.0, 6.0])?
  ```

##### 7. `variance_pop`
- **Signature**: `pub fn variance_pop(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Population variance with denominator $n$.
- **Parameters**: `xs: [f64]` — non-empty, finite.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let vp = bstats.descriptive.variance_pop([2.0, 4.0, 6.0])?
  ```

##### 8. `sd`
- **Signature**: `pub fn sd(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Sample standard deviation $\sqrt{\text{variance}(x)}$.
- **Parameters**: `xs: [f64]` — `len >= 2`, finite.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`).
- **Example**:
  ```blood
  let s = bstats.descriptive.sd([2.0, 4.0, 6.0])?
  ```

##### 9. `sd_pop`
- **Signature**: `pub fn sd_pop(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Population standard deviation $\sqrt{\text{variance\_pop}(x)}$.
- **Parameters**: `xs: [f64]` — non-empty, finite.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let sp = bstats.descriptive.sd_pop([2.0, 4.0, 6.0])?
  ```

##### 10. `mad_raw`
- **Signature**: `pub fn mad_raw(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Unscaled median absolute deviation: $\operatorname{med}(|x_i - \operatorname{med}(x)|)$.
- **Parameters**: `xs: [f64]` — non-empty, finite.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let mr = bstats.descriptive.mad_raw([1.0, 2.0, 3.0, 4.0])?
  ```

##### 11. `mad`
- **Signature**: `pub fn mad(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: MAD scaled for normality consistency ($1.482602218505602 \times \text{mad\_raw}(x)$, equivalent to R `stats::mad`).
- **Parameters**: `xs: [f64]` — non-empty, finite.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let m = bstats.descriptive.mad([1.0, 2.0, 3.0, 4.0])?
  ```

##### 12. `quantile_type`
- **Signature**: `pub fn quantile_type(xs: [f64], p: f64, r_type: u64) -> f64 fails { StatsError }`
- **Description**: Computes sample quantile $p$ implementing all 9 Hyndman & Fan algorithms (`type = 1..9` in R `stats::quantile`).
- **Parameters**: `xs: [f64]` (non-empty, finite); `p: f64` (`[0.0, 1.0]`, finite); `r_type: u64` (`1..=9`).
- **Returns**: `f64`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "p" }`, `OutOfRange { param: "r_type" }`.
- **Example**:
  ```blood
  let q = bstats.descriptive.quantile_type([10.0, 20.0, 30.0, 40.0], 0.25, 8)?
  ```

##### 13. `quantile`
- **Signature**: `pub fn quantile(xs: [f64], p: f64) -> f64 fails { StatsError }`
- **Description**: Sample quantile with `r_type = 7` (default in R, NumPy, and Excel).
- **Parameters**: `xs: [f64]` (non-empty, finite); `p: f64` (`[0.0, 1.0]`).
- **Returns**: `f64`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "p" }`.
- **Example**:
  ```blood
  let q90 = bstats.descriptive.quantile([1.0, 2.0, 3.0, 4.0, 5.0], 0.9)?
  ```

##### 14. `quantiles`
- **Signature**: `pub fn quantiles(xs: [f64], probs: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Evaluates multiple quantiles (type 7), sorting `xs` once. If `probs` is empty returns `[]`.
- **Parameters**: `xs: [f64]` (non-empty, finite); `probs: [f64]` (each element in `[0.0, 1.0]` and finite).
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "probs" }`.
- **Example**:
  ```blood
  let qs = bstats.descriptive.quantiles([1.0, 2.0, 3.0, 4.0], [0.25, 0.5, 0.75])?
  ```

##### 15. `iqr`
- **Signature**: `pub fn iqr(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Interquartile range $Q_{0.75} - Q_{0.25}$ (type 7).
- **Parameters**: `xs: [f64]` — non-empty, finite.
- **Returns**: `f64 >= 0.0`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let r = bstats.descriptive.iqr([1.0, 2.0, 3.0, 4.0, 5.0])?
  ```

##### 16. `skewness`
- **Signature**: `pub fn skewness(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Fisher-Pearson skewness $m_3 / m_2^{3/2}$ using population central moments.
- **Parameters**: `xs: [f64]` — `len >= 2`, finite, nonzero variance.
- **Returns**: `f64`.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`), `ZeroVariance`.
- **Example**:
  ```blood
  let sk = bstats.descriptive.skewness([1.0, 1.0, 2.0, 5.0, 10.0])?
  ```

##### 17. `skewness_unbiased`
- **Signature**: `pub fn skewness_unbiased(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Adjusted sample skewness $G_1 = \frac{\sqrt{n(n-1)}}{n-2} \cdot \frac{m_3}{m_2^{3/2}}$ (`scipy.stats.skew(..., bias=False)`).
- **Parameters**: `xs: [f64]` — `len >= 3`, finite, nonzero variance.
- **Returns**: `f64`.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 3`), `ZeroVariance`.
- **Example**:
  ```blood
  let sk = bstats.descriptive.skewness_unbiased([1.0, 2.0, 5.0, 10.0])?
  ```

##### 18. `kurtosis`
- **Signature**: `pub fn kurtosis(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Fisher excess kurtosis $m_4 / m_2^2 - 3$ (0 for a Normal distribution).
- **Parameters**: `xs: [f64]` — `len >= 2`, finite, nonzero variance.
- **Returns**: `f64`.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`), `ZeroVariance`.
- **Example**:
  ```blood
  let ku = bstats.descriptive.kurtosis([1.0, 2.0, 3.0, 4.0, 10.0])?
  ```

##### 19. `kurtosis_unbiased`
- **Signature**: `pub fn kurtosis_unbiased(xs: [f64]) -> f64 fails { StatsError }`
- **Description**: Unbiased sample excess kurtosis $G_2 = \frac{n-1}{(n-2)(n-3)}((n+1)\gamma_2 + 6)$.
- **Parameters**: `xs: [f64]` — `len >= 4`, finite, nonzero variance.
- **Returns**: `f64`.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 4`), `ZeroVariance`.
- **Example**:
  ```blood
  let ku = bstats.descriptive.kurtosis_unbiased([1.0, 2.0, 3.0, 4.0, 10.0])?
  ```

##### 20. `cov`
- **Signature**: `pub fn cov(x: [f64], y: [f64]) -> f64 fails { StatsError }`
- **Description**: Sample covariance $\frac{1}{n-1}\sum (x_i - \bar{x})(y_i - \bar{y})$.
- **Parameters**: `x: [f64]`, `y: [f64]` — non-empty, equal length (`>= 2`), finite.
- **Returns**: `f64`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`).
- **Example**:
  ```blood
  let c = bstats.descriptive.cov([1.0, 2.0, 3.0], [2.0, 4.0, 6.0])?
  ```

##### 21. `cov_matrix`
- **Signature**: `pub fn cov_matrix(x: Matrix) -> Matrix fails { StatsError }`
- **Description**: Sample covariance matrix `p x p` among the `p` columns of `x` (`n x p`, rows = observations).
- **Parameters**: `x: Matrix` — `rows >= 2`, `cols >= 1`, finite.
- **Returns**: symmetric `x.cols x x.cols` `Matrix`.
- **Errors**: `EmptyInput`, `InsufficientData` (`rows < 2`), `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let cm = bstats.descriptive.cov_matrix(x_mat)?
  ```

##### 22. `cor_pearson`
- **Signature**: `pub fn cor_pearson(x: [f64], y: [f64]) -> f64 fails { StatsError }`
- **Description**: Pearson linear correlation coefficient $r \in [-1, 1]$.
- **Parameters**: `x: [f64]`, `y: [f64]` — `len >= 2`, equal length, finite, neither series constant.
- **Returns**: `f64` in `[-1.0, 1.0]`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`, `InsufficientData`, `ZeroVariance`.
- **Example**:
  ```blood
  let r = bstats.descriptive.cor_pearson([1.0, 2.0, 3.0], [1.0, 2.5, 4.0])?
  ```

##### 23. `cor_spearman`
- **Signature**: `pub fn cor_spearman(x: [f64], y: [f64]) -> f64 fails { StatsError }`
- **Description**: Spearman rank correlation (using average ranks for ties).
- **Parameters**: `x: [f64]`, `y: [f64]` — `len >= 2`, equal length, finite, non-constant.
- **Returns**: `f64` in `[-1.0, 1.0]`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`, `InsufficientData`, `ZeroVariance`.
- **Example**:
  ```blood
  let rho = bstats.descriptive.cor_spearman([1.0, 2.0, 3.0], [10.0, 20.0, 100.0])?
  ```

##### 24. `cor_kendall`
- **Signature**: `pub fn cor_kendall(x: [f64], y: [f64]) -> f64 fails { StatsError }`
- **Description**: Kendall $\tau_b$ coefficient (exact tie adjustment in $O(n \log n)$ via merge-sort inversion counting, identical to R `stats::cor(..., method="kendall")`).
- **Parameters**: `x: [f64]`, `y: [f64]` — `len >= 2`, equal length, finite, not all pairs tied in `x` or `y`.
- **Returns**: `f64` in `[-1.0, 1.0]`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`, `InsufficientData`, `ZeroVariance`.
- **Example**:
  ```blood
  let tau = bstats.descriptive.cor_kendall([1.0, 2.0, 3.0, 4.0], [1.0, 3.0, 2.0, 4.0])?
  ```

##### 25. `cor_matrix`
- **Signature**: `pub fn cor_matrix(x: Matrix, method: CorMethod) -> Matrix fails { StatsError }`
- **Description**: `p x p` correlation matrix between columns using `.Pearson`, `.Spearman`, or `.Kendall`.
- **Parameters**: `x: Matrix` (`rows >= 2`, `cols >= 1`, finite, no constant columns); `method: CorMethod`.
- **Returns**: symmetric `p x p` `Matrix` with `1.0` on the diagonal.
- **Errors**: `EmptyInput`, `InsufficientData` (`rows < 2`), `ContainsNan`, `NonFinite`, `ZeroVariance` (if any column is constant).
- **Example**:
  ```blood
  let cmat = bstats.descriptive.cor_matrix(x_mat, .Spearman)?
  ```

---

### 3.7 `bstats.distributions`

- **Source files**: `src/distributions/{special,continuous,discrete}.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`.
- **Tolerances validated vs. R `stats` and `scipy.stats`**: `1e-9` (`abs_tol`) / `1e-8` (`rel_tol`) across density, CDF, and quantile functions (including extreme tails); KS goodness-of-fit tests with `p >= 0.005` on `r*` samples.
- **Module-wide conventions**:
  - Strictly positive parameters (`sd`, `df`, `df1`, `df2`, `rate`, `shape`, `shape1`, `shape2`): `NaN` or `±Inf` → `NonFinite`; `<= 0.0` → `OutOfRange`.
  - Non-negative parameters (`lambda` in Poisson): `NaN` or `±Inf` → `NonFinite`; `< 0.0` → `OutOfRange` (`lambda = 0.0` is valid and degenerate at `0`).
  - Finite location parameters (`mean`, `min`, `max`): `NaN` → `NonFinite`; `±Inf` → `OutOfRange` (also `min < max` for Uniform).
  - Probabilities (`p`, `prob`): `NaN` or outside `[0.0, 1.0]` → `OutOfRange` (in `qpois`, `p` must be in `[0.0, 1.0)`).
  - Evaluation arguments (`x` in `d*`, `q` in `p*`): `NaN` → `NonFinite`; `±Inf` returns the exact mathematical limit (`0.0`, `1.0`, or `-Inf` in `dnorm_log`).
- **Inventory summary**: 0 public types, 52 public functions (8 special + 36 continuous + 8 discrete).

#### Special Functions (`special.blood` — 8 functions)

##### 1. `erf`
- **Signature**: `pub fn erf(x: f64) -> f64`
- **Description**: Gauss error function $\operatorname{erf}(x) = \frac{2}{\sqrt{\pi}}\int_0^x e^{-t^2}\,dt$.
- **Parameters**: `x: f64`.
- **Returns**: `f64` in `[-1.0, 1.0]` (`NaN` if `x` is `NaN`).
- **Errors**: none.
- **Example**: `let y = bstats.distributions.erf(1.0)`

##### 2. `erfc`
- **Signature**: `pub fn erfc(x: f64) -> f64`
- **Description**: Complementary error function $1 - \operatorname{erf}(x)$, accurate in extreme tails.
- **Parameters**: `x: f64`.
- **Returns**: `f64` in `[0.0, 2.0]`.
- **Errors**: none.
- **Example**: `let y = bstats.distributions.erfc(3.0)`

##### 3. `lgamma`
- **Signature**: `pub fn lgamma(x: f64) -> f64`
- **Description**: Logarithm of $|\Gamma(x)|$ via Lanczos approximation for $x > 0$, trigonometric reflection for $x < 0$, and Stirling expansion for $x > 10^{12}$.
- **Parameters**: `x: f64`.
- **Returns**: `f64` (`+Inf` at `0` and negative integers; `NaN` at `NaN` and `-Inf`).
- **Errors**: none.
- **Example**: `let lg = bstats.distributions.lgamma(5.0)`

##### 4. `lbeta`
- **Signature**: `pub fn lbeta(a: f64, b: f64) -> f64`
- **Description**: Logarithm of the Beta function $\ln B(a, b) = \ln\frac{\Gamma(a)\Gamma(b)}{\Gamma(a+b)}$ with Stirling correction for large arguments ($\ge 10$).
- **Parameters**: `a: f64`, `b: f64`.
- **Returns**: `f64` (`NaN` if `a < 0` or `b < 0` or `NaN`; `+Inf` if `a == 0` or `b == 0`; `-Inf` if either is `+Inf`).
- **Errors**: none.
- **Example**: `let lb = bstats.distributions.lbeta(2.0, 3.0)`

##### 5. `digamma`
- **Signature**: `pub fn digamma(x: f64) -> f64`
- **Description**: Digamma function $\psi(x) = \frac{d}{dx}\ln\Gamma(x)$ using recurrence and asymptotic expansion in $1/x^2$.
- **Parameters**: `x: f64`.
- **Returns**: `f64` (`NaN` at `0`, negative integers, `-Inf`, and `NaN`; `+Inf` at `+Inf`).
- **Errors**: none.
- **Example**: `let dg = bstats.distributions.digamma(1.0)`

##### 6. `gammainc_lower`
- **Signature**: `pub fn gammainc_lower(a: f64, x: f64) -> f64 fails { StatsError }`
- **Description**: Regularized lower incomplete gamma function $P(a, x) = \frac{1}{\Gamma(a)}\int_0^x t^{a-1}e^{-t}\,dt$.
- **Parameters**: `a: f64` (`> 0.0`, finite); `x: f64` (`>= 0.0`, allows `+Inf -> 1.0`, rejects `NaN`).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite` (`a` non-finite or `x` is `NaN`), `OutOfRange` (`a <= 0.0` or `x < 0.0`).
- **Example**: `let p = bstats.distributions.gammainc_lower(2.0, 1.5)?`

##### 7. `gammainc_upper`
- **Signature**: `pub fn gammainc_upper(a: f64, x: f64) -> f64 fails { StatsError }`
- **Description**: Regularized upper incomplete gamma function $Q(a, x) = 1 - P(a, x)$ (used for right-tail $\chi^2$ p-values without cancellation).
- **Parameters**: `a: f64` (`> 0.0`, finite); `x: f64` (`>= 0.0`, allows `+Inf -> 0.0`, rejects `NaN`).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let q = bstats.distributions.gammainc_upper(2.0, 1.5)?`

##### 8. `betainc`
- **Signature**: `pub fn betainc(x: f64, a: f64, b: f64) -> f64 fails { StatsError }`
- **Description**: Regularized incomplete beta function $I_x(a, b)$ using Lentz continued fractions in log space.
- **Parameters**: `x: f64` (`[0.0, 1.0]`); `a: f64` (`> 0.0`, finite); `b: f64` (`> 0.0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite` (`a`, `b` non-finite or `x` is `NaN`), `OutOfRange` (`a <= 0`, `b <= 0`, `x < 0 || x > 1`).
- **Example**: `let ib = bstats.distributions.betainc(0.5, 2.0, 3.0)?`

#### Continuous Distributions (`continuous.blood` — 34 functions)

##### Normal ($\mu = \text{mean}$, $\sigma = \text{sd} > 0$)

##### 9. `dnorm_log`
- **Signature**: `pub fn dnorm_log(x: f64, mean: f64, sd: f64) -> f64 fails { StatsError }`
- **Description**: Log-density $\ln f(x; \mu, \sigma)$. For `x = ±Inf` returns `-Inf`.
- **Parameters**: `x: f64` (not `NaN`), `mean: f64` (finite), `sd: f64` (`> 0`, finite).
- **Returns**: `f64`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let lp = bstats.distributions.dnorm_log(0.0, 0.0, 1.0)?`

##### 10. `dnorm`
- **Signature**: `pub fn dnorm(x: f64, mean: f64, sd: f64) -> f64 fails { StatsError }`
- **Description**: Normal probability density $\mathcal{N}(\text{mean}, \text{sd}^2)$.
- **Parameters**: `x: f64` (not `NaN`), `mean: f64` (finite), `sd: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let d = bstats.distributions.dnorm(1.96, 0.0, 1.0)?`

##### 11. `pnorm`
- **Signature**: `pub fn pnorm(q: f64, mean: f64, sd: f64) -> f64 fails { StatsError }`
- **Description**: Lower CDF $P(X \le q)$ via `erfc` with full tail accuracy.
- **Parameters**: `q: f64` (not `NaN`), `mean: f64` (finite), `sd: f64` (`> 0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let p = bstats.distributions.pnorm(1.96, 0.0, 1.0)?`

##### 12. `pnorm_upper`
- **Signature**: `pub fn pnorm_upper(q: f64, mean: f64, sd: f64) -> f64 fails { StatsError }`
- **Description**: Upper CDF $P(X > q)$ without precision loss from subtracting $1 - p$ in the right tail.
- **Parameters**: `q: f64` (not `NaN`), `mean: f64` (finite), `sd: f64` (`> 0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let pu = bstats.distributions.pnorm_upper(5.0, 0.0, 1.0)?`

##### 13. `qnorm`
- **Signature**: `pub fn qnorm(p: f64, mean: f64, sd: f64) -> f64 fails { StatsError }`
- **Description**: Normal quantile function using Wichura's AS 241 algorithm (1988). Returns `-Inf` at `p = 0.0` and `+Inf` at `p = 1.0`.
- **Parameters**: `p: f64` (`[0.0, 1.0]`), `mean: f64` (finite), `sd: f64` (`> 0`, finite).
- **Returns**: `f64`.
- **Errors**: `OutOfRange`, `NonFinite`.
- **Example**: `let z = bstats.distributions.qnorm(0.975, 0.0, 1.0)?`

##### 14. `rnorm`
- **Signature**: `pub fn rnorm(n: u64, mean: f64, sd: f64, mut rng: Rng) -> Vec<f64> fails { StatsError }`
- **Description**: Generates `n` i.i.d. samples $\mathcal{N}(\text{mean}, \text{sd}^2)$ using `rng.next_normal()`.
- **Parameters**: `n: u64`, `mean: f64` (finite), `sd: f64` (`> 0`, finite), `mut rng: Rng`.
- **Returns**: `Vec<f64>` of length `n`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let xs = bstats.distributions.rnorm(100, 10.0, 2.0, mut rng)?`

##### Student's t ($\nu = \text{df} > 0$)

##### 15. `dt`
- **Signature**: `pub fn dt(x: f64, df: f64) -> f64 fails { StatsError }`
- **Description**: Student's $t$ probability density with `df` degrees of freedom.
- **Parameters**: `x: f64` (not `NaN`), `df: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let d = bstats.distributions.dt(0.0, 10.0)?`

##### 16. `pt`
- **Signature**: `pub fn pt(q: f64, df: f64) -> f64 fails { StatsError }`
- **Description**: Lower CDF $P(T \le q)$ via `betainc`.
- **Parameters**: `q: f64` (not `NaN`), `df: f64` (`> 0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let p = bstats.distributions.pt(2.228, 10.0)?`

##### 17. `qt`
- **Signature**: `pub fn qt(p: f64, df: f64) -> f64 fails { StatsError }`
- **Description**: Quantile of the $t$ distribution (closed-form for `df = 1` and `df = 2`, exact inversion via `qbeta` in general). Returns `-Inf` at `p = 0.0` and `+Inf` at `p = 1.0`.
- **Parameters**: `p: f64` (`[0.0, 1.0]`), `df: f64` (`> 0`, finite).
- **Returns**: `f64`.
- **Errors**: `OutOfRange`, `NonFinite`.
- **Example**: `let tcrit = bstats.distributions.qt(0.975, 10.0)?`

##### 18. `rt`
- **Signature**: `pub fn rt(n: u64, df: f64, mut rng: Rng) -> Vec<f64> fails { StatsError }`
- **Description**: Generates `n` samples $t_{\text{df}}$ as $Z / \sqrt{\chi^2_{\text{df}} / \text{df}}$ in log space.
- **Parameters**: `n: u64`, `df: f64` (`> 0`, finite), `mut rng: Rng`.
- **Returns**: `Vec<f64>`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let xs = bstats.distributions.rt(50, 5.0, mut rng)?`

##### Chi-squared ($\nu = \text{df} > 0$)

##### 19. `dchisq`
- **Signature**: `pub fn dchisq(x: f64, df: f64) -> f64 fails { StatsError }`
- **Description**: $\chi^2_{\text{df}}$ density (equivalent to `dgamma(x, 0.5 * df, 0.5)`). Returns `0.0` for `x < 0.0`.
- **Parameters**: `x: f64` (not `NaN`), `df: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0` (`+Inf` if `x == 0 && df < 2`).
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let d = bstats.distributions.dchisq(3.84, 1.0)?`

##### 20. `pchisq`
- **Signature**: `pub fn pchisq(q: f64, df: f64) -> f64 fails { StatsError }`
- **Description**: Lower CDF $P(\chi^2_{\text{df}} \le q)$. Returns `0.0` if `q <= 0.0` and `1.0` if `q == +Inf`.
- **Parameters**: `q: f64` (not `NaN`), `df: f64` (`> 0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let p = bstats.distributions.pchisq(3.841459, 1.0)?`

##### 21. `qchisq`
- **Signature**: `pub fn qchisq(p: f64, df: f64) -> f64 fails { StatsError }`
- **Description**: $\chi^2_{\text{df}}$ quantile. Returns `0.0` at `p = 0.0` and `+Inf` at `p = 1.0`.
- **Parameters**: `p: f64` (`[0.0, 1.0]`), `df: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0`.
- **Errors**: `OutOfRange`, `NonFinite`.
- **Example**: `let c = bstats.distributions.qchisq(0.95, 2.0)?`

##### 22. `rchisq`
- **Signature**: `pub fn rchisq(n: u64, df: f64, mut rng: Rng) -> Vec<f64> fails { StatsError }`
- **Description**: Generates `n` samples $\chi^2_{\text{df}}$ via $\text{Gamma}(\text{df}/2, 1/2)$.
- **Parameters**: `n: u64`, `df: f64` (`> 0`, finite), `mut rng: Rng`.
- **Returns**: `Vec<f64>`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let xs = bstats.distributions.rchisq(100, 4.0, mut rng)?`

##### Fisher-Snedecor F ($\text{df1} > 0, \text{df2} > 0$)

##### 23. `df`
- **Signature**: `pub fn df(x: f64, df1: f64, df2: f64) -> f64 fails { StatsError }`
- **Description**: $F(\text{df1}, \text{df2})$ probability density. Returns `0.0` for `x < 0.0`.
- **Parameters**: `x: f64` (not `NaN`), `df1: f64` (`> 0`, finite), `df2: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let d = bstats.distributions.df(2.5, 3.0, 10.0)?`

##### 24. `pf`
- **Signature**: `pub fn pf(q: f64, df1: f64, df2: f64) -> f64 fails { StatsError }`
- **Description**: Lower CDF $P(F \le q)$ via `betainc`. Returns `0.0` if `q <= 0.0`.
- **Parameters**: `q: f64` (not `NaN`), `df1: f64` (`> 0`, finite), `df2: f64` (`> 0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let p = bstats.distributions.pf(4.0, 2.0, 12.0)?`

##### 25. `qf`
- **Signature**: `pub fn qf(p: f64, df1: f64, df2: f64) -> f64 fails { StatsError }`
- **Description**: $F(\text{df1}, \text{df2})$ quantile. Returns `0.0` at `p = 0.0` and `+Inf` at `p = 1.0`.
- **Parameters**: `p: f64` (`[0.0, 1.0]`), `df1: f64` (`> 0`, finite), `df2: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0`.
- **Errors**: `OutOfRange`, `NonFinite`.
- **Example**: `let fcrit = bstats.distributions.qf(0.95, 2.0, 12.0)?`

##### 26. `rf`
- **Signature**: `pub fn rf(n: u64, df1: f64, df2: f64, mut rng: Rng) -> Vec<f64> fails { StatsError }`
- **Description**: Generates `n` samples $F(\text{df1}, \text{df2})$ using the log ratio of two unit Gammas.
- **Parameters**: `n: u64`, `df1: f64` (`> 0`, finite), `df2: f64` (`> 0`, finite), `mut rng: Rng`.
- **Returns**: `Vec<f64>`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let xs = bstats.distributions.rf(100, 3.0, 15.0, mut rng)?`

##### Exponential ($\lambda = \text{rate} > 0$)

##### 27. `dexp`
- **Signature**: `pub fn dexp(x: f64, rate: f64) -> f64 fails { StatsError }`
- **Description**: Density $\lambda e^{-\lambda x}$ for $x \ge 0$ (`0.0` if $x < 0$ or `x = +Inf`).
- **Parameters**: `x: f64` (not `NaN`), `rate: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let d = bstats.distributions.dexp(1.0, 0.5)?`

##### 28. `pexp`
- **Signature**: `pub fn pexp(q: f64, rate: f64) -> f64 fails { StatsError }`
- **Description**: Lower CDF $1 - e^{-\lambda q}$ for $q > 0$ (`0.0` if $q \le 0$).
- **Parameters**: `q: f64` (not `NaN`), `rate: f64` (`> 0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let p = bstats.distributions.pexp(2.0, 0.5)?`

##### 29. `qexp`
- **Signature**: `pub fn qexp(p: f64, rate: f64) -> f64 fails { StatsError }`
- **Description**: Quantile $-\ln(1-p)/\lambda$ (`0.0` at `p = 0.0`, `+Inf` at `p = 1.0`).
- **Parameters**: `p: f64` (`[0.0, 1.0]`), `rate: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0`.
- **Errors**: `OutOfRange`, `NonFinite`.
- **Example**: `let q = bstats.distributions.qexp(0.5, 2.0)?`

##### 30. `rexp`
- **Signature**: `pub fn rexp(n: u64, rate: f64, mut rng: Rng) -> Vec<f64> fails { StatsError }`
- **Description**: Generates `n` exponential samples via inverse transform $-\ln(U)/\text{rate}$.
- **Parameters**: `n: u64`, `rate: f64` (`> 0`, finite), `mut rng: Rng`.
- **Returns**: `Vec<f64>`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let xs = bstats.distributions.rexp(100, 1.5, mut rng)?`

##### Gamma ($\alpha = \text{shape} > 0, \beta = \text{rate} > 0$)

##### 31. `dgamma`
- **Signature**: `pub fn dgamma(x: f64, shape: f64, rate: f64) -> f64 fails { StatsError }`
- **Description**: Density $\frac{\beta^\alpha}{\Gamma(\alpha)} x^{\alpha-1} e^{-\beta x}$ (R shape-rate parameterization).
- **Parameters**: `x: f64` (not `NaN`), `shape: f64` (`> 0`, finite), `rate: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let d = bstats.distributions.dgamma(2.0, 3.0, 1.5)?`

##### 32. `pgamma`
- **Signature**: `pub fn pgamma(q: f64, shape: f64, rate: f64) -> f64 fails { StatsError }`
- **Description**: Lower CDF $P(\text{shape}, \text{rate}\cdot q)$ (`0.0` if $q \le 0$).
- **Parameters**: `q: f64` (not `NaN`), `shape: f64` (`> 0`, finite), `rate: f64` (`> 0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let p = bstats.distributions.pgamma(2.0, 3.0, 1.5)?`

##### 33. `qgamma`
- **Signature**: `pub fn qgamma(p: f64, shape: f64, rate: f64) -> f64 fails { StatsError }`
- **Description**: Gamma quantile via Newton-Raphson with safeguarded bisection (`0.0` at `p = 0.0`, `+Inf` at `p = 1.0`).
- **Parameters**: `p: f64` (`[0.0, 1.0]`), `shape: f64` (`> 0`, finite), `rate: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0`.
- **Errors**: `OutOfRange`, `NonFinite`.
- **Example**: `let q = bstats.distributions.qgamma(0.95, 3.0, 1.5)?`

##### 34. `rgamma`
- **Signature**: `pub fn rgamma(n: u64, shape: f64, rate: f64, mut rng: Rng) -> Vec<f64> fails { StatsError }`
- **Description**: Marsaglia & Tsang (2000) sampler for $\text{shape} \ge 1$ with $U^{1/\text{shape}}$ boost for $\text{shape} < 1$.
- **Parameters**: `n: u64`, `shape: f64` (`> 0`, finite), `rate: f64` (`> 0`, finite), `mut rng: Rng`.
- **Returns**: `Vec<f64>`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let xs = bstats.distributions.rgamma(100, 2.5, 1.0, mut rng)?`

##### Beta ($\alpha = \text{shape1} > 0, \beta = \text{shape2} > 0$)

##### 35. `dbeta`
- **Signature**: `pub fn dbeta(x: f64, shape1: f64, shape2: f64) -> f64 fails { StatsError }`
- **Description**: Density $\frac{x^{a-1}(1-x)^{b-1}}{B(a, b)}$ on $[0, 1]$ (`0.0` outside `[0, 1]`).
- **Parameters**: `x: f64` (not `NaN`), `shape1: f64` (`> 0`, finite), `shape2: f64` (`> 0`, finite).
- **Returns**: `f64 >= 0.0` (may return `+Inf` at endpoints `0`/`1` if `shape < 1`).
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let d = bstats.distributions.dbeta(0.4, 2.0, 5.0)?`

##### 36. `pbeta`
- **Signature**: `pub fn pbeta(q: f64, shape1: f64, shape2: f64) -> f64 fails { StatsError }`
- **Description**: Lower CDF $I_q(\text{shape1}, \text{shape2})$ (`0.0` if $q \le 0$, `1.0` if $q \ge 1$).
- **Parameters**: `q: f64` (not `NaN`), `shape1: f64` (`> 0`, finite), `shape2: f64` (`> 0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let p = bstats.distributions.pbeta(0.4, 2.0, 5.0)?`

##### 37. `qbeta`
- **Signature**: `pub fn qbeta(p: f64, shape1: f64, shape2: f64) -> f64 fails { StatsError }`
- **Description**: Beta quantile via symmetry and bounded Newton-Raphson.
- **Parameters**: `p: f64` (`[0.0, 1.0]`), `shape1: f64` (`> 0`, finite), `shape2: f64` (`> 0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `OutOfRange`, `NonFinite`.
- **Example**: `let q = bstats.distributions.qbeta(0.95, 2.0, 5.0)?`

##### 38. `rbeta`
- **Signature**: `pub fn rbeta(n: u64, shape1: f64, shape2: f64, mut rng: Rng) -> Vec<f64> fails { StatsError }`
- **Description**: Generates `n` samples $\text{Beta}(a, b)$ using log-Gamma $1 / (1 + e^{\ln G_2 - \ln G_1})$, stable even for very small parameters ($< 1$).
- **Parameters**: `n: u64`, `shape1: f64` (`> 0`, finite), `shape2: f64` (`> 0`, finite), `mut rng: Rng`.
- **Returns**: `Vec<f64>` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let xs = bstats.distributions.rbeta(100, 2.0, 5.0, mut rng)?`

##### Continuous Uniform ($\text{min} < \text{max}$, both finite)

##### 39. `dunif`
- **Signature**: `pub fn dunif(x: f64, min: f64, max: f64) -> f64 fails { StatsError }`
- **Description**: Density $\frac{1}{\text{max} - \text{min}}$ if $x \in [\text{min}, \text{max}]$, or `0.0` outside.
- **Parameters**: `x: f64` (not `NaN`), `min: f64` (finite), `max: f64` (finite, `min < max`).
- **Returns**: `f64 >= 0.0`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let d = bstats.distributions.dunif(0.5, 0.0, 2.0)?`

##### 40. `punif`
- **Signature**: `pub fn punif(q: f64, min: f64, max: f64) -> f64 fails { StatsError }`
- **Description**: Uniform CDF on `[min, max]`.
- **Parameters**: `q: f64` (not `NaN`), `min: f64`, `max: f64` (finite, `min < max`).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let p = bstats.distributions.punif(0.5, 0.0, 2.0)?`

##### 41. `qunif`
- **Signature**: `pub fn qunif(p: f64, min: f64, max: f64) -> f64 fails { StatsError }`
- **Description**: Uniform quantile $\text{min} + p(\text{max} - \text{min})$.
- **Parameters**: `p: f64` (`[0.0, 1.0]`), `min: f64`, `max: f64` (finite, `min < max`).
- **Returns**: `f64` in `[min, max]`.
- **Errors**: `OutOfRange`, `NonFinite`.
- **Example**: `let q = bstats.distributions.qunif(0.25, -1.0, 3.0)?`

##### 42. `runif`
- **Signature**: `pub fn runif(n: u64, min: f64, max: f64, mut rng: Rng) -> Vec<f64> fails { StatsError }`
- **Description**: Generates `n` uniform samples in `[min, max)`.
- **Parameters**: `n: u64`, `min: f64`, `max: f64` (finite, `min < max`), `mut rng: Rng`.
- **Returns**: `Vec<f64>`.
- **Errors**: `NonFinite`, `OutOfRange`.
- **Example**: `let xs = bstats.distributions.runif(100, 0.0, 1.0, mut rng)?`

#### Discrete Distributions (`discrete.blood` — 8 functions)

##### Binomial ($\text{size}: \text{u64}$, $\text{prob} \in [0, 1]$)

##### 43. `dbinom`
- **Signature**: `pub fn dbinom(k: u64, size: u64, prob: f64) -> f64 fails { StatsError }`
- **Description**: Probability mass function $\binom{\text{size}}{k} p^k (1-p)^{\text{size}-k}$ evaluated with `bd0` + Loader's Stirling correction for $k \ge 15 \land \text{size}-k \ge 15$. Returns `0.0` if `k > size`.
- **Parameters**: `k: u64`, `size: u64`, `prob: f64` (`[0.0, 1.0]`).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `OutOfRange { param: "prob" }`.
- **Example**: `let pmf = bstats.distributions.dbinom(3, 10, 0.5)?`

##### 44. `pbinom`
- **Signature**: `pub fn pbinom(q: u64, size: u64, prob: f64) -> f64 fails { StatsError }`
- **Description**: CDF $P(X \le q) = I_{1-p}(\text{size}-q, q+1)$ (`1.0` if `q >= size` or `prob == 0.0`).
- **Parameters**: `q: u64`, `size: u64`, `prob: f64` (`[0.0, 1.0]`).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `OutOfRange { param: "prob" }`.
- **Example**: `let cdf = bstats.distributions.pbinom(5, 10, 0.5)?`

##### 45. `qbinom`
- **Signature**: `pub fn qbinom(p: f64, size: u64, prob: f64) -> u64 fails { StatsError }`
- **Description**: Smallest integer $q \in [0, \text{size}]$ such that $P(X \le q) \ge p$, using Cornish-Fisher expansion for bracketing and binary search.
- **Parameters**: `p: f64` (`[0.0, 1.0]`), `size: u64`, `prob: f64` (`[0.0, 1.0]`).
- **Returns**: `u64` in `[0, size]`.
- **Errors**: `OutOfRange` (`p` or `prob`).
- **Example**: `let k = bstats.distributions.qbinom(0.95, 20, 0.3)?`

##### 46. `rbinom`
- **Signature**: `pub fn rbinom(n: u64, size: u64, prob: f64, mut rng: Rng) -> Vec<u64> fails { StatsError }`
- **Description**: Generates `n` samples $\text{Binomial}(\text{size}, \text{prob})$ using geometric waiting times when $\text{size}\cdot\min(p, 1-p) < 10$ and Hörmann's BTRS algorithm in the large regime.
- **Parameters**: `n: u64`, `size: u64`, `prob: f64` (`[0.0, 1.0]`), `mut rng: Rng`.
- **Returns**: `Vec<u64>`.
- **Errors**: `OutOfRange { param: "prob" }`.
- **Example**: `let draws = bstats.distributions.rbinom(100, 20, 0.4, mut rng)?`

##### Poisson ($\lambda \ge 0$, finite)

##### 47. `dpois`
- **Signature**: `pub fn dpois(k: u64, lambda: f64) -> f64 fails { StatsError }`
- **Description**: Probability mass $\frac{\lambda^k e^{-\lambda}}{k!}$ evaluated in log space with `bd0` + Stirling for $k \ge 10$.
- **Parameters**: `k: u64`, `lambda: f64` (`>= 0.0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange { param: "lambda" }`.
- **Example**: `let pmf = bstats.distributions.dpois(4, 3.5)?`

##### 48. `ppois`
- **Signature**: `pub fn ppois(q: u64, lambda: f64) -> f64 fails { StatsError }`
- **Description**: CDF $P(X \le q) = Q(q+1, \lambda)$ (`1.0` if `lambda == 0.0`).
- **Parameters**: `q: u64`, `lambda: f64` (`>= 0.0`, finite).
- **Returns**: `f64` in `[0.0, 1.0]`.
- **Errors**: `NonFinite`, `OutOfRange { param: "lambda" }`.
- **Example**: `let cdf = bstats.distributions.ppois(4, 3.5)?`

##### 49. `qpois`
- **Signature**: `pub fn qpois(p: f64, lambda: f64) -> u64 fails { StatsError }`
- **Description**: Smallest integer $q \ge 0$ with $P(X \le q) \ge p$.
- **Parameters**: `p: f64` (**strictly in `[0.0, 1.0)`** — `p == 1.0` fails because the support is infinite); `lambda: f64` (`>= 0.0`, finite).
- **Returns**: `u64`.
- **Errors**: `OutOfRange { param: "p" }` if `p` is `NaN`, `< 0.0`, or `>= 1.0`; `NonFinite` / `OutOfRange` for `lambda`.
- **Example**: `let k = bstats.distributions.qpois(0.95, 3.5)?`

##### 50. `rpois`
- **Signature**: `pub fn rpois(n: u64, lambda: f64, mut rng: Rng) -> Vec<u64> fails { StatsError }`
- **Description**: Generates `n` Poisson samples via Knuth's method ($\lambda < 30$) or Hörmann's transformed rejection PTRS ($\lambda \ge 30$). For `lambda == 0.0` returns `n` zeros.
- **Parameters**: `n: u64`, `lambda: f64` (`>= 0.0`, finite), `mut rng: Rng`.
- **Returns**: `Vec<u64>`.
- **Errors**: `NonFinite`, `OutOfRange { param: "lambda" }`.
- **Example**: `let draws = bstats.distributions.rpois(100, 12.0, mut rng)?`

##### 51. `ptukey`
- **Signature**: `pub fn ptukey(q: f64, nmeans: f64, df: f64) -> f64 fails { StatsError }`
- **Description**: Cumulative distribution function of the Studentized Range distribution (matching R `stats::ptukey`).
- **Errors**: `NonFinite`, `OutOfRange`.

##### 52. `qtukey`
- **Signature**: `pub fn qtukey(p: f64, nmeans: f64, df: f64) -> f64 fails { StatsError }`
- **Description**: Quantile function of the Studentized Range distribution (matching R `stats::qtukey`), used by `tukey_hsd`.
- **Errors**: `OutOfRange`, `NonFinite`.

---

### 3.8 `bstats.tests`

- **Source files**: `src/tests/{types,normality,compare_tests,contingency,diagnostics,econometric_tests,inference_tests}.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`, `bstats.linalg`, `bstats.descriptive`, `bstats.distributions`.
- **Tolerances validated vs. R `stats`/`tseries`/`lmtest`/`car` and `scipy.stats.anderson`**: statistics `1e-7` (`1e-6` for `shapiro_wilk`), `p_value` `1e-5`.
- **Inventory summary**: 7 public types, 35 public functions.

#### Public Enums and Structs

1. **`pub enum Alternative`** (`@derive(Copy, Eq, Show)`)
   Direction of the alternative hypothesis: `TwoSided`, `Less`, `Greater`.
2. **`pub enum PAdjustMethod`** (`@derive(Copy, Eq, Show)`)
   Multiple-testing correction: `Bonferroni`, `Holm`, `BH`, `BY`, `None`.
3. **`pub struct TestResult`** (`@derive(Show)`)
   - `pub statistic: f64`: test statistic.
   - `pub p_value: f64`: p-value clamped to `[0.0, 1.0]`.
   - `pub df1: Option<f64>`: numerator degrees of freedom or single degrees-of-freedom parameter.
   - `pub df2: Option<f64>`: denominator degrees of freedom (in F tests such as ANOVA or Levene).
   - `pub estimate: Option<f64>`: point estimate (mean, mean difference, or conditional *odds ratio*).
   - `pub ci_lower: Option<f64>`: lower confidence interval bound (`t` tests).
   - `pub ci_upper: Option<f64>`: upper confidence interval bound (`t` tests).
   - `pub method: str`: descriptive name of the test executed.
4. **`pub struct DwBounds`**: `{ pub dl: f64, pub du: f64, pub n: u64, pub k: u64, pub alpha: f64 }`.
5. **`pub struct CusumResult`**: `{ pub recursive_residuals: Vec<f64>, pub cusum: Vec<f64>, pub upper_bound_5pct: Vec<f64>, pub lower_bound_5pct: Vec<f64>, pub statistic: f64, pub p_value: f64 }`.
6. **`pub struct TukeyPair`**: `{ pub group_i: u64, pub group_j: u64, pub diff: f64, pub ci_lower: f64, pub ci_upper: f64, pub p_adj: f64 }`.
7. **`pub struct TukeyHsdResult`**: `{ pub pairs: Vec<TukeyPair>, pub conf_level: f64, pub df_within: f64, pub mse: f64 }`.

#### Public Functions (`bstats.tests` — 35 functions)

##### 1. `shapiro_wilk`
- **Signature**: `pub fn shapiro_wilk(xs: [f64]) -> TestResult fails { StatsError }`
- **Description**: Shapiro-Wilk normality test using Royston's AS R94 algorithm (1995). Internally shifts/scales if the sample has a tiny range or large offset.
- **Parameters**: `xs: [f64]` — `3 <= len <= 5000`, finite, nonzero variance.
- **Returns**: `TestResult` with `statistic = W` in `(0, 1]` and `p_value`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 3`), `OutOfRange { param: "xs" }` (`n > 5000`), `ZeroVariance`.
- **Example**:
  ```blood
  let sw = bstats.tests.shapiro_wilk([2.1, 2.5, 1.9, 2.8, 2.3, 2.4])?
  ```

##### 2. `jarque_bera`
- **Signature**: `pub fn jarque_bera(xs: [f64]) -> TestResult fails { StatsError }`
- **Description**: Normality test based on skewness and excess kurtosis: $JB = \frac{n}{6}(S^2 + \frac{1}{4}K^2) \sim \chi^2_2$ (matches `tseries::jarque.bera.test`).
- **Parameters**: `xs: [f64]` — `len >= 2`, finite, nonzero variance.
- **Returns**: `TestResult` with `df1: .Some(2.0)`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`), `ZeroVariance`.
- **Example**:
  ```blood
  let jb = bstats.tests.jarque_bera(xs)?
  ```

##### 3. `ks_test_normal`
- **Signature**: `pub fn ks_test_normal(xs: [f64], mean: f64, sd: f64) -> TestResult fails { StatsError }`
- **Description**: One-sample Kolmogorov-Smirnov test against $\mathcal{N}(\text{mean}, \text{sd}^2)$. Uses the exact Marsaglia-Tsang-Wang (2003) distribution when `n < 100` with no ties; otherwise uses the asymptotic Kolmogorov series.
- **Parameters**: `xs: [f64]` (non-empty, finite); `mean: f64` (finite); `sd: f64` (`> 0.0`, finite).
- **Returns**: `TestResult` (`statistic = D`).
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "sd" }`.
- **Example**:
  ```blood
  let ks = bstats.tests.ks_test_normal(xs, 0.0, 1.0)?
  ```

##### 4. `ks_test_two_sample`
- **Signature**: `pub fn ks_test_two_sample(x: [f64], y: [f64]) -> TestResult fails { StatsError }`
- **Description**: Two-sample Kolmogorov-Smirnov test $D = \sup_t |F_x(t) - F_y(t)|$. Uses exact Kim-Jennrich (1970) dynamic programming when there are no ties and $n_x n_y < 10\,000$; otherwise uses the asymptotic approximation.
- **Parameters**: `x: [f64]`, `y: [f64]` — non-empty, finite.
- **Returns**: `TestResult` (`statistic = D`).
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let ks2 = bstats.tests.ks_test_two_sample(x, y)?
  ```

##### 5. `anderson_darling`
- **Signature**: `pub fn anderson_darling(xs: [f64]) -> TestResult fails { StatsError }`
- **Description**: Anderson-Darling normality test: `statistic` is the unadjusted $A^2$ (identical to `scipy.stats.anderson`) and `p_value` uses Stephens' (1986) corrected statistic $A^{*2} = A^2(1 + 0.75/n + 2.25/n^2)$ (identical to `nortest::ad.test`).
- **Parameters**: `xs: [f64]` — `len >= 2`, finite, nonzero variance.
- **Returns**: `TestResult`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`), `ZeroVariance`.
- **Example**:
  ```blood
  let ad = bstats.tests.anderson_darling(xs)?
  ```

##### 6. `t_test_one_sample`
- **Signature**: `pub fn t_test_one_sample(xs: [f64], mu: f64, alt: Alternative, conf_level: f64) -> TestResult fails { StatsError }`
- **Description**: One-sample Student's $t$-test for $H_0: \mu = \text{mu}$.
- **Parameters**: `xs: [f64]` (`len >= 2`, finite, nonzero variance); `mu: f64` (finite); `alt: Alternative`; `conf_level: f64` (`(0.0, 1.0)`, finite).
- **Returns**: `TestResult` with `df1 = n - 1`, `estimate = mean(xs)`, `ci_lower`, `ci_upper`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`), `OutOfRange` (`conf_level`), `ZeroVariance`.
- **Example**:
  ```blood
  let tt = bstats.tests.t_test_one_sample(xs, 0.0, .TwoSided, 0.95)?
  ```

##### 7. `t_test_two_sample`
- **Signature**: `pub fn t_test_two_sample(x: [f64], y: [f64], var_equal: bool, alt: Alternative, conf_level: f64) -> TestResult fails { StatsError }`
- **Description**: Two-sample independent $t$-test: Welch (`var_equal = false`, recommended default) or pooled variance (`var_equal = true`).
- **Parameters**: `x`, `y` (non-empty, finite; if `var_equal = false`, both must have `len >= 2`; if `var_equal = true`, `x.len() + y.len() >= 3`); `var_equal: bool`; `alt: Alternative`; `conf_level: f64` in `(0.0, 1.0)`.
- **Returns**: `TestResult` with `df1`, `estimate = mean(x) - mean(y)`, `ci_lower`, `ci_upper`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange` (`conf_level`), `ZeroVariance` (pooled variance or standard error equals 0).
- **Example**:
  ```blood
  let tt = bstats.tests.t_test_two_sample(g1, g2, false, .TwoSided, 0.95)?
  ```

##### 8. `t_test_paired`
- **Signature**: `pub fn t_test_paired(x: [f64], y: [f64], alt: Alternative, conf_level: f64) -> TestResult fails { StatsError }`
- **Description**: Paired $t$-test executing `t_test_one_sample(x - y, 0.0, alt, conf_level)`.
- **Parameters**: `x`, `y` (equal length `>= 2`, finite, non-constant differences); `alt: Alternative`; `conf_level: f64` in `(0.0, 1.0)`.
- **Returns**: `TestResult` with `method: "Paired t-test"`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange`, `ZeroVariance`.
- **Example**:
  ```blood
  let pt = bstats.tests.t_test_paired(antes, despues, .TwoSided, 0.95)?
  ```

##### 9. `anova_one_way`
- **Signature**: `pub fn anova_one_way(groups: [Vec<f64>]) -> TestResult fails { StatsError }`
- **Description**: One-way ANOVA assuming homoscedasticity (R `var.equal = TRUE`).
- **Parameters**: `groups: [Vec<f64>]` — at least 2 groups (`k >= 2`), each group non-empty and finite, total observations `N > k`, within-group sum of squares `ss_within > 0`.
- **Returns**: `TestResult` with `statistic = F`, `df1 = k - 1`, `df2 = N - k`.
- **Errors**: `InsufficientData` (`k < 2` or `total_n <= k`), `EmptyInput` (empty group), `ContainsNan`, `NonFinite`, `ZeroVariance`.
- **Example**:
  ```blood
  let av = bstats.tests.anova_one_way([g1, g2, g3])?
  ```

##### 10. `mann_whitney_u`
- **Signature**: `pub fn mann_whitney_u(x: [f64], y: [f64], alt: Alternative, exact: bool) -> TestResult fails { StatsError }`
- **Description**: Non-parametric Mann-Whitney / Wilcoxon rank-sum test returning $W = U_1$ (R `stats::wilcox.test` convention). If `exact = true`, there are no ties, and `n1 <= 25 && n2 <= 25`, computes the exact p-value via dynamic programming; otherwise uses the normal approximation with tie and continuity corrections.
- **Parameters**: `x`, `y` (non-empty, finite); `alt: Alternative`; `exact: bool`.
- **Returns**: `TestResult`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let mw = bstats.tests.mann_whitney_u(g1, g2, .TwoSided, true)?
  ```

##### 11. `wilcoxon_signed_rank`
- **Signature**: `pub fn wilcoxon_signed_rank(x: [f64], y: [f64], alt: Alternative, exact: bool) -> TestResult fails { StatsError }`
- **Description**: Paired Wilcoxon signed-rank test. Drops zero differences (like R `stats::wilcox.test(..., paired=TRUE)`). Uses exact DP when `exact && !has_ties && !has_zeros && n_nonzero <= 50`.
- **Parameters**: `x`, `y` (non-empty, equal length, finite, at least one nonzero difference); `alt: Alternative`; `exact: bool`.
- **Returns**: `TestResult` (`statistic = V`, sum of positive ranks).
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`, `InsufficientData` if all differences are `0.0`.
- **Example**:
  ```blood
  let wx = bstats.tests.wilcoxon_signed_rank(antes, despues, .TwoSided, true)?
  ```

##### 12. `kruskal_wallis`
- **Signature**: `pub fn kruskal_wallis(groups: [Vec<f64>]) -> TestResult fails { StatsError }`
- **Description**: Non-parametric Kruskal-Wallis test with exact tie correction ($H \sim \chi^2_{k-1}$).
- **Parameters**: `groups: [Vec<f64>]` — `k >= 2` non-empty finite groups; not all global values identical.
- **Returns**: `TestResult` with `df1 = k - 1`.
- **Errors**: `InsufficientData` (`k < 2`), `EmptyInput`, `ContainsNan`, `NonFinite`, `ZeroVariance` (all values equal).
- **Example**:
  ```blood
  let kw = bstats.tests.kruskal_wallis([g1, g2, g3])?
  ```

##### 13. `chisq_gof`
- **Signature**: `pub fn chisq_gof(observed: [f64], expected_probs: [f64]) -> TestResult fails { StatsError }`
- **Description**: Pearson $\chi^2$ goodness-of-fit test $\sum \frac{(O_i - E_i)^2}{E_i}$ with $E_i = (\sum O_j) p_i$.
- **Parameters**: `observed: [f64]` (non-empty, `>= 0.0`, sum `> 0.0`, finite); `expected_probs: [f64]` (equal length `>= 2`, all `> 0.0`, finite, sum within `1.0 ± 1e-6`).
- **Returns**: `TestResult` with `df1 = k - 1`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`, `InsufficientData` (`k < 2`), `OutOfRange`.
- **Example**:
  ```blood
  let gof = bstats.tests.chisq_gof([25.0, 30.0, 45.0], [0.25, 0.25, 0.50])?
  ```

##### 14. `chisq_independence`
- **Signature**: `pub fn chisq_independence(table: Matrix, yates: bool) -> TestResult fails { StatsError }`
- **Description**: $\chi^2$ test of independence on an `r x c` contingency table with optional Yates continuity correction when `r == 2 && c == 2`.
- **Parameters**: `table: Matrix` (`rows >= 2 && cols >= 2`, finite, all entries `>= 0.0`, total sum `> 0`, every row and column sum `> 0`); `yates: bool`.
- **Returns**: `TestResult` with `df1 = (r - 1) * (c - 1)`.
- **Errors**: `EmptyInput`, `OutOfRange` (dimensions `< 2`, negatives, zero row/column or table), `ContainsNan`, `NonFinite`.
- **Example**:
  ```blood
  let d: Vec<f64> = [12.0, 5.0, 4.0, 14.0]
  let tbl = bstats.core.Matrix.from_vec(2, 2, move d)?
  let chi = bstats.tests.chisq_independence(tbl, true)?
  ```

##### 15. `fisher_exact`
- **Signature**: `pub fn fisher_exact(a: u64, b: u64, c: u64, d: u64, alt: Alternative) -> TestResult fails { StatsError }`
- **Description**: Fisher's exact test in log space (`lgamma`) for a $2 \times 2$ table `[[a, b], [c, d]]`. Also computes the conditional MLE *odds ratio* estimator (equating the non-central hypergeometric mean to `a`, like R `stats::fisher.test`).
- **Parameters**: `a, b, c, d: u64` (with `a + b + c + d >= 1`); `alt: Alternative`.
- **Returns**: `TestResult` with `statistic = odds_ratio` and `estimate = .Some(odds_ratio)` (`0.0` or `+Inf` at marginal extremes).
- **Errors**: `InsufficientData` if `a + b + c + d == 0`.
- **Example**:
  ```blood
  let fe = bstats.tests.fisher_exact(8, 2, 1, 9, .TwoSided)?
  ```

##### 16. `levene_test`
- **Signature**: `pub fn levene_test(groups: [Vec<f64>], use_median: bool) -> TestResult fails { StatsError }`
- **Description**: Homoscedasticity test of Levene (`use_median = false`, center = mean) or Brown-Forsythe (`use_median = true`, center = median, default in `car::leveneTest`).
- **Parameters**: `groups: [Vec<f64>]` (`k >= 2` non-empty finite groups, `total_n > k`, nonzero within-group deviations); `use_median: bool`.
- **Returns**: `TestResult` with `df1 = k - 1`, `df2 = N - k`.
- **Errors**: `InsufficientData`, `EmptyInput`, `ContainsNan`, `NonFinite`, `ZeroVariance`.
- **Example**:
  ```blood
  let lev = bstats.tests.levene_test([g1, g2], true)?
  ```

##### 17. `bartlett_test`
- **Signature**: `pub fn bartlett_test(groups: [Vec<f64>]) -> TestResult fails { StatsError }`
- **Description**: Bartlett test for homogeneity of variances under normality (`stats::bartlett.test`).
- **Parameters**: `groups: [Vec<f64>]` — `k >= 2` groups, each with `len >= 2`, finite, and strictly positive variance.
- **Returns**: `TestResult` with `df1 = k - 1`.
- **Errors**: `InsufficientData` (`k < 2` or any group `< 2`), `EmptyInput`, `ContainsNan`, `NonFinite`, `ZeroVariance`.
- **Example**:
  ```blood
  let bt = bstats.tests.bartlett_test([g1, g2])?
  ```

##### 18. `breusch_pagan`
- **Signature**: `pub fn breusch_pagan(x: Matrix, residuals: [f64], studentize: bool) -> TestResult fails { StatsError }`
- **Description**: Breusch-Pagan heteroscedasticity test (`studentize = false`) or Koenker's studentized version (`studentize = true`, default in `lmtest::bptest`). If `x` lacks a column of ones, prepends one automatically.
- **Parameters**: `x: Matrix` (`rows >= 3`, `cols >= 1`, or `>= 2` if it already includes an intercept; rank `>= 2`; finite); `residuals: [f64]` (`len == x.rows`, finite, not all zero); `studentize: bool`.
- **Returns**: `TestResult` with `df1 = rank - 1`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 3` or `n < z.cols`), `OutOfRange`, `ZeroVariance`, `SingularMatrix`.
- **Example**:
  ```blood
  let bp = bstats.tests.breusch_pagan(x_mat, ols_res.residuals, true)?
  ```

##### 19. `durbin_watson`
- **Signature**: `pub fn durbin_watson(x: Matrix, residuals: [f64], alt: Alternative) -> TestResult fails { StatsError }`
- **Description**: Durbin-Watson statistic $DW = \frac{\sum_{t=1}^{n-1}(e_t - e_{t-1})^2}{\sum_{t=0}^{n-1}e_t^2}$ with **exact Imhof (1961) p-value** via eigenvalues of $MAM$ for `n < 100` and the `lmtest::dwtest` normal approximation for `n >= 100`. Note: `.Greater` tests positive autocorrelation ($\rho > 0$, low $DW$ values) and `.Less` tests negative autocorrelation ($\rho < 0$).
- **Parameters**: `x: Matrix` (`rows >= 3`, `rows > cols`, finite, invertible $X^TX$ for `n >= 100`); `residuals: [f64]` (`len == x.rows`, finite, not all zero); `alt: Alternative`.
- **Returns**: `TestResult` (`statistic = DW`).
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `InsufficientData`, `ZeroVariance`, `SingularMatrix` (if `n >= 100` and $X^T X$ is singular).
- **Example**:
  ```blood
  let dw = bstats.tests.durbin_watson(x_mat, ols_res.residuals, .Greater)?
  ```

##### 20. `durbin_watson_bounds`
- **Signature**: `pub fn durbin_watson_bounds(n: u64, k: u64, alpha: f64) -> DwBounds fails { StatsError }`
- **Description**: Exact Savin-White lower (`dl`) and upper (`du`) Durbin-Watson critical bounds via bisection inversion of Imhof's CDF on the theoretical eigenvalues $\lambda_j = 2(1 - \cos(\pi j / n))$. `k` excludes the intercept column.
- **Parameters**: `n: u64` (`n > k + 2`); `k: u64` (`>= 1`); `alpha: f64` (`0.0 < alpha < 1.0`).
- **Returns**: `DwBounds { dl, du, n, k, alpha }`.
- **Errors**: `OutOfRange` (`k`, `alpha`), `InsufficientData`.
- **Example**:
  ```blood
  let bounds = bstats.tests.durbin_watson_bounds(49, 3, 0.05)?
  ```

##### 21. `white_test`
- **Signature**: `pub fn white_test(x: Matrix, residuals: [f64], include_cross_products: bool) -> TestResult fails { StatsError }`
- **Description**: White's heteroscedasticity test using levels, squares, and optionally cross-products. Constant columns in `x` are filtered out automatically before building the auxiliary design matrix.
- **Parameters**: `x: Matrix` (`rows >= 3`, at least one non-constant column, finite); `residuals: [f64]` (`len == x.rows`, finite, not all zero); `include_cross_products: bool`.
- **Returns**: `TestResult` matching studentized `lmtest::bptest` on the auxiliary matrix.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange`, `ZeroVariance`, `SingularMatrix`.
- **Example**:
  ```blood
  let wt = bstats.tests.white_test(x_mat, ols_res.residuals, true)?
  ```

##### 22–35. Additional Econometric Diagnostics, Inference & Post-Hoc Functions
- `pub fn breusch_godfrey(x: Matrix, residuals: [f64], order: u64, add_intercept: bool) -> TestResult fails { StatsError }` — Breusch-Godfrey LM test for higher-order serial correlation.
- `pub fn reset_test(x: Matrix, y: [f64], max_power: u64, add_intercept: bool) -> TestResult fails { StatsError }` — Ramsey RESET test for functional form misspecification.
- `pub fn arch_lm_test(residuals: [f64], lags: u64) -> TestResult fails { StatsError }` — Engle's ARCH-LM test for conditional heteroscedasticity.
- `pub fn goldfeld_quandt(x: Matrix, y: [f64], fraction: f64, add_intercept: bool, alt: Alternative) -> TestResult fails { StatsError }` — Goldfeld-Quandt variance-ratio test across split subsamples.
- `pub fn chow_test(x: Matrix, y: [f64], split_index: u64, add_intercept: bool) -> TestResult fails { StatsError }` — Chow structural break F-test at `split_index`.
- `pub fn cusum_test(x: Matrix, y: [f64], add_intercept: bool) -> CusumResult fails { StatsError }` — Brown-Durbin-Evans CUSUM test on recursive OLS residuals.
- `pub fn cor_test(x: [f64], y: [f64], method: CorMethod, alt: Alternative, conf_level: f64) -> TestResult fails { StatsError }` — Correlation significance test (Pearson, Spearman, Kendall) with Fisher-z CI for Pearson.
- `pub fn var_test(x: [f64], y: [f64], ratio: f64, alt: Alternative, conf_level: f64) -> TestResult fails { StatsError }` — Two-sample F-test for variance ratio.
- `pub fn p_adjust(p_values: [f64], method: PAdjustMethod) -> Vec<f64> fails { StatsError }` — Multiple-comparison p-value adjustment (`Bonferroni`, `Holm`, `BH`, `BY`, `None`).
- `pub fn prop_test_one(successes: u64, trials: u64, p0: f64, alt: Alternative, conf_level: f64, correct: bool) -> TestResult fails { StatsError }` — One-sample proportion score/chi-square test with Wilson CI.
- `pub fn prop_test_two(x1: u64, n1: u64, x2: u64, n2: u64, alt: Alternative, conf_level: f64, correct: bool) -> TestResult fails { StatsError }` — Two-sample proportion test with optional Yates correction.
- `pub fn binom_test(successes: u64, trials: u64, p0: f64, alt: Alternative, conf_level: f64) -> TestResult fails { StatsError }` — Exact binomial test with Clopper-Pearson CI.
- `pub fn mcnemar_test(a: u64, b: u64, c: u64, d: u64, correct: bool) -> TestResult fails { StatsError }` — McNemar's paired 2x2 symmetry test.
- `pub fn tukey_hsd(groups: [Vec<f64>], conf_level: f64) -> TukeyHsdResult fails { StatsError }` — Tukey's Honest Significant Difference pairwise post-hoc intervals and adjusted p-values.

---

### 3.9 `bstats.timeseries`

- **Source files**: `src/timeseries/{ops,decompose,stationarity,smoothing,arima,arimax_auto,econometrics_ts,var_johansen,garch}.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`, `bstats.linalg`, `bstats.optim`, `bstats.metrics`, `bstats.descriptive`, `bstats.distributions`, `bstats.tests`.
- **Tolerances validated vs. R `stats`/`forecast`/`tseries` and Python QML**: `1e-10` in ops/ACF/PACF/smoothing; `1e-8` in `decompose_classical`; `1e-6` in `stl`, `adf_test`; `1e-7` in `kpss_test`, `ljung_box`; `5e-3` in ARIMA/GARCH parameters, `2e-2` in SARIMA/GARCH loglik.
- **Inventory summary**: 22 public types, 43 public functions.

#### Public Enums and Structs

1. **`pub enum DecomposeType`** (`@derive(Copy, Eq, Show)`): `Additive`, `Multiplicative`.
2. **`pub enum KpssNull`** (`@derive(Copy, Eq, Show)`): `Level`, `Trend`.
3. **`pub enum AdfType`** (`@derive(Copy, Eq, Show)`): `None`, `Drift`, `Trend`.
4. **`pub enum PpType`** (`@derive(Copy, Eq, Show)`): `ZAlpha`, `ZTAlpha`.
5. **`pub enum JohansenDet`** (`@derive(Copy, Eq, Show)`): `None`, `Const`, `Trend`.
6. **`pub struct DecomposeResult`** (`@derive(Show)`):
   `{ pub observed: Vec<f64>, pub trend: Vec<f64>, pub seasonal: Vec<f64>, pub remainder: Vec<f64>, pub period: u64, pub kind: DecomposeType }`
7. **`pub struct CcfResult`** (`@derive(Show)`): `{ pub lags: Vec<i64>, pub values: Vec<f64> }`.
8. **`pub struct SmoothingForecast`** (`@derive(Show)`):
   `{ pub fitted: Vec<f64>, pub residuals: Vec<f64>, pub mean: Vec<f64>, pub lower_80: Vec<f64>, pub upper_80: Vec<f64>, pub lower_95: Vec<f64>, pub upper_95: Vec<f64>, pub alpha: f64, pub beta: Option<f64>, pub gamma: Option<f64>, pub sigma: f64, pub aic: f64 }`
9. **`pub struct ArimaOrder`** (`@derive(Copy, Eq, Show)`): `{ pub p: u64, pub d: u64, pub q: u64 }`.
10. **`pub struct SeasonalOrder`** (`@derive(Copy, Eq, Show)`): `{ pub p: u64, pub d: u64, pub q: u64, pub period: u64 }`.
11. **`pub struct ArimaModel`** (`@derive(Show)`):
    `{ pub order: ArimaOrder, pub seasonal: SeasonalOrder, pub ar: Vec<f64>, pub ma: Vec<f64>, pub sar: Vec<f64>, pub sma: Vec<f64>, pub intercept: f64, pub include_mean: bool, pub sigma2: f64, pub loglik: f64, pub aic: f64, pub aicc: f64, pub bic: f64, pub se: Vec<f64>, pub residuals: Vec<f64>, pub fitted: Vec<f64>, pub x_orig: Vec<f64>, pub n_used: u64 }`
12. **`pub struct ArimaForecast`** (`@derive(Show)`):
    `{ pub mean: Vec<f64>, pub se: Vec<f64>, pub levels: Vec<f64>, pub lower: Vec<Vec<f64>>, pub upper: Vec<Vec<f64>> }`
13. **`pub struct ArimaxModel`**: `{ pub arima: ArimaModel, pub xreg_coefs: Vec<f64>, pub xreg_orig: Matrix, pub y_orig: Vec<f64> }`.
14. **`pub struct AutoArimaConfig`**: `{ pub max_p: u64 = 5, pub max_q: u64 = 5, pub max_d: u64 = 2, pub max_sp: u64 = 2, pub max_sq: u64 = 2, pub max_sd: u64 = 1, pub period: u64 = 1, pub max_order: u64 = 5, pub stepwise: bool = true, pub allow_drift: bool = true }`.
14b. **`pub enum MannKendallTrend`**: `Increasing`, `Decreasing`, `NoTrend`.
14c. **`pub struct MannKendallResult`**: `{ pub s: i64, pub var_s: f64, pub z: f64, pub p_value: f64, pub tau: f64, pub trend: MannKendallTrend }`.
15. **`pub struct EngleGrangerOptions`**: `{ pub demean: bool = true, pub lshort: bool = true, pub adf_lag: Option<u64> = .None }`.
16. **`pub struct EngleGrangerResult`**: `{ pub statistic: f64, pub p_value: f64, pub adf_stat: f64, pub adf_lag: u64, pub truncation_lag: u64, pub coint_coefficients: Vec<f64>, pub residuals: Vec<f64> }`.
17. **`pub struct VarModel`**: `{ pub lags: u64, pub k: u64, pub n_eff: u64, pub include_const: bool, pub a_mats: Vec<Matrix>, pub intercept: Vec<f64>, pub sigma: Matrix, pub sigma_mle: Matrix, pub residuals: Matrix, pub fitted: Matrix, pub aic: f64, pub bic: f64, pub hq: f64, pub is_stable: bool, pub y_tail: Matrix }`.
18. **`pub struct IrfResult`**: `{ pub horizon: u64, pub k: u64, pub orthogonalized: bool, pub responses: Vec<Matrix> }`.
19. **`pub struct FevdResult`**: `{ pub horizon: u64, pub k: u64, pub decomp: Vec<Matrix> }`.
20. **`pub struct JohansenResult`**: `{ pub k: u64, pub lags: u64, pub det: JohansenDet, pub eigenvalues: Vec<f64>, pub eigenvectors: Matrix, pub trace_stats: Vec<f64>, pub max_eigen_stats: Vec<f64>, pub trace_crit_10: Vec<f64>, pub trace_crit_5: Vec<f64>, pub trace_crit_1: Vec<f64>, pub max_eigen_crit_10: Vec<f64>, pub max_eigen_crit_5: Vec<f64>, pub max_eigen_crit_1: Vec<f64> }`.
21. **`pub struct GarchModel`** (`@derive(Show)`):
    `{ pub p: u64, pub q: u64, pub mean: f64, pub omega: f64, pub alpha: Vec<f64>, pub beta: Vec<f64>, pub loglik: f64, pub aic: f64, pub bic: f64, pub sigma_t: Vec<f64>, pub residuals: Vec<f64>, pub std_residuals: Vec<f64>, pub se: Vec<f64> }`
22. **`pub struct GarchForecast`** (`@derive(Show)`):
    `{ pub mean: Vec<f64>, pub variance: Vec<f64>, pub volatility: Vec<f64>, pub lower_95: Vec<f64>, pub upper_95: Vec<f64> }`

#### Public Functions (`bstats.timeseries` — 43 functions)

##### 1. `diff`
- **Signature**: `pub fn diff(x: [f64], lag: u64, differences: u64) -> Vec<f64> fails { StatsError }`
- **Description**: Iterated differencing `differences` times with lag `lag` ($x_t - x_{t-\text{lag}}$). If `differences == 0` returns a copy of `x`; if `x.len() <= lag` at any step returns `[]`.
- **Parameters**: `x: [f64]` (finite, non-empty if `differences >= 1`); `lag: u64` (`>= 1`); `differences: u64`.
- **Returns**: `Vec<f64>` of length $\max(0, n - \text{lag}\cdot\text{differences})$.
- **Errors**: `ContainsNan`, `NonFinite`, `OutOfRange { param: "lag" }`, `EmptyInput` (if `differences >= 1 && x.len() == 0`).
- **Example**: `let d1 = bstats.timeseries.diff([10.0, 12.0, 15.0], 1, 1)?`

##### 2. `sma`
- **Signature**: `pub fn sma(x: [f64], window: u64) -> Vec<f64> fails { StatsError }`
- **Description**: Simple moving average of length `x.len()`, padding the first `window - 1` indices with `std.f64.NAN`.
- **Parameters**: `x: [f64]` (`len >= window`, finite); `window: u64` (`>= 1`).
- **Returns**: `Vec<f64>` of length `x.len()`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "window" }`, `InsufficientData`.
- **Example**: `let m = bstats.timeseries.sma([1.0, 2.0, 3.0, 4.0], 2)?`

##### 3. `sma_valid`
- **Signature**: `pub fn sma_valid(x: [f64], window: u64) -> Vec<f64> fails { StatsError }`
- **Description**: Simple moving average without leading `NaN`s, returning only the `x.len() - window + 1` complete windows.
- **Parameters**: `x: [f64]` (`len >= window`, finite); `window: u64` (`>= 1`).
- **Returns**: `Vec<f64>` of length `x.len() - window + 1`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "window" }`, `InsufficientData`.
- **Example**: `let m = bstats.timeseries.sma_valid([1.0, 2.0, 3.0, 4.0], 2)?`

##### 4. `ema`
- **Signature**: `pub fn ema(x: [f64], window: u64) -> Vec<f64> fails { StatsError }`
- **Description**: Exponential moving average with $\alpha = \frac{2}{\text{window} + 1}$, seeded with the SMA of the first `window` points and `window - 1` leading `NaN`s.
- **Parameters**: `x: [f64]` (`len >= window`, finite); `window: u64` (`>= 1`).
- **Returns**: `Vec<f64>` of length `x.len()`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "window" }`, `InsufficientData`.
- **Example**: `let e = bstats.timeseries.ema([1.0, 2.0, 3.0, 4.0, 5.0], 3)?`

##### 5. `ema_alpha`
- **Signature**: `pub fn ema_alpha(x: [f64], alpha: f64) -> Vec<f64> fails { StatsError }`
- **Description**: Recursive exponential moving average $y_t = \alpha x_t + (1-\alpha) y_{t-1}$ with $y_0 = x_0$.
- **Parameters**: `x: [f64]` (non-empty, finite); `alpha: f64` (finite in `(0.0, 1.0]`).
- **Returns**: `Vec<f64>` of length `x.len()`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "alpha" }`.
- **Example**: `let e = bstats.timeseries.ema_alpha([10.0, 12.0, 11.0], 0.3)?`

##### 6. `wma`
- **Signature**: `pub fn wma(x: [f64], weights: [f64]) -> Vec<f64> fails { StatsError }`
- **Description**: Weighted moving average $\frac{\sum_{j=0}^{w-1} w_j x_{t-w+1+j}}{\sum w_j}$ with `weights.len() - 1` leading `NaN`s.
- **Parameters**: `x: [f64]` (`len >= weights.len()`, finite); `weights: [f64]` (non-empty, finite, all `>= 0.0`, sum `> 0.0`).
- **Returns**: `Vec<f64>` of length `x.len()`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange { param: "weights" }`.
- **Example**: `let w = bstats.timeseries.wma([1.0, 2.0, 3.0, 4.0], [1.0, 2.0, 3.0])?`

##### 7. `acf`
- **Signature**: `pub fn acf(x: [f64], max_lag: u64) -> Vec<f64> fails { StatsError }`
- **Description**: Sample autocorrelation function for lags `0..=max_lag` (`out[0] == 1.0`).
- **Parameters**: `x: [f64]` (`len >= 2`, finite, nonzero variance); `max_lag: u64` (`< x.len()`).
- **Returns**: `Vec<f64>` of length `max_lag + 1`.
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`), `OutOfRange { param: "max_lag" }`, `ZeroVariance`.
- **Example**: `let r = bstats.timeseries.acf(ts, 12)?`

##### 8. `pacf`
- **Signature**: `pub fn pacf(x: [f64], max_lag: u64) -> Vec<f64> fails { StatsError }`
- **Description**: Partial autocorrelation for lags `1..=max_lag` via Durbin-Levinson recursion (equivalent to R `stats::pacf`).
- **Parameters**: `x: [f64]` (`len >= 2`, finite, nonzero variance); `max_lag: u64` (`1 <= max_lag < x.len()`).
- **Returns**: `Vec<f64>` of length `max_lag` (lags 1 to `max_lag`).
- **Errors**: `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange { param: "max_lag" }`, `ZeroVariance`.
- **Example**: `let pr = bstats.timeseries.pacf(ts, 6)?`

##### 9. `decompose_classical`
- **Signature**: `pub fn decompose_classical(x: [f64], period: u64, kind: DecomposeType) -> DecomposeResult fails { StatsError }`
- **Description**: Classical seasonal decomposition via centered moving averages (`2 x period` if `period` is even), equivalent to R `stats::decompose`. Edges of `trend` and `remainder` contain `NaN`.
- **Parameters**: `x: [f64]` (`len >= 2 * period`, finite; strictly `> 0.0` if `kind == .Multiplicative`); `period: u64` (`>= 2`); `kind: DecomposeType`.
- **Returns**: `DecomposeResult`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange` (`period < 2` or values `<= 0` for multiplicative), `InsufficientData`, `ZeroVariance`.
- **Example**: `let dec = bstats.timeseries.decompose_classical(ts, 12, .Additive)?`

##### 10. `stl`
- **Signature**: `pub fn stl(x: [f64], period: u64, s_window: u64, t_window: Option<u64>, robust: bool) -> DecomposeResult fails { StatsError }`
- **Description**: Seasonal-Trend decomposition based on Loess (Cleveland et al., 1990), equivalent to R `stats::stl` (`15` outer iterations with bisquare weights when `robust = true`). Automatically bumps even windows to the next odd integer.
- **Parameters**: `x: [f64]` (`len >= 2 * period`, finite); `period: u64` (`>= 2`); `s_window: u64` (`>= 3`); `t_window: Option<u64>` (if `.Some(w)`, `w >= 3`; if `.None`, uses Cleveland's standard formula); `robust: bool`.
- **Returns**: `DecomposeResult` with `kind: .Additive` and **no `NaN`s** in any component.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange` (`period < 2`, `s_window < 3`, `t_window < 3`), `InsufficientData`.
- **Example**: `let dec = bstats.timeseries.stl(ts, 12, 7, .None, true)?`

##### 11. `adf_test`
- **Signature**: `pub fn adf_test(x: [f64], max_lag: Option<u64>) -> TestResult fails { StatsError }`
- **Description**: Augmented Dickey-Fuller test with constant and deterministic trend ($H_0$: unit root / non-stationary), interpolating p-values from MacKinnon's table like `tseries::adf.test`. If `max_lag` is `.None`, uses $\lfloor(n-1)^{1/3}\rfloor$.
- **Parameters**: `x: [f64]` (finite, `len >= max(5, 2*k + 5)` where `k` is the lag, with nonzero residuals); `max_lag: Option<u64>`.
- **Returns**: `TestResult` with `df1 = .Some(k)`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData`, `SingularMatrix`, `ZeroVariance`.
- **Example**: `let adf = bstats.timeseries.adf_test(ts, .None)?`

##### 12. `kpss_test`
- **Signature**: `pub fn kpss_test(x: [f64], null_type: KpssNull, lshort: bool) -> TestResult fails { StatsError }`
- **Description**: KPSS test ($H_0$: level `.Level` or trend `.Trend` stationarity) with Bartlett long-run variance estimator (`lshort = true`: $4(n/100)^{1/4}$; `false`: $12(n/100)^{1/4}$), identical to `tseries::kpss.test`.
- **Parameters**: `x: [f64]` (finite; `len >= 2` for `.Level`, `>= 3` for `.Trend`; residual variance $> 0$); `null_type: KpssNull`; `lshort: bool`.
- **Returns**: `TestResult` with `df1 = .Some(lag)`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData`, `ZeroVariance`.
- **Example**: `let kp = bstats.timeseries.kpss_test(ts, .Level, true)?`

##### 12b. `mann_kendall` / `mann_kendall_with`
- **Signatures**: `pub fn mann_kendall(x: [f64]) -> MannKendallResult fails { StatsError }`, `pub fn mann_kendall_with(x: [f64], alpha: f64) -> MannKendallResult fails { StatsError }`
- **Description**: Non-parametric monotonic trend test with exact tie-adjusted variance `var_s`, continuity-corrected `z`, two-sided normal `p_value`, and Kendall's `tau`.
- **Example**: `let mk = bstats.timeseries.mann_kendall(ts)?`

##### 13. `ljung_box`
- **Signature**: `pub fn ljung_box(x: [f64], lag: u64, fitdf: u64) -> TestResult fails { StatsError }`
- **Description**: Ljung-Box white-noise test $Q = n(n+2)\sum_{k=1}^{\text{lag}} \frac{r_k^2}{n - k} \sim \chi^2_{\text{lag}-\text{fitdf}}$.
- **Parameters**: `x: [f64]` (`len >= 2`, finite, non-constant); `lag: u64` (`1 <= lag < x.len()`); `fitdf: u64` (`fitdf < lag`).
- **Returns**: `TestResult` with `df1 = .Some(lag - fitdf)`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange` (`lag`, `fitdf`), `ZeroVariance`.
- **Example**: `let lb = bstats.timeseries.ljung_box(resid, 10, 2)?`

##### 14. `ses`
- **Signature**: `pub fn ses(x: [f64], h: u64, alpha: Option<f64>) -> SmoothingForecast fails { StatsError }`
- **Description**: Simple exponential smoothing (ETS(A,N,N)) estimating $l_0$ and $\alpha$ via joint Nelder-Mead + BFGS optimization (when `alpha` is `.None`) and forecasting `h` steps with 80% and 95% intervals.
- **Parameters**: `x: [f64]` (`len >= 2`, finite); `h: u64` (`>= 1`); `alpha: Option<f64>` (if `.Some(a)`, finite in `(0.0, 1.0]`).
- **Returns**: `SmoothingForecast`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`), `OutOfRange` (`h`, `alpha`).
- **Example**: `let fc = bstats.timeseries.ses(ts, 6, .None)?`

##### 15. `holt`
- **Signature**: `pub fn holt(x: [f64], h: u64, damped: bool, alpha: Option<f64>, beta: Option<f64>) -> SmoothingForecast fails { StatsError }`
- **Description**: Holt linear trend method (with damping $\phi \in [0.80, 0.98]$ when `damped = true`).
- **Parameters**: `x: [f64]` (`len >= 3`, finite); `h: u64` (`>= 1`); `damped: bool`; `alpha: Option<f64>` (`(0.0, 1.0]`); `beta: Option<f64>` (`[0.0, 1.0]`).
- **Returns**: `SmoothingForecast`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 3`), `OutOfRange` (`h`, `alpha`, `beta`).
- **Example**: `let fc = bstats.timeseries.holt(ts, 12, true, .None, .None)?`

##### 16. `holt_winters`
- **Signature**: `pub fn holt_winters(x: [f64], period: u64, h: u64, kind: DecomposeType) -> SmoothingForecast fails { StatsError }`
- **Description**: Triple seasonal Holt-Winters smoothing (additive or multiplicative) initialized by classical decomposition of the first `2 * period` points and optimized over $(\alpha, \beta, \gamma)$.
- **Parameters**: `x: [f64]` (`len >= 2 * period`, finite; strictly `> 0.0` if `kind == .Multiplicative`); `period: u64` (`>= 2`); `h: u64` (`>= 1`); `kind: DecomposeType`.
- **Returns**: `SmoothingForecast`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange` (`period`, `h`, values `<= 0` for multiplicative), `InsufficientData`, `ConvergenceFailed`.
- **Example**: `let fc = bstats.timeseries.holt_winters(ts, 12, 12, .Additive)?`

##### 17. `arima_fit`
- **Signature**: `pub fn arima_fit(x: [f64], order: ArimaOrder, include_mean: bool) -> ArimaModel fails { StatsError }`
- **Description**: Fits an $\text{ARIMA}(p, d, q)$ model by exact Gaussian state-space likelihood (Gardner-Harvey-Phillips Kalman filter + Lyapunov doubling) with Yule-Walker/CSS initialization and Nelder-Mead → BFGS refinement. Delegates to `sarima_fit` with seasonal part `(0,0,0)[1]`.
- **Parameters**: `x: [f64]` (non-empty, finite; differenced length `n_used >= max(k_aic + 2, p + q + 2)`, differenced series non-constant); `order: ArimaOrder`; `include_mean: bool` (mean is only estimated when `d == 0`).
- **Returns**: `ArimaModel`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData`, `ZeroVariance`, `ConvergenceFailed`.
- **Example**: `let m = bstats.timeseries.arima_fit(ts, bstats.timeseries.ArimaOrder { p: 1, d: 1, q: 1 }, false)?`

##### 18. `sarima_fit`
- **Signature**: `pub fn sarima_fit(x: [f64], order: ArimaOrder, seasonal: SeasonalOrder, include_mean: bool) -> ArimaModel fails { StatsError }`
- **Description**: Fits a full seasonal $\text{SARIMA}(p,d,q)(P,D,Q)_s$ model by exact maximum likelihood with Kalman filter, maintaining causality and invertibility via PACF-tanh transformation.
- **Parameters**: `x: [f64]` (non-empty, finite, sufficient differenced length and nonzero variance); `order: ArimaOrder`; `seasonal: SeasonalOrder` (if `p > 0 || d > 0 || q > 0`, requires `period >= 2`); `include_mean: bool` (active only when `order.d + seasonal.d == 0`).
- **Returns**: `ArimaModel`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "seasonal.period" }`, `InsufficientData`, `ZeroVariance`, `ConvergenceFailed`.
- **Example**:
  ```blood
  let m = bstats.timeseries.sarima_fit(
      ts,
      bstats.timeseries.ArimaOrder { p: 1, d: 1, q: 0 },
      bstats.timeseries.SeasonalOrder { p: 1, d: 0, q: 0, period: 12 },
      false,
  )?
  ```

##### 19. `arima_forecast`
- **Signature**: `pub fn arima_forecast(model: ArimaModel, h: u64, levels: [f64]) -> ArimaForecast fails { StatsError }`
- **Description**: Forecasts `h` steps ahead by inverting regular and seasonal differences and computing multi-step standard errors from the $\psi_j$ weights of the $\text{MA}(\infty)$ representation.
- **Parameters**: `model: ArimaModel`; `h: u64` (`>= 1`); `levels: [f64]` (non-empty, finite, each level in `(0.0, 100.0)` — e.g., `[80.0, 95.0]`).
- **Returns**: `ArimaForecast`.
- **Errors**: `OutOfRange` (`h`, `levels`), `EmptyInput` (`levels`), `ContainsNan`, `NonFinite`.
- **Example**: `let fc = bstats.timeseries.arima_forecast(m, 12, [80.0, 95.0])?`

##### 20. `garch_fit`
- **Signature**: `pub fn garch_fit(x: [f64], p: u64, q: u64, demean: bool) -> GarchModel fails { StatsError }`
- **Description**: Estimates a $\text{GARCH}(p, q)$ volatility model ($\sigma_t^2 = \omega + \sum_{i=1}^q \alpha_i \varepsilon_{t-i}^2 + \sum_{j=1}^p \beta_j \sigma_{t-j}^2$) by multi-start Gaussian quasi-maximum likelihood (QML), ensuring $\omega > 0$, $\alpha_i, \beta_j \ge 0$, and stationarity $\sum \alpha_i + \sum \beta_j < 1$. Supports `p = 0` ($\text{ARCH}(q)$).
- **Parameters**: `x: [f64]` (`len >= p + q + 5`, finite, residual variance $> 0$); `p: u64` (`>= 0`); `q: u64` (`>= 1`); `demean: bool` (if `true`, subtracts sample mean before fitting).
- **Returns**: `GarchModel`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "q" }`, `InsufficientData`, `ZeroVariance`, `ConvergenceFailed`.
- **Example**: `let gm = bstats.timeseries.garch_fit(retornos, 1, 1, true)?`

##### 21. `garch_forecast`
- **Signature**: `pub fn garch_forecast(model: GarchModel, h: u64) -> GarchForecast fails { StatsError }`
- **Description**: Forecasts conditional variance $h$ steps ahead, volatility $\sigma_{t+k} = \sqrt{\sigma^2_{t+k}}$, and 95% intervals.
- **Parameters**: `model: GarchModel` (with `residuals.len() > 0` and `sigma_t.len() == residuals.len()`); `h: u64` (`>= 1`).
- **Returns**: `GarchForecast`.
- **Errors**: `OutOfRange { param: "h" }`, `InvalidLength` (inconsistent or empty model).
- **Example**: `let gfc = bstats.timeseries.garch_forecast(gm, 10)?`

##### 22. `box_pierce`
- **Signature**: `pub fn box_pierce(x: [f64], lag: u64, fitdf: u64) -> bstats.tests.TestResult fails { StatsError }`
- **Description**: Box-Pierce portmanteau test for residual autocorrelation matching `stats::Box.test(x, lag = lag, type = "Box-Pierce", fitdf = fitdf)`.
- **Parameters**: `x: [f64]` (`len >= 2`, finite); `lag: u64` (`1 <= lag < x.len()`); `fitdf: u64` (`fitdf < lag`).
- **Returns**: `TestResult` (`df1 = lag - fitdf`).
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange` (`lag`, `fitdf`), `ZeroVariance`.
- **Example**: `let bp = bstats.timeseries.box_pierce(resid, 4, 0)?`

##### 23–43. Additional Econometrics, ARIMAX, Auto-ARIMA, VAR, Johansen & Profile Variants
- `pub fn ccf(x: [f64], y: [f64], max_lag: u64) -> CcfResult fails { StatsError }` — Cross-correlation function across lags `-max_lag..=max_lag`.
- `pub fn adf_test_with(x: [f64], kind: AdfType, max_lag: Option<u64>) -> bstats.tests.TestResult fails { StatsError }` — Augmented Dickey-Fuller test with explicit deterministic component (`None`, `Drift`, `Trend`).
- `pub fn pp_test(x: [f64], kind: PpType, lshort: bool) -> bstats.tests.TestResult fails { StatsError }` — Phillips-Perron unit-root test (`ZAlpha` / `ZTAlpha`).
- `pub fn granger_test(x: [f64], y: [f64], order: u64) -> bstats.tests.TestResult fails { StatsError }` — Granger causality F-test (`x` Granger-causes `y`).
- `pub fn engle_granger(y: [f64], x: Matrix, opts: EngleGrangerOptions) -> EngleGrangerResult fails { StatsError }` — Engle-Granger two-step cointegration test.
- `pub fn arima_fit_with_profile(x: [f64], order: ArimaOrder, include_mean: bool, profile: bstats.optim.ToleranceProfile) -> ArimaModel fails { StatsError }` — ARIMA MLE with configurable `ToleranceProfile`.
- `pub fn arima_fit_no_se(x: [f64], order: ArimaOrder, include_mean: bool) -> ArimaModel fails { StatsError }` — ARIMA MLE skipping numerical Hessian SEs.
- `pub fn arima_fit_no_se_with_profile(x: [f64], order: ArimaOrder, include_mean: bool, profile: bstats.optim.ToleranceProfile) -> ArimaModel fails { StatsError }` — ARIMA MLE skipping SEs with configurable `ToleranceProfile`.
- `pub fn sarima_fit_with_profile(x: [f64], order: ArimaOrder, seasonal: SeasonalOrder, include_mean: bool, profile: bstats.optim.ToleranceProfile) -> ArimaModel fails { StatsError }` — SARIMA MLE with configurable `ToleranceProfile`.
- `pub fn sarima_fit_no_se(x: [f64], order: ArimaOrder, seasonal: SeasonalOrder, include_mean: bool) -> ArimaModel fails { StatsError }` — SARIMA MLE skipping numerical Hessian SEs.
- `pub fn sarima_fit_no_se_with_profile(x: [f64], order: ArimaOrder, seasonal: SeasonalOrder, include_mean: bool, profile: bstats.optim.ToleranceProfile) -> ArimaModel fails { StatsError }` — SARIMA MLE skipping SEs with configurable `ToleranceProfile`.
- `pub fn arimax_fit(y: [f64], xreg: Matrix, order: ArimaOrder, seasonal: SeasonalOrder, include_mean: bool) -> ArimaxModel fails { StatsError }` — Regression with ARIMA/SARIMA errors.
- `pub fn arimax_fit_with_profile(y: [f64], xreg: Matrix, order: ArimaOrder, seasonal: SeasonalOrder, include_mean: bool, profile: bstats.optim.ToleranceProfile) -> ArimaxModel fails { StatsError }` — ARIMAX with configurable `ToleranceProfile`.
- `pub fn arimax_forecast(model: ArimaxModel, xreg_new: Matrix, h: u64, levels: [f64]) -> ArimaForecast fails { StatsError }` — Out-of-sample ARIMAX forecast given future `xreg_new`.
- `pub fn auto_arima(x: [f64], cfg: AutoArimaConfig) -> ArimaModel fails { StatsError }` — Hyndman-Khandakar automatic ARIMA/SARIMA order selection by AICc.
- `pub fn var_fit(y: Matrix, lags: u64, include_const: bool) -> VarModel fails { StatsError }` — Vector Autoregression `VAR(p)` by multivariate OLS.
- `pub fn var_forecast(model: VarModel, h: u64) -> Matrix fails { StatsError }` — Multi-step `VAR(p)` forecast (`h x k` matrix).
- `pub fn irf(model: VarModel, horizon: u64, orthogonalized: bool) -> IrfResult fails { StatsError }` — Impulse Response Functions (reduced-form or Cholesky-orthogonalized).
- `pub fn fevd(model: VarModel, horizon: u64) -> FevdResult fails { StatsError }` — Forecast Error Variance Decomposition.
- `pub fn johansen_test(y: Matrix, lags: u64, det: JohansenDet) -> JohansenResult fails { StatsError }` — Johansen cointegration trace & max-eigenvalue tests.
- `pub fn garch_fit_no_se(x: [f64], p: u64, q: u64, demean: bool) -> GarchModel fails { StatsError }` — GARCH(p, q) QML estimation skipping numerical Hessian SEs.

---

### 3.10 `bstats.regression`

- **Source files**: `src/regression/{ols,logistic,regularized,econometrics,diagnostics,wls_gls_iv,glm_rlm}.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`, `bstats.linalg`, `bstats.metrics`, `bstats.descriptive`, `bstats.distributions`, `bstats.tests`.
- **Tolerances validated vs. R `stats::lm`/`glm` and Ridge/Lasso KKT conditions**: `1e-8` (`ols`, `ols_simple`, `poly_fit`), `1e-7` (`ridge_fit`), `1e-6` (`logistic_fit`, `lasso_fit`).
- **Inventory summary**: 18 public types, 33 public functions.

#### Public Enums and Structs

1. **`pub struct OlsResult`** (`@derive(Show)`):
   `{ pub coefficients: Vec<f64>, pub se: Vec<f64>, pub t_stats: Vec<f64>, pub p_values: Vec<f64>, pub r_squared: f64, pub adj_r_squared: f64, pub f_stat: f64, pub f_p_value: f64, pub residuals: Vec<f64>, pub fitted: Vec<f64>, pub sigma: f64, pub df_resid: u64, pub aic: f64, pub bic: f64, pub has_intercept: bool, pub xtx_inv: Matrix }`
   *(If `has_intercept = true`, `coefficients[0]` is the intercept.)*
2. **`pub struct LogisticResult`** (`@derive(Show)`):
   `{ pub coefficients: Vec<f64>, pub se: Vec<f64>, pub z_stats: Vec<f64>, pub p_values: Vec<f64>, pub deviance: f64, pub null_deviance: f64, pub aic: f64, pub probs: Vec<f64>, pub iterations: u64, pub converged: bool, pub has_intercept: bool }`
3. **`pub struct RegularizedOptions`**: `{ pub standardize: bool = true, pub add_intercept: bool = true }`.
4. **`pub struct RegularizedResult`** (`@derive(Show)`):
   `{ pub intercept: f64, pub coefficients: Vec<f64>, pub lambda: f64, pub iterations: u64 }`
5. **`pub struct VifResult`**, **`pub struct ConfIntResult`**, **`pub enum HcType`**, **`pub enum HacCorrection`**, **`pub struct CoefTestResult`**, **`pub struct Ar1FglsResult`** (robust inference & FGLS).
6. **`pub struct ConditionResult`**, **`pub enum IntervalKind`**, **`pub struct PredictIntervalResult`**, **`pub struct WaldTestResult`**, **`pub struct AnovaModelsResult`**, **`pub struct Iv2slsResult`**, **`pub struct PoissonGlmResult`**, **`pub struct RlmResult`** (diagnostics, intervals, hypothesis tests, WLS/GLS/2SLS, Poisson GLM, and Huber RLM).

#### Public Functions (`bstats.regression` — 33 functions)

##### 1. `ols`
- **Signature**: `pub fn ols(x: Matrix, y: [f64], add_intercept: bool) -> OlsResult fails { StatsError }`
- **Description**: Ordinary least squares linear regression solved via Householder QR factorization (without forming $X^T X$).
- **Parameters**: `x: Matrix` (non-empty, finite, full column rank); `y: [f64]` (`y.len() == x.rows`, finite, with `x.rows > p_eff` where `p_eff = x.cols + (1 if add_intercept else 0)`); `add_intercept: bool`.
- **Returns**: `OlsResult`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n <= p_eff`), `SingularMatrix`.
- **Example**: `let reg = bstats.regression.ols(x_mat, y, true)?`

##### 2. `ols_simple`
- **Signature**: `pub fn ols_simple(x: [f64], y: [f64]) -> OlsResult fails { StatsError }`
- **Description**: Simple linear regression $y = \beta_0 + \beta_1 x$ with intercept (`has_intercept = true`).
- **Parameters**: `x: [f64]`, `y: [f64]` — equal length (`>= 3`), finite, `x` non-constant.
- **Returns**: `OlsResult` (`coefficients[0]` = intercept, `coefficients[1]` = slope).
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 3`), `SingularMatrix`.
- **Example**: `let reg = bstats.regression.ols_simple([1.0, 2.0, 3.0, 4.0], [2.1, 3.9, 6.2, 7.8])?`

##### 3. `ols_predict`
- **Signature**: `pub fn ols_predict(model: OlsResult, x_new: Matrix) -> Vec<f64> fails { StatsError }`
- **Description**: Predicts responses $\hat{y}$ for new observations `x_new` (without a column of ones even if `model.has_intercept == true`).
- **Parameters**: `model: OlsResult`; `x_new: Matrix` (non-empty, finite, `x_new.cols == expected_cols`).
- **Returns**: `Vec<f64>` of length `x_new.rows`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InvalidLength`, `DimensionMismatch`.
- **Example**: `let preds = bstats.regression.ols_predict(reg, x_test)?`

##### 4. `poly_fit`
- **Signature**: `pub fn poly_fit(x: [f64], y: [f64], degree: u64) -> OlsResult fails { StatsError }`
- **Description**: Fits a polynomial of degree `degree` ($1, x, x^2, \dots, x^{\text{degree}}$) via `ols(..., true)`.
- **Parameters**: `x`, `y` (non-empty, equal length `>= degree + 2`, finite, `x` with enough distinct points); `degree: u64` (`>= 1`).
- **Returns**: `OlsResult`.
- **Errors**: `EmptyInput`, `OutOfRange { param: "degree" }`, `InvalidLength`, `ContainsNan`, `NonFinite`, `InsufficientData`, `SingularMatrix`.
- **Example**: `let pf = bstats.regression.poly_fit(x, y, 2)?`

##### 5. `poly_predict`
- **Signature**: `pub fn poly_predict(model: OlsResult, x_new: [f64], degree: u64) -> Vec<f64> fails { StatsError }`
- **Description**: Evaluates a polynomial model fitted with `poly_fit` on new scalar values `x_new`.
- **Parameters**: `model: OlsResult`; `x_new: [f64]` (non-empty, finite); `degree: u64` (`>= 1`, consistent with `model.coefficients.len() - 1`).
- **Returns**: `Vec<f64>`.
- **Errors**: `EmptyInput`, `OutOfRange { param: "degree" }`, `ContainsNan`, `NonFinite`, `DimensionMismatch`.
- **Example**: `let yp = bstats.regression.poly_predict(pf, [5.0, 6.0], 2)?`

##### 6. `logistic_fit`
- **Signature**: `pub fn logistic_fit(x: Matrix, y: [f64], add_intercept: bool, max_iter: u64, tol: f64) -> LogisticResult fails { StatsError }`
- **Description**: Binary logistic regression via iteratively reweighted least squares (IRLS with weighted QR steps and *step-halving*, equivalent to R `stats::glm(..., family=binomial)`).
- **Parameters**: `x: Matrix` (non-empty, finite, full rank, `rows >= p_eff`); `y: [f64]` (`y.len() == x.rows`, finite, **strictly `0.0` or `1.0` values**); `add_intercept: bool`; `max_iter: u64` (`>= 1`); `tol: f64` (`> 0.0`, finite).
- **Returns**: `LogisticResult`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `OutOfRange` (`max_iter`, `tol`, non-binary `y`), `InsufficientData`, `SingularMatrix`.
- **Example**: `let lr = bstats.regression.logistic_fit(x_mat, y_bin, true, 50, 1e-8)?`

##### 7. `logistic_predict_prob`
- **Signature**: `pub fn logistic_predict_prob(model: LogisticResult, x_new: Matrix) -> Vec<f64> fails { StatsError }`
- **Description**: Computes predicted probabilities $\sigma(X_{\text{new}}\hat{\beta}) \in [0, 1]$.
- **Parameters**: `model: LogisticResult`; `x_new: Matrix` (non-empty, finite, `cols == expected_cols`).
- **Returns**: `Vec<f64>` in `[0.0, 1.0]`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `InvalidLength`, `DimensionMismatch`.
- **Example**: `let probs = bstats.regression.logistic_predict_prob(lr, x_test)?`

##### 8. `logistic_predict_class`
- **Signature**: `pub fn logistic_predict_class(model: LogisticResult, x_new: Matrix, threshold: f64) -> Vec<u64> fails { StatsError }`
- **Description**: Classifies as `1` if `prob >= threshold` or `0` otherwise.
- **Parameters**: `model: LogisticResult`; `x_new: Matrix`; `threshold: f64` (`[0.0, 1.0]`, finite).
- **Returns**: `Vec<u64>` of `0`s and `1`s.
- **Errors**: `OutOfRange { param: "threshold" }`, plus errors from `logistic_predict_prob`.
- **Example**: `let cls = bstats.regression.logistic_predict_class(lr, x_test, 0.5)?`

##### 9. `ridge_fit`
- **Signature**: `pub fn ridge_fit(x: Matrix, y: [f64], lambda: f64, opts: RegularizedOptions) -> RegularizedResult fails { StatsError }`
- **Description**: Ridge regression minimizing $\frac{1}{2n}\|y - \beta_0 - X\beta\|_2^2 + \frac{\lambda}{2}\|\beta\|_2^2$ in closed form via SVD of `Z`. Handles $n \le p$ and collinear columns.
- **Parameters**: `x: Matrix` (non-empty, finite); `y: [f64]` (`len == x.rows`, finite); `lambda: f64` (`>= 0.0`, finite); `opts: RegularizedOptions { standardize: bool, add_intercept: bool }`.
- **Returns**: `RegularizedResult`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `OutOfRange { param: "lambda" }`.
- **Example**: `let rr = bstats.regression.ridge_fit(x_mat, y, 0.5, bstats.regression.RegularizedOptions { standardize: true, add_intercept: true })?`

##### 10. `lasso_fit`
- **Signature**: `pub fn lasso_fit(x: Matrix, y: [f64], lambda: f64, opts: RegularizedOptions, max_iter: u64, tol: f64) -> RegularizedResult fails { StatsError }`
- **Description**: Lasso regression minimizing $\frac{1}{2n}\|y - \beta_0 - X\beta\|_2^2 + \lambda\|\beta\|_1$ via coordinate descent with active set (*active-set*).
- **Parameters**: `x: Matrix` (non-empty, finite); `y: [f64]` (`len == x.rows`, finite); `lambda: f64` (`>= 0.0`, finite); `opts: RegularizedOptions { standardize: bool, add_intercept: bool }`; `max_iter: u64` (`>= 1`); `tol: f64` (`> 0.0`, finite).
- **Returns**: `RegularizedResult`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `OutOfRange` (`lambda`, `max_iter`, `tol`).
- **Example**: `let las = bstats.regression.lasso_fit(x_mat, y, 0.1, bstats.regression.RegularizedOptions { standardize: true, add_intercept: true }, 1000, 1e-7)?`

##### 11. `vif`
- **Signature**: `pub fn vif(x: Matrix) -> VifResult fails { StatsError }`
- **Description**: Variance Inflation Factor (`vif`), tolerance (`1 - R^2`), and auxiliary `r_squared` for each predictor column, matching `car::vif`.
- **Parameters**: `x: Matrix` (`cols >= 2`, `rows > cols + 1`, finite).
- **Returns**: `VifResult { vif, tolerance, r_squared }`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange`, `InsufficientData`, `SingularMatrix`.
- **Example**: `let vf = bstats.regression.vif(x_mat)?`

##### 12. `confint`
- **Signature**: `pub fn confint(model: OlsResult, level: f64) -> ConfIntResult fails { StatsError }`
- **Description**: Two-sided Student-t confidence intervals for OLS coefficients matching `stats::confint`.
- **Parameters**: `model: OlsResult` (`df_resid >= 1`, finite `coefficients`/`se`); `level: f64` (`0.0 < level < 1.0`).
- **Returns**: `ConfIntResult { lower, upper, level, t_crit }`.
- **Errors**: `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange`.
- **Example**: `let ci = bstats.regression.confint(m, 0.95)?`

##### 13. `vcov_hc`
- **Signature**: `pub fn vcov_hc(x: Matrix, residuals: [f64], add_intercept: bool, kind: HcType) -> Matrix fails { StatsError }`
- **Description**: Huber-White heteroscedasticity-consistent covariance estimator (`HC0`, `HC1`, `HC2`, `HC3`) matching `sandwich::vcovHC`.
- **Parameters**: `x: Matrix`, `residuals: [f64]`, `add_intercept: bool`, `kind: HcType`.
- **Returns**: `p_eff x p_eff` `Matrix`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `InsufficientData`, `SingularMatrix`.
- **Example**: `let v = bstats.regression.vcov_hc(x_mat, m.residuals, true, .HC3)?`

##### 14. `vcov_hac`
- **Signature**: `pub fn vcov_hac(x: Matrix, residuals: [f64], add_intercept: bool, max_lag: Option<u64>, correction: HacCorrection) -> Matrix fails { StatsError }`
- **Description**: Newey-West HAC covariance estimator with Bartlett kernel matching `sandwich::NeweyWest(..., prewhite = FALSE, lag = L, adjust = ...)`. Uses automatic lag `floor(4 * (n / 100)^(2/9))` when `max_lag` is `.None`.
- **Parameters**: `x: Matrix`, `residuals: [f64]`, `add_intercept: bool`, `max_lag: Option<u64>`, `correction: HacCorrection` (`.None` or `.SmallSample`).
- **Returns**: `p_eff x p_eff` `Matrix`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange` (`max_lag`), `SingularMatrix`.
- **Example**: `let vnw = bstats.regression.vcov_hac(x_mat, m.residuals, true, .None, .SmallSample)?`

##### 15. `coef_test`
- **Signature**: `pub fn coef_test(model: OlsResult, vcov: Matrix) -> CoefTestResult fails { StatsError }`
- **Description**: Recomputes standard errors, t-statistics, and two-sided p-values for an `OlsResult` using a supplied covariance matrix, matching `lmtest::coeftest`.
- **Parameters**: `model: OlsResult` (`df_resid >= 1`); `vcov: Matrix` (square `p x p`, non-negative diagonal, finite).
- **Returns**: `CoefTestResult { coefficients, se, t_stats, p_values, df }`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `InsufficientData`, `NotPositiveDefinite`.
- **Example**: `let ct = bstats.regression.coef_test(m, vnw)?`

##### 16. `prais_winsten`
- **Signature**: `pub fn prais_winsten(x: Matrix, y: [f64], max_iter: u64, tol: f64) -> Ar1FglsResult fails { StatsError }`
- **Description**: Iterated Prais-Winsten FGLS estimator for linear regression with AR(1) errors (retains `t = 0` weighted by $\sqrt{1 - \rho^2}$).
- **Parameters**: `x: Matrix`, `y: [f64]`, `max_iter: u64` (`>= 1`), `tol: f64` (`> 0.0`).
- **Returns**: `Ar1FglsResult { model, rho, iterations, converged, dw_orig, dw_transformed, orig_residuals }`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `OutOfRange`, `InsufficientData`, `SingularMatrix`.
- **Example**: `let pw = bstats.regression.prais_winsten(x_mat, y, 100, 1e-8)?`

##### 17. `cochrane_orcutt`
- **Signature**: `pub fn cochrane_orcutt(x: Matrix, y: [f64], max_iter: u64, tol: f64) -> Ar1FglsResult fails { StatsError }`
- **Description**: Iterated Cochrane-Orcutt FGLS estimator for linear regression with AR(1) errors (drops `t = 0`).
- **Parameters**: `x: Matrix`, `y: [f64]`, `max_iter: u64` (`>= 1`), `tol: f64` (`> 0.0`).
- **Returns**: `Ar1FglsResult { model, rho, iterations, converged, dw_orig, dw_transformed, orig_residuals }`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `OutOfRange`, `InsufficientData`, `SingularMatrix`.
- **Example**: `let co = bstats.regression.cochrane_orcutt(x_mat, y, 100, 1e-8)?`

##### 18–33. Additional Diagnostics, Hypothesis Tests, WLS/GLS/2SLS, Poisson GLM & Robust Regression
- `pub fn condition_number(x: Matrix, add_intercept: bool) -> ConditionResult fails { StatsError }` — Belsley-Kuh-Welsch condition number and singular-value indices.
- `pub fn hatvalues(x: Matrix, add_intercept: bool) -> Vec<f64> fails { StatsError }` — OLS leverage diagonal $h_{ii}$.
- `pub fn rstandard(x: Matrix, model: OlsResult) -> Vec<f64> fails { StatsError }` — Internally studentized residuals.
- `pub fn rstudent(x: Matrix, model: OlsResult) -> Vec<f64> fails { StatsError }` — Externally studentized (deleted) residuals.
- `pub fn cooks_distance(x: Matrix, model: OlsResult) -> Vec<f64> fails { StatsError }` — Cook's distance influence measure.
- `pub fn dffits(x: Matrix, model: OlsResult) -> Vec<f64> fails { StatsError }` — DFFITS influence diagnostic.
- `pub fn ols_predict_interval(model: OlsResult, x_new: Matrix, level: f64, kind: IntervalKind) -> PredictIntervalResult fails { StatsError }` — Confidence or prediction intervals for new observations.
- `pub fn wald_test(coefficients: [f64], vcov: Matrix, r_mat: Matrix, q: [f64], df_resid: Option<u64>) -> WaldTestResult fails { StatsError }` — General linear Wald test $R\beta = q$.
- `pub fn linear_hypothesis(model: OlsResult, r_mat: Matrix, q: [f64]) -> WaldTestResult fails { StatsError }` — Linear hypothesis F/chi2 test on an `OlsResult`.
- `pub fn anova_models(m_restricted: OlsResult, m_full: OlsResult) -> AnovaModelsResult fails { StatsError }` — Nested-model F-test (`anova(m1, m2)`).
- `pub fn wls(x: Matrix, y: [f64], weights: [f64], add_intercept: bool) -> OlsResult fails { StatsError }` — Weighted Least Squares.
- `pub fn gls(x: Matrix, y: [f64], omega: Matrix, add_intercept: bool) -> OlsResult fails { StatsError }` — Generalized Least Squares via Cholesky whitening of `omega`.
- `pub fn iv_2sls(x: Matrix, z: Matrix, y: [f64], add_intercept: bool) -> Iv2slsResult fails { StatsError }` — Two-Stage Least Squares (`ivreg`) with Sargan overidentification test.
- `pub fn glm_poisson(x: Matrix, y: [f64], add_intercept: bool, max_iter: u64, tol: f64) -> PoissonGlmResult fails { StatsError }` — Poisson GLM (log link) via IRLS.
- `pub fn glm_poisson_predict(model: PoissonGlmResult, x_new: Matrix) -> Vec<f64> fails { StatsError }` — Predicted counts $\exp(X_{\text{new}}\hat{\beta})$.
- `pub fn rlm(x: Matrix, y: [f64], add_intercept: bool, k: f64, max_iter: u64, tol: f64) -> RlmResult fails { StatsError }` — Huber M-estimation robust linear regression via IRLS.

---

### 3.11 `bstats.multivariate`

- **Source files**: `src/multivariate/{pca,kmeans}.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`, `bstats.linalg`.
- **Tolerances validated vs. R `stats::prcomp` and K-Means SSE**: `1e-8` (PCA `sdev` and cosine alignment), `1e-6` (K-Means `inertia`).
- **Inventory summary**: 3 public structs, 3 public functions.

#### Public Structs

1. **`pub struct PcaOptions`** (`@derive(Copy, Show)`): `{ pub center: bool = true, pub scale: bool = false, pub n_components: Option<u64> = .None }`.
2. **`pub struct PcaResult`** (`@derive(Show)`):
   `{ pub components: Matrix, pub explained_variance: Vec<f64>, pub explained_variance_ratio: Vec<f64>, pub sdev: Vec<f64>, pub scores: Matrix, pub mean: Vec<f64>, pub scale_factors: Vec<f64> }`
   *(Components in `components` are stored as `k x p` rows with a deterministic sign convention: the largest-magnitude entry in each row is positive.)*
3. **`pub struct KmeansResult`** (`@derive(Show)`):
   `{ pub centroids: Matrix, pub labels: Vec<u64>, pub inertia: f64, pub iterations: u64 }`

#### Public Functions (`bstats.multivariate` — 3 functions)

##### 1. `pca`
- **Signature**: `pub fn pca(x: Matrix, opts: PcaOptions) -> PcaResult fails { StatsError }`
- **Description**: Principal Component Analysis based on `linalg.svd` (equivalent to `stats::prcomp`).
- **Parameters**: `x: Matrix` (`rows >= 2`, `cols >= 1`, finite); `opts: PcaOptions` (`center`, `scale`, `n_components` in `1..=min(rows, cols)` or `.None`).
- **Returns**: `PcaResult`.
- **Errors**: `EmptyInput`, `InsufficientData` (`rows < 2`), `ContainsNan`, `NonFinite`, `OutOfRange { param: "n_components" }`, `ZeroVariance` (when `scale = true` on a constant column).
- **Example**: `let pc = bstats.multivariate.pca(x_mat, bstats.multivariate.PcaOptions { center: true, scale: true, n_components: .Some(2) })?`

##### 2. `pca_transform`
- **Signature**: `pub fn pca_transform(model: PcaResult, x_new: Matrix) -> Matrix fails { StatsError }`
- **Description**: Projects new observations `x_new` (`m x p`) onto the learned principal components using `model.mean` and `model.scale_factors`.
- **Parameters**: `model: PcaResult`; `x_new: Matrix` (non-empty, finite, `x_new.cols == model.mean.len()`).
- **Returns**: `Matrix` of size `x_new.rows x model.components.rows`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `DimensionMismatch`, `OutOfRange { param: "scale_factors" }`.
- **Example**: `let proj = bstats.multivariate.pca_transform(pc, x_test)?`

##### 3. `kmeans`
- **Signature**: `pub fn kmeans(x: Matrix, k: u64, max_iter: u64, n_init: u64, tol: f64, mut rng: Rng) -> KmeansResult fails { StatsError }`
- **Description**: K-Means clustering with **K-Means++** initialization, automatic re-seeding of empty clusters, and selection of the best result across `n_init` independent restarts.
- **Parameters**: `x: Matrix` (non-empty, finite); `k: u64` (`1 <= k <= x.rows`); `max_iter: u64` (`>= 1`); `n_init: u64` (`>= 1`); `tol: f64` (`>= 0.0`, finite); `mut rng: Rng`.
- **Returns**: `KmeansResult` (`labels[i]` in `0..k`).
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange` (`k`, `max_iter`, `n_init`, `tol`).
- **Example**: `let km = bstats.multivariate.kmeans(pc.scores, 3, 100, 5, 1e-6, mut rng)?`

---

### 3.12 `bstats.resampling`

- **Source files**: `src/resampling/resampling.blood`
- **Effects (`needs`)**: none (100% pure).
- **DAG dependencies**: `bstats.core`, `bstats.descriptive`.
- **Inventory summary**: 2 public structs, 6 public functions.

#### Public Structs

1. **`pub struct BootstrapResult`** (`@derive(Show)`):
   `{ pub estimate: f64, pub bias: f64, pub se: f64, pub ci_lower: f64, pub ci_upper: f64, pub replicates: Vec<f64> }`
2. **`pub struct CvFold`** (`@derive(Show)`):
   `{ pub train: Vec<u64>, pub r#test: Vec<u64> }`
   *(Note: the field is declared `r#test` because `test` is a reserved keyword in Blood.)*

#### Public Functions (`bstats.resampling` — 6 functions)

##### 1. `sample_indices`
- **Signature**: `pub fn sample_indices(n: u64, k: u64, replace: bool, mut rng: Rng) -> Vec<u64> fails { StatsError }`
- **Description**: Samples `k` indices in `0..n` with or without replacement (partial Fisher-Yates when `replace = false`). If `k == 0` returns `[]`.
- **Parameters**: `n: u64` (`>= 1`); `k: u64` (`<= n` if `!replace`); `replace: bool`; `mut rng: Rng`.
- **Returns**: `Vec<u64>` of length `k`.
- **Errors**: `EmptyInput` (`n == 0`), `OutOfRange { param: "k" }` (`!replace && k > n`).
- **Example**: `let idxs = bstats.resampling.sample_indices(100, 20, false, mut rng)?`

##### 2. `sample_f64`
- **Signature**: `pub fn sample_f64(xs: [f64], k: u64, replace: bool, mut rng: Rng) -> Vec<f64> fails { StatsError }`
- **Description**: Samples `k` values from `xs` using `sample_indices`.
- **Parameters**: `xs: [f64]` (non-empty); `k: u64` (`<= xs.len()` if `!replace`); `replace: bool`; `mut rng: Rng`.
- **Returns**: `Vec<f64>` of length `k`.
- **Errors**: `EmptyInput`, `OutOfRange { param: "k" }`.
- **Example**: `let sub = bstats.resampling.sample_f64(datos, 10, true, mut rng)?`

##### 3. `stratified_sample_indices`
- **Signature**: `pub fn stratified_sample_indices(strata: [u64], frac: f64, replace: bool, mut rng: Rng) -> Vec<u64> fails { StatsError }`
- **Description**: Proportional stratified sampling by group (`round(frac * group_len)` per stratum).
- **Parameters**: `strata: [u64]` (non-empty); `frac: f64` (finite, `>= 0.0`, and `<= 1.0` if `!replace`); `replace: bool`; `mut rng: Rng`.
- **Returns**: `Vec<u64>` with the selected indices in `0..strata.len()`.
- **Errors**: `EmptyInput`, `OutOfRange { param: "frac" }`.
- **Example**: `let idx = bstats.resampling.stratified_sample_indices([0, 0, 1, 1, 1, 1], 0.5, false, mut rng)?`

##### 4. `bootstrap`
- **Signature**: `pub fn bootstrap(xs: [f64], n_boot: u64, conf_level: f64, mut rng: Rng, stat_fn: [f64] -> Result<f64, StatsError>) -> BootstrapResult fails { StatsError }`
- **Description**: Non-parametric percentile bootstrap: evaluates `stat_fn(xs)` and `n_boot` resamples with replacement, computing bias (`mean(replicates) - estimate`), standard error (`sd(replicates)`), and quantile confidence interval (`[alpha/2, 1 - alpha/2]`).
- **Parameters**: `xs: [f64]` (non-empty, finite); `n_boot: u64` (`>= 2`); `conf_level: f64` (`(0.0, 1.0)`, finite); `mut rng: Rng`; `stat_fn` (must return finite values).
- **Returns**: `BootstrapResult`.
- **Errors**: `EmptyInput`, `ContainsNan`, `NonFinite`, `OutOfRange` (`n_boot`, `conf_level`), or any `StatsError` returned by `stat_fn`.
- **Example**:
  ```blood
  let boot = bstats.resampling.bootstrap(datos, 500, 0.95, mut rng, { s =>
      try { bstats.descriptive.mean(s)? }
  })?
  ```

##### 5. `kfold_splits`
- **Signature**: `pub fn kfold_splits(n: u64, k: u64, shuffle: bool, mut rng: Rng) -> Vec<CvFold> fails { StatsError }`
- **Description**: Splits `0..n` into `k` balanced folds (the first `n % k` folds receive one extra element).
- **Parameters**: `n: u64` (`>= 2`); `k: u64` (`2 <= k <= n`); `shuffle: bool`; `mut rng: Rng`.
- **Returns**: `Vec<CvFold>` of length `k`.
- **Errors**: `InsufficientData` (`n < 2`), `OutOfRange { param: "k" }`.
- **Example**: `let folds = bstats.resampling.kfold_splits(50, 5, true, mut rng)?`

##### 6. `cross_validate`
- **Signature**: `pub fn cross_validate(x: Matrix, y: [f64], k: u64, shuffle: bool, mut rng: Rng, eval_fn: (Matrix, [f64], Matrix, [f64]) -> Result<f64, StatsError>) -> Vec<f64> fails { StatsError }`
- **Description**: Runs `k`-fold cross-validation calling `eval_fn(x_train, y_train, x_test, y_test)` on each fold.
- **Parameters**: `x: Matrix` (`rows >= 2`, `cols >= 1`, finite); `y: [f64]` (`y.len() == x.rows`, finite); `k: u64` (`2 <= k <= x.rows`); `shuffle: bool`; `mut rng: Rng`; `eval_fn` (must return finite scores).
- **Returns**: `Vec<f64>` of length `k`.
- **Errors**: `EmptyInput`, `DimensionMismatch`, `ContainsNan`, `NonFinite`, `InsufficientData`, `OutOfRange { param: "k" }`, or any `StatsError` from `eval_fn`.
- **Example**:
  ```blood
  let scores = bstats.resampling.cross_validate(x_mat, y, 5, true, mut rng, { xtr, ytr, xte, yte =>
      try {
          let m = bstats.regression.ols(xtr, ytr, true)?
          let pred = bstats.regression.ols_predict(m, xte)?
          bstats.metrics.rmse(yte, pred)?
      }
  })?
  ```

---

### 3.13 `bstats.viz`

- **Source files**: `src/viz/{svg_core,svg_charts,svg_charts_extra,svg_charts_stat,svg_lm_diagnostics}.blood`
- **Effects (`needs`)**: all functions are **100% pure** except `write_svg` (`needs { std.sys.Fs }`).
- **DAG dependencies**: `bstats.core`, `bstats.descriptive`, `bstats.distributions`, `bstats.timeseries`, `bstats.regression`.
- **Guarantees**: emits well-formed standalone SVG 1.0 XML (`width`, `height`, `viewBox`, background, axes, grids, optional legends, and labels escaped via `escape_xml`), never emitting `NaN` or `Infinity` in SVG attributes.
- **Inventory summary**: 4 public types (`PlotTheme`, `ColorPalette`, `LegendPos`, `PlotConfig`), 29 public functions (27 `svg_*` chart families + `escape_xml` + `write_svg`). See [VISUALIZATION.md](./VISUALIZATION.md) for the complete visual catalog.

#### Public Types and Structs

1. **`pub enum PlotTheme`**: `Light`, `Dark`, `Minimal`.
2. **`pub enum ColorPalette`**: `Default`, `OkabeIto`, `Viridis`, `Monochrome`.
3. **`pub enum LegendPos`**: `TopRight`, `TopLeft`, `BottomRight`, `BottomLeft`, `OutsideRight`.
4. **`pub struct PlotConfig`** (`@derive(Show)`):
   - `pub width: f64 = 800.0`: canvas width in pixels (`> 0.0` and finite).
   - `pub height: f64 = 500.0`: canvas height in pixels (`> 0.0` and finite).
   - `pub title: str = ""`: centered top title (XML-escaped).
   - `pub x_label: str = ""`: X-axis label.
   - `pub y_label: str = ""`: rotated Y-axis label.
   - `pub show_grid: bool = true`: draws subtle grid lines (`#e2e8f0`).
   - `pub show_legend: bool = true`: draws the legend box or color bar.
   - `pub max_data_labels: Option<u64> = .None`: `.None` = auto by pixel span, `.Some(0)` = hidden, `.Some(n)` = cap at `n`.
   - `pub max_outlier_labels: Option<u64> = .None`: `.None` = top 3 outliers, `.Some(0)` = dots only, `.Some(n)` = cap at `n`.
   - `pub show_outliers: Option<bool> = .None`: `.None` = auto (`true` for forecast/ARIMA, `false` for GARCH volatility), `.Some(b)` = force on/off.
   - `pub custom_theme: Option<CustomTheme> = .None`: optional color overrides (`CustomTheme` with 22 `Option<str>` fields validated by `is_valid_svg_color`).
5. **`pub struct CustomTheme`**: `{ bg, title, subtitle, label, axis, tick, grid, legend_bg, legend_border, legend_text, panel_bg, panel_border, ink, history, fitted, forecast, forecast_text, outlier, outlier_stroke, outlier_text, ci_fill, divider }` (all `Option<str> = .None`).
6. **`pub struct LabelPlacer` / `calc_max_labels` / `place_point_label`**: greedy 8-offset collision-avoidance utilities for point data labels.

#### Public Functions (`bstats.viz` — 29 functions)

##### 1. `escape_xml`
- **Signature**: `pub fn escape_xml(s: str) -> str`
- **Description**: Escapes `&`, `<`, `>`, `"`, and `'` into safe XML entities.
- **Parameters**: `s: str`.
- **Returns**: `str`.
- **Errors**: none.
- **Example**: `let safe = bstats.viz.escape_xml("A & B < 5")`

##### 2. `write_svg`
- **Signature**: `pub fn write_svg(path: str, svg: str) needs { std.sys.Fs } fails { std.sys.IoError }`
- **Description**: Atomically writes an SVG string to disk via `std.sys.Fs.write_atomic`.
- **Parameters**: `path: str`, `svg: str`.
- **Returns**: `()`.
- **Effects**: `needs { std.sys.Fs }`.
- **Errors**: `std.sys.IoError` if the parent directory does not exist or write permissions fail.
- **Example**: `bstats.viz.write_svg("charts/plot.svg", svg)?`

##### 3. `svg_histogram_kde`
- **Signature**: `pub fn svg_histogram_kde(data: [f64], bins: u64, cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Normalized density histogram overlaid with a Gaussian KDE curve (Silverman's rule-of-thumb bandwidth).
- **Parameters**: `data: [f64]` (non-empty, finite); `bins: u64` (`>= 1`); `cfg: PlotConfig` (`width > 0`, `height > 0`, finite).
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`, `bins == 0`), `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_histogram_kde(xs, 12, bstats.viz.PlotConfig { title: "Histogram" })?`

##### 6. `svg_boxplot`
- **Signature**: `pub fn svg_boxplot(groups: [Vec<f64>], group_labels: [str], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Box-and-whisker plot ($1.5 \cdot \text{IQR}$) with outlier points across multiple groups.
- **Parameters**: `groups: [Vec<f64>]` (at least 1 group, each non-empty and finite); `group_labels: [str]` (`len == groups.len()`); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput` (empty `groups` or subgroup), `InvalidLength` (`group_labels`), `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_boxplot([g1, g2], ["A", "B"], bstats.viz.PlotConfig {})?`

##### 7. `svg_qq_plot`
- **Signature**: `pub fn svg_qq_plot(data: [f64], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Normal Q-Q plot with reference line passing through the theoretical and sample quartiles $(Q_1, Q_3)$.
- **Parameters**: `data: [f64]` (`len >= 2`, finite); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput`, `ContainsNan`, `NonFinite`, `InsufficientData` (`n < 2`).
- **Example**: `let svg = bstats.viz.svg_qq_plot(xs, bstats.viz.PlotConfig { title: "Q-Q Normal" })?`

##### 8. `svg_forecast`
- **Signature**: `pub fn svg_forecast(history: [f64], forecast: [f64], lower_bands: [Vec<f64>], upper_bands: [Vec<f64>], band_labels: [str], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Historical series connected to the point forecast with nested confidence bands drawn from outermost to innermost.
- **Parameters**: `history: [f64]` (non-empty, finite); `forecast: [f64]` (non-empty, finite, length `h`); `lower_bands`, `upper_bands: [Vec<f64>]` (same band count `n_bands`, each band length `h` and finite); `band_labels: [str]` (length `n_bands`); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput`, `ContainsNan`, `NonFinite`, `InvalidLength`.
- **Example**: `let svg = bstats.viz.svg_forecast(hist, fc.mean, fc.lower, fc.upper, ["80% CI", "95% CI"], cfg)?`

##### 9. `svg_arima_forecast`
- **Signature**: `pub fn svg_arima_forecast(history: [f64], fc: ArimaForecast, cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Direct wrapper over `svg_forecast` for `ArimaForecast` results, generating `"<level>% CI"` labels.
- **Parameters**: `history: [f64]`, `fc: ArimaForecast`, `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: same as `svg_forecast`.
- **Example**: `let svg = bstats.viz.svg_arima_forecast(ts, fc, bstats.viz.PlotConfig { title: "ARIMA" })?`

##### 10. `svg_garch_forecast`
- **Signature**: `pub fn svg_garch_forecast(history: [f64], fc: GarchForecast, cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Plots the historical and forecasted mean of a `GarchForecast` with its 95% band (`lower_95`/`upper_95`).
- **Parameters**: `history: [f64]`, `fc: GarchForecast`, `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: same as `svg_forecast`.
- **Example**: `let svg = bstats.viz.svg_garch_forecast(retornos, gfc, bstats.viz.PlotConfig {})?`

##### 11. `svg_garch_volatility`
- **Signature**: `pub fn svg_garch_volatility(history_vol: [f64], fc: GarchForecast, cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Plots historical conditional volatility (`garch_model.sigma_t`) followed by `fc.volatility`.
- **Parameters**: `history_vol: [f64]` (non-empty, finite), `fc: GarchForecast`, `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: same as `svg_forecast`.
- **Example**: `let svg = bstats.viz.svg_garch_volatility(gm.sigma_t, gfc, bstats.viz.PlotConfig {})?`

##### 12. `svg_correlogram`
- **Signature**: `pub fn svg_correlogram(values: [f64], n_obs: u64, include_lag0: bool, cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Vertical-bar correlogram for ACF or PACF with 95% significance bands ($\pm 1.96/\sqrt{n_{\text{obs}}}$). Use `include_lag0 = true` for `acf` and `false` for `pacf`.
- **Parameters**: `values: [f64]` (non-empty, finite); `n_obs: u64` (`>= 1`); `include_lag0: bool`; `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`, `n_obs == 0`), `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_correlogram(acf_vals, ts.len(), true, bstats.viz.PlotConfig {})?`

##### 13. `svg_decomposition`
- **Signature**: `pub fn svg_decomposition(decomp: DecomposeResult, cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: 4-panel stacked chart (`Observed`, `Trend`, `Seasonal`, `Remainder`). Tolerant of edge `NaN`s from `decompose_classical` (automatically segments polylines).
- **Parameters**: `decomp: DecomposeResult` (`observed.len() > 0` and all series of equal length); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput`, `InvalidLength`.
- **Example**: `let svg = bstats.viz.svg_decomposition(dec, bstats.viz.PlotConfig { height: 640.0 })?`

##### 14. `svg_scatter_regression`
- **Signature**: `pub fn svg_scatter_regression(x: [f64], y: [f64], slope: f64, intercept: f64, cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Scatter plot $(x_i, y_i)$ with fitted line $y = \text{slope}\cdot x + \text{intercept}$.
- **Parameters**: `x`, `y` (non-empty, equal length, finite); `slope`, `intercept: f64` (finite); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_scatter_regression(x, y, reg.coefficients[1], reg.coefficients[0], cfg)?`

##### 15. `svg_residuals_fitted`
- **Signature**: `pub fn svg_residuals_fitted(fitted: [f64], residuals: [f64], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Residuals vs. fitted values diagnostic plot with horizontal reference line at `y = 0`.
- **Parameters**: `fitted`, `residuals` (non-empty, equal length, finite); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_residuals_fitted(reg.fitted, reg.residuals, cfg)?`

##### 16. `svg_cluster_2d`
- **Signature**: `pub fn svg_cluster_2d(xs: [f64], ys: [f64], labels: [u64], centroids_x: [f64], centroids_y: [f64], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: 2D projection colored by cluster label with diamond markers for centroids (ideal after `pca` + `kmeans`). `centroids_x`/`centroids_y` may be empty if centroids are not desired.
- **Parameters**: `xs`, `ys` (non-empty, equal length, finite); `labels: [u64]` (`len == xs.len()`); `centroids_x`, `centroids_y` (equal length, finite if non-empty); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_cluster_2d(pc1, pc2, km.labels, cx, cy, cfg)?`

##### 17. `svg_correlation_heatmap`
- **Signature**: `pub fn svg_correlation_heatmap(cor: Matrix, labels: [str], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Diverging blue (`-1`) – white (`0`) – red (`+1`) heatmap with numeric annotations per cell and a continuous color scale bar.
- **Parameters**: `cor: Matrix` (non-empty, square `p x p`, finite; values visually clamped to `[-1, 1]`); `labels: [str]` (`len == p`); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput`, `DimensionMismatch` (`!cor.is_square()`), `InvalidLength` (`labels.len() != p`), `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_correlation_heatmap(cmat, ["y", "x1", "x2"], cfg)?`

##### 18. `svg_scatter_matrix`
- **Signature**: `pub fn svg_scatter_matrix(columns: [Vec<f64>], labels: [str], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Scatterplot matrix (*pairs plot*) with diagonal variable names/ranges, off-diagonal scatter points, and Pearson `r` annotations in the upper triangle.
- **Parameters**: `columns: [Vec<f64>]` (`>= 2` columns, equal length `>= 2`, finite); `labels: [str]` (`len == columns.len()`); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `InsufficientData`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_scatter_matrix(cols, ["i3", "inf", "rec"], cfg)?`

##### 19. `svg_line_series`
- **Signature**: `pub fn svg_line_series(x: [f64], y: [f64], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Pure SVG line chart with nice axes, grid, title/axis labels, optional dashed `y = 0` reference line, `<polyline>`, point markers (when `n <= 200`), and legend.
- **Parameters**: `x`, `y: [f64]` (non-empty, equal length, finite); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_line_series(years, residuals, cfg)?`

##### 20. `svg_bar_chart`
- **Signature**: `pub fn svg_bar_chart(labels: [str], values: [f64], ref_line: Option<f64>, cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Vertical bar chart supporting positive (`#2563eb`) and negative (`#dc2626`) bars relative to baseline `y = 0`, with category labels, numeric value annotations, and an optional dashed horizontal reference line (`ref_line`).
- **Parameters**: `labels: [str]` (`len == values.len()`); `values: [f64]` (non-empty, finite); `ref_line: Option<f64>` (finite if `.Some`); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_bar_chart(["Q1", "Q2", "Q3"], [12.5, -3.2, 8.1], .Some(5.0), cfg)?`

##### 21. `svg_multi_line`
- **Signature**: `pub fn svg_multi_line(x: [f64], series: [Vec<f64>], labels: [str], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Multi-series line chart emitting one colored `<polyline>` per series using `palette_color(i)` (or `<circle>` when `x.len() == 1`), optional dashed `y = 0` line when the Y range crosses zero, and a legend when `cfg.show_legend` is `true`.
- **Parameters**: `x: [f64]` (non-empty, finite); `series: [Vec<f64>]` (non-empty, each length `== x.len()`, finite); `labels: [str]` (`len == series.len()`); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`), `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_multi_line(t, [obs, pred], ["Observed", "Predicted"], cfg)?`

##### 22. `svg_coef_plot`
- **Signature**: `pub fn svg_coef_plot(labels: [str], estimates: [f64], ci_lower: [f64], ci_upper: [f64], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: Horizontal coefficient/forest plot with a vertical dashed `x = 0` line, horizontal confidence-interval whiskers with end caps, filled point markers at `estimates[i]`, right-aligned parameter labels in the left margin, and an optional legend.
- **Parameters**: `labels: [str]`, `estimates`, `ci_lower`, `ci_upper: [f64]` (non-empty, equal length, finite, `ci_lower[i] <= ci_upper[i]`); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`, `ci_lower[i] > ci_upper[i]`), `EmptyInput`, `InvalidLength`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_coef_plot(["(Intercept)", "x1"], [1.5, -0.8], [0.9, -1.4], [2.1, -0.2], cfg)?`

##### 23. `svg_scree_plot`
- **Signature**: `pub fn svg_scree_plot(explained_ratio: [f64], cfg: PlotConfig) -> str fails { StatsError }`
- **Description**: PCA scree plot with a fixed `0%..100%` Y axis, individual explained variance bars (`PC1`, `PC2`, ...), cumulative explained variance `<polyline>` (when `n >= 2`) and `<circle>` markers, and an optional legend.
- **Parameters**: `explained_ratio: [f64]` (non-empty, finite, each element in `[0.0, 1.0]`); `cfg: PlotConfig`.
- **Returns**: SVG XML `str`.
- **Errors**: `OutOfRange` (`cfg`, `explained_ratio` outside `[0.0, 1.0]`), `EmptyInput`, `ContainsNan`, `NonFinite`.
- **Example**: `let svg = bstats.viz.svg_scree_plot(pca_res.explained_variance_ratio, cfg)?`

##### 24–29. Additional Statistical & Econometric SVG Chart Families
- `pub fn svg_violin_plot(groups: [Vec<f64>], group_labels: [str], cfg: PlotConfig) -> str fails { StatsError }` — Multi-group violin plot with KDE density and embedded median/IQR box.
- `pub fn svg_ecdf(groups: [Vec<f64>], group_labels: [str], cfg: PlotConfig) -> str fails { StatsError }` — Multi-group empirical cumulative distribution function step curves.
- `pub fn svg_forecast_xy(x_hist: [f64], history: [f64], x_fc: [f64], forecast: [f64], lower_bands: [Vec<f64>], upper_bands: [Vec<f64>], band_labels: [str], cfg: PlotConfig) -> str fails { StatsError }` — Forecast fan chart with custom numeric X-axis coordinates.
- `pub fn svg_arima_forecast_xy(x_hist: [f64], history: [f64], x_fc: [f64], fc: bstats.timeseries.ArimaForecast, cfg: PlotConfig) -> str fails { StatsError }` — `ArimaForecast` fan chart with custom X-axis coordinates.
- `pub fn svg_irf(irf_res: bstats.timeseries.IrfResult, impulse_idx: u64, response_idx: u64, var_names: [str], cfg: PlotConfig) -> str fails { StatsError }` — VAR Impulse Response Function chart.
- `pub fn svg_fevd(fevd_res: bstats.timeseries.FevdResult, target_idx: u64, var_names: [str], cfg: PlotConfig) -> str fails { StatsError }` — VAR Forecast Error Variance Decomposition stacked chart.
- `pub fn svg_roc_curve(y_true: [u64], y_score: [f64], cfg: PlotConfig) -> str fails { StatsError }` — Binary classification ROC curve with AUC annotation.
- `pub fn svg_lm_diagnostics(x: Matrix, model: bstats.regression.OlsResult, cfg: PlotConfig) -> str fails { StatsError }` — 2x2 OLS diagnostic panel (Residuals vs Fitted, Normal Q-Q, Scale-Location, Residuals vs Leverage).

---

### 3.14 `bstats.report`

- **Source files**: `src/report/{types,loaders,pipeline,markdown,export,regression_report}.blood`
- **Effects (`needs`)**: `TabularDataset.*`, `validate_tabular_dataset`, `parse_csv`, `auto_eda`, `auto_eda_series`, `render_markdown`, `auto_regression_report`, and `render_regression_markdown` are **100% pure**. Only `load_csv_file`, `load_sqlite_from_db`, `load_sqlite_query`, `load_sqlite_table`, `export_report`, `export_regression_report`, `run_auto_eda_csv`, and `run_auto_eda_sqlite` declare `needs { std.sys.Fs }`.
- **DAG dependencies**: `core`, `preprocess`, `descriptive`, `distributions`, `tests`, `metrics`, `timeseries`, `regression`, `viz`, plus `csv` and `bsqlite`.
- **Inventory summary**: 22 public types, 20 public functions.

#### Public Enums and Structs (22 types)

1. **`pub enum ReportError`**: `Stats(StatsError)`, `Io(std.sys.IoError)`, `DataFormat { source: str, message: str }`.
2. **`pub enum CsvHeader`**: `FirstRow`, `None`.
3. **`pub struct CsvLoadOptions`**: `{ pub delimiter: u8 = ',', pub header: CsvHeader = .FirstRow }`.
4. **`pub enum ImputeMethod`**: `Linear`, `ForwardFillBackwardFill`, `Drop`.
5. **`pub enum OutlierMethod`**: `Iqr { k: f64 }`, `Mad { threshold: f64 }`, `None`.
6. **`pub enum ForecastCriterion`**: `Aicc`, `Rmse`.
7. **`pub struct AutoEdaConfig`**:
   - `pub target_col: u64 = 0`
   - `pub impute: ImputeMethod = .Linear`
   - `pub outlier_method: OutlierMethod = .Iqr { k: 1.5 }`
   - `pub alpha: f64 = 0.05`
   - `pub seasonal_period: Option<u64> = .None` *(if `.None`, auto-detects period via ACF peak for `n >= 16`)*
   - `pub forecast_horizon: u64 = 12`
   - `pub criterion: ForecastCriterion = .Aicc`
   - `pub confidence_levels: Vec<f64> = [80.0, 95.0]`
8. **`pub struct TabularDataset`**: `{ pub name: str, pub columns: Vec<str>, pub data: Vec<Vec<f64>>, pub n_rows: u64 }` *(columnar storage: `data[c][r]`)*.
9. **`pub struct ColumnAudit`**: `{ pub name: str, pub n_total: u64, pub n_missing: u64, pub missing_pct: f64, pub n_outliers: u64, pub n_clean: u64, pub clean_values: Vec<f64>, pub aligned_values: Vec<f64> }`.
10. **`pub struct NormalityDiagnosis`**: `{ pub shapiro_w: f64, pub shapiro_p: f64, pub jarque_bera_stat: f64, pub jarque_bera_p: f64, pub is_normal: bool, pub interpretation: str }`.
11. **`pub struct ColumnSummary`**: `{ pub name: str, pub n: u64, pub mean: f64, pub sd: f64, pub min: f64, pub q1: f64, pub median: f64, pub q3: f64, pub max: f64, pub iqr: f64, pub skewness: f64, pub kurtosis: f64, pub normality: NormalityDiagnosis }`.
12. **`pub struct SignificantCorrelation`**: `{ pub col_a: str, pub col_b: str, pub pearson_r: f64, pub pearson_p: f64, pub spearman_rho: f64, pub spearman_p: f64, pub strength: str }`.
13. **`pub struct CorrelationAnalysis`**: `{ pub columns: Vec<str>, pub pearson: Matrix, pub spearman: Matrix, pub significant_pairs: Vec<SignificantCorrelation> }`.
14. **`pub struct TimeSeriesDiagnosis`**: `{ pub target_name: str, pub period: Option<u64>, pub decomposition: Option<DecomposeResult>, pub deseasonalized: Vec<f64>, pub adf: TestResult, pub kpss: TestResult, pub stationarity_summary: str }`.
15. **`pub struct ModelEvaluation`**: `{ pub model_name: str, pub aicc: f64, pub aic: f64, pub rmse: f64, pub mae: f64, pub converged: bool }`.
16. **`pub struct AutoForecastResult`**: `{ pub selected_model: str, pub criterion_name: str, pub candidates: Vec<ModelEvaluation>, pub horizon: u64, pub levels: Vec<f64>, pub mean: Vec<f64>, pub lower: Vec<Vec<f64>>, pub upper: Vec<Vec<f64>> }`.
17. **`pub struct ReportArtifacts`**: `{ pub histogram_svg: str, pub qq_svg: str, pub correlation_svg: Option<str>, pub decomposition_svg: Option<str>, pub forecast_svg: str, pub markdown: str }`.
18. **`pub struct AutoEdaReport`**: `{ pub dataset_name: str, pub n_rows_raw: u64, pub n_cols: u64, pub audits: Vec<ColumnAudit>, pub summaries: Vec<ColumnSummary>, pub correlations: Option<CorrelationAnalysis>, pub timeseries: TimeSeriesDiagnosis, pub forecast: AutoForecastResult, pub executive_summary: str, pub artifacts: ReportArtifacts }`.
19. **`pub struct ExportedReport`**: `{ pub markdown_path: str, pub svg_paths: Vec<str> }`.
20. **`pub struct AutoRegressionConfig`**: `{ pub target_col: u64 = 0, pub predictor_cols: Vec<u64> = Vec.new(), pub add_intercept: bool = true, pub alpha: f64 = 0.05, pub bg_order: u64 = 2, pub nw_lag: Option<u64> = .None, pub include_white_cross: bool = true }`.
21. **`pub struct RegressionReportArtifacts`**: `{ pub lm_diagnostics_svg: str, pub residuals_hist_svg: str, pub residuals_acf_svg: str, pub correlation_svg: Option<str>, pub markdown: str }`.
22. **`pub struct RegressionReport`**: `{ pub dataset_name: str, pub target_name: str, pub predictor_names: Vec<str>, pub n_obs: u64, pub ols: OlsResult, pub confint: ConfIntResult, pub vif: Option<VifResult>, pub condition: ConditionResult, pub shapiro: TestResult, pub jarque_bera: TestResult, pub anderson_darling: TestResult, pub dw: TestResult, pub bg: TestResult, pub bp: TestResult, pub white: TestResult, pub reset: TestResult, pub hc1: CoefTestResult, pub hc3: CoefTestResult, pub hac: CoefTestResult, pub max_leverage: f64, pub max_cooks_d: f64, pub executive_summary: str, pub artifacts: RegressionReportArtifacts }`.

#### Public Functions (`bstats.report` — 20 functions)

##### 1. `TabularDataset.from_columns`
- **Signature**: `pub fn TabularDataset.from_columns(name: str, move columns: Vec<str>, move data: Vec<Vec<f64>>) -> TabularDataset fails { StatsError }`
- **Description**: Creates a `TabularDataset` transferring ownership of columns and vectors (internal `NaN`s are allowed for later imputation in `auto_eda`).
- **Parameters**: `name: str`; `move columns: Vec<str>` (non-empty); `move data: Vec<Vec<f64>>` (`data.len() == columns.len()`, all columns non-empty and of equal length `n_rows >= 1`).
- **Returns**: `TabularDataset`.
- **Errors**: `EmptyInput`, `InvalidLength`.
- **Example**:
  ```blood
  let cols: Vec<str> = ["y", "x"]
  let dat: Vec<Vec<f64>> = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]
  let ds = bstats.report.TabularDataset.from_columns("demo", move cols, move dat)?
  ```

##### 2. `TabularDataset.from_series`
- **Signature**: `pub fn TabularDataset.from_series(name: str, series_name: str, values: [f64]) -> TabularDataset fails { StatsError }`
- **Description**: Builds a single-column dataset from a slice.
- **Parameters**: `name: str`, `series_name: str`, `values: [f64]` (non-empty).
- **Returns**: `TabularDataset`.
- **Errors**: `EmptyInput`.
- **Example**: `let ds = bstats.report.TabularDataset.from_series("ventas", "monto", serie)?`

##### 3. `TabularDataset.from_matrix`
- **Signature**: `pub fn TabularDataset.from_matrix(name: str, move columns: Vec<str>, m: Matrix) -> TabularDataset fails { StatsError }`
- **Description**: Converts a `Matrix` (`n_rows x n_cols`) into a columnar `TabularDataset`.
- **Parameters**: `name: str`; `move columns: Vec<str>` (`columns.len() == m.cols`); `m: Matrix` (`rows > 0 && cols > 0`).
- **Returns**: `TabularDataset`.
- **Errors**: `EmptyInput`, `InvalidLength`.
- **Example**:
  ```blood
  let cols: Vec<str> = ["y", "x1"]
  let ds = bstats.report.TabularDataset.from_matrix("panel", move cols, mat)?
  ```

##### 4. `TabularDataset.col_index`
- **Signature**: `pub fn TabularDataset.col_index(ds: TabularDataset, col_name: str) -> Option<u64>`
- **Description**: Looks up the 0-based index of a column by exact name.
- **Parameters**: `ds: TabularDataset`, `col_name: str`.
- **Returns**: `.Some(idx)` or `.None`.
- **Errors**: none.
- **Example**: `let idx = ds.col_index("ventas")`

##### 5. `parse_csv`
- **Signature**: `pub fn parse_csv(name: str, content: str, opts: CsvLoadOptions) -> TabularDataset fails { ReportError }`
- **Description**: Parses CSV/TSV text in memory (100% pure) using the official `csv` package. Drops non-numeric or all-missing columns and converts missing tokens to `NaN`.
- **Parameters**: `name: str`, `content: str` (non-empty), `opts: CsvLoadOptions`.
- **Returns**: `TabularDataset`.
- **Errors**: `ReportError.DataFormat` (empty CSV, syntax error, inconsistent row lengths, zero data rows, or no numeric columns).
- **Example**:
  ```blood
  let ds = bstats.report.parse_csv("demo", "y,x\n10,1\n12,NA\n15,3\n", bstats.report.CsvLoadOptions {})?
  ```

##### 6. `load_csv_file`
- **Signature**: `pub fn load_csv_file(path: str, name: str, opts: CsvLoadOptions) -> TabularDataset needs { std.sys.Fs } fails { ReportError }`
- **Description**: Reads a UTF-8 CSV file from disk and parses it with `parse_csv`.
- **Parameters**: `path: str`, `name: str`, `opts: CsvLoadOptions`.
- **Returns**: `TabularDataset`.
- **Effects**: `needs { std.sys.Fs }`.
- **Errors**: `ReportError.Io` (read failure), `ReportError.DataFormat` (invalid UTF-8 or CSV format error).
- **Example**: `let ds = bstats.report.load_csv_file("datos/ventas.csv", "ventas", bstats.report.CsvLoadOptions {})?`

##### 7. `load_sqlite_from_db`
- **Signature**: `pub fn load_sqlite_from_db(mut db: bsqlite.Database, query: str, dataset_name: str) -> TabularDataset needs { std.sys.Fs } fails { ReportError }`
- **Description**: Executes `query` on an open `bsqlite.Database` connection (useful inside `BEGIN`/`ROLLBACK` transactions or in-memory `open_memory_rw()` databases). Maps `NULL -> NaN`, `INTEGER/REAL -> f64`, `TEXT -> numeric/missing`, and drops columns containing `BLOB` or non-numeric text.
- **Parameters**: `mut db: bsqlite.Database`, `query: str`, `dataset_name: str`.
- **Returns**: `TabularDataset`.
- **Effects**: `needs { std.sys.Fs }`.
- **Errors**: `ReportError.DataFormat` (SQL error, 0 columns, 0 rows, or no numeric columns).
- **Example**:
  ```blood
  let res: Result<bstats.report.TabularDataset, bstats.report.ReportError> = try {
      bstats.report.load_sqlite_from_db(mut db, "SELECT y, x1 FROM tabla;", "tabla")?
  }
  db.close()
  let ds = res?
  ```

##### 8. `load_sqlite_query`
- **Signature**: `pub fn load_sqlite_query(db_path: str, query: str, dataset_name: str) -> TabularDataset needs { std.sys.Fs } fails { ReportError }`
- **Description**: Opens `db_path` read-only (`bsqlite.Database.open`), executes `load_sqlite_from_db`, and guarantees `db.close()` before returning or propagating an error.
- **Parameters**: `db_path: str`, `query: str`, `dataset_name: str`.
- **Returns**: `TabularDataset`.
- **Effects**: `needs { std.sys.Fs }`.
- **Errors**: `ReportError.DataFormat`.
- **Example**: `let ds = bstats.report.load_sqlite_query("metricas.db", "SELECT t, y FROM serie ORDER BY t;", "serie")?`

##### 9. `load_sqlite_table`
- **Signature**: `pub fn load_sqlite_table(db_path: str, table_name: str) -> TabularDataset needs { std.sys.Fs } fails { ReportError }`
- **Description**: Validates that `table_name` strictly matches `[A-Za-z0-9_]+` and runs `SELECT * FROM "<table_name>"` via `load_sqlite_query`.
- **Parameters**: `db_path: str`, `table_name: str` (ASCII alphanumeric + `_`, non-empty).
- **Returns**: `TabularDataset`.
- **Effects**: `needs { std.sys.Fs }`.
- **Errors**: `ReportError.DataFormat`.
- **Example**: `let ds = bstats.report.load_sqlite_table("metricas.db", "ventas_mensuales")?`

##### 10. `auto_eda`
- **Signature**: `pub fn auto_eda(dataset: TabularDataset, cfg: AutoEdaConfig) -> AutoEdaReport fails { StatsError }`
- **Description**: **100% pure** 6-stage analytical pipeline: (1) audit/imputation/outliers, (2) descriptives + Shapiro-Wilk/Jarque-Bera, (3) significant Pearson/Spearman correlations when $\ge 2$ columns and $\ge 3$ rows, (4) seasonal detection/STL decomposition + ADF/KPSS on `target_col`, (5) forecast tournament (`SES`, `Holt`, `Holt (Damped)`, `Holt-Winters`, `ARIMA`, `SARIMA`) ranked by `AICc` or `RMSE`, and (6) in-memory generation of up to 5 SVG charts and `REPORT.md`.
- **Parameters**: `dataset: TabularDataset` (non-empty), `cfg: AutoEdaConfig` (`target_col < dataset.columns.len()`, `alpha in (0, 1)`, `forecast_horizon >= 1`, non-empty `confidence_levels` in `(0, 100)`).
- **Returns**: `AutoEdaReport`.
- **Errors**: `EmptyInput`, `OutOfRange`, `InsufficientData`, `NonFinite`, `ConvergenceFailed` (if no candidate model succeeds).
- **Example**: `let rep = bstats.report.auto_eda(ds, bstats.report.AutoEdaConfig {})?`

##### 11. `auto_eda_series`
- **Signature**: `pub fn auto_eda_series(name: str, values: [f64], cfg: AutoEdaConfig) -> AutoEdaReport fails { StatsError }`
- **Description**: Pure shorthand equivalent to `TabularDataset.from_series(name, name, values)` + `auto_eda`.
- **Parameters**: `name: str`, `values: [f64]` (non-empty), `cfg: AutoEdaConfig`.
- **Returns**: `AutoEdaReport`.
- **Errors**: same as `auto_eda`.
- **Example**: `let rep = bstats.report.auto_eda_series("demanda", serie, bstats.report.AutoEdaConfig {})?`

##### 12. `render_markdown`
- **Signature**: `pub fn render_markdown(report: AutoEdaReport, svg_dir_rel: str) -> str`
- **Description**: Purely renders the full Markdown report (`REPORT.md`) with relative links to `svg_dir_rel/*.svg` (if `svg_dir_rel` is `""`, uses `"."`).
- **Parameters**: `report: AutoEdaReport`, `svg_dir_rel: str`.
- **Returns**: `str`.
- **Errors**: none.
- **Example**: `let md = bstats.report.render_markdown(rep, "charts")`

##### 13. `export_report`
- **Signature**: `pub fn export_report(report: AutoEdaReport, output_dir: str) -> ExportedReport needs { std.sys.Fs } fails { std.sys.IoError }`
- **Description**: Creates `<output_dir>/charts` and writes `REPORT.md` plus the SVG charts (`histograma_kde.svg`, `qq_plot.svg`, `correlacion.svg` if applicable, `descomposicion.svg` if applicable, `pronostico.svg`).
- **Parameters**: `report: AutoEdaReport`, `output_dir: str`.
- **Returns**: `ExportedReport`.
- **Effects**: `needs { std.sys.Fs }`.
- **Errors**: `std.sys.IoError`.
- **Example**: `let exp = bstats.report.export_report(rep, "salida_eda")?`

##### 14. `run_auto_eda_csv`
- **Signature**: `pub fn run_auto_eda_csv(csv_path: str, dataset_name: str, csv_opts: CsvLoadOptions, cfg: AutoEdaConfig, output_dir: str) -> ExportedReport needs { std.sys.Fs } fails { ReportError }`
- **Description**: End-to-end flow: CSV → `auto_eda` → `export_report`.
- **Parameters**: `csv_path`, `dataset_name: str`, `csv_opts: CsvLoadOptions`, `cfg: AutoEdaConfig`, `output_dir: str`.
- **Returns**: `ExportedReport`.
- **Effects**: `needs { std.sys.Fs }`.
- **Errors**: `ReportError` (`Io`, `DataFormat`, or `Stats`).
- **Example**: `let exp = bstats.report.run_auto_eda_csv("datos.csv", "datos", bstats.report.CsvLoadOptions {}, bstats.report.AutoEdaConfig {}, "out")?`

##### 15. `run_auto_eda_sqlite`
- **Signature**: `pub fn run_auto_eda_sqlite(db_path: str, query: str, dataset_name: str, cfg: AutoEdaConfig, output_dir: str) -> ExportedReport needs { std.sys.Fs } fails { ReportError }`
- **Description**: End-to-end flow: SQLite (`load_sqlite_query`) → `auto_eda` → `export_report`.
- **Parameters**: `db_path`, `query`, `dataset_name: str`, `cfg: AutoEdaConfig`, `output_dir: str`.
- **Returns**: `ExportedReport`.
- **Effects**: `needs { std.sys.Fs }`.
- **Errors**: `ReportError` (`Io`, `DataFormat`, or `Stats`).
- **Example**: `let exp = bstats.report.run_auto_eda_sqlite("datos.db", "SELECT y, x FROM t;", "t", bstats.report.AutoEdaConfig {}, "out")?`

##### 16–20. Dataset Lookup, Validation & Auto-Regression Reporting
- `pub fn TabularDataset.col_by_name(ds: TabularDataset, col_name: str) -> Vec<f64> fails { StatsError }` — Returns a clone of the named column or `OutOfRange` if missing.
- `pub fn validate_tabular_dataset(ds: TabularDataset, context: str) fails { StatsError }` — Validates non-empty, equal-length columns in `ds`.
- `pub fn auto_regression_report(ds: TabularDataset, cfg: AutoRegressionConfig) -> RegressionReport fails { StatsError }` — Runs OLS + VIF/condition number + normality/autocorrelation/heteroscedasticity/RESET diagnostics + HC1/HC3/HAC robust SEs + leverage/Cook's D + 4 SVGs + Markdown.
- `pub fn render_regression_markdown(report: RegressionReport, svg_dir_rel: str) -> str` — Pure Markdown renderer for `RegressionReport`.
- `pub fn export_regression_report(report: RegressionReport, output_dir: str) -> ExportedReport needs { std.sys.Fs } fails { std.sys.IoError }` — Exports `REPORT.md` and SVG charts to `output_dir`.

---

## 4. Best Practices, End-to-End Patterns, and Common Error Troubleshooting

### 4.1 Choosing algorithms for your problem

#### A. Regression: `ols` vs. `poly_fit` vs. `ridge_fit` vs. `lasso_fit` vs. `logistic_fit`
- **`ols` / `ols_simple`**: Use when $n > p_{\text{eff}}$, columns are linearly independent, and you want classical inference ($t$, $p$-values, $R^2$, $F$, AIC/BIC) along with `breusch_pagan` and `durbin_watson` diagnostics.
- **`ridge_fit` ($L_2$)**: Ideal for **multicollinearity** or when $p \ge n$. Because it uses SVD of `Z` directly, it never fails with `SingularMatrix` and smoothly shrinks all coefficients.
- **`lasso_fit` ($L_1$)**: Use when you expect **sparsity** (automatic variable selection by zeroing irrelevant coefficients). Enable `standardize = true` when features have different scales.
- **`poly_fit`**: Use for low-degree univariate nonlinear relationships ($2$ or $3$); avoid high degrees without centering `x` due to Vandermonde conditioning.
- **`logistic_fit`**: Strictly for exact binary responses `0.0` / `1.0`. If your classes are perfectly separable, limit `max_iter` or inspect `converged` and the magnitude of `coefficients`.

#### B. Series decomposition: `decompose_classical` vs. `stl`
- **`decompose_classical`**: Use when you need a classical **multiplicative** decomposition (`.Multiplicative`, strictly positive series) or exact parity with R `stats::decompose`. Note that the first and last `period / 2` points of `trend` and `remainder` are `NaN` (though `viz.svg_decomposition` plots them cleanly).
- **`stl`**: Recommended option for real additive series: produces complete components with no edge `NaN`s, allows evolving seasonality (`s_window`, e.g., `7` or `11`), and resists outliers with `robust = true`.

#### C. Combined stationarity diagnosis (`adf_test` + `kpss_test`)

Combining both tests avoids false diagnoses because their null hypotheses are opposites:

| `adf_test` result ($H_0$: unit root) | `kpss_test` result ($H_0$: stationary) | Diagnosis and recommended action |
|---|---|---|
| `p < alpha` (rejects $H_0$) | `p >= alpha` (does not reject $H_0$) | **Stationary**: suitable for `arima_fit` with `d = 0`. |
| `p >= alpha` (does not reject $H_0$) | `p < alpha` (rejects $H_0$) | **Non-stationary**: apply `diff(x, 1, 1)` or use `d = 1` in `arima_fit` / `D = 1` if seasonal. |
| `p < alpha` | `p < alpha` | **Trend-stationary** (try `kpss_test(x, .Trend, true)`). |
| `p >= alpha` | `p >= alpha` | **Low sample power** (short sample or high noise); evaluate differencing by AICc. |

#### D. Smoothing, ARIMA/SARIMA, and GARCH
- For short series or those with smooth trend/seasonality, try `ses`, `holt(..., damped=true, ...)`, and `holt_winters`.
- For exact autoregressive and moving-average structure, use `arima_fit` / `sarima_fit` (and validate residuals with `ljung_box(model.residuals, lag, p + q + P + Q)`).
- For conditional heteroscedastic volatility in financial returns (`diff(log(price), 1, 1)`), use `garch_fit(returns, 1, 1, true)` + `garch_forecast`.

### 4.2 Safe pattern with SQLite, transactions, and `MemFs`

```blood
namespace ejemplo_sqlite

pub fn analizar_con_transaccion(db_path: str) -> bstats.report.AutoEdaReport
    needs { std.sys.Fs }
    fails { bstats.report.ReportError }
{
    let db = bsqlite.Database.open_rw(db_path) catch {
        err => fail bstats.report.ReportError.DataFormat {
            source: "sqlite",
            message: bsqlite.error_text(err),
        }
    }
    let res: Result<bstats.report.TabularDataset, bstats.report.ReportError> = try {
        let _ = db.exec("BEGIN TRANSACTION;") catch {
            err => fail bstats.report.ReportError.DataFormat {
                source: "sqlite",
                message: bsqlite.error_text(err),
            }
        }
        let ds = bstats.report.load_sqlite_from_db(
            mut db,
            "SELECT ventas, precio FROM metricas ORDER BY id;",
            "metricas",
        )?
        let _ = db.exec("ROLLBACK;") catch {
            err => fail bstats.report.ReportError.DataFormat {
                source: "sqlite",
                message: bsqlite.error_text(err),
            }
        }
        ds
    }
    db.close() // Mandatory: bsqlite.Database is a linear resource
    let dataset = res?
    let cfg = bstats.report.AutoEdaConfig {}
    bstats.report.auto_eda(dataset, cfg) catch {
        e => fail bstats.report.ReportError.Stats(e)
    }
}
```

### 4.3 Troubleshooting common errors

| Error received | Typical root cause | Recommended fix |
|---|---|---|
| `ContainsNan` / `NonFinite` in calculation or chart | Series contains `NaN`/`±Inf` from CSV/SQLite or from `sma`/`decompose_classical`. | Clean first with `impute_linear`, `impute_ffill_bfill`, `drop_nan`, or `drop_non_finite` (for `sma` use `sma_valid`). |
| `ZeroVariance` in `cor_*`, `outliers_zscore`, `shapiro_wilk`, `pca(scale=true)` | All elements are identical or the column is constant. | Check `sd(xs)? > 0.0` beforehand, use `outliers_iqr` (tolerates zero variance), or set `scale = false` in `pca`. |
| `SingularMatrix` in `ols` / `logistic_fit` | Collinear columns or you manually included a column of ones together with `add_intercept = true`. | Pass `add_intercept = false` if `x` already has a column of ones, or use `ridge_fit` / `lasso_fit`. |
| `InsufficientData` in `stl` or `sarima_fit` | Series shorter than `2 * period` (or too few points left after differencing). | Reduce `period`, reduce orders `d`/`D`, or use `holt` / `ses` on short series. |
| `ReportError.DataFormat: no numeric columns found` | All CSV/SQLite columns contained non-numeric text, `BLOB`, or were 100% `NULL`/`NA`. | Check delimiter (`CsvLoadOptions`), decimal format (`.` instead of `,`), and select numeric columns in the `SELECT`. |
| `lint[silent_catch]` when compiling | Using `catch { _ => ... }` discarding the error. | Use `let r: Result<T, E> = try { expr? }` followed by `match move r`. |
