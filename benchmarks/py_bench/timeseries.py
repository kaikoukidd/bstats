"""Time series algorithms (STL, ACF, ARIMA/SARIMA Kalman, GARCH, ADF/KPSS, smoothing)."""

from __future__ import annotations

import math
import sqlite3
from typing import Any

import numpy as np
from scipy import optimize


# ---------------------------------------------------------------------------
# Cleveland (1990) STL implementation matching R stats::stl & Blood stl
# ---------------------------------------------------------------------------
def _stl_est(
    y: np.ndarray,
    length: int,
    ideg: int,
    xs: float,
    nleft: int,
    nright: int,
    w: np.ndarray,
    rw: np.ndarray | None = None,
) -> tuple[bool, float]:
    n = len(y)
    rng = float(n - 1)
    h = max(xs - float(nleft), float(nright) - xs)
    if length > n:
        h += float((length - n) // 2)
    h9 = 0.999 * h
    h1 = 0.001 * h

    a = 0.0
    for j in range(nleft, nright + 1):
        r = abs(float(j) - xs)
        if r <= h9:
            if r <= h1:
                wt = 1.0
            else:
                u = r / h
                t = 1.0 - u * u * u
                wt = t * t * t
            if rw is not None:
                wt *= float(rw[j])
            w[j] = wt
            a += wt
        else:
            w[j] = 0.0
    if a <= 0.0:
        return False, 0.0
    w[nleft : nright + 1] /= a

    if h > 0.0 and ideg > 0:
        idx = np.arange(nleft, nright + 1, dtype=float)
        wj = w[nleft : nright + 1]
        a_center = float(np.dot(wj, idx))
        b = xs - a_center
        dx = idx - a_center
        c = float(np.dot(wj, dx * dx))
        if math.sqrt(c) > 0.001 * rng:
            b /= c
            w[nleft : nright + 1] *= b * dx + 1.0

    ys = float(np.dot(w[nleft : nright + 1], y[nleft : nright + 1]))
    return True, ys


def _stl_ess(
    y: np.ndarray,
    length: int,
    ideg: int,
    njump: int,
    rw: np.ndarray | None = None,
) -> np.ndarray:
    n = len(y)
    ys = np.zeros(n, dtype=float)
    if n < 2:
        if n == 1:
            ys[0] = y[0]
        return ys
    w = np.zeros(n, dtype=float)
    newnj = min(njump, n - 1)
    if newnj == 0:
        newnj = 1

    if length >= n:
        nleft, nright = 0, n - 1
        i = 0
        while True:
            ok, val = _stl_est(y, length, ideg, float(i), nleft, nright, w, rw)
            ys[i] = val if ok else y[i]
            if i == n - 1:
                break
            i = min(i + newnj, n - 1)
    elif newnj == 1:
        nsh = (length + 1) // 2
        nleft, nright = 0, length - 1
        for i in range(n):
            if (i + 1) > nsh and nright != n - 1:
                nleft += 1
                nright += 1
            ok, val = _stl_est(y, length, ideg, float(i), nleft, nright, w, rw)
            ys[i] = val if ok else y[i]
    else:
        nsh = (length + 1) // 2
        i = 0
        while True:
            if (i + 1) < nsh:
                nleft, nright = 0, length - 1
            elif i >= n - nsh:
                nleft, nright = n - length, n - 1
            else:
                nleft = i + 1 - nsh
                nright = nleft + length - 1
            ok, val = _stl_est(y, length, ideg, float(i), nleft, nright, w, rw)
            ys[i] = val if ok else y[i]
            if i == n - 1:
                break
            i = min(i + newnj, n - 1)

    if newnj != 1:
        last_i = 0
        idx = 0
        while idx < n - newnj:
            delta = (ys[idx + newnj] - ys[idx]) / float(newnj)
            for j in range(idx + 1, idx + newnj):
                ys[j] = ys[idx] + delta * float(j - idx)
            last_i = idx + newnj
            idx += newnj
        k = n - 1
        if k > last_i:
            delta = (ys[k] - ys[last_i]) / float(k - last_i)
            for j in range(last_i + 1, k):
                ys[j] = ys[last_i] + delta * float(j - last_i)
    return ys


def _stl_ma(x: np.ndarray, length: int) -> np.ndarray:
    csum = np.empty(len(x) + 1, dtype=float)
    csum[0] = 0.0
    np.cumsum(x, out=csum[1:])
    return (csum[length:] - csum[:-length]) / float(length)


def stl_decompose(
    x: np.ndarray, period: int, s_window: int = 7, robust: bool = False
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n = len(x)
    sw = s_window + 1 if s_window % 2 == 0 else s_window
    lw = period + 1 if period % 2 == 0 else period
    raw_tw = int(math.ceil(1.5 * period / (1.0 - 1.5 / sw)))
    tw = raw_tw + 1 if raw_tw % 2 == 0 else raw_tw
    if tw < 3:
        tw = 3
    s_jump = (sw + 9) // 10
    t_jump = (tw + 9) // 10
    l_jump = (lw + 9) // 10

    n_outer = 15 if robust else 0
    trend = np.zeros(n, dtype=float)
    seasonal = np.zeros(n, dtype=float)
    rw: np.ndarray | None = None
    for outer in range(n_outer + 1):
        for _ in range(2):
            detrend = x - trend
            c = np.zeros(n + 2 * period, dtype=float)
            for j in range(period):
                sub = detrend[j::period]
                sub_rw = rw[j::period] if rw is not None else None
                m = len(sub)
                ys_mid = _stl_ess(sub, sw, 0, s_jump, sub_rw)
                w_tmp = np.zeros(m, dtype=float)
                nright = min(sw - 1, m - 1)
                ok0, v0 = _stl_est(sub, sw, 0, -1.0, 0, nright, w_tmp, sub_rw)
                c0 = v0 if ok0 else ys_mid[0]
                nleft_end = max(0, m - sw)
                ok1, v1 = _stl_est(sub, sw, 0, float(m), nleft_end, m - 1, w_tmp, sub_rw)
                c_end = v1 if ok1 else ys_mid[m - 1]
                c[j] = c0
                c[j + period : j + (m + 1) * period : period] = ys_mid
                c[j + (m + 1) * period] = c_end
            ma1 = _stl_ma(c, period)
            ma2 = _stl_ma(ma1, period)
            ma3 = _stl_ma(ma2, 3)
            l = _stl_ess(ma3, lw, 1, l_jump, None)
            seasonal = c[period : period + n] - l
            trend = _stl_ess(x - seasonal, tw, 1, t_jump, rw)
        if outer < n_outer:
            r_abs = np.abs(x - (trend + seasonal))
            cmad = 6.0 * float(np.median(r_abs))
            if cmad <= 0.0:
                rw = np.ones(n, dtype=float)
            else:
                u = np.clip(r_abs / cmad, 0.0, 1.0)
                rw = np.where(
                    r_abs <= 0.001 * cmad,
                    1.0,
                    np.where(r_abs >= 0.999 * cmad, 0.0, (1.0 - u * u) ** 2),
                )
    remainder = x - seasonal - trend
    return trend, seasonal, remainder


# ---------------------------------------------------------------------------
# Sample ACF
# ---------------------------------------------------------------------------
def sample_acf(x: np.ndarray, max_lag: int) -> np.ndarray:
    m = float(np.mean(x))
    xc = x - m
    denom = float(np.dot(xc, xc))
    out = np.empty(max_lag + 1, dtype=float)
    out[0] = 1.0
    for k in range(1, max_lag + 1):
        out[k] = float(np.dot(xc[k:], xc[:-k])) / denom
    return out


# ---------------------------------------------------------------------------
# Exact Gardner-Harvey-Phillips (1980) Kalman MLE for ARMA(1, 0, 1) with mean
# ---------------------------------------------------------------------------
def _kalman_arma11(y: np.ndarray, phi1: float, theta1: float, mu: float) -> tuple[bool, float, float]:
    n = len(y)
    a = np.array([[phi1, 1.0], [0.0, 0.0]], dtype=float)
    r_vec = np.array([1.0, theta1], dtype=float)
    p_mat = np.outer(r_vec, r_vec)
    a_cur = a.copy()
    for _ in range(50):
        p_next = p_mat + a_cur @ p_mat @ a_cur.T
        a_next = a_cur @ a_cur
        max_diff = float(np.max(np.abs(p_next - p_mat)))
        max_p = float(np.max(np.abs(p_next)))
        max_a = float(np.max(np.abs(a_next)))
        p_mat = p_next
        a_cur = a_next
        if not math.isfinite(max_p) or max_p > 1e18:
            return False, -1e30, 0.0
        if max_diff <= 1e-13 * (1.0 + max_p) and max_a <= 1e-12:
            break

    s0, s1 = 0.0, 0.0
    p00, p01, p11 = float(p_mat[0, 0]), float(p_mat[0, 1]), float(p_mat[1, 1])
    sum_v2_f = 0.0
    sum_ln_f = 0.0
    for t in range(n):
        v_t = (y[t] - mu) - s0
        f_t = p00
        if not math.isfinite(f_t) or f_t <= 1e-14:
            return False, -1e30, 0.0
        sum_v2_f += (v_t * v_t) / f_t
        sum_ln_f += math.log(f_t)
        k0 = (phi1 * p00 + p01) / f_t
        k1 = 0.0
        s0_next = phi1 * s0 + s1 + k0 * v_t
        s1_next = k1 * v_t
        tp00 = phi1 * p00 + p01
        tp01 = phi1 * p01 + p11
        p00_n = phi1 * tp00 + tp01 - f_t * k0 * k0 + 1.0
        p01_n = theta1 - f_t * k0 * k1
        p11_n = theta1 * theta1
        s0, s1 = s0_next, s1_next
        p00, p01, p11 = p00_n, p01_n, p11_n

    sigma2 = sum_v2_f / n
    if not math.isfinite(sigma2) or sigma2 <= 0.0:
        return False, -1e30, 0.0
    ll = -0.5 * (n * math.log(2.0 * math.pi) + n * math.log(sigma2) + sum_ln_f + n)
    return True, ll, sigma2


def fit_arma11_ml(y: np.ndarray, h: int = 12) -> dict[str, Any]:
    mu0 = float(np.mean(y))
    bound = 0.998

    def unpack(u: np.ndarray) -> tuple[float, float, float]:
        return bound * math.tanh(u[0]), -bound * math.tanh(u[1]), float(u[2])

    def nll(u: np.ndarray) -> float:
        phi1, th1, mu = unpack(u)
        ok, ll, _ = _kalman_arma11(y, phi1, th1, mu)
        return -ll if ok else 1e30

    opt = optimize.minimize(nll, np.array([0.2, 0.2, mu0]), method="BFGS", options={"gtol": 1e-7, "maxiter": 400})
    phi1, th1, mu = unpack(opt.x)
    _, ll, sigma2 = _kalman_arma11(y, phi1, th1, mu)

    n = len(y)
    a = np.array([[phi1, 1.0], [0.0, 0.0]], dtype=float)
    r_vec = np.array([1.0, th1], dtype=float)
    p_mat = np.outer(r_vec, r_vec)
    a_cur = a.copy()
    for _ in range(50):
        p_next = p_mat + a_cur @ p_mat @ a_cur.T
        a_next = a_cur @ a_cur
        max_diff = float(np.max(np.abs(p_next - p_mat)))
        max_p = float(np.max(np.abs(p_next)))
        max_a = float(np.max(np.abs(a_next)))
        p_mat, a_cur = p_next, a_next
        if max_diff <= 1e-13 * (1.0 + max_p) and max_a <= 1e-12:
            break

    s0, s1 = 0.0, 0.0
    p00, p01, p11 = float(p_mat[0, 0]), float(p_mat[0, 1]), float(p_mat[1, 1])
    innov = np.empty(n, dtype=float)
    for t in range(n):
        v_t = (y[t] - mu) - s0
        innov[t] = v_t
        f_t = p00
        k0 = (phi1 * p00 + p01) / f_t
        s0_next = phi1 * s0 + s1 + k0 * v_t
        s1_next = 0.0
        tp00 = phi1 * p00 + p01
        tp01 = phi1 * p01 + p11
        p00 = phi1 * tp00 + tp01 - f_t * k0 * k0 + 1.0
        p01 = th1
        p11 = th1 * th1
        s0, s1 = s0_next, s1_next

    fc = np.empty(h, dtype=float)
    w_hist = list(y - mu)
    e_hist = list(innov)
    for step in range(h):
        val = phi1 * w_hist[-1] + th1 * e_hist[-1]
        w_hist.append(val)
        e_hist.append(0.0)
        fc[step] = mu + val

    return {"ar": phi1, "ma": th1, "intercept": mu, "loglik": ll, "sigma2": sigma2, "forecast": fc.tolist()}


# ---------------------------------------------------------------------------
# ADF & KPSS matching tseries::adf.test / kpss.test & Blood
# ---------------------------------------------------------------------------
def adf_test_py(x: np.ndarray) -> float:
    n = len(x)
    k = int(math.floor((n - 1) ** (1.0 / 3.0)))
    y = np.diff(x)
    n_y = len(y)
    n_reg = n_y - k
    p_reg = 3 + k
    X = np.empty((n_reg, p_reg), dtype=float)
    yt = y[k:]
    X[:, 0] = 1.0
    X[:, 1] = x[k : k + n_reg]
    X[:, 2] = np.arange(k + 1, k + n_reg + 1, dtype=float)
    for j in range(1, k + 1):
        X[:, 2 + j] = y[k - j : k - j + n_reg]
    beta, _, _, _ = np.linalg.lstsq(X, yt, rcond=None)
    resid = yt - X @ beta
    sigma2 = float(np.dot(resid, resid)) / (n_reg - p_reg)
    xtx_inv = np.linalg.inv(X.T @ X)
    se1 = math.sqrt(sigma2 * xtx_inv[1, 1])
    return float(beta[1] / se1)


def kpss_test_py(x: np.ndarray) -> float:
    n = len(x)
    resid = x - np.mean(x)
    ss_e = float(np.dot(resid, resid))
    s_cum = np.cumsum(resid)
    eta = float(np.dot(s_cum, s_cum)) / (n * n)
    lag = min(n - 1, int(math.floor(4.0 * ((n / 100.0) ** 0.25))))
    s2 = ss_e / n
    lf = lag + 1.0
    for j in range(1, lag + 1):
        w = 1.0 - j / lf
        cov_j = float(np.dot(resid[j:], resid[:-j]))
        s2 += 2.0 * w * cov_j / n
    return float(eta / s2)


# ---------------------------------------------------------------------------
# General Kalman SARIMA + Smoothing for Auto-EDA candidate selection
# ---------------------------------------------------------------------------
def _expand_poly_ar(ar: list[float], sar: list[float], period: int) -> np.ndarray:
    pa = np.zeros(len(ar) + 1, dtype=float)
    pa[0] = 1.0
    for i, v in enumerate(ar):
        pa[i + 1] = -v
    ps = np.zeros(len(sar) * period + 1, dtype=float)
    ps[0] = 1.0
    for j, v in enumerate(sar):
        ps[(j + 1) * period] = -v
    prod = np.convolve(pa, ps)
    return -prod[1:]


def _expand_poly_ma(ma: list[float], sma: list[float], period: int) -> np.ndarray:
    pm = np.zeros(len(ma) + 1, dtype=float)
    pm[0] = 1.0
    for i, v in enumerate(ma):
        pm[i + 1] = v
    psm = np.zeros(len(sma) * period + 1, dtype=float)
    psm[0] = 1.0
    for j, v in enumerate(sma):
        psm[(j + 1) * period] = v
    prod = np.convolve(pm, psm)
    return prod[1:]


def _kalman_general(diffed: np.ndarray, phi_star: np.ndarray, theta_star: np.ndarray, mu: float) -> tuple[bool, float, float, np.ndarray]:
    n = len(diffed)
    p_s, q_s = len(phi_star), len(theta_star)
    r = max(p_s, q_s + 1)
    if r == 0:
        w = diffed - mu
        s2 = max(1e-30, float(np.dot(w, w)) / n)
        ll = -0.5 * n * (math.log(2.0 * math.pi) + math.log(s2) + 1.0)
        return True, ll, s2, w
    phi = np.zeros(r, dtype=float)
    phi[:p_s] = phi_star
    r_vec = np.zeros(r, dtype=float)
    r_vec[0] = 1.0
    r_vec[1 : q_s + 1] = theta_star
    T_mat = np.zeros((r, r), dtype=float)
    T_mat[:, 0] = phi
    for i in range(r - 1):
        T_mat[i, i + 1] = 1.0
    P = np.outer(r_vec, r_vec)
    A = T_mat.copy()
    for _ in range(50):
        P_n = P + A @ P @ A.T
        A_n = A @ A
        md = float(np.max(np.abs(P_n - P)))
        mp = float(np.max(np.abs(P_n)))
        ma = float(np.max(np.abs(A_n)))
        P, A = P_n, A_n
        if not math.isfinite(mp) or mp > 1e18:
            return False, -1e30, 0.0, np.empty(0)
        if md <= 1e-13 * (1.0 + mp) and ma <= 1e-12:
            break
    st = np.zeros(r, dtype=float)
    innov = np.empty(n, dtype=float)
    sv, sl = 0.0, 0.0
    Q_mat = np.outer(r_vec, r_vec)
    for t in range(n):
        vt = (diffed[t] - mu) - st[0]
        ft = float(P[0, 0])
        if not math.isfinite(ft) or ft <= 1e-14:
            return False, -1e30, 0.0, np.empty(0)
        innov[t] = vt
        sv += (vt * vt) / ft
        sl += math.log(ft)
        tp = T_mat @ P
        K = tp[:, 0] / ft
        st = T_mat @ st + K * vt
        P = tp @ T_mat.T - ft * np.outer(K, K) + Q_mat
        P = 0.5 * (P + P.T)
    s2 = sv / n
    if not math.isfinite(s2) or s2 <= 0.0:
        return False, -1e30, 0.0, np.empty(0)
    ll = -0.5 * (n * math.log(2.0 * math.pi) + n * math.log(s2) + sl + n)
    return True, ll, s2, innov


def fit_sarima_py(
    x: np.ndarray, p: int, d: int, q: int, sp: int, sd: int, sq: int, period: int, inc_mean: bool, h: int = 12
) -> dict[str, Any]:
    diffed = x.copy()
    for _ in range(sd):
        diffed = diffed[period:] - diffed[:-period]
    for _ in range(d):
        diffed = np.diff(diffed)
    has_mean = inc_mean and (d + sd == 0)
    n_used = len(diffed)

    def unpack(u: np.ndarray) -> tuple[list[float], list[float], list[float], list[float], float]:
        idx = 0
        ar = [0.998 * math.tanh(float(u[idx + i])) for i in range(p)]; idx += p
        ma = [-0.998 * math.tanh(float(u[idx + i])) for i in range(q)]; idx += q
        sar = [0.998 * math.tanh(float(u[idx + i])) for i in range(sp)]; idx += sp
        sma = [-0.998 * math.tanh(float(u[idx + i])) for i in range(sq)]; idx += sq
        mu = float(u[idx]) if has_mean else 0.0
        return ar, ma, sar, sma, mu

    def nll(u: np.ndarray) -> float:
        ar, ma, sar, sma, mu = unpack(u)
        ps = _expand_poly_ar(ar, sar, period)
        qs = _expand_poly_ma(ma, sma, period)
        ok, ll, _, _ = _kalman_general(diffed, ps, qs, mu)
        return -ll if ok else 1e30

    n_par = p + q + sp + sq + (1 if has_mean else 0)
    u0 = np.full(n_par, 0.1, dtype=float)
    if has_mean:
        u0[-1] = float(np.mean(diffed))
    opt = optimize.minimize(nll, u0, method="BFGS", options={"gtol": 1e-6, "maxiter": 250})
    ar, ma, sar, sma, mu = unpack(opt.x)
    ps = _expand_poly_ar(ar, sar, period)
    qs = _expand_poly_ma(ma, sma, period)
    _, ll, _, innov = _kalman_general(diffed, ps, qs, mu)
    k_aic = n_par + 1
    aic = -2.0 * ll + 2.0 * k_aic
    aicc = aic + (2.0 * k_aic * (k_aic + 1)) / max(1, n_used - k_aic - 1)
    rmse = math.sqrt(float(np.mean(innov * innov)))
    mae = float(np.mean(np.abs(innov)))

    w_hist = (diffed - mu).tolist()
    e_hist = innov.tolist()
    fc_diff = []
    for _ in range(h):
        val = 0.0
        for i, ph in enumerate(ps, start=1):
            if len(w_hist) >= i:
                val += float(ph) * w_hist[-i]
        for j, th in enumerate(qs, start=1):
            if len(e_hist) >= j:
                val += float(th) * e_hist[-j]
        w_hist.append(val)
        e_hist.append(0.0)
        fc_diff.append(mu + val)

    fc = np.array(fc_diff, dtype=float)
    if d > 0:
        last_level = x.copy()
        for _ in range(sd):
            last_level = last_level[period:] - last_level[:-period]
        prev = float(last_level[-1])
        out_u = np.empty(h, dtype=float)
        for s_i in range(h):
            prev += fc[s_i]
            out_u[s_i] = prev
        fc = out_u
    if sd > 0:
        hist_tail = list(x[-period:])
        out_s = np.empty(h, dtype=float)
        for s_i in range(h):
            v = fc[s_i] + hist_tail[s_i]
            out_s[s_i] = v
            hist_tail.append(v)
        fc = out_s

    return {"aic": aic, "aicc": aicc, "rmse": rmse, "mae": mae, "mean": fc.tolist()}


def _fit_smoothing_candidates(y: np.ndarray, period: int, h: int) -> list[dict[str, Any]]:
    n = len(y)
    cands: list[dict[str, Any]] = []

    def aicc_f(aic_v: float, k_p: int) -> float:
        return aic_v + (2.0 * k_p * (k_p + 1)) / max(1, n - k_p - 1)

    # 1. SES
    def ses_obj(p: np.ndarray) -> float:
        a = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, p[0]))))
        l = p[1]
        sse = 0.0
        for v in y:
            e = v - l; sse += e * e; l += a * e
        return sse

    r_ses = optimize.minimize(ses_obj, np.array([-0.8, float(np.mean(y[:10]))]), method="BFGS")
    a = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, r_ses.x[0])))); l = float(r_ses.x[1])
    res_s = np.empty(n)
    for t in range(n):
        res_s[t] = y[t] - l; l += a * res_s[t]
    sse = float(np.dot(res_s, res_s))
    aic_s = n * math.log(max(sse, 1e-300)) + 6.0
    cands.append({"name": "SES", "aicc": aicc_f(aic_s, 3), "aic": aic_s, "rmse": math.sqrt(sse / n), "mae": float(np.mean(np.abs(res_s))), "mean": [l] * h})

    # 2. Holt & 3. Holt Damped
    for damped, nm, k_p in [(False, "Holt", 5), (True, "Holt (Damped)", 6)]:
        def h_obj(p: np.ndarray) -> float:
            al = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, p[0]))))
            be = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, p[1]))))
            ph = 0.8 + 0.18 / (1.0 + math.exp(-max(-20.0, min(20.0, p[4])))) if damped else 1.0
            lv, tr = p[2], p[3]
            sse = 0.0
            for v in y:
                f = lv + ph * tr; e = v - f; sse += e * e
                nl = lv + al * e + (1.0 - al) * ph * tr
                tr = be * (nl - lv) + (1.0 - be) * ph * tr
                lv = nl
            return sse

        p0 = np.array([-0.8, -1.5, float(y[0]), float(y[1] - y[0])] + ([1.0] if damped else []))
        rh = optimize.minimize(h_obj, p0, method="BFGS")
        al = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, rh.x[0]))))
        be = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, rh.x[1]))))
        ph = 0.8 + 0.18 / (1.0 + math.exp(-max(-20.0, min(20.0, rh.x[4])))) if damped else 1.0
        lv, tr = float(rh.x[2]), float(rh.x[3])
        res_h = np.empty(n)
        for t in range(n):
            f = lv + ph * tr; res_h[t] = y[t] - f
            nl = lv + al * res_h[t] + (1.0 - al) * ph * tr
            tr = be * (nl - lv) + (1.0 - be) * ph * tr
            lv = nl
        sse = float(np.dot(res_h, res_h))
        aic_h = n * math.log(max(sse, 1e-300)) + 2.0 * k_p
        fc_h = []
        p_sum = 0.0
        for s_i in range(1, h + 1):
            p_sum += ph ** s_i
            fc_h.append(lv + p_sum * tr)
        cands.append({"name": nm, "aicc": aicc_f(aic_h, k_p), "aic": aic_h, "rmse": math.sqrt(sse / n), "mae": float(np.mean(np.abs(res_h))), "mean": fc_h})

    # 4. Holt-Winters (Additive)
    s_init = y[:period] - float(np.mean(y[:period]))
    l0_hw = float(np.mean(y[:period]))
    b0_hw = float(np.mean(y[period : 2 * period] - y[:period])) / period

    def hw_obj(p: np.ndarray) -> float:
        al = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, p[0]))))
        be = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, p[1]))))
        ga = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, p[2]))))
        lv, tr = l0_hw, b0_hw
        sv = s_init.tolist()
        sse = 0.0
        for t in range(n):
            f = lv + tr + sv[t]
            e = y[t] - f; sse += e * e
            nl = al * (y[t] - sv[t]) + (1.0 - al) * (lv + tr)
            tr = be * (nl - lv) + (1.0 - be) * tr
            sv.append(ga * (y[t] - nl) + (1.0 - ga) * sv[t])
            lv = nl
        return sse

    rhw = optimize.minimize(hw_obj, np.array([-0.8, -2.0, -1.0]), method="BFGS")
    al = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, rhw.x[0]))))
    be = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, rhw.x[1]))))
    ga = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, rhw.x[2]))))
    lv, tr = l0_hw, b0_hw
    sv = s_init.tolist()
    res_hw = np.empty(n)
    for t in range(n):
        f = lv + tr + sv[t]; res_hw[t] = y[t] - f
        nl = al * (y[t] - sv[t]) + (1.0 - al) * (lv + tr)
        tr = be * (nl - lv) + (1.0 - be) * tr
        sv.append(ga * (y[t] - nl) + (1.0 - ga) * sv[t])
        lv = nl
    sse = float(np.dot(res_hw, res_hw))
    aic_hw = n * math.log(max(sse, 1e-300)) + 2.0 * (period + 4)
    fc_hw = [lv + (s_i + 1) * tr + sv[n + (s_i % period)] for s_i in range(h)]
    cands.append({"name": "Holt-Winters (Additive)", "aicc": aicc_f(aic_hw, period + 4), "aic": aic_hw, "rmse": math.sqrt(sse / n), "mae": float(np.mean(np.abs(res_hw))), "mean": fc_hw})
    return cands


# ---------------------------------------------------------------------------
# Time series workloads
# ---------------------------------------------------------------------------
def run_ts_stl_arima(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    rows = conn.cursor().execute("SELECT y FROM timeseries_monthly ORDER BY t").fetchall()
    y = np.array([r[0] for r in rows], dtype=float)
    acf_vals = sample_acf(y, 24)
    trend, seasonal, _ = stl_decompose(y, 12, 7)
    arma = fit_arma11_ml(y, h=12)
    return 1, {
        "acf_head": acf_vals[:6].tolist(),
        "stl_seas_head": seasonal[:6].tolist(),
        "stl_trend_head": trend[:6].tolist(),
        "ar": arma["ar"],
        "ma": arma["ma"],
        "intercept": arma["intercept"],
        "loglik": arma["loglik"],
        "fc_head": arma["forecast"][:4],
    }


def run_ts_garch_11(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
    rows = conn.cursor().execute("SELECT ret FROM garch_returns ORDER BY t").fetchall()
    eps = np.array([r[0] for r in rows], dtype=float)
    eps2 = eps * eps
    v0 = float(np.mean(eps2))

    def unpack_eta(eta: np.ndarray) -> tuple[float, float, float]:
        e0 = max(-50.0, min(30.0, float(eta[0])))
        om = math.exp(e0)
        e1 = max(-40.0, min(40.0, float(eta[1])))
        e2 = max(-40.0, min(40.0, float(eta[2])))
        mx = max(0.0, e1, e2)
        denom = math.exp(-mx) + math.exp(e1 - mx) + math.exp(e2 - mx)
        return om, math.exp(e1 - mx) / denom, math.exp(e2 - mx) / denom

    def nll(eta: np.ndarray) -> float:
        om, a1, b1 = unpack_eta(eta)
        s2 = v0
        ll = 0.0
        ln2pi = math.log(2.0 * math.pi)
        for t in range(len(eps2)):
            e2_lag = v0 if t == 0 else float(eps2[t - 1])
            s2 = om + a1 * e2_lag + b1 * s2
            if s2 <= 1e-30:
                return 1e30
            ll -= 0.5 * (ln2pi + math.log(s2) + float(eps2[t]) / s2)
        return -ll

    def pack_eta(om: float, a1: float, b1: float) -> np.ndarray:
        rem = max(1e-6, 1.0 - a1 - b1)
        return np.array([math.log(om), math.log(a1 / rem), math.log(b1 / rem)], dtype=float)

    best_res = None
    for f_om, f_a, f_b in [(0.05, 0.05, 0.90), (0.15, 0.15, 0.70), (0.50, 0.10, 0.40), (0.10, 0.10, 0.80)]:
        cand = optimize.minimize(nll, pack_eta(f_om * v0, f_a, f_b), method="BFGS", options={"gtol": 1e-8, "maxiter": 1000})
        if best_res is None or cand.fun < best_res.fun:
            best_res = cand
    om, a1, b1 = unpack_eta(best_res.x)
    ll = -float(best_res.fun)
    s2_last = v0
    for t in range(len(eps2)):
        e2_lag = v0 if t == 0 else float(eps2[t - 1])
        s2_last = om + a1 * e2_lag + b1 * s2_last
    fc_var = []
    v_cur = om + a1 * float(eps2[-1]) + b1 * s2_last
    fc_var.append(v_cur)
    for _ in range(1, 10):
        v_cur = om + (a1 + b1) * v_cur
        fc_var.append(v_cur)
    return 1, {"omega": om, "alpha": a1, "beta": b1, "loglik": ll, "vol0": math.sqrt(fc_var[0])}
