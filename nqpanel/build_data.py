"""Genera los datos de referencia que el panel muestra al lado de lo operado: `nqpanel/data/*.json` (se commitean).

    python3 -m nqpanel.build_data           (desde la raíz del repo, con los datos restaurados: bash tools/cloud_setup.sh)

- reference.json: por módulo, lo que hizo en la investigación (set de campaña `ultra_d4` sobre NQ 2020-26 y `ultra_d4_mnq`
  sobre MNQ real 2024-26), en USD por operación y por contrato MNQ, con los costos del proyecto ($1,90 + 1 tick por lado);
- campaign.json: el experimento 18 (qué cuenta cobra antes con caja de $1.000 y las reglas de hoy), los tres casos por configuración;
- graph.json: el mapa de conocimiento armado con los documentos del repo (módulos, perfiles, firmas, experimentos, descartes);
- dayplan.json: lo que necesita el plan del día: por módulo, su ventana horaria, frecuencia, dirección y lotes en el set de campaña,
  la distribución del resultado diario y el calendario (FOMC, CPI, noticias) leído de `NQMaster.cs`.

El panel corre sin esto en la PC de NinjaTrader: solo lee los JSON ya generados.
"""
from __future__ import annotations

import json
import os
import pickle
import re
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


def _es(v, d: int = 0) -> str:
    """Número con formato de acá: 1.318 y 46,8."""
    return "—" if v is None else f"{float(v):,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def campaign() -> dict:
    """La campaña con las reglas y los precios de hoy: experimento 18 (el 12 usó los de antes de octubre de 2026)."""
    j = json.load(open(MINE / "exp18_new_rules.json"))
    keep = ("p22", "p44", "p66", "P_cobra_12m", "dias_med", "primer_cobro_med", "P_ruina", "neto_med", "neto_p10", "P_anio_neg", "evals_anio")
    C, V = j["candidatos"], j["veredicto"]
    lc = V.get("lucid_corte") or {}
    if V.get("texto") != "sin cambio":                       # la regla aprobó cambiar de firma
        chosen, confirmed = V["elegido"], bool((V.get("robustez_T2") or {}).get("confirma"))
    elif lc.get("cambia"):                                   # misma firma, otro corte de ganancia de la eval
        chosen, confirmed = lc["mejor_T1"], bool(lc.get("cumple_T2"))
    else:
        chosen, confirmed = V["base"], bool(V.get("base_cumple_T2"))
    tags = {"ftmo": "condicional", "ref": "reglas viejas"}
    cands = {}
    for k, c in C.items():
        if c["grupo"] == "fnext_adv":                        # la lectura adversa de FundedNext es una prueba de robustez, no una cuenta para elegir
            continue
        pr = [float(x) for x in c["precios"]["principal"]]
        cands[k] = {"plaza": c["plaza"], "preset": k == chosen, "fee": pr[0], "price": pr, "tag": tags.get(c["grupo"]),
                    "r": {cell: {m: (None if v.get(m) is None else round(float(v[m]), 1)) for m in keep} for cell, v in c["r"]["principal"].items()}}
    cf = V.get("confirmacion_T2") or {}
    notes = []
    if V.get("texto") == "sin cambio" and V.get("elegido") and V["elegido"] != V["base"]:
        notes.append(f"La que más rápido cobra con arranques 2020-22 es {V['elegido'].replace(' | ', ' · ')}; en 2023-26 cobra antes que la base "
                     f"({_es(cf.get('primaria'), 1)} % contra {_es(cf.get('primaria_base'), 1)} %) pero deja {_es(cf.get('neto'))} de neto mediano contra {_es(cf.get('neto_base'))}: "
                     "queda fuera del margen fijado de antemano y no se cambia de firma.")
    if lc.get("cambia"):
        notes.append(f"Dentro de Lucid Flex 25K, cortar el día de la eval al ganar el importe de la configuración elegida rinde igual o mejor que el corte anterior en los dos períodos "
                     f"({_es(lc['primaria_T1'], 1)} / {_es(lc['primaria_T2'], 1)} % contra {_es(lc['base_T1'], 1)} / {_es(lc['base_T2'], 1)} %): el preset Lucid25K usa ese corte.")
    notes.append("Las filas marcadas \"condicional\" son de una firma cuyas reglas por tamaño no están confirmadas: no se pueden elegir hasta verificarlas. "
                 "La fila \"reglas viejas\" es la cuenta como se vendía antes de octubre de 2026, para comparar.")
    return {"generated": date.today().isoformat(), "bankroll": j["B"], "paths": j["NB"], "horizon_days": 252, "experiment": 18, "experiment_node": "experimento:18_reglas_nuevas",
            "source": "research/mine/exp18_new_rules.py · regla pre-registrada en docs/PLAN_2026-12-12_exp18.md · informe en docs/experimentos/18_reglas_nuevas.md",
            "periods": {"T1": "arranques 2020-22 (elige)", "T2": "arranques 2023-26 (confirma)"},
            "edges": {"completo": "Edge completo", "menos_35": "Edge −35 %", "cero": "Edge cero"},
            "chosen": chosen, "base": V["base"], "confirmed": confirmed, "verdict": V.get("texto"), "notes": notes, "candidates": cands,
            "limits": ["Simulación, no resultados reales. La estrategia se diseñó conociendo 2020-26.",
                       "Precios relevados en diciembre de 2026, varios de páginas de terceros. Una plaza, una eval a la vez. No incluye el VPS ni costos de plataforma.",
                       "El tope de 10 micros de la 25K fondeada no está modelado: las 25K quedan levemente optimistas.",
                       "Las cuentas de 50K y las Pro del experimento 12 se midieron con los precios anteriores: están en docs/experimentos/12_cobro_rapido.md.",
                       "Confirmar precio y reglas en la firma antes de pagar."]}


def _hhmm(session_minute: float) -> str:
    """Minuto de sesión (0 = 18:00 de Nueva York) -> 'HH:MM' de Nueva York."""
    m = (int(round(float(session_minute))) + 1080) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def strategy_calendar(src: str | None = None) -> dict:
    """Las fechas que NQMaster.cs lleva adentro: días de FOMC (no opera), días de CPI (CPI09) y noticias con hora (bloqueo de 2 minutos)."""
    src = src if src is not None else (REPO / "NQMaster.cs").read_text(encoding="utf-8-sig")
    out = {}
    for key, name in (("fomc", "BuiltinFomc"), ("cpi", "BuiltinCpi"), ("news", "BuiltinNews")):
        m = re.search(r"private const string " + name + r"\s*=(.*?);", src, re.S)
        out[key] = sorted(set(re.findall(r"\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2})?", m.group(1)))) if m else []
    return out


def dayplan() -> dict:
    cwd = os.getcwd()
    os.chdir(MINE)
    sys.path.insert(0, str(MINE))
    try:
        from nt_compare import research_set
        X6, _ = research_set("ultra_d4")
        XR, _ = research_set("ultra_d4_mnq")
    finally:
        os.chdir(cwd)
    ndays = int(X6.date.nunique())
    setups = {}
    for mod, G in X6.groupby("mod"):
        t = G.tin.to_numpy(float)
        act = int(G.date.nunique())
        setups[str(mod)] = {"from": _hhmm(np.percentile(t, 5)), "mid": _hhmm(np.median(t)), "to": _hhmm(np.percentile(t, 95)),
                            "hold_min": int(round(float(np.median(G.tout.to_numpy(float) - t)))), "long": round(float((G.d > 0).mean()), 3),
                            "lots": round(float(np.median(G.w)), 2), "day_freq": round(act / ndays, 4), "per_active_day": round(len(G) / act, 2), "n": int(len(G))}
    daily = {}
    for k, X in (("IS", X6[X6.date < OOS_FROM]), ("C24", X6[X6.date >= OOS_FROM]), ("REAL", XR)):
        d = (X.u * X.w).groupby(X.date).sum().to_numpy()
        daily[k] = {"days": int(len(d)), "avg": round(float(d.mean()), 1), "p10": round(float(np.percentile(d, 10)), 0), "p50": round(float(np.median(d)), 0),
                    "p90": round(float(np.percentile(d, 90)), 0), "worst": round(float(d.min()), 0), "best": round(float(d.max()), 0), "win_days": round(float((d > 0).mean()), 4),
                    "trades": round(float(len(X) / len(d)), 2)}
    return {"generated": date.today().isoformat(),
            "source": "research/mine/nt_compare.research_set('ultra_d4'): set de campaña sobre NQ 2020-26, perfil Ultra. Calendario: constantes BuiltinFomc, BuiltinCpi y BuiltinNews de NQMaster.cs.",
            "days": ndays, "setups": setups, "daily": daily, "calendar": strategy_calendar(),
            "note": "Ventana = percentiles 5 y 95 de la hora de entrada. Frecuencia = días con al menos una operación del módulo sobre los días con operaciones. "
                    "Resultado diario por contrato MNQ, solo días con operaciones."}


def main() -> None:
    from .graph import build as build_graph
    DATA.mkdir(parents=True, exist_ok=True)
    ref = reference()
    camp = campaign()
    plan = dayplan()
    for name, obj in (("reference.json", ref), ("campaign.json", camp), ("dayplan.json", plan)):
        (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    g = build_graph(ref, camp)
    (DATA / "graph.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"reference.json: {len(ref['modules'])} módulos · campaign.json: {len(camp['candidates'])} configuraciones · "
          f"graph.json: {len(g['nodes'])} nodos, {len(g['edges'])} enlaces · dayplan.json: {len(plan['setups'])} setups, "
          f"{len(plan['calendar']['fomc'])} FOMC, {len(plan['calendar']['cpi'])} CPI")


if __name__ == "__main__":
    main()
