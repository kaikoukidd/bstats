# bstats

**`bstats`** is a statistical modeling, econometrics, and time-series forecasting **library** written in **Blood** (`>= 0.0.28`). Inspired by R (`stats`, `forecast`, `tseries`) and `SciPy.stats`, it keeps its mathematical, numerical, and SVG rendering core **100% pure** (`caps: []` / zero I/O), isolating `csv`/`bsqlite` ingestion and `.svg`/`REPORT.md` export behind `std.sys.Fs`.

> **Early Development (`v0.2.1`)**: Public APIs may evolve; validate before critical production use.

## Highlights

- **Pure mathematical core**: 14 modular namespaces (`linalg`, `optim`, `descriptive`, `distributions`, `tests`, `regression`, `timeseries`, `multivariate`, `resampling`, `preprocess`, `metrics`) with zero mutable global state.
- **Time Series priority**: `diff`, ACF/PACF/CCF, classical & STL decomposition, ADF/KPSS/PP/Ljung-Box/Mann-Kendall, SES/Holt/Holt-Winters, **ARIMA/SARIMA/ARIMAX/`auto_arima`** (with `d=1` drift), **VAR/IRF/FEVD/Johansen**, and **GARCH(p,q)**.
- **Pure-Blood SVG visualization**: 27 standalone `.svg` chart families with `.Light` / `.Dark` / `.Minimal` themes, `CustomTheme` overrides, collision-free data labels, and 4-panel LM diagnostics.
- **Automated Analyst (`bstats.report`)**: end-to-end CSV/SQLite ingestion, audit, normality, correlations, model selection, and `REPORT.md` + `charts/*.svg` export.
- **Validated parity**: 133 Blood unit tests (`blood test`), 299 comparative checks vs. **R `4.4.1`** and **Python `3.12`** (`tests/compare/run_compare.py`), SQLite QA harness, and 12-workload benchmarks ([BENCHMARK.md](./BENCHMARK.md)).

## Quick Start

Add `bstats` to `package.blood` (omit `grants` and use `caps: []` if you only call pure math / in-memory SVG):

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

Or clone locally and run the test suite:

```powershell
git clone https://github.com/kaikoukidd/bstats.git
cd bstats
blood test
```

## Pure-Blood SVG Gallery

Generated directly by `bstats.viz` (`blood run blood_stats_examples.main`):

| SARIMA Forecast | STL Decomposition |
|---|---|
| ![SARIMA Forecast](./examples/output/ts_sarima_forecast.svg) | ![STL Decomposition](./examples/output/ts_stl_decomposition.svg) |

| GARCH Volatility | LM 4-Panel Diagnostics |
|---|---|
| ![GARCH Volatility](./examples/output/ts_garch_volatility.svg) | ![LM 4-Panel Diagnostics](./examples/output/reg_lm_diagnostics.svg) |

See [VISUALIZATION.md](./VISUALIZATION.md) for all 27 chart families, `.Light` / `.Dark` / `.Minimal` themes, `CustomTheme`, and label controls.

## Minimal Auto-EDA Example

```blood
namespace my_analysis

pub fn main() -> u8 {
    provide { std.sys.Host } {
        let csv_opts = bstats.report.CsvLoadOptions { delimiter: ',', header: .FirstRow }
        let cfg = bstats.report.AutoEdaConfig {
            target_col: 0,
            seasonal_period: .Some(12),
            forecast_horizon: 12,
            criterion: .Aicc,
        }
        let res = try {
            bstats.report.run_auto_eda_csv("data/sales.csv", "sales", csv_opts, cfg, "report_output")?
        }
        match move res {
            .Ok(exp) => { std.sys.Stdio.println("Report: ${exp.markdown_path}"); 0u8 }
            .Err(err) => { std.sys.Stdio.eprintln("Error: ${std.text.show(err)}"); 1u8 }
        }
    }
}
```

## Verification & Benchmarks

```powershell
blood check                                  # Type, effect, and borrow check
blood lint                                   # Static linter
blood test                                   # 133 Blood unit tests
python tests/compare/run_compare.py          # 299 checks vs R 4.4.1 & Python 3.12
python tests/qa/qa_sqlite_harness.py         # Isolated SQLite QA harness
python benchmarks/run_benchmarks.py          # Multi-language benchmark (Blood/C/R/Python)
blood run blood_stats_examples.main          # Regenerate examples/output/*.svg
```

## Documentation

- [API_REFERENCE.md](./API_REFERENCE.md) — full API signatures, types, errors, effects, and R/Python tolerances.
- [DOCUMENTATION.md](./DOCUMENTATION.md) — complete technical usage guide.
- [VISUALIZATION.md](./VISUALIZATION.md) — 27 SVG chart families, themes (`.Light`, `.Dark`, `.Minimal`, `CustomTheme`), and previews.
- [ARCHITECTURE.md](./ARCHITECTURE.md) — modular DAG design and directory layout.
- [BENCHMARK.md](./BENCHMARK.md) — Blood vs. C vs. R vs. Python benchmark report.
- [llms.txt](./llms.txt) / [llms-full.txt](./llms-full.txt) — compact AI-agent index and full signature reference.
- [CONTRIBUTING.md](./CONTRIBUTING.md) — code, testing, and commit conventions.

## References & License

`bstats` is 100% original Blood source code. Open-source references (R `stats`, `forecast`, `tseries`, `lmtest`, `car`, `MASS`, `urca`, `vars`, SciPy, statsmodels, scikit-learn) are used strictly for numerical validation in `tests/compare/` and `benchmarks/`, and are not bundled. Native ingestion uses `csv` and `bsqlite`.

Licensed under the [MIT License](./LICENSE).
