"""End-to-end visualization & Auto-EDA report benchmark workload."""

from __future__ import annotations

import math
import sqlite3
from typing import Any

import numpy as np
from scipy import stats

try:
    from .timeseries import (
        _fit_smoothing_candidates,
        adf_test_py,
        fit_sarima_py,
        kpss_test_py,
        stl_decompose,
    )
except ImportError:
    from timeseries import (
        _fit_smoothing_candidates,
        adf_test_py,
        fit_sarima_py,
        kpss_test_py,
        stl_decompose,
    )


def run_viz_report_e2e(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    rows = conn.cursor().execute("SELECT y, x_cov FROM timeseries_monthly ORDER BY t").fetchall()
    arr = np.array(rows, dtype=float)
    n = arr.shape[0]
    names = ["y", "x_cov"]
    audits: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []
    all_idx = np.arange(n)
    for c_i in range(2):
        raw = arr[:, c_i]
        fin = np.isfinite(raw)
        imp = raw if np.all(fin) else np.interp(all_idx, all_idx[fin], raw[fin])
        q1, q3 = np.quantile(imp, [0.25, 0.75])
        iqr_v = q3 - q1
        mask = (imp < q1 - 1.5 * iqr_v) | (imp > q3 + 1.5 * iqr_v)
        clean = imp[~mask] if np.any(~mask) else imp
        aligned = imp if (not np.any(mask) or np.all(mask)) else np.interp(all_idx, all_idx[~mask], imp[~mask])
        mc = float(np.mean(clean))
        sdc = float(np.std(clean, ddof=1))
        qsc = np.quantile(clean, [0.0, 0.25, 0.5, 0.75, 1.0])
        sk = float(stats.skew(clean, bias=True))
        ku = float(stats.kurtosis(clean, fisher=True, bias=True))
        sw_w, sw_p = stats.shapiro(clean)
        jb_s = (len(clean) / 6.0) * (sk * sk + 0.25 * ku * ku)
        jb_p = float(stats.chi2.sf(jb_s, 2))
        audits.append({"name": names[c_i], "n_miss": int(np.sum(~fin)), "n_out": int(np.sum(mask)), "clean": clean, "aligned": aligned})
        summaries.append({
            "name": names[c_i],
            "mean": mc,
            "sd": sdc,
            "min": float(qsc[0]),
            "q1": float(qsc[1]),
            "med": float(qsc[2]),
            "q3": float(qsc[3]),
            "max": float(qsc[4]),
            "sw_w": float(sw_w),
            "sw_p": float(sw_p),
            "jb_s": jb_s,
            "jb_p": jb_p,
        })

    M_al = np.column_stack([audits[0]["aligned"], audits[1]["aligned"]])
    cor_p = float(np.corrcoef(M_al, rowvar=False)[0, 1])
    sp_res = stats.spearmanr(M_al[:, 0], M_al[:, 1])
    cor_s = float(sp_res.statistic)

    y_al = audits[0]["aligned"]
    tr_v, se_v, rm_v = stl_decompose(y_al, 12, 7, robust=True)
    adf_s = adf_test_py(y_al)
    kpss_s = kpss_test_py(y_al)

    h = 12
    cands = _fit_smoothing_candidates(y_al, 12, h)
    for nm, p, d, q, sp, sd_o, sq, inc in [
        ("ARIMA(1,0,0)", 1, 0, 0, 0, 0, 0, True),
        ("ARIMA(0,1,1)", 0, 1, 1, 0, 0, 0, False),
        ("ARIMA(1,1,0)", 1, 1, 0, 0, 0, 0, False),
        ("ARIMA(1,1,1)", 1, 1, 1, 0, 0, 0, False),
        ("SARIMA(1,1,0)(1,0,0)[12]", 1, 1, 0, 1, 0, 0, False),
        ("SARIMA(0,1,1)(0,1,1)[12]", 0, 1, 1, 0, 1, 1, False),
    ]:
        fit_r = fit_sarima_py(y_al, p, d, q, sp, sd_o, sq, 12, inc, h=h)
        cands.append({"name": nm, **fit_r})
    win = min(cands, key=lambda c: c["aicc"] if math.isfinite(c["aicc"]) else float("inf"))

    # 5 SVG strings + full Markdown report string
    counts, edges = np.histogram(y_al, bins=12, density=True)
    kde = stats.gaussian_kde(y_al)
    kx = np.linspace(float(edges[0]), float(edges[-1]), 60)
    ky = kde(kx)
    ymx = max(float(np.max(counts)), float(np.max(ky)), 1e-9)
    pts_kde = " ".join(f"{60 + 680 * (xv - edges[0]) / (edges[-1] - edges[0]):.1f},{380 - 300 * yv / ymx:.1f}" for xv, yv in zip(kx, ky))
    bars = "".join(f'<rect x="{60 + 680 * i / 12:.1f}" y="{380 - 300 * c / ymx:.1f}" width="{680 / 12 * 0.9:.1f}" height="{300 * c / ymx:.1f}" fill="#4c78a8"/>' for i, c in enumerate(counts))
    svg_hist = f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="800" height="440">{bars}<polyline fill="none" stroke="#e45756" stroke-width="2" points="{pts_kde}"/></svg>'
    ys_sorted = np.sort(y_al)
    theo_q = stats.norm.ppf((np.arange(1, n + 1) - 0.375) / (n + 0.25))
    qq_pts = "".join(f'<circle cx="{60 + 640 * (tq - theo_q[0]) / (theo_q[-1] - theo_q[0]):.1f}" cy="{380 - 320 * (yv - ys_sorted[0]) / max(1e-9, ys_sorted[-1] - ys_sorted[0]):.1f}" r="2.5" fill="#4c78a8"/>' for tq, yv in zip(theo_q, ys_sorted))
    svg_qq = f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="760" height="440">{qq_pts}</svg>'
    svg_corr = f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="480" height="420"><rect x="80" y="60" width="120" height="120" fill="#2166ac"/><rect x="200" y="60" width="120" height="120" fill="#4393c3"/><text x="260" y="120">{cor_p:.3f}</text></svg>'

    def _poly(arr_v: np.ndarray, y_base: float) -> str:
        lo, span = float(np.min(arr_v)), max(1e-9, float(np.ptp(arr_v)))
        return " ".join(f"{60 + 680 * i / (n - 1):.1f},{y_base - 120 * (v - lo) / span:.1f}" for i, v in enumerate(arr_v))

    svg_dec = f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="800" height="580"><polyline fill="none" stroke="#1f77b4" points="{_poly(tr_v, 200)}"/><polyline fill="none" stroke="#2ca02c" points="{_poly(se_v, 360)}"/><polyline fill="none" stroke="#d62728" points="{_poly(rm_v, 520)}"/></svg>'
    fc_arr = np.array(win["mean"], dtype=float)
    ylo, yhi = min(float(np.min(y_al)), float(np.min(fc_arr))), max(float(np.max(y_al)), float(np.max(fc_arr)))
    pts_obs = " ".join(f"{60 + 680 * i / (n + h - 1):.1f},{380 - 300 * (v - ylo) / max(1e-9, yhi - ylo):.1f}" for i, v in enumerate(y_al))
    pts_fc = " ".join(f"{60 + 680 * (n + i) / (n + h - 1):.1f},{380 - 300 * (v - ylo) / max(1e-9, yhi - ylo):.1f}" for i, v in enumerate(fc_arr))
    svg_fc = f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="800" height="440"><polyline fill="none" stroke="#333333" stroke-width="1.5" points="{pts_obs}"/><polyline fill="none" stroke="#d62728" stroke-width="2" points="{pts_fc}"/></svg>'
    del svg_hist, svg_qq, svg_corr, svg_dec

    cand_rows = "\n".join(f"| {c['name']} | {c['aicc']:.2f} | {c['aic']:.2f} | {c['rmse']:.4f} | {c['mae']:.4f} |" for c in cands)
    md = (
        f"# Informe Automático: timeseries_monthly\n\n"
        f"## 1. Resumen Ejecutivo\nFilas: {n}, Columnas: 2. Modelo seleccionado: {win['name']}.\n\n"
        f"## 2. Auditoría y Limpieza de Datos\n- y: faltantes={audits[0]['n_miss']}, outliers={audits[0]['n_out']}\n"
        f"- x_cov: faltantes={audits[1]['n_miss']}, outliers={audits[1]['n_out']}\n\n"
        f"## 3. Diagnóstico Distribucional y Normalidad\n- y: media={summaries[0]['mean']:.4f}, sd={summaries[0]['sd']:.4f}, SW W={summaries[0]['sw_w']:.4f}, JB={summaries[0]['jb_s']:.4f}\n\n"
        f"## 4. Análisis de Relaciones y Correlaciones\n- Pearson r={cor_p:.4f}, Spearman rho={cor_s:.4f}\n\n"
        f"## 5. Series Temporales y Desestacionalización\n- Periodo=12 (STL robusto), ADF={adf_s:.4f}, KPSS={kpss_s:.4f}\n\n"
        f"## 6. Auto-Selección de Modelo y Pronóstico\n| Modelo | AICc | AIC | RMSE | MAE |\n|---|---:|---:|---:|---:|\n{cand_rows}\n"
    )
    return 1, {
        "mean": summaries[0]["mean"],
        "sd": summaries[0]["sd"],
        "cor": cor_p,
        "adf_stat": adf_s,
        "kpss_stat": kpss_s,
        "fc0": float(fc_arr[0]),
        "n_candidates": len(cands),
        "n_svgs": 5,
        "svg_len": len(svg_fc),
        "md_len": len(md),
    }
