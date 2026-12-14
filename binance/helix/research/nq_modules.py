"""Anexo H del protocolo: NQMaster por módulo sobre el perpetuo del Nasdaq, con costos de Binance.

Elige módulos solo con 2020-23 y comprueba el conjunto elegido en 2024-26. La regla y los umbrales están
en research/PROTOCOLO.md y se escribieron antes de correr esto.

    python3 -m helix.research.nq_modules
Necesita los datos de NQ restaurados (bash tools/cloud_setup.sh).
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

from ..config import RESULTS_DIR
from .nq_on_qqq import MINE, MNQ_RT_USD, SCEN, _pf, load_trades

OOS_FROM = 20240101
COSTS = {"T05": SCEN["T05 taker 0,05%"], "T04": SCEN["T04 taker 0,04%"], "M0T4": SCEN["M0T4 maker+taker"]}
SELECT = {"min_trades": 60, "pf": 1.30, "pf_stress": 1.10}
ACCEPT = {"min_trades": 100, "pf": 1.20, "pf_stress": 1.10}
STRESS = 1.5
# Ronda 2, informativo: tarifa publicada para una cuenta regular (maker 0,02 % + taker 0,05 % + 0,5 pb en la punta taker).
# Se agregó después de ver el resultado, al comprobar que M0T4 supone una punta maker gratis que una cuenta regular no tiene.
REGULAR_MAKER_TAKER = 0.0002 + 0.0005 + 0.00005


def load_six() -> pd.DataFrame:
    """Set de seis años (`ultra_d4`) con precio de entrada y bruto como fracción del nocional."""
    cwd = os.getcwd()
    os.chdir(MINE)
    sys.path.insert(0, str(MINE))
    try:
        import core
        from nt_compare import research_set
        X, _ = research_set("ultra_d4")
        D = core.Data("nqdb.npz")
    finally:
        os.chdir(cwd)
    day_of = {int(d): i for i, d in enumerate(D.daydate)}
    fi = np.full(len(X), -1)
    for k, (date, tin) in enumerate(zip(X.date.to_numpy(), X.tin.to_numpy())):
        di = day_of.get(int(date))
        if di is None:
            continue
        s, e = int(D.ds[di]), int(D.de[di])
        a = int(np.searchsorted(D.sm[s:e + 1], int(tin)))
        if a <= e - s:
            fi[k] = s + a
    n0 = len(X)
    X = X[fi >= 0].copy()
    X["entry"] = D.o[fi[fi >= 0]]
    X["gross"] = (X.u.to_numpy() + MNQ_RT_USD) / (D.pv * X.entry.to_numpy())
    X.attrs["dropped"] = n0 - len(X)
    return X.sort_values(["date", "tin"]).reset_index(drop=True)


def _years(X: pd.DataFrame) -> float:
    d = pd.to_datetime(X.date.astype(str), format="%Y%m%d")
    return max((d.max() - d.min()).days / 365.25, 1e-9)


def _stats(g: np.ndarray, w: np.ndarray, c) -> dict:
    net = g - c
    return {"pf": _pf(net * w), "pf_estres": _pf((g - STRESS * c) * w), "win_rate": float(np.mean(net > 0)) if len(g) else 0.0,
            "neto_por_trade_pct": float(np.mean(net) * 100) if len(g) else 0.0}


def _mnq_cost(X: pd.DataFrame) -> np.ndarray:
    return MNQ_RT_USD / (2.0 * X.entry.to_numpy())


def module_table(X: pd.DataFrame) -> dict:
    out = {}
    for m, G in X.groupby("mod"):
        row = {}
        for per, P in (("IS", G[G.date < OOS_FROM]), ("OOS", G[G.date >= OOS_FROM])):
            g, w = P.gross.to_numpy(), P.w.to_numpy()
            row[per] = {"n": int(len(P)), "bruto_pct": float(g.mean() * 100) if len(P) else 0.0, "peso_medio": float(w.mean()) if len(P) else 0.0,
                        "MNQ": _stats(g, w, _mnq_cost(P)), **{k: _stats(g, w, c) for k, c in COSTS.items()}}
        out[m] = row
    return out


def select(table: dict, cost: str) -> list[str]:
    return sorted(m for m, r in table.items()
                  if r["IS"]["n"] >= SELECT["min_trades"] and r["IS"][cost]["pf"] >= SELECT["pf"] and r["IS"][cost]["pf_estres"] >= SELECT["pf_stress"])


def _max_weight(P: pd.DataFrame) -> float:
    """Peso máximo abierto a la vez (suma de w de los trades simultáneos)."""
    best = 0.0
    for _, G in P.groupby("date"):
        ev = sorted([(int(t), 1, float(w)) for t, w in zip(G.tin, G.w)] + [(int(t), 0, -float(w)) for t, w in zip(G.tout, G.w)])
        cur = 0.0
        for _t, _k, dw in ev:                                   # en el mismo minuto, primero las salidas
            cur += dw
            best = max(best, cur)
    return best


def set_metrics(P: pd.DataFrame, c: float | np.ndarray) -> dict:
    if not len(P):
        return {"n": 0}
    g, w = P.gross.to_numpy(), P.w.to_numpy()
    yrs = _years(P)
    net = (g - c) * w
    cum = np.cumsum(net)
    dd = float((cum - np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:]).min())
    by_year = {int(y): float(net[(P.date.to_numpy() // 10000) == y].sum() * 100) for y in sorted(set(P.date.to_numpy() // 10000))}
    month = pd.Series(net, index=P.date.to_numpy() // 100).groupby(level=0).sum()
    cases = {"completo": float(net.sum() / yrs * 100), "menos_35": float(((0.65 * g - c) * w).sum() / yrs * 100),
             "cero": float((-(c if np.isscalar(c) else c) * w).sum() / yrs * 100)}
    return {"n": int(len(P)), "anios": round(yrs, 2), "trades_por_anio": float(len(P) / yrs), **_stats(g, w, c),
            "anual_sobre_nocional_pct": float(net.sum() / yrs * 100), "maxdd_sobre_nocional_pct": dd * 100,
            "peor_mes_pct": float(month.min() * 100), "meses_positivos": float((month > 0).mean()),
            "peso_maximo_simultaneo": _max_weight(P), "por_anio_pct": by_year, "tres_casos_anual_pct": cases}


def mnq_usd(P: pd.DataFrame) -> dict:
    """Los mismos trades en dólares por contrato base de MNQ ($2 por punto, $2,90 ida y vuelta ya descontados en `u`)."""
    if not len(P):
        return {"n": 0}
    u, w = P.u.to_numpy(), P.w.to_numpy()
    yrs = _years(P)
    net = u * w
    cum = np.cumsum(net)
    dd = float((cum - np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:]).min())
    month = pd.Series(net, index=P.date.to_numpy() // 100).groupby(level=0).sum()
    day = pd.Series(net, index=P.date.to_numpy()).groupby(level=0).sum()
    gross = u + MNQ_RT_USD
    return {"n": int(len(P)), "anios": round(yrs, 2), "pf": _pf(net), "win_rate": float(np.mean(u > 0)),
            "usd_por_anio": float(net.sum() / yrs), "maxdd_usd": dd, "peor_mes_usd": float(month.min()), "peor_dia_usd": float(day.min()),
            "meses_positivos": float((month > 0).mean()), "peso_maximo_simultaneo": _max_weight(P),
            "por_anio_usd": {int(y): float(net[(P.date.to_numpy() // 10000) == y].sum()) for y in sorted(set(P.date.to_numpy() // 10000))},
            "tres_casos_usd_por_anio": {"completo": float(net.sum() / yrs), "menos_35": float(((0.65 * gross - MNQ_RT_USD) * w).sum() / yrs),
                                        "cero": float((-MNQ_RT_USD * w).sum() / yrs)}}


def run() -> dict:
    X = load_six()
    table = module_table(X)
    IS, OOS = X[X.date < OOS_FROM], X[X.date >= OOS_FROM]
    out: dict = {"trades": int(len(X)), "sin_precio": int(X.attrs.get("dropped", 0)), "desde": int(X.date.min()), "hasta": int(X.date.max()),
                 "is_hasta": int(IS.date.max()), "oos_desde": int(OOS.date.min()), "costos_rt_pct": {k: v * 100 for k, v in COSTS.items()},
                 "regla": {"eleccion_is": SELECT, "aceptacion_oos": ACCEPT, "estres": STRESS}, "por_modulo": table, "elecciones": {}}
    for cost, c in COSTS.items():
        picks = select(table, cost)
        Pi, Po = IS[IS["mod"].isin(picks)], OOS[OOS["mod"].isin(picks)]
        mi, mo = set_metrics(Pi, c), set_metrics(Po, c)
        checks = {}
        if picks:
            checks = {"1_trades": bool(mo["n"] >= ACCEPT["min_trades"]), "2_pf": bool(mo.get("pf", 0) >= ACCEPT["pf"]),
                      "3_pf_estres": bool(mo.get("pf_estres", 0) >= ACCEPT["pf_stress"]),
                      "4_cada_anio_positivo": bool(mo.get("por_anio_pct") and all(v > 0 for v in mo["por_anio_pct"].values()))}
        out["elecciones"][cost] = {"modulos": picks, "IS": mi, "OOS": mo, "checks": checks, "pasa": bool(picks) and all(checks.values()),
                                   "cuenta_como_validacion": cost == "T05"}
    out["todo_el_set"] = {per: {"MNQ": set_metrics(P, _mnq_cost(P)), **{k: set_metrics(P, c) for k, c in COSTS.items()}} for per, P in (("IS", IS), ("OOS", OOS))}
    out["mnq_usd_por_contrato_base"] = {"IS": mnq_usd(IS), "OOS": mnq_usd(OOS)}
    out["precio_medio"] = {"IS": float(IS.entry.mean()), "OOS": float(OOS.entry.mean())}
    pts = lambda P, c: float((c * P.entry).mean())
    out["puntos_nq"] = {per: {"bruto_medio": float((P.gross * P.entry).mean()), "costo_MNQ": MNQ_RT_USD / 2.0, **{k: pts(P, c) for k, c in COSTS.items()}}
                        for per, P in (("IS", IS), ("OOS", OOS))}
    m0 = out["elecciones"]["M0T4"]["modulos"]
    if m0:                                                      # ronda 2: no es validación
        out["ronda2_cuenta_regular"] = {"costo_rt_pct": REGULAR_MAKER_TAKER * 100, "modulos": m0,
                                        "IS": set_metrics(IS[IS["mod"].isin(m0)], REGULAR_MAKER_TAKER), "OOS": set_metrics(OOS[OOS["mod"].isin(m0)], REGULAR_MAKER_TAKER)}
    try:                                                        # tramo REAL: los trades sobre futuros MNQ 2024-26
        R = load_trades()
        out["mnq_real_2024_26"] = {"desde": int(R.date.min()), "hasta": int(R.date.max()), **mnq_usd(R)}
    except Exception as e:                                      # sin mnq_fut.npz se informa y se sigue
        out["mnq_real_2024_26"] = {"n": 0, "error": str(e)[:200]}
    return out


def main() -> int:
    out = run()
    (RESULTS_DIR / "nq_modules.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    print(f"trades {out['trades']} ({out['sin_precio']} sin precio)  {out['desde']} -> {out['hasta']}")
    print(f"{'módulo':9s} {'n IS':>5s} {'bruto%':>7s} {'PF mnq':>7s} {'PF T05':>7s} {'WR T05':>7s} {'PF M0T4':>8s} | {'n OOS':>5s} {'bruto%':>7s} {'PF mnq':>7s} {'PF T05':>7s} {'WR T05':>7s} {'PF M0T4':>8s}")
    for m, r in sorted(out["por_modulo"].items(), key=lambda kv: -kv[1]["IS"]["T05"]["pf"]):
        i, o = r["IS"], r["OOS"]
        print(f"{m:9s} {i['n']:5d} {i['bruto_pct']:7.3f} {i['MNQ']['pf']:7.2f} {i['T05']['pf']:7.2f} {i['T05']['win_rate']:7.1%} {i['M0T4']['pf']:8.2f} | "
              f"{o['n']:5d} {o['bruto_pct']:7.3f} {o['MNQ']['pf']:7.2f} {o['T05']['pf']:7.2f} {o['T05']['win_rate']:7.1%} {o['M0T4']['pf']:8.2f}")
    for cost, e in out["elecciones"].items():
        print(f"\n[{cost}] elegidos en IS: {e['modulos'] or 'ninguno'}  ->  {'PASA' if e['pasa'] else 'NO PASA'}  {e['checks']}")
        for per in ("IS", "OOS"):
            m = e[per]
            if m.get("n"):
                print(f"   {per}: n {m['n']} ({m['trades_por_anio']:.0f}/año)  PF {m['pf']:.2f}  estrés {m['pf_estres']:.2f}  WR {m['win_rate']:.1%}  "
                      f"anual {m['anual_sobre_nocional_pct']:+.1f}% del nocional  maxDD {m['maxdd_sobre_nocional_pct']:.1f}%  peso máx {m['peso_maximo_simultaneo']:.0f}  por año {m['por_anio_pct']}")
    for per in ("IS", "OOS"):
        t = out["todo_el_set"][per]
        print(f"\ntodo el set {per}: " + "  ".join(f"{k} PF {v['pf']:.2f} WR {v['win_rate']:.1%} anual {v['anual_sobre_nocional_pct']:+.0f}%" for k, v in t.items()))
        u = out["mnq_usd_por_contrato_base"][per]
        print(f"   MNQ por contrato base: {u['usd_por_anio']:+,.0f} USD/año  PF {u['pf']:.2f}  WR {u['win_rate']:.1%}  maxDD {u['maxdd_usd']:,.0f}  peor mes {u['peor_mes_usd']:,.0f}  "
              f"peor día {u['peor_dia_usd']:,.0f}  peso máx {u['peso_maximo_simultaneo']:.0f}  tres casos {{{', '.join(f'{k}: {v:+,.0f}' for k, v in u['tres_casos_usd_por_anio'].items())}}}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
