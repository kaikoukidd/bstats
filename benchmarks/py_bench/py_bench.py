#!/usr/bin/env python3
"""
Python 3.12 (sqlite3 + NumPy + SciPy) benchmark runner for Blood_Stats comparison.
Usage: python py_bench.py <db_path> <workload> <warmup> <batches> <repeats>
"""

from __future__ import annotations

import json
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any, Callable

try:
    from .core_linalg_optim import run_linalg_chol_solve, run_optim_bfgs_rosen
    from .descriptive_dist import (
        run_descriptive_stats_cor,
        run_dist_normal_batch,
        run_metrics_eval_batch,
        run_preprocess_pipeline,
    )
    from .tests_reg_multi import run_multi_pca_kmeans_boot, run_reg_ols_ridge, run_tests_suite
    from .timeseries import run_ts_garch_11, run_ts_stl_arima
    from .viz_e2e import run_viz_report_e2e
except ImportError:
    from core_linalg_optim import run_linalg_chol_solve, run_optim_bfgs_rosen
    from descriptive_dist import (
        run_descriptive_stats_cor,
        run_dist_normal_batch,
        run_metrics_eval_batch,
        run_preprocess_pipeline,
    )
    from tests_reg_multi import run_multi_pca_kmeans_boot, run_reg_ols_ridge, run_tests_suite
    from timeseries import run_ts_garch_11, run_ts_stl_arima
    from viz_e2e import run_viz_report_e2e

WorkloadFn = Callable[[sqlite3.Connection], tuple[int, dict[str, Any]]]

WORKLOADS: dict[str, WorkloadFn] = {
    "linalg_chol_solve": run_linalg_chol_solve,
    "optim_bfgs_rosen": run_optim_bfgs_rosen,
    "preprocess_pipeline": run_preprocess_pipeline,
    "descriptive_stats_cor": run_descriptive_stats_cor,
    "dist_normal_batch": run_dist_normal_batch,
    "metrics_eval_batch": run_metrics_eval_batch,
    "tests_suite": run_tests_suite,
    "reg_ols_ridge": run_reg_ols_ridge,
    "ts_stl_arima": run_ts_stl_arima,
    "ts_garch_11": run_ts_garch_11,
    "multi_pca_kmeans_boot": run_multi_pca_kmeans_boot,
    "viz_report_e2e": run_viz_report_e2e,
}


def run_workload(conn: sqlite3.Connection, workload: str) -> tuple[int, dict[str, Any]]:
    fn = WORKLOADS.get(workload)
    if fn is None:
        raise ValueError(f"Unknown workload: {workload}")
    return fn(conn)


def main() -> int:
    if len(sys.argv) != 6:
        print("Usage: py_bench.py <db_path> <workload> <warmup> <batches> <repeats>", file=sys.stderr)
        return 2
    db_path = Path(sys.argv[1]).resolve()
    workload = sys.argv[2]
    warmup = int(sys.argv[3])
    batches = int(sys.argv[4])
    repeats = int(sys.argv[5])

    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    try:
        for _ in range(warmup):
            db_q, payload = run_workload(conn, workload)

        batch_ms: list[float] = []
        last_q = 0
        last_payload: dict[str, Any] = {}
        for _ in range(batches):
            t0 = time.perf_counter_ns()
            for _ in range(repeats):
                last_q, last_payload = run_workload(conn, workload)
            t1 = time.perf_counter_ns()
            batch_ms.append(((t1 - t0) / 1e6) / repeats)

        avg_ms = sum(batch_ms) / len(batch_ms)
        max_ms = max(batch_ms)
        ops_per_sec = 1000.0 / avg_ms if avg_ms > 0.0 else 0.0
        out = {
            "language": "Python",
            "workload": workload,
            "warmup": warmup,
            "batches": batches,
            "repeats": repeats,
            "avg_ms": avg_ms,
            "max_ms": max_ms,
            "ops_per_sec": ops_per_sec,
            "db_queries": last_q,
            "parity": last_payload,
        }
        print(json.dumps(out))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
