"""Descriptive statistics, distributions, and metrics comparison workloads."""

from __future__ import annotations

from typing import Any

from scipy import stats

from compare_common import call_blood, check_scalar, check_vec


def run_descriptive(bundle: dict[str, Any], r_ref: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    ds_b = call_blood("descriptive_summary", {"x": bundle["descriptive"]["x"], "probs": bundle["descriptive"]["probs"]})
    ds_r = r_ref["descriptive"]
    for k in [
        "mean", "geometric_mean", "harmonic_mean", "median", "variance", "variance_pop",
        "sd", "sd_pop", "mad_raw", "iqr", "skewness", "skewness_unbiased", "kurtosis", "kurtosis_unbiased",
    ]:
        check_scalar(f"desc_{k}", ds_b[k], ds_r[k], 1e-10, 1e-10, errs, merr)
    check_vec("q_type1", ds_b["q_type1"], ds_r["q_type1"], 1e-10, 1e-10, errs, merr)
    check_vec("q_type7", ds_b["q_type7"], ds_r["q_type7"], 1e-10, 1e-10, errs, merr)
    check_vec("q_type8", ds_b["q_type8"], ds_r["q_type8"], 1e-10, 1e-10, errs, merr)

    dc_b = call_blood("descriptive_cor", {"m": bundle["descriptive"]["m"]})
    for k in ["cov", "pearson", "spearman", "kendall"]:
        check_vec(f"cor_{k}", dc_b[k]["data"], ds_r[k], 1e-10, 1e-10, errs, merr)
    return 21, errs, merr[0]


def run_distributions(bundle: dict[str, Any], r_ref: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    cdf_map = {
        "norm": lambda x, p: stats.norm.cdf(x, loc=p[0], scale=p[1]),
        "t": lambda x, p: stats.t.cdf(x, df=p[0]),
        "chisq": lambda x, p: stats.chi2.cdf(x, df=p[0]),
        "f": lambda x, p: stats.f.cdf(x, dfn=p[0], dfd=p[1]),
        "exp": lambda x, p: stats.expon.cdf(x, scale=1.0 / p[0]),
        "gamma": lambda x, p: stats.gamma.cdf(x, a=p[0], scale=1.0 / p[1]),
        "beta": lambda x, p: stats.beta.cdf(x, a=p[0], b=p[1]),
        "unif": lambda x, p: stats.uniform.cdf(x, loc=p[0], scale=p[1] - p[0]),
    }
    for dc in bundle["distributions"]:
        nm = dc["dist"]
        tag = dc.get("tag", nm)
        db = call_blood("dist_eval", dc)
        dr = r_ref["distributions"][tag]
        check_vec(f"{tag}_d", db["d"], dr["d"], 1e-9, 1e-8, errs, merr)
        check_vec(f"{tag}_p", db["p"], dr["p"], 1e-9, 1e-8, errs, merr)
        check_vec(f"{tag}_q", db["q"], dr["q"], 1e-9, 1e-8, errs, merr)
        if dc.get("n_rand", 0) > 0 and nm in cdf_map:
            ks_res = stats.kstest(db["r"], lambda arr, fn=cdf_map[nm], pr=dc["params"]: fn(arr, pr))
            if ks_res.pvalue < 0.005:
                errs.append(f"{tag}_r KS GoF p={ks_res.pvalue:.4f} < 0.005")
    return 42, errs, merr[0]


def run_metrics(bundle: dict[str, Any], r_ref: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    mt_b = call_blood("metrics_eval", bundle["metrics"])
    mt_r = r_ref["metrics"]
    for k in ["rmse", "mae", "mape", "smape", "aic", "aicc", "bic", "aic_rss"]:
        check_scalar(f"metrics_{k}", mt_b[k], mt_r[k], 1e-10, 1e-10, errs, merr)
    return 8, errs, merr[0]
