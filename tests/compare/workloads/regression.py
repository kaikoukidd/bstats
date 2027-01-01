"""Regression and econometrics comparison workload."""

from __future__ import annotations

from typing import Any

import numpy as np

from compare_common import call_blood, check_scalar, check_vec, to_np


def run_regression(bundle: dict[str, Any], r_ref: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    rg_in = bundle["regression"]
    rg_r = r_ref["regression"]

    ols_b = call_blood("reg_ols", {"x": rg_in["ols_x"], "y": rg_in["ols_y"], "add_intercept": True, "x_new": rg_in["ols_x_new"]})
    for k in ["coefficients", "se", "t_stats", "p_values", "pred"]:
        check_vec(f"ols_{k}", ols_b[k], rg_r["ols"][k], 1e-8, 1e-8, errs, merr)
    for k in ["r_squared", "adj_r_squared", "f_stat", "sigma", "aic", "bic"]:
        check_scalar(f"ols_{k}", ols_b[k], rg_r["ols"][k], 1e-8, 1e-8, errs, merr)

    poly_b = call_blood("reg_poly", {"x": rg_in["poly_x"], "y": rg_in["poly_y"], "degree": 2})
    check_vec("poly_coef", poly_b["coefficients"], rg_r["poly"]["coefficients"], 1e-8, 1e-8, errs, merr)
    check_scalar("poly_r2", poly_b["r_squared"], rg_r["poly"]["r_squared"], 1e-8, 1e-8, errs, merr)

    log_b = call_blood("reg_logistic", {"x": rg_in["log_x"], "y": rg_in["log_y"], "add_intercept": True, "max_iter": 100, "tol": 1e-10, "x_new": rg_in["log_x_new"]})
    for k in ["coefficients", "se", "z_stats", "p_values", "pred_prob"]:
        check_vec(f"log_{k}", log_b[k], rg_r["logistic"][k], 1e-6, 1e-6, errs, merr)
    for k in ["deviance", "null_deviance", "aic"]:
        check_scalar(f"log_{k}", log_b[k], rg_r["logistic"][k], 1e-6, 1e-6, errs, merr)

    Xr_np = to_np(rg_in["reg_x"])
    yr_np = np.array(rg_in["reg_y"])
    n_rg = Xr_np.shape[0]
    xm, ym = Xr_np.mean(axis=0), yr_np.mean()
    Xc, yc = Xr_np - xm, yr_np - ym
    xs = Xc.std(axis=0, ddof=0)
    Xs = Xc / xs
    lam = 0.5
    b_ridge = np.linalg.solve(Xs.T @ Xs + n_rg * lam * np.eye(3), Xs.T @ yc) / xs
    b0_ridge = float(ym - xm @ b_ridge)
    ridge_b = call_blood("reg_regularized", {"method": "ridge", "x": rg_in["reg_x"], "y": rg_in["reg_y"], "lambda": lam, "standardize": True, "add_intercept": True})
    check_scalar("ridge_b0", ridge_b["intercept"], b0_ridge, 1e-7, 1e-7, errs, merr)
    check_vec("ridge_b", ridge_b["coefficients"], b_ridge.tolist(), 1e-7, 1e-7, errs, merr)

    lam_l = 0.8
    lasso_b = call_blood("reg_regularized", {"method": "lasso", "x": rg_in["reg_x"], "y": rg_in["reg_y"], "lambda": lam_l, "standardize": False, "add_intercept": True})
    resid_l = yr_np - (lasso_b["intercept"] + Xr_np @ np.array(lasso_b["coefficients"]))
    grad_l = (Xc.T @ resid_l) / n_rg
    for j, (bj, gj) in enumerate(zip(lasso_b["coefficients"], grad_l)):
        if abs(bj) > 1e-10:
            check_scalar(f"lasso_kkt_{j}", gj, lam_l * (1.0 if bj > 0 else -1.0), 1e-6, 1e-6, errs, merr)
        elif abs(gj) > lam_l + 1e-6:
            errs.append(f"lasso_kkt_zero_{j}: |grad|={abs(gj)} > lambda={lam_l}")

    eco_b = call_blood("reg_econometrics", {"x": rg_in["eco_x"], "y": rg_in["eco_y"], "level": 0.95, "nw_lag": 2})
    for k in ["vif", "ci_lower", "ci_upper", "hc0_diag", "hc1_diag", "hc2_diag", "hc3_diag", "nw0_diag", "nw1_diag", "ct_se", "ct_t", "ct_p"]:
        check_vec(f"eco_{k}", eco_b[k], rg_r["econometrics"][k], 1e-7, 1e-7, errs, merr)
    return 32, errs, merr[0]
