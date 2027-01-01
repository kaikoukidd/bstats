#!/usr/bin/env python3
"""
Comparative validation suite for Blood_Stats vs R 4.4.1 and Python (NumPy/SciPy).
Runs blood_stats_compare.exe side-by-side against live Rscript.exe and numpy/scipy
within the documented abs_tol / rel_tol thresholds in SPEC.md §6.2.
"""

from __future__ import annotations

import sys
from pathlib import Path

COMPARE_DIR = Path(__file__).resolve().parent
if str(COMPARE_DIR) not in sys.path:
    sys.path.insert(0, str(COMPARE_DIR))

from compare_common import call_r_bundle, ensure_runner_built
from workloads.bundle import build_bundle
from workloads.descriptive_dist import run_descriptive, run_distributions, run_metrics
from workloads.hypothesis import run_tests
from workloads.linalg_optim import run_linalg, run_optim, run_preprocess
from workloads.multivariate_resamp import run_multivariate, run_resampling, run_viz
from workloads.phase9_ext import run_phase9_ext
from workloads.regression import run_regression
from workloads.timeseries import run_timeseries


def run_suite() -> int:
    ensure_runner_built()
    bundle = build_bundle()
    r_ref = call_r_bundle(bundle)

    summary_rows: list[tuple[str, int, int, float, str]] = []
    all_errors: list[str] = []

    def record(module: str, result: tuple[int, list[str], float]) -> None:
        checks, errs, max_err = result
        status = "PASS" if not errs else "FAIL"
        summary_rows.append((module, checks, len(errs), max_err, status))
        all_errors.extend([f"[{module}] {e}" for e in errs])

    record("linalg", run_linalg(bundle))
    record("optim", run_optim(bundle, r_ref))
    record("preprocess", run_preprocess(bundle, r_ref))
    record("descriptive", run_descriptive(bundle, r_ref))
    record("distributions", run_distributions(bundle, r_ref))
    record("metrics", run_metrics(bundle, r_ref))
    record("tests", run_tests(bundle, r_ref))
    record("timeseries", run_timeseries(bundle, r_ref))
    record("regression", run_regression(bundle, r_ref))
    record("multivariate", run_multivariate(bundle, r_ref))
    record("resampling", run_resampling())
    record("viz", run_viz())
    record("phase9_ext", run_phase9_ext(bundle, r_ref))

    print(f"{'Module':<15} {'Checks':>6} {'Fails':>6} {'MaxAbsDiff':>12} {'Status':>8}")
    print("-" * 53)
    total_checks = 0
    total_fails = 0
    for mod, chk, fl, md, st in summary_rows:
        total_checks += chk
        total_fails += fl
        print(f"{mod:<15} {chk:>6} {fl:>6} {md:>12.3e} {st:>8}")
    print("-" * 53)
    print(f"{'TOTAL':<15} {total_checks:>6} {total_fails:>6}")

    if all_errors:
        print("\nFAILURES:")
        for e in all_errors:
            print("  -", e)
        return 1
    print("\nALL COMPARATIVE CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(run_suite())
