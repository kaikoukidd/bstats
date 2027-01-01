#define _CRT_SECURE_NO_WARNINGS
#include "common.h"
#include "workloads.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef int (*WorkloadFn)(sqlite3 *db, char *parity_buf, size_t buf_sz);

typedef struct {
    const char *name;
    WorkloadFn fn;
} WorkloadEntry;

static const WorkloadEntry WORKLOADS[] = {
    {"linalg_chol_solve", run_linalg_chol_solve},
    {"optim_bfgs_rosen", run_optim_bfgs_rosen},
    {"preprocess_pipeline", run_preprocess_pipeline},
    {"descriptive_stats_cor", run_descriptive_stats_cor},
    {"dist_normal_batch", run_dist_normal_batch},
    {"metrics_eval_batch", run_metrics_eval_batch},
    {"tests_suite", run_tests_suite},
    {"reg_ols_ridge", run_reg_ols_ridge},
    {"ts_stl_arima", run_ts_stl_arima},
    {"ts_garch_11", run_ts_garch_11},
    {"multi_pca_kmeans_boot", run_multi_pca_kmeans_boot},
    {"viz_report_e2e", run_viz_report_e2e},
};

static int run_workload(sqlite3 *db, const char *w, char *parity_buf, size_t buf_sz) {
    size_t count = sizeof(WORKLOADS) / sizeof(WORKLOADS[0]);
    for (size_t i = 0; i < count; i++) {
        if (strcmp(w, WORKLOADS[i].name) == 0) {
            return WORKLOADS[i].fn(db, parity_buf, buf_sz);
        }
    }
    fprintf(stderr, "Unknown workload: %s\n", w);
    exit(2);
}

int main(int argc, char **argv) {
    if (argc != 6) {
        fprintf(stderr, "Usage: c_bench <db_path> <workload> <warmup> <batches> <repeats>\n");
        return 2;
    }
    const char *db_path = argv[1];
    const char *workload = argv[2];
    int warmup = atoi(argv[3]);
    int batches = atoi(argv[4]);
    int repeats = atoi(argv[5]);

    sqlite3 *db = NULL;
    if (sqlite3_open_v2(db_path, &db, SQLITE_OPEN_READONLY, NULL) != SQLITE_OK) {
        fprintf(stderr, "SQLite open failed: %s\n", db ? sqlite3_errmsg(db) : "unknown");
        return 1;
    }

    char parity[4096];
    int db_q = 0;
    for (int i = 0; i < warmup; i++) db_q = run_workload(db, workload, parity, sizeof(parity));

    double sum_ms = 0.0, max_ms = 0.0;
    for (int b = 0; b < batches; b++) {
        double t0 = now_ns();
        for (int r = 0; r < repeats; r++) {
            db_q = run_workload(db, workload, parity, sizeof(parity));
        }
        double t1 = now_ns();
        double ms = ((t1 - t0) / 1e6) / (double)repeats;
        sum_ms += ms;
        if (ms > max_ms) max_ms = ms;
    }
    sqlite3_close(db);

    double avg_ms = sum_ms / (double)batches;
    double ops = (avg_ms > 0.0) ? (1000.0 / avg_ms) : 0.0;
    printf("{\"language\":\"C\",\"workload\":\"%s\",\"warmup\":%d,\"batches\":%d,\"repeats\":%d,\"avg_ms\":%.16g,\"max_ms\":%.16g,\"ops_per_sec\":%.16g,\"db_queries\":%d,\"parity\":%s}\n",
           workload, warmup, batches, repeats, avg_ms, max_ms, ops, db_q, parity);
    return 0;
}
