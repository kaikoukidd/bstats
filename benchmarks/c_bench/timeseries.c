#define _CRT_SECURE_NO_WARNINGS
#include "common.h"
#include "workloads.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* -------------------------------------------------------------------------- */
/* STL Decomposition (Cleveland 1990)                                         */
/* -------------------------------------------------------------------------- */
static int stl_est(const double *y, size_t n, size_t len, int ideg, double xs, size_t nleft, size_t nright,
                   double *w, int use_rw, const double *rw, double *out) {
    double rng = (double)(n - 1);
    double d_l = xs - (double)nleft, d_r = (double)nright - xs;
    double h = (d_l > d_r) ? d_l : d_r;
    if (len > n) h += (double)((len - n) / 2);
    double h9 = 0.999 * h, h1 = 0.001 * h, a = 0.0;
    for (size_t j = nleft; j <= nright; j++) {
        w[j] = 0.0;
        double r = fabs((double)j - xs);
        if (r <= h9) {
            double wt = 1.0;
            if (r > h1) { double u = r / h; double t = 1.0 - u * u * u; wt = t * t * t; }
            if (use_rw) wt *= rw[j];
            w[j] = wt;
            a += wt;
        }
    }
    if (a <= 0.0) return 0;
    for (size_t j = nleft; j <= nright; j++) w[j] /= a;
    if (h > 0.0 && ideg > 0) {
        double ac = 0.0, c = 0.0;
        for (size_t j = nleft; j <= nright; j++) ac += w[j] * (double)j;
        double b = xs - ac;
        for (size_t j = nleft; j <= nright; j++) { double dx = (double)j - ac; c += w[j] * dx * dx; }
        if (sqrt(c) > 0.001 * rng) {
            b /= c;
            for (size_t j = nleft; j <= nright; j++) w[j] *= b * ((double)j - ac) + 1.0;
        }
    }
    double ys = 0.0;
    for (size_t j = nleft; j <= nright; j++) ys += w[j] * y[j];
    *out = ys;
    return 1;
}

static void stl_ess(const double *y, size_t n, size_t len, int ideg, size_t njump, int use_rw, const double *rw, double *ys) {
    if (n < 2) { if (n == 1) ys[0] = y[0]; return; }
    double *w = (double *)calloc(n, sizeof(double));
    size_t newnj = (njump < n - 1) ? njump : (n - 1);
    if (newnj == 0) newnj = 1;
    if (len >= n) {
        size_t i = 0;
        for (;;) {
            double val = 0.0;
            ys[i] = stl_est(y, n, len, ideg, (double)i, 0, n - 1, w, use_rw, rw, &val) ? val : y[i];
            if (i == n - 1) break;
            i = (i + newnj >= n - 1) ? (n - 1) : (i + newnj);
        }
    } else if (newnj == 1) {
        size_t nsh = (len + 1) / 2, nl = 0, nr = len - 1;
        for (size_t i = 0; i < n; i++) {
            if (i + 1 > nsh && nr != n - 1) { nl++; nr++; }
            double val = 0.0;
            ys[i] = stl_est(y, n, len, ideg, (double)i, nl, nr, w, use_rw, rw, &val) ? val : y[i];
        }
    } else {
        size_t nsh = (len + 1) / 2, i = 0;
        for (;;) {
            size_t nl, nr;
            if (i + 1 < nsh) { nl = 0; nr = len - 1; }
            else if (i >= n - nsh) { nl = n - len; nr = n - 1; }
            else { nl = i + 1 - nsh; nr = nl + len - 1; }
            double val = 0.0;
            ys[i] = stl_est(y, n, len, ideg, (double)i, nl, nr, w, use_rw, rw, &val) ? val : y[i];
            if (i == n - 1) break;
            i = (i + newnj >= n - 1) ? (n - 1) : (i + newnj);
        }
    }
    if (newnj != 1) {
        size_t last_i = 0, idx = 0;
        while (idx < n - newnj) {
            double delta = (ys[idx + newnj] - ys[idx]) / (double)newnj;
            for (size_t j = idx + 1; j < idx + newnj; j++) ys[j] = ys[idx] + delta * (double)(j - idx);
            last_i = idx + newnj; idx += newnj;
        }
        if (n - 1 > last_i) {
            double delta = (ys[n - 1] - ys[last_i]) / (double)(n - 1 - last_i);
            for (size_t j = last_i + 1; j < n - 1; j++) ys[j] = ys[last_i] + delta * (double)(j - last_i);
        }
    }
    free(w);
}

static size_t stl_ma(const double *x, size_t n, size_t len, double *out) {
    size_t newn = n - len + 1;
    double v = 0.0;
    for (size_t i = 0; i < len; i++) v += x[i];
    out[0] = v / (double)len;
    for (size_t k = len; k < n; k++) {
        v += x[k] - x[k - len];
        out[k - len + 1] = v / (double)len;
    }
    return newn;
}

void stl_decompose_opts(const double *x, size_t n, size_t period, size_t s_window, int robust,
                        double *trend, double *seasonal, double *remainder) {
    size_t sw = (s_window % 2 == 0) ? (s_window + 1) : s_window;
    size_t lw = (period % 2 == 0) ? (period + 1) : period;
    size_t raw_tw = (size_t)ceil(1.5 * (double)period / (1.0 - 1.5 / (double)sw));
    size_t tw = (raw_tw % 2 == 0) ? (raw_tw + 1) : raw_tw;
    if (tw < 3) tw = 3;
    size_t s_jump = (sw + 9) / 10, t_jump = (tw + 9) / 10, l_jump = (lw + 9) / 10;

    memset(trend, 0, n * sizeof(double));
    memset(seasonal, 0, n * sizeof(double));
    double *detrend = (double *)malloc(n * sizeof(double));
    double *deseas = (double *)malloc(n * sizeof(double));
    double *c = (double *)malloc((n + 2 * period) * sizeof(double));
    double *ma1 = (double *)malloc((n + 2 * period) * sizeof(double));
    double *ma2 = (double *)malloc((n + 2 * period) * sizeof(double));
    double *ma3 = (double *)malloc((n + 2 * period) * sizeof(double));
    double *l = (double *)malloc((n + 2 * period) * sizeof(double));
    double *sub = (double *)malloc(n * sizeof(double));
    double *sub_rw = (double *)malloc(n * sizeof(double));
    double *rw = (double *)malloc(n * sizeof(double));
    double *r_abs = (double *)malloc(n * sizeof(double));
    double *r_sort = (double *)malloc(n * sizeof(double));
    double *ys_mid = (double *)malloc(n * sizeof(double));
    double *w_tmp = (double *)malloc(n * sizeof(double));
    for (size_t i = 0; i < n; i++) rw[i] = 1.0;

    int n_outer = robust ? 15 : 0;
    int use_rw = 0;
    for (int outer = 0; outer <= n_outer; outer++) {
        for (int inner = 0; inner < 2; inner++) {
            for (size_t i = 0; i < n; i++) detrend[i] = x[i] - trend[i];
            memset(c, 0, (n + 2 * period) * sizeof(double));
            for (size_t j = 0; j < period; j++) {
                size_t m = 0;
                for (size_t idx = j; idx < n; idx += period) { sub[m] = detrend[idx]; sub_rw[m] = rw[idx]; m++; }
                stl_ess(sub, m, sw, 0, s_jump, use_rw, sub_rw, ys_mid);
                size_t nright = (sw < m) ? (sw - 1) : (m - 1);
                double v0 = 0.0, v1 = 0.0;
                double c0 = stl_est(sub, m, sw, 0, -1.0, 0, nright, w_tmp, use_rw, sub_rw, &v0) ? v0 : ys_mid[0];
                size_t nleft_end = (sw < m) ? (m - sw) : 0;
                double c_end = stl_est(sub, m, sw, 0, (double)m, nleft_end, m - 1, w_tmp, use_rw, sub_rw, &v1) ? v1 : ys_mid[m - 1];
                c[j] = c0;
                for (size_t k = 0; k < m; k++) c[j + (k + 1) * period] = ys_mid[k];
                c[j + (m + 1) * period] = c_end;
            }
            size_t n1 = stl_ma(c, n + 2 * period, period, ma1);
            size_t n2 = stl_ma(ma1, n1, period, ma2);
            size_t n3 = stl_ma(ma2, n2, 3, ma3);
            stl_ess(ma3, n3, lw, 1, l_jump, 0, NULL, l);
            for (size_t i = 0; i < n; i++) {
                seasonal[i] = c[period + i] - l[i];
                deseas[i] = x[i] - seasonal[i];
            }
            stl_ess(deseas, n, tw, 1, t_jump, use_rw, rw, trend);
        }
        if (outer < n_outer) {
            for (size_t i = 0; i < n; i++) {
                r_abs[i] = fabs(x[i] - (trend[i] + seasonal[i]));
                r_sort[i] = r_abs[i];
            }
            qsort(r_sort, n, sizeof(double), cmp_double);
            double med = (n % 2 == 1) ? r_sort[n / 2] : 0.5 * (r_sort[n / 2 - 1] + r_sort[n / 2]);
            double cmad = 6.0 * med;
            if (cmad <= 0.0) {
                for (size_t i = 0; i < n; i++) rw[i] = 1.0;
            } else {
                double c1 = 0.001 * cmad, c9 = 0.999 * cmad;
                for (size_t i = 0; i < n; i++) {
                    if (r_abs[i] <= c1) rw[i] = 1.0;
                    else if (r_abs[i] >= c9) rw[i] = 0.0;
                    else { double u = r_abs[i] / cmad; double t = 1.0 - u * u; rw[i] = t * t; }
                }
            }
            use_rw = 1;
        }
    }
    for (size_t i = 0; i < n; i++) remainder[i] = x[i] - seasonal[i] - trend[i];
    free(detrend); free(deseas); free(c); free(ma1); free(ma2); free(ma3); free(l);
    free(sub); free(sub_rw); free(rw); free(r_abs); free(r_sort); free(ys_mid); free(w_tmp);
}

void stl_decompose(const double *x, size_t n, size_t period, size_t s_window,
                   double *trend, double *seasonal, double *remainder) {
    stl_decompose_opts(x, n, period, s_window, 0, trend, seasonal, remainder);
}

/* -------------------------------------------------------------------------- */
/* ARMA(1,0,1) Kalman MLE & GARCH(1,1) QML                                    */
/* -------------------------------------------------------------------------- */
typedef struct { const double *y; size_t n; } ArmaCtx;

static int kalman_arma11(const double *y, size_t n, double phi1, double th1, double mu,
                         double *ll_out, double *s2_out, double *innov_out) {
    double P[4] = {1.0, th1, th1, th1 * th1};
    double A[4] = {phi1, 1.0, 0.0, 0.0};
    for (int it = 0; it < 50; it++) {
        double AP[4] = {
            A[0] * P[0] + A[1] * P[2], A[0] * P[1] + A[1] * P[3],
            A[2] * P[0] + A[3] * P[2], A[2] * P[1] + A[3] * P[3]
        };
        double Pn[4] = {
            P[0] + AP[0] * A[0] + AP[1] * A[1], P[1] + AP[0] * A[2] + AP[1] * A[3],
            P[2] + AP[2] * A[0] + AP[3] * A[1], P[3] + AP[2] * A[2] + AP[3] * A[3]
        };
        double An[4] = {
            A[0] * A[0] + A[1] * A[2], A[0] * A[1] + A[1] * A[3],
            A[2] * A[0] + A[3] * A[2], A[2] * A[1] + A[3] * A[3]
        };
        double md = 0.0, mp = 0.0, ma = 0.0;
        for (int k = 0; k < 4; k++) {
            if (fabs(Pn[k] - P[k]) > md) md = fabs(Pn[k] - P[k]);
            if (fabs(Pn[k]) > mp) mp = fabs(Pn[k]);
            if (fabs(An[k]) > ma) ma = fabs(An[k]);
            P[k] = Pn[k]; A[k] = An[k];
        }
        if (!isfinite(mp) || mp > 1e18) return -1;
        if (md <= 1e-13 * (1.0 + mp) && ma <= 1e-12) break;
    }

    double s0 = 0.0, s1 = 0.0, p00 = P[0], p01 = P[1], p11 = P[3];
    double sv = 0.0, sl = 0.0;
    for (size_t t = 0; t < n; t++) {
        double vt = (y[t] - mu) - s0;
        double ft = p00;
        if (!isfinite(ft) || ft <= 1e-14) return -1;
        if (innov_out) innov_out[t] = vt;
        sv += (vt * vt) / ft;
        sl += log(ft);
        double k0 = (phi1 * p00 + p01) / ft;
        double s0n = phi1 * s0 + s1 + k0 * vt;
        double tp00 = phi1 * p00 + p01;
        double tp01 = phi1 * p01 + p11;
        p00 = phi1 * tp00 + tp01 - ft * k0 * k0 + 1.0;
        p01 = th1;
        p11 = th1 * th1;
        s0 = s0n; s1 = 0.0;
    }
    double sigma2 = sv / (double)n;
    if (!isfinite(sigma2) || sigma2 <= 0.0) return -1;
    *s2_out = sigma2;
    *ll_out = -0.5 * ((double)n * log(2.0 * M_PI) + (double)n * log(sigma2) + sl + (double)n);
    return 0;
}

static double arma_nll(const double *u, void *ctx_v) {
    ArmaCtx *ctx = (ArmaCtx *)ctx_v;
    double phi1 = 0.998 * tanh(u[0]);
    double th1 = -0.998 * tanh(u[1]);
    double ll = 0.0, s2 = 0.0;
    if (kalman_arma11(ctx->y, ctx->n, phi1, th1, u[2], &ll, &s2, NULL) != 0) return 1e30;
    return -ll;
}

typedef struct { const double *eps2; size_t n; double v0; } GarchCtx;

static void unpack_garch(const double *eta, double *om, double *a1, double *b1) {
    double e0 = fmax(-50.0, fmin(30.0, eta[0]));
    *om = exp(e0);
    double e1 = fmax(-40.0, fmin(40.0, eta[1]));
    double e2 = fmax(-40.0, fmin(40.0, eta[2]));
    double mx = fmax(0.0, fmax(e1, e2));
    double den = exp(-mx) + exp(e1 - mx) + exp(e2 - mx);
    *a1 = exp(e1 - mx) / den;
    *b1 = exp(e2 - mx) / den;
}

static double garch_nll(const double *eta, void *ctx_v) {
    GarchCtx *ctx = (GarchCtx *)ctx_v;
    double om, a1, b1;
    unpack_garch(eta, &om, &a1, &b1);
    double s2 = ctx->v0, ll = 0.0;
    double ln2pi = log(2.0 * M_PI);
    for (size_t t = 0; t < ctx->n; t++) {
        double e2_lag = (t == 0) ? ctx->v0 : ctx->eps2[t - 1];
        s2 = om + a1 * e2_lag + b1 * s2;
        if (!isfinite(s2) || s2 <= 1e-30) return 1e30;
        ll -= 0.5 * (ln2pi + log(s2) + ctx->eps2[t] / s2);
    }
    return -ll;
}

int run_ts_stl_arima(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *c[1];
    size_t n = query_doubles(db, "SELECT y FROM timeseries_monthly ORDER BY t", 1, c);
    double *y = c[0];
    double ym = vec_mean(y, n), denom = 0.0;
    for (size_t i = 0; i < n; i++) denom += (y[i] - ym) * (y[i] - ym);
    double acf_v[25]; acf_v[0] = 1.0;
    for (size_t k = 1; k <= 24; k++) {
        double num = 0.0;
        for (size_t t = 0; t < n - k; t++) num += (y[t + k] - ym) * (y[t] - ym);
        acf_v[k] = num / denom;
    }
    double *tr = (double *)malloc(n * sizeof(double));
    double *se = (double *)malloc(n * sizeof(double));
    double *rm = (double *)malloc(n * sizeof(double));
    stl_decompose(y, n, 12, 7, tr, se, rm);

    ArmaCtx actx = {y, n};
    double u[3] = {0.1, 0.1, ym};
    nelder_mead(3, u, arma_nll, &actx, 1e-8, 400);
    bfgs_minimize(3, u, arma_nll, &actx, 1e-8, 1e-7, 1e-5, 400);
    double phi1 = 0.998 * tanh(u[0]), th1 = -0.998 * tanh(u[1]), mu = u[2];
    double ll = 0.0, s2 = 0.0;
    double *innov = (double *)malloc(n * sizeof(double));
    kalman_arma11(y, n, phi1, th1, mu, &ll, &s2, innov);
    double fc[12];
    double w_prev = y[n - 1] - mu, e_prev = innov[n - 1];
    for (int h = 0; h < 12; h++) {
        double w_cur = phi1 * w_prev + th1 * e_prev;
        fc[h] = mu + w_cur;
        w_prev = w_cur; e_prev = 0.0;
    }
    snprintf(parity_buf, buf_sz,
        "{\"acf_head\":[%.16g,%.16g,%.16g,%.16g,%.16g,%.16g],\"stl_seas_head\":[%.16g,%.16g,%.16g,%.16g,%.16g,%.16g],\"stl_trend_head\":[%.16g,%.16g,%.16g,%.16g,%.16g,%.16g],\"ar\":%.16g,\"ma\":%.16g,\"intercept\":%.16g,\"loglik\":%.16g,\"fc_head\":[%.16g,%.16g,%.16g,%.16g]}",
        acf_v[0], acf_v[1], acf_v[2], acf_v[3], acf_v[4], acf_v[5],
        se[0], se[1], se[2], se[3], se[4], se[5],
        tr[0], tr[1], tr[2], tr[3], tr[4], tr[5],
        phi1, th1, mu, ll, fc[0], fc[1], fc[2], fc[3]);
    free(tr); free(se); free(rm); free(innov); free(y);
    return 1;
}

int run_ts_garch_11(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *c[1];
    size_t n = query_doubles(db, "SELECT ret FROM garch_returns ORDER BY t", 1, c);
    double *eps2 = (double *)malloc(n * sizeof(double));
    double sum_e2 = 0.0;
    for (size_t i = 0; i < n; i++) { eps2[i] = c[0][i] * c[0][i]; sum_e2 += eps2[i]; }
    double v0 = sum_e2 / (double)n;
    GarchCtx gctx = {eps2, n, v0};
    const double starts[4][3] = {
        {0.05, 0.05, 0.90}, {0.15, 0.15, 0.70}, {0.50, 0.10, 0.40}, {0.10, 0.10, 0.80}
    };
    double best_eta[3] = {0}, best_nll = 1e30;
    for (int s_i = 0; s_i < 4; s_i++) {
        double rem = 1.0 - starts[s_i][1] - starts[s_i][2];
        double eta[3] = {log(starts[s_i][0] * v0), log(starts[s_i][1] / rem), log(starts[s_i][2] / rem)};
        double v = bfgs_minimize(3, eta, garch_nll, &gctx, 1e-10, 1e-8, 1e-6, 1000);
        if (v < best_nll) { best_nll = v; memcpy(best_eta, eta, sizeof(eta)); }
    }
    double om, a1, b1;
    unpack_garch(best_eta, &om, &a1, &b1);
    double s2 = v0;
    for (size_t t = 0; t < n; t++) {
        double e2_lag = (t == 0) ? v0 : eps2[t - 1];
        s2 = om + a1 * e2_lag + b1 * s2;
    }
    double v_cur = om + a1 * eps2[n - 1] + b1 * s2;
    snprintf(parity_buf, buf_sz,
        "{\"omega\":%.16g,\"alpha\":%.16g,\"beta\":%.16g,\"loglik\":%.16g,\"vol0\":%.16g}",
        om, a1, b1, -best_nll, sqrt(v_cur));
    free(eps2); free(c[0]);
    return 1;
}
