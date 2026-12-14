"""Familias de estrategias (no HFT). Todas devuelven pesos objetivo W[r, n] como fracción
del capital, calculados con columnas conocidas del StepPanel (C, QV, F), nunca con px.
"""
from __future__ import annotations

import numpy as np

from .engine import YEAR_DAYS
from .steps import StepPanel


def step_returns(C: np.ndarray) -> np.ndarray:
    r = np.full(C.shape, np.nan)
    with np.errstate(all="ignore"):
        r[1:] = C[1:] / C[:-1] - 1.0
    return r


def ewm_vol(ret: np.ndarray, span: int = 30, min_n: int = 20, steps_per_year: float = YEAR_DAYS) -> np.ndarray:
    """Volatilidad anualizada EWMA por activo, ignorando huecos. Usa datos hasta la fila r."""
    lam = 1.0 - 2.0 / (span + 1.0)
    var = np.zeros(ret.shape[1])
    cnt = np.zeros(ret.shape[1])
    out = np.full(ret.shape, np.nan)
    for r in range(ret.shape[0]):
        x = ret[r]
        ok = np.isfinite(x)
        x2 = np.where(ok, x * x, 0.0)
        first = ok & (cnt == 0)
        var = np.where(first, x2, np.where(ok, lam * var + (1.0 - lam) * x2, var))
        cnt += ok
        out[r] = np.where(cnt >= min_n, np.sqrt(var * steps_per_year), np.nan)
    return out


def scale_portfolio(W: np.ndarray, ret: np.ndarray, target_vol: float = 0.20, lev_cap: float = 2.0,
                    wmax: float = 0.25, win: int = 60, steps_per_year: float = YEAR_DAYS) -> np.ndarray:
    """Lleva cada fila al objetivo de volatilidad ex-ante (retornos de los últimos `win` pasos
    con los pesos de hoy), con tope de apalancamiento bruto y de peso por activo."""
    out = np.zeros(W.shape)
    R0 = np.nan_to_num(ret)
    for r in range(W.shape[0]):
        w = np.nan_to_num(W[r])
        g = np.abs(w).sum()
        if g <= 0.0 or r < 20:
            continue
        w = w / g
        hist = R0[max(0, r - win + 1): r + 1]
        act = w != 0.0
        sd = float(np.std(hist[:, act] @ w[act], ddof=1)) * np.sqrt(steps_per_year)
        k = target_vol / sd if sd > 1e-9 else 0.0
        w = np.clip(w * min(k, lev_cap), -wmax, wmax)
        out[r] = w
    return out


def _legs_neutral(score: np.ndarray) -> np.ndarray:
    """Normaliza largos a +0,5 y cortos a −0,5 (neutral en dólares)."""
    pos, neg = np.clip(score, 0, None), np.clip(-score, 0, None)
    sp_, sn = pos.sum(axis=1, keepdims=True), neg.sum(axis=1, keepdims=True)
    with np.errstate(all="ignore"):
        w = np.where(sp_ > 0, 0.5 * pos / sp_, 0.0) - np.where(sn > 0, 0.5 * neg / sn, 0.0)
    both = (sp_ > 0) & (sn > 0)
    return np.where(both, w, 0.0)


def tsmom(sp: StepPanel, U: np.ndarray, lookbacks: tuple, long_only: bool = False, **kw) -> np.ndarray:
    """A. Tendencia: signo del retorno pasado promediado sobre varias ventanas, peso 1/vol."""
    C = sp.C
    ret = step_returns(C)
    vol = ewm_vol(ret)
    sig = np.zeros(C.shape)
    ok = np.ones(C.shape, dtype=bool)
    for L in lookbacks:
        m = np.full(C.shape, np.nan)
        with np.errstate(all="ignore"):
            m[L:] = C[L:] / C[:-L] - 1.0
        ok &= np.isfinite(m)
        sig += np.sign(np.nan_to_num(m))
    sig /= len(lookbacks)
    if long_only:
        sig = np.clip(sig, 0.0, None)
    with np.errstate(all="ignore"):
        raw = np.where(U & ok & np.isfinite(vol) & (vol > 0), sig / vol, 0.0)
    return scale_portfolio(raw, ret, **kw)


def _xs(sp: StepPanel, U: np.ndarray, feat: np.ndarray, sign: float, **kw) -> np.ndarray:
    ret = step_returns(sp.C)
    vol = ewm_vol(ret)
    ok = U & np.isfinite(feat) & np.isfinite(vol) & (vol > 0)
    score = np.zeros(feat.shape)
    for r in range(feat.shape[0]):
        i = np.flatnonzero(ok[r])
        if len(i) < 6:
            continue
        rk = np.argsort(np.argsort(feat[r, i], kind="stable"), kind="stable") / (len(i) - 1.0) - 0.5
        score[r, i] = sign * rk / vol[r, i]
    return scale_portfolio(_legs_neutral(score), ret, **kw)


def xs_momentum(sp: StepPanel, U: np.ndarray, k: int, reversal: bool = False, **kw) -> np.ndarray:
    """B. Sección cruzada: ranking por retorno de k pasos; momentum (+) o reversión (−)."""
    C = sp.C
    f = np.full(C.shape, np.nan)
    with np.errstate(all="ignore"):
        f[k:] = C[k:] / C[:-k] - 1.0
    return _xs(sp, U, f, -1.0 if reversal else 1.0, **kw)


def xs_funding(sp: StepPanel, U: np.ndarray, k: int, **kw) -> np.ndarray:
    """C1. Carry: corto los perpetuos de funding alto, largo los de funding bajo."""
    F = sp.F
    f = np.full(F.shape, np.nan)
    cs = np.cumsum(np.nan_to_num(F), axis=0)
    cnt = np.cumsum(np.isfinite(F), axis=0)
    f[k:] = (cs[k:] - cs[:-k]) / k
    f[k:][(cnt[k:] - cnt[:-k]) < k] = np.nan
    return _xs(sp, U, f, -1.0, **kw)
