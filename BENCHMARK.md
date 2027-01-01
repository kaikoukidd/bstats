# BENCHMARK — BStats vs C vs R vs Python

Benchmark multi-lenguaje reproducible de extremo a extremo ejecutado sobre el mismo dataset sintético en SQLite (`benchmarks/data/bench_dataset.db`), midiendo tiempo de ejecución interno de alta resolución (después de calentamiento), rendimiento (`ops/s`), consultas reales a SQLite y métricas de proceso Windows sin condición de carrera (`GetProcessMemoryInfo` para RAM pico y `GetProcessTimes` para CPU %).

## 1. Entorno de Ejecución y Toolchains

- **Sistema Operativo / Arquitectura**: `Windows 11 (AMD64)` — `AMD64 Family 25 Model 33 Stepping 0, AuthenticAMD`
- **Blood (`bstats`)**: `blood 0.0.28 (#905363dd, store vintage #b6a0044a)` (compilado con `--release`, usando `bsqlite` + `std.perf.now_ns()`)
- **C**: `gcc.exe (GCC) 13.2.0` (`-O2 -lsqlite3 -lm`, `QueryPerformanceCounter`)
- **R**: `Rscript (R) version 4.4.1 (2024-06-14)` (`stats`, `forecast`, `tseries`, `lmtest`, `r_sqlite_bridge.dll` sobre `libsqlite3`, `microbenchmark::get_nanotime()`)
- **Python**: `Python 3.12.10` (`sqlite3`, `numpy 1.26.4`, `scipy 1.15.3`, `time.perf_counter_ns()`)

## 2. Dataset Sintético Reproducible y Protocolo SQLite

Generado de forma determinista por `benchmarks/generate_dataset.py` con semilla `np.random.default_rng(20260101)` en `benchmarks/data/bench_dataset.db`:

| Tabla | Filas | Uso en Benchmark | Consulta SQL exacta |
|---|---|---|---|
| `spd_matrix`, `spd_rhs`, `rect_matrix` | 4096, 64, 2400 | `linalg_chol_solve` | `SELECT row_idx, col_idx, val FROM spd_matrix ORDER BY row_idx, col_idx` (+ `spd_rhs`, `rect_matrix`) |
| `preprocess_series` | 1000 (25 NULL, 15 outliers) | `preprocess_pipeline` | `SELECT idx, val FROM preprocess_series ORDER BY idx` |
| `panel_data` | 1000 x 8 cols | `descriptive_stats_cor`, `metrics_eval_batch`, `reg_ols_ridge`, `multi_pca_kmeans_boot`, `tests_suite` | `SELECT y, x1, x2, x3, x4, x5 FROM panel_data ORDER BY idx` (`y, y_pred` para métricas; `idx < 200` para DW) |
| `dist_inputs` | 1000 | `dist_normal_batch` | `SELECT x, p FROM dist_inputs ORDER BY idx` |
| `twosample_data` | 400 (200 + 200) | `tests_suite` | `SELECT grp, val FROM twosample_data ORDER BY grp, idx` |
| `timeseries_monthly` | 240 | `ts_stl_arima`, `viz_report_e2e` | `SELECT y FROM timeseries_monthly ORDER BY t` (`SELECT y, x_cov ...` en `viz_report_e2e`) |
| `garch_returns` | 500 | `ts_garch_11` | `SELECT ret FROM garch_returns ORDER BY t` |

### Protocolo de Medición
- Cada combinación `(función, lenguaje)` se ejecuta en un proceso hijo aislado (`subprocess.Popen`), abriendo SQLite en modo solo lectura.
- Cada corrida realiza **3 iteraciones de calentamiento + 10 lotes cronometrados**, calibrando el número de repeticiones internas `K` por lote para que cada lote dure ≥ 15 ms (≥ 150 ms medidos en total).
- Los tiempos `avg_ms` / `max_ms` y `ops/s` provienen de relojes internos de nanosegundos tras el arranque; `RAM pico (MB)` y `CPU (%)` provienen de los contadores Win32 del proceso completo (incluyendo el RSS base del intérprete en R ~90–120 MB y Python ~55–70 MB frente a binarios nativos AOT en Blood y C).

## 3. Tabla Comparativa por Función y Lenguaje

| Función | Lenguaje | Tiempo prom (ms) | Tiempo máx (ms) | Rendimiento (ops/s) | RAM pico (MB) | CPU (%) | Queries BD | Paridad verificada | Conclusiones / Cuellos de botella |
|---|---|---:|---:|---:|---:|---:|---:|:---:|---|
| `linalg_chol_solve` (core + linalg) | **bstats** | 1.7439 | 1.8546 | 573.44 | 7.76 | 93.2% | 3 | PASS | Jacobi SVD + doble Cholesky (cholesky+solve_cholesky) puro en Blood (1.2x vs mejor) |
| `linalg_chol_solve` | **C** | 1.4975 | 1.5281 | 667.79 | 5.25 | 93.8% | 3 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `linalg_chol_solve` | **R** | 1.5586 | 1.6302 | 641.62 | 178.84 | 95.2% | 3 | PASS | C/Fortran LAPACK chol + svd(R) thin U/V + bridge libsqlite3; RSS incluye runtime R |
| `linalg_chol_solve` | **Python** | 3.2434 | 3.4646 | 308.32 | 85.82 | 75.2% | 3 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `optim_bfgs_rosen` (optim) | **bstats** | 0.0046 | 0.0065 | 215487.06 | 6.03 | 107.7% | 0 | PASS | Binario AOT nativo + bsqlite sin runtime externo (2.0x vs mejor) |
| `optim_bfgs_rosen` | **C** | 0.0024 | 0.0025 | 422148.31 | 4.58 | 96.1% | 0 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `optim_bfgs_rosen` | **R** | 0.3139 | 1.1622 | 3185.49 | 150.65 | 93.1% | 0 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `optim_bfgs_rosen` | **Python** | 5.3053 | 5.3489 | 188.49 | 82.65 | 74.8% | 0 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `preprocess_pipeline` (preprocess) | **bstats** | 0.2163 | 0.2207 | 4623.54 | 6.73 | 100.8% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.0x vs mejor) |
| `preprocess_pipeline` | **C** | 0.2073 | 0.2121 | 4824.17 | 4.80 | 95.1% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `preprocess_pipeline` | **R** | 0.4870 | 0.5646 | 2053.37 | 169.06 | 92.0% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `preprocess_pipeline` | **Python** | 0.6146 | 0.8351 | 1627.01 | 82.06 | 69.6% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `descriptive_stats_cor` (descriptive) | **bstats** | 0.4803 | 0.5161 | 2082.18 | 6.81 | 88.7% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.3x vs mejor) |
| `descriptive_stats_cor` | **C** | 0.3697 | 0.3864 | 2704.99 | 4.80 | 97.0% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `descriptive_stats_cor` | **R** | 0.5176 | 0.5803 | 1931.92 | 157.30 | 93.5% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `descriptive_stats_cor` | **Python** | 1.1460 | 1.1928 | 872.59 | 82.35 | 76.4% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `dist_normal_batch` (distributions) | **bstats** | 0.2566 | 0.2609 | 3896.89 | 6.60 | 90.5% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.2x vs mejor) |
| `dist_normal_batch` | **C** | 0.2165 | 0.2183 | 4619.76 | 4.81 | 94.5% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `dist_normal_batch` | **R** | 0.3374 | 0.3907 | 2963.47 | 152.20 | 86.3% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `dist_normal_batch` | **Python** | 0.8668 | 0.8884 | 1153.68 | 82.86 | 70.7% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `metrics_eval_batch` (metrics) | **bstats** | 0.2176 | 0.2237 | 4595.54 | 6.60 | 98.5% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.3x vs mejor) |
| `metrics_eval_batch` | **C** | 0.1671 | 0.1701 | 5986.00 | 4.81 | 90.6% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `metrics_eval_batch` | **R** | 0.2456 | 0.2982 | 4071.42 | 160.73 | 92.7% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `metrics_eval_batch` | **Python** | 0.6210 | 0.6266 | 1610.39 | 83.26 | 78.3% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `tests_suite` (tests) | **bstats** | 0.2925 | 0.3086 | 3419.33 | 6.90 | 85.3% | 2 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.0x vs mejor) |
| `tests_suite` | **C** | 0.3274 | 0.3534 | 3053.95 | 5.02 | 92.5% | 2 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `tests_suite` | **R** | 2.0899 | 4.3029 | 478.50 | 158.65 | 94.9% | 2 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `tests_suite` | **Python** | 2.1783 | 2.9112 | 459.07 | 84.26 | 83.5% | 2 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `reg_ols_ridge` (regression) | **bstats** | 0.6852 | 0.7316 | 1459.51 | 6.83 | 91.2% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.6x vs mejor) |
| `reg_ols_ridge` | **C** | 0.4206 | 0.4320 | 2377.43 | 4.80 | 92.2% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `reg_ols_ridge` | **R** | 1.3901 | 1.6710 | 719.36 | 175.50 | 92.6% | 1 | PASS | C/Fortran LAPACK/BLAS + bridge C libsqlite3; RSS incluye runtime R |
| `reg_ols_ridge` | **Python** | 1.1935 | 1.2046 | 837.84 | 83.34 | 74.5% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `ts_stl_arima` (timeseries) | **bstats** | 21.1052 | 21.7108 | 47.38 | 6.67 | 105.0% | 1 | PASS | AOT nativo; BFGS/Nelder-Mead con gradientes y Hessiano (SEs) en Blood puro (4.4x vs mejor) |
| `ts_stl_arima` | **C** | 4.7660 | 4.7811 | 209.82 | 4.90 | 93.4% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `ts_stl_arima` | **R** | 6.4115 | 11.2759 | 155.97 | 155.19 | 92.9% | 1 | PASS | C/Fortran LAPACK/BLAS + bridge C libsqlite3; RSS incluye runtime R |
| `ts_stl_arima` | **Python** | 49.3327 | 50.3829 | 20.27 | 83.19 | 85.9% | 1 | PASS | Bucle Kalman/QML/AICc en Python puro dentro de SciPy BFGS (cuello de botella de intérprete) |
| `ts_garch_11` (timeseries) | **bstats** | 20.6331 | 21.1831 | 48.47 | 6.70 | 91.2% | 1 | PASS | AOT nativo; BFGS/Nelder-Mead con gradientes y Hessiano (SEs) en Blood puro (1.2x vs mejor) |
| `ts_garch_11` | **C** | 17.5803 | 17.6190 | 56.88 | 4.81 | 96.9% | 1 | PASS | Multi-start BFGS por diferencias finitas en C (-O2); sin BLAS ni Hessiano SE |
| `ts_garch_11` | **R** | 102.8350 | 104.0773 | 9.72 | 155.45 | 93.8% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `ts_garch_11` | **Python** | 207.8453 | 215.8530 | 4.81 | 82.32 | 91.9% | 1 | PASS | Bucle Kalman/QML/AICc en Python puro dentro de SciPy BFGS (cuello de botella de intérprete) |
| `multi_pca_kmeans_boot` (multivariate + resampling) | **bstats** | 2.0072 | 2.0486 | 498.19 | 6.85 | 93.0% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.6x vs mejor) |
| `multi_pca_kmeans_boot` | **C** | 1.2640 | 1.2826 | 791.13 | 4.80 | 92.7% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `multi_pca_kmeans_boot` | **R** | 14.5573 | 22.5353 | 68.69 | 172.85 | 93.9% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `multi_pca_kmeans_boot` | **Python** | 4.9073 | 5.1135 | 203.78 | 87.65 | 83.5% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `viz_report_e2e` (viz + report) | **bstats** | 159.2200 | 161.3955 | 6.28 | 7.07 | 99.4% | 1 | PASS | AutoEDA 6 etapas: auditoría, STL robusto, 10 modelos AICc, 5 SVGs detallados + MD (4.9x vs mejor) |
| `viz_report_e2e` | **C** | 32.4703 | 33.4840 | 30.80 | 4.94 | 96.5% | 1 | PASS | Pipeline 6 etapas (STL robusto + 10 modelos AICc + 5 SVGs base + MD) en C (-O2) |
| `viz_report_e2e` | **R** | 97.7844 | 98.5592 | 10.23 | 168.22 | 94.2% | 1 | PASS | Pipeline 6 etapas (STL robusto + 10 modelos AICc + 5 SVGs + MD); RSS incluye runtime R |
| `viz_report_e2e` | **Python** | 1746.3528 | 1779.6340 | 0.57 | 83.22 | 98.5% | 1 | PASS | Bucle Kalman/QML/AICc en Python puro dentro de SciPy BFGS (cuello de botella de intérprete) |

## 4. Análisis de Resultados, Cuellos de Botella y Conclusiones

- **bstats**: rango de latencia `0.0046 ms – 159.2200 ms`, RAM pico mediana `6.81 MB` (máx `7.76 MB`).
- **C**: rango de latencia `0.0024 ms – 32.4703 ms`, RAM pico mediana `4.81 MB` (máx `5.25 MB`).
- **R**: rango de latencia `0.2456 ms – 102.8350 ms`, RAM pico mediana `160.73 MB` (máx `178.84 MB`).
- **Python**: rango de latencia `0.6146 ms – 1746.3528 ms`, RAM pico mediana `83.22 MB` (máx `87.65 MB`).

### Principales Cuellos de Botella Detectados y Diferencias Algorítmicas
1. **Modelado iterativo no lineal (`ts_stl_arima`, `ts_garch_11`)**: En `bstats`, `arima_fit`, `sarima_fit` y `garch_fit` ejecutan múltiples arranques Nelder-Mead + BFGS con gradientes por diferencias finitas, evaluación completa de matrices del filtro de Kalman en Blood puro y **cálculo de matriz Hessiana numérica para errores estándar (`se`)** (trabajo adicional que C y Python omiten al reportar solo estimaciones puntuales MLE/QML). En Python, el bucle temporal de Kalman/GARCH en bytecode de CPython dentro de `scipy.optimize.minimize` domina la latencia frente al mismo código compilado a máquina en C (`-O2`) y Blood AOT (`--release`).
2. **Álgebra lineal densa (`linalg_chol_solve`, `multi_pca_kmeans_boot`)**: R (`LAPACK`/`BLAS`, usando `chol(A)` y `svd(R)` thin U/V) y NumPy/SciPy (`OpenBLAS`/`LAPACK`) delegan `svd` y `cholesky` a rutinas vectorizadas AVX2 en C/Fortran. `bstats` utiliza Jacobi SVD nativo en Blood puro para garantizar cero dependencias externas y además ejecuta la factorización Cholesky dos veces en `linalg_chol_solve` (una explícita en `cholesky(A)` para medir el factor `L` y otra interna dentro de `solve_cholesky(A, b)`).
3. **Pipeline `viz_report_e2e` alineado (6 etapas)**: Los 4 lenguajes ejecutan las mismas 6 etapas (auditoría de columna + detección IQR 1.5 y re-imputación lineal, normalidad/momentos JB/SW, correlación Pearson + Spearman, STL robusto `n_outer=15`, pruebas ADF + KPSS, selección AICc de 10 modelos candidatos entre SES/Holt/Holt-Damped/Holt-Winters Aditivo/4 ARIMA/2 SARIMA, generación de 5 strings SVG y documento Markdown de 6 secciones). La diferencia restante radica en que `auto_eda` de `bstats` renderiza SVGs estilizados completos (`PlotConfig`, KDE, grillas, polígonos de intervalo de confianza y ejes) y tablas Markdown extensas con SEs Hessianos, mientras que C, R y Python generan el esqueleto XML válido equivalente de los 5 SVGs y resumen Markdown sin inversión Hessiana en los 10 candidatos.
4. **Sobrecarga de arranque y memoria (RSS)**: Los binarios AOT nativos (`bstats` y `C`) operan con una huella de RAM pico muy inferior a R 4.4.1 (`Rscript.exe` real de x64) y Python 3.12 + NumPy/SciPy, los cuales cargan intérpretes y librerías compartidas en cada proceso.
5. **Serialización/materialización SQLite**: En cargas rápidas (`preprocess_pipeline`, `dist_normal_batch`, `metrics_eval_batch`), la lectura y materialización de filas SQLite representa una fracción sustancial del tiempo total en los 4 lenguajes.

### Paridad Numérica Verificada
Todas las cargas verificaron paridad numérica dentro de las tolerancias documentadas en `SPEC.md §4.2` (`1e-9`–`1e-8` en descriptiva/distribuciones/métricas/álgebra lineal, `1e-6` en regresión/PCA, `1e-5` en pruebas de hipótesis incluyendo `dw_p`, `1e-4` en STL, `2e-2` en MLE/QML de ARMA/GARCH, `0.25` rel / `0.02` abs en `boot_se` entre PRNGs independientes, y paridad en `fc0` + 10 candidatos + 5 SVGs + Markdown en `viz_report_e2e`).
