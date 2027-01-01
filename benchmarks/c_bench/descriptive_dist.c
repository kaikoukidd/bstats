#define _CRT_SECURE_NO_WARNINGS
#include "common.h"
#include "workloads.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int run_preprocess_pipeline(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *c[2];
    size_t n = query_doubles(db, "SELECT idx, val FROM preprocess_series ORDER BY idx", 2, c);
    double *imp = (double *)malloc(n * sizeof(double));
    memcpy(imp, c[1], n * sizeof(double));
    size_t first = 0; while (first < n && isnan(imp[first])) first++;
    size_t last = n - 1; while (last > 0 && isnan(imp[last])) last--;
    for (size_t i = 0; i < first; i++) imp[i] = imp[first];
    for (size_t i = last + 1; i < n; i++) imp[i] = imp[last];
    size_t prev = first;
    for (size_t i = first + 1; i <= last; i++) {
        if (!isnan(imp[i])) {
            if (i > prev + 1) {
                double y0 = imp[prev], y1 = imp[i], span = (double)(i - prev);
                for (size_t k = prev + 1; k < i; k++) imp[k] = y0 + ((double)(k - prev) / span) * (y1 - y0);
            }
            prev = i;
        }
    }
    double *sorted = (double *)malloc(n * sizeof(double));
    memcpy(sorted, imp, n * sizeof(double));
    qsort(sorted, n, sizeof(double), cmp_double);
    double q1 = quantile7_sorted(sorted, n, 0.25), q3 = quantile7_sorted(sorted, n, 0.75);
    double iqr = q3 - q1, lo = q1 - 1.5 * iqr, hi = q3 + 1.5 * iqr;
    int out_cnt = 0;
    for (size_t i = 0; i < n; i++) if (imp[i] < lo || imp[i] > hi) out_cnt++;
    double m = vec_mean(imp, n), sd = vec_sd(imp, n, 1.0);
    double sum_abs = 0.0;
    for (size_t i = 0; i < n; i++) { imp[i] = (imp[i] - m) / sd; sum_abs += fabs(imp[i]); }
    snprintf(parity_buf, buf_sz,
        "{\"outlier_count\":%d,\"z_head\":[%.16g,%.16g,%.16g,%.16g,%.16g],\"z_sum_abs\":%.16g}",
        out_cnt, imp[0], imp[1], imp[2], imp[3], imp[4], sum_abs);
    free(imp); free(sorted); free(c[0]); free(c[1]);
    return 1;
}

int run_descriptive_stats_cor(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *c[6];
    size_t n = query_doubles(db, "SELECT y, x1, x2, x3, x4, x5 FROM panel_data ORDER BY idx", 6, c);
    double m = vec_mean(c[0], n), s = vec_sd(c[0], n, 1.0);
    double *sorted = (double *)malloc(n * sizeof(double));
    memcpy(sorted, c[0], n * sizeof(double));
    qsort(sorted, n, sizeof(double), cmp_double);
    double q75 = quantile7_sorted(sorted, n, 0.75);
    double means[6], sds[6], cor_row0[6];
    for (int j = 0; j < 6; j++) { means[j] = vec_mean(c[j], n); sds[j] = vec_sd(c[j], n, 1.0); }
    for (int j = 0; j < 6; j++) {
        double acc = 0.0;
        for (size_t i = 0; i < n; i++) acc += (c[0][i] - means[0]) * (c[j][i] - means[j]);
        cor_row0[j] = acc / ((double)(n - 1) * sds[0] * sds[j]);
    }
    snprintf(parity_buf, buf_sz,
        "{\"mean\":%.16g,\"sd\":%.16g,\"q75\":%.16g,\"cor_row0\":[%.16g,%.16g,%.16g,%.16g,%.16g,%.16g]}",
        m, s, q75, cor_row0[0], cor_row0[1], cor_row0[2], cor_row0[3], cor_row0[4], cor_row0[5]);
    free(sorted);
    for (int j = 0; j < 6; j++) free(c[j]);
    return 1;
}

int run_dist_normal_batch(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *c[2];
    size_t n = query_doubles(db, "SELECT x, p FROM dist_inputs ORDER BY idx", 2, c);
    double ds = 0.0, ps = 0.0, qs = 0.0;
    for (size_t i = 0; i < n; i++) {
        ds += dnorm_val(c[0][i], 2.0, 1.5);
        ps += pnorm_val(c[0][i], 2.0, 1.5);
        qs += 2.0 + 1.5 * qnorm_std(c[1][i]);
    }
    snprintf(parity_buf, buf_sz, "{\"d_sum\":%.16g,\"p_sum\":%.16g,\"q_sum\":%.16g}", ds, ps, qs);
    free(c[0]); free(c[1]);
    return 1;
}

int run_metrics_eval_batch(sqlite3 *db, char *parity_buf, size_t buf_sz) {
    double *c[2];
    size_t n = query_doubles(db, "SELECT y, y_pred FROM panel_data ORDER BY idx", 2, c);
    double rss = 0.0, mae_s = 0.0, smape_s = 0.0;
    for (size_t i = 0; i < n; i++) {
        double e = c[0][i] - c[1][i];
        rss += e * e; mae_s += fabs(e);
        double den = fabs(c[0][i]) + fabs(c[1][i]);
        if (den > 0.0) smape_s += (2.0 * fabs(e)) / den;
    }
    double rmse = sqrt(rss / (double)n), mae = mae_s / (double)n, smape = 100.0 * smape_s / (double)n;
    double ll = -0.5 * (double)n * (log(2.0 * M_PI) + log(rss / (double)n) + 1.0);
    double aic = -2.0 * ll + 12.0, bic = -2.0 * ll + 6.0 * log((double)n);
    snprintf(parity_buf, buf_sz, "{\"rmse\":%.16g,\"mae\":%.16g,\"smape\":%.16g,\"aic\":%.16g,\"bic\":%.16g}", rmse, mae, smape, aic, bic);
    free(c[0]); free(c[1]);
    return 1;
}
