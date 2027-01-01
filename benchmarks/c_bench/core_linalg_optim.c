#define _CRT_SECURE_NO_WARNINGS
#include "common.h"
#include "workloads.h"

#include <stdio.h>
#include <stdlib.h>

static double rosen_fn(const double *x, void *ctx) {
    (void)ctx;
    double a = 1.0 - x[0], b = x[1] - x[0] * x[0];
    return a * a + 100.0 * b * b;
}

int run_linalg_chol_solve(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *ca[3], *cb[2], *cr[3];
    size_t na = query_doubles(db, "SELECT row_idx, col_idx, val FROM spd_matrix ORDER BY row_idx, col_idx", 3, ca);
    size_t nb = query_doubles(db, "SELECT idx, b FROM spd_rhs ORDER BY idx", 2, cb);
    size_t nr = query_doubles(db, "SELECT row_idx, col_idx, val FROM rect_matrix ORDER BY row_idx, col_idx", 3, cr);
    (void)na; (void)nb; (void)nr;
    double *L = (double *)malloc(64 * 64 * sizeof(double));
    double *x = (double *)malloc(64 * sizeof(double));
    double *U = (double *)malloc(200 * 12 * sizeof(double));
    double *S = (double *)malloc(12 * sizeof(double));
    double *V = (double *)malloc(12 * 12 * sizeof(double));
    cholesky_decomp(64, ca[2], L);
    solve_cholesky(64, L, cb[1], x);
    jacobi_svd(200, 12, cr[2], U, S, V);
    double x_norm = 0.0, s_sum = 0.0;
    for (int i = 0; i < 64; i++) x_norm += x[i] * x[i];
    x_norm = sqrt(x_norm);
    for (int i = 0; i < 12; i++) s_sum += S[i];
    snprintf(parity_buf, buf_sz,
        "{\"x_head\":[%.16g,%.16g,%.16g,%.16g,%.16g],\"s_head\":[%.16g,%.16g,%.16g,%.16g,%.16g],\"x_norm\":%.16g,\"s_sum\":%.16g}",
        x[0], x[1], x[2], x[3], x[4], S[0], S[1], S[2], S[3], S[4], x_norm, s_sum);
    free(L); free(x); free(U); free(S); free(V);
    for (int i = 0; i < 3; i++) { free(ca[i]); free(cr[i]); }
    for (int i = 0; i < 2; i++) free(cb[i]);
    return 3;
}

int run_optim_bfgs_rosen(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    (void)db;
    double p[2] = {-1.2, 1.0};
    double v = bfgs_minimize(2, p, rosen_fn, NULL, 1e-8, 1e-8, 1e-6, 1000);
    snprintf(parity_buf, buf_sz, "{\"params\":[%.16g,%.16g],\"value\":%.16g}", p[0], p[1], v);
    return 0;
}
