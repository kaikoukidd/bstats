#ifndef C_BENCH_WORKLOADS_H
#define C_BENCH_WORKLOADS_H

#include <sqlite3.h>
#include <stddef.h>

/* Shared STL decomposition helpers (defined in timeseries.c) */
void stl_decompose_opts(const double *x, size_t n, size_t period, size_t s_window, int robust,
                        double *trend, double *seasonal, double *remainder);
void stl_decompose(const double *x, size_t n, size_t period, size_t s_window,
                   double *trend, double *seasonal, double *remainder);

/* Core linalg & optim */
int run_linalg_chol_solve(sqlite3 *db, char *parity_buf, size_t buf_sz);
int run_optim_bfgs_rosen(sqlite3 *db, char *parity_buf, size_t buf_sz);

/* Descriptive, distributions, preprocess, metrics */
int run_preprocess_pipeline(sqlite3 *db, char *parity_buf, size_t buf_sz);
int run_descriptive_stats_cor(sqlite3 *db, char *parity_buf, size_t buf_sz);
int run_dist_normal_batch(sqlite3 *db, char *parity_buf, size_t buf_sz);
int run_metrics_eval_batch(sqlite3 *db, char *parity_buf, size_t buf_sz);

/* Hypothesis tests, regression, multivariate */
int run_tests_suite(sqlite3 *db, char *parity_buf, size_t buf_sz);
int run_reg_ols_ridge(sqlite3 *db, char *parity_buf, size_t buf_sz);
int run_multi_pca_kmeans_boot(sqlite3 *db, char *parity_buf, size_t buf_sz);

/* Time series */
int run_ts_stl_arima(sqlite3 *db, char *parity_buf, size_t buf_sz);
int run_ts_garch_11(sqlite3 *db, char *parity_buf, size_t buf_sz);

/* Visualization & Auto-EDA end-to-end */
int run_viz_report_e2e(sqlite3 *db, char *parity_buf, size_t buf_sz);

#endif /* C_BENCH_WORKLOADS_H */
