"""Diagnósticos sobre los resultados del protocolo y redacción de research/RESULTADOS.md.

No elige nada: toma las configuraciones que eligió `protocol.py` y las mira por todos lados
(por año, tres casos, bootstrap, otra hora de rebalanceo, riesgo de liquidación del carry).

    python3 -m helix.research.report
"""
from __future__ import annotations

import json
import sys

import numpy as np

from ..config import DATA_DIR, DAY_MS, RESULTS_DIR
from . import protocol as P
from .engine import YEAR_DAYS, CostModel, simulate
from .steps import build_steps
from .universe import liquidity, universe

HOURS = (0, 4, 8, 12, 16, 20)


def _stats(x: np.ndarray) -> dict:
    x = np.asarray(x, float)
    if len(x) < 5:
        return {}
    eq = np.cumprod(1.0 + x)
    yrs = len(x) / YEAR_DAYS
    sd = x.std(ddof=1)
    dd = eq / np.maximum.accumulate(np.concatenate([[1.0], eq]))[1:] - 1.0
    return {"sharpe": float(x.mean() / sd * np.sqrt(YEAR_DAYS)) if sd > 0 else 0.0,
            "cagr": float(eq[-1] ** (1 / yrs) - 1.0) if eq[-1] > 0 else -1.0,
            "vol": float(sd * np.sqrt(YEAR_DAYS)), "maxdd": float(dd.min()), "total": float(eq[-1] - 1.0)}


def by_year(t: np.ndarray, ret: np.ndarray, parts: np.ndarray | None = None) -> list[dict]:
    yr = (t // DAY_MS).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    out = []
    for y in np.unique(yr):
        m = yr == y
        if m.sum() < 20 or not np.any(ret[m] != 0.0):
            continue
        row = {"year": int(y), "ret": float(np.prod(1.0 + ret[m]) - 1.0), **{k: v for k, v in _stats(ret[m]).items() if k in ("sharpe", "maxdd")}}
        if parts is not None:
            row.update(gross=float(parts[0][m].sum()), funding=float(parts[1][m].sum()), cost=float(parts[2][m].sum()))
        out.append(row)
    return out


def three_cases(parts: np.ndarray) -> dict:
    """Edge completo, −35 % y cero. Edge = precio + funding; los costos se pagan siempre."""
    edge, cost = parts[0] + parts[1], parts[2]
    return {"completo": _stats(edge - cost), "menos_35": _stats(0.65 * edge - cost), "cero": _stats(-cost)}


def bootstrap(x: np.ndarray, n: int = 5000, block: int = 20, seed: int = 11) -> dict:
    """Bootstrap estacionario por bloques (media 20 días) del Sharpe y del CAGR."""
    rng = np.random.default_rng(seed)
    T = len(x)
    sh, cg = np.empty(n), np.empty(n)
    for b in range(n):
        idx = np.empty(T, dtype=np.int64)
        i = 0
        while i < T:
            s = rng.integers(T)
            L = min(int(rng.geometric(1.0 / block)), T - i)
            idx[i:i + L] = (s + np.arange(L)) % T
            i += L
        y = x[idx]
        sd = y.std(ddof=1)
        sh[b] = y.mean() / sd * np.sqrt(YEAR_DAYS) if sd > 0 else 0.0
        cg[b] = np.prod(1.0 + y) ** (YEAR_DAYS / T) - 1.0
    q = lambda a: [float(v) for v in np.percentile(a, [5, 25, 50, 75, 95])]
    return {"sharpe_p5_p25_p50_p75_p95": q(sh), "cagr_p5_p25_p50_p75_p95": q(cg),
            "prob_sharpe_le_0": float(np.mean(sh <= 0.0)), "prob_cagr_le_0": float(np.mean(cg <= 0.0))}


def envelope(parts: np.ndarray, horizons=(30, 90, 180, 365, 730), n: int = 5000, block: int = 20, seed: int = 11) -> dict:
    """Qué se puede esperar ver en vivo a cada plazo, con edge completo y con edge cero.

    Bootstrap estacionario por bloques de los días OOS. Sirve para dos cosas: fijar expectativas (cuánto
    tarda en distinguirse un sistema con edge de uno sin edge) y saber con qué frecuencia el interruptor
    por caída saltaría aunque el edge siguiera intacto.
    """
    rng = np.random.default_rng(seed)
    edge, cost = parts[0] + parts[1], parts[2]
    cases = {"completo": edge - cost, "cero": edge - edge.mean() - cost}     # sin edge: mismo ruido, ganancia media nula, mismos costos
    T = len(cost)
    out: dict = {"horizons": {}}
    for H in horizons:
        idx = np.empty((n, H), dtype=np.int64)
        for b in range(n):
            i = 0
            while i < H:
                s0 = rng.integers(T)
                L = min(int(rng.geometric(1.0 / block)), H - i)
                idx[b, i:i + L] = (s0 + np.arange(L)) % T
                i += L
        row = {}
        for name, x in cases.items():
            eq = np.cumprod(1.0 + x[idx], axis=1)
            cum = eq[:, -1] - 1.0
            dd = (eq / np.maximum.accumulate(np.maximum(eq, 1.0), axis=1) - 1.0).min(axis=1)
            row[name] = {"p5": float(np.percentile(cum, 5)), "p50": float(np.percentile(cum, 50)), "p95": float(np.percentile(cum, 95)),
                         "prob_neg": float(np.mean(cum < 0.0)), "dd_p50": float(np.percentile(dd, 50)), "dd_p5": float(np.percentile(dd, 5)),
                         "prob_dd_25": float(np.mean(dd <= -0.25)), "prob_dd_20": float(np.mean(dd <= -0.20))}
        # de cada 100 sistemas SIN edge, cuántos mostrarían a este plazo un resultado igual o mejor que la mediana del que sí lo tiene
        eq0 = np.prod(1.0 + cases["cero"][idx], axis=1) - 1.0
        row["cero_supera_mediana_completo"] = float(np.mean(eq0 >= row["completo"]["p50"]))
        row["completo_bajo_mediana_cero"] = float(np.mean((np.prod(1.0 + cases["completo"][idx], axis=1) - 1.0) <= row["cero"]["p50"]))
        out["horizons"][str(H)] = row
    sh = _stats(cases["completo"]).get("sharpe") or 0.0
    out["years_to_t2"] = float((2.0 / sh) ** 2) if sh > 0 else None      # años de operación para que el Sharpe medido tenga t = 2
    return out


def hour_robustness(ids: list[str]) -> dict:
    """Mismas configuraciones rebalanceando a otras horas UTC (el protocolo pide reportarlo)."""
    cfg = {c["id"]: c for c in P.grid()}
    out: dict[str, dict] = {i: {} for i in ids}
    for h in HOURS:
        sp = build_steps(24, h, 0)
        med, rank = liquidity(sp)
        ctx = {"rank": rank, "med": med, "U": {n: universe(sp, n, med=med) for n in (10, 20, 40)}, "pred": {}}
        per = P.periods(sp)
        for i in ids:
            res = simulate(sp, P.weights(cfg[i], sp, ctx), rank, CostModel(), band=P.BAND)
            out[i][f"{h:02d}"] = {k: {m: _stats(res.ret[a:b]).get(m) for m in ("sharpe", "cagr", "maxdd")} for k, (a, b) in per.items()}
    return out


BANDS = (0.0, 0.0025, 0.005, 0.01, 0.02)


def band_sensitivity(ids: list[str]) -> dict:
    """Banda de no-operación (ronda 2, declarada): la configuración validada usa banda 0."""
    cfg = {c["id"]: c for c in P.grid()}
    sp = build_steps(24, 0, 0)
    med, rank = liquidity(sp)
    ctx = {"rank": rank, "med": med, "U": {n: universe(sp, n, med=med) for n in (10, 20, 40)}, "pred": {}}
    per = P.periods(sp)
    out: dict[str, dict] = {}
    for i in ids:
        W = P.weights(cfg[i], sp, ctx)
        out[i] = {}
        for bnd in BANDS:
            res = simulate(sp, W, rank, CostModel(), band=bnd)
            out[i][f"{bnd:g}"] = {k: {**{m: _stats(res.ret[a:b]).get(m) for m in ("sharpe", "cagr", "maxdd")},
                                      "turnover_yr": float(res.turnover[a:b].mean() * YEAR_DAYS), "cost_yr": float(res.cost[a:b].mean() * YEAR_DAYS)}
                                  for k, (a, b) in per.items()}
    return out


def carry_liquidation(thr: float, k: int) -> dict:
    """Peor suba intradía del perpetuo en un día con la posición abierta (riesgo de liquidar el corto)."""
    sp = build_steps(24, 0, 0)
    out = {}
    for s in ("BTCUSDT", "ETHUSDT"):
        i = sp.sym.index(s)
        F = np.nan_to_num(sp.F[:, i])
        cs = np.cumsum(F)
        avg = np.full(len(F), np.nan)
        avg[k:] = (cs[k:] - cs[:-k]) / k * YEAR_DAYS
        on = np.isfinite(avg) & (avg > thr)
        with np.errstate(all="ignore"):
            up = sp.Hi[1:, i] / sp.px[:-1, i] - 1.0          # máximo del día siguiente contra la entrada
        up = np.where(on[:-1], up, np.nan)
        j = int(np.nanargmax(up))
        out[s] = {"peor_suba_1d": float(np.nanmax(up)), "fecha": str(np.datetime64(int(sp.t[j]), "ms"))[:10],
                  "dias_en_posicion": float(np.mean(on[sp.index_of("2020-01-01"):]))}
    return out


def false_positive(n_families: int, cost_yr: float, vol: float, years: float, thr: float = 0.5) -> dict:
    """Si el edge bruto fuera cero, ¿qué tan seguido una manga pasaría el Sharpe OOS por azar?"""
    from math import erf, sqrt
    mu = -cost_yr / vol                       # Sharpe esperado sin edge: solo costos
    se = 1.0 / sqrt(years)
    z = (thr - mu) / se
    p1 = 0.5 * (1.0 - erf(z / sqrt(2.0)))
    return {"p_una": p1, "p_al_menos_una": 1.0 - (1.0 - p1) ** n_families, "sharpe_esperado_sin_edge": mu, "error_estandar": se}


# --------------------------------------------------------------------------- redacción

FAMILIES = {"A": "A · tendencia (TSMOM)", "B": "B · corte transversal", "C1": "C1 · funding direccional",
            "C2": "C2 · cash-and-carry", "D": "D · ML (ranking)"}
CHECKS = {"1_is_sharpe": "Sharpe IS ≥ 1,0 con meseta", "2_oos_sharpe": "Sharpe OOS ≥ 0,5 y retorno > 0", "3_oos_estres": "OOS con costos ×2 > 0",
          "4_oos_demora": "OOS con 1 h de demora ≥ 70 %", "5_vecinos_oos": "mediana OOS de las vecinas > 0"}


def _pc(x, d=1) -> str:
    return "—" if x is None else f"{x * 100:+.{d}f} %".replace(".", ",")


def _pu(x, d=1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f} %".replace(".", ",")


def _t(cid: str) -> str:
    """Id de configuración dentro de una celda de tabla (la barra se escapa)."""
    return "`" + cid.replace("|", "\\|") + "`"


def _f(x, d=2) -> str:
    return "—" if x is None else f"{x:.{d}f}".replace(".", ",")


def write_md(res: dict) -> str:
    cf, sel, ex, br = res["configs"], res["selection"], res["extra"], res["base_rate"]
    L: list[str] = []
    A = L.append
    acc = [s["pick"] for s in sel.values() if s["accepted"]]
    A("# HELIX · resultados del protocolo pre-registrado\n")
    A("Generado por `python3 -m helix.research.report` a partir de `research/results.json`. No se edita a mano: si cambia un número, cambia acá.")
    A("Reglas, grilla y criterios: `research/PROTOCOLO.md` (escrito y commiteado **antes** de que existiera el motor).\n")
    A("## En una pantalla\n")
    A(f"- Datos: {res['panel']['symbols']} perpetuos USDⓈ-M de Binance (incluye los delistados), velas de 1 h y funding, {res['protocol']['IS'][0]} → {res['protocol']['OOS'][1]}.")
    A(f"- Se corrieron las **{br['total']} configuraciones** registradas, una sola vez. Pasan el corte IS (Sharpe ≥ 1,0): **{br['pasan_IS']}**. "
      f"Pasan además el corte OOS (Sharpe ≥ 0,5): **{br['pasan_IS_y_OOS']}**.")
    dirs_is = [c for c, v in cf.items() if not c.startswith("C2") and not c.endswith("|nulo") and v["base"]["IS"]["sharpe"] >= 1.0]
    dirs_ok = [c for c in dirs_is if cf[c]["base"]["OOS"]["sharpe"] >= 0.5]
    A(f"- De las {len(dirs_is)} configuraciones direccionales que se veían bien en IS, **{len(dirs_ok)}** siguió funcionando fuera de muestra. "
      "Ese es el dato más importante de este documento: en cripto, verse bien en el pasado vale poco.")
    A(f"- Aceptadas por la regla: {', '.join(f'`{a}`' for a in acc) or 'ninguna'}. El resto se rechaza y no opera.\n")
    A("## Veredicto por familia\n")
    A("| Familia | Elegida en IS | Sharpe IS | Sharpe OOS | CAGR OOS | maxDD OOS | OOS costos ×2 | Veredicto |")
    A("|---|---|---|---|---|---|---|---|")
    for fam, s in sel.items():
        b, st = cf[s["pick"]]["base"], cf[s["pick"]]["stress"]
        A(f"| {FAMILIES[fam]} | {_t(s['pick'])} | {_f(b['IS']['sharpe'])} | {_f(b['OOS']['sharpe'])} | {_pc(b['OOS']['cagr'])} | {_pc(b['OOS']['maxdd'])} | "
          f"{_pc(st['OOS']['cagr'])} | {'**ACEPTADA**' if s['accepted'] else 'rechazada'} |")
    A("")
    A("Controles de cada elegida (✔ pasa, ✘ no pasa):\n")
    A("| Control | " + " | ".join(sel) + " |")
    A("|---|" + "---|" * len(sel))
    for k, name in CHECKS.items():
        A(f"| {name} | " + " | ".join("✔" if s["checks"][k] else "✘" for s in sel.values()) + " |")
    A("")
    for fam, s in sel.items():
        cid = s["pick"]
        b, st, dl, x = cf[cid]["base"], cf[cid]["stress"], cf[cid]["delay"], ex["picks"][cid]
        A(f"## {FAMILIES[fam]}: `{cid}` — {'ACEPTADA' if s['accepted'] else 'rechazada'}\n")
        A("| | IS 2020-23 | OOS 2024-26 |")
        A("|---|---|---|")
        for lab, key, fmt in (("Sharpe", "sharpe", _f), ("CAGR", "cagr", _pc), ("Volatilidad", "vol", _pu), ("Máx. drawdown", "maxdd", _pc),
                              ("Peor mes", "worst_month", _pc), ("Meses positivos", "win_months", _pu), ("Bruto por año", "gross_yr", _pc),
                              ("Funding por año", "funding_yr", _pc)):
            A(f"| {lab} | {fmt(b['IS'].get(key))} | {fmt(b['OOS'].get(key))} |")
        A(f"| Costos por año | {_pc(-b['IS']['cost_yr'])} | {_pc(-b['OOS']['cost_yr'])} |")
        A(f"| Rotación (veces el capital por año) | {_f(b['IS']['turnover_yr'], 0)} | {_f(b['OOS']['turnover_yr'], 0)} |")
        A(f"| Apalancamiento medio / máximo | {_f(b['IS']['lev_avg'])} / {_f(b['IS']['lev_max'])} | {_f(b['OOS']['lev_avg'])} / {_f(b['OOS']['lev_max'])} |")
        A(f"| Con costos ×2: CAGR | {_pc(st['IS']['cagr'])} | {_pc(st['OOS']['cagr'])} |")
        A(f"| Con 1 h de demora: Sharpe | {_f(dl['IS']['sharpe'])} | {_f(dl['OOS']['sharpe'])} |")
        A("")
        A(f"Meseta: Sharpe IS medio de las vecinas {_f(s['plateau_mean'])} (elegida {_f(s['is_sharpe'])}). Vecinas en OOS: "
          + ", ".join(f"`{n}` {_f(v)}" for n, v in zip(s["neighbors"], s["neighbors_oos_sharpe"])) + ".")
        if x.get("is_active_from") and x["is_active_from"] > "2020-06-01":
            A(f"La manga recién opera desde {x['is_active_from']} (necesita historia para entrenar); Sharpe IS desde ahí: {_f(x['is_active_sharpe'])}.")
        A("")
        A("| Año | Neto | Sharpe | Máx. DD | Bruto | Funding | Costos |")
        A("|---|---|---|---|---|---|---|")
        for y in x["by_year"]:
            A(f"| {y['year']} | {_pc(y['ret'])} | {_f(y['sharpe'])} | {_pc(y['maxdd'])} | {_pc(y['gross'])} | {_pc(y['funding'])} | {_pc(-y['cost'])} |")
        A("")
        if s["accepted"] or fam == "D":
            A("Tres casos (regla del repo; el caso −35 % recorta el retorno bruto, el caso cero deja solo costos y funding):\n")
            A("| Caso | CAGR IS | CAGR OOS | Máx. DD OOS | Sharpe OOS |")
            A("|---|---|---|---|---|")
            for lab, k in (("Edge completo", "completo"), ("Edge −35 %", "menos_35"), ("Edge cero", "cero")):
                o, i = x["three_cases_oos"][k], x["three_cases_is"][k]
                A(f"| {lab} | {_pc(i['cagr'])} | {_pc(o['cagr'])} | {_pc(o['maxdd'])} | {_f(o['sharpe']) if k != 'cero' else '—'} |")
            bs = x["bootstrap_oos"]
            A("")
            A("Incertidumbre del OOS (bootstrap por bloques de 20 días, 5.000 remuestreos): Sharpe p5/p25/p50/p75/p95 = "
              + " / ".join(_f(v) for v in bs["sharpe_p5_p25_p50_p75_p95"]) + "; CAGR = " + " / ".join(_pc(v) for v in bs["cagr_p5_p25_p50_p75_p95"])
              + f". Probabilidad de Sharpe ≤ 0: {_pu(bs['prob_sharpe_le_0'])}.")
            A("")
    A("## Robustez a la hora de rebalanceo\n")
    A("El protocolo fija las 00:00 UTC. Se reporta qué pasa a otras horas; **no** se cambia la hora por haber visto esta tabla.\n")
    hr = ex["hour_robustness"]
    A("| Hora UTC | " + " | ".join(f"{_t(c)} IS / OOS" for c in hr) + " |")
    A("|---|" + "---|" * len(hr))
    for h in ("00", "04", "08", "12", "16", "20"):
        A(f"| {h}:00 | " + " | ".join(f"{_f(hr[c][h]['IS']['sharpe'])} / {_f(hr[c][h]['OOS']['sharpe'])}" for c in hr) + " |")
    A("")
    if ex.get("band_sensitivity"):
        A("## Banda de no-operación (ronda 2, declarada)\n")
        A("No estaba en la grilla: se miró **después** de ver los resultados, así que no cuenta como validación. La configuración aceptada es con banda 0. "
          "El sistema en vivo trae 1 % por defecto (valor fijado antes de correr el protocolo) porque baja la rotación sin cambiar la señal; se puede poner en 0 desde el panel.\n")
        for cid, bb in ex["band_sensitivity"].items():
            A(f"`{cid}`\n")
            A("| Banda | Sharpe IS | Sharpe OOS | CAGR OOS | Rotación OOS | Costos OOS |")
            A("|---|---|---|---|---|---|")
            for k, v in bb.items():
                A(f"| {_pu(float(k), 2)} | {_f(v['IS']['sharpe'])} | {_f(v['OOS']['sharpe'])} | {_pc(v['OOS']['cagr'])} | {_f(v['OOS']['turnover_yr'], 0)}× | {_pc(-v['OOS']['cost_yr'])} |")
            A("")
    if ex.get("stop"):
        sx = ex["stop"]
        A("## Stop de catástrofe por posición (anexo G, registrado antes de calcular)\n")
        A(f"Motivo: el peor día de {_t(sx['config']).replace(chr(92), '')} fue un corto de 2 % del capital en una moneda que subió 350 % en un día (2026-11-13, movimiento real con volumen). "
          "La pérdida de un corto no tiene techo. Regla: si una posición va `X` en contra desde el último rebalanceo, se cierra y no se reabre hasta el siguiente. "
          "En el backtest sale al cierre de la primera vela de 1 h que tocó el nivel, con 4 × el slippage normal.\n")
        A("| X | Sharpe IS | CAGR IS | Peor día IS | Stops IS | Sharpe OOS | CAGR OOS | maxDD OOS | Peor día OOS | Stops OOS |")
        A("|---|---|---|---|---|---|---|---|---|---|")
        for k, v in sx["grid"].items():
            lab = "sin stop" if k == "0" else _pu(float(k), 0)
            A(f"| {lab}{' ◀ elegido en IS' if k != '0' and float(k) == sx['pick'] else ''} | {_f(v['IS']['sharpe'])} | {_pc(v['IS']['cagr'])} | {_pc(v['IS']['worst_day'])} | {v['IS']['stops']} | "
              f"{_f(v['OOS']['sharpe'])} | {_pc(v['OOS']['cagr'])} | {_pc(v['OOS']['maxdd'])} | {_pc(v['OOS']['worst_day'])} | {v['OOS']['stops']} |")
        A("")
        pk = sx["grid"][f"{sx['pick']:g}"]
        A(f"Veredicto por la regla registrada: **{'aceptado' if sx['accepted'] else 'no aceptado'}** (Sharpe IS y OOS no bajan más de 0,05 y el peor día OOS mejora). "
          f"Con X = {_pu(sx['pick'], 0)} actuó {pk['IS']['stops'] + pk['OOS']['stops']} veces en 7 años ({pk['cortos']} cortos, {pk['largos']} largos).")
        A("Cómo leerlo: la mejora del Sharpe OOS sale casi toda de un solo evento, y la idea nació de mirar ese evento, así que **no** cuenta como edge. "
          "Las cifras de la manga que usa el plan siguen siendo las de la tabla sin stop. El stop queda prendido en vivo porque acota una pérdida que no tiene techo y en 7 años no costó nada.\n")
    if ex.get("envelope"):
        ev = ex["envelope"]
        A("## Qué esperar en vivo y cuánto tarda en saberse\n")
        A(f"Remuestreo por bloques de los días OOS de {_t(ev['config'])} (5.000 caminos por plazo). \"Edge cero\" es el mismo sistema con la misma volatilidad pero sin ganancia media: solo paga costos.\n")
        A("| Plazo | Edge completo: p5 / mediana / p95 | Termina en pérdida | Caída ≥ 20 % | Caída ≥ 25 % | Edge cero: p5 / mediana / p95 | Un sistema sin edge iguala la mediana |")
        A("|---|---|---|---|---|---|---|")
        for H, r in ev["horizons"].items():
            c, z0 = r["completo"], r["cero"]
            A(f"| {H} días | {_pc(c['p5'])} / {_pc(c['p50'])} / {_pc(c['p95'])} | {_pu(c['prob_neg'], 0)} | {_pu(c['prob_dd_20'], 0)} | {_pu(c['prob_dd_25'], 0)} | "
              f"{_pc(z0['p5'])} / {_pc(z0['p50'])} / {_pc(z0['p95'])} | {_pu(r['cero_supera_mediana_completo'], 0)} |")
        A("")
        y = ev.get("years_to_t2")
        h365 = ev["horizons"].get("365", {}).get("completo", {})
        A("Cómo leerlo: "
          + (f"con el edge intacto, un año de cada {1 / h365['prob_neg']:.0f} termina en pérdida y en {_pu(h365['prob_dd_25'], 0)} de los años el interruptor por caída de 25 % saltaría igual. " if h365.get("prob_neg") else "")
          + (f"Con este Sharpe hacen falta unos {y:.0f} años de operación para que el resultado en vivo, por sí solo, distinga el edge de la suerte (t = 2). " if y else "")
          + "Por eso el seguimiento en vivo no intenta \"confirmar\" el edge en pocos meses: mide lo que sí se puede medir rápido, que es si la ejecución real cuesta lo que supone el backtest.\n")
    if ex.get("false_positive"):
        fp = ex["false_positive"]
        A("## ¿Puede ser suerte?\n")
        A(f"Sin edge bruto, con estos costos el Sharpe esperado sería {_f(fp['sharpe_esperado_sin_edge'])} y el error estándar sobre 2,9 años {_f(fp['error_estandar'])}. "
          f"La probabilidad de que una manga sin edge pase el corte OOS por azar es {_pu(fp['p_una'])}; "
          f"de que pase al menos una de las 4 familias direccionales, {_pu(fp['p_al_menos_una'])}. "
          "Es bajo pero no es cero: por eso el plan arranca en papel y con poco capital.\n")
    if ex.get("carry_liquidation"):
        A("## Cash-and-carry: por qué pasa la regla y no se automatiza\n")
        cl = ex["carry_liquidation"]
        A("- Lo que paga depende del funding, y el funding cayó: mirá la tabla por año de C2. Hoy rinde parecido a una letra del Tesoro, con riesgo de contraparte del exchange.")
        A("- El motor valida la pata corta con el 80 % del capital comprado en spot y 20 % de margen en el perpetuo. Peor suba intradía con la posición abierta: "
          + "; ".join(f"{s} {_pc(v['peor_suba_1d'])} el {v['fecha']}" for s, v in cl.items())
          + ". Una suba de 25 % liquida un corto con ese margen. El dato de ETH es una mecha de una sola vela en los datos oficiales (último precio, no precio de marca), pero el de BTC es real.")
        A("- Con 50 % en spot y 50 % de margen el riesgo de liquidación desaparece en la historia y el rendimiento baja a ~62 % del que muestra la tabla.")
        A("- Necesita operar spot y mover margen entre billeteras. HELIX v0.1 no tiene permisos de transferencia a propósito, así que esta manga queda documentada y no se opera sola.\n")
    A("## ML: qué aprendió y por qué no entra\n")
    A("| Modelo | Ajustes | IC IS | IC OOS | t del IC OOS |")
    A("|---|---|---|---|---|")
    for k, v in res["ml"].items():
        A(f"| {_t(k)} | {v['fits']} | {_f(v['ic_IS'], 4)} | {_f(v['ic_OOS'], 4)} | {_f(v.get('ic_t_OOS'), 1)} |")
    A("")
    A("- El modelo ordena bien (IC ≈ 0,11 contra ≈ 0 del control con el objetivo permutado), pero el IC mide el orden del retorno **mediano**. "
      "Lo que más pesa es la volatilidad: aprende que las monedas más volátiles rinden peor en mediana. Eso es cierto y casi no deja plata después de costos y funding.")
    A("- La cartera que arma no llega a Sharpe 1,0 en IS, así que el protocolo la rechaza aunque en OOS haya dado positivo. En el sistema corre **en sombra**: predice, se mide contra lo que pasó y no mueve capital.")
    imp = next((v.get("importance") for k, v in res["ml"].items() if k == "h3|N40|real"), None)
    if imp:
        top = sorted(imp.items(), key=lambda kv: -kv[1])[:8]
        A("- Importancia por permutación (último ajuste, h3 N40): " + ", ".join(f"`{k}` {_f(v, 4)}" for k, v in top) + ".")
    A("")
    A("## Lo que hay que saber antes de creerle a estos números\n")
    A("- **Un vistazo previo, declarado.** Antes de correr el protocolo se probó el motor con datos parciales (598 símbolos) y una sola configuración de tendencia "
      "(mezcla 10/30/90, N20, LS): Sharpe IS 0,77 y OOS −0,06. No se cambió nada del protocolo por eso; la familia de tendencia terminó rechazada igual.")
    A("- **Universo.** Los perpetuos de acciones, materias primas e índices que Binance listó desde fines de 2025 quedan fuera del universo cripto "
      "(regla por tipo de subyacente y, si falta el tipo, por fecha de listado). Sin esa regla se colaban en el top de liquidez.")
    A("- **Costos.** Comisión taker 0,05 % (VIP 0) más slippage de 1/2/4/8 pb según liquidez, sin descuento por BNB ni por volumen. La comisión real de la cuenta hay que leerla del endpoint firmado.")
    A("- **Precios.** El backtest ejecuta al precio de apertura de la vela de 1 h posterior a la decisión. No modela impacto de mercado: vale para cuentas chicas "
      "(el filtro de liquidez exige estar en el top 20/40 por volumen), no para millones.")
    A("- **Sin mirar el futuro.** Test automático: truncar los datos en cualquier fecha no cambia ni un peso de lo calculado antes de esa fecha (universo, pesos de las 54 configuraciones A/B/C1 y predicciones del ML).")
    A("- **Motor = vivo.** El mismo código de cartera y riesgo corre en backtest y en vivo; la repetición del OOS por la ruta en vivo (órdenes, redondeos, broker de papel) reproduce el backtest día por día.")
    A("- **Rendimiento pasado no garantiza nada.** El OOS son 2,9 años y un solo régimen de mercado.\n")
    A("## Las 64 configuraciones\n")
    A("| Configuración | Sharpe IS | CAGR IS | maxDD IS | Sharpe OOS | CAGR OOS | maxDD OOS | OOS costos ×2 | Rotación |")
    A("|---|---|---|---|---|---|---|---|---|")
    picks = {s["pick"] for s in sel.values()}
    for cid, v in cf.items():
        b = v["base"]
        tag = " ◀ elegida" if cid in picks else ""
        A(f"| {_t(cid)}{tag} | {_f(b['IS']['sharpe'])} | {_pc(b['IS']['cagr'])} | {_pc(b['IS']['maxdd'])} | {_f(b['OOS']['sharpe'])} | {_pc(b['OOS']['cagr'])} | "
          f"{_pc(b['OOS']['maxdd'])} | {_pc(v['stress']['OOS']['cagr']) if 'stress' in v else '—'} | {_f(b['OOS']['turnover_yr'], 0)}× |")
    A("")
    nq = RESULTS_DIR / "nq_on_qqq.json"
    if nq.exists():
        j = json.loads(nq.read_text())
        q, sg = j["costos"], j.get("seguimiento", {})
        d8 = lambda v: f"{str(v)[:4]}-{str(v)[4:6]}-{str(v)[6:8]}"
        A("## Anexo F · NQMaster sobre el perpetuo del Nasdaq de Binance (QQQUSDT)\n")
        A(f"{q['trades']} trades de NQMaster entre {d8(q['desde'])} y {d8(q['hasta'])}: mismos trades, solo cambia el costo. "
          f"Bruto medio por trade: {_f(q['bruto_medio_pct'], 4)} % del nocional.\n")
        A("| Escenario de costos | Costo ida y vuelta | PF | PF con estrés | Neto por trade | Pasa |")
        A("|---|---|---|---|---|---|")
        for k, v in q["escenarios"].items():
            A(f"| {k} | {_f(v['costo_rt_pct'], 3)} % | {_f(v['pf'])} | {_f(v['pf_estres'])} | {_f(v['neto_por_trade_pct'], 3)} % | {'sí' if v['pasa'] else 'no'} |")
        A("")
        if sg.get("correlacion") is not None:
            A(f"Seguimiento: los {sg.get('n', '—')} trades que caen desde que existe QQQUSDT ({d8(sg['desde'])}), medidos con las velas de cada mercado, "
              f"tienen correlación {_f(sg['correlacion'], 4)}; diferencia absoluta mediana {_f(sg['dif_abs_mediana_pb'], 1)} pb por trade.")
        A("El perpetuo sigue al Nasdaq casi perfecto, pero la comisión de Binance es más de 15 veces el costo de MNQ y se come el edge de un sistema intradía de pocos puntos por trade. "
          "La fila maker+taker queda apenas arriba de 1 y no resiste el estrés. NQMaster con capital propio va en MNQ con un broker de futuros, no en Binance.\n")
    nm = RESULTS_DIR / "nq_modules.json"
    if nm.exists():
        L.extend(_anexo_h(json.loads(nm.read_text())))
    return "\n".join(L)


def _anexo_h(j: dict) -> list[str]:
    """Anexo H: NQMaster por módulo con costos de Binance (helix/research/nq_modules.py)."""
    L: list[str] = []
    A = L.append
    d8 = lambda v: f"{str(v)[:4]}-{str(v)[4:6]}-{str(v)[6:8]}"
    usd = lambda v: f"{v:+,.0f}".replace(",", ".")
    wr = lambda v: f"{v * 100:.1f} %".replace(".", ",")
    el, pts = j["elecciones"], j.get("puntos_nq", {})
    A("## Anexo H · NQMaster por módulo sobre el perpetuo del Nasdaq\n")
    A(f"{j['trades']} trades del set de seis años de NQMaster ({d8(j['desde'])} a {d8(j['hasta'])}). Los módulos se eligen solo con los trades hasta {d8(j['is_hasta'])} "
      f"y el conjunto elegido se comprueba desde {d8(j['oos_desde'])}. Regla y umbrales: `PROTOCOLO.md`, anexo H, escritos antes de calcular.\n")
    t5 = el["T05"]
    if t5["modulos"]:
        A(f"**Veredicto (taker 0,05 %): {'pasa' if t5['pasa'] else 'no pasa'}.** Elegidos en IS: {', '.join(t5['modulos'])}.\n")
    else:
        A("**Veredicto (taker 0,05 %): no pasa.** Ningún módulo cumple la elección en IS (al menos 60 trades, PF neto ≥ 1,30 y ≥ 1,10 con el costo × 1,5), "
          "así que no hay conjunto que comprobar en OOS.\n")
    if pts:
        A("| En puntos de NQ por trade | IS | OOS |")
        A("|---|---|---|")
        A(f"| Edge bruto medio | {_f(pts['IS']['bruto_medio'], 1)} | {_f(pts['OOS']['bruto_medio'], 1)} |")
        A(f"| Costo en MNQ (comisión + 1 tick por lado) | {_f(pts['IS']['costo_MNQ'], 2)} | {_f(pts['OOS']['costo_MNQ'], 2)} |")
        for k, lab in (("T05", "Costo en Binance, taker 0,05 %"), ("T04", "Costo en Binance, taker 0,04 %"), ("M0T4", "Costo en Binance, maker gratis + taker 0,04 %")):
            A(f"| {lab} | {_f(pts['IS'][k], 1)} | {_f(pts['OOS'][k], 1)} |")
        A("")
    A("| Elección | Cuenta como validación | Módulos elegidos en IS | Trades OOS | PF OOS | PF OOS estrés | Aciertos OOS | Anual s/ nocional base | Caída máx. | Pasa |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    for k, lab in (("T05", "taker 0,05 %"), ("T04", "taker 0,04 %"), ("M0T4", "maker gratis + taker 0,04 %")):
        e, o = el[k], el[k]["OOS"]
        if e["modulos"]:
            A(f"| {lab} | {'sí' if e['cuenta_como_validacion'] else 'no'} | {', '.join(e['modulos'])} | {o['n']} | {_f(o['pf'])} | {_f(o['pf_estres'])} | {wr(o['win_rate'])} | "
              f"{_f(o['anual_sobre_nocional_pct'], 1)} % | {_f(o['maxdd_sobre_nocional_pct'], 1)} % | {'sí' if e['pasa'] else 'no'} |")
        else:
            A(f"| {lab} | {'sí' if e['cuenta_como_validacion'] else 'no'} | ninguno | — | — | — | — | — | — | no |")
    A("")
    r2 = j.get("ronda2_cuenta_regular")
    if r2:
        o = r2["OOS"]
        A(f"La fila maker supone que la orden límite se ejecuta siempre y que esa punta no paga comisión. Una cuenta regular paga 0,02 % de maker y 0,05 % de taker: "
          f"con ese costo ({_f(r2['costo_rt_pct'], 3)} % ida y vuelta) el mismo conjunto da en OOS PF {_f(o['pf'])}, {_f(o['pf_estres'])} con estrés y "
          f"{_f(o['anual_sobre_nocional_pct'], 1)} % anual sobre el nocional base. Esta cuenta se hizo después de ver el resultado (ronda 2): es informativa.\n")
    A("| Módulo | Trades IS | Bruto IS | PF MNQ IS | PF taker 0,05 % IS | Aciertos IS | Trades OOS | Bruto OOS | PF MNQ OOS | PF taker 0,05 % OOS | Aciertos OOS |")
    A("|---|---|---|---|---|---|---|---|---|---|---|")
    for m, r in sorted(j["por_modulo"].items(), key=lambda kv: -kv[1]["IS"]["T05"]["pf"]):
        i, o = r["IS"], r["OOS"]
        A(f"| {m} | {i['n']} | {_f(i['bruto_pct'], 3)} % | {_f(i['MNQ']['pf'])} | {_f(i['T05']['pf'])} | {wr(i['T05']['win_rate'])} | "
          f"{o['n']} | {_f(o['bruto_pct'], 3)} % | {_f(o['MNQ']['pf'])} | {_f(o['T05']['pf'])} | {wr(o['T05']['win_rate'])} |")
    A("")
    A("Aciertos = porcentaje de trades con resultado neto positivo después del costo de Binance. El costo convierte ganadores chicos en perdedores: "
      "el conjunto entero pasa de 65 % de aciertos en MNQ a menos de 50 % con taker 0,05 %.\n")
    A("### Referencia: los mismos trades en MNQ, por unidad base\n")
    A("Una unidad base opera cada módulo con su peso (1, 2 o 4 contratos MNQ) y llega a tener abiertos unos 10 contratos a la vez. "
      "Dólares netos de comisión y deslizamiento. Son cifras de backtest; la planificación de `docs/ESTADO.md` les aplica un recorte.\n")
    A("| Tramo | Trades | PF | Aciertos | Edge completo (USD/año) | Edge −35 % | Edge cero | Caída máx. | Peor mes | Meses positivos |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    rows = [("NQ real 2020-23", j["mnq_usd_por_contrato_base"]["IS"]), ("NQ real 2024-26", j["mnq_usd_por_contrato_base"]["OOS"])]
    if (j.get("mnq_real_2024_26") or {}).get("n"):
        rows.append(("MNQ real 2024-26", j["mnq_real_2024_26"]))
    for lab, u in rows:
        c = u["tres_casos_usd_por_anio"]
        A(f"| {lab} | {u['n']} | {_f(u['pf'])} | {wr(u['win_rate'])} | {usd(c['completo'])} | {usd(c['menos_35'])} | {usd(c['cero'])} | {usd(u['maxdd_usd'])} | {usd(u['peor_mes_usd'])} | {wr(u['meses_positivos'])} |")
    A("")
    A("Límites: QQQUSDT existe desde 2026-04-06, no se modelan el funding ni los horarios del perpetuo, y los módulos se diseñaron conociendo 2020-26 "
      "(el OOS no es limpio para los módulos; lo que se eligió sin mirarlo es solo qué módulos pagan el costo).\n")
    return L


def main(argv=None) -> int:
    res = json.loads((RESULTS_DIR / "results.json").read_text())
    if "--md" in (argv if argv is not None else sys.argv[1:]):          # solo re-redacta, sin recalcular
        (RESULTS_DIR / "RESULTADOS.md").write_text(write_md(res))
        return 0
    z = np.load(DATA_DIR / "cache" / "rets_results.npz")
    t = z["t"]
    key = lambda cid: cid.replace("|", "__")
    a = int(np.searchsorted(t, np.datetime64(P.IS[0], "ms").astype("int64")))
    b = int(np.searchsorted(t, np.datetime64(P.OOS[0], "ms").astype("int64")))
    sel = res["selection"]
    extra: dict = {"picks": {}}
    if (res.get("extra") or {}).get("stop"):                 # lo escribe stops.py (anexo G): no se pisa
        extra["stop"] = res["extra"]["stop"]
    for fam, s in sel.items():
        cid = s["pick"]
        ret, parts = z[key(cid)], z["P__" + key(cid)]
        d = {"by_year": by_year(t, ret, parts), "three_cases_oos": three_cases(parts[:, b:]),
             "three_cases_is": three_cases(parts[:, a:b]), "bootstrap_oos": bootstrap(ret[b:])}
        act = np.flatnonzero(ret[a:b] != 0.0)
        if len(act):                                        # Sharpe IS solo desde que la manga empieza a operar
            d["is_active_from"] = str(np.datetime64(int(t[a + act[0]]), "ms"))[:10]
            d["is_active_sharpe"] = _stats(ret[a + act[0]:b]).get("sharpe")
        extra["picks"][cid] = d
    dirs = [s["pick"] for f, s in sel.items() if f in ("A", "B", "C1")]
    extra["hour_robustness"] = hour_robustness(dirs)
    for fam, s in sel.items():
        if fam == "C2":
            c = next(x for x in P.grid() if x["id"] == s["pick"])
            extra["carry_liquidation"] = carry_liquidation(c["p"]["thr"], c["p"]["k"])
    acc = [s["pick"] for s in sel.values() if s["accepted"] and not s["pick"].startswith("C2")]
    if acc:
        o = res["configs"][acc[0]]["base"]["OOS"]
        extra["false_positive"] = false_positive(4, o["cost_yr"], o["vol"], o["years"])
        extra["band_sensitivity"] = band_sensitivity(acc)
        extra["envelope"] = {"config": acc[0], **envelope(z["P__" + key(acc[0])][:, b:])}
    res["extra"] = extra
    (RESULTS_DIR / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float))
    (RESULTS_DIR / "RESULTADOS.md").write_text(write_md(res))
    print(f"escrito {RESULTS_DIR / 'RESULTADOS.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
