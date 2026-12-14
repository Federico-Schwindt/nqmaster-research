"""Corredor: marca la cartera, controla el riesgo y lleva las posiciones a los pesos objetivo.

El mismo código corre en tres modos:
  replay   historia real paso a paso (prueba de integración y demo del panel)
  paper    precios en vivo, órdenes simuladas
  testnet / live   órdenes reales por el adaptador de Binance
"""
from __future__ import annotations

import datetime as dt
import os
import time

import numpy as np

from .. import settings as ST
from ..config import HOUR_MS
from ..exchange.base import Broker, round_qty
from ..store import Store
from . import risk as RK


def day_of(ms: int) -> str:
    return dt.datetime.fromtimestamp(ms / 1000, dt.UTC).strftime("%Y-%m-%d")


class Runner:
    def __init__(self, store: Store, broker: Broker):
        self.store, self.broker = store, broker
        self.risk = RK.RiskState.load(store.get("risk_state"))
        self._last_gross = 0.0
        self._day_fees = self._day_funding = self._day_turnover = 0.0
        self._day_trades = 0
        self._last_funding_total = getattr(broker, "funding_paid", 0.0)
        self._seq = 0

    # ------------------------------------------------------------------ estado
    def settings(self) -> dict:
        return ST.load(self.store)

    def _save_risk(self) -> None:
        self.store.set("risk_state", self.risk.__dict__)

    def mark(self, now_ms: int, write_equity: bool = True) -> float:
        """Valúa la cartera, guarda posiciones y equity, aplica los límites de riesgo."""
        s = self.settings()
        eq = float(self.broker.equity())
        pos = self.broker.positions()
        gross = sum(abs(p.notional) for p in pos.values())
        net = sum(p.notional for p in pos.values())
        upnl = sum(p.upnl for p in pos.values())
        day = day_of(now_ms)
        if self.store.get("risk_rebase"):                    # depósito o retiro declarado por el humano
            self.risk.peak_equity = self.risk.day_start_equity = self.risk.last_equity = eq
            self.store.x("DELETE FROM settings WHERE key='risk_rebase'")
            self.store.event("warn", "risk", "rebase", f"referencia de drawdown reiniciada en {eq:.2f}", ts=now_ms)
        if self.risk.day and day != self.risk.day:
            self.close_day(self.risk.day, self.risk.last_equity or eq)
        for action, why in RK.check_equity(self.risk, eq, day, s):
            if action == "kill" and not s.get("kill"):
                self.store.set("kill", True, by="risk")
                self.store.decision("risk", "kill", {}, why, True, ts=now_ms)
                self.store.event("error", "risk", "kill", why, ts=now_ms)
            elif action == "pause_day":
                self.store.decision("risk", "pause_day", {"day": day}, why, True, ts=now_ms)
                self.store.event("warn", "risk", "pause_day", why, ts=now_ms)
        self._save_risk()
        sleeves = self._pos_sleeves if hasattr(self, "_pos_sleeves") else {}
        self.store.x("DELETE FROM positions")
        self.store.xm("INSERT INTO positions (venue, symbol, qty, entry, mark, notional, weight, upnl, sleeves, updated_at) VALUES ('um',?,?,?,?,?,?,?,?,?)",
                      [(p.symbol, p.qty, p.entry, p.mark, p.notional, p.notional / eq if eq else 0.0, p.upnl, sleeves.get(p.symbol), now_ms)
                       for p in pos.values()])
        if write_equity:
            self.store.x("INSERT OR REPLACE INTO equity (ts, equity, gross, net, upnl, mode) VALUES (?,?,?,?,?,?)",
                         (now_ms, eq, gross / eq if eq else 0.0, net / eq if eq else 0.0, upnl, self.broker.mode))
        self._last_gross = gross / eq if eq else 0.0
        self.store.beat("runner", {"mode": self.broker.mode, "equity": eq, "positions": len(pos)})
        return eq

    def close_day(self, day: str, equity_end: float) -> None:
        start = self.risk.day_start_equity or equity_end
        fund_total = getattr(self.broker, "funding_paid", 0.0)
        funding = -(fund_total - self._last_funding_total)
        self._last_funding_total = fund_total
        pnl = equity_end - start
        self.store.x("INSERT OR REPLACE INTO daily (date, equity, pnl, ret, fees, funding, turnover, trades, gross) VALUES (?,?,?,?,?,?,?,?,?)",
                     (day, equity_end, pnl, pnl / start if start else 0.0, self._day_fees, funding, self._day_turnover, self._day_trades, self._last_gross))
        self._day_fees = self._day_turnover = 0.0
        self._day_trades = 0

    # ------------------------------------------------------------------ órdenes
    def _send(self, now_ms: int, sym: str, side: str, qty: float, reduce_only: bool, mark: float, reason: str, eq: float) -> bool:
        """Una orden a mercado con su registro. Una orden rechazada no frena al resto: queda en la bitácora."""
        self._seq += 1
        cid = f"hx{dt.datetime.fromtimestamp(now_ms / 1000, dt.UTC):%y%m%d%H}-{sym[:14]}-{self._seq % 100000}"
        oid = self.store.x("INSERT INTO orders (ts, venue, symbol, side, qty, price, ref, type, status, client_id, reason, mode) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                           (now_ms, "um", sym, side, qty, mark, mark, "MARKET", "NEW", cid, reason, self.broker.mode))
        try:
            fill = self.broker.market_order(sym, side, qty, reduce_only=reduce_only, client_id=cid)
        except Exception as e:
            self.store.x("UPDATE orders SET status='REJECTED' WHERE id=?", (oid,))
            self.store.event("error", "runner", "order_error", f"{sym} {side} {qty}: {str(e)[:200]}", ts=now_ms)
            return False
        if fill is None:
            self.store.x("UPDATE orders SET status='SKIPPED' WHERE id=?", (oid,))
            return False
        self.store.x("UPDATE orders SET status='FILLED', exch_id=?, price=? WHERE id=?", (fill.exch_id, fill.price, oid))
        self.store.x("INSERT INTO fills (ts, venue, symbol, side, qty, price, fee, realized, order_id, mode) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (now_ms, "um", sym, side, fill.qty, fill.price, fill.fee, fill.realized, oid, self.broker.mode))
        self._day_fees += fill.fee
        self._day_turnover += abs(fill.qty * fill.price) / eq if eq else 0.0
        self._day_trades += 1
        return True

    def check_stops(self, now_ms: int) -> int:
        """Stop de catástrofe (anexo G): cierra la posición que va `position_stop` en contra desde el último rebalanceo.
        No se reabre hasta el rebalanceo siguiente. Solo en vivo: el replay diario no ve el intradía."""
        s = self.settings()
        x = float(s.get("position_stop", 0.0))
        st = self.store.get("stop_ref") or {}
        ref = st.get("ref") or {}
        if x <= 0.0 or not ref:
            return 0
        eq, n = float(self.broker.equity()), 0
        for sym, p in list(self.broker.positions().items()):
            r0 = ref.get(sym)
            if not r0 or not p.mark:
                continue
            adv = (p.mark / r0 - 1.0) * (-1.0 if p.qty > 0 else 1.0)
            if adv < x:
                continue
            ok = self._send(now_ms, sym, "SELL" if p.qty > 0 else "BUY", abs(p.qty), True, p.mark, "stop de catástrofe", eq)
            why = f"{sym}: {adv:.0%} en contra desde el rebalanceo (tope {x:.0%}); {'posición cerrada' if ok else 'no se pudo cerrar, se reintenta'}"
            self.store.decision("risk", "position_stop", {"symbol": sym, "adverse": round(adv, 4)}, why, ok, ts=now_ms)
            self.store.event("warn" if ok else "error", "risk", "position_stop", why, ts=now_ms)
            if ok:
                ref.pop(sym, None)
                n += 1
        if n:
            self.store.set("stop_ref", {**st, "ref": ref})
        return n

    def rebalance(self, now_ms: int, targets: dict[str, float], per_sleeve: dict[str, dict[str, float]] | None = None,
                  reason: str = "rebalanceo") -> dict:
        """Lleva la cartera a `targets` (fracción del capital por símbolo). Devuelve un resumen."""
        s = self.settings()
        day = day_of(now_ms)
        if s.get("kill"):
            targets, reason = {}, "interruptor: cerrar todo"
        else:
            ok, why = RK.trading_allowed(self.risk, day, s)
            if not ok:
                self.store.event("info", "runner", "skip", f"sin operar: {why}", ts=now_ms)
                return {"orders": 0, "skipped": why}
            targets = RK.clamp_targets(targets, s)
        eq = float(self.broker.equity())
        pos = self.broker.positions()
        marks = self.broker.marks(sorted(set(targets) | set(pos)))
        band = float(s.get("no_trade_band", 0.0)) * eq
        plan = []
        for sym in sorted(set(targets) | set(pos)):
            m = marks.get(sym) or (pos[sym].mark if sym in pos else None)
            if not m:
                continue
            cur = pos[sym].qty if sym in pos else 0.0
            tgt_w = targets.get(sym, 0.0)
            f = self.broker.filters(sym)
            tgt = round_qty(tgt_w * eq / m, f.step)
            d = tgt - cur
            closing = tgt == 0.0 and cur != 0.0
            if d == 0.0 or (not closing and abs(d * m) < max(band, f.min_notional)):
                continue
            reduce_only = closing or (cur != 0.0 and (cur > 0) == (tgt > 0) and abs(tgt) < abs(cur))
            plan.append((sym, "BUY" if d > 0 else "SELL", abs(d), reduce_only, m, cur))
        plan.sort(key=lambda p: (not p[3], p[0]))            # primero lo que reduce riesgo
        n_ok = sum(self._send(now_ms, sym, side, qty, ro, m, reason, eq) for sym, side, qty, ro, m, cur in plan)
        if not s.get("kill"):                                # referencia del stop por posición: precio de este rebalanceo
            self.store.set("stop_ref", {"day": day, "ref": {k: p.mark for k, p in self.broker.positions().items() if p.mark}})
        if per_sleeve is not None:
            rows = [(now_ms, sid, sym, w) for sid, ws in per_sleeve.items() for sym, w in ws.items()]
            self.store.xm("INSERT OR REPLACE INTO targets (ts, sleeve, symbol, weight) VALUES (?,?,?,?)", rows)
            tags: dict[str, list[str]] = {}
            for sid, ws in per_sleeve.items():
                for sym in ws:
                    tags.setdefault(sym, []).append(sid)
            self._pos_sleeves = {k: ",".join(v) for k, v in tags.items()}
        self.store.set("last_rebalance", {"ts": now_ms, "day": day, "orders": n_ok, "targets": len(targets)})
        self.store.event("info", "runner", "rebalance", f"{reason}: {n_ok} órdenes, {len(targets)} objetivos", ts=now_ms)
        return {"orders": n_ok, "planned": len(plan)}


# ---------------------------------------------------------------------- replay
def replay(store: Store, sp, W: np.ndarray, rank: np.ndarray, r0: int, r1: int, cash: float,
           per: dict[str, np.ndarray] | None = None, cost=None, on_step=None, filters: dict | None = None) -> Runner:
    """Pasa la historia real por el corredor y el broker de papel (misma ruta de código que el vivo)."""
    from ..exchange.paper import PaperBroker
    from ..research.engine import CostModel
    cost = cost or CostModel()
    side = cost.per_side(rank)
    br = PaperBroker(cash, fee=cost.fee * cost.mult, slip_bps=0.0)
    br.mode = "replay"
    if filters:                                              # mínimos y pasos reales del exchange (cuentas chicas)
        br._filters = dict(filters)
    run = Runner(store, br)
    for r in range(r0, r1):
        now = int(sp.t[r])
        px = sp.px[r]
        if r > r0:                                           # funding del período anterior, sobre el nocional vigente
            for sym, p in list(br.positions().items()):
                i = sp.sym.index(sym)
                g = sp.G[r - 1, i]
                if g:
                    br.cash += -p.qty * sp.px[r - 1, i] * g
                    br.funding_paid += p.qty * sp.px[r - 1, i] * g
        for sym, p in list(br.positions().items()):          # delistados: se liquidan al último precio
            i = sp.sym.index(sym)
            if not np.isfinite(px[i]):
                f = br.settle(sym, float(sp.last[r, i]))
                if f:
                    run._day_fees += f.fee
                    store.x("INSERT INTO fills (ts, venue, symbol, side, qty, price, fee, realized, order_id, mode) VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (now, "um", sym, f.side, f.qty, f.price, f.fee, f.realized, None, br.mode))
                store.event("warn", "runner", "delist", f"{sym} dejó de cotizar: liquidado a {sp.last[r, i]:.6g}", ts=now)
        ok = np.isfinite(px)
        br.set_marks({sp.sym[i]: float(px[i]) for i in np.flatnonzero(ok)})
        br.slip_of = {sp.sym[i]: float(side[r, i] - cost.fee * cost.mult) for i in np.flatnonzero(ok & np.isfinite(side[r]))}
        if r > r0:
            run.mark(now - 1, write_equity=False)            # cierre del día anterior: el P&L queda en su fecha
        run.mark(now)
        tg = {sp.sym[i]: float(W[r, i]) for i in np.flatnonzero((np.abs(W[r]) > 1e-9) & ok)}
        ps = {k: {sp.sym[i]: float(v[r, i]) for i in np.flatnonzero((np.abs(v[r]) > 1e-9) & ok)} for k, v in (per or {}).items()}
        run.rebalance(now, tg, ps)
        if on_step:
            on_step(run, r)
    return run                                               # el último día queda abierto: todavía no cerró


# ---------------------------------------------------------------------- vivo
def make_broker(store: Store, s: dict):
    """Arma el broker del modo configurado. Devuelve (broker, cliente de datos)."""
    from ..config import STATE_DIR
    from ..exchange.binance import LIVE, BinanceBroker, BinanceUM, exchange_meta
    from ..exchange.paper import PaperBroker
    import json
    mode = s["mode"]
    if mode == "paper":
        client = BinanceUM(base=os.environ.get("HELIX_BINANCE_BASE") or LIVE)      # solo datos públicos, sin claves
        br = PaperBroker(float(s["capital_base"]))
        br.load(store.get("paper_state"))
        filters, types = exchange_meta(client)
        br.set_filters(filters)
        br.types = types
    else:
        if mode == "live" and os.environ.get("HELIX_ALLOW_LIVE") != "1":
            raise RuntimeError("modo live bloqueado: definí HELIX_ALLOW_LIVE=1 en el .env del servidor")
        client = BinanceUM.from_env(mode)
        br = BinanceBroker(client, mode)
        br.load_filters()
        types = br.symbol_types()
        bad = [(n, d) for n, ok, d in br.doctor() if not ok]
        if bad:
            raise RuntimeError("el diagnóstico no pasa: " + "; ".join(f"{n}: {d}" for n, d in bad))
        try:                                                # la comisión que registra cada fill es la de esta cuenta, no la de tabla
            br.fee = float(client.commission_rate("BTCUSDT")["takerCommissionRate"])
            store.event("info", "runner", "fee", f"comisión taker de la cuenta: {br.fee * 100:.4f} %")
        except Exception as e:
            store.event("warn", "runner", "fee", f"no pude leer la comisión de la cuenta, uso {br.fee * 100:.3f} %: {str(e)[:120]}")
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    (STATE_DIR / "symbol_types.json").write_text(json.dumps(types))
    return br, client, types


class Live:
    """Un ciclo = marcar, aplicar funding (papel), rebalancear si toca y despertar al supervisor."""

    SYNC_TOP = 150           # perpetuos cripto por volumen de 24 h que se mantienen al día
    MAX_LATE_H = 3           # pasado ese atraso no se ejecuta la señal de hoy: se espera a mañana
    RETRY_MIN = 15           # espera entre reintentos si el rebalanceo no se pudo hacer

    def __init__(self, store: Store, broker: Broker, client, types: dict[str, str]):
        self.store, self.broker, self.client, self.types = store, broker, client, types
        self.run = Runner(store, broker)
        self._fund: dict[str, tuple[int, float]] = {}       # símbolo -> (próxima marca de funding, tasa)
        self.paper = hasattr(broker, "set_marks")

    def _paper_funding(self, pi: list, now: int) -> None:
        held = self.broker.positions()
        for x in pi:
            sym = x["symbol"]
            nxt, rate = int(x.get("nextFundingTime") or 0), float(x.get("lastFundingRate") or 0.0)
            prev = self._fund.get(sym)
            if prev and prev[0] and now >= prev[0] and sym in held:
                cash = self.broker.apply_funding(sym, prev[1], float(x["markPrice"]))
                self.store.event("info", "runner", "funding", f"{sym}: funding {prev[1] * 100:+.4f} % -> {cash:+.2f} USDT", ts=now)
            self._fund[sym] = (nxt, rate)

    def _symbols(self) -> list[str]:
        crypto = {s for s, t in self.types.items() if t == "COIN"}
        vol = sorted(((float(x.get("quoteVolume") or 0.0), x["symbol"]) for x in self.client.ticker_24h() if x["symbol"] in crypto), reverse=True)
        return sorted({s for _, s in vol[: self.SYNC_TOP]} | (set(self.broker.positions()) & crypto))

    def rebalance(self, now: int, s: dict) -> dict:
        from ..brain import graph, mlwatch
        from ..research.steps import build_steps
        from ..research.universe import liquidity, universe
        from . import feed, portfolio, tracking
        syms = self._symbols()
        r1 = feed.sync_klines(self.client, syms, now, max_back_h=1600)
        r2 = feed.sync_funding(self.client, syms)
        for sym, err in (r1["errors"] + r2["errors"])[:20]:
            self.store.event("warn", "feed", "sync_error", f"{sym}: {err}", ts=now)
        stale = feed.staleness_hours(["BTCUSDT", "ETHUSDT"], now)
        if stale > 2:
            self.store.event("error", "runner", "stale", f"datos atrasados {stale:.1f} h: no se rebalancea", ts=now)
            return {"skipped": "datos atrasados"}
        syms = [x for x in syms if feed.staleness_hours([x], now) <= 2]      # un símbolo sin velas nuevas queda afuera
        end = (now // HOUR_MS) * HOUR_MS + HOUR_MS
        sp = build_steps(24, int(s["rebalance_hour_utc"]), 0, end=end, symbols=syms, cache=False)
        sleeves = portfolio.active_sleeves(s, portfolio.verdicts(self.store))
        if not sleeves:
            self.store.event("warn", "runner", "flat", "sin mangas validadas y habilitadas: el sistema queda plano", ts=now)
        W, per = portfolio.all_weights(sp, s, sleeves)
        tg, ps = portfolio.last_targets(sp, W, per)
        out = self.run.rebalance(now, tg, ps)
        med, rank = liquidity(sp)
        self.store.set("market_context", portfolio.market_context(sp, universe(sp, int(s["universe_size"]), med=med)))
        try:                                                # accesorios: si fallan, el rebalanceo ya está hecho
            tracking.update(self.store, sp, W, rank, float(s["no_trade_band"]), int(s["rebalance_hour_utc"]))
            mlwatch.update(self.store, sp, rank, universe(sp, 40, med=med), int(s["ml_retrain_days"]))
            graph.rebuild(self.store)
        except Exception as e:
            self.store.event("warn", "brain", "aux_error", str(e)[:200], ts=now)
        return out

    def tick(self, now: int | None = None) -> None:
        now = now or int(time.time() * 1000)
        s = self.run.settings()
        if self.paper:
            pi = self.client.premium_index()
            self.broker.set_marks({x["symbol"]: float(x["markPrice"]) for x in pi})
            self._paper_funding(pi, now)
        self.run.mark(now)
        if not s.get("kill") and self.run.check_stops(now):
            self.run.mark(now)
        last = self.store.get("last_rebalance") or {}
        hour = dt.datetime.fromtimestamp(now / 1000, dt.UTC).hour
        if s.get("kill") and self.broker.positions():
            self.run.rebalance(now, {}, reason="interruptor")
        elif last.get("day") != day_of(now) and not s.get("kill"):
            late = hour - int(s["rebalance_hour_utc"])
            tried = self.store.get("rebalance_attempt") or 0
            if 0 <= late <= self.MAX_LATE_H and now - tried >= self.RETRY_MIN * 60_000:
                self.store.set("rebalance_attempt", now)
                self.rebalance(now, s)
        if self.paper:
            self.store.set("paper_state", self.broker.dump())
        req = self.store.get("supervisor_request") or 0
        last_llm = self.store.get("supervisor_last") or 0
        if s["llm_backend"] != "off" and (req > last_llm or now - last_llm > int(s["llm_every_hours"]) * HOUR_MS):
            from ..brain import supervisor
            supervisor.run_once(self.store, now)


def rebase_on_mode_change(store: Store, mode: str) -> bool:
    """Si la última valuación es de otro modo (papel -> real), el máximo y el inicio del día de esa cuenta no valen para esta."""
    last = store.q("SELECT mode FROM equity ORDER BY ts DESC LIMIT 1")
    if not last or last[0]["mode"] == mode:
        return False
    store.set("risk_rebase", True, by="system")
    store.event("warn", "runner", "rebase", f"el estado venía de modo {last[0]['mode']}: la referencia de drawdown se reinicia con la equity de {mode}")
    return True


def live_loop(store: Store, poll_s: int = 60, once: bool = False) -> None:
    """Bucle del servidor. Un error puntual queda en la bitácora y el bucle sigue."""
    if store.get("replay"):                                  # no se mezcla una historia reproducida con operación nueva
        raise SystemExit("el estado contiene una historia reproducida (replay). Corré `python -m helix reset --yes` antes de operar.")
    s = ST.load(store)
    broker, client, types = make_broker(store, s)
    rebase_on_mode_change(store, broker.mode)
    live = Live(store, broker, client, types)
    store.event("info", "runner", "start", f"corredor iniciado en modo {broker.mode}")
    while True:
        try:
            if ST.load(store)["mode"] != s["mode"]:          # cambio de modo desde el panel: se rearma el broker
                s = ST.load(store)
                broker, client, types = make_broker(store, s)
                rebase_on_mode_change(store, broker.mode)
                live = Live(store, broker, client, types)
                store.event("warn", "runner", "mode", f"modo cambiado a {broker.mode}")
            live.tick()
        except Exception as e:
            store.event("error", "runner", "loop_error", str(e)[:300])
        if once:
            return
        time.sleep(poll_s)
