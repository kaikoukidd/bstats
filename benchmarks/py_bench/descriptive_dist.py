"""Preprocessing, descriptive statistics, distribution, and metrics workloads."""

from __future__ import annotations

import math
import sqlite3
from typing import Any

import numpy as np
from scipy import stats


def run_preprocess_pipeline(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    rows = conn.cursor().execute("SELECT idx, val FROM preprocess_series ORDER BY idx").fetchall()
    raw = np.array([np.nan if r[1] is None else float(r[1]) for r in rows], dtype=float)
    valid_idx = np.flatnonzero(~np.isnan(raw))
    all_idx = np.arange(len(raw))
    imp = np.interp(all_idx, valid_idx, raw[valid_idx])
    q1, q3 = np.quantile(imp, [0.25, 0.75])
    iqr = q3 - q1
    mask = (imp < q1 - 1.5 * iqr) | (imp > q3 + 1.5 * iqr)
    z = (imp - np.mean(imp)) / np.std(imp, ddof=1)
    return 1, {
        "outlier_count": int(np.sum(mask)),
        "z_head": z[:5].tolist(),
        "z_sum_abs": float(np.sum(np.abs(z))),
    }


def run_descriptive_stats_cor(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    rows = conn.cursor().execute("SELECT y, x1, x2, x3, x4, x5 FROM panel_data ORDER BY idx").fetchall()
    M = np.array(rows, dtype=float)
    col0 = M[:, 0]
    m = float(np.mean(col0))
    s = float(np.std(col0, ddof=1))
    q75 = float(np.quantile(col0, 0.75))
    cmat = np.corrcoef(M, rowvar=False)
    return 1, {"mean": m, "sd": s, "q75": q75, "cor_row0": cmat[0].tolist()}


def run_dist_normal_batch(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    rows = conn.cursor().execute("SELECT x, p FROM dist_inputs ORDER BY idx").fetchall()
    arr = np.array(rows, dtype=float)
    xs = arr[:, 0]
    ps = arr[:, 1]
    d = stats.norm.pdf(xs, loc=2.0, scale=1.5)
    p = stats.norm.cdf(xs, loc=2.0, scale=1.5)
    q = stats.norm.ppf(ps, loc=2.0, scale=1.5)
    return 1, {"d_sum": float(np.sum(d)), "p_sum": float(np.sum(p)), "q_sum": float(np.sum(q))}


def run_metrics_eval_batch(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    rows = conn.cursor().execute("SELECT y, y_pred FROM panel_data ORDER BY idx").fetchall()
    arr = np.array(rows, dtype=float)
    act = arr[:, 0]
    prd = arr[:, 1]
    err = act - prd
    n = len(act)
    rss = float(np.dot(err, err))
    rmse = math.sqrt(rss / n)
    mae = float(np.mean(np.abs(err)))
    denom = np.abs(act) + np.abs(prd)
    smape = 100.0 * float(np.mean(np.where(denom > 0.0, 2.0 * np.abs(err) / denom, 0.0)))
    ll = -0.5 * n * (math.log(2.0 * math.pi) + math.log(rss / n) + 1.0)
    k = 6
    aic = -2.0 * ll + 2.0 * k
    bic = -2.0 * ll + k * math.log(n)
    return 1, {"rmse": rmse, "mae": mae, "smape": smape, "aic": aic, "bic": bic}
