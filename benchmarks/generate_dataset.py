#!/usr/bin/env python3
"""
Deterministic synthetic SQLite dataset generator for Blood_Stats multi-language benchmarks.
Uses fixed seed np.random.default_rng(20260101) and populates benchmarks/data/bench_dataset.db
with all 8 table groups (9 tables) used by the benchmark suite.
"""

from __future__ import annotations

import math
import sqlite3
from pathlib import Path

import numpy as np

DB_PATH = Path(__file__).resolve().parent / "data" / "bench_dataset.db"


def generate_dataset(db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    rng = np.random.default_rng(20260101)

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA journal_mode=DELETE;
        PRAGMA synchronous=NORMAL;

        CREATE TABLE spd_matrix (
            row_idx INTEGER NOT NULL,
            col_idx INTEGER NOT NULL,
            val REAL NOT NULL,
            PRIMARY KEY (row_idx, col_idx)
        );

        CREATE TABLE spd_rhs (
            idx INTEGER PRIMARY KEY,
            b REAL NOT NULL
        );

        CREATE TABLE rect_matrix (
            row_idx INTEGER NOT NULL,
            col_idx INTEGER NOT NULL,
            val REAL NOT NULL,
            PRIMARY KEY (row_idx, col_idx)
        );

        CREATE TABLE preprocess_series (
            idx INTEGER PRIMARY KEY,
            val REAL
        );

        CREATE TABLE panel_data (
            idx INTEGER PRIMARY KEY,
            y REAL NOT NULL,
            x1 REAL NOT NULL,
            x2 REAL NOT NULL,
            x3 REAL NOT NULL,
            x4 REAL NOT NULL,
            x5 REAL NOT NULL,
            group_id INTEGER NOT NULL,
            y_pred REAL NOT NULL
        );

        CREATE TABLE dist_inputs (
            idx INTEGER PRIMARY KEY,
            x REAL NOT NULL,
            p REAL NOT NULL
        );

        CREATE TABLE timeseries_monthly (
            t INTEGER PRIMARY KEY,
            y REAL NOT NULL,
            x_cov REAL NOT NULL
        );

        CREATE TABLE garch_returns (
            t INTEGER PRIMARY KEY,
            ret REAL NOT NULL
        );

        CREATE TABLE twosample_data (
            idx INTEGER PRIMARY KEY,
            grp INTEGER NOT NULL,
            val REAL NOT NULL
        );
        """
    )

    # 1. spd_matrix (64x64) & spd_rhs (64): A = M^T M / 64 + 2 I_64
    M = rng.standard_normal((64, 64))
    A = (M.T @ M) / 64.0 + 2.0 * np.eye(64)
    b = rng.standard_normal(64) * 2.5 + 1.0
    cur.executemany(
        "INSERT INTO spd_matrix (row_idx, col_idx, val) VALUES (?, ?, ?)",
        [(i, j, float(A[i, j])) for i in range(64) for j in range(64)],
    )
    cur.executemany(
        "INSERT INTO spd_rhs (idx, b) VALUES (?, ?)",
        [(i, float(b[i])) for i in range(64)],
    )

    # 2. rect_matrix (200x12): dense full-rank matrix for SVD
    R_mat = rng.standard_normal((200, 12))
    for j in range(12):
        R_mat[:, j] += 0.3 * (j + 1) * np.sin(np.linspace(0.0, 4.0 * math.pi, 200) + j * 0.2)
    cur.executemany(
        "INSERT INTO rect_matrix (row_idx, col_idx, val) VALUES (?, ?, ?)",
        [(i, j, float(R_mat[i, j])) for i in range(200) for j in range(12)],
    )

    # 3. preprocess_series (1000 rows): sinusoidal + noise with 25 NULLs and 15 outliers (+/-80.0)
    t_prep = np.arange(1000, dtype=float)
    prep_vals = 20.0 + 0.015 * t_prep + 4.0 * np.sin(2.0 * math.pi * t_prep / 50.0) + rng.normal(0.0, 0.8, 1000)
    null_indices = set(rng.choice(np.arange(10, 990), size=25, replace=False).tolist())
    avail_for_outliers = np.array([i for i in range(1000) if i not in null_indices])
    outlier_indices = rng.choice(avail_for_outliers, size=15, replace=False)
    for k, idx_o in enumerate(outlier_indices):
        sign = 1.0 if (k % 2 == 0) else -1.0
        prep_vals[idx_o] += sign * 80.0
    cur.executemany(
        "INSERT INTO preprocess_series (idx, val) VALUES (?, ?)",
        [(i, None if i in null_indices else float(prep_vals[i])) for i in range(1000)],
    )

    # 4. panel_data (1000 rows): 3-cluster structure + linear DGP for OLS/Ridge/PCA/K-Means/Metrics
    n_panel = 1000
    group_ids = np.array([i % 3 for i in range(n_panel)], dtype=int)
    centers_x1 = np.array([-3.0, 0.0, 3.0])
    centers_x2 = np.array([2.5, -2.5, 2.0])
    x1 = centers_x1[group_ids] + rng.normal(0.0, 0.9, n_panel)
    x2 = centers_x2[group_ids] + rng.normal(0.0, 0.9, n_panel)
    x3 = 0.4 * x1 - 0.3 * x2 + rng.normal(0.0, 0.8, n_panel)
    x4 = rng.normal(1.0, 1.2, n_panel)
    x5 = rng.normal(-0.5, 1.1, n_panel)
    eps_panel = rng.normal(0.0, 0.75, n_panel)
    y_panel = 3.0 + 1.5 * x1 - 0.8 * x2 + 0.4 * x3 + 0.2 * x4 - 0.1 * x5 + eps_panel
    y_pred = y_panel - eps_panel + rng.normal(0.0, 0.35, n_panel)
    cur.executemany(
        "INSERT INTO panel_data (idx, y, x1, x2, x3, x4, x5, group_id, y_pred) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                i,
                float(y_panel[i]),
                float(x1[i]),
                float(x2[i]),
                float(x3[i]),
                float(x4[i]),
                float(x5[i]),
                int(group_ids[i]),
                float(y_pred[i]),
            )
            for i in range(n_panel)
        ],
    )

    # 5. dist_inputs (1000 rows): x ~ linspace(-2, 6, 1000), p ~ linspace(0.001, 0.999, 1000)
    xs_dist = np.linspace(-2.0, 6.0, 1000)
    ps_dist = np.linspace(0.001, 0.999, 1000)
    cur.executemany(
        "INSERT INTO dist_inputs (idx, x, p) VALUES (?, ?, ?)",
        [(i, float(xs_dist[i]), float(ps_dist[i])) for i in range(1000)],
    )

    # 6. timeseries_monthly (240 rows): y_t = 100 + 0.35*t + 12*sin(2pi t/12) + 4*cos(4pi t/12) + eps_t
    t_ts = np.arange(240, dtype=float)
    eps_ts = rng.normal(0.0, 1.5, 240)
    y_ts = (
        100.0
        + 0.35 * t_ts
        + 12.0 * np.sin(2.0 * math.pi * t_ts / 12.0)
        + 4.0 * np.cos(4.0 * math.pi * t_ts / 12.0)
        + eps_ts
    )
    x_cov = 0.5 * y_ts + 10.0 + rng.normal(0.0, 0.8, 240)
    cur.executemany(
        "INSERT INTO timeseries_monthly (t, y, x_cov) VALUES (?, ?, ?)",
        [(i, float(y_ts[i]), float(x_cov[i])) for i in range(240)],
    )

    # 7. garch_returns (500 rows): GARCH(1,1) with omega=0.15, alpha=0.14, beta=0.74
    omega_g = 0.15
    alpha_g = 0.14
    beta_g = 0.74
    z_g = rng.standard_normal(500)
    rets = np.zeros(500)
    s2 = omega_g / (1.0 - alpha_g - beta_g)
    for t_idx in range(500):
        rets[t_idx] = math.sqrt(s2) * z_g[t_idx]
        s2 = omega_g + alpha_g * (rets[t_idx] ** 2) + beta_g * s2
    cur.executemany(
        "INSERT INTO garch_returns (t, ret) VALUES (?, ?)",
        [(i, float(rets[i])) for i in range(500)],
    )

    # 8. twosample_data (400 rows: 200 grp=0, 200 grp=1)
    g0 = rng.normal(10.0, 1.8, 200)
    g1 = rng.normal(10.9, 2.1, 200)
    rows_ts = [(i, 0, float(g0[i])) for i in range(200)] + [(200 + i, 1, float(g1[i])) for i in range(200)]
    cur.executemany("INSERT INTO twosample_data (idx, grp, val) VALUES (?, ?, ?)", rows_ts)

    conn.commit()
    conn.close()


def verify_dataset(db_path: Path = DB_PATH) -> dict[str, int]:
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    cur = conn.cursor()
    expected = {
        "spd_matrix": 4096,
        "spd_rhs": 64,
        "rect_matrix": 2400,
        "preprocess_series": 1000,
        "panel_data": 1000,
        "dist_inputs": 1000,
        "timeseries_monthly": 240,
        "garch_returns": 500,
        "twosample_data": 400,
    }
    counts: dict[str, int] = {}
    for tbl, exp_cnt in expected.items():
        cnt = cur.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        if cnt != exp_cnt:
            raise AssertionError(f"Table {tbl}: expected {exp_cnt} rows, got {cnt}")
        counts[tbl] = cnt
    null_cnt = cur.execute("SELECT COUNT(*) FROM preprocess_series WHERE val IS NULL").fetchone()[0]
    if null_cnt != 25:
        raise AssertionError(f"Expected 25 NULLs in preprocess_series, got {null_cnt}")
    conn.close()
    return counts


if __name__ == "__main__":
    generate_dataset()
    counts = verify_dataset()
    print(f"Generated {DB_PATH} successfully:")
    for k, v in counts.items():
        print(f"  {k}: {v} rows")
