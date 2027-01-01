# Visualization Guide (`bstats.viz`)

`bstats.viz` provides **27 standalone SVG chart families** written 100% in pure Blood with zero external graphics dependencies.

Every rendering function is **pure** (`caps: []`): it takes numeric arrays or fitted model structs plus a `PlotConfig` and returns an SVG XML `str`. Only `write_svg` performs filesystem I/O (`needs { std.sys.Fs }`).

---

## Configuration & I/O (`src/viz/svg_core.blood`)

```blood
pub enum PlotTheme { Light, Dark, Minimal }
pub enum ColorPalette { Default, OkabeIto, Viridis, Monochrome }
pub enum LegendPos { TopRight, TopLeft, BottomRight, BottomLeft, OutsideRight }

pub struct PlotConfig {
    pub width: f64 = 800.0
    pub height: f64 = 500.0
    pub title: str = ""
    pub subtitle: str = ""
    pub x_label: str = ""
    pub y_label: str = ""
    pub show_grid: bool = true
    pub show_legend: bool = true
    pub legend_pos: LegendPos = .TopRight
    pub legend_title: str = ""
    pub theme: PlotTheme = .Light
    pub palette: ColorPalette = .Default
    pub colors: Vec<str> = []
    pub line_width: f64 = 2.0
    pub point_radius: f64 = 3.5
    pub fill_alpha: f64 = 0.22
    pub x_min: Option<f64> = .None
    pub x_max: Option<f64> = .None
    pub x_step: Option<f64> = .None
    pub y_min: Option<f64> = .None
    pub y_max: Option<f64> = .None
    pub y_step: Option<f64> = .None
    pub max_data_labels: Option<u64> = .None
    pub max_outlier_labels: Option<u64> = .None
    pub show_outliers: Option<bool> = .None
    pub custom_theme: Option<CustomTheme> = .None
}

pub struct CustomTheme {
    pub bg: Option<str> = .None
    pub title: Option<str> = .None
    pub subtitle: Option<str> = .None
    pub label: Option<str> = .None
    pub axis: Option<str> = .None
    pub tick: Option<str> = .None
    pub grid: Option<str> = .None
    pub legend_bg: Option<str> = .None
    pub legend_border: Option<str> = .None
    pub legend_text: Option<str> = .None
    pub panel_bg: Option<str> = .None
    pub panel_border: Option<str> = .None
    pub ink: Option<str> = .None
    pub history: Option<str> = .None
    pub fitted: Option<str> = .None
    pub forecast: Option<str> = .None
    pub forecast_text: Option<str> = .None
    pub outlier: Option<str> = .None
    pub outlier_stroke: Option<str> = .None
    pub outlier_text: Option<str> = .None
    pub ci_fill: Option<str> = .None
    pub divider: Option<str> = .None
}
```

| Helper | Signature | Notes |
|---|---|---|
| `write_svg` | `pub fn write_svg(path: str, svg: str) needs { std.sys.Fs } fails { std.sys.IoError }` | Writes rendered SVG string atomically to disk. |
| `escape_xml` | `pub fn escape_xml(s: str) -> str` | Escapes `&`, `<`, `>`, `"`, `'` for safe XML labels. |
| `calc_max_labels` | `pub fn calc_max_labels(span_px: f64, avg_label_w: f64, user_max: Option<u64>, default_cap: u64) -> u64` | Auto-computes non-crowded label count from pixel span or respects explicit cap. |
| `place_point_label` | `pub fn place_point_label(mut placer: LabelPlacer, px: f64, py: f64, text: str, font_size: f64, pb: PlotBounds, allow_skip: bool) -> Option<(f64, f64, u64)>` | Greedy 8-offset collision-avoidance placer for point data labels. |

> **Security & Bounds (`0.2.0`)**: `PlotConfig.colors` is validated against an allowlist (hex `#rgb`/`#rrggbb`/`#rrggbbaa` or ASCII color names `<= 32` chars) and XML-escaped on emission. `svg_scatter_matrix` caps dimensions at `k <= 12` and subsamples deterministically to keep total `<circle>` elements `<= 20_000`.

---

## 1. Distributions & Diagnostics

| Function | R Equivalent | Signature |
|---|---|---|
| `svg_histogram_kde` | `hist()` + `density()` | `svg_histogram_kde(data: [f64], bins: u64, cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_boxplot` | `boxplot()` | `svg_boxplot(groups: [Vec<f64>], group_labels: [str], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_violin_plot` | `vioplot()` | `svg_violin_plot(groups: [Vec<f64>], group_labels: [str], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_ecdf` | `plot(ecdf(...))` | `svg_ecdf(groups: [Vec<f64>], group_labels: [str], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_qq_plot` | `qqnorm()` + `qqline()` | `svg_qq_plot(data: [f64], cfg: PlotConfig) -> str fails { StatsError }` |

| Histogram + KDE | Boxplot | Q-Q Plot |
|---|---|---|
| ![Histogram + KDE](./examples/output/diag_hist_kde.svg) | ![Boxplot](./examples/output/diag_boxplot.svg) | ![Q-Q Plot](./examples/output/diag_qq.svg) |

| Violin Plot | Empirical CDF |
|---|---|
| ![Violin Plot](./examples/output/diag_violin.svg) | ![Empirical CDF](./examples/output/diag_ecdf.svg) |

---

## 2. Time Series & Forecasting

| Function | R Equivalent | Signature |
|---|---|---|
| `svg_line_series` | `plot(x, y, type="l")` | `svg_line_series(x: [f64], y: [f64], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_multi_line` | `matplot(..., type="l")` | `svg_multi_line(x: [f64], series: [Vec<f64>], labels: [str], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_correlogram` | `acf()` / `pacf()` | `svg_correlogram(values: [f64], n_obs: u64, include_lag0: bool, cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_decomposition` | `plot(stl(...))` / `plot(decompose(...))` | `svg_decomposition(decomp: DecomposeResult, cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_forecast` | `plot(forecast(...))` | `svg_forecast(history: [f64], forecast: [f64], lower_bands: [Vec<f64>], upper_bands: [Vec<f64>], band_labels: [str], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_forecast_xy` | `plot(forecast(...))` (custom X axis) | `svg_forecast_xy(x_history: [f64], history: [f64], x_forecast: [f64], forecast: [f64], lower_bands: [Vec<f64>], upper_bands: [Vec<f64>], band_labels: [str], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_arima_forecast` | `plot(forecast(Arima(...)))` | `svg_arima_forecast(history: [f64], fc: ArimaForecast, cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_forecast_with_fitted` | `plot(forecast(...))` + fitted | `svg_forecast_with_fitted(history: [f64], fitted: [f64], forecast: [f64], lower_bands: [Vec<f64>], upper_bands: [Vec<f64>], band_labels: [str], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_arima_forecast_xy` | `plot(forecast(Arima(...)))` (custom X axis) | `svg_arima_forecast_xy(x_history: [f64], history: [f64], x_forecast: [f64], fc: ArimaForecast, cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_garch_forecast` | `plot(ugarchforecast(...))` | `svg_garch_forecast(history: [f64], fc: GarchForecast, cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_garch_volatility` | `plot(sigma(...))` | `svg_garch_volatility(history_vol: [f64], fc: GarchForecast, cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_irf` | `plot(irf(...))` | `svg_irf(irf_res: IrfResult, impulse_idx: u64, response_idx: u64, var_names: [str], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_fevd` | `plot(fevd(...))` | `svg_fevd(fevd_res: FevdResult, target_idx: u64, var_names: [str], cfg: PlotConfig) -> str fails { StatsError }` |

| Correlogram (ACF/PACF) | STL Decomposition |
|---|---|
| ![ACF](./examples/output/ts_acf.svg) | ![STL Decomposition](./examples/output/ts_stl_decomposition.svg) |

| SARIMA Forecast (Light) | SARIMA Forecast (Dark) | SARIMA Forecast (Minimal) |
|---|---|---|
| ![SARIMA Forecast](./examples/output/ts_sarima_forecast.svg) | ![SARIMA Forecast Dark](./examples/output/ts_sarima_forecast_dark.svg) | ![SARIMA Forecast Minimal](./examples/output/ts_sarima_forecast_minimal.svg) |

| GARCH Volatility | GARCH Return Forecast | Multi-Line (Observed vs STL) |
|---|---|---|
| ![GARCH Volatility](./examples/output/ts_garch_volatility.svg) | ![GARCH Forecast](./examples/output/ts_garch_forecast.svg) | ![Observed vs STL Trend](./examples/output/ts_multi_line.svg) |

| VAR Impulse Response (IRF) | VAR Variance Decomposition (FEVD) |
|---|---|
| ![VAR IRF](./examples/output/ts_var_irf.svg) | ![VAR FEVD](./examples/output/ts_var_fevd.svg) |

---

## 3. Regression & Econometrics

| Function | R Equivalent | Signature |
|---|---|---|
| `svg_scatter_regression` | `plot(x, y); abline(lm)` | `svg_scatter_regression(x: [f64], y: [f64], slope: f64, intercept: f64, cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_residuals_fitted` | `plot(lm, which=1)` | `svg_residuals_fitted(fitted: [f64], residuals: [f64], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_lm_diagnostics` | `par(mfrow=c(2,2)); plot(lm)` | `svg_lm_diagnostics(x: Matrix, model: OlsResult, cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_coef_plot` | `coefplot()` / forest plot | `svg_coef_plot(labels: [str], estimates: [f64], ci_lower: [f64], ci_upper: [f64], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_roc_curve` | `pROC::roc()` | `svg_roc_curve(y_true: [u64], y_score: [f64], cfg: PlotConfig) -> str fails { StatsError }` |

| Scatter + OLS Fit | Residuals vs. Fitted | LM 4-Panel Diagnostics |
|---|---|---|
| ![Scatter + OLS](./examples/output/reg_scatter.svg) | ![Residuals vs Fitted](./examples/output/reg_residuals.svg) | ![LM 4-Panel Diagnostics](./examples/output/reg_lm_diagnostics.svg) |

| Coefficient Forest Plot | ROC Curve |
|---|---|
| ![Coefficient Plot](./examples/output/reg_coef_plot.svg) | ![ROC Curve](./examples/output/reg_roc_curve.svg) |

---

## 4. Multivariate & Exploratory

| Function | R Equivalent | Signature |
|---|---|---|
| `svg_correlation_heatmap` | `corrplot()` / `heatmap(cor)` | `svg_correlation_heatmap(cor: Matrix, labels: [str], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_scatter_matrix` | `pairs()` | `svg_scatter_matrix(columns: [Vec<f64>], labels: [str], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_cluster_2d` | `fviz_cluster()` | `svg_cluster_2d(xs: [f64], ys: [f64], labels: [u64], centroids_x: [f64], centroids_y: [f64], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_scree_plot` | `screeplot()` | `svg_scree_plot(explained_ratio: [f64], cfg: PlotConfig) -> str fails { StatsError }` |
| `svg_bar_chart` | `barplot()` | `svg_bar_chart(labels: [str], values: [f64], ref_line: Option<f64>, cfg: PlotConfig) -> str fails { StatsError }` |

| PCA + K-Means 2D Cluster | Correlation Heatmap | Scatter Matrix |
|---|---|---|
| ![PCA + K-Means 2D Cluster](./examples/output/multi_pca_kmeans.svg) | ![Correlation Heatmap](./examples/output/multi_cor_heatmap.svg) | ![Scatter Matrix](./examples/output/multi_scatter_matrix.svg) |

| PCA Scree Plot | Cluster Mean Bar Chart |
|---|---|
| ![PCA Scree Plot](./examples/output/multi_scree_plot.svg) | ![Bar Chart](./examples/output/multi_bar_chart.svg) |

---

## Minimal Example

```blood
let cfg = bstats.viz.PlotConfig {
    title: "Monthly Sales Histogram",
    x_label: "Sales",
    y_label: "Density",
}
let svg = try { bstats.viz.svg_histogram_kde(data, 12u64, cfg)? }
// Pure string in memory; save with:
// try { bstats.viz.write_svg("hist.svg", svg)? }
```

## Themes, Labels & Custom Styling

- **Built-in themes (`PlotTheme`)**: `.Light` (default), `.Dark` (high-contrast `#0f172a` canvas), and `.Minimal` (clean monochrome-neutral `#ffffff` / `#111827` axes and `#f3f4f6` grid).
- **Custom theme overrides (`CustomTheme`)**: override any subset of colors on top of `cfg.theme`; unspecified `.None` fields inherit from the base theme. All values are validated by `is_valid_svg_color`.
- **Label & outlier controls**: `max_data_labels` / `max_outlier_labels` (`.None` = auto by pixel span, `.Some(0)` = hidden, `.Some(n)` = cap at `n`) and `show_outliers` (`.None` = auto, `.Some(true/false)` = force on/off).

```blood
// Minimal theme + custom forecast accent + explicit label caps
let cfg = bstats.viz.PlotConfig {
    title: "Latency Forecast",
    theme: .Minimal,
    custom_theme: .Some(bstats.viz.CustomTheme {
        bg: .Some("#fafafa"),
        forecast: .Some("#0284c7"),
        forecast_text: .Some("#0369a1"),
    }),
    max_data_labels: .Some(4),
    show_outliers: .Some(true),
}
```

To regenerate all showcase SVGs in `examples/output/`, run:

```powershell
blood run blood_stats_examples.main
```
