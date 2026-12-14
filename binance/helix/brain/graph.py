"""Grafo de conocimiento: lo que el sistema sabe, de dónde lo sacó y qué decide con eso.

Se reconstruye a partir de datos reales del store (investigación, modelos, mangas, posiciones).
Las lecciones "de investigación" se redactan con los números medidos; las del supervisor las
agrega `supervisor.apply`. Nada de esto es decorativo: cada nodo trae en `data` la evidencia.
"""
from __future__ import annotations

import json

from .. import settings as ST
from ..store import Store

FAMILIES = {
    "A": "A · Tendencia (TSMOM)",
    "B": "B · Momentum de sección cruzada",
    "C1": "C1 · Carry de funding (perps)",
    "C2": "C2 · Cash-and-carry",
    "D": "D · ML de sección cruzada",
}
FEATURE_GROUPS = {"ret": "retornos", "vol": "volatilidad", "fund": "funding", "relvol": "volumen", "liq": "liquidez",
                  "beta": "beta", "xs": "ranking cruzado", "mkt": "mercado", "range": "rango", "dist": "rango"}


def _pct(v, nd=1):
    return "s/d" if v is None else f"{100 * float(v):.{nd}f} %".replace(".", ",")


def _num(v, nd=2):
    return "s/d" if v is None else f"{float(v):.{nd}f}".replace(".", ",")


def _lessons(rows: dict, summ: dict, nq: dict | None) -> list[tuple[str, str, str, str, list[str]]]:
    """(id, título, detalle, evidencia, relacionados) — solo si están los datos que las respaldan."""
    out = []
    sel = (summ or {}).get("selection") or {}
    extra = (summ or {}).get("extra") or {}
    picks = extra.get("picks") or {}
    esc = ((nq or {}).get("costos") or {}).get("escenarios") or {}
    if esc:
        pick = lambda pre: next((v for k, v in esc.items() if k.startswith(pre)), {})
        t05, mnq = pick("T05"), pick("MNQ")
        bruto = nq["costos"].get("bruto_medio_pct")
        out.append(("lesson:nq_binance", "NQMaster no sobrevive a las comisiones de Binance",
                    "El perpetuo QQQUSDT sigue al Nasdaq casi perfecto, pero el costo ida y vuelta es 15–18 veces el de MNQ y supera al edge bruto por trade.",
                    f"PF {_num(mnq.get('pf'))} en MNQ contra {_num(t05.get('pf'))} con taker 0,05 % en Binance; edge bruto "
                    f"{_num(bruto, 3)} % por trade contra {_num(t05.get('costo_rt_pct'), 2)} % de costo.",
                    ["instrument:tradfi_perp", "experiment:nq_on_qqq"]))
    a = [r for i, r in rows.items() if r["family"] == "A"]
    if a:
        n_is = sum(1 for r in a if (r["is"].get("sharpe") or 0) >= 1.0)
        n_both = sum(1 for r in a if (r["is"].get("sharpe") or 0) >= 1.0 and (r["oos"].get("sharpe") or 0) >= 0.5)
        out.append(("lesson:tendencia", "La tendencia en cripto dejó de pagar después de 2023",
                    "Seguir tendencia funcionó en 2020–2023 y quedó plana en 2024–2026. Elegir por el pasado no alcanzó.",
                    f"{n_is} de {len(a)} configuraciones pasaron IS (Sharpe ≥ 1); de esas, {n_both} pasaron OOS.", ["family:A"]))
    b = sel.get("B")
    if b and b["pick"] in rows:
        r, d = rows[b["pick"]], picks.get(b["pick"]) or {}
        yrs = d.get("by_year") or []
        pos = sum(1 for y in yrs if y["ret"] > 0)
        hr = (extra.get("hour_robustness") or {}).get(b["pick"]) or {}
        oos_h = [v["OOS"]["sharpe"] for v in hr.values() if v.get("OOS", {}).get("sharpe") is not None]
        ev = f"Sharpe IS {_num(r['is'].get('sharpe'))}, OOS {_num(r['oos'].get('sharpe'))}; {pos} de {len(yrs)} años positivos"
        if oos_h:
            ev += f"; Sharpe OOS entre {_num(min(oos_h))} y {_num(max(oos_h))} según la hora de rebalanceo"
        out.append(("lesson:momentum14", "El momentum de 14 días entre los más líquidos es lo único direccional que pasó",
                    "Largo los que más subieron en 14 días, corto los que menos, entre los 20 perpetuos cripto más líquidos, con peso inverso a la volatilidad.",
                    ev + ".", [f"config:{b['pick']}", "family:B"]))
        c = (d.get("three_cases_oos") or {}).get("cero") or {}
        if c:
            out.append(("lesson:costos", "Sin edge, la manga pierde lo que paga de costos",
                        "Comisión taker y slippage se pagan siempre. Si el edge desaparece, el resultado esperado es el costo.",
                        f"Costos OOS {_pct(r['oos'].get('cost_yr'))} por año; caso edge cero: {_pct(c.get('cagr'))} anual.",
                        [f"config:{b['pick']}", "risk:costos"]))
    dsel = sel.get("D")
    if dsel and dsel["pick"] in rows:
        r = rows[dsel["pick"]]
        out.append(("lesson:ml_ic", "El IC del modelo medía volatilidad, no retorno",
                    "El objetivo era el ranking del retorno futuro. Los activos volátiles tienen mediana más baja, así que el modelo aprendió 'baja volatilidad rankea mejor': IC alto, poco dinero.",
                    f"IC de rango ~0,11 con control nulo ~0, pero Sharpe IS {_num(r['is'].get('sharpe'))} (< 1,0): rechazado. La característica dominante fue vol_30.",
                    ["family:D", "feature:vol_30"]))
        d = picks.get(dsel["pick"]) or {}
        y26 = next((y for y in d.get("by_year") or [] if y["year"] == 2026), None)
        if y26 and y26.get("funding") is not None and y26["funding"] < -0.05:
            out.append(("lesson:funding_cortos", "Estar corto en altcoins puede costar caro en funding",
                        "Cuando todos están cortos, el funding se vuelve negativo y el corto paga.",
                        f"En 2026 la manga ML ganó {_pct(y26.get('gross'))} bruto y pagó {_pct(-y26['funding'])} de funding.",
                        ["family:D", "data:funding"]))
    c2 = sel.get("C2")
    if c2 and c2["pick"] in rows:
        r = rows[c2["pick"]]
        liq = (extra.get("carry_liquidation") or {}).get("BTCUSDT") or {}
        ev = f"CAGR IS {_pct(r['is'].get('cagr'))}, OOS {_pct(r['oos'].get('cagr'))}."
        if liq:
            ev += f" Peor suba intradía de BTC con la posición abierta: {_pct(liq.get('peor_suba_1d'))} ({liq.get('fecha')})."
        out.append(("lesson:carry", "El cash-and-carry pasa la regla pero hoy rinde poco",
                    "Spot largo + perpetuo corto cobra funding sin riesgo de precio, con riesgo de exchange y de liquidación del corto si el margen es chico.",
                    ev, [f"config:{c2['pick']}", "family:C2", "instrument:spot"]))
    return out


def rebuild(store: Store) -> dict:
    """Reescribe los nodos estructurales. Conserva lo que escribió el supervisor (decision/lesson/experiment con fecha)."""
    s = ST.load(store)
    summ = store.get("research_summary") or {}
    nq = store.get("nq_on_qqq")
    sel = summ.get("selection") or {}
    rows = {}
    for r in store.q("SELECT id, family, is_m, oos_m, verdict FROM research"):
        rows[r["id"]] = {"family": r["family"], "is": json.loads(r["is_m"] or "{}"), "oos": json.loads(r["oos_m"] or "{}"), "verdict": r["verdict"]}
    keep = "id LIKE 'decision:%' OR id LIKE 'lesson:2%' OR id LIKE 'experiment:2%' OR id='regime:actual'"
    store.x(f"DELETE FROM kg_edges WHERE NOT (src IN (SELECT id FROM kg_nodes WHERE {keep}))")
    store.x(f"DELETE FROM kg_nodes WHERE NOT ({keep})")
    node, edge = store.node, store.edge

    panel = summ.get("panel") or {}
    node("data:klines_1h", "data", "Velas 1 h", 2.0, {"fuente": "data.binance.vision", "simbolos": panel.get("symbols"), "pasos_diarios": panel.get("steps")})
    node("data:funding", "data", "Funding", 1.6, {"fuente": "data.binance.vision"})
    node("instrument:um_perp", "instrument", "Perpetuos USDⓈ-M", 2.4, {"venue": "Binance Futures", "margen": "USDT"})
    node("instrument:spot", "instrument", "Spot", 1.4, {"uso": "pata larga del cash-and-carry"})
    node("instrument:tradfi_perp", "instrument", "QQQUSDT (perp TradFi)", 1.6, {"subyacente": "ETF Nasdaq-100", "desde": "2026-04-06"})
    edge("data:klines_1h", "instrument:um_perp", "describe")
    edge("data:funding", "instrument:um_perp", "describe")

    for fam, label in FAMILIES.items():
        ids = [i for i, r in rows.items() if r["family"] == fam]
        if not ids:
            continue
        sx = sel.get(fam) or {}
        node(f"family:{fam}", "family", label, 3.0, {"configs": len(ids), "elegida": sx.get("pick"), "aceptada": sx.get("accepted"), "checks": sx.get("checks")})
        edge("instrument:um_perp", f"family:{fam}", "opera_en", 0.6)
        for cid in ids:
            r = rows[cid]
            node(f"config:{cid}", "config", cid, 2.2 if sx.get("pick") == cid else 1.0,
                 {"veredicto": r["verdict"], "sharpe_is": r["is"].get("sharpe"), "sharpe_oos": r["oos"].get("sharpe"),
                  "cagr_oos": r["oos"].get("cagr"), "maxdd_oos": r["oos"].get("maxdd")})
            edge(f"family:{fam}", f"config:{cid}", "contiene")
    if "family:C2" in {f"family:{f}" for f in FAMILIES if any(r["family"] == f for r in rows.values())}:
        edge("instrument:spot", "family:C2", "opera_en", 0.6)
        edge("data:funding", "family:C2", "señal")
        edge("data:funding", "family:C1", "señal")

    # mangas: configuraciones aceptadas (operan si están habilitadas en ajustes)
    sleeves = s.get("sleeves") or {}
    for cid, r in rows.items():
        if r["verdict"] != "ACEPTADA":
            continue
        cfg = sleeves.get(cid) or {}
        auto = not cid.startswith("C2")
        node(f"sleeve:{cid}", "sleeve", f"Manga {cid}", 3.2, {"alloc": cfg.get("alloc", 0.0), "enabled": bool(cfg.get("enabled")),
                                                             "automatizada": auto, "nota": None if auto else "validada en investigación; la pata spot no está automatizada"})
        edge(f"config:{cid}", f"sleeve:{cid}", "opera_como", 2.0)

    # activos: objetivos vigentes por manga
    tg = store.q("SELECT t.sleeve, t.symbol, t.weight FROM targets t JOIN (SELECT sleeve, MAX(ts) AS m FROM targets GROUP BY sleeve) x "
                 "ON t.sleeve=x.sleeve AND t.ts=x.m")
    pos = {p["symbol"]: p["weight"] for p in store.q("SELECT symbol, weight FROM positions")}
    for sym in sorted({t["symbol"] for t in tg} | set(pos)):
        w = pos.get(sym, 0.0) or 0.0
        node(f"asset:{sym}", "asset", sym.replace("USDT", ""), 1.0 + 6 * abs(w), {"simbolo": sym, "peso": round(w, 4)})
        edge("instrument:um_perp", f"asset:{sym}", "lista", 0.5)
    for t in tg:
        if f"sleeve:{t['sleeve']}" in {f"sleeve:{c}" for c, r in rows.items() if r["verdict"] == "ACEPTADA"}:
            edge(f"sleeve:{t['sleeve']}", f"asset:{t['symbol']}", "largo" if t["weight"] > 0 else "corto", abs(t["weight"]) * 6)

    # modelos y características
    models = store.q("SELECT name, metrics, importance, status FROM models ORDER BY trained_at DESC")
    seen = set()
    for m in models:
        if m["name"] in seen:
            continue
        seen.add(m["name"])
        met, imp = json.loads(m["metrics"] or "{}"), json.loads(m["importance"] or "{}")
        mid = f"model:{m['name']}"
        node(mid, "model", m["name"], 2.4 if m["status"] in ("sombra", "champion") else 1.4, {"estado": m["status"], **met})
        if "family:D" in {f"family:{r['family']}" for r in rows.values()}:
            edge("family:D", mid, "entrena")
        if m["status"] in ("sombra", "champion"):
            top = sorted(imp.items(), key=lambda kv: -abs(kv[1]))
            mx = abs(top[0][1]) if top and top[0][1] else 1.0
            for f, v in top:
                grp = FEATURE_GROUPS.get(f.split("_")[0], "otros")
                node(f"feature:{f}", "feature", f, 0.8 + 2.2 * abs(v) / mx, {"importancia": round(float(v), 5), "grupo": grp})
                edge(mid, f"feature:{f}", "usa", max(0.2, 3.0 * abs(v) / mx))
                edge("data:funding" if grp == "funding" else "data:klines_1h", f"feature:{f}", "origen", 0.3)

    # riesgo
    risk = [("risk:limite_diario", "Límite de pérdida diaria", {"valor": s["daily_loss_limit"], "efecto": "pausa hasta el día siguiente"}),
            ("risk:interruptor", "Interruptor por caída", {"valor": s["drawdown_kill"], "efecto": "cierra todo; lo levanta un humano"}),
            ("risk:apalancamiento", "Tope de apalancamiento", {"valor": s["gross_leverage_cap"], "duro": ST.HARD["max_gross_leverage"]}),
            ("risk:peso_activo", "Tope por activo", {"valor": s["weight_cap"], "duro": ST.HARD["max_weight_per_asset"]}),
            ("risk:stop_posicion", "Stop de catástrofe por posición", {"valor": s["position_stop"], "efecto": "cierra la posición que va esto en contra desde el rebalanceo"}),
            ("risk:escala", "Escala de riesgo", {"humano": s["risk_scale"], "supervisor": s["llm_risk_scale"]}),
            ("risk:costos", "Costos de operar", {"taker": 0.0005, "slippage_pb": "1 a 8 según liquidez"})]
    for rid, label, data in risk:
        node(rid, "risk", label, 1.6, data)
        for cid, r in rows.items():
            if r["verdict"] == "ACEPTADA" and rid != "risk:costos":
                edge(rid, f"sleeve:{cid}", "limita", 0.6)

    # experimentos y lecciones de la investigación
    proto = summ.get("protocol") or {}
    br = summ.get("base_rate") or {}
    if rows:
        node("experiment:protocolo", "experiment", "Protocolo pre-registrado (64 configs)", 2.2,
             {"IS": proto.get("IS"), "OOS": proto.get("OOS"), "pasan_IS": br.get("pasan_IS"), "pasan_IS_y_OOS": br.get("pasan_IS_y_OOS"),
              "total": br.get("total"), "status": "terminado"})
        for fam in FAMILIES:
            if any(r["family"] == fam for r in rows.values()):
                edge("experiment:protocolo", f"family:{fam}", "evalúa", 0.8)
    if nq:
        node("experiment:nq_on_qqq", "experiment", "NQMaster sobre QQQUSDT", 1.8,
             {"veredicto": "NO PASA con comisiones de Binance", "trades": (nq.get("costos") or {}).get("trades"),
              "correlacion_qqq_mnq": (nq.get("seguimiento") or {}).get("correlacion"), "status": "terminado"})
        edge("experiment:nq_on_qqq", "instrument:tradfi_perp", "evalúa")
    stp = (summ.get("extra") or {}).get("stop")
    if stp:
        g, pk = stp["grid"], f"{stp['pick']:g}"
        node("experiment:stop_posicion", "experiment", "Stop de catástrofe por posición (anexo G)", 1.8,
             {"elegido": stp["pick"], "aceptado": stp["accepted"], "sharpe_oos_base": round(g["0"]["OOS"]["sharpe"], 3),
              "sharpe_oos_con_stop": round(g[pk]["OOS"]["sharpe"], 3), "peor_dia_oos_base": round(g["0"]["OOS"]["worst_day"], 4),
              "peor_dia_oos_con_stop": round(g[pk]["OOS"]["worst_day"], 4), "stops": g[pk]["IS"]["stops"] + g[pk]["OOS"]["stops"], "status": "terminado"})
        edge("experiment:stop_posicion", "risk:stop_posicion", "definió", 1.0)
        edge("experiment:stop_posicion", f"sleeve:{stp['config']}", "evalúa", 0.8)
        node("lesson:cortos_sin_techo", "lesson", "Un corto chico puede hacer el peor día", 1.8,
             {"detail": "El peor día de la manga aceptada salió de un corto de 2 % del capital en una moneda que subió 350 % en un día. El tope de peso no acota esa pérdida; un stop por posición sí.",
              "evidence": f"2026-11-13: {g['0']['OOS']['worst_day']:.1%} sin stop; con stop de {stp['pick']:.0%} el peor día OOS queda en {g[pk]['OOS']['worst_day']:.1%}.",
              "source": "investigación"})
        edge("lesson:cortos_sin_techo", "risk:stop_posicion", "sobre")
        edge("lesson:cortos_sin_techo", f"sleeve:{stp['config']}", "sobre")
        edge("experiment:stop_posicion", "lesson:cortos_sin_techo", "enseñó", 0.8)
    known = {r["id"] for r in store.q("SELECT id FROM kg_nodes")}
    for lid, title, detail, evidence, related in _lessons(rows, summ, nq):
        node(lid, "lesson", title, 1.8, {"detail": detail, "evidence": evidence, "source": "investigación"})
        for rel in related:
            if rel in known:
                edge(lid, rel, "sobre")
        if "experiment:protocolo" in known and not lid.endswith("nq_binance"):
            edge("experiment:protocolo", lid, "enseñó", 0.8)
    mk = store.get("market_context") or {}
    if mk and not store.q("SELECT 1 FROM kg_nodes WHERE id='regime:actual'"):
        node("regime:actual", "regime", f"Régimen: {mk.get('label', 'sin_datos')}", 1.5, mk)
    n = store.q("SELECT COUNT(*) AS n FROM kg_nodes")[0]["n"]
    e = store.q("SELECT COUNT(*) AS n FROM kg_edges")[0]["n"]
    return {"nodes": n, "edges": e}
