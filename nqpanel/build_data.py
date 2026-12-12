"""Genera los datos de referencia que el panel muestra al lado de lo operado: `nqpanel/data/*.json` (se commitean).

    python3 -m nqpanel.build_data           (desde la raíz del repo, con los datos restaurados: bash tools/cloud_setup.sh)

- reference.json: por módulo, lo que hizo en la investigación (set de campaña `ultra_d4` sobre NQ 2020-26 y `ultra_d4_mnq`
  sobre MNQ real 2024-26), en USD por operación y por contrato MNQ, con los costos del proyecto ($1,90 + 1 tick por lado);
- campaign.json: el experimento 12 (qué plaza cobra antes con caja de $1.000), los tres casos por configuración;
- graph.json: el mapa de conocimiento armado con los documentos del repo (módulos, perfiles, firmas, experimentos, descartes).

El panel corre sin esto en la PC de NinjaTrader: solo lee los JSON ya generados.
"""
from __future__ import annotations

import json
import os
import pickle
import sys
from datetime import date

import numpy as np

from .config import DATA, REPO

MINE = REPO / "research" / "mine"
OOS_FROM = 20240101


def _stats(u: np.ndarray, w: np.ndarray, dates: np.ndarray) -> dict | None:
    n = len(u)
    if n == 0:
        return None
    x = u * w
    gp, gl = float(x[x > 0].sum()), float(-x[x < 0].sum())
    years = max(1e-9, (len(np.unique(dates // 10000 * 100 + (dates // 100) % 100))) / 12.0)        # meses con operaciones / 12
    return {"n": int(n), "wr": round(float((u > 0).mean()), 4), "avg": round(float(u.mean()), 2), "sd": round(float(u.std(ddof=1)) if n > 1 else 0.0, 2),
            "pf": round(gp / gl, 3) if gl > 0 else None, "per_year": round(n / years, 1), "w": round(float(np.median(w)), 2),
            "avg_win": round(float(u[u > 0].mean()), 2) if (u > 0).any() else None, "avg_loss": round(float(u[u <= 0].mean()), 2) if (u <= 0).any() else None}


def _set_total(X, days: int) -> dict:
    u, w = X.u.to_numpy(), X.w.to_numpy()
    x = u * w
    daily = X.assign(x=x).groupby("date").x.sum()
    cum = daily.cumsum().to_numpy()
    dd = float((np.maximum.accumulate(np.maximum(cum, 0)) - cum).max()) if len(cum) else 0.0
    gp, gl = float(x[x > 0].sum()), float(-x[x < 0].sum())
    return {"n": int(len(X)), "wr": round(float((u > 0).mean()), 4), "pf": round(gp / gl, 3), "usd_per_trade": round(float(x.mean()), 2),
            "usd_per_day": round(float(x.sum() / days), 2), "trades_per_day": round(len(X) / days, 2), "max_dd": round(dd, 0),
            "days": int(days), "win_days": round(float((daily > 0).mean()), 4)}


def reference() -> dict:
    cwd = os.getcwd()
    os.chdir(MINE)
    sys.path.insert(0, str(MINE))
    try:
        from nt_compare import research_set
        X6, _ = research_set("ultra_d4")
        XR, _ = research_set("ultra_d4_mnq")
        T = pickle.load(open("robust_trades.pkl", "rb"))
    finally:
        os.chdir(cwd)
    sets = {"IS": X6[X6.date < OOS_FROM], "C24": X6[X6.date >= OOS_FROM], "REAL": XR}
    label = {"IS": "NQ 2020-23 (donde se eligió todo)", "C24": "NQ 2024-26", "REAL": "MNQ real 2024-26"}
    out = {"generated": date.today().isoformat(), "unit": "USD por operación y por contrato MNQ, neto de $1,90 de comisión y 1 tick por lado",
           "source": "research/mine/nt_compare.research_set: ultra_d4 (NQ 2020-26) y ultra_d4_mnq (MNQ real 2024-26). Perfil Ultra.",
           "sets": {}, "modules": {}, "total": {}, "profiles": {}}
    for k, X in sets.items():
        days = int(np.busday_count(f"{str(X.date.min())[:4]}-{str(X.date.min())[4:6]}-{str(X.date.min())[6:]}",
                                   f"{str(X.date.max())[:4]}-{str(X.date.max())[4:6]}-{str(X.date.max())[6:]}")) + 1
        out["sets"][k] = {"label": label[k], "from": int(X.date.min()), "to": int(X.date.max()), "days": days}
        out["total"][k] = _set_total(X, days)
        for mod, G in X.groupby("mod"):
            st = _stats(G.u.to_numpy(), G.w.to_numpy(), G.date.to_numpy())
            if st:
                out["modules"].setdefault(str(mod), {})[k] = st
    # perfiles: mismo cálculo sobre el set por perfil (reglas de principios de octubre de 2026, 1 contrato)
    for prof in ("Ultra", "WR70Plus"):
        out["profiles"][prof] = {}
        for k in ("IS", "C24", "REAL"):
            F, days = T[prof][k]
            out["profiles"][prof][k] = _set_total(F, len(days))
    out["profiles"]["_source"] = ("research/mine/robust_trades.pkl: set por perfil con las reglas de principios de octubre de 2026, 1 contrato. "
                                  "Sirve para comparar perfiles entre sí, no contra el set de campaña.")
    return out


def campaign() -> dict:
    j = json.load(open(MINE / "exp12_fast_payout.json"))
    keep = ("p22", "p44", "p66", "P_cobra_12m", "dias_med", "primer_cobro_med", "P_ruina", "neto_med", "neto_p10", "P_anio_neg", "evals_anio")
    cands = {}
    for k, c in j["candidatos"].items():
        if c["grupo"] != 1:
            continue
        cands[k] = {"plaza": c["plaza"], "preset": c["preset"], "fee": c["fee"],
                    "r": {cell: {m: (None if v.get(m) is None else round(float(v[m]), 1)) for m in keep} for cell, v in c["r"].items()}}
    v = j["veredicto"]["grupo1"]
    return {"generated": date.today().isoformat(), "bankroll": j["B"], "paths": j["NB"], "horizon_days": 252,
            "source": "research/mine/exp12_fast_payout.py · regla pre-registrada en docs/PLAN_2026-12-12_exp12.md · informe en docs/experimentos/12_cobro_rapido.md",
            "periods": {"T1": "arranques 2020-22 (elige)", "T2": "arranques 2023-26 (confirma)"},
            "edges": {"completo": "Edge completo", "menos_35": "Edge −35 %", "cero": "Edge cero"},
            "chosen": v.get("elegido"), "base": v.get("base"), "confirmed": bool(v.get("confirma")), "candidates": cands,
            "limits": ["Simulación, no resultados reales. La estrategia se diseñó conociendo 2020-26.",
                       "Precio de lista, una plaza, una eval a la vez. No incluye el VPS ni costos de plataforma.",
                       "El tope de 10 micros de la 25K fondeada no está modelado: las 25K quedan levemente optimistas.",
                       "Confirmar precio y reglas en la firma antes de pagar."]}


def main() -> None:
    from .graph import build as build_graph
    DATA.mkdir(parents=True, exist_ok=True)
    ref = reference()
    camp = campaign()
    for name, obj in (("reference.json", ref), ("campaign.json", camp)):
        (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    g = build_graph(ref, camp)
    (DATA / "graph.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"reference.json: {len(ref['modules'])} módulos · campaign.json: {len(camp['candidates'])} configuraciones · "
          f"graph.json: {len(g['nodes'])} nodos, {len(g['edges'])} enlaces")


if __name__ == "__main__":
    main()
