"""Multivariate, resampling, and visualization comparison workloads."""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from typing import Any

import numpy as np

from compare_common import call_blood, check_scalar, check_vec, to_np


def run_multivariate(bundle: dict[str, Any], r_ref: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    mv_in = bundle["multivariate"]
    mv_r = r_ref["multivariate"]
    pca_b = call_blood("multi_pca", {"x": mv_in["pca_x"], "center": True, "scale": True, "x_new": mv_in["pca_x_new"]})
    check_vec("pca_sdev", pca_b["sdev"], mv_r["pca_sdev"], 1e-8, 1e-8, errs, merr)
    comp_b = to_np(pca_b["components"])
    rot_r = np.array(mv_r["pca_rotation"]).reshape((3, 3))
    for c in range(3):
        dot = float(np.dot(comp_b[c], rot_r[:, c]))
        check_scalar(f"pca_align[{c}]", abs(dot), 1.0, 1e-8, 1e-8, errs, merr)

    km_b = call_blood("multi_kmeans", {"x": mv_in["km_x"], "k": 3, "n_init": 10, "seed": 123})
    check_scalar("kmeans_inertia", km_b["inertia"], 1.08, 1e-6, 1e-6, errs, merr)
    return 3, errs, merr[0]


def run_resampling() -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    x_boot = [10.0, 12.0, 11.0, 13.0, 14.0, 12.5, 11.5, 13.5, 12.0, 10.5]
    bs_b = call_blood("resamp_bootstrap", {"x": x_boot, "n_boot": 1000, "conf_level": 0.95, "seed": 999, "stat": "mean"})
    check_scalar("boot_est", bs_b["estimate"], float(np.mean(x_boot)), 1e-10, 1e-10, errs, merr)
    se_theo = float(np.std(x_boot, ddof=0) / math.sqrt(len(x_boot)))
    if abs(bs_b["se"] - se_theo) > 0.08:
        errs.append(f"boot_se={bs_b['se']} far from theoretical {se_theo}")
    kf_b = call_blood("resamp_kfold", {"n": 10, "k": 3, "shuffle": True, "seed": 77, "strata": [1, 1, 1, 1, 2, 2, 2, 2, 2, 2], "strat_frac": 0.5})
    seen_test = [idx for f in kf_b["folds"] for idx in f["test"]]
    if sorted(seen_test) != list(range(10)):
        errs.append(f"kfold test indices not exhaustive: {seen_test}")
    if len(kf_b["stratified"]) != 5:
        errs.append(f"stratified len {len(kf_b['stratified'])} != 5")
    return 4, errs, merr[0]


def run_viz() -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    viz_b = call_blood("viz_all", {})
    expected_svgs = [
        "histogram_kde", "boxplot", "qq_plot", "forecast", "arima_forecast",
        "garch_forecast", "garch_volatility", "correlogram", "decomposition",
        "scatter_regression", "residuals_fitted", "cluster_2d", "scatter_matrix", "line_series",
        "bar_chart", "multi_line", "coef_plot", "scree_plot", "lm_diagnostics",
    ]
    for name in expected_svgs:
        svg = viz_b["svgs"][name]
        if "NaN" in svg or "Infinity" in svg:
            errs.append(f"viz_{name}: contains NaN/Infinity")
        try:
            root = ET.fromstring(svg)
            if not root.tag.endswith("svg"):
                errs.append(f"viz_{name}: root tag {root.tag} != svg")
        except ET.ParseError as exc:
            errs.append(f"viz_{name}: invalid XML ({exc})")
    if "stroke-dasharray" not in viz_b["svgs"]["correlogram"]:
        errs.append("viz_correlogram: missing stroke-dasharray")
    if viz_b["svgs"]["decomposition"].count('class="panel"') != 4:
        errs.append("viz_decomposition: expected 4 panels")
    if viz_b["svgs"]["lm_diagnostics"].count('class="panel"') != 4:
        errs.append("viz_lm_diagnostics: expected 4 panels")
    if "<polygon" not in viz_b["svgs"]["arima_forecast"] or "<polygon" not in viz_b["svgs"]["garch_forecast"]:
        errs.append("viz_forecast: missing confidence <polygon>")
    if not viz_b["ascii"]["series"].strip() or not viz_b["ascii"]["histogram"].strip():
        errs.append("viz_ascii: empty output")
    return 24, errs, merr[0]
