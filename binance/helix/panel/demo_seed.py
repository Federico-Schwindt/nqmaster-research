"""Llena un Store con filas de DEMOSTRACIÓN para desarrollar y probar el panel.

    python -m helix.panel.demo_seed /ruta/demo/helix.sqlite

Todo lo que escribe es sintético y queda marcado: ajuste `demo = true` (el panel muestra el cartel
"DATOS DEMO"), mensajes con el prefijo [DEMO]. Ningún número de acá es un resultado: no usar esta base
para operar ni para sacar conclusiones. Solo escribe sobre una base vacía o sobre una que ya es de demo
(a esa la rehace entera); nunca sobre una base con datos o ajustes reales, y no hay opción para forzarlo.
"""
from __future__ import annotations

import datetime as dt
import itertools
import json
import math
import random
import sys
from pathlib import Path

from ..config import RESULTS_DIR
from ..store import Store, now_ms

DAY_MS = 86_400_000
HOUR_MS = 3_600_000
TAG = "[DEMO]"

FEATURES = [
    "ret_1", "ret_3", "ret_7", "ret_14", "ret_30", "ret_60",
    "vol_30", "vol_ratio_7_30", "range_pos_20", "dist_high_60",
    "fund_1", "fund_7", "fund_30", "relvol_1", "relvol_7", "liq_rank",
    "ret_7_vs_btc", "ret_30_vs_btc", "beta_btc_60",
    "xs_ret_7", "xs_ret_30", "xs_fund_7", "xs_vol_30",
    "mkt_ret_30", "mkt_breadth_30", "mkt_fund_7",
]
ASSETS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT", "SUIUSDT",
          "TRXUSDT", "LTCUSDT", "DOTUSDT", "NEARUSDT", "APTUSDT", "ARBUSDT", "OPUSDT", "ATOMUSDT", "FILUSDT", "INJUSDT"]
PRICE = {"BTCUSDT": 97400.0, "ETHUSDT": 3610.0, "SOLUSDT": 228.4, "BNBUSDT": 705.0, "XRPUSDT": 2.31, "DOGEUSDT": 0.398,
         "ADAUSDT": 1.07, "AVAXUSDT": 49.2, "LINKUSDT": 27.6, "SUIUSDT": 4.42, "TRXUSDT": 0.284, "LTCUSDT": 118.0,
         "DOTUSDT": 8.9, "NEARUSDT": 6.8, "APTUSDT": 13.4, "ARBUSDT": 0.97, "OPUSDT": 2.38, "ATOMUSDT": 8.6,
         "FILUSDT": 6.4, "INJUSDT": 27.9}
FAMILIES = {"A": "A · Tendencia (TSMOM)", "B": "B · Sección cruzada", "C1": "C1 · Carry de funding",
            "C2": "C2 · Cash-and-carry", "D": "D · ML de sección cruzada"}
CHECKS = ("1_is_sharpe", "2_oos_sharpe", "3_oos_estres", "4_oos_demora", "5_vecinos_oos")


def grid_ids() -> list[tuple[str, str]]:
    """Las 64 configuraciones del protocolo, con el mismo formato de id que helix.research.protocol."""
    out = []
    for wn, side, n in itertools.product(("rapida", "media", "lenta", "mezcla"), ("LS", "LO"), (10, 20, 40)):
        out.append((f"A|{wn}|{side}|N{n}", "A"))
    for k, sign, n in itertools.product((1, 3, 7, 14, 30, 60), ("mom", "rev"), (20, 40)):
        out.append((f"B|k{k}|{sign}|N{n}", "B"))
    for k, n in itertools.product((3, 7, 14), (20, 40)):
        out.append((f"C1|k{k}|N{n}", "C1"))
    for thr, k in itertools.product((0, 5, 10), (3, 7)):
        out.append((f"C2|thr{thr}|k{k}", "C2"))
    for h, n in itertools.product((1, 3), (20, 40)):
        out.append((f"D|h{h}|N{n}", "D"))
    return out


def _metrics(rng: random.Random, sharpe: float, years: float) -> dict:
    vol = 0.20 * rng.uniform(0.85, 1.15)
    cagr = sharpe * vol - 0.5 * vol * vol
    maxdd = -min(0.75, max(0.04, vol * rng.uniform(0.8, 1.9) - 0.04 * sharpe))
    return {"n": int(years * 365), "years": years, "total": (1 + cagr) ** years - 1, "cagr": cagr, "vol": vol,
            "sharpe": sharpe, "sortino": sharpe * rng.uniform(1.2, 1.6), "maxdd": maxdd,
            "calmar": cagr / abs(maxdd) if maxdd else None, "pf": max(0.5, 1 + 0.18 * sharpe + rng.uniform(-0.04, 0.04)),
            "win_days": 0.5 + 0.03 * sharpe + rng.uniform(-0.01, 0.01), "win_months": min(0.9, 0.5 + 0.12 * sharpe),
            "worst_day": -vol / 16 * rng.uniform(2.5, 5.0), "worst_month": -vol / 3.5 * rng.uniform(1.0, 2.2),
            "best_month": vol / 3.5 * rng.uniform(1.2, 2.6), "gross_yr": cagr + 0.05, "funding_yr": rng.uniform(-0.01, 0.03),
            "cost_yr": 0.03 * rng.uniform(0.6, 1.8), "turnover_yr": rng.uniform(20, 120), "lev_avg": rng.uniform(0.8, 1.7),
            "lev_max": 2.0, "net_avg": rng.uniform(-0.05, 0.4), "npos_avg": rng.uniform(8, 30)}


TABLES = ("equity", "daily", "positions", "orders", "fills", "targets", "events", "decisions", "kg_nodes", "kg_edges",
          "models", "research", "heartbeat")


def seed(store: Store, days: int = 220, rng_seed: int = 7) -> dict:
    if not store.get("demo", False):
        used = sum(store.q(f"SELECT COUNT(*) AS n FROM {t}")[0]["n"] for t in TABLES + ("settings",))
        if used:
            raise RuntimeError("la base ya tiene datos o ajustes que no son de demo: no se escribe (usá otra ruta)")
    rng = random.Random(rng_seed)
    now = now_ms()
    today = dt.datetime.fromtimestamp(now / 1000, dt.UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    t0_day = today - dt.timedelta(days=days)
    for t in TABLES + ("settings",):          # base vacía o de demo: se rehace entera (también pausa, interruptor y pedidos)
        store.x(f"DELETE FROM {t}")
    store.set("demo", True, by="demo")

    # ---- curva diaria sintética (días cerrados: hasta ayer) + instantáneas intradía hasta ahora
    cap0 = 10_000.0
    eq = cap0
    daily, snaps = [], []
    for d in range(days):
        date = t0_day + dt.timedelta(days=d)
        slump = 0.45 * days < d < 0.58 * days                      # un tramo malo para que se vea la caída
        ret = rng.gauss(-0.0026 if slump else 0.0017, 0.0125 if slump else 0.0085)
        ret = max(-0.055, min(0.06, ret))
        start = eq
        eq = start * (1 + ret)
        trades = rng.randint(6, 26)
        turnover = rng.uniform(0.15, 0.9)
        fees = start * turnover * 0.0005
        funding = start * rng.gauss(0.00012, 0.00025)
        daily.append((date.strftime("%Y-%m-%d"), eq, eq - start, ret, fees, funding, turnover, trades, 0.0))
        base = int(date.timestamp() * 1000)
        for h in range(4, 25, 4):                                   # 6 puntos por día
            f = h / 24
            wob = 0.0 if h == 24 else rng.gauss(0, 0.0028) * start
            snaps.append((base + h * HOUR_MS, start + (eq - start) * f + wob))
    store.xm("INSERT INTO daily (date, equity, pnl, ret, fees, funding, turnover, trades, gross) VALUES (?,?,?,?,?,?,?,?,?)", daily)
    day_start = eq
    t_today = int(today.timestamp() * 1000)
    intraday_ret = 0.0064
    n_today = max(1, int((now - t_today) / (15 * 60_000)))
    for i in range(1, n_today + 1):                                 # hoy: cada 15 minutos
        f = i / n_today
        snaps.append((t_today + i * 15 * 60_000 if i < n_today else now,
                      day_start * (1 + intraday_ret * f) + (0 if i == n_today else rng.gauss(0, 0.0009) * day_start)))
    eq_now = snaps[-1][1]
    seen, eq_rows = set(), []
    for ts, e in snaps:
        if ts not in seen and ts <= now:
            seen.add(ts)
            eq_rows.append((ts, e, rng.uniform(1.1, 1.7), rng.uniform(-0.05, 0.35), rng.gauss(0, 0.004) * e, "paper"))
    eq_rows[-1] = (eq_rows[-1][0], eq_now, 1.42, 0.18, 61.37, "paper")
    store.xm("INSERT OR REPLACE INTO equity (ts, equity, gross, net, upnl, mode) VALUES (?,?,?,?,?,?)", eq_rows)
    peak = max(max(r[1] for r in eq_rows), max(r[1] for r in daily))
    store.set("risk_state", {"day": today.strftime("%Y-%m-%d"), "day_start_equity": day_start, "peak_equity": peak,
                             "paused_until_day": "", "last_equity": eq_now}, by="demo")

    # ---- mangas, posiciones, objetivos, órdenes y fills
    sleeves = {"A|mezcla|LS|N20": {"enabled": True, "alloc": 0.5}, "C1|k7|N20": {"enabled": True, "alloc": 0.5}}
    store.set("sleeves", sleeves, by="demo")
    store.set("llm_backend", "claude_code", by="demo")
    store.set("llm_risk_scale", 0.8, by="demo")
    w_a = {"BTCUSDT": 0.21, "ETHUSDT": 0.16, "SOLUSDT": 0.12, "BNBUSDT": 0.07, "SUIUSDT": 0.06, "XRPUSDT": -0.05,
           "DOGEUSDT": -0.08, "ADAUSDT": -0.04}
    w_c = {"TRXUSDT": 0.11, "LTCUSDT": 0.09, "ATOMUSDT": 0.06, "BTCUSDT": 0.04, "AVAXUSDT": -0.10, "LINKUSDT": -0.09,
           "INJUSDT": -0.07, "DOGEUSDT": -0.03}
    per = {"A|mezcla|LS|N20": w_a, "C1|k7|N20": w_c}
    tot: dict[str, float] = {}
    tags: dict[str, list[str]] = {}
    for sid, ws in per.items():
        for sym, w in ws.items():
            tot[sym] = tot.get(sym, 0.0) + w * sleeves[sid]["alloc"] * 2 * 0.71
            tags.setdefault(sym, []).append(sid)
    pos = []
    for sym, w in tot.items():
        mark = PRICE[sym]
        entry = mark * (1 - math.copysign(rng.uniform(0.001, 0.03), w) * rng.choice((1, 1, -1)))
        notional = w * eq_now
        qty = notional / mark
        pos.append(("um", sym, qty, entry, mark, notional, w, qty * (mark - entry), ",".join(tags[sym]), now - 40_000))
    store.xm("INSERT INTO positions (venue, symbol, qty, entry, mark, notional, weight, upnl, sleeves, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)", pos)
    for back in (1, 0):
        ts = t_today - back * DAY_MS + 70_000
        store.xm("INSERT OR REPLACE INTO targets (ts, sleeve, symbol, weight) VALUES (?,?,?,?)",
                 [(ts, sid, sym, w * (0.9 if back else 1.0)) for sid, ws in per.items() for sym, w in ws.items()])
    oid = 0
    for back in range(21, -1, -1):
        ts0 = t_today - back * DAY_MS + 65_000
        for j, sym in enumerate(rng.sample(list(tot), k=rng.randint(4, 8))):
            oid += 1
            side = rng.choice(("BUY", "SELL"))
            px = PRICE[sym] * (1 + rng.gauss(0, 0.02))
            qty = abs(rng.uniform(0.004, 0.05) * eq_now / px)
            status = "FILLED"
            if oid % 37 == 0:
                status = "REJECTED"
            elif oid % 23 == 0:
                status = "SKIPPED"
            ts = ts0 + j * 900
            store.x("INSERT INTO orders (id, ts, venue, symbol, side, qty, price, type, status, client_id, exch_id, reason, mode) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (oid, ts, "um", sym, side, qty, px, "MARKET", status, f"demo-{oid}", f"D{oid:06d}" if status == "FILLED" else None,
                     "rebalanceo diario", "paper"))
            if status == "FILLED":
                store.x("INSERT INTO fills (ts, venue, symbol, side, qty, price, fee, realized, order_id, mode) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (ts + 180, "um", sym, side, qty, px, qty * px * 0.0005, rng.gauss(1.2, 9.0) if rng.random() < 0.6 else 0.0,
                         oid, "paper"))

    # un fill sin orden (liquidación de un símbolo delistado): el panel lo tiene que tolerar
    store.x("INSERT INTO fills (ts, venue, symbol, side, qty, price, fee, realized, order_id, mode) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (now - 30 * 3600 * 1000, "um", "FTMUSDT", "SELL", 412.0, 0.7312, 0.15, -3.4, None, "paper"))

    # ---- investigación: 64 configs + control nulo, con la forma que escribe helix.live.portfolio.save_research
    grid = grid_ids()
    picks = {"A": "A|mezcla|LS|N20", "B": "B|k7|rev|N40", "C1": "C1|k7|N20", "C2": "C2|thr5|k7", "D": "D|h1|N20"}
    accepted = {"A": True, "B": False, "C1": True, "C2": False, "D": False}
    is_base = {"A": 0.95, "B": 0.35, "C1": 1.15, "C2": 0.7, "D": 0.85}
    selection, rows = {}, []
    n_is = n_both = 0
    for cid, fam in grid + [("D|h1|N20|nulo", "D")]:
        nulo = cid.endswith("|nulo")
        pick = picks[fam] == cid
        s_is = rng.gauss(0.0 if nulo else is_base[fam], 0.25 if nulo else 0.4) + (0.55 if pick else 0)
        s_oos = s_is * rng.uniform(0.1, 0.8) + rng.gauss(0, 0.25)
        if pick:
            s_is = max(s_is, 1.12)
            s_oos = rng.uniform(0.72, 1.05) if accepted[fam] else rng.uniform(-0.2, 0.38)
        m_is, m_oos = _metrics(rng, s_is, 4.0), _metrics(rng, s_oos, 2.9)
        m_st, m_dl = _metrics(rng, s_oos - rng.uniform(0.25, 0.6), 2.9), _metrics(rng, s_oos * rng.uniform(0.7, 1.0), 2.9)
        if not nulo:
            n_is += s_is >= 1.0
            n_both += s_is >= 1.0 and s_oos >= 0.5
        params = {}
        if nulo:
            family, verdict = "D (control nulo)", "control"
        else:
            family = fam
            verdict = ("ACEPTADA" if accepted[fam] else "elegida, rechazada") if pick else "no elegida"
        if pick and not nulo:
            checks = {k: True for k in CHECKS}
            if not accepted[fam]:
                checks["2_oos_sharpe"] = False
                checks["4_oos_demora"] = fam != "B"
                checks["3_oos_estres"] = m_st["total"] > 0
            params = {"checks": checks}
            selection[fam] = {"pick": cid, "plateau_ok": True, "is_sharpe": s_is, "checks": checks, "accepted": accepted[fam]}
        rows.append((cid, family, json.dumps(params), json.dumps(m_is), json.dumps(m_oos),
                     json.dumps({"stress": m_st, "delay": m_dl}), verdict, now - 3 * HOUR_MS))
    store.xm("INSERT INTO research (id, family, params, is_m, oos_m, stress_m, verdict, updated_at) VALUES (?,?,?,?,?,?,?,?)", rows)
    by_cid = {r[0]: r for r in rows}
    cases = lambda m: {"completo": {k: m[k] for k in ("sharpe", "cagr", "vol", "maxdd", "total")},
                       "menos_35": {"sharpe": m["sharpe"] * 0.62, "cagr": m["cagr"] * 0.6, "vol": m["vol"] * 0.65, "maxdd": m["maxdd"] * 0.8, "total": m["total"] * 0.6},
                       "cero": {"sharpe": -20.0, "cagr": -0.03, "vol": 0.0015, "maxdd": -0.09, "total": -0.085}}
    extra = {"picks": {}, "hour_robustness": {}, "carry_liquidation": {"BTCUSDT": {"peor_suba_1d": 0.25, "fecha": "2020-03-13", "dias_en_posicion": 0.9},
                                                                       "ETHUSDT": {"peor_suba_1d": 0.31, "fecha": "2021-01-03", "dias_en_posicion": 0.9}},
             "false_positive": {"p_una": 0.032, "p_al_menos_una": 0.122, "sharpe_esperado_sin_edge": -0.58, "error_estandar": 0.59}}
    for fam, cid in picks.items():
        m_is, m_oos = json.loads(by_cid[cid][3]), json.loads(by_cid[cid][4])
        sel = selection[fam]
        sel["neighbors"] = [c for c, f in grid if f == fam and c != cid][:3]
        sel["neighbors_oos_sharpe"] = [json.loads(by_cid[c][4])["sharpe"] for c in sel["neighbors"]]
        so = m_oos["sharpe"]
        extra["picks"][cid] = {
            "by_year": [{"year": y, "ret": rng.gauss(0.16 if y < 2024 else 0.1 * so, 0.14), "sharpe": rng.gauss(1.1 if y < 2024 else so, 0.6),
                         "maxdd": -rng.uniform(0.06, 0.24), "gross": rng.uniform(0.05, 0.3), "funding": rng.uniform(-0.03, 0.04),
                         "cost": rng.uniform(0.01, 0.05)} for y in range(2020, 2027)],
            "three_cases_oos": cases(m_oos), "three_cases_is": cases(m_is),
            "bootstrap_oos": {"sharpe_p5_p25_p50_p75_p95": [so - 0.95, so - 0.4, so, so + 0.38, so + 0.93],
                              "cagr_p5_p25_p50_p75_p95": [m_oos["cagr"] - 0.18, m_oos["cagr"] - 0.07, m_oos["cagr"], m_oos["cagr"] + 0.07, m_oos["cagr"] + 0.2],
                              "prob_sharpe_le_0": max(0.01, min(0.9, 0.5 - 0.42 * so)), "prob_cagr_le_0": max(0.01, min(0.9, 0.55 - 0.42 * so))},
            "is_active_from": "2020-04-02", "is_active_sharpe": m_is["sharpe"] + 0.04}
        if fam in ("A", "B", "C1"):
            extra["hour_robustness"][cid] = {f"{hh:02d}": {"IS": {"sharpe": m_is["sharpe"] + rng.gauss(0, 0.12), "cagr": m_is["cagr"] + rng.gauss(0, 0.02), "maxdd": m_is["maxdd"]},
                                                          "OOS": {"sharpe": so + rng.gauss(0, 0.15), "cagr": m_oos["cagr"] + rng.gauss(0, 0.02), "maxdd": m_oos["maxdd"]}}
                                             for hh in range(0, 24, 4)}
        if fam in ("A", "B"):
            extra.setdefault("band_sensitivity", {})[cid] = {
                str(b): {"IS": {"sharpe": m_is["sharpe"] + rng.gauss(0, 0.02), "cagr": m_is["cagr"], "maxdd": m_is["maxdd"],
                                "turnover_yr": 128.0 * (1 - 6 * b), "cost_yr": 0.102 * (1 - 6 * b)},
                         "OOS": {"sharpe": so + rng.gauss(0, 0.03), "cagr": m_oos["cagr"] + rng.gauss(0, 0.004), "maxdd": m_oos["maxdd"],
                                 "turnover_yr": 131.0 * (1 - 6 * b), "cost_yr": 0.107 * (1 - 6 * b)}}
                for b in (0, 0.0025, 0.005, 0.01, 0.02)}
    store.set("research_summary", {"selection": selection, "base_rate": {"pasan_IS": int(n_is), "pasan_IS_y_OOS": int(n_both), "total": len(grid)},
                                   "protocol": {"IS": ["2020-01-01", "2024-01-01"], "OOS": ["2024-01-01", "2026-12-01"],
                                                "accept": {"is_sharpe": 1.0, "oos_sharpe": 0.5, "delay_keep": 0.7, "plateau": 0.7},
                                                "kw": {"target_vol": 0.2, "lev_cap": 2.0, "wmax": 0.25}, "configs": len(grid)},
                                   "panel": {"steps": 2647, "symbols": 930, "t0": 1567382400000, "t1": now},
                                   "extra": extra, "demo": True}, by="demo")
    nq = RESULTS_DIR / "nq_on_qqq.json"
    if nq.exists():                       # este sí es un resultado real del repo (no es demo)
        store.set("nq_on_qqq", json.loads(nq.read_text(encoding="utf-8")), by="demo")

    # ---- modelos
    raw = {f: max(0.0002, rng.expovariate(1 / 0.006)) for f in FEATURES}
    for f, boost in (("xs_fund_7", 0.034), ("ret_7_vs_btc", 0.027), ("xs_ret_30", 0.022), ("vol_ratio_7_30", 0.017), ("fund_30", 0.014)):
        raw[f] = boost
    raw["mkt_breadth_30"] = -0.0011       # una importancia negativa: permutarla mejora, o sea ruido
    store.x("INSERT INTO models (name, trained_at, train_rows, metrics, importance, status, path) VALUES (?,?,?,?,?,?,?)",
            ("hgb_rank_h1", now - 6 * DAY_MS, 412_380,
             json.dumps({"ic_is": 0.058, "ic_oos": 0.031, "ic_nulo": 0.002, "t_ic_oos": 4.1, "folds": 34, "horizon_days": 1, "universo": 20,
                         "sharpe_is": 1.23, "sharpe_oos": 0.81, "config": "D|h1|N20"}),
             json.dumps(raw), "champion", ""))
    store.x("INSERT INTO models (name, trained_at, train_rows, metrics, importance, status, path) VALUES (?,?,?,?,?,?,?)",
            ("hgb_rank_h3", now - 6 * DAY_MS + 3_000_000, 409_950,
             json.dumps({"ic_is": 0.061, "ic_oos": 0.019, "ic_nulo": 0.004, "t_ic_oos": 2.2, "folds": 34, "horizon_days": 3, "universo": 20,
                         "sharpe_is": 0.9, "sharpe_oos": 0.4, "config": "D|h3|N20"}),
             json.dumps({f: v * rng.uniform(0.3, 1.4) for f, v in raw.items()}), "sombra", ""))
    store.x("INSERT INTO models (name, trained_at, train_rows, metrics, importance, status, path) VALUES (?,?,?,?,?,?,?)",
            ("hgb_rank_h1_N40", now - 6 * DAY_MS, None,
             json.dumps({"ic_is": 0.055, "ic_oos": 0.027, "ic_nulo": 0.001, "t_ic_oos": 3.0, "folds": 33, "horizon_days": 1, "universo": 40,
                         "sharpe_is": 0.6, "sharpe_oos": 0.2, "config": "D|h1|N40"}),
             json.dumps({f: v * rng.uniform(0.6, 1.2) for f, v in raw.items()}), "rechazado", ""))
    store.set("ml_live", {"status": "sombra (no opera)", "horizon_days": 3, "fits": 14, "ic_30d": 0.021, "ic_90d": 0.027, "ic_365d": 0.024,
                          "ts": t_today, "train_rows": 94_379,
                          "top_features": sorted(((f, round(v, 5)) for f, v in raw.items()), key=lambda kv: -abs(kv[1]))[:8]}, by="demo")
    store.set("market_context", {"label": "lateral", "fuente": "regla (BTC 30 d y volatilidad)", "btc_ret_1d": 0.0108, "btc_ret_7d": -0.0205,
                                 "btc_ret_30d": 0.0641, "btc_vol_30d": 0.4529, "amplitud_30d": 0.55, "dispersion_30d": 1.37,
                                 "funding_anual_universo": 0.091, "universo": ASSETS, "ts": t_today}, by="demo")

    # ---- eventos y decisiones
    ev = [
        (now - 3 * DAY_MS, "info", "runner", "start", "corredor iniciado en modo paper"),
        (now - 2 * DAY_MS - 5 * HOUR_MS, "warn", "feed", "sync_error", "INJUSDT: reintento 2 de 3 al bajar velas"),
        (now - 2 * DAY_MS, "info", "runner", "rebalance", "diario: 7 órdenes, 14 objetivos"),
        (now - DAY_MS - 9 * HOUR_MS, "warn", "risk", "pause_day", "pérdida del día -4.12% supera el límite 4.00%"),
        (now - DAY_MS - 8 * HOUR_MS, "info", "runner", "skip", "sin operar: pausa automática por límite diario"),
        (now - DAY_MS, "info", "runner", "rebalance", "diario: 6 órdenes, 14 objetivos"),
        (now - 20 * HOUR_MS, "error", "runner", "order_error", "FILUSDT BUY 41.2: mínimo nocional no alcanzado"),
        (now - 6 * HOUR_MS, "info", "settings", "change", "llm_risk_scale = 0.8 (llm)"),
        (now - 6 * HOUR_MS, "info", "supervisor", "review", "revisión (claude_code): ajustar_escala"),
        (now - 6 * HOUR_MS, "warn", "supervisor", "alert", "Funding agregado en percentil 96: antecedente de reversiones bruscas en altcoins"),
        (t_today + 70_000, "info", "runner", "rebalance", "diario: 8 órdenes, 14 objetivos"),
        (now - 50 * 60_000, "info", "settings", "change", "risk_scale = 1.0 (human)"),
    ]
    for ts, lvl, src, kind, msg in ev:
        store.event(lvl, src, kind, f"{TAG} {msg}", {"demo": True}, ts=ts)
    dec = [
        (now - DAY_MS - 9 * HOUR_MS, "risk", "pause_day", {"day": "ayer"}, "pérdida del día -4.12% supera el límite 4.00%", True, ""),
        (now - 6 * HOUR_MS + 1, "llm", "ajustar_escala", {"llm_risk_scale": 0.8},
         "El funding agregado saltó a su percentil 96 y la amplitud del mercado cae: antecedente de reversiones bruscas. "
         "Bajo mi escala de riesgo a 0,8 hasta la próxima revisión.", True, "claude_code"),
        (now - 6 * HOUR_MS, "llm", "review", {"risk": {"action": "ajustar_escala", "llm_risk_scale": 0.8}, "regime": {"label": "lateral", "confidence": 0.6}, "note": "llm_risk_scale = 0.8"},
         "Sistema dentro de parámetros. La manga de carry aporta el 61 % del P&L de la semana; tendencia plana. "
         "Vigilar la correlación entre mangas: subió de 0,12 a 0,31.", True, "claude_code"),
        (now - 50 * 60_000, "human", "set", {"risk_scale": 1.0}, "vuelvo la escala a 1 después de revisar", True, ""),
        (now - 5 * DAY_MS, "llm", "note", {"lesson": "lec_funding_extremo"},
         "Registro la lección: funding extremo precede reversiones en altcoins de baja liquidez.", True, "claude_code"),
    ]
    for ts, actor, action, params, why, applied, backend in dec:
        store.decision(actor, action, params, f"{TAG} {why}", applied, backend=backend,
                       usage={"input_tokens": 5120, "output_tokens": 410} if actor == "llm" else None, ts=ts)

    # ---- grafo de conocimiento (todas las clases de nodo que escribe el sistema + una desconocida)
    node, edge = store.node, store.edge
    for fam, label in FAMILIES.items():
        node(f"family:{fam}", "family", label, 3.0, {"configs": sum(1 for _, f in grid if f == fam), "elegida": picks[fam],
                                                     "aceptada": accepted[fam]})
    by_id = {r[0]: r for r in rows}
    for cid, fam in grid:
        r = by_id[cid]
        node(f"config:{cid}", "config", cid, 2.2 if picks[fam] == cid else 1.0,
             {"veredicto": r[6], "sharpe_is": round(json.loads(r[3])["sharpe"], 2), "sharpe_oos": round(json.loads(r[4])["sharpe"], 2)})
        edge(f"family:{fam}", f"config:{cid}", "contiene")
    for sid, cfg in sleeves.items():
        node(f"sleeve:{sid}", "sleeve", f"Manga {sid}", 3.2, {"alloc": cfg["alloc"], "enabled": cfg["enabled"]})
        edge(f"config:{sid}", f"sleeve:{sid}", "opera_como", 2.0)
    for sym in ASSETS:
        node(f"asset:{sym}", "asset", sym.replace("USDT", ""), 1.0 + 6 * abs(tot.get(sym, 0.0)),
             {"simbolo": sym, "peso": round(tot.get(sym, 0.0), 4)})
    for sid, ws in per.items():
        for sym, w in ws.items():
            edge(f"sleeve:{sid}", f"asset:{sym}", "largo" if w > 0 else "corto", abs(w) * 6)
    node("instrument:um_perp", "instrument", "Perpetuos USDⓈ-M", 2.4, {"venue": "Binance Futures", "margen": "USDT"})
    node("instrument:tradfi_perp", "instrument", "QQQUSDT (perp TradFi)", 1.6, {"subyacente": "ETF Nasdaq-100", "desde": "2026-04-06"})
    for sym in ASSETS:
        edge("instrument:um_perp", f"asset:{sym}", "lista", 0.5)
    for did, label, data in (("data:klines_1h", "Velas 1 h", {"fuente": "data.binance.vision"}),
                             ("data:funding", "Funding", {"fuente": "data.binance.vision"}),
                             ("data:premium", "Precio de marca", {"fuente": "API pública"})):
        node(did, "data", label, 1.8, data)
    node("model:hgb_rank_h1", "model", "hgb_rank_h1 (campeón)", 3.0, {"ic_oos": 0.031, "estado": "champion"})
    node("model:hgb_rank_h3", "model", "hgb_rank_h3 (sombra)", 1.8, {"ic_oos": 0.019, "estado": "sombra"})
    for f in FEATURES:
        node(f"feature:{f}", "feature", f, 1.0 + 60 * max(0.0, raw[f]), {"importancia": round(raw[f], 5)})
        edge(f"feature:{f}", "model:hgb_rank_h1", "alimenta", 0.5 + 40 * max(0.0, raw[f]))
        src = "data:funding" if "fund" in f else "data:klines_1h"
        edge(src, f"feature:{f}", "deriva", 0.5)
    edge("model:hgb_rank_h1", "family:D", "predice_para", 1.5)
    edge("model:hgb_rank_h3", "family:D", "predice_para", 1.0)
    edge("data:premium", "instrument:um_perp", "marca", 0.6)
    for rid, label, data in (("regime:alcista", "Tendencia alcista", {"dias_30": 12}), ("regime:lateral", "Lateral", {"dias_30": 14}),
                             ("regime:estres", "Estrés / desapalancamiento", {"dias_30": 4})):
        node(rid, "regime", label, 2.0, data)
    edge("regime:alcista", "family:A", "favorece", 1.2)
    edge("regime:lateral", "family:C1", "favorece", 1.2)
    edge("regime:estres", "family:A", "perjudica", 1.0)
    for kid, label, data in (("risk:daily", "Límite diario 4 %", {"ajuste": "daily_loss_limit"}),
                             ("risk:kill", "Interruptor por caída 25 %", {"ajuste": "drawdown_kill"}),
                             ("risk:wcap", "Tope por activo 25 %", {"ajuste": "weight_cap"}),
                             ("risk:lev", "Apalancamiento bruto 2×", {"ajuste": "gross_leverage_cap"})):
        node(kid, "risk", label, 2.0, data)
        for sid in sleeves:
            edge(kid, f"sleeve:{sid}", "limita", 0.8)
    lessons = (
        ("lesson:funding_extremo", "Funding extremo precede reversiones en altcoins de baja liquidez", ["regime:estres", "feature:xs_fund_7"]),
        ("lesson:costos_qqq", "Los módulos de NQMaster no cubren el costo sobre QQQUSDT: el edge bruto es menor que la comisión", ["instrument:tradfi_perp"]),
        ("lesson:demora", "Una hora de demora en la ejecución casi no cambia el resultado del carry", ["family:C1"]),
        ("lesson:correlacion", "La correlación entre mangas sube en caídas: no sumar apalancamiento en estrés", ["regime:estres", "risk:lev"]),
        ("lesson:ml_nulo", "El control nulo del ML da IC ≈ 0: la señal no es un artefacto del armado de datos", ["model:hgb_rank_h1"]),
        ("lesson:reversion", "La reversión de sección cruzada pasa IS y falla OOS: no se opera", ["family:B"]),
    )
    for lid, label, links in lessons:
        node(lid, "lesson", f"{TAG} {label}", 2.0, {"detail": f"{TAG} detalle de ejemplo: qué se observó y por qué importa para operar.",
                                                    "evidence": f"{TAG} evidencia de ejemplo (números del backtest o del replay).",
                                                    "source": "supervisor" if "funding" in lid or "correl" in lid else "investigación"})
        for dst in links:
            edge(lid, dst, "sobre", 1.0)
    for i, (ts, actor, action, params, why, applied, backend) in enumerate(dec):
        did = f"decision:{i + 1}"
        node(did, "decision", f"{actor}: {action}", 1.6, {"motivo": f"{TAG} {why}", "aplicada": applied})
        edge(did, "risk:daily" if actor == "risk" else "sleeve:A|mezcla|LS|N20", "afecta", 0.8)
    edge("decision:2", "lesson:funding_extremo", "se_apoya_en", 1.2)
    experiments = (
        ("experiment:rebalance_hora", "Rebalanceo a otras horas (00/04/08/12/16/20 UTC)", {"status": "terminado", "resultado": "sin diferencia material"}, ["family:A", "family:C1"]),
        ("experiment:costos_doble", "Costos al doble sobre las mangas elegidas", {"status": "terminado", "resultado": "2 de 5 siguen positivas"}, ["sleeve:A|mezcla|LS|N20", "sleeve:C1|k7|N20"]),
        ("experiment:ml_h3", "Horizonte de 3 días para el modelo de ranking", {"status": "propuesto", "hypothesis": f"{TAG} un horizonte de 3 días reduce la rotación sin perder IC.", "test": f"{TAG} walk-forward con purga de 3 días y control nulo."}, ["model:hgb_rank_h3"]),
        ("experiment:nq_qqq", "Módulos de NQMaster sobre QQQUSDT con comisiones reales", {"status": "terminado", "resultado": "no pasa"}, ["instrument:tradfi_perp", "lesson:costos_qqq"]),
    )
    for xid, label, data, links in experiments:
        node(xid, "experiment", f"{TAG} {label}", 1.8, data)
        for dst in links:
            edge(xid, dst, "prueba", 1.0)
    node("nota:demo", "nota", f"{TAG} clase de nodo desconocida", 1.2, {"para": "verificar que el panel dibuja clases nuevas"})
    edge("nota:demo", "family:A", "comenta", 0.5)

    store.set("supervisor_report", {"ts": now - 6 * HOUR_MS, "applied": True, "note": "llm_risk_scale = 0.8",
                                    "usage": {"backend": "claude_code", "input_tokens": 5120, "output_tokens": 410},
                                    "out": {
                                        "assessment": f"{TAG} Sistema dentro de parámetros. La manga de carry aporta el 61 % del P&L de la semana; "
                                                      "tendencia plana. El funding agregado está en su percentil 96.",
                                        "regime": {"label": "lateral", "confidence": 0.6, "evidence": f"{TAG} BTC +6,4 % en 30 días con amplitud 55 %."},
                                        "risk": {"action": "ajustar_escala", "llm_risk_scale": 0.8, "reason": f"{TAG} funding extremo: bajo mi escala a 0,8."},
                                        "alerts": [{"severity": "aviso", "title": f"{TAG} Funding en percentil 96", "detail": "Antecedente de reversiones bruscas en altcoins."},
                                                   {"severity": "info", "title": f"{TAG} Correlación entre mangas", "detail": "Subió de 0,12 a 0,31 en dos semanas."}],
                                        "lessons": [{"title": f"{TAG} Funding extremo precede reversiones", "detail": "Detalle de ejemplo.", "evidence": "Evidencia de ejemplo.",
                                                     "related": ["feature:xs_fund_7"]}],
                                        "experiments": [{"title": f"{TAG} Tope de peso dinámico con funding extremo", "hypothesis": "Reduce la caída sin bajar el Sharpe.",
                                                         "test": "Replay 2024-26 con tope 15 % cuando el funding supera el percentil 90."}],
                                        "questions": [f"{TAG} ¿Querés que el interruptor por caída quede en 25 % o lo bajamos a 20 %?"]}}, by="demo")

    # ---- latidos
    store.beat("runner", {"mode": "paper", "equity": eq_now, "positions": len(pos)})
    store.x("INSERT OR REPLACE INTO heartbeat (component, ts, info) VALUES (?,?,?)",
            ("supervisor", now - 6 * HOUR_MS, json.dumps({"backend": "claude_code"})))
    store.x("INSERT OR REPLACE INTO heartbeat (component, ts, info) VALUES (?,?,?)",
            ("feed", now - 41 * 60_000, json.dumps({"symbols": 312})))
    store.set("last_rebalance", {"ts": t_today + 70_000, "day": today.strftime("%Y-%m-%d"), "orders": 8, "targets": 14}, by="demo")
    return {"days": len(daily), "snapshots": len(eq_rows), "positions": len(pos), "configs": len(grid),
            "nodes": store.q("SELECT COUNT(*) AS n FROM kg_nodes")[0]["n"], "edges": store.q("SELECT COUNT(*) AS n FROM kg_edges")[0]["n"]}


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1 or args[0].startswith("-"):
        print("uso: python -m helix.panel.demo_seed <ruta de la base sqlite de demo>")
        return 2
    path = Path(args[0])
    store = Store(path)
    try:
        info = seed(store)
    except RuntimeError as e:
        print(f"no se escribió nada: {e}")
        return 1
    finally:
        store.close()
    print(f"base de DEMO escrita en {path}: {info}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
