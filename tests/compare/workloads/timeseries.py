"""Time series comparison workload."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import optimize

from compare_common import call_blood, check_scalar, check_vec


def run_timeseries(bundle: dict[str, Any], r_ref: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    ts_in = bundle["timeseries"]
    ts_r = r_ref["timeseries"]

    ops_b = call_blood("ts_ops", {"x": ts_in["ops_x"], "lag": 1, "differences": 1, "max_lag": 5, "window": 3, "alpha": 0.5, "weights": [1.0, 2.0, 3.0]})
    check_vec("ts_diff", ops_b["diff"], ts_r["diff1"], 1e-10, 1e-10, errs, merr)
    check_vec("ts_acf", ops_b["acf"], ts_r["acf"], 1e-10, 1e-10, errs, merr)
    check_vec("ts_pacf", ops_b["pacf"], ts_r["pacf"], 1e-10, 1e-10, errs, merr)
    check_vec("ts_sma", ops_b["sma"], ts_r["sma"], 1e-10, 1e-10, errs, merr)

    dec_a = call_blood("ts_decompose_classical", {"x": ts_in["dec_x"], "period": 4, "kind": "additive"})
    check_vec("dec_add_seas", dec_a["seasonal"], ts_r["dec_add_seasonal"], 1e-8, 1e-8, errs, merr)
    check_vec("dec_add_trend", dec_a["trend"], ts_r["dec_add_trend"], 1e-8, 1e-8, errs, merr)
    dec_m = call_blood("ts_decompose_classical", {"x": ts_in["dec_x"], "period": 4, "kind": "multiplicative"})
    check_vec("dec_mul_seas", dec_m["seasonal"], ts_r["dec_mul_seasonal"], 1e-8, 1e-8, errs, merr)

    stl_nr = call_blood("ts_stl", {"x": ts_in["stl_x"], "period": 4, "s_window": 7, "robust": False})
    check_vec("stl_nr_seas", stl_nr["seasonal"], ts_r["stl_nr_seasonal"], 1e-6, 1e-6, errs, merr)
    check_vec("stl_nr_trend", stl_nr["trend"], ts_r["stl_nr_trend"], 1e-6, 1e-6, errs, merr)
    stl_rb = call_blood("ts_stl", {"x": ts_in["stl_x"], "period": 4, "s_window": 7, "robust": True})
    check_vec("stl_rb_seas", stl_rb["seasonal"], ts_r["stl_rb_seasonal"], 1e-6, 1e-6, errs, merr)
    check_vec("stl_rb_rem", stl_rb["remainder"], ts_r["stl_rb_remainder"], 1e-6, 1e-6, errs, merr)

    stat_b = call_blood("ts_stationarity", {"x": ts_in["y_stat"], "kpss_null": "level", "kpss_lshort": True, "lb_lag": 6, "lb_fitdf": 0})
    check_scalar("adf_stat", stat_b["adf"]["statistic"], ts_r["adf"]["stat"], 1e-6, 1e-6, errs, merr)
    check_scalar("adf_p", stat_b["adf"]["p_value"], ts_r["adf"]["p"], 1e-3, 1e-2, errs, merr)
    check_scalar("kpss_stat", stat_b["kpss"]["statistic"], ts_r["kpss"]["stat"], 1e-7, 1e-7, errs, merr)
    check_scalar("kpss_p", stat_b["kpss"]["p_value"], ts_r["kpss"]["p"], 1e-3, 1e-2, errs, merr)
    check_scalar("lb_stat", stat_b["ljung_box"]["statistic"], ts_r["ljung_box"]["stat"], 1e-7, 1e-7, errs, merr)
    check_scalar("bp_stat", stat_b["box_pierce"]["statistic"], ts_r["box_pierce"]["stat"], 1e-7, 1e-7, errs, merr)
    check_scalar("bp_p", stat_b["box_pierce"]["p_value"], ts_r["box_pierce"]["p"], 1e-6, 1e-5, errs, merr)

    ses_b = call_blood("ts_smoothing", {"method": "ses", "x": ts_in["sm_x"], "h": 4})
    check_vec("ses_mean", ses_b["mean"], ts_r["ses_mean"], 2e-2, 1e-3, errs, merr)
    holt_b = call_blood("ts_smoothing", {"method": "holt", "x": ts_in["sm_x"], "h": 4, "damped": False})
    check_vec("holt_mean", holt_b["mean"], ts_r["holt_mean"], 0.35, 1.5e-2, errs, merr)
    hwa_b = call_blood("ts_smoothing", {"method": "holt_winters", "x": ts_in["dec_x"], "h": 4, "period": 4, "kind": "additive"})
    check_vec("hw_add_mean", hwa_b["mean"], ts_r["hw_add_mean"], 0.25, 1.5e-2, errs, merr)
    hwm_b = call_blood("ts_smoothing", {"method": "holt_winters", "x": ts_in["dec_x"], "h": 4, "period": 4, "kind": "multiplicative"})
    check_vec("hw_mul_mean", hwm_b["mean"], ts_r["hw_mul_mean"], 0.30, 1.5e-2, errs, merr)

    ar21_b = call_blood("ts_arima", {"x": ts_in["lh"], "p": 2, "d": 0, "q": 1, "include_mean": True, "h": 4, "levels": [80.0, 95.0]})
    check_vec("ar21_ar", ar21_b["ar"], ts_r["ar21"]["ar"], 5e-3, 5e-3, errs, merr)
    check_scalar("ar21_ma", ar21_b["ma"][0], ts_r["ar21"]["ma"], 5e-3, 1e-2, errs, merr)
    check_scalar("ar21_ll", ar21_b["loglik"], ts_r["ar21"]["loglik"], 5e-2, 5e-3, errs, merr)
    check_vec("ar21_fc", ar21_b["forecast_mean"], ts_r["ar21"]["pred"], 5e-3, 5e-3, errs, merr)
    check_vec("ar21_se", ar21_b["forecast_se"], ts_r["ar21"]["se"], 5e-3, 1e-2, errs, merr)

    sar_b = call_blood("ts_arima", {"x": ts_in["log_ap"], "p": 0, "d": 1, "q": 1, "sp": 0, "sd": 1, "sq": 1, "period": 12, "include_mean": True, "h": 6, "levels": [80.0, 95.0]})
    check_scalar("sar_ma", sar_b["ma"][0], ts_r["sarima"]["ma"], 2e-2, 5e-2, errs, merr)
    check_scalar("sar_sma", sar_b["sma"][0], ts_r["sarima"]["sma"], 2e-2, 5e-2, errs, merr)
    check_scalar("sar_ll", sar_b["loglik"], ts_r["sarima"]["loglik"], 0.5, 5e-3, errs, merr)
    check_vec("sar_fc", sar_b["forecast_mean"], ts_r["sarima"]["pred"], 1e-2, 5e-3, errs, merr)
    check_vec("sar_se", sar_b["forecast_se"], ts_r["sarima"]["se"], 5e-3, 5e-2, errs, merr)

    eps_arr = np.array(ts_in["garch_eps"])
    v0 = float(np.var(eps_arr, ddof=1))

    def garch_nll(theta: np.ndarray) -> float:
        om = math.exp(theta[0])
        ea, eb = math.exp(theta[1]), math.exp(theta[2])
        denom = 1.0 + ea + eb
        a1, b1 = ea / denom, eb / denom
        s2 = v0
        ll = 0.0
        for e in eps_arr:
            if s2 <= 1e-18:
                return 1e12
            ll += -0.5 * (math.log(2.0 * math.pi) + math.log(s2) + (e * e) / s2)
            s2 = om + a1 * (e * e) + b1 * s2
        return -ll

    g_opt = optimize.minimize(garch_nll, np.array([math.log(0.2 * v0), math.log(0.15), math.log(0.75)]), method="BFGS")
    om_py = math.exp(g_opt.x[0])
    ea, eb = math.exp(g_opt.x[1]), math.exp(g_opt.x[2])
    a1_py, b1_py = ea / (1.0 + ea + eb), eb / (1.0 + ea + eb)
    ll_py = -float(g_opt.fun)

    g_b = call_blood("ts_garch", {"x": ts_in["garch_eps"], "p": 1, "q": 1, "demean": False, "h": 10})
    check_scalar("garch_omega_py", g_b["omega"], om_py, 5e-3, 1e-2, errs, merr)
    check_scalar("garch_alpha_py", g_b["alpha"][0], a1_py, 5e-3, 2e-2, errs, merr)
    check_scalar("garch_beta_py", g_b["beta"][0], b1_py, 5e-3, 2e-2, errs, merr)
    check_scalar("garch_ll_py", g_b["loglik"], ll_py, 2e-2, 1e-3, errs, merr)
    assert g_b["omega"] > 0 and g_b["alpha"][0] >= 0 and g_b["beta"][0] >= 0 and (g_b["alpha"][0] + g_b["beta"][0]) < 1.0

    rng_g5 = np.random.default_rng(12345)
    z5 = rng_g5.standard_normal(500)
    eps5 = np.zeros(500)
    s2_5 = 0.25 / (1.0 - 0.12 - 0.65)
    for t_idx in range(500):
        eps5[t_idx] = math.sqrt(s2_5) * z5[t_idx]
        s2_5 = 0.25 + 0.12 * (eps5[t_idx] ** 2) + 0.65 * s2_5
    v5 = float(np.var(eps5, ddof=1))

    def garch500_nll(theta: np.ndarray) -> float:
        om = math.exp(theta[0])
        ea, eb = math.exp(theta[1]), math.exp(theta[2])
        denom = 1.0 + ea + eb
        a1, b1 = ea / denom, eb / denom
        s2 = v5
        ll = 0.0
        for e in eps5:
            if s2 <= 1e-18:
                return 1e12
            ll += -0.5 * (math.log(2.0 * math.pi) + math.log(s2) + (e * e) / s2)
            s2 = om + a1 * (e * e) + b1 * s2
        return -ll

    best_500 = None
    for s_om, s_a, s_b in [(0.1 * v5, 0.1, 0.7), (0.3 * v5, 0.15, 0.5), (0.5 * v5, 0.2, 0.3)]:
        cand = optimize.minimize(
            garch500_nll,
            np.array([math.log(s_om), math.log(s_a / (1 - s_a - s_b)), math.log(s_b / (1 - s_a - s_b))]),
            method="BFGS",
        )
        if best_500 is None or cand.fun < best_500.fun:
            best_500 = cand
    om5_py = math.exp(best_500.x[0])
    ea5, eb5 = math.exp(best_500.x[1]), math.exp(best_500.x[2])
    a5_py, b5_py = ea5 / (1.0 + ea5 + eb5), eb5 / (1.0 + ea5 + eb5)
    ll5_py = -float(best_500.fun)

    g500_b = call_blood("ts_garch", {"x": eps5.tolist(), "p": 1, "q": 1, "demean": False, "h": 5})
    check_scalar("garch500_omega", g500_b["omega"], om5_py, 5e-3, 1e-2, errs, merr)
    check_scalar("garch500_alpha", g500_b["alpha"][0], a5_py, 5e-3, 2e-2, errs, merr)
    check_scalar("garch500_beta", g500_b["beta"][0], b5_py, 5e-3, 2e-2, errs, merr)
    check_scalar("garch500_ll", g500_b["loglik"], ll5_py, 2e-2, 1e-3, errs, merr)
    return 33, errs, merr[0]
