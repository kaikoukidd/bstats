# BENCHMARK — Blood_Stats vs C vs R vs Python

Benchmark multi-lenguaje reproducible de extremo a extremo ejecutado sobre el mismo dataset sintético en SQLite (`benchmarks/data/bench_dataset.db`), midiendo tiempo de ejecución interno de alta resolución (después de calentamiento), rendimiento (`ops/s`), consultas reales a SQLite y métricas de proceso Windows sin condición de carrera (`GetProcessMemoryInfo` para RAM pico y `GetProcessTimes` para CPU %).

## 1. Entorno de Ejecución y Toolchains

- **Sistema Operativo / Arquitectura**: `Windows 11 (AMD64)` — `AMD64 Family 25 Model 33 Stepping 0, AuthenticAMD`
- **Blood (`Blood_Stats`)**: `blood 0.0.28 (#905363dd, store vintage #b6a0044a)` (compilado con `--release`, usando `bsqlite` + `std.perf.now_ns()`)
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
| `linalg_chol_solve` (core + linalg) | **Blood_Stats** | 2.2186 | 3.3460 | 450.73 | 7.75 | 95.3% | 3 | PASS | Jacobi SVD + doble Cholesky (cholesky+solve_cholesky) puro en Blood (1.6x vs mejor) |
| `linalg_chol_solve` | **C** | 1.4141 | 1.5603 | 707.16 | 5.18 | 90.3% | 3 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `linalg_chol_solve` | **R** | 1.5420 | 1.6134 | 648.51 | 174.57 | 92.8% | 3 | PASS | C/Fortran LAPACK chol + svd(R) thin U/V + bridge libsqlite3; RSS incluye runtime R |
| `linalg_chol_solve` | **Python** | 3.3027 | 3.3254 | 302.78 | 85.89 | 63.5% | 3 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `optim_bfgs_rosen` (optim) | **Blood_Stats** | 0.0046 | 0.0046 | 218128.28 | 6.04 | 87.5% | 0 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.9x vs mejor) |
| `optim_bfgs_rosen` | **C** | 0.0024 | 0.0026 | 417002.74 | 4.52 | 93.8% | 0 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `optim_bfgs_rosen` | **R** | 0.3058 | 1.0754 | 3269.81 | 149.97 | 93.7% | 0 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `optim_bfgs_rosen` | **Python** | 5.4857 | 5.9795 | 182.29 | 82.64 | 67.4% | 0 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `preprocess_pipeline` (preprocess) | **Blood_Stats** | 0.2309 | 0.2455 | 4330.73 | 6.74 | 112.9% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.1x vs mejor) |
| `preprocess_pipeline` | **C** | 0.2157 | 0.2235 | 4636.99 | 4.75 | 94.3% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `preprocess_pipeline` | **R** | 0.5039 | 0.6575 | 1984.59 | 168.68 | 90.2% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `preprocess_pipeline` | **Python** | 0.6029 | 0.6419 | 1658.75 | 82.86 | 72.8% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `descriptive_stats_cor` (descriptive) | **Blood_Stats** | 0.5289 | 0.5574 | 1890.82 | 6.87 | 81.8% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.4x vs mejor) |
| `descriptive_stats_cor` | **C** | 0.3764 | 0.3814 | 2656.79 | 4.84 | 89.6% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `descriptive_stats_cor` | **R** | 0.5377 | 0.5852 | 1859.82 | 158.07 | 95.4% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `descriptive_stats_cor` | **Python** | 1.2238 | 1.2955 | 817.14 | 83.00 | 73.9% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `dist_normal_batch` (distributions) | **Blood_Stats** | 0.2709 | 0.3034 | 3690.94 | 6.56 | 101.6% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.2x vs mejor) |
| `dist_normal_batch` | **C** | 0.2233 | 0.2302 | 4478.95 | 4.75 | 96.7% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `dist_normal_batch` | **R** | 0.3557 | 0.4185 | 2811.03 | 151.75 | 94.0% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `dist_normal_batch` | **Python** | 0.8984 | 0.9412 | 1113.13 | 82.75 | 74.8% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `metrics_eval_batch` (metrics) | **Blood_Stats** | 0.2239 | 0.2300 | 4466.63 | 6.57 | 99.7% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.3x vs mejor) |
| `metrics_eval_batch` | **C** | 0.1724 | 0.1804 | 5801.42 | 4.74 | 97.8% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `metrics_eval_batch` | **R** | 0.2577 | 0.3185 | 3879.91 | 159.50 | 93.5% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `metrics_eval_batch` | **Python** | 0.6290 | 0.6345 | 1589.95 | 83.16 | 72.4% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `tests_suite` (tests) | **Blood_Stats** | 0.3141 | 0.3734 | 3183.67 | 6.88 | 79.2% | 2 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.0x vs mejor) |
| `tests_suite` | **C** | 0.3347 | 0.3633 | 2987.81 | 4.96 | 91.2% | 2 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `tests_suite` | **R** | 2.1529 | 4.8918 | 464.48 | 158.17 | 91.5% | 2 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `tests_suite` | **Python** | 2.2855 | 3.1350 | 437.55 | 84.03 | 64.5% | 2 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `reg_ols_ridge` (regression) | **Blood_Stats** | 0.7281 | 0.7445 | 1373.46 | 6.80 | 77.6% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.7x vs mejor) |
| `reg_ols_ridge` | **C** | 0.4251 | 0.4366 | 2352.45 | 4.74 | 96.3% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `reg_ols_ridge` | **R** | 1.4082 | 1.7035 | 710.14 | 172.97 | 89.9% | 1 | PASS | C/Fortran LAPACK/BLAS + bridge C libsqlite3; RSS incluye runtime R |
| `reg_ols_ridge` | **Python** | 1.2427 | 1.2820 | 804.68 | 84.61 | 80.4% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `ts_stl_arima` (timeseries) | **Blood_Stats** | 22.3029 | 22.8279 | 44.84 | 6.66 | 94.9% | 1 | PASS | AOT nativo; BFGS/Nelder-Mead con gradientes y Hessiano (SEs) en Blood puro (4.6x vs mejor) |
| `ts_stl_arima` | **C** | 4.8723 | 5.1143 | 205.24 | 4.83 | 98.3% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `ts_stl_arima` | **R** | 6.5283 | 11.7730 | 153.18 | 154.57 | 88.6% | 1 | PASS | C/Fortran LAPACK/BLAS + bridge C libsqlite3; RSS incluye runtime R |
| `ts_stl_arima` | **Python** | 49.3900 | 49.8725 | 20.25 | 83.10 | 82.9% | 1 | PASS | Bucle Kalman/QML/AICc en Python puro dentro de SciPy BFGS (cuello de botella de intérprete) |
| `ts_garch_11` (timeseries) | **Blood_Stats** | 20.7144 | 20.8300 | 48.28 | 6.68 | 96.0% | 1 | PASS | AOT nativo; BFGS/Nelder-Mead con gradientes y Hessiano (SEs) en Blood puro (1.2x vs mejor) |
| `ts_garch_11` | **C** | 17.7178 | 17.8178 | 56.44 | 4.75 | 96.6% | 1 | PASS | Multi-start BFGS por diferencias finitas en C (-O2); sin BLAS ni Hessiano SE |
| `ts_garch_11` | **R** | 105.3149 | 109.9498 | 9.50 | 155.05 | 95.4% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `ts_garch_11` | **Python** | 211.2510 | 212.8083 | 4.73 | 82.11 | 93.4% | 1 | PASS | Bucle Kalman/QML/AICc en Python puro dentro de SciPy BFGS (cuello de botella de intérprete) |
| `multi_pca_kmeans_boot` (multivariate + resampling) | **Blood_Stats** | 2.2576 | 2.3486 | 442.94 | 6.85 | 101.9% | 1 | PASS | Binario AOT nativo + bsqlite sin runtime externo (1.7x vs mejor) |
| `multi_pca_kmeans_boot` | **C** | 1.2932 | 1.3167 | 773.30 | 4.75 | 100.3% | 1 | PASS | Binario nativo gcc -O2 + libsqlite3 directo (baseline nativo) |
| `multi_pca_kmeans_boot` | **R** | 14.7996 | 22.9492 | 67.57 | 172.66 | 94.4% | 1 | PASS | Runtime R 4.4.1 vectorizado + bridge C libsqlite3; RSS incluye intérprete |
| `multi_pca_kmeans_boot` | **Python** | 4.9832 | 5.1535 | 200.68 | 87.69 | 70.9% | 1 | PASS | NumPy/SciPy C-vectorizado + sqlite3 stdlib; RSS incluye runtime Python |
| `viz_report_e2e` (viz + report) | **Blood_Stats** | 188.1044 | 268.0780 | 5.32 | 7.08 | 94.9% | 1 | PASS | AutoEDA 6 etapas: auditoría, STL robusto, 10 modelos AICc, 5 SVGs detallados + MD (5.6x vs mejor) |
| `viz_report_e2e` | **C** | 33.5727 | 35.1339 | 29.79 | 4.95 | 97.5% | 1 | PASS | Pipeline 6 etapas (STL robusto + 10 modelos AICc + 5 SVGs base + MD) en C (-O2) |
| `viz_report_e2e` | **R** | 101.4537 | 103.4010 | 9.86 | 167.46 | 96.8% | 1 | PASS | Pipeline 6 etapas (STL robusto + 10 modelos AICc + 5 SVGs + MD); RSS incluye runtime R |
| `viz_report_e2e` | **Python** | 1851.1495 | 2129.0502 | 0.54 | 83.38 | 98.5% | 1 | PASS | Bucle Kalman/QML/AICc en Python puro dentro de SciPy BFGS (cuello de botella de intérprete) |

## 4. Análisis de Resultados, Cuellos de Botella y Conclusiones

- **Blood_Stats**: rango de latencia `0.0046 ms – 188.1044 ms`, RAM pico mediana `6.80 MB` (máx `7.75 MB`).
- **C**: rango de latencia `0.0024 ms – 33.5727 ms`, RAM pico mediana `4.75 MB` (máx `5.18 MB`).
- **R**: rango de latencia `0.2577 ms – 105.3149 ms`, RAM pico mediana `159.50 MB` (máx `174.57 MB`).
- **Python**: rango de latencia `0.6029 ms – 1851.1495 ms`, RAM pico mediana `83.16 MB` (máx `87.69 MB`).

### Principales Cuellos de Botella Detectados y Diferencias Algorítmicas
1. **Modelado iterativo no lineal (`ts_stl_arima`, `ts_garch_11`)**: En `Blood_Stats`, `arima_fit`, `sarima_fit` y `garch_fit` ejecutan múltiples arranques Nelder-Mead + BFGS con gradientes por diferencias finitas, evaluación completa de matrices del filtro de Kalman en Blood puro y **cálculo de matriz Hessiana numérica para errores estándar (`se`)** (trabajo adicional que C y Python omiten al reportar solo estimaciones puntuales MLE/QML). En Python, el bucle temporal de Kalman/GARCH en bytecode de CPython dentro de `scipy.optimize.minimize` domina la latencia frente al mismo código compilado a máquina en C (`-O2`) y Blood AOT (`--release`).
2. **Álgebra lineal densa (`linalg_chol_solve`, `multi_pca_kmeans_boot`)**: R (`LAPACK`/`BLAS`, usando `chol(A)` y `svd(R)` thin U/V) y NumPy/SciPy (`OpenBLAS`/`LAPACK`) delegan `svd` y `cholesky` a rutinas vectorizadas AVX2 en C/Fortran. `Blood_Stats` utiliza Jacobi SVD nativo en Blood puro para garantizar cero dependencias externas y además ejecuta la factorización Cholesky dos veces en `linalg_chol_solve` (una explícita en `cholesky(A)` para medir el factor `L` y otra interna dentro de `solve_cholesky(A, b)`).
3. **Pipeline `viz_report_e2e` alineado (6 etapas)**: Los 4 lenguajes ejecutan las mismas 6 etapas (auditoría de columna + detección IQR 1.5 y re-imputación lineal, normalidad/momentos JB/SW, correlación Pearson + Spearman, STL robusto `n_outer=15`, pruebas ADF + KPSS, selección AICc de 10 modelos candidatos entre SES/Holt/Holt-Damped/Holt-Winters Aditivo/4 ARIMA/2 SARIMA, generación de 5 strings SVG y documento Markdown de 6 secciones). La diferencia restante radica en que `auto_eda` de `Blood_Stats` renderiza SVGs estilizados completos (`PlotConfig`, KDE, grillas, polígonos de intervalo de confianza y ejes) y tablas Markdown extensas con SEs Hessianos, mientras que C, R y Python generan el esqueleto XML válido equivalente de los 5 SVGs y resumen Markdown sin inversión Hessiana en los 10 candidatos.
4. **Sobrecarga de arranque y memoria (RSS)**: Los binarios AOT nativos (`Blood_Stats` y `C`) operan con una huella de RAM pico muy inferior a R 4.4.1 (`Rscript.exe` real de x64) y Python 3.12 + NumPy/SciPy, los cuales cargan intérpretes y librerías compartidas en cada proceso.
5. **Serialización/materialización SQLite**: En cargas rápidas (`preprocess_pipeline`, `dist_normal_batch`, `metrics_eval_batch`), la lectura y materialización de filas SQLite representa una fracción sustancial del tiempo total en los 4 lenguajes.

### Paridad Numérica Verificada
Todas las cargas verificaron paridad numérica dentro de las tolerancias documentadas en `SPEC.md §4.2` (`1e-9`–`1e-8` en descriptiva/distribuciones/métricas/álgebra lineal, `1e-6` en regresión/PCA, `1e-5` en pruebas de hipótesis incluyendo `dw_p`, `1e-4` en STL, `2e-2` en MLE/QML de ARMA/GARCH, `0.25` rel / `0.02` abs en `boot_se` entre PRNGs independientes, y paridad en `fc0` + 10 candidatos + 5 SVGs + Markdown en `viz_report_e2e`).
