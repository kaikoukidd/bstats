#define _CRT_SECURE_NO_WARNINGS
#include "common.h"
#include "workloads.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    const double *y;
    size_t n;
    size_t period;
    size_t p, d, q, sp, sd, sq;
    int inc_mean;
} SarimaCtx;

static double sig_b(double u, double lo, double hi) {
    double s = (u >= 0.0) ? (1.0 / (1.0 + exp(-u))) : (exp(u) / (1.0 + exp(u)));
    return lo + (hi - lo) * s;
}

static double ses_obj(const double *p, void *ctx_v) {
    const SarimaCtx *ctx = (const SarimaCtx *)ctx_v;
    double a = sig_b(p[0], 0.0001, 0.9999), l = p[1], sse = 0.0;
    for (size_t t = 0; t < ctx->n; t++) { double e = ctx->y[t] - l; sse += e * e; l += a * e; }
    return sse;
}

static double holt_obj(const double *p, void *ctx_v) {
    const SarimaCtx *ctx = (const SarimaCtx *)ctx_v;
    double al = sig_b(p[0], 0.0001, 0.9999), be = sig_b(p[1], 0.0001, 0.9999);
    double ph = ctx->sp ? sig_b(p[4], 0.80, 0.98) : 1.0;
    double lv = p[2], tr = p[3], sse = 0.0;
    for (size_t t = 0; t < ctx->n; t++) {
        double f = lv + ph * tr, e = ctx->y[t] - f; sse += e * e;
        double nl = lv + al * e + (1.0 - al) * ph * tr;
        tr = be * (nl - lv) + (1.0 - be) * ph * tr;
        lv = nl;
    }
    return sse;
}

static double hw_obj(const double *p, void *ctx_v) {
    const SarimaCtx *ctx = (const SarimaCtx *)ctx_v;
    size_t per = ctx->period;
    double al = sig_b(p[0], 0.0001, 0.9999), be = sig_b(p[1], 0.0001, 0.9999), ga = sig_b(p[2], 0.0001, 0.9999);
    double m1 = vec_mean(ctx->y, per), m2 = vec_mean(ctx->y + per, per);
    double lv = m1, tr = (m2 - m1) / (double)per;
    double *sv = (double *)malloc((ctx->n + per) * sizeof(double));
    for (size_t i = 0; i < per; i++) sv[i] = ctx->y[i] - m1;
    double sse = 0.0;
    for (size_t t = 0; t < ctx->n; t++) {
        double f = lv + tr + sv[t], e = ctx->y[t] - f; sse += e * e;
        double nl = al * (ctx->y[t] - sv[t]) + (1.0 - al) * (lv + tr);
        tr = be * (nl - lv) + (1.0 - be) * tr;
        sv[t + per] = ga * (ctx->y[t] - nl) + (1.0 - ga) * sv[t];
        lv = nl;
    }
    free(sv);
    return sse;
}

static int kalman_general(const double *diffed, size_t n, const double *phi_s, size_t p_s,
                          const double *th_s, size_t q_s, double mu,
                          double *ll_out, double *s2_out, double *innov_out) {
    size_t r = (p_s > q_s + 1) ? p_s : (q_s + 1);
    if (r == 0) {
        double ssq = 0.0;
        for (size_t t = 0; t < n; t++) { double v = diffed[t] - mu; if (innov_out) innov_out[t] = v; ssq += v * v; }
        double s2 = fmax(1e-30, ssq / (double)n);
        *s2_out = s2;
        *ll_out = -0.5 * (double)n * (log(2.0 * M_PI) + log(s2) + 1.0);
        return 0;
    }
    double *phi = (double *)calloc(r, sizeof(double));
    for (size_t i = 0; i < p_s; i++) phi[i] = phi_s[i];
    double *rv = (double *)calloc(r, sizeof(double)); rv[0] = 1.0;
    for (size_t j = 0; j < q_s; j++) rv[j + 1] = th_s[j];
    double *P = (double *)calloc(r * r, sizeof(double));
    double *A = (double *)calloc(r * r, sizeof(double));
    double *AP = (double *)calloc(r * r, sizeof(double));
    double *Pn = (double *)calloc(r * r, sizeof(double));
    double *An = (double *)calloc(r * r, sizeof(double));
    for (size_t i = 0; i < r; i++) {
        A[i * r] = phi[i];
        if (i + 1 < r) A[i * r + i + 1] = 1.0;
        for (size_t j = 0; j < r; j++) P[i * r + j] = rv[i] * rv[j];
    }
    for (int it = 0; it < 50; it++) {
        for (size_t i = 0; i < r; i++) for (size_t j = 0; j < r; j++) {
            double s = 0.0; for (size_t k = 0; k < r; k++) s += A[i * r + k] * P[k * r + j]; AP[i * r + j] = s;
        }
        double md = 0.0, mp = 0.0, ma = 0.0;
        for (size_t i = 0; i < r; i++) for (size_t j = i; j < r; j++) {
            double s = P[i * r + j]; for (size_t k = 0; k < r; k++) s += AP[i * r + k] * A[j * r + k];
            Pn[i * r + j] = s; Pn[j * r + i] = s;
            if (fabs(s - P[i * r + j]) > md) md = fabs(s - P[i * r + j]);
            if (fabs(s) > mp) mp = fabs(s);
        }
        for (size_t i = 0; i < r; i++) for (size_t j = 0; j < r; j++) {
            double s = 0.0; for (size_t k = 0; k < r; k++) s += A[i * r + k] * A[k * r + j];
            An[i * r + j] = s; if (fabs(s) > ma) ma = fabs(s);
        }
        memcpy(P, Pn, r * r * sizeof(double)); memcpy(A, An, r * r * sizeof(double));
        if (!isfinite(mp) || mp > 1e18) { free(phi); free(rv); free(P); free(A); free(AP); free(Pn); free(An); return -1; }
        if (md <= 1e-13 * (1.0 + mp) && ma <= 1e-12) break;
    }
    double *st = (double *)calloc(r, sizeof(double)), *sn = (double *)calloc(r, sizeof(double)), *gk = (double *)calloc(r, sizeof(double));
    double *tp = (double *)calloc(r * r, sizeof(double));
    double sv = 0.0, sl = 0.0;
    for (size_t t = 0; t < n; t++) {
        double vt = (diffed[t] - mu) - st[0], ft = P[0];
        if (!isfinite(ft) || ft <= 1e-14) { free(phi); free(rv); free(P); free(A); free(AP); free(Pn); free(An); free(st); free(sn); free(gk); free(tp); return -1; }
        if (innov_out) innov_out[t] = vt;
        sv += (vt * vt) / ft; sl += log(ft);
        for (size_t i = 0; i < r; i++) {
            double pnr = (i + 1 < r) ? P[(i + 1) * r] : 0.0;
            gk[i] = (phi[i] * P[0] + pnr) / ft;
            sn[i] = phi[i] * st[0] + ((i + 1 < r) ? st[i + 1] : 0.0) + gk[i] * vt;
            for (size_t j = 0; j < r; j++) tp[i * r + j] = phi[i] * P[j] + ((i + 1 < r) ? P[(i + 1) * r + j] : 0.0);
        }
        for (size_t i = 0; i < r; i++) {
            st[i] = sn[i];
            for (size_t j = i; j < r; j++) {
                double tpj1 = (j + 1 < r) ? tp[i * r + j + 1] : 0.0;
                double val = phi[j] * tp[i * r] + tpj1 - ft * gk[i] * gk[j] + rv[i] * rv[j];
                Pn[i * r + j] = val; Pn[j * r + i] = val;
            }
        }
        memcpy(P, Pn, r * r * sizeof(double));
    }
    double s2 = sv / (double)n;
    int ok = (isfinite(s2) && s2 > 0.0) ? 0 : -1;
    if (ok == 0) {
        *s2_out = s2;
        *ll_out = -0.5 * ((double)n * log(2.0 * M_PI) + (double)n * log(s2) + sl + (double)n);
    }
    free(phi); free(rv); free(P); free(A); free(AP); free(Pn); free(An); free(st); free(sn); free(gk); free(tp);
    return ok;
}

static void expand_sarima_polys(const double *u, const SarimaCtx *ctx, double *phi_s, size_t *p_s,
                                double *th_s, size_t *q_s, double *mu_out) {
    size_t idx = 0;
    double ar[4] = {0}, ma[4] = {0}, sar[4] = {0}, sma[4] = {0};
    for (size_t i = 0; i < ctx->p; i++) ar[i] = 0.998 * tanh(u[idx++]);
    for (size_t i = 0; i < ctx->q; i++) ma[i] = -0.998 * tanh(u[idx++]);
    for (size_t i = 0; i < ctx->sp; i++) sar[i] = 0.998 * tanh(u[idx++]);
    for (size_t i = 0; i < ctx->sq; i++) sma[i] = -0.998 * tanh(u[idx++]);
    *mu_out = ctx->inc_mean ? u[idx] : 0.0;
    size_t ps_len = ctx->p + ctx->sp * ctx->period;
    size_t qs_len = ctx->q + ctx->sq * ctx->period;
    memset(phi_s, 0, (ps_len + 1) * sizeof(double));
    memset(th_s, 0, (qs_len + 1) * sizeof(double));
    double pa[5] = {1.0}, pm[5] = {1.0};
    for (size_t i = 0; i < ctx->p; i++) pa[i + 1] = -ar[i];
    for (size_t i = 0; i < ctx->q; i++) pm[i + 1] = ma[i];
    double *ps = (double *)calloc(ctx->sp * ctx->period + 1, sizeof(double)); ps[0] = 1.0;
    for (size_t j = 0; j < ctx->sp; j++) ps[(j + 1) * ctx->period] = -sar[j];
    double *psm = (double *)calloc(ctx->sq * ctx->period + 1, sizeof(double)); psm[0] = 1.0;
    for (size_t j = 0; j < ctx->sq; j++) psm[(j + 1) * ctx->period] = sma[j];
    for (size_t i = 0; i <= ctx->p; i++) for (size_t j = 0; j <= ctx->sp * ctx->period; j++) {
        if (i + j > 0) phi_s[i + j - 1] -= pa[i] * ps[j];
    }
    for (size_t i = 0; i <= ctx->q; i++) for (size_t j = 0; j <= ctx->sq * ctx->period; j++) {
        if (i + j > 0) th_s[i + j - 1] += pm[i] * psm[j];
    }
    free(ps); free(psm);
    *p_s = ps_len; *q_s = qs_len;
}

static double sarima_nll(const double *u, void *ctx_v) {
    const SarimaCtx *ctx = (const SarimaCtx *)ctx_v;
    double phi_s[32], th_s[32], mu = 0.0, ll = 0.0, s2 = 0.0;
    size_t p_s = 0, q_s = 0;
    expand_sarima_polys(u, ctx, phi_s, &p_s, th_s, &q_s, &mu);
    if (kalman_general(ctx->y, ctx->n, phi_s, p_s, th_s, q_s, mu, &ll, &s2, NULL) != 0) return 1e30;
    return -ll;
}

int run_viz_report_e2e(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *c[2];
    size_t n = query_doubles(db, "SELECT y, x_cov FROM timeseries_monthly ORDER BY t", 2, c);
    if (n < 24) exit(1);

    /* Stage 1 & 2: Column audit (IQR 1.5) + summary & normality */
    double *clean[2], *aligned[2];
    size_t n_clean[2], n_out[2] = {0, 0};
    double sum_mean[2], sum_sd[2], sw_w[2], sw_p[2], jb_s[2];
    for (int col = 0; col < 2; col++) {
        double *raw = c[col];
        double *sorted = (double *)malloc(n * sizeof(double));
        memcpy(sorted, raw, n * sizeof(double));
        qsort(sorted, n, sizeof(double), cmp_double);
        double q1 = quantile7_sorted(sorted, n, 0.25), q3 = quantile7_sorted(sorted, n, 0.75);
        double iqr_v = q3 - q1, lo = q1 - 1.5 * iqr_v, hi = q3 + 1.5 * iqr_v;
        clean[col] = (double *)malloc(n * sizeof(double));
        aligned[col] = (double *)malloc(n * sizeof(double));
        size_t nc = 0;
        for (size_t i = 0; i < n; i++) {
            aligned[col][i] = raw[i];
            if (raw[i] < lo || raw[i] > hi) n_out[col]++; else clean[col][nc++] = raw[i];
        }
        if (nc == 0) { memcpy(clean[col], raw, n * sizeof(double)); nc = n; }
        n_clean[col] = nc;
        sum_mean[col] = vec_mean(clean[col], nc);
        sum_sd[col] = vec_sd(clean[col], nc, 1.0);
        shapiro_wilk(clean[col], nc, &sw_w[col], &sw_p[col]);
        double m2 = 0.0, m3 = 0.0, m4 = 0.0;
        for (size_t i = 0; i < nc; i++) { double d = clean[col][i] - sum_mean[col]; double d2 = d * d; m2 += d2; m3 += d2 * d; m4 += d2 * d2; }
        m2 /= (double)nc; m3 /= (double)nc; m4 /= (double)nc;
        double sk = m3 / pow(m2, 1.5), ku = m4 / (m2 * m2) - 3.0;
        jb_s[col] = ((double)nc / 6.0) * (sk * sk + 0.25 * ku * ku);
        free(sorted);
    }

    /* Stage 3: Pearson & Spearman correlations */
    double my = vec_mean(aligned[0], n), sdy = vec_sd(aligned[0], n, 1.0);
    double mx = vec_mean(aligned[1], n), sdx = vec_sd(aligned[1], n, 1.0);
    double cov = 0.0;
    for (size_t i = 0; i < n; i++) cov += (aligned[0][i] - my) * (aligned[1][i] - mx);
    double cor_yx = cov / ((double)(n - 1) * sdy * sdx);
    size_t *ord0 = (size_t *)malloc(n * sizeof(size_t)), *ord1 = (size_t *)malloc(n * sizeof(size_t));
    for (size_t i = 0; i < n; i++) { ord0[i] = i; ord1[i] = i; }
    for (size_t i = 0; i < n; i++) for (size_t j = i + 1; j < n; j++) {
        if (aligned[0][ord0[j]] < aligned[0][ord0[i]]) { size_t t = ord0[i]; ord0[i] = ord0[j]; ord0[j] = t; }
        if (aligned[1][ord1[j]] < aligned[1][ord1[i]]) { size_t t = ord1[i]; ord1[i] = ord1[j]; ord1[j] = t; }
    }
    double *rk0 = (double *)malloc(n * sizeof(double)), *rk1 = (double *)malloc(n * sizeof(double));
    for (size_t i = 0; i < n; i++) { rk0[ord0[i]] = (double)(i + 1); rk1[ord1[i]] = (double)(i + 1); }
    double sr_m = 0.5 * (double)(n + 1), s_cov = 0.0, s_d0 = 0.0, s_d1 = 0.0;
    for (size_t i = 0; i < n; i++) { double a = rk0[i] - sr_m, b = rk1[i] - sr_m; s_cov += a * b; s_d0 += a * a; s_d1 += b * b; }
    double spear_yx = s_cov / sqrt(s_d0 * s_d1);
    free(ord0); free(ord1); free(rk0); free(rk1);

    /* Stage 4: Robust STL (period=12, s_window=7) + ADF + KPSS */
    double *y = aligned[0];
    double *tr = (double *)malloc(n * sizeof(double));
    double *se = (double *)malloc(n * sizeof(double));
    double *rm = (double *)malloc(n * sizeof(double));
    stl_decompose_opts(y, n, 12, 7, 1, tr, se, rm);

    size_t k = (size_t)floor(pow((double)(n - 1), 1.0 / 3.0));
    size_t n_y = n - 1, n_reg = n_y - k, p_reg = 3 + k;
    if (n_reg <= p_reg) exit(1);
    double *dy = (double *)malloc(n_y * sizeof(double));
    for (size_t i = 0; i < n_y; i++) dy[i] = y[i + 1] - y[i];
    double *X_adf = (double *)malloc(n_reg * p_reg * sizeof(double));
    double *yt_adf = (double *)malloc(n_reg * sizeof(double));
    for (size_t i = 0; i < n_reg; i++) {
        yt_adf[i] = dy[i + k];
        X_adf[i * p_reg + 0] = 1.0;
        X_adf[i * p_reg + 1] = y[i + k];
        X_adf[i * p_reg + 2] = (double)(i + k + 1);
        for (size_t j = 1; j <= k; j++) X_adf[i * p_reg + 2 + j] = dy[i + k - j];
    }
    double *beta_adf = (double *)malloc(p_reg * sizeof(double));
    double *R_adf = (double *)malloc(p_reg * p_reg * sizeof(double));
    qr_ols(n_reg, p_reg, X_adf, yt_adf, beta_adf, R_adf);
    double rss_adf = 0.0;
    for (size_t i = 0; i < n_reg; i++) {
        double fit = 0.0;
        for (size_t j = 0; j < p_reg; j++) fit += X_adf[i * p_reg + j] * beta_adf[j];
        double e = yt_adf[i] - fit; rss_adf += e * e;
    }
    double sig2_adf = rss_adf / (double)(n_reg - p_reg);
    double inv11 = 0.0;
    for (size_t col = 1; col < p_reg; col++) {
        double *v = (double *)calloc(p_reg, sizeof(double));
        for (size_t s = col + 1; s > 0; s--) {
            size_t row = s - 1;
            double acc = (row == col) ? 1.0 : 0.0;
            for (size_t j = row + 1; j <= col; j++) acc -= R_adf[row * p_reg + j] * v[j];
            v[row] = acc / R_adf[row * p_reg + row];
            if (row == 1) break;
        }
        inv11 += v[1] * v[1];
        free(v);
    }
    double adf_stat = beta_adf[1] / sqrt(sig2_adf * inv11);

    double ss_e = 0.0, cs = 0.0, sum_s2 = 0.0;
    double *res_kp = (double *)malloc(n * sizeof(double));
    for (size_t i = 0; i < n; i++) {
        res_kp[i] = y[i] - my;
        ss_e += res_kp[i] * res_kp[i]; cs += res_kp[i]; sum_s2 += cs * cs;
    }
    double eta = sum_s2 / ((double)n * (double)n);
    size_t lag = (size_t)floor(4.0 * pow((double)n / 100.0, 0.25));
    if (lag >= n) lag = n - 1;
    double s2_kp = ss_e / (double)n, lf = (double)(lag + 1);
    for (size_t j = 1; j <= lag; j++) {
        double w_k = 1.0 - (double)j / lf, cov_j = 0.0;
        for (size_t t = j; t < n; t++) cov_j += res_kp[t] * res_kp[t - j];
        s2_kp += 2.0 * w_k * cov_j / (double)n;
    }
    double kpss_stat = eta / s2_kp;

    /* Stage 5: Multi-candidate forecast selection (10 candidates matching Blood Auto-EDA) */
    typedef struct { char name[40]; double aicc, aic, rmse, mae, fc[12]; } CandModel;
    CandModel cands[10];
    int n_cand = 0;
    double nf = (double)n;
    /* 1. SES */
    {
        SarimaCtx sctx = {y, n, 12, 0, 0, 0, 0, 0, 0, 0};
        double p[2] = {-0.8, vec_mean(y, 10)};
        nelder_mead(2, p, ses_obj, &sctx, 1e-8, 300);
        double a = sig_b(p[0], 0.0001, 0.9999), l = p[1], sse = 0.0, mae_s = 0.0;
        for (size_t t = 0; t < n; t++) { double e = y[t] - l; sse += e * e; mae_s += fabs(e); l += a * e; }
        double aic_v = nf * log(fmax(sse, 1e-300)) + 6.0;
        snprintf(cands[n_cand].name, 40, "SES");
        cands[n_cand].aic = aic_v;
        cands[n_cand].aicc = aic_v + 24.0 / (nf - 4.0);
        cands[n_cand].rmse = sqrt(sse / nf); cands[n_cand].mae = mae_s / nf;
        for (int h = 0; h < 12; h++) cands[n_cand].fc[h] = l;
        n_cand++;
    }
    /* 2 & 3. Holt & Holt (Damped) */
    for (int damped = 0; damped <= 1; damped++) {
        SarimaCtx hctx = {y, n, 12, 0, 0, 0, (size_t)damped, 0, 0, 0};
        double p[5] = {-0.8, -1.5, y[0], y[1] - y[0], 1.0};
        size_t dim = damped ? 5 : 4;
        nelder_mead(dim, p, holt_obj, &hctx, 1e-8, 300);
        double al = sig_b(p[0], 0.0001, 0.9999), be = sig_b(p[1], 0.0001, 0.9999);
        double ph = damped ? sig_b(p[4], 0.80, 0.98) : 1.0;
        double lv = p[2], tr_v = p[3], sse = 0.0, mae_s = 0.0;
        for (size_t t = 0; t < n; t++) {
            double e = y[t] - (lv + ph * tr_v); sse += e * e; mae_s += fabs(e);
            double nl = lv + al * e + (1.0 - al) * ph * tr_v;
            tr_v = be * (nl - lv) + (1.0 - be) * ph * tr_v; lv = nl;
        }
        double kp = damped ? 6.0 : 5.0, aic_v = nf * log(fmax(sse, 1e-300)) + 2.0 * kp;
        snprintf(cands[n_cand].name, 40, damped ? "Holt (Damped)" : "Holt");
        cands[n_cand].aic = aic_v;
        cands[n_cand].aicc = aic_v + (2.0 * kp * (kp + 1.0)) / (nf - kp - 1.0);
        cands[n_cand].rmse = sqrt(sse / nf); cands[n_cand].mae = mae_s / nf;
        double ps = 0.0;
        for (int h = 0; h < 12; h++) { ps += pow(ph, (double)(h + 1)); cands[n_cand].fc[h] = lv + ps * tr_v; }
        n_cand++;
    }
    /* 4. Holt-Winters (Additive) */
    {
        SarimaCtx wctx = {y, n, 12, 0, 0, 0, 0, 0, 0, 0};
        double p[3] = {-0.8, -2.0, -1.0};
        nelder_mead(3, p, hw_obj, &wctx, 1e-8, 300);
        double al = sig_b(p[0], 0.0001, 0.9999), be = sig_b(p[1], 0.0001, 0.9999), ga = sig_b(p[2], 0.0001, 0.9999);
        double m1 = vec_mean(y, 12), m2 = vec_mean(y + 12, 12), lv = m1, tr_v = (m2 - m1) / 12.0;
        double *sv = (double *)malloc((n + 12) * sizeof(double));
        for (size_t i = 0; i < 12; i++) sv[i] = y[i] - m1;
        double sse = 0.0, mae_s = 0.0;
        for (size_t t = 0; t < n; t++) {
            double e = y[t] - (lv + tr_v + sv[t]); sse += e * e; mae_s += fabs(e);
            double nl = al * (y[t] - sv[t]) + (1.0 - al) * (lv + tr_v);
            tr_v = be * (nl - lv) + (1.0 - be) * tr_v;
            sv[t + 12] = ga * (y[t] - nl) + (1.0 - ga) * sv[t]; lv = nl;
        }
        double kp = 16.0, aic_v = nf * log(fmax(sse, 1e-300)) + 2.0 * kp;
        snprintf(cands[n_cand].name, 40, "Holt-Winters (Additive)");
        cands[n_cand].aic = aic_v;
        cands[n_cand].aicc = aic_v + (2.0 * kp * (kp + 1.0)) / (nf - kp - 1.0);
        cands[n_cand].rmse = sqrt(sse / nf); cands[n_cand].mae = mae_s / nf;
        for (int h = 0; h < 12; h++) cands[n_cand].fc[h] = lv + (double)(h + 1) * tr_v + sv[n + (h % 12)];
        free(sv);
        n_cand++;
    }
    /* 5..10. ARIMA / SARIMA candidates */
    static const struct { const char *nm; size_t p, d, q, sp, sd, sq; int inc; } ar_specs[6] = {
        {"ARIMA(1,0,0)", 1, 0, 0, 0, 0, 0, 1},
        {"ARIMA(0,1,1)", 0, 1, 1, 0, 0, 0, 0},
        {"ARIMA(1,1,0)", 1, 1, 0, 0, 0, 0, 0},
        {"ARIMA(1,1,1)", 1, 1, 1, 0, 0, 0, 0},
        {"SARIMA(1,1,0)(1,0,0)[12]", 1, 1, 0, 1, 0, 0, 0},
        {"SARIMA(0,1,1)(0,1,1)[12]", 0, 1, 1, 0, 1, 1, 0},
    };
    double *diffed = (double *)malloc(n * sizeof(double));
    double *tmp_d = (double *)malloc(n * sizeof(double));
    double *innov = (double *)malloc(n * sizeof(double));
    for (int s_i = 0; s_i < 6; s_i++) {
        size_t nd = n;
        memcpy(diffed, y, n * sizeof(double));
        if (ar_specs[s_i].sd > 0) {
            for (size_t i = 12; i < nd; i++) tmp_d[i - 12] = diffed[i] - diffed[i - 12];
            nd -= 12; memcpy(diffed, tmp_d, nd * sizeof(double));
        }
        if (ar_specs[s_i].d > 0) {
            for (size_t i = 1; i < nd; i++) tmp_d[i - 1] = diffed[i] - diffed[i - 1];
            nd -= 1; memcpy(diffed, tmp_d, nd * sizeof(double));
        }
        int has_m = ar_specs[s_i].inc && (ar_specs[s_i].d + ar_specs[s_i].sd == 0);
        SarimaCtx sctx = {diffed, nd, 12, ar_specs[s_i].p, ar_specs[s_i].d, ar_specs[s_i].q,
                          ar_specs[s_i].sp, ar_specs[s_i].sd, ar_specs[s_i].sq, has_m};
        size_t n_par = sctx.p + sctx.q + sctx.sp + sctx.sq + (has_m ? 1 : 0);
        double u[8]; for (size_t i = 0; i < n_par; i++) u[i] = 0.1;
        if (has_m) u[n_par - 1] = vec_mean(diffed, nd);
        nelder_mead(n_par, u, sarima_nll, &sctx, 1e-7, 250);
        bfgs_minimize(n_par, u, sarima_nll, &sctx, 1e-8, 1e-6, 1e-5, 250);
        double phi_s[32], th_s[32], mu_v = 0.0, ll = 0.0, s2_v = 0.0;
        size_t p_s = 0, q_s = 0;
        expand_sarima_polys(u, &sctx, phi_s, &p_s, th_s, &q_s, &mu_v);
        kalman_general(diffed, nd, phi_s, p_s, th_s, q_s, mu_v, &ll, &s2_v, innov);
        double kp = (double)(n_par + 1), aic_v = -2.0 * ll + 2.0 * kp;
        double sse_v = 0.0, mae_s = 0.0;
        for (size_t i = 0; i < nd; i++) { sse_v += innov[i] * innov[i]; mae_s += fabs(innov[i]); }
        snprintf(cands[n_cand].name, 40, "%s", ar_specs[s_i].nm);
        cands[n_cand].aic = aic_v;
        cands[n_cand].aicc = aic_v + (2.0 * kp * (kp + 1.0)) / ((double)nd - kp - 1.0);
        cands[n_cand].rmse = sqrt(sse_v / (double)nd); cands[n_cand].mae = mae_s / (double)nd;
        double w_h[300], e_h[300];
        for (size_t i = 0; i < nd; i++) { w_h[i] = diffed[i] - mu_v; e_h[i] = innov[i]; }
        double fc_d[12];
        for (int h = 0; h < 12; h++) {
            double val = 0.0;
            for (size_t i = 1; i <= p_s; i++) if (nd + (size_t)h >= i) val += phi_s[i - 1] * w_h[nd + (size_t)h - i];
            for (size_t j = 1; j <= q_s; j++) if (nd + (size_t)h >= j) val += th_s[j - 1] * e_h[nd + (size_t)h - j];
            w_h[nd + (size_t)h] = val; e_h[nd + (size_t)h] = 0.0;
            fc_d[h] = mu_v + val;
        }
        if (ar_specs[s_i].d > 0) {
            double prev = ar_specs[s_i].sd > 0 ? (y[n - 1] - y[n - 13]) : y[n - 1];
            for (int h = 0; h < 12; h++) { prev += fc_d[h]; fc_d[h] = prev; }
        }
        if (ar_specs[s_i].sd > 0) {
            for (int h = 0; h < 12; h++) fc_d[h] += y[n - 12 + (size_t)h];
        }
        for (int h = 0; h < 12; h++) cands[n_cand].fc[h] = fc_d[h];
        n_cand++;
    }
    free(diffed); free(tmp_d); free(innov);

    int best_i = 0;
    for (int i = 1; i < n_cand; i++) if (cands[i].aicc < cands[best_i].aicc) best_i = i;
    double fc0 = cands[best_i].fc[0];

    /* Stage 6: 5 SVG XML buffers + full 6-section Markdown report buffer */
    char *svg_hist = (char *)malloc(8192);
    char *svg_qq = (char *)malloc(16384);
    char *svg_corr = (char *)malloc(2048);
    char *svg_dec = (char *)malloc(32768);
    char *svg_fc = (char *)malloc(32768);
    char *md = (char *)malloc(8192);

    double ymin = y[0], ymax = y[0];
    for (size_t i = 1; i < n; i++) { if (y[i] < ymin) ymin = y[i]; if (y[i] > ymax) ymax = y[i]; }
    double yspan = fmax(1e-9, ymax - ymin);
    int bins[12] = {0};
    for (size_t i = 0; i < n; i++) {
        int b = (int)(11.999 * (y[i] - ymin) / yspan);
        if (b < 0) b = 0;
        if (b > 11) b = 11;
        bins[b]++;
    }
    int ph = snprintf(svg_hist, 8192, "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"800\" height=\"440\">");
    for (int b = 0; b < 12; b++) {
        double bh = 300.0 * (double)bins[b] / (double)n * 3.0;
        ph += snprintf(svg_hist + ph, 8192 - (size_t)ph, "<rect x=\"%.1f\" y=\"%.1f\" width=\"50.0\" height=\"%.1f\" fill=\"#4c78a8\"/>", 60.0 + b * 56.0, 380.0 - bh, bh);
    }
    snprintf(svg_hist + ph, 8192 - (size_t)ph, "</svg>");

    double *ys_s = (double *)malloc(n * sizeof(double));
    memcpy(ys_s, y, n * sizeof(double));
    qsort(ys_s, n, sizeof(double), cmp_double);
    int pq = snprintf(svg_qq, 16384, "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"760\" height=\"440\">");
    for (size_t i = 0; i < n && pq < 16300; i++) {
        double zq = qnorm_std(((double)i + 0.625) / ((double)n + 0.25));
        pq += snprintf(svg_qq + pq, 16384 - (size_t)pq, "<circle cx=\"%.1f\" cy=\"%.1f\" r=\"2.5\" fill=\"#4c78a8\"/>", 380.0 + zq * 90.0, 380.0 - 320.0 * (ys_s[i] - ymin) / yspan);
    }
    snprintf(svg_qq + pq, 16384 - (size_t)pq, "</svg>");
    free(ys_s);

    snprintf(svg_corr, 2048, "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"480\" height=\"420\"><rect x=\"80\" y=\"60\" width=\"120\" height=\"120\" fill=\"#2166ac\"/><rect x=\"200\" y=\"60\" width=\"120\" height=\"120\" fill=\"#4393c3\"/><text x=\"260\" y=\"120\">%.3f</text></svg>", cor_yx);

    int pd = snprintf(svg_dec, 32768, "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"800\" height=\"580\"><polyline fill=\"none\" stroke=\"#1f77b4\" points=\"");
    for (size_t i = 0; i < n && pd < 16000; i++) pd += snprintf(svg_dec + pd, 32768 - (size_t)pd, "%s%.1f,%.1f", i ? " " : "", 60.0 + 680.0 * (double)i / (double)(n - 1), 200.0 - 120.0 * (tr[i] - ymin) / yspan);
    pd += snprintf(svg_dec + pd, 32768 - (size_t)pd, "\"/><polyline fill=\"none\" stroke=\"#2ca02c\" points=\"");
    for (size_t i = 0; i < n && pd < 28000; i++) pd += snprintf(svg_dec + pd, 32768 - (size_t)pd, "%s%.1f,%.1f", i ? " " : "", 60.0 + 680.0 * (double)i / (double)(n - 1), 360.0 - 4.0 * se[i]);
    snprintf(svg_dec + pd, 32768 - (size_t)pd, "\"/></svg>");

    int pfc = snprintf(svg_fc, 32768, "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"800\" height=\"440\"><polyline fill=\"none\" stroke=\"#333333\" stroke-width=\"1.5\" points=\"");
    for (size_t i = 0; i < n && pfc < 28000; i++) pfc += snprintf(svg_fc + pfc, 32768 - (size_t)pfc, "%s%.1f,%.1f", i ? " " : "", 60.0 + 680.0 * (double)i / (double)(n + 11), 380.0 - 300.0 * (y[i] - ymin) / yspan);
    pfc += snprintf(svg_fc + pfc, 32768 - (size_t)pfc, "\"/><polyline fill=\"none\" stroke=\"#d62728\" stroke-width=\"2\" points=\"");
    for (int h = 0; h < 12 && pfc < 32600; h++) pfc += snprintf(svg_fc + pfc, 32768 - (size_t)pfc, "%s%.1f,%.1f", h ? " " : "", 60.0 + 680.0 * (double)(n + (size_t)h) / (double)(n + 11), 380.0 - 300.0 * (cands[best_i].fc[h] - ymin) / yspan);
    pfc += snprintf(svg_fc + pfc, 32768 - (size_t)pfc, "\"/></svg>");

    int pm = snprintf(md, 8192,
        "# Informe Automático: timeseries_monthly\n\n## 1. Resumen Ejecutivo\nFilas: %llu, Columnas: 2. Modelo: %s.\n\n"
        "## 2. Auditoría\n- y: n_clean=%llu, outliers=%llu\n- x_cov: n_clean=%llu, outliers=%llu\n\n"
        "## 3. Normalidad\n- y: media=%.4f, sd=%.4f, SW=%.4f, JB=%.4f\n\n"
        "## 4. Correlaciones\n- Pearson=%.4f, Spearman=%.4f\n\n"
        "## 5. Series Temporales\n- ADF=%.4f, KPSS=%.4f\n\n"
        "## 6. Modelos\n| Modelo | AICc | AIC | RMSE | MAE |\n|---|---:|---:|---:|---:|\n",
        (unsigned long long)n, cands[best_i].name, (unsigned long long)n_clean[0], (unsigned long long)n_out[0],
        (unsigned long long)n_clean[1], (unsigned long long)n_out[1], sum_mean[0], sum_sd[0], sw_w[0], jb_s[0],
        cor_yx, spear_yx, adf_stat, kpss_stat);
    for (int i = 0; i < n_cand && pm < 7800; i++) {
        pm += snprintf(md + pm, 8192 - (size_t)pm, "| %s | %.2f | %.2f | %.4f | %.4f |\n",
                       cands[i].name, cands[i].aicc, cands[i].aic, cands[i].rmse, cands[i].mae);
    }

    snprintf(parity_buf, buf_sz,
        "{\"mean\":%.16g,\"sd\":%.16g,\"cor\":%.16g,\"adf_stat\":%.16g,\"kpss_stat\":%.16g,\"fc0\":%.16g,\"n_candidates\":%d,\"n_svgs\":5,\"svg_len\":%d,\"md_len\":%d}",
        sum_mean[0], sum_sd[0], cor_yx, adf_stat, kpss_stat, fc0, n_cand, pfc, pm);
    free(svg_hist); free(svg_qq); free(svg_corr); free(svg_dec); free(svg_fc); free(md);
    free(clean[0]); free(clean[1]); free(aligned[0]); free(aligned[1]);
    free(tr); free(se); free(rm); free(dy); free(X_adf); free(yt_adf);
    free(beta_adf); free(R_adf); free(res_kp); free(c[0]); free(c[1]);
    return 1;
}
