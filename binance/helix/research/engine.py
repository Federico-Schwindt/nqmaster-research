"""Motor de backtest de portafolio, paso a paso (máquina de estados).

En cada paso r: (1) se lleva la cartera a los pesos objetivo W[r] al precio px[r] pagando
comisión y slippage sobre lo que se opera, (2) se mantiene hasta px[r+1] cobrando o pagando
funding sobre el nocional vigente, (3) los pesos derivan con el precio. Un símbolo que deja
de cotizar se liquida al último precio conocido. No hay fills dentro de la vela.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .steps import StepPanel

YEAR_DAYS = 365.0


@dataclass
class CostModel:
    fee: float = 0.0005                                  # taker USDⓈ-M VIP 0, por lado
    slip_bps: tuple = (1.0, 2.0, 4.0, 8.0)               # por ranking de liquidez
    slip_rank: tuple = (2, 10, 30)
    mult: float = 1.0                                    # 2.0 = estrés

    def per_side(self, liq_rank: np.ndarray) -> np.ndarray:
        s = np.full(liq_rank.shape, self.slip_bps[-1])
        for bps, lim in zip(self.slip_bps[::-1][1:], self.slip_rank[::-1]):
            s = np.where(liq_rank <= lim, bps, s)
        return (self.fee + s * 1e-4) * self.mult


@dataclass
class SimResult:
    t: np.ndarray                 # [R-1] ms al inicio de cada período
    ret: np.ndarray               # retorno neto del período
    gross: np.ndarray             # retorno bruto (precio)
    funding: np.ndarray           # funding (positivo = cobrado)
    cost: np.ndarray              # comisión + slippage
    turnover: np.ndarray          # suma de |Δpeso|
    lev: np.ndarray               # apalancamiento bruto mantenido
    net: np.ndarray               # exposición neta mantenida
    npos: np.ndarray
    weights: np.ndarray | None = None
    meta: dict = field(default_factory=dict)

    def equity(self) -> np.ndarray:
        return np.cumprod(1.0 + self.ret)


def simulate(sp: StepPanel, W: np.ndarray, liq_rank: np.ndarray, cost: CostModel | None = None,
             band: float = 0.0, keep_weights: bool = False, stop: float = 0.0, stop_exit=None,
             stop_slip_mult: float = 4.0) -> SimResult:
    """`stop` > 0 activa el stop de catástrofe por posición (anexo G): si el movimiento en contra desde el
    rebalanceo llega a `stop`, la posición sale al precio que devuelve `stop_exit(r, i, stop, es_corto)`."""
    cost = cost or CostModel()
    R, N = W.shape
    side = cost.per_side(liq_rank)
    w = np.zeros(N)
    out = {k: np.zeros(R - 1) for k in ("ret", "gross", "funding", "cost", "turnover", "lev", "net", "npos")}
    WW = np.zeros((R - 1, N)) if keep_weights else None
    px, last, G = sp.px, sp.last, sp.G
    stops: list[tuple] = []
    for r in range(R - 1):
        tradable = np.isfinite(px[r])
        tgt = np.where(tradable, np.nan_to_num(W[r]), 0.0)
        d = tgt - w
        if band > 0.0:
            small = (np.abs(d) < band) & (tgt != 0.0)      # los cierres totales siempre se ejecutan
            d = np.where(small, 0.0, d)
        d = np.where(tradable, d, 0.0)
        c = float(np.sum(np.abs(d) * np.nan_to_num(side[r], nan=cost.fee * cost.mult)))
        w = w + d
        held = w != 0.0
        nxt = px[r + 1]
        dead = held & ~np.isfinite(nxt)
        exitp = np.where(np.isfinite(nxt), nxt, last[r + 1])
        with np.errstate(all="ignore"):
            ret = np.where(held, exitp / px[r] - 1.0, 0.0)
        ret = np.nan_to_num(ret)
        c_stop, out_i = 0.0, []
        if stop > 0.0:
            with np.errstate(all="ignore"):
                adv = np.where(w < 0, sp.Hi[r + 1] / px[r] - 1.0, np.where(w > 0, 1.0 - sp.Lo[r + 1] / px[r], 0.0))
            for i in np.flatnonzero(held & ~dead & np.isfinite(adv) & (adv >= stop)):
                pe = stop_exit(r, int(i), stop, bool(w[i] < 0))
                if pe is None:
                    continue
                ret[i] = pe / px[r, i] - 1.0
                slip = float(np.nan_to_num(side[r, i], nan=cost.fee * cost.mult)) - cost.fee * cost.mult
                c_stop += abs(w[i] * (1.0 + ret[i])) * (cost.fee * cost.mult + stop_slip_mult * slip)
                out_i.append(int(i))
                stops.append((int(sp.t[r]), int(i), float(w[i]), float(ret[i])))
        c += c_stop
        g = float(np.sum(w * ret))
        fnd = -float(np.sum(w * G[r]))
        if dead.any():                                    # liquidación del delistado: paga la salida
            c += float(np.sum(np.abs(w[dead] * (1.0 + ret[dead])) * np.nan_to_num(side[r][dead], nan=cost.fee)))
        pr = g + fnd - c
        out["ret"][r], out["gross"][r], out["funding"][r], out["cost"][r] = pr, g, fnd, c
        out["turnover"][r] = float(np.sum(np.abs(d)))
        out["lev"][r], out["net"][r], out["npos"][r] = float(np.sum(np.abs(w))), float(np.sum(w)), int(held.sum())
        if keep_weights:
            WW[r] = w
        w = w * (1.0 + ret) / max(1.0 + pr, 1e-9)
        w[dead] = 0.0
        if out_i:
            w[out_i] = 0.0
        if 1.0 + pr <= 0.0:                               # cuenta en cero: se detiene
            for k in out:
                out[k][r + 1:] = 0.0
            break
    return SimResult(sp.t[:-1], weights=WW, meta={"stops": stops}, **out)


def metrics(res: SimResult, r0: int = 0, r1: int | None = None, steps_per_year: float = YEAR_DAYS) -> dict:
    """Métricas netas sobre [r0, r1)."""
    sl = slice(r0, r1)
    x = res.ret[sl]
    n = len(x)
    if n < 5:
        return {"n": n}
    eq = np.cumprod(1.0 + x)
    years = n / steps_per_year
    mu, sd = float(np.mean(x)), float(np.std(x, ddof=1))
    dd = eq / np.maximum.accumulate(np.concatenate([[1.0], eq]))[1:] - 1.0
    dn = x[x < 0]
    pos, neg = float(x[x > 0].sum()), float(-x[x < 0].sum())
    t = res.t[sl]
    month = (t // 86_400_000).astype("datetime64[D]").astype("datetime64[M]")
    um = np.unique(month)
    mret = np.array([np.prod(1.0 + x[month == m]) - 1.0 for m in um])
    return {
        "n": n,
        "years": round(years, 2),
        "total": float(eq[-1] - 1.0),
        "cagr": float(eq[-1] ** (1.0 / years) - 1.0) if eq[-1] > 0 else -1.0,
        "vol": sd * np.sqrt(steps_per_year),
        "sharpe": mu / sd * np.sqrt(steps_per_year) if sd > 0 else 0.0,
        "sortino": mu / (np.sqrt(np.mean(dn ** 2)) if len(dn) else np.nan) * np.sqrt(steps_per_year),
        "maxdd": float(dd.min()),
        "calmar": float((eq[-1] ** (1.0 / years) - 1.0) / abs(dd.min())) if dd.min() < 0 and eq[-1] > 0 else 0.0,
        "pf": pos / neg if neg > 0 else float("inf"),
        "win_days": float(np.mean(x > 0)),
        "win_months": float(np.mean(mret > 0)),
        "worst_day": float(x.min()),
        "worst_month": float(mret.min()),
        "best_month": float(mret.max()),
        "gross_yr": float(np.sum(res.gross[sl]) / years),
        "funding_yr": float(np.sum(res.funding[sl]) / years),
        "cost_yr": float(np.sum(res.cost[sl]) / years),
        "turnover_yr": float(np.sum(res.turnover[sl]) / years),
        "lev_avg": float(np.mean(res.lev[sl])),
        "lev_max": float(np.max(res.lev[sl])),
        "net_avg": float(np.mean(res.net[sl])),
        "npos_avg": float(np.mean(res.npos[sl])),
    }
