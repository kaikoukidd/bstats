"""Shared runner, R invocation, and numerical tolerance helpers for the compare suite."""

from __future__ import annotations

import json
import math
import os
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
COMPARE_DIR = REPO_ROOT / "tests" / "compare"
RUNNER_EXE = COMPARE_DIR / "tmp" / "blood_stats_compare.exe"
REF_R = COMPARE_DIR / "ref_stats.R"
RSCRIPT_EXE = Path(r"C:\Program Files\R\R-4.4.1\bin\Rscript.exe")


def ensure_runner_built() -> None:
    src_mtimes = [p.stat().st_mtime for p in (REPO_ROOT / "src").rglob("*.blood")]
    runner_mtimes = [p.stat().st_mtime for p in (COMPARE_DIR / "runner").rglob("*.blood")]
    latest_src = max(src_mtimes + runner_mtimes, default=0.0)
    if RUNNER_EXE.exists() and RUNNER_EXE.stat().st_mtime >= latest_src:
        return
    RUNNER_EXE.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    local_app_data = env.get("LOCALAPPDATA", "")
    blood_bin = str(Path(local_app_data) / "Programs" / "Blood" / "bin") if local_app_data else ""
    extra_paths = [p for p in (blood_bin, r"C:\Program Files\LLVM\bin") if p]
    env["PATH"] = os.pathsep.join(extra_paths + [env.get("PATH", "")])
    cmd = ["blood", "build", "blood_stats_compare.main", "-o", str(RUNNER_EXE)]
    res = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Failed to build blood_stats_compare.exe:\n{res.stdout}\n{res.stderr}")


def call_blood(command: str, payload: dict[str, Any]) -> dict[str, Any]:
    res = subprocess.run(
        [str(RUNNER_EXE), command],
        input=json.dumps(payload),
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    if res.returncode != 0:
        raise RuntimeError(f"blood_stats_compare {command} failed (rc={res.returncode}): {res.stdout}\n{res.stderr}")
    out = json.loads(res.stdout)
    if isinstance(out, dict) and "error" in out:
        raise RuntimeError(f"blood_stats_compare {command} returned error: {out['error']}")
    return out


def call_r_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    if not RSCRIPT_EXE.exists():
        raise FileNotFoundError(f"Rscript not found at {RSCRIPT_EXE}")
    res = subprocess.run(
        [str(RSCRIPT_EXE), "--vanilla", str(REF_R)],
        input=json.dumps(bundle),
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Rscript failed (rc={res.returncode}):\n{res.stdout}\n{res.stderr}")
    return json.loads(res.stdout)


def approx_ok(a: float | None, b: float | None, abs_tol: float, rel_tol: float) -> tuple[bool, float]:
    if a is None and b is None:
        return True, 0.0
    if a is None or b is None:
        return False, float("inf")
    if math.isnan(a) and math.isnan(b):
        return True, 0.0
    if math.isnan(a) or math.isnan(b):
        return False, float("inf")
    diff = abs(a - b)
    scale = max(abs(a), abs(b))
    ok = (diff <= abs_tol) or (diff <= rel_tol * scale)
    return ok, diff


def check_vec(
    name: str,
    actual: list[Any],
    expected: list[Any],
    abs_tol: float,
    rel_tol: float,
    errors: list[str],
    max_err: list[float],
) -> None:
    if len(actual) != len(expected):
        errors.append(f"{name}: length mismatch {len(actual)} vs {len(expected)}")
        return
    for i, (a, b) in enumerate(zip(actual, expected)):
        ok, d = approx_ok(a, b, abs_tol, rel_tol)
        if math.isfinite(d):
            max_err[0] = max(max_err[0], d)
        if not ok:
            errors.append(f"{name}[{i}]: got {a}, expected {b} (diff={d:.3e}, abs_tol={abs_tol}, rel_tol={rel_tol})")


def check_scalar(
    name: str,
    actual: float | None,
    expected: float | None,
    abs_tol: float,
    rel_tol: float,
    errors: list[str],
    max_err: list[float],
) -> None:
    ok, d = approx_ok(actual, expected, abs_tol, rel_tol)
    if math.isfinite(d):
        max_err[0] = max(max_err[0], d)
    if not ok:
        errors.append(f"{name}: got {actual}, expected {expected} (diff={d:.3e}, abs_tol={abs_tol}, rel_tol={rel_tol})")


def mat_payload(arr: np.ndarray) -> dict[str, Any]:
    return {"rows": int(arr.shape[0]), "cols": int(arr.shape[1]), "data": arr.astype(float).ravel().tolist()}


def to_np(m: dict[str, Any]) -> np.ndarray:
    return np.array(m["data"], dtype=float).reshape((m["rows"], m["cols"]))
