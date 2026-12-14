"""C2. Cash-and-carry: spot largo + perpetuo corto mientras el funding promedio supera un umbral.

No tiene exposición direccional: gana el funding y la convergencia de la base, paga comisiones
de las dos patas. Máquina de estados diaria sobre BTC y ETH.
"""
from __future__ import annotations

import numpy as np

from .engine import SimResult, YEAR_DAYS
from .steps import StepPanel

SPOT_FEE, PERP_FEE, SLIP = 0.0010, 0.0005, 0.0001
NOTIONAL = 0.80          # el 20 % restante queda como margen del perpetuo corto


def cash_and_carry(perp: StepPanel, spot: StepPanel, symbols: list[str], thr_annual: float, k: int,
                   cost_mult: float = 1.0) -> SimResult:
    ip = [perp.sym.index(s) for s in symbols]
    isp = [spot.sym.index(s) for s in symbols]
    R = min(perp.px.shape[0], spot.px.shape[0])
    assert np.array_equal(perp.t[:R], spot.t[:R]), "los paneles spot y perp deben compartir la grilla"
    F = perp.F[:R][:, ip]
    cs = np.cumsum(np.nan_to_num(F), axis=0)
    avg = np.full(F.shape, np.nan)
    avg[k:] = (cs[k:] - cs[:-k]) / k * YEAR_DAYS                 # funding promedio anualizado, conocido en r
    per = NOTIONAL / len(symbols)
    side = (SPOT_FEE + PERP_FEE + 2 * SLIP) * cost_mult
    w = np.zeros(len(symbols))
    out = {key: np.zeros(R - 1) for key in ("ret", "gross", "funding", "cost", "turnover", "lev", "net", "npos")}
    for r in range(R - 1):
        ps, pp = spot.px[r, isp], perp.px[r, ip]
        ok = np.isfinite(ps) & np.isfinite(pp) & np.isfinite(spot.px[r + 1, isp]) & np.isfinite(perp.px[r + 1, ip])
        tgt = np.where(ok & np.isfinite(avg[r]) & (avg[r] > thr_annual), per, 0.0)
        d = tgt - w
        d = np.where(np.abs(d) < 0.02, 0.0, d)                   # no se re-ajusta por deriva chica
        c = float(np.sum(np.abs(d)) * side)
        w = w + d
        with np.errstate(all="ignore"):
            basis = np.where(ok, (spot.px[r + 1, isp] / ps - 1.0) - (perp.px[r + 1, ip] / pp - 1.0), 0.0)
        g = float(np.sum(w * basis))
        fnd = float(np.sum(w * perp.G[r, ip]))                   # el corto cobra funding positivo
        pr = g + fnd - c
        out["ret"][r], out["gross"][r], out["funding"][r], out["cost"][r] = pr, g, fnd, c
        out["turnover"][r] = float(np.sum(np.abs(d)))
        out["lev"][r], out["net"][r], out["npos"][r] = 2.0 * float(w.sum()), 0.0, int((w > 0).sum())
        w = w / max(1.0 + pr, 1e-9)
    return SimResult(perp.t[:R - 1], **out)
