"""Hypothesis tests comparison workload."""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from compare_common import call_blood, check_scalar


def run_tests(bundle: dict[str, Any], r_ref: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    tr = bundle["tests"]
    rr = r_ref["tests"]
    r_resids = rr["breusch_pagan"]["residuals"]
    test_cases = [
        ("shapiro_wilk", {"name": "shapiro_wilk", "x": tr["x_norm"]}, rr["shapiro_wilk"]["stat"], rr["shapiro_wilk"]["p"], 1e-6, 1e-5),
        ("jarque_bera", {"name": "jarque_bera", "x": tr["x_skew"]}, rr["jarque_bera"]["stat"], rr["jarque_bera"]["p"], 1e-7, 1e-5),
        ("ks_test_normal", {"name": "ks_test_normal", "x": tr["x_norm"], "mean": tr["ks_mean"], "sd": tr["ks_sd"]}, rr["ks_test_normal"]["stat"], rr["ks_test_normal"]["p"], 1e-7, 1e-5),
        ("ks_test_two_sample", {"name": "ks_test_two_sample", "x": tr["ks_x_untied"], "y": tr["ks_y_untied"]}, rr["ks_test_two_sample"]["stat"], rr["ks_test_two_sample"]["p"], 1e-7, 1e-5),
        ("t_test_one_sample", {"name": "t_test_one_sample", "x": tr["g1"], "mu": tr["mu"], "alt": "two_sided", "conf_level": 0.95}, rr["t_test_one_sample"]["stat"], rr["t_test_one_sample"]["p"], 1e-7, 1e-5),
        ("t_test_two_sample", {"name": "t_test_two_sample", "x": tr["g1"], "y": tr["g2"], "var_equal": False, "alt": "less", "conf_level": 0.95}, rr["t_test_two_sample"]["stat"], rr["t_test_two_sample"]["p"], 1e-7, 1e-5),
        ("t_test_paired", {"name": "t_test_paired", "x": tr["px"], "y": tr["py"], "alt": "greater", "conf_level": 0.95}, rr["t_test_paired"]["stat"], rr["t_test_paired"]["p"], 1e-7, 1e-5),
        ("anova_one_way", {"name": "anova_one_way", "groups": [tr["g1"], tr["g2"], tr["g3"]]}, rr["anova_one_way"]["stat"], rr["anova_one_way"]["p"], 1e-7, 1e-5),
        ("mann_whitney_u", {"name": "mann_whitney_u", "x": tr["mw_x"], "y": tr["mw_y"], "alt": "two_sided", "exact": False}, rr["mann_whitney_u"]["stat"], rr["mann_whitney_u"]["p"], 1e-7, 1e-5),
        ("wilcoxon_signed_rank", {"name": "wilcoxon_signed_rank", "x": tr["wsr_x"], "y": tr["wsr_y"], "alt": "two_sided", "exact": True}, rr["wilcoxon_signed_rank"]["stat"], rr["wilcoxon_signed_rank"]["p"], 1e-7, 1e-5),
        ("kruskal_wallis", {"name": "kruskal_wallis", "groups": [tr["g1"], tr["g2"], tr["g3"]]}, rr["kruskal_wallis"]["stat"], rr["kruskal_wallis"]["p"], 1e-7, 1e-5),
        ("chisq_gof", {"name": "chisq_gof", "observed": tr["obs"], "expected_probs": tr["exp_probs"]}, rr["chisq_gof"]["stat"], rr["chisq_gof"]["p"], 1e-7, 1e-5),
        ("chisq_independence", {"name": "chisq_independence", "table": tr["table2"], "yates": True}, rr["chisq_independence"]["stat"], rr["chisq_independence"]["p"], 1e-7, 1e-5),
        ("levene_test", {"name": "levene_test", "groups": [tr["g1"], tr["g2"], tr["g3"]], "use_median": True}, rr["levene_test"]["stat"], rr["levene_test"]["p"], 1e-7, 1e-5),
        ("bartlett_test", {"name": "bartlett_test", "groups": [tr["g1"], tr["g2"], tr["g3"]]}, rr["bartlett_test"]["stat"], rr["bartlett_test"]["p"], 1e-7, 1e-5),
        ("breusch_pagan", {"name": "breusch_pagan", "x_mat": tr["diag_x"], "residuals": r_resids, "studentize": True}, rr["breusch_pagan"]["stat"], rr["breusch_pagan"]["p"], 1e-7, 1e-5),
        ("durbin_watson", {"name": "durbin_watson", "x_mat": tr["diag_x"], "residuals": r_resids, "alt": "two_sided"}, rr["durbin_watson"]["stat"], rr["durbin_watson"]["p"], 1e-7, 1e-5),
        ("white_test", {"name": "white_test", "x_mat": tr["diag_x"], "residuals": r_resids, "include_cross_products": True}, rr["white_test"]["stat"], rr["white_test"]["p"], 1e-7, 1e-5),
    ]
    for nm, payload, exp_s, exp_p, tol_s, tol_p in test_cases:
        res_b = call_blood("test_eval", payload)
        check_scalar(f"{nm}_stat", res_b["statistic"], exp_s, tol_s, 1e-5, errs, merr)
        check_scalar(f"{nm}_pval", res_b["p_value"], exp_p, tol_p, 1e-5, errs, merr)

    fe_b = call_blood("test_eval", {"name": "fisher_exact", "a": 12, "b": 5, "c": 4, "d": 15, "alt": "two_sided"})
    check_scalar("fisher_exact_pval", fe_b["p_value"], rr["fisher_exact"]["p"], 1e-5, 1e-5, errs, merr)

    ad_b = call_blood("test_eval", {"name": "anderson_darling", "x": tr["x_skew"]})
    ad_sc = float(stats.anderson(np.array(tr["x_skew"]), dist="norm").statistic)
    check_scalar("anderson_darling_stat", ad_b["statistic"], ad_sc, 1e-7, 1e-6, errs, merr)
    assert ad_b["p_value"] < 0.005
    return 20, errs, merr[0]
