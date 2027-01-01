#define _CRT_SECURE_NO_WARNINGS
#include "common.h"
#include "workloads.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static double dw_pvalue_normal(size_t n, size_t k, const double *X, double dw) {
    double *xtx = (double *)calloc(k * k, sizeof(double));
    double *q1 = (double *)calloc(k * k, sizeof(double));
    double *ax = (double *)malloc(n * k * sizeof(double));
    for (size_t j = 0; j < k; j++) {
        ax[0 * k + j] = X[0 * k + j] - X[1 * k + j];
        ax[(n - 1) * k + j] = X[(n - 1) * k + j] - X[(n - 2) * k + j];
        for (size_t i = 1; i + 1 < n; i++) ax[i * k + j] = -X[(i - 1) * k + j] + 2.0 * X[i * k + j] - X[(i + 1) * k + j];
    }
    for (size_t i = 0; i < n; i++) {
        for (size_t a = 0; a < k; a++) {
            for (size_t b = 0; b < k; b++) xtx[a * k + b] += X[i * k + a] * X[i * k + b];
        }
    }
    for (size_t col = 0; col < k; col++) {
        double *A = (double *)malloc(k * k * sizeof(double));
        double *rhs = (double *)calloc(k, sizeof(double));
        double *sol = (double *)malloc(k * sizeof(double));
        memcpy(A, xtx, k * k * sizeof(double));
        rhs[col] = 1.0;
        solve_linear(k, A, rhs, sol);
        for (size_t r = 0; r < k; r++) q1[r * k + col] = sol[r];
        free(A); free(rhs); free(sol);
    }
    double *xt_ax = (double *)calloc(k * k, sizeof(double));
    double *ax_t_ax = (double *)calloc(k * k, sizeof(double));
    for (size_t i = 0; i < n; i++) {
        for (size_t a = 0; a < k; a++) {
            for (size_t b = 0; b < k; b++) {
                xt_ax[a * k + b] += X[i * k + a] * ax[i * k + b];
                ax_t_ax[a * k + b] += ax[i * k + a] * ax[i * k + b];
            }
        }
    }
    double *xaxq = (double *)calloc(k * k, sizeof(double));
    double *axq = (double *)calloc(k * k, sizeof(double));
    for (size_t i = 0; i < k; i++) {
        for (size_t j = 0; j < k; j++) {
            for (size_t m = 0; m < k; m++) {
                xaxq[i * k + j] += xt_ax[i * k + m] * q1[m * k + j];
                axq[i * k + j] += ax_t_ax[i * k + m] * q1[m * k + j];
            }
        }
    }
    double tr1 = 0.0, tr2 = 0.0, tr3 = 0.0;
    for (size_t i = 0; i < k; i++) {
        tr1 += xaxq[i * k + i];
        tr2 += axq[i * k + i];
        for (size_t m = 0; m < k; m++) tr3 += xaxq[i * k + m] * xaxq[m * k + i];
    }
    double nf = (double)n, df_res = (double)(n - k);
    double p_term = 2.0 * (nf - 1.0) - tr1;
    double q_term = 2.0 * (3.0 * nf - 4.0) - 2.0 * tr2 + tr3;
    double dmean = p_term / df_res;
    double dvar = (2.0 / (df_res * (df_res + 2.0))) * (q_term - p_term * dmean);
    double dsd = (dvar > 0.0) ? sqrt(dvar) : 1e-12;
    free(xtx); free(q1); free(ax); free(xt_ax); free(ax_t_ax); free(xaxq); free(axq);
    return 2.0 * pnorm_upper_val(fabs(dw - dmean), 0.0, dsd);
}

int run_tests_suite(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *cts[2], *cpan[6];
    size_t nts = query_doubles(db, "SELECT grp, val FROM twosample_data ORDER BY grp, idx", 2, cts);
    size_t npan = query_doubles(db, "SELECT y, x1, x2, x3, x4, x5 FROM panel_data WHERE idx < 200 ORDER BY idx", 6, cpan);
    double *g1 = (double *)malloc(nts * sizeof(double));
    double *g2 = (double *)malloc(nts * sizeof(double));
    size_t n1 = 0, n2 = 0;
    for (size_t i = 0; i < nts; i++) {
        if (cts[0][i] < 0.5) g1[n1++] = cts[1][i]; else g2[n2++] = cts[1][i];
    }
    double sw_stat = 0.0, sw_p = 0.0;
    shapiro_wilk(g1, n1, &sw_stat, &sw_p);
    double m1 = vec_mean(g1, n1), m2 = vec_mean(g2, n2);
    double s1 = vec_sd(g1, n1, 1.0), s2 = vec_sd(g2, n2, 1.0);
    double se1 = (s1 * s1) / (double)n1, se2 = (s2 * s2) / (double)n2, se_tot = se1 + se2;
    double t_stat = (m1 - m2) / sqrt(se_tot);
    double df = (se_tot * se_tot) / ((se1 * se1) / (double)(n1 - 1) + (se2 * se2) / (double)(n2 - 1));
    double t_p = 2.0 * pt_val(-fabs(t_stat), df);

    double *X = (double *)malloc(npan * 6 * sizeof(double));
    for (size_t i = 0; i < npan; i++) {
        X[i * 6 + 0] = 1.0;
        for (int j = 1; j < 6; j++) X[i * 6 + j] = cpan[j][i];
    }
    double beta[6];
    qr_ols(npan, 6, X, cpan[0], beta, NULL);
    double *resid = (double *)malloc(npan * sizeof(double));
    double ss_res = 0.0, ss_diff = 0.0;
    for (size_t i = 0; i < npan; i++) {
        double fit = 0.0;
        for (int j = 0; j < 6; j++) fit += X[i * 6 + j] * beta[j];
        resid[i] = cpan[0][i] - fit;
        ss_res += resid[i] * resid[i];
        if (i > 0) { double d = resid[i] - resid[i - 1]; ss_diff += d * d; }
    }
    double dw_stat = ss_diff / ss_res;
    double dw_p = dw_pvalue_normal(npan, 6, X, dw_stat);
    snprintf(parity_buf, buf_sz,
        "{\"sw_stat\":%.16g,\"sw_p\":%.16g,\"t_stat\":%.16g,\"t_p\":%.16g,\"dw_stat\":%.16g,\"dw_p\":%.16g}",
        sw_stat, sw_p, t_stat, t_p, dw_stat, dw_p);
    free(g1); free(g2); free(X); free(resid);
    free(cts[0]); free(cts[1]);
    for (int j = 0; j < 6; j++) free(cpan[j]);
    return 2;
}

int run_reg_ols_ridge(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *c[6];
    size_t n = query_doubles(db, "SELECT y, x1, x2, x3, x4, x5 FROM panel_data ORDER BY idx", 6, c);
    double *X = (double *)malloc(n * 6 * sizeof(double));
    for (size_t i = 0; i < n; i++) {
        X[i * 6 + 0] = 1.0;
        for (int j = 1; j < 6; j++) X[i * 6 + j] = c[j][i];
    }
    double beta[6];
    qr_ols(n, 6, X, c[0], beta, NULL);
    double ym = vec_mean(c[0], n), rss = 0.0, tss = 0.0;
    for (size_t i = 0; i < n; i++) {
        double fit = 0.0;
        for (int j = 0; j < 6; j++) fit += X[i * 6 + j] * beta[j];
        double e = c[0][i] - fit, dy = c[0][i] - ym;
        rss += e * e; tss += dy * dy;
    }
    double r2 = 1.0 - rss / tss;

    double xm[5], xs[5];
    for (int j = 0; j < 5; j++) { xm[j] = vec_mean(c[j + 1], n); xs[j] = vec_sd(c[j + 1], n, 0.0); }
    double *Z = (double *)malloc(n * 5 * sizeof(double));
    double *yc = (double *)malloc(n * sizeof(double));
    for (size_t i = 0; i < n; i++) {
        yc[i] = c[0][i] - ym;
        for (int j = 0; j < 5; j++) Z[i * 5 + j] = (c[j + 1][i] - xm[j]) / xs[j];
    }
    double ztz[25] = {0}, zty[5] = {0}, b_s[5];
    for (size_t i = 0; i < n; i++) {
        for (int j = 0; j < 5; j++) {
            zty[j] += Z[i * 5 + j] * yc[i];
            for (int k = 0; k < 5; k++) ztz[j * 5 + k] += Z[i * 5 + j] * Z[i * 5 + k];
        }
    }
    for (int j = 0; j < 5; j++) ztz[j * 5 + j] += (double)n * 0.5;
    solve_linear(5, ztz, zty, b_s);
    double b_r[5], b0_r = ym;
    for (int j = 0; j < 5; j++) { b_r[j] = b_s[j] / xs[j]; b0_r -= xm[j] * b_r[j]; }
    snprintf(parity_buf, buf_sz,
        "{\"ols_coef\":[%.16g,%.16g,%.16g,%.16g,%.16g,%.16g],\"ols_r2\":%.16g,\"ridge_intercept\":%.16g,\"ridge_coef\":[%.16g,%.16g,%.16g,%.16g,%.16g]}",
        beta[0], beta[1], beta[2], beta[3], beta[4], beta[5], r2, b0_r, b_r[0], b_r[1], b_r[2], b_r[3], b_r[4]);
    free(X); free(Z); free(yc);
    for (int j = 0; j < 6; j++) free(c[j]);
    return 1;
}

int run_multi_pca_kmeans_boot(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *c[6];
    size_t n = query_doubles(db, "SELECT y, x1, x2, x3, x4, x5 FROM panel_data ORDER BY idx", 6, c);
    if (n < 3) exit(1);
    double *Z = (double *)malloc(n * 6 * sizeof(double));
    for (int j = 0; j < 6; j++) {
        double m = vec_mean(c[j], n), s = vec_sd(c[j], n, 1.0);
        for (size_t i = 0; i < n; i++) Z[i * 6 + j] = (c[j][i] - m) / s;
    }
    double *U = (double *)malloc(n * 6 * sizeof(double));
    double S[6], V[36];
    jacobi_svd(n, 6, Z, U, S, V);
    double sdev[3];
    for (int j = 0; j < 3; j++) sdev[j] = S[j] / sqrt((double)(n - 1));
    double *scores = (double *)malloc(n * 3 * sizeof(double));
    for (size_t i = 0; i < n; i++) {
        for (int j = 0; j < 3; j++) scores[i * 3 + j] = U[i * 6 + j] * S[j];
    }

    Rng rng = {42ULL};
    double best_inertia = 1e30;
    double *d2 = (double *)malloc(n * sizeof(double));
    size_t *labels = (size_t *)malloc(n * sizeof(size_t));
    for (int init = 0; init < 3; init++) {
        double cent[9], new_cent[9];
        size_t c0 = rng_below(&rng, n);
        for (int j = 0; j < 3; j++) cent[j] = scores[c0 * 3 + j];
        for (size_t i = 0; i < n; i++) {
            double ss = 0.0;
            for (int j = 0; j < 3; j++) { double d = scores[i * 3 + j] - cent[j]; ss += d * d; }
            d2[i] = ss;
        }
        for (int kc = 1; kc < 3; kc++) {
            double tot = 0.0;
            for (size_t i = 0; i < n; i++) tot += d2[i];
            double tgt = rng_next_f64(&rng) * tot, acc = 0.0;
            size_t ch = n - 1;
            for (size_t i = 0; i < n; i++) { acc += d2[i]; if (acc >= tgt) { ch = i; break; } }
            for (int j = 0; j < 3; j++) cent[kc * 3 + j] = scores[ch * 3 + j];
            for (size_t i = 0; i < n; i++) {
                double ss = 0.0;
                for (int j = 0; j < 3; j++) { double d = scores[i * 3 + j] - cent[kc * 3 + j]; ss += d * d; }
                if (ss < d2[i]) d2[i] = ss;
            }
        }
        double inertia = 0.0;
        for (int it = 0; it < 50; it++) {
            inertia = 0.0;
            size_t cnt[3] = {0, 0, 0};
            memset(new_cent, 0, sizeof(new_cent));
            for (size_t i = 0; i < n; i++) {
                size_t best_k = 0; double best_d = 1e30;
                for (int kc = 0; kc < 3; kc++) {
                    double ss = 0.0;
                    for (int j = 0; j < 3; j++) { double d = scores[i * 3 + j] - cent[kc * 3 + j]; ss += d * d; }
                    if (ss < best_d) { best_d = ss; best_k = (size_t)kc; }
                }
                labels[i] = best_k; cnt[best_k]++; inertia += best_d;
                for (int j = 0; j < 3; j++) new_cent[best_k * 3 + j] += scores[i * 3 + j];
            }
            double shift = 0.0;
            for (int kc = 0; kc < 3; kc++) {
                for (int j = 0; j < 3; j++) {
                    double nv = cnt[kc] ? (new_cent[kc * 3 + j] / (double)cnt[kc]) : cent[kc * 3 + j];
                    double d = nv - cent[kc * 3 + j]; shift += d * d;
                    cent[kc * 3 + j] = nv;
                }
            }
            if (sqrt(shift) <= 1e-6) break;
        }
        if (inertia < best_inertia) best_inertia = inertia;
    }

    double boot_est = vec_mean(c[0], n);
    double reps[200];
    for (int b = 0; b < 200; b++) {
        double s = 0.0;
        for (size_t i = 0; i < n; i++) s += c[0][rng_below(&rng, n)];
        reps[b] = s / (double)n;
    }
    double boot_se = vec_sd(reps, 200, 1.0);
    snprintf(parity_buf, buf_sz,
        "{\"sdev\":[%.16g,%.16g,%.16g],\"inertia\":%.16g,\"boot_est\":%.16g,\"boot_se\":%.16g}",
        sdev[0], sdev[1], sdev[2], best_inertia, boot_est, boot_se);
    free(Z); free(U); free(scores); free(d2); free(labels);
    for (int j = 0; j < 6; j++) free(c[j]);
    return 1;
}
