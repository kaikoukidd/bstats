#define _CRT_SECURE_NO_WARNINGS
#include "common.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>

double now_ns(void) {
    static LARGE_INTEGER freq = {0};
    if (freq.QuadPart == 0) QueryPerformanceFrequency(&freq);
    LARGE_INTEGER ctr;
    QueryPerformanceCounter(&ctr);
    return (double)ctr.QuadPart * 1e9 / (double)freq.QuadPart;
}

/* -------------------------------------------------------------------------- */
/* Deterministic PRNG (xorshift64*)                                           */
/* -------------------------------------------------------------------------- */
uint64_t rng_next_u64(Rng *r) {
    uint64_t x = r->state;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    r->state = x;
    return x * 2685821657736338717ULL;
}

double rng_next_f64(Rng *r) {
    return (double)(rng_next_u64(r) >> 11) * (1.0 / 9007199254740992.0);
}

size_t rng_below(Rng *r, size_t n) {
    return (size_t)(rng_next_u64(r) % (uint64_t)n);
}

/* -------------------------------------------------------------------------- */
/* Sorting & basic descriptive helpers                                        */
/* -------------------------------------------------------------------------- */
int cmp_double(const void *a, const void *b) {
    double da = *(const double *)a;
    double db = *(const double *)b;
    return (da > db) - (da < db);
}

double vec_mean(const double *x, size_t n) {
    double s = 0.0;
    for (size_t i = 0; i < n; i++) s += x[i];
    double m0 = s / (double)n;
    double c = 0.0;
    for (size_t i = 0; i < n; i++) c += (x[i] - m0);
    return m0 + c / (double)n;
}

double vec_sd(const double *x, size_t n, double ddof) {
    double m = vec_mean(x, n);
    double s2 = 0.0, s1 = 0.0;
    for (size_t i = 0; i < n; i++) {
        double d = x[i] - m;
        s2 += d * d;
        s1 += d;
    }
    double ss = s2 - (s1 * s1) / (double)n;
    if (ss < 0.0) ss = 0.0;
    return sqrt(ss / ((double)n - ddof));
}

double quantile7_sorted(const double *sorted, size_t n, double p) {
    if (n == 1) return sorted[0];
    if (p <= 0.0) return sorted[0];
    if (p >= 1.0) return sorted[n - 1];
    double idx = 1.0 + (double)(n - 1) * p;
    double lo_f = floor(idx);
    size_t lo = (size_t)lo_f - 1;
    size_t hi = (lo + 1 < n) ? (lo + 1) : (n - 1);
    double h = idx - lo_f;
    return (1.0 - h) * sorted[lo] + h * sorted[hi];
}

/* -------------------------------------------------------------------------- */
/* Distributions & Special Functions (Norm, Wichura qnorm, betainc -> pt)     */
/* -------------------------------------------------------------------------- */
double dnorm_val(double x, double mu, double sd) {
    double z = (x - mu) / sd;
    return exp(-0.5 * z * z) / (sd * sqrt(2.0 * M_PI));
}

double pnorm_val(double x, double mu, double sd) {
    double z = (x - mu) / sd;
    return 0.5 * erfc(-z * 0.70710678118654752440);
}

double pnorm_upper_val(double x, double mu, double sd) {
    double z = (x - mu) / sd;
    return 0.5 * erfc(z * 0.70710678118654752440);
}

double qnorm_std(double p) {
    if (p <= 0.0) return -INFINITY;
    if (p >= 1.0) return INFINITY;
    if (p == 0.5) return 0.0;
    double q = p - 0.5;
    if (fabs(q) <= 0.425) {
        double r = 0.180625 - q * q;
        double num = (((((((2509.0809287301226727 * r + 33430.575583588128105) * r +
            67265.770927008700853) * r + 45921.953931549871457) * r +
            13731.693765509461125) * r + 1971.5909503065514427) * r +
            133.14166789178437745) * r + 3.3871328727963666080);
        double den = (((((((5226.4952788528545610 * r + 28729.085735721942674) * r +
            39307.895800092710610) * r + 21213.794301586595867) * r +
            5394.1960214247511077) * r + 687.18700749205790830) * r +
            42.313330701600911252) * r + 1.0);
        return q * num / den;
    }
    double pp = (q < 0.0) ? p : (1.0 - p);
    double r = sqrt(-log(pp));
    double val;
    if (r <= 5.0) {
        double s = r - 1.6;
        double num = (((((((7.74545014278341407640e-4 * s + 2.27238449892691845833e-2) * s +
            2.41780725177450611770e-1) * s + 1.27045825245236838258) * s +
            3.64784832476320460504) * s + 5.76949722146069140550) * s +
            4.63033784615654729595) * s + 1.42343711074968357734);
        double den = (((((((1.05075007164441684324e-9 * s + 5.47593808499534494600e-4) * s +
            1.51986665636164571966e-2) * s + 1.48103976427480074590e-1) * s +
            6.89767334985100004550e-1) * s + 1.67638483018380384940) * s +
            2.05319162663775882187) * s + 1.0);
        val = num / den;
    } else {
        double s = r - 5.0;
        double num = (((((((2.01033439929228813265e-7 * s + 2.71155556874348757815e-5) * s +
            1.24266094738807843860e-3) * s + 2.65321895265761230930e-2) * s +
            2.96560571828504891230e-1) * s + 1.78482653991729133580) * s +
            5.46378491116411436990) * s + 6.65790464350110377720);
        double den = (((((((2.04426310338993978564e-15 * s + 1.42151175831644588870e-7) * s +
            1.84631831751005468180e-5) * s + 7.86869131145613259100e-4) * s +
            1.48753612908506148525e-2) * s + 1.36929880922735805310e-1) * s +
            5.99832206555887937690e-1) * s + 1.0);
        val = num / den;
    }
    return (q < 0.0) ? -val : val;
}

double betacf(double a, double b, double x) {
    const double fpmin = 1e-300;
    double qab = a + b, qap = a + 1.0, qam = a - 1.0;
    double c = 1.0, d = 1.0 - qab * x / qap;
    if (fabs(d) < fpmin) d = fpmin;
    d = 1.0 / d;
    double h = d;
    for (int m = 1; m <= 200; m++) {
        double m2 = 2.0 * m;
        double aa = m * (b - m) * x / ((qam + m2) * (a + m2));
        d = 1.0 + aa * d; if (fabs(d) < fpmin) d = fpmin;
        c = 1.0 + aa / c; if (fabs(c) < fpmin) c = fpmin;
        d = 1.0 / d;
        h *= d * c;
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2));
        d = 1.0 + aa * d; if (fabs(d) < fpmin) d = fpmin;
        c = 1.0 + aa / c; if (fabs(c) < fpmin) c = fpmin;
        d = 1.0 / d;
        double del = d * c;
        h *= del;
        if (fabs(del - 1.0) < 3e-15) break;
    }
    return h;
}

double betainc_val(double x, double a, double b) {
    if (x <= 0.0) return 0.0;
    if (x >= 1.0) return 1.0;
    double bt = exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * log(x) + b * log(1.0 - x));
    if (x < (a + 1.0) / (a + b + 2.0)) {
        return bt * betacf(a, b, x) / a;
    } else {
        return 1.0 - bt * betacf(b, a, 1.0 - x) / b;
    }
}

double pt_val(double q, double df) {
    double x = df / (df + q * q);
    double ib = betainc_val(x, 0.5 * df, 0.5);
    return (q >= 0.0) ? (1.0 - 0.5 * ib) : (0.5 * ib);
}

static double eval_poly_rev(const double *c, size_t n, double x) {
    double acc = c[n - 1];
    for (size_t i = n - 1; i > 0; i--) acc = acc * x + c[i - 1];
    return acc;
}

void shapiro_wilk(const double *xs, size_t n, double *w_out, double *p_out) {
    double *sorted = (double *)malloc(n * sizeof(double));
    memcpy(sorted, xs, n * sizeof(double));
    qsort(sorted, n, sizeof(double), cmp_double);
    double xmin = sorted[0], rng = sorted[n - 1] - xmin;
    double *work = (double *)malloc(n * sizeof(double));
    int scale_down = (rng < 1e-10) || (fabs(xmin) > 1e6 * rng);
    for (size_t i = 0; i < n; i++) work[i] = scale_down ? ((sorted[i] - xmin) / rng) : (sorted[i] - xmin);

    size_t nn2 = n / 2;
    double *a = (double *)calloc(nn2 + 1, sizeof(double));
    double an = (double)n, an25 = an + 0.25, summ2 = 0.0;
    for (size_t i = 1; i <= nn2; i++) {
        double mi = qnorm_std(((double)i - 0.375) / an25);
        a[i] = mi; summ2 += mi * mi;
    }
    summ2 *= 2.0;
    double ssumm2 = sqrt(summ2), rsn = 1.0 / sqrt(an);
    static const double c1[6] = {0.0, 0.221157, -0.147981, -2.07119, 4.434685, -2.706056};
    static const double c2[6] = {0.0, 0.042981, -0.293762, -1.752461, 5.682633, -3.582633};
    double a1 = eval_poly_rev(c1, 6, rsn) - a[1] / ssumm2;
    size_t i1 = 2; double fac = 1.0;
    if (n > 5) {
        i1 = 3;
        double a2 = -a[2] / ssumm2 + eval_poly_rev(c2, 6, rsn);
        fac = sqrt((summ2 - 2.0 * a[1] * a[1] - 2.0 * a[2] * a[2]) / (1.0 - 2.0 * a1 * a1 - 2.0 * a2 * a2));
        a[2] = a2;
    } else {
        fac = sqrt((summ2 - 2.0 * a[1] * a[1]) / (1.0 - 2.0 * a1 * a1));
    }
    a[1] = a1;
    for (size_t i = i1; i <= nn2; i++) a[i] = -a[i] / fac;

    double w_num = 0.0;
    for (size_t i = 1; i <= nn2; i++) w_num += a[i] * (work[n - i] - work[i - 1]);
    double mw = vec_mean(work, n), ss = 0.0;
    for (size_t i = 0; i < n; i++) { double d = work[i] - mw; ss += d * d; }
    double w = (w_num * w_num) / ss;
    if (w > 1.0) w = 1.0;
    double y = log(1.0 - w);
    double xx = log(an);
    static const double c5[4] = {-1.5861, -0.31082, -0.083751, 0.0038915};
    static const double c6[3] = {-0.4803, -0.082676, 0.0030302};
    double m = eval_poly_rev(c5, 4, xx), s = exp(eval_poly_rev(c6, 3, xx));
    *w_out = w;
    *p_out = pnorm_upper_val((y - m) / s, 0.0, 1.0);
    free(sorted); free(work); free(a);
}

/* -------------------------------------------------------------------------- */
/* Linear Algebra: Cholesky, Householder/MGS QR, Jacobi SVD, Matrix Solve     */
/* -------------------------------------------------------------------------- */
int cholesky_decomp(size_t n, const double *A, double *L) {
    memset(L, 0, n * n * sizeof(double));
    for (size_t i = 0; i < n; i++) {
        for (size_t j = 0; j < i; j++) {
            double acc = 0.5 * (A[i * n + j] + A[j * n + i]);
            for (size_t k = 0; k < j; k++) acc -= L[i * n + k] * L[j * n + k];
            L[i * n + j] = acc / L[j * n + j];
        }
        double diag = A[i * n + i];
        for (size_t k = 0; k < i; k++) diag -= L[i * n + k] * L[i * n + k];
        if (diag <= 0.0 || !isfinite(diag)) return -1;
        L[i * n + i] = sqrt(diag);
    }
    return 0;
}

void solve_cholesky(size_t n, const double *L, const double *b, double *x) {
    double *y = (double *)malloc(n * sizeof(double));
    for (size_t i = 0; i < n; i++) {
        double acc = b[i];
        for (size_t k = 0; k < i; k++) acc -= L[i * n + k] * y[k];
        y[i] = acc / L[i * n + i];
    }
    for (size_t s = n; s > 0; s--) {
        size_t i = s - 1;
        double acc = y[i];
        for (size_t k = i + 1; k < n; k++) acc -= L[k * n + i] * x[k];
        x[i] = acc / L[i * n + i];
    }
    free(y);
}

void jacobi_svd(size_t m, size_t n, const double *A, double *U, double *S, double *V) {
    memcpy(U, A, m * n * sizeof(double));
    memset(V, 0, n * n * sizeof(double));
    for (size_t i = 0; i < n; i++) V[i * n + i] = 1.0;

    for (int sweep = 0; sweep < 60; sweep++) {
        int rotated = 0;
        for (size_t p = 0; p < n; p++) {
            for (size_t q = p + 1; q < n; q++) {
                double app = 0.0, aqq = 0.0, apq = 0.0;
                for (size_t i = 0; i < m; i++) {
                    double up = U[i * n + p], uq = U[i * n + q];
                    app += up * up;
                    aqq += uq * uq;
                    apq += up * uq;
                }
                if (app > 0.0 && aqq > 0.0 && fabs(apq) > 1e-15 * sqrt(app * aqq)) {
                    rotated = 1;
                    double tau = (aqq - app) / (2.0 * apq);
                    double t = (tau >= 0.0) ? (1.0 / (tau + sqrt(1.0 + tau * tau)))
                                            : (-1.0 / (-tau + sqrt(1.0 + tau * tau)));
                    double c = 1.0 / sqrt(1.0 + t * t);
                    double s = t * c;
                    for (size_t i = 0; i < m; i++) {
                        double up = U[i * n + p], uq = U[i * n + q];
                        U[i * n + p] = c * up - s * uq;
                        U[i * n + q] = s * up + c * uq;
                    }
                    for (size_t i = 0; i < n; i++) {
                        double vp = V[i * n + p], vq = V[i * n + q];
                        V[i * n + p] = c * vp - s * vq;
                        V[i * n + q] = s * vp + c * vq;
                    }
                }
            }
        }
        if (!rotated) break;
    }

    size_t *ord = (size_t *)malloc(n * sizeof(size_t));
    for (size_t j = 0; j < n; j++) {
        double ssq = 0.0;
        for (size_t i = 0; i < m; i++) ssq += U[i * n + j] * U[i * n + j];
        S[j] = sqrt(ssq);
        if (S[j] > 0.0) {
            for (size_t i = 0; i < m; i++) U[i * n + j] /= S[j];
        }
        ord[j] = j;
    }
    for (size_t i = 0; i < n; i++) {
        for (size_t j = i + 1; j < n; j++) {
            if (S[j] > S[i]) {
                double ts = S[i]; S[i] = S[j]; S[j] = ts;
                for (size_t r = 0; r < m; r++) {
                    double tu = U[r * n + i]; U[r * n + i] = U[r * n + j]; U[r * n + j] = tu;
                }
                for (size_t r = 0; r < n; r++) {
                    double tv = V[r * n + i]; V[r * n + i] = V[r * n + j]; V[r * n + j] = tv;
                }
            }
        }
    }
    free(ord);
}

void qr_ols(size_t n, size_t p, const double *X, const double *y, double *beta, double *R_out) {
    double *Q = (double *)malloc(n * p * sizeof(double));
    double *R = (double *)calloc(p * p, sizeof(double));
    memcpy(Q, X, n * p * sizeof(double));
    for (size_t k = 0; k < p; k++) {
        double norm = 0.0;
        for (size_t i = 0; i < n; i++) norm += Q[i * p + k] * Q[i * p + k];
        norm = sqrt(norm);
        R[k * p + k] = norm;
        if (norm > 0.0) {
            for (size_t i = 0; i < n; i++) Q[i * p + k] /= norm;
        }
        for (size_t j = k + 1; j < p; j++) {
            double dot = 0.0;
            for (size_t i = 0; i < n; i++) dot += Q[i * p + k] * Q[i * p + j];
            R[k * p + j] = dot;
            for (size_t i = 0; i < n; i++) Q[i * p + j] -= dot * Q[i * p + k];
        }
    }
    double *qty = (double *)calloc(p, sizeof(double));
    for (size_t j = 0; j < p; j++) {
        double s = 0.0;
        for (size_t i = 0; i < n; i++) s += Q[i * p + j] * y[i];
        qty[j] = s;
    }
    for (size_t s = p; s > 0; s--) {
        size_t i = s - 1;
        double acc = qty[i];
        for (size_t j = i + 1; j < p; j++) acc -= R[i * p + j] * beta[j];
        beta[i] = acc / R[i * p + i];
    }
    if (R_out) memcpy(R_out, R, p * p * sizeof(double));
    free(Q); free(R); free(qty);
}

void solve_linear(size_t n, double *A, double *b, double *x) {
    for (size_t k = 0; k < n; k++) {
        size_t piv = k;
        double mx = fabs(A[k * n + k]);
        for (size_t i = k + 1; i < n; i++) {
            if (fabs(A[i * n + k]) > mx) { mx = fabs(A[i * n + k]); piv = i; }
        }
        if (piv != k) {
            for (size_t j = k; j < n; j++) {
                double t = A[k * n + j]; A[k * n + j] = A[piv * n + j]; A[piv * n + j] = t;
            }
            double tb = b[k]; b[k] = b[piv]; b[piv] = tb;
        }
        for (size_t i = k + 1; i < n; i++) {
            double f = A[i * n + k] / A[k * n + k];
            for (size_t j = k; j < n; j++) A[i * n + j] -= f * A[k * n + j];
            b[i] -= f * b[k];
        }
    }
    for (size_t s = n; s > 0; s--) {
        size_t i = s - 1;
        double acc = b[i];
        for (size_t j = i + 1; j < n; j++) acc -= A[i * n + j] * x[j];
        x[i] = acc / A[i * n + i];
    }
}

/* -------------------------------------------------------------------------- */
/* BFGS & Nelder-Mead Optimizers                                              */
/* -------------------------------------------------------------------------- */
void grad_fd(size_t n, double *x, double eps, ObjFn fn, void *ctx, double *g) {
    for (size_t i = 0; i < n; i++) {
        double xi = x[i];
        double h = eps * fmax(1.0, fabs(xi));
        x[i] = xi + h; double fp = fn(x, ctx);
        x[i] = xi - h; double fm = fn(x, ctx);
        x[i] = xi;
        g[i] = (fp - fm) / (2.0 * h);
    }
}

double bfgs_minimize(size_t n, double *x, ObjFn fn, void *ctx, double tol, double grad_tol, double step_size, int max_iter) {
    double *g = (double *)malloc(n * sizeof(double));
    double *g_next = (double *)malloc(n * sizeof(double));
    double *p = (double *)malloc(n * sizeof(double));
    double *x_next = (double *)malloc(n * sizeof(double));
    double *s = (double *)malloc(n * sizeof(double));
    double *y = (double *)malloc(n * sizeof(double));
    double *hy = (double *)malloc(n * sizeof(double));
    double *h_inv = (double *)calloc(n * n, sizeof(double));
    for (size_t i = 0; i < n; i++) h_inv[i * n + i] = 1.0;

    double f_cur = fn(x, ctx);
    grad_fd(n, x, step_size, fn, ctx, g);

    for (int iter = 0; iter < max_iter; iter++) {
        double g_inf = 0.0;
        for (size_t i = 0; i < n; i++) if (fabs(g[i]) > g_inf) g_inf = fabs(g[i]);
        if (g_inf <= grad_tol) break;

        double dg = 0.0, p_inf = 0.0;
        for (size_t i = 0; i < n; i++) {
            double acc = 0.0;
            for (size_t j = 0; j < n; j++) acc += h_inv[i * n + j] * g[j];
            p[i] = -acc;
            dg += g[i] * p[i];
            if (fabs(p[i]) > p_inf) p_inf = fabs(p[i]);
        }
        int is_sd = 0;
        if (dg >= 0.0 || !isfinite(dg)) {
            memset(h_inv, 0, n * n * sizeof(double));
            dg = 0.0; p_inf = 0.0;
            for (size_t i = 0; i < n; i++) {
                h_inv[i * n + i] = 1.0;
                p[i] = -g[i];
                dg -= g[i] * g[i];
                if (fabs(p[i]) > p_inf) p_inf = fabs(p[i]);
            }
            is_sd = 1;
        }

        double alpha = 1.0, f_next = f_cur;
        int found = 0;
        for (int ls = 0; ls < 55; ls++) {
            for (size_t i = 0; i < n; i++) x_next[i] = x[i] + alpha * p[i];
            double fc = fn(x_next, ctx);
            if (isfinite(fc) && fc <= f_cur + 1e-4 * alpha * dg) {
                f_next = fc; found = 1; break;
            }
            alpha *= 0.5;
            if (alpha * p_inf < 1e-16) break;
        }
        if (!found && !is_sd) {
            memset(h_inv, 0, n * n * sizeof(double));
            dg = 0.0; p_inf = 0.0;
            for (size_t i = 0; i < n; i++) {
                h_inv[i * n + i] = 1.0;
                p[i] = -g[i];
                dg -= g[i] * g[i];
                if (fabs(p[i]) > p_inf) p_inf = fabs(p[i]);
            }
            alpha = 1.0;
            for (int ls = 0; ls < 55; ls++) {
                for (size_t i = 0; i < n; i++) x_next[i] = x[i] + alpha * p[i];
                double fc = fn(x_next, ctx);
                if (isfinite(fc) && fc <= f_cur + 1e-4 * alpha * dg) {
                    f_next = fc; found = 1; break;
                }
                alpha *= 0.5;
                if (alpha * p_inf < 1e-16) break;
            }
        }
        if (!found) break;

        grad_fd(n, x_next, step_size, fn, ctx, g_next);
        double sy = 0.0, sn2 = 0.0, yn2 = 0.0, s_inf = 0.0;
        for (size_t i = 0; i < n; i++) {
            s[i] = x_next[i] - x[i];
            y[i] = g_next[i] - g[i];
            sy += s[i] * y[i];
            sn2 += s[i] * s[i];
            yn2 += y[i] * y[i];
            if (fabs(s[i]) > s_inf) s_inf = fabs(s[i]);
        }
        if (sy > 1e-12 * sqrt(sn2) * sqrt(yn2)) {
            double rho = 1.0 / sy, yhy = 0.0;
            for (size_t i = 0; i < n; i++) {
                double acc = 0.0;
                for (size_t j = 0; j < n; j++) acc += h_inv[i * n + j] * y[j];
                hy[i] = acc;
                yhy += y[i] * acc;
            }
            double coeff = (1.0 + rho * yhy) * rho;
            for (size_t i = 0; i < n; i++) {
                for (size_t j = 0; j < n; j++) {
                    h_inv[i * n + j] += coeff * s[i] * s[j] - rho * (hy[i] * s[j] + s[i] * hy[j]);
                }
            }
        } else {
            memset(h_inv, 0, n * n * sizeof(double));
            for (size_t i = 0; i < n; i++) h_inv[i * n + i] = 1.0;
        }
        double f_diff = fabs(f_next - f_cur);
        memcpy(x, x_next, n * sizeof(double));
        memcpy(g, g_next, n * sizeof(double));
        f_cur = f_next;
        if (s_inf <= tol * 1e-4 && f_diff <= tol * (1.0 + fabs(f_cur))) break;
    }

    free(g); free(g_next); free(p); free(x_next); free(s); free(y); free(hy); free(h_inv);
    return f_cur;
}

double nelder_mead(size_t n, double *x, ObjFn fn, void *ctx, double tol, int max_iter) {
    size_t m = n + 1;
    double *sim = (double *)malloc(m * n * sizeof(double));
    double *fvals = (double *)malloc(m * sizeof(double));
    double *centroid = (double *)malloc(n * sizeof(double));
    double *xr = (double *)malloc(n * sizeof(double));
    double *xe = (double *)malloc(n * sizeof(double));
    double *xc = (double *)malloc(n * sizeof(double));
    size_t *ord = (size_t *)malloc(m * sizeof(size_t));

    memcpy(sim, x, n * sizeof(double));
    fvals[0] = fn(x, ctx);
    for (size_t i = 0; i < n; i++) {
        memcpy(sim + (i + 1) * n, x, n * sizeof(double));
        double h = (fabs(x[i]) > 1e-12) ? (0.05 * x[i]) : 0.00025;
        sim[(i + 1) * n + i] += h;
        fvals[i + 1] = fn(sim + (i + 1) * n, ctx);
    }

    for (int iter = 0; iter < max_iter; iter++) {
        for (size_t i = 0; i < m; i++) ord[i] = i;
        for (size_t i = 0; i < m; i++) {
            for (size_t j = i + 1; j < m; j++) {
                if (fvals[ord[j]] < fvals[ord[i]]) { size_t t = ord[i]; ord[i] = ord[j]; ord[j] = t; }
            }
        }
        size_t best = ord[0], worst = ord[m - 1], sec_worst = ord[m - 2];
        double f_span = fabs(fvals[worst] - fvals[best]);
        double x_span = 0.0;
        for (size_t i = 1; i < m; i++) {
            for (size_t j = 0; j < n; j++) {
                double d = fabs(sim[ord[i] * n + j] - sim[best * n + j]);
                if (d > x_span) x_span = d;
            }
        }
        if (f_span <= tol && x_span <= tol) break;

        for (size_t j = 0; j < n; j++) {
            double s = 0.0;
            for (size_t i = 0; i < n; i++) s += sim[ord[i] * n + j];
            centroid[j] = s / (double)n;
            xr[j] = centroid[j] + 1.0 * (centroid[j] - sim[worst * n + j]);
        }
        double fr = fn(xr, ctx);
        if (fr < fvals[sec_worst] && fr >= fvals[best]) {
            memcpy(sim + worst * n, xr, n * sizeof(double)); fvals[worst] = fr;
        } else if (fr < fvals[best]) {
            for (size_t j = 0; j < n; j++) xe[j] = centroid[j] + 2.0 * (xr[j] - centroid[j]);
            double fe = fn(xe, ctx);
            if (fe < fr) { memcpy(sim + worst * n, xe, n * sizeof(double)); fvals[worst] = fe; }
            else { memcpy(sim + worst * n, xr, n * sizeof(double)); fvals[worst] = fr; }
        } else {
            int shrink = 0;
            if (fr < fvals[worst]) {
                for (size_t j = 0; j < n; j++) xc[j] = centroid[j] + 0.5 * (xr[j] - centroid[j]);
                double fc = fn(xc, ctx);
                if (fc <= fr) { memcpy(sim + worst * n, xc, n * sizeof(double)); fvals[worst] = fc; }
                else shrink = 1;
            } else {
                for (size_t j = 0; j < n; j++) xc[j] = centroid[j] + 0.5 * (sim[worst * n + j] - centroid[j]);
                double fc = fn(xc, ctx);
                if (fc < fvals[worst]) { memcpy(sim + worst * n, xc, n * sizeof(double)); fvals[worst] = fc; }
                else shrink = 1;
            }
            if (shrink) {
                for (size_t i = 1; i < m; i++) {
                    size_t idx = ord[i];
                    for (size_t j = 0; j < n; j++) {
                        sim[idx * n + j] = sim[best * n + j] + 0.5 * (sim[idx * n + j] - sim[best * n + j]);
                    }
                    fvals[idx] = fn(sim + idx * n, ctx);
                }
            }
        }
    }
    size_t best = 0;
    for (size_t i = 1; i < m; i++) if (fvals[i] < fvals[best]) best = i;
    memcpy(x, sim + best * n, n * sizeof(double));
    double fb = fvals[best];
    free(sim); free(fvals); free(centroid); free(xr); free(xe); free(xc); free(ord);
    return fb;
}

/* -------------------------------------------------------------------------- */
/* SQLite query helpers                                                       */
/* -------------------------------------------------------------------------- */
size_t query_doubles(sqlite3 *db, const char *sql, int ncols, double **cols_out) {
    sqlite3_stmt *stmt = NULL;
    if (sqlite3_prepare_v2(db, sql, -1, &stmt, NULL) != SQLITE_OK) {
        fprintf(stderr, "SQLite prepare failed: %s\n", sqlite3_errmsg(db));
        exit(1);
    }
    size_t cap = 1024, nrows = 0;
    for (int c = 0; c < ncols; c++) cols_out[c] = (double *)malloc(cap * sizeof(double));
    int rc;
    while ((rc = sqlite3_step(stmt)) == SQLITE_ROW) {
        if (nrows == cap) {
            cap *= 2;
            for (int c = 0; c < ncols; c++) cols_out[c] = (double *)realloc(cols_out[c], cap * sizeof(double));
        }
        for (int c = 0; c < ncols; c++) {
            cols_out[c][nrows] = (sqlite3_column_type(stmt, c) == SQLITE_NULL) ? NAN : sqlite3_column_double(stmt, c);
        }
        nrows++;
    }
    sqlite3_finalize(stmt);
    return nrows;
}
