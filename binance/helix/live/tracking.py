"""Seguimiento: lo que el corredor hizo contra lo que el backtest dice de esos mismos días.

El resultado en vivo tarda años en distinguir edge de suerte (ver "Qué esperar en vivo" en RESULTADOS.md).
Lo que sí se mide en semanas es la brecha de implementación: si operar de verdad cuesta lo que supone el modelo.

  compare()    retorno diario del corredor menos el del motor de investigación, mismos días, mismos ajustes.
  execution()  por orden: precio de ejecución contra la marca al enviarla, y comisión cobrada.
"""
from __future__ import annotations

import math

import numpy as np

from ..research.engine import CostModel, simulate
from ..research.steps import StepPanel
from ..store import Store

MIN_DAYS = 20                 # con menos días no se opina
WARN_YR, STOP_YR = -0.03, -0.06     # brecha anualizada: atención / frenar (el edge medido es +13 %/año; costos al doble lo dejan en +1,5 %)


def _day(ms: int) -> str:
    return str(np.datetime64(int(ms), "ms"))[:10]


def compare(store: Store, sp: StepPanel, W: np.ndarray, rank: np.ndarray, band: float, hour: int = 0) -> dict:
    d = store.q("SELECT date, ret, fees, turnover, trades FROM daily ORDER BY date")
    first = next((x["date"] for x in d if (x["trades"] or 0) > 0), None)      # la simulación arranca plana el día del primer rebalanceo
    if first is None:
        return {"n": 0, "veredicto": "sin datos", "nota": "todavía no hay un día cerrado con operaciones"}
    r0 = sp.index_of(first)
    if r0 >= sp.shape[0] - 1:
        return {"n": 0, "veredicto": "sin datos", "nota": "los datos locales no llegan al primer día operado"}
    res = simulate(sp.slice(r0, sp.shape[0]), W[r0:], rank[r0:], CostModel(), band=band)
    sim = {_day(t): (float(r), float(c), float(tv)) for t, r, c, tv in zip(res.t, res.ret, res.cost, res.turnover)}
    rows = [(x["date"], float(x["ret"] or 0.0), *sim[x["date"]], float(x["turnover"] or 0.0)) for x in d if x["date"] >= first and x["date"] in sim]
    n = len(rows)
    if n < 2:
        return {"n": n, "veredicto": "sin datos", "nota": "menos de dos días comparables"}
    live, model = np.array([r[1] for r in rows]), np.array([r[2] for r in rows])
    diff = live - model
    sd = float(diff.std(ddof=1))
    se = sd / math.sqrt(n)
    mean = float(diff.mean())
    t = mean / se if se > 0 else 0.0
    gap = mean * 365.0
    if n < MIN_DAYS:
        verdict = "pocos días"
    elif gap <= STOP_YR and t <= -2.0:
        verdict = "frenar y revisar"
    elif gap <= WARN_YR and t <= -2.0:
        verdict = "atención"
    else:
        verdict = "dentro de lo esperado"
    worst = sorted(rows, key=lambda r: abs(r[1] - r[2]), reverse=True)[:5]
    acts = store.q("SELECT action, COUNT(*) n FROM decisions WHERE ts >= ? AND actor IN ('risk','llm','human') GROUP BY action",
                   (int(np.datetime64(first, "ms").astype("int64")),))
    return {
        "n": n, "desde": rows[0][0], "hasta": rows[-1][0], "veredicto": verdict, "alineado": hour == 0,
        "real_total": float(np.prod(1.0 + live) - 1.0), "modelo_total": float(np.prod(1.0 + model) - 1.0),
        "brecha_bp_dia": mean * 1e4, "error_bp_dia": se * 1e4, "dispersion_bp_dia": sd * 1e4,
        "brecha_anual": gap, "brecha_anual_error": se * 365.0, "t": t,
        "correlacion": float(np.corrcoef(live, model)[0, 1]) if live.std() > 0 and model.std() > 0 else None,
        "rotacion_real_dia": float(np.mean([r[5] for r in rows])), "rotacion_modelo_dia": float(np.mean([r[4] for r in rows])),
        "peores": [{"fecha": r[0], "real": r[1], "modelo": r[2]} for r in worst],
        "intervenciones": {a["action"]: a["n"] for a in acts},
        "nota": ("" if hour == 0 else "la hora de rebalanceo no es 00:00 UTC: el día del corredor y el paso del modelo no coinciden, mirá solo los totales. ")
                + "El modelo usa los ajustes actuales para todo el período; pausas, cambios de escala y stops explican parte de la diferencia.",
    }


def execution(store: Store) -> dict:
    """Costo de ejecución medido por modo. Deslizamiento = precio de ejecución contra la marca al enviar la orden."""
    rows = store.q("SELECT o.mode, o.side, o.ref, f.price, f.qty, f.fee FROM fills f JOIN orders o ON o.id = f.order_id WHERE o.ref > 0 AND f.price > 0")
    out: dict[str, dict] = {}
    for m in sorted({r["mode"] for r in rows}):
        x = [r for r in rows if r["mode"] == m]
        notional = np.array([abs(r["qty"] * r["price"]) for r in x])
        slip = np.array([(1.0 if r["side"] == "BUY" else -1.0) * (r["price"] / r["ref"] - 1.0) for r in x])
        fee = np.array([r["fee"] or 0.0 for r in x])
        tot = float(notional.sum())
        out[m] = {"ordenes": len(x), "nocional": tot,
                  "deslizamiento_bp": float((slip * notional).sum() / tot * 1e4) if tot else None,
                  "deslizamiento_bp_mediana": float(np.median(slip) * 1e4),
                  "comision_bp": float(fee.sum() / tot * 1e4) if tot else None}
    cm = CostModel()
    return {"por_modo": out, "modelo": {"comision_bp": cm.fee * 1e4, "deslizamiento_bp": list(cm.slip_bps), "por_ranking_de_liquidez": list(cm.slip_rank)},
            "nota": "en papel el deslizamiento es el del modelo por construcción; en testnet el libro no es representativo. El dato que vale es el de live."}


def update(store: Store, sp: StepPanel, W: np.ndarray, rank: np.ndarray, band: float, hour: int = 0) -> dict:
    out = {"seguimiento": compare(store, sp, W, rank, band, hour), "ejecucion": execution(store)}
    store.set("tracking", out)
    return out
