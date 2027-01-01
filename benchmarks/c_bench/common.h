#ifndef C_BENCH_COMMON_H
#define C_BENCH_COMMON_H

#include <math.h>
#include <sqlite3.h>
#include <stddef.h>
#include <stdint.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

/* High-resolution monotonic timer (nanoseconds) */
double now_ns(void);

/* Deterministic PRNG (xorshift64*) */
typedef struct {
    uint64_t state;
} Rng;

uint64_t rng_next_u64(Rng *r);
double rng_next_f64(Rng *r);
size_t rng_below(Rng *r, size_t n);

/* Sorting & basic descriptive helpers */
int cmp_double(const void *a, const void *b);
double vec_mean(const double *x, size_t n);
double vec_sd(const double *x, size_t n, double ddof);
double quantile7_sorted(const double *sorted, size_t n, double p);

/* Distributions & special functions */
double dnorm_val(double x, double mu, double sd);
double pnorm_val(double x, double mu, double sd);
double pnorm_upper_val(double x, double mu, double sd);
double qnorm_std(double p);
double betacf(double a, double b, double x);
double betainc_val(double x, double a, double b);
double pt_val(double q, double df);
void shapiro_wilk(const double *xs, size_t n, double *w_out, double *p_out);

/* Linear algebra */
int cholesky_decomp(size_t n, const double *A, double *L);
void solve_cholesky(size_t n, const double *L, const double *b, double *x);
void jacobi_svd(size_t m, size_t n, const double *A, double *U, double *S, double *V);
void qr_ols(size_t n, size_t p, const double *X, const double *y, double *beta, double *R_out);
void solve_linear(size_t n, double *A, double *b, double *x);

/* Optimization */
typedef double (*ObjFn)(const double *x, void *ctx);

void grad_fd(size_t n, double *x, double eps, ObjFn fn, void *ctx, double *g);
double bfgs_minimize(size_t n, double *x, ObjFn fn, void *ctx, double tol, double grad_tol, double step_size, int max_iter);
double nelder_mead(size_t n, double *x, ObjFn fn, void *ctx, double tol, int max_iter);

/* SQLite query helper */
size_t query_doubles(sqlite3 *db, const char *sql, int ncols, double **cols_out);

#endif /* C_BENCH_COMMON_H */
