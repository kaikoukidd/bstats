"""Hypothesis tests, regression, and multivariate/resampling workloads."""

from __future__ import annotations

import math
import sqlite3
from typing import Any

import numpy as np
from scipy import linalg as la, stats


def dw_pvalue_normal(X: np.ndarray, dw: float) -> float:
    n, k = X.shape
    q1 = np.linalg.inv(X.T @ X)
    ax = np.empty_like(X)
    ax[0, :] = X[0, :] - X[1, :]
    ax[-1, :] = X[-1, :] - X[-2, :]
    ax[1:-1, :] = -X[:-2, :] + 2.0 * X[1:-1, :] - X[2:, :]
    xaxq = (X.T @ ax) @ q1
    ax_t_ax_q1 = (ax.T @ ax) @ q1
    xaxq2 = xaxq @ xaxq
    df_resid = float(n - k)
    p_term = 2.0 * (n - 1.0) - float(np.trace(xaxq))
    q_term = 2.0 * (3.0 * n - 4.0) - 2.0 * float(np.trace(ax_t_ax_q1)) + float(np.trace(xaxq2))
    dmean = p_term / df_resid
    dvar = (2.0 / (df_resid * (df_resid + 2.0))) * (q_term - p_term * dmean)
    dsd = math.sqrt(dvar) if dvar > 0.0 else 1e-12
    return float(2.0 * stats.norm.sf(abs(dw - dmean) / dsd))


def run_tests_suite(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    cur = conn.cursor()
    rows_ts = cur.execute("SELECT grp, val FROM twosample_data ORDER BY grp, idx").fetchall()
    rows_pan = cur.execute("SELECT y, x1, x2, x3, x4, x5 FROM panel_data WHERE idx < 200 ORDER BY idx").fetchall()
    g1 = np.array([r[1] for r in rows_ts if r[0] == 0], dtype=float)
    g2 = np.array([r[1] for r in rows_ts if r[0] == 1], dtype=float)
    pan = np.array(rows_pan, dtype=float)
    y = pan[:, 0]
    X = np.column_stack([np.ones(len(y)), pan[:, 1:]])
    beta, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta

    sw_stat, sw_p = stats.shapiro(g1)
    t_stat, t_p = stats.ttest_ind(g1, g2, equal_var=False)
    dw_stat = float(np.sum(np.diff(resid) ** 2) / np.dot(resid, resid))
    dw_p = dw_pvalue_normal(X, dw_stat)
    return 2, {
        "sw_stat": float(sw_stat),
        "sw_p": float(sw_p),
        "t_stat": float(t_stat),
        "t_p": float(t_p),
        "dw_stat": dw_stat,
        "dw_p": dw_p,
    }


def run_reg_ols_ridge(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    rows = conn.cursor().execute("SELECT y, x1, x2, x3, x4, x5 FROM panel_data ORDER BY idx").fetchall()
    arr = np.array(rows, dtype=float)
    y = arr[:, 0]
    X = arr[:, 1:]
    n = len(y)
    Xd = np.column_stack([np.ones(n), X])
    beta_ols, _, _, _ = np.linalg.lstsq(Xd, y, rcond=None)
    resid = y - Xd @ beta_ols
    tss = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - float(np.dot(resid, resid)) / tss

    xm = X.mean(axis=0)
    ym = float(y.mean())
    Xc = X - xm
    yc = y - ym
    xs = Xc.std(axis=0, ddof=0)
    Xs = Xc / xs
    lam = 0.5
    b_ridge = np.linalg.solve(Xs.T @ Xs + n * lam * np.eye(X.shape[1]), Xs.T @ yc) / xs
    b0_ridge = float(ym - np.dot(xm, b_ridge))
    return 1, {
        "ols_coef": beta_ols.tolist(),
        "ols_r2": r2,
        "ridge_intercept": b0_ridge,
        "ridge_coef": b_ridge.tolist(),
    }


def run_multi_pca_kmeans_boot(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    rows = conn.cursor().execute("SELECT y, x1, x2, x3, x4, x5 FROM panel_data ORDER BY idx").fetchall()
    M = np.array(rows, dtype=float)
    n = M.shape[0]
    Z = (M - M.mean(axis=0)) / M.std(axis=0, ddof=1)
    U, s, _ = la.svd(Z, full_matrices=False)
    sdev = s[:3] / math.sqrt(n - 1)
    scores = U[:, :3] * s[:3]

    # Deterministic K-Means (3 restarts, k-means++) matching Blood
    rng = np.random.default_rng(42)
    best_inertia = float("inf")
    for _ in range(3):
        c_idx = [int(rng.integers(0, n))]
        d2 = np.sum((scores - scores[c_idx[0]]) ** 2, axis=1)
        for _ in range(2):
            probs = d2 / d2.sum()
            nxt = int(rng.choice(n, p=probs))
            c_idx.append(nxt)
            d2 = np.minimum(d2, np.sum((scores - scores[nxt]) ** 2, axis=1))
        cents = scores[c_idx].copy()
        for _ in range(50):
            dists = np.sum((scores[:, None, :] - cents[None, :, :]) ** 2, axis=2)
            labels = np.argmin(dists, axis=1)
            new_cents = np.array([scores[labels == c].mean(axis=0) for c in range(3)])
            if np.linalg.norm(new_cents - cents) <= 1e-6:
                cents = new_cents
                break
            cents = new_cents
        inertia = float(np.sum(np.min(np.sum((scores[:, None, :] - cents[None, :, :]) ** 2, axis=2), axis=1)))
        if inertia < best_inertia:
            best_inertia = inertia

    col0 = M[:, 0]
    boot_est = float(np.mean(col0))
    idx_b = rng.integers(0, n, size=(200, n))
    boot_means = col0[idx_b].mean(axis=1)
    boot_se = float(np.std(boot_means, ddof=1))
    return 1, {"sdev": sdev.tolist(), "inertia": best_inertia, "boot_est": boot_est, "boot_se": boot_se}
