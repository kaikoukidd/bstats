#include <R.h>
#include <Rinternals.h>
#include <sqlite3.h>
#include <stdlib.h>
#include <string.h>

static void db_finalizer(SEXP ptr) {
    sqlite3 *db = (sqlite3 *)R_ExternalPtrAddr(ptr);
    if (db != NULL) {
        sqlite3_close(db);
        R_ClearExternalPtr(ptr);
    }
}

SEXP r_sqlite_open(SEXP s_path) {
    const char *path = CHAR(STRING_ELT(s_path, 0));
    sqlite3 *db = NULL;
    int rc = sqlite3_open_v2(path, &db, SQLITE_OPEN_READONLY, NULL);
    if (rc != SQLITE_OK) {
        const char *msg = db ? sqlite3_errmsg(db) : "sqlite3_open_v2 failed";
        if (db) sqlite3_close(db);
        Rf_error("SQLite open error: %s", msg);
    }
    SEXP ptr = PROTECT(R_MakeExternalPtr(db, R_NilValue, R_NilValue));
    R_RegisterCFinalizerEx(ptr, db_finalizer, TRUE);
    UNPROTECT(1);
    return ptr;
}

SEXP r_sqlite_close(SEXP ptr) {
    db_finalizer(ptr);
    return R_NilValue;
}

SEXP r_sqlite_query(SEXP ptr, SEXP s_sql) {
    sqlite3 *db = (sqlite3 *)R_ExternalPtrAddr(ptr);
    if (db == NULL) Rf_error("SQLite database is closed");
    const char *sql = CHAR(STRING_ELT(s_sql, 0));

    sqlite3_stmt *stmt = NULL;
    int rc = sqlite3_prepare_v2(db, sql, -1, &stmt, NULL);
    if (rc != SQLITE_OK) {
        Rf_error("SQLite prepare error: %s", sqlite3_errmsg(db));
    }

    int ncols = sqlite3_column_count(stmt);
    size_t cap = 256;
    size_t nrows = 0;
    double **cols = (double **)calloc((size_t)ncols, sizeof(double *));
    if (!cols) {
        sqlite3_finalize(stmt);
        Rf_error("Out of memory");
    }
    for (int c = 0; c < ncols; c++) {
        cols[c] = (double *)malloc(cap * sizeof(double));
        if (!cols[c]) {
            for (int k = 0; k < c; k++) free(cols[k]);
            free(cols);
            sqlite3_finalize(stmt);
            Rf_error("Out of memory");
        }
    }

    while ((rc = sqlite3_step(stmt)) == SQLITE_ROW) {
        if (nrows == cap) {
            cap *= 2;
            for (int c = 0; c < ncols; c++) {
                double *nb = (double *)realloc(cols[c], cap * sizeof(double));
                if (!nb) {
                    for (int k = 0; k < ncols; k++) free(cols[k]);
                    free(cols);
                    sqlite3_finalize(stmt);
                    Rf_error("Out of memory");
                }
                cols[c] = nb;
            }
        }
        for (int c = 0; c < ncols; c++) {
            int t = sqlite3_column_type(stmt, c);
            if (t == SQLITE_NULL) {
                cols[c][nrows] = NA_REAL;
            } else {
                cols[c][nrows] = sqlite3_column_double(stmt, c);
            }
        }
        nrows++;
    }

    if (rc != SQLITE_DONE) {
        const char *msg = sqlite3_errmsg(db);
        for (int c = 0; c < ncols; c++) free(cols[c]);
        free(cols);
        sqlite3_finalize(stmt);
        Rf_error("SQLite step error: %s", msg);
    }

    SEXP res = PROTECT(Rf_allocVector(VECSXP, ncols));
    SEXP names = PROTECT(Rf_allocVector(STRSXP, ncols));
    for (int c = 0; c < ncols; c++) {
        SEXP vec = PROTECT(Rf_allocVector(REALSXP, (R_xlen_t)nrows));
        if (nrows > 0) {
            memcpy(REAL(vec), cols[c], nrows * sizeof(double));
        }
        SET_VECTOR_ELT(res, c, vec);
        const char *cname = sqlite3_column_name(stmt, c);
        SET_STRING_ELT(names, c, Rf_mkChar(cname ? cname : ""));
        UNPROTECT(1);
        free(cols[c]);
    }
    free(cols);
    sqlite3_finalize(stmt);

    Rf_setAttrib(res, R_NamesSymbol, names);
    UNPROTECT(2);
    return res;
}
