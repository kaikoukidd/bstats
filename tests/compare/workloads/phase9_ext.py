"""Phase 9 extended comparative checks vs live R 4.4.1."""

from __future__ import annotations

from typing import Any

import numpy as np

from compare_common import call_blood, check_scalar, check_vec, to_np


def run_phase9_ext(bundle: dict[str, Any], r_ref: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    p9_in = bundle["phase9"]

    tk_b = call_blood("dist_tukey", p9_in["tukey"])
    check_vec("ptukey", tk_b["p"], r_ref["tukey"]["p"], 1e-4, 1e-4, errs, merr)
    check_vec("qtukey", tk_b["q"], r_ref["tukey"]["q"], 1e-3, 1e-3, errs, merr)

    rp9_b = call_blood("reg_phase9_ext", p9_in["reg"])
    rp9_r = r_ref["reg_p9"]
    for k in ["wls_coef", "wls_se", "gls_coef", "gls_se", "hatvalues", "rstandard", "rstudent", "cooks_d", "dffits", "ci_fit", "ci_lo", "ci_hi", "pi_lo", "pi_hi", "iv_coef", "iv_se", "pois_coef", "pois_se", "rlm_coef", "rlm_se"]:
        tol = 1e-5 if k.startswith("rlm_") else (1e-6 if k.startswith("pois_") else 1e-7)
        check_vec(f"reg_{k}", rp9_b[k], rp9_r[k], tol, tol, errs, merr)
    for k in ["wls_r2", "wls_sigma", "gls_sigma", "kappa", "lh_f", "lh_p", "anova_f", "anova_p", "iv_sargan", "pois_dev", "pois_aic", "rlm_scale"]:
        tol = 1e-5 if k.startswith("rlm_") else (1e-6 if k.startswith("pois_") else 1e-7)
        check_scalar(f"reg_{k}", rp9_b[k], rp9_r[k], tol, tol, errs, merr)

    tp9_payload = dict(p9_in["tests"])
    X_tp = np.column_stack([np.ones(12), to_np(p9_in["reg"]["x"])])
    y_tp = np.array(p9_in["reg"]["y"])
    tp9_payload.update({
        "x": p9_in["reg"]["x"],
        "y": p9_in["reg"]["y"],
        "residuals": (y_tp - X_tp @ np.linalg.lstsq(X_tp, y_tp, rcond=None)[0]).tolist(),
    })
    tp9_b = call_blood("test_phase9_ext", tp9_payload)
    tp9_r = r_ref["test_p9"]
    for k in ["bg_stat", "bg_p", "reset_stat", "reset_p", "arch_stat", "arch_p", "gq_stat", "gq_p", "chow_stat", "chow_p", "cor_p_stat", "cor_p_p", "cor_s_stat", "cor_s_p", "cor_k_stat", "cor_k_p", "var_stat", "var_p", "prop1_stat", "prop1_p", "prop2_stat", "prop2_p", "binom_p", "mcnemar_stat", "mcnemar_p"]:
        tol = 1e-5 if k.endswith("_p") else 1e-7
        check_scalar(f"test_{k}", tp9_b[k], tp9_r[k], tol, 1e-5, errs, merr)
    for k in ["pa_bonf", "pa_holm", "pa_bh", "pa_by", "tukey_diff", "tukey_p"]:
        tol = 1e-3 if k == "tukey_p" else 1e-7
        check_vec(f"test_{k}", tp9_b[k], tp9_r[k], tol, tol, errs, merr)

    tsp9_b = call_blood("ts_phase9_ext", p9_in["ts"])
    tsp9_r = r_ref["ts_p9"]
    check_vec("ts_ccf", tsp9_b["ccf"], tsp9_r["ccf"], 1e-8, 1e-8, errs, merr)
    for k in ["pp_za", "pp_za_p", "pp_zt", "pp_zt_p", "granger_f", "granger_p", "po_stat", "po_p"]:
        tol = 1e-3 if k.endswith("_p") else 1e-6
        check_scalar(f"ts_{k}", tsp9_b[k], tsp9_r[k], tol, 1e-2, errs, merr)
    check_scalar("arimax_ar", tsp9_b["arimax_ar"][0], tsp9_r["arimax_ar"], 5e-3, 1e-2, errs, merr)
    check_scalar("arimax_intercept", tsp9_b["arimax_intercept"], tsp9_r["arimax_intercept"], 5e-3, 1e-2, errs, merr)
    check_vec("arimax_xreg", tsp9_b["arimax_xreg"], [tsp9_r["arimax_xreg"]] if isinstance(tsp9_r["arimax_xreg"], (int, float)) else tsp9_r["arimax_xreg"], 5e-3, 1e-2, errs, merr)
    check_vec("arimax_fc", tsp9_b["arimax_fc"], tsp9_r["arimax_fc"], 5e-3, 1e-2, errs, merr)
    for k in ["var_a1", "var_intercept", "var_fc", "irf_0", "irf_1", "fevd_1"]:
        check_vec(f"ts_{k}", tsp9_b[k], tsp9_r[k], 1e-7, 1e-7, errs, merr)
    check_vec("jo_eig", tsp9_b["jo_eig"], tsp9_r["jo_eig"], 1e-6, 1e-6, errs, merr)
    check_vec("jo_trace", tsp9_b["jo_trace"], tsp9_r["jo_trace"], 1e-5, 1e-5, errs, merr)
    check_vec("jo_max", tsp9_b["jo_max"], tsp9_r["jo_max"], 1e-5, 1e-5, errs, merr)
    return 88, errs, merr[0]
