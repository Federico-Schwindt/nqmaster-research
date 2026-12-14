"""D. Capa de machine learning: ranking de sección cruzada con gradient boosting walk-forward.

Reglas anti-sobreajuste, todas en el código:
- Las características de la fila r usan solo columnas conocidas en r (C, Hi, Lo, QV, F).
- El objetivo de la fila r mira px[r+h]; una fila entra al entrenamiento recién cuando ese
  futuro ya pasó (purga = horizonte).
- Se reentrena cada `retrain` pasos con todo el pasado disponible y se predice solo hacia adelante.
- Control nulo: mismo pipeline con el objetivo mezclado dentro de cada fecha.
"""
from __future__ import annotations

import warnings

import numpy as np

from .steps import StepPanel
from .strategies import _legs_neutral, ewm_vol, scale_portfolio, step_returns

FEATURES = [
    "ret_1", "ret_3", "ret_7", "ret_14", "ret_30", "ret_60",
    "vol_30", "vol_ratio_7_30", "range_pos_20", "dist_high_60",
    "fund_1", "fund_7", "fund_30", "relvol_1", "relvol_7", "liq_rank",
    "ret_7_vs_btc", "ret_30_vs_btc", "beta_btc_60",
    "xs_ret_7", "xs_ret_30", "xs_fund_7", "xs_vol_30",
    "mkt_ret_30", "mkt_breadth_30", "mkt_fund_7",
]


def _lag_ret(C: np.ndarray, k: int) -> np.ndarray:
    out = np.full(C.shape, np.nan)
    with np.errstate(all="ignore"):
        out[k:] = C[k:] / C[:-k] - 1.0
    return out


def _roll(a: np.ndarray, k: int, fn) -> np.ndarray:
    out = np.full(a.shape, np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for r in range(k - 1, a.shape[0]):
            out[r] = fn(a[r - k + 1: r + 1], axis=0)
    return out


def _xs_rank(a: np.ndarray, U: np.ndarray) -> np.ndarray:
    out = np.full(a.shape, np.nan)
    ok = U & np.isfinite(a)
    for r in range(a.shape[0]):
        i = np.flatnonzero(ok[r])
        if len(i) >= 4:
            out[r, i] = np.argsort(np.argsort(a[r, i], kind="stable"), kind="stable") / (len(i) - 1.0) - 0.5
    return out


def build_features(sp: StepPanel, U: np.ndarray, liq_rank: np.ndarray) -> np.ndarray:
    """Tensor [R, N, K] con las características de FEATURES."""
    C = sp.C
    ret = step_returns(C)
    f: dict[str, np.ndarray] = {}
    for k in (1, 3, 7, 14, 30, 60):
        f[f"ret_{k}"] = _lag_ret(C, k)
    v30, v7 = ewm_vol(ret, 30), ewm_vol(ret, 7, min_n=5)
    f["vol_30"] = v30
    with np.errstate(all="ignore"):
        f["vol_ratio_7_30"] = v7 / v30
        hi20, lo20 = _roll(sp.Hi, 20, np.nanmax), _roll(sp.Lo, 20, np.nanmin)
        f["range_pos_20"] = (C - lo20) / (hi20 - lo20)
        f["dist_high_60"] = C / _roll(sp.Hi, 60, np.nanmax) - 1.0
        F0 = sp.F
        f["fund_1"] = F0
        f["fund_7"] = _roll(F0, 7, np.nanmean)
        f["fund_30"] = _roll(F0, 30, np.nanmean)
        med30 = _roll(sp.QV, 30, np.nanmedian)
        f["relvol_1"] = np.log(sp.QV / med30)
        f["relvol_7"] = np.log(_roll(sp.QV, 7, np.nanmean) / med30)
    f["liq_rank"] = np.log(np.clip(liq_rank, 1, 500))
    btc = sp.sym.index("BTCUSDT")
    f["ret_7_vs_btc"] = f["ret_7"] - f["ret_7"][:, [btc]]
    f["ret_30_vs_btc"] = f["ret_30"] - f["ret_30"][:, [btc]]
    rb = np.nan_to_num(ret[:, btc])
    R0 = np.nan_to_num(ret)
    beta = np.full(C.shape, np.nan)
    for r in range(59, C.shape[0]):
        b = rb[r - 59: r + 1]
        vb = float(b @ b)
        if vb > 0:
            beta[r] = (R0[r - 59: r + 1].T @ b) / vb
    f["beta_btc_60"] = beta
    for name, src in (("xs_ret_7", "ret_7"), ("xs_ret_30", "ret_30"), ("xs_fund_7", "fund_7"), ("xs_vol_30", "vol_30")):
        f[name] = _xs_rank(f[src], U)
    ones = np.ones(C.shape)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f["mkt_ret_30"] = ones * f["ret_30"][:, [btc]]
        f["mkt_breadth_30"] = ones * np.nanmean(np.where(U, f["ret_30"] > 0, np.nan), axis=1, keepdims=True)
        f["mkt_fund_7"] = ones * np.nanmean(np.where(U, f["fund_7"], np.nan), axis=1, keepdims=True)
    X = np.stack([f[k] for k in FEATURES], axis=2)
    X[~np.isfinite(X)] = np.nan
    return X


def build_target(sp: StepPanel, U: np.ndarray, h: int) -> np.ndarray:
    """Ranking en [-0,5, 0,5] del retorno futuro de h pasos (ejecución a ejecución) dentro del universo."""
    fwd = np.full(sp.px.shape, np.nan)
    with np.errstate(all="ignore"):
        fwd[:-h] = sp.px[h:] / sp.px[:-h] - 1.0
    return _xs_rank(fwd, U)


def _model(seed: int):
    from sklearn.ensemble import HistGradientBoostingRegressor
    return HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=100,
                                         l2_regularization=1.0, early_stopping=False, random_state=seed)


def walk_forward(sp: StepPanel, U: np.ndarray, X: np.ndarray, h: int, retrain: int = 30, min_train: int = 365,
                 null: bool = False, seed: int = 7, start: int = 0, end: int | None = None) -> tuple[np.ndarray, dict]:
    """Predicciones fuera de muestra [R, N] y diagnóstico (IC por fecha, importancias)."""
    R, N = sp.px.shape
    end = R if end is None else end
    y = build_target(sp, U, h)
    if null:
        rng = np.random.default_rng(seed)
        for r in range(R):
            i = np.flatnonzero(np.isfinite(y[r]))
            if len(i) > 1:
                y[r, i] = y[r, rng.permutation(i)]
    pred = np.full((R, N), np.nan)
    first = int(np.argmax(U.any(axis=1))) + min_train
    model, fits, last_train = None, 0, None
    for r0 in range(max(first, start), end, retrain):
        tr = slice(0, r0 - h + 1)                       # filas cuyo objetivo ya se conoce en r0
        m = U[tr] & np.isfinite(y[tr])
        if m.sum() < 2000:
            continue
        model = _model(seed).fit(X[tr][m], y[tr][m])
        fits += 1
        last_train = (tr, m)
        te = slice(r0, min(r0 + retrain, end))
        mt = U[te]
        if mt.any():
            p = np.full(mt.shape, np.nan)
            p[mt] = model.predict(X[te][mt])
            pred[te] = p
    ic = np.full(R, np.nan)
    for r in range(R):
        i = np.flatnonzero(np.isfinite(pred[r]) & np.isfinite(y[r]))
        if len(i) >= 8:
            a = np.argsort(np.argsort(pred[r, i])).astype(float)
            ic[r] = np.corrcoef(a, y[r, i])[0, 1]
    info = {"fits": fits, "ic": ic, "model": model, "last_train": last_train, "y": y}
    return pred, info


def permutation_importance(model, X: np.ndarray, y: np.ndarray, seed: int = 7, max_rows: int = 40000) -> dict[str, float]:
    """Caída del IC de rango al mezclar cada característica (sobre la última ventana de entrenamiento)."""
    rng = np.random.default_rng(seed)
    if len(y) > max_rows:
        i = rng.choice(len(y), max_rows, replace=False)
        X, y = X[i], y[i]
    rk = lambda a: np.argsort(np.argsort(a)).astype(float)
    base = np.corrcoef(rk(model.predict(X)), y)[0, 1]
    out = {}
    for k, name in enumerate(FEATURES):
        Xp = X.copy()
        Xp[:, k] = Xp[rng.permutation(len(y)), k]
        out[name] = float(base - np.corrcoef(rk(model.predict(Xp)), y)[0, 1])
    return out


def ml_weights(sp: StepPanel, U: np.ndarray, pred: np.ndarray, h: int, **kw) -> np.ndarray:
    """Pesos neutrales: largo lo mejor rankeado, corto lo peor, 1/vol; promedia h días de señales."""
    ret = step_returns(sp.C)
    vol = ewm_vol(ret)
    ok = U & np.isfinite(pred) & np.isfinite(vol) & (vol > 0)
    score = np.zeros(pred.shape)
    for r in range(pred.shape[0]):
        i = np.flatnonzero(ok[r])
        if len(i) < 6:
            continue
        rk = np.argsort(np.argsort(pred[r, i], kind="stable"), kind="stable") / (len(i) - 1.0) - 0.5
        score[r, i] = rk / vol[r, i]
    w = _legs_neutral(score)
    if h > 1:
        acc = np.zeros(w.shape)
        for j in range(h):
            acc[j:] += w[: w.shape[0] - j]
        w = acc / h
    return scale_portfolio(w, ret, **kw)
