"""Core linear algebra and optimization benchmark workloads."""

from __future__ import annotations

import sqlite3
from typing import Any

import numpy as np
from scipy import linalg as la, optimize


def rosenbrock(x: np.ndarray) -> float:
    return float((1.0 - x[0]) ** 2 + 100.0 * (x[1] - x[0] ** 2) ** 2)


def run_linalg_chol_solve(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    cur = conn.cursor()
    rows_a = cur.execute("SELECT row_idx, col_idx, val FROM spd_matrix ORDER BY row_idx, col_idx").fetchall()
    rows_b = cur.execute("SELECT idx, b FROM spd_rhs ORDER BY idx").fetchall()
    rows_r = cur.execute("SELECT row_idx, col_idx, val FROM rect_matrix ORDER BY row_idx, col_idx").fetchall()
    A = np.array([r[2] for r in rows_a], dtype=float).reshape((64, 64))
    b = np.array([r[1] for r in rows_b], dtype=float)
    R = np.array([r[2] for r in rows_r], dtype=float).reshape((200, 12))

    c_fac = la.cho_factor(A, lower=True)
    x = la.cho_solve(c_fac, b)
    _, s, _ = la.svd(R, full_matrices=False)
    return 3, {
        "x_head": x[:5].tolist(),
        "s_head": s[:5].tolist(),
        "x_norm": float(np.linalg.norm(x)),
        "s_sum": float(np.sum(s)),
    }


def run_optim_bfgs_rosen(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    del conn
    res = optimize.minimize(rosenbrock, np.array([-1.2, 1.0]), method="BFGS", options={"gtol": 1e-8, "maxiter": 1000})
    return 0, {"params": res.x.tolist(), "value": float(res.fun)}
