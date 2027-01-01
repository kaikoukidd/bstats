"""Linear algebra, optimization, and preprocessing comparison workloads."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import linalg as la, stats

from compare_common import call_blood, check_scalar, check_vec, to_np


def run_linalg(bundle: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    A3 = to_np(bundle["linalg"]["A3"])
    G3 = to_np(bundle["linalg"]["G3"])
    R_full = to_np(bundle["linalg"]["R_full"])
    R_def = to_np(bundle["linalg"]["R_def"])
    b3 = [1.0, 2.0, 3.0]
    b4 = [1.0, 2.0, 3.0, 4.0]

    lu_b = call_blood("linalg_lu", {"a": bundle["linalg"]["A3"]})
    L_b, U_b = to_np(lu_b["l"]), to_np(lu_b["u"])
    perm = lu_b["perm"]
    check_vec("lu_recon", (L_b @ U_b).ravel().tolist(), A3[perm].ravel().tolist(), 1e-10, 1e-10, errs, merr)

    ch_b = call_blood("linalg_cholesky", {"a": bundle["linalg"]["A3"]})
    check_vec("chol_L", ch_b["l"]["data"], np.linalg.cholesky(A3).ravel().tolist(), 1e-10, 1e-10, errs, merr)
    check_scalar("log_det", ch_b["log_det"], float(np.linalg.slogdet(A3)[1]), 1e-10, 1e-10, errs, merr)

    qr_b = call_blood("linalg_qr", {"a": bundle["linalg"]["R_full"]})
    Q_b, R_b = to_np(qr_b["q"]), to_np(qr_b["r"])
    check_vec("qr_recon", (Q_b @ R_b).ravel().tolist(), R_full.ravel().tolist(), 1e-10, 1e-10, errs, merr)
    check_vec("qr_orth", (Q_b.T @ Q_b).ravel().tolist(), np.eye(3).ravel().tolist(), 1e-10, 1e-10, errs, merr)

    svd_b = call_blood("linalg_svd", {"a": bundle["linalg"]["R_full"]})
    _, s_ref, _ = la.svd(R_full, full_matrices=False)
    check_vec("svd_S", svd_b["s"], s_ref.tolist(), 1e-9, 1e-9, errs, merr)
    pinv_b = call_blood("linalg_pinv", {"a": bundle["linalg"]["R_def"]})
    check_vec("pinv_def", pinv_b["pinv"]["data"], la.pinv(R_def).ravel().tolist(), 1e-9, 1e-9, errs, merr)

    es_b = call_blood("linalg_eigen_sym", {"a": bundle["linalg"]["A3"]})
    ew_ref = np.linalg.eigh(A3)[0][::-1]
    check_vec("eigen_sym", es_b["values"], ew_ref.tolist(), 1e-9, 1e-9, errs, merr)

    eg_b = call_blood("linalg_eigen_general", {"a": bundle["linalg"]["G3"]})
    eg_blood = sorted([(z["re"], z["im"]) for z in eg_b["eigenvalues"]])
    eg_np = sorted([(float(z.real), float(z.imag)) for z in np.linalg.eigvals(G3)])
    for idx_e, (zb, zn) in enumerate(zip(eg_blood, eg_np)):
        check_scalar(f"eig_gen_re[{idx_e}]", zb[0], zn[0], 1e-9, 1e-9, errs, merr)
        check_scalar(f"eig_gen_im[{idx_e}]", zb[1], zn[1], 1e-9, 1e-9, errs, merr)

    sol_b = call_blood("linalg_solve", {"a": bundle["linalg"]["A3"], "b": b3})
    check_vec("solve", sol_b["x"], np.linalg.solve(A3, np.array(b3)).tolist(), 1e-10, 1e-10, errs, merr)
    ls_b = call_blood("linalg_lstsq", {"a": bundle["linalg"]["R_def"], "b": b4})
    check_vec("lstsq_def", ls_b["x"], np.linalg.lstsq(R_def, np.array(b4), rcond=None)[0].tolist(), 1e-9, 1e-9, errs, merr)
    di_b = call_blood("linalg_det_inv", {"a": bundle["linalg"]["A3"]})
    check_scalar("det", di_b["det"], float(np.linalg.det(A3)), 1e-10, 1e-10, errs, merr)
    check_vec("inv", di_b["inv"]["data"], np.linalg.inv(A3).ravel().tolist(), 1e-10, 1e-10, errs, merr)
    return 12, errs, merr[0]


def run_optim(bundle: dict[str, Any], r_ref: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    ro_b = call_blood("optim_minimize", {"method": "bfgs", "objective": "rosenbrock", "x0": bundle["optim"]["rosen_x0"]})
    check_vec("rosen_bfgs_x", ro_b["params"], r_ref["optim"]["rosen_bfgs"]["params"], 1e-6, 1e-6, errs, merr)
    check_scalar("rosen_bfgs_f", ro_b["value"], r_ref["optim"]["rosen_bfgs"]["value"], 1e-6, 1e-6, errs, merr)

    ro_nm = call_blood("optim_minimize", {"method": "nelder_mead", "objective": "rosenbrock", "x0": bundle["optim"]["rosen_x0"]})
    check_vec("rosen_nm_x", ro_nm["params"], r_ref["optim"]["rosen_nm"]["params"], 1e-5, 1e-5, errs, merr)

    hm_b = call_blood("optim_minimize", {"method": "bfgs", "objective": "himmelblau", "x0": bundle["optim"]["himmel_x0"]})
    check_vec("himmel_bfgs_x", hm_b["params"], r_ref["optim"]["himmel_bfgs"]["params"], 1e-6, 1e-6, errs, merr)

    gx = np.array(bundle["optim"]["gauss_x"])
    mu_g = float(np.mean(gx))
    sig_g = float(np.sqrt(np.mean((gx - mu_g) ** 2)))
    ll_g = float(-0.5 * len(gx) * (math.log(2.0 * math.pi) + 2.0 * math.log(sig_g) + 1.0))
    mle_b = call_blood("optim_mle_normal", {"data": bundle["optim"]["gauss_x"], "x0": [2.0, 0.0]})
    check_scalar("mle_mu", mle_b["params"][0], mu_g, 1e-6, 1e-6, errs, merr)
    check_scalar("mle_sig", math.exp(mle_b["params"][1]), sig_g, 1e-6, 1e-6, errs, merr)
    check_scalar("mle_ll", mle_b["loglik"], ll_g, 1e-6, 1e-6, errs, merr)
    return 7, errs, merr[0]


def run_preprocess(bundle: dict[str, Any], r_ref: dict[str, Any]) -> tuple[int, list[str], float]:
    errs: list[str] = []
    merr = [0.0]
    imp_b = call_blood("preprocess_impute", {"x": bundle["preprocess"]["impute_x"]})
    check_vec("impute_linear", imp_b["linear"], [2.0, 2.0, 4.0, 6.0, 8.0, 8.0], 1e-10, 1e-10, errs, merr)
    check_vec("impute_ffill_bfill", imp_b["ffill_bfill"], [2.0, 2.0, 2.0, 2.0, 8.0, 8.0], 1e-10, 1e-10, errs, merr)

    out_b = call_blood("preprocess_outliers", {"x": bundle["preprocess"]["outlier_x"]})
    assert out_b["iqr_mask"][-1] is True and out_b["mad_mask"][-1] is True
    check_vec("iqr_filtered", out_b["iqr_filtered"], [10.0, 12.0, 12.0, 13.0, 12.0, 11.0], 1e-10, 1e-10, errs, merr)

    sc_b = call_blood("preprocess_scale", {"x": bundle["preprocess"]["scale_x"]})
    check_vec("zscore_R", sc_b["zscore"], r_ref["preprocess"]["zscore_r"], 1e-8, 1e-7, errs, merr)
    x_s_arr = np.array(bundle["preprocess"]["scale_x"])
    check_vec("zscore_pop", sc_b["zscore_pop"], ((x_s_arr - x_s_arr.mean()) / x_s_arr.std(ddof=0)).tolist(), 1e-8, 1e-7, errs, merr)

    bc_x = np.array(bundle["preprocess"]["boxcox_x"])
    bc_t_ref, bc_l_ref = stats.boxcox(bc_x)
    bc_b = call_blood("preprocess_boxcox", {"x": bundle["preprocess"]["boxcox_x"], "lambda": None})
    check_scalar("boxcox_lambda", bc_b["lambda"], float(bc_l_ref), 1e-5, 1e-5, errs, merr)
    check_vec("boxcox_trans", bc_b["transformed"], bc_t_ref.tolist(), 1e-5, 1e-5, errs, merr)
    return 7, errs, merr[0]
