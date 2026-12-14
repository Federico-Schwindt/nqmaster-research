"""Corredor, riesgo, broker de papel, ajustes y adaptador de Binance."""
import hashlib
import hmac
import inspect

import numpy as np
import pytest

from helix import settings as ST
from helix.exchange import binance as BN
from helix.exchange.base import Filters, round_qty
from helix.exchange.paper import PaperBroker
from helix.live import risk as RK
from helix.live.runner import Runner, replay
from helix.research import protocol as P
from helix.research import universe as U
from helix.research.engine import CostModel, simulate

T_START = int(np.datetime64("2023-01-01", "ms").astype("int64"))


def _ctx(sp):
    med, rank = U.liquidity(sp)
    return {"rank": rank, "med": med, "U": {n: U.universe(sp, n, med=med) for n in (10, 20, 40)}, "pred": {}}


def test_replay_matches_the_research_engine(panels, store):
    """La ruta en vivo (Runner + broker) tiene que dar el mismo resultado que el backtest."""
    sp, _ = panels
    c = _ctx(sp)
    W = P.weights({x["id"]: x for x in P.grid()}["B|k14|mom|N20"], sp, c)
    r0 = int(np.searchsorted(sp.t, T_START + 120 * 86_400_000))
    r1 = sp.shape[0]
    ST.apply(store, "no_trade_band", 0.0, actor="system")
    ST.apply(store, "drawdown_kill", 0.5, actor="system")
    ST.apply(store, "daily_loss_limit", 0.15, actor="system")
    res = simulate(sp.slice(r0, r1), W[r0:r1], c["rank"][r0:r1], CostModel())
    run = replay(store, sp, W, c["rank"], r0, r1, 10_000.0)
    eq = np.array([r["equity"] for r in store.q("SELECT equity FROM equity ORDER BY ts")])
    live = eq[1:] / eq[:-1] - 1.0
    assert len(live) == len(res.ret) and np.abs(res.ret).sum() > 0
    diff = np.abs(live - res.ret)
    assert np.median(diff) < 1e-7 and diff.max() < 1e-6
    assert eq[-1] / 10_000.0 - 1.0 == pytest.approx(np.prod(1 + res.ret) - 1.0, abs=1e-5)
    assert store.q("SELECT COUNT(*) n FROM orders WHERE status!='FILLED'")[0]["n"] == 0
    assert run.broker.fees_paid == pytest.approx(store.q("SELECT SUM(fee) f FROM fills")[0]["f"])
    d = store.q("SELECT date, ret, fees, gross FROM daily ORDER BY date")        # el diario es de cierre a cierre y cae en su fecha
    assert len(d) == len(res.ret) and d[0]["date"] == str(np.datetime64(int(sp.t[r0]), "ms"))[:10]
    assert np.abs(np.array([x["ret"] for x in d]) - res.ret).max() < 1e-6
    closed = store.q("SELECT SUM(fee) f FROM fills WHERE ts < ?", (int(sp.t[r1 - 1]),))[0]["f"]      # el último día sigue abierto
    assert sum(x["fees"] for x in d) == pytest.approx(closed, rel=1e-9) and max(x["gross"] for x in d) > 0.5


def _runner(store, cash=10_000.0):
    br = PaperBroker(cash, fee=0.0005, slip_bps=0.0)
    br.set_marks({"BTCUSDT": 100.0, "ETHUSDT": 50.0})
    return Runner(store, br), br


def test_kill_switch_closes_everything_and_blocks_new_orders(store):
    run, br = _runner(store)
    run.mark(1_000)
    run.rebalance(1_000, {"BTCUSDT": 0.2, "ETHUSDT": -0.2})
    assert len(br.positions()) == 2
    ST.apply(store, "kill", True, actor="human")
    run.rebalance(2_000, {"BTCUSDT": 0.2, "ETHUSDT": -0.2})
    assert br.positions() == {}
    out = run.rebalance(3_000, {"BTCUSDT": 0.2})
    assert br.positions() == {} and out["orders"] == 0


def test_pause_keeps_positions_and_sends_nothing(store):
    run, br = _runner(store)
    run.mark(1_000)
    run.rebalance(1_000, {"BTCUSDT": 0.2})
    ST.apply(store, "paused", True, actor="human")
    out = run.rebalance(2_000, {"BTCUSDT": -0.2})
    assert out.get("skipped") == "pausado" and br.positions()["BTCUSDT"].qty > 0


def test_drawdown_triggers_the_kill_switch(store):
    run, br = _runner(store)
    run.mark(1_000)
    run.rebalance(1_000, {"BTCUSDT": 0.25, "ETHUSDT": 0.25})
    br.set_marks({"BTCUSDT": 5.0, "ETHUSDT": 2.0})              # −95 % en las dos: caída del 47 % de la cuenta
    run.mark(90_000_000)
    assert ST.load(store)["kill"] is True
    assert store.q("SELECT COUNT(*) n FROM decisions WHERE actor='risk' AND action='kill'")[0]["n"] == 1


def test_position_stop_closes_a_squeezed_short_and_leaves_the_rest(store):
    run, br = _runner(store)
    run.mark(1_000)
    run.rebalance(1_000, {"BTCUSDT": 0.2, "ETHUSDT": -0.1})
    assert run.check_stops(2_000) == 0
    br.set_marks({"BTCUSDT": 60.0, "ETHUSDT": 99.0})                 # BTC −40 % (largo), ETH +98 % (corto): ninguno llega a 100 %
    assert run.check_stops(3_000) == 0
    br.set_marks({"BTCUSDT": 60.0, "ETHUSDT": 101.0})                # el corto ya va +102 % en contra
    assert run.check_stops(4_000) == 1 and set(br.positions()) == {"BTCUSDT"}
    d = store.q("SELECT actor, action, applied FROM decisions")[-1]
    assert (d["actor"], d["action"], d["applied"]) == ("risk", "position_stop", 1)
    assert store.q("SELECT reason FROM orders ORDER BY id DESC LIMIT 1")[0]["reason"] == "stop de catástrofe"
    assert run.check_stops(5_000) == 0                               # no se reabre ni se repite
    ST.apply(store, "position_stop", 0.0)                            # apagado: no actúa
    br.set_marks({"BTCUSDT": 1.0, "ETHUSDT": 101.0})
    assert run.check_stops(6_000) == 0


def test_rebase_after_a_withdrawal_does_not_trip_the_kill_switch(store):
    run, br = _runner(store)
    run.mark(1_000)
    br.cash -= 4_000.0                                       # retiro del 40 %: sin declarar, sería un drawdown
    store.set("risk_rebase", True, by="human")
    run.mark(2_000)
    assert ST.load(store)["kill"] is False and run.risk.peak_equity == pytest.approx(6_000.0) and store.get("risk_rebase") is None
    br.cash -= 2_000.0                                       # sin declarar: el interruptor salta
    run.mark(3_000)
    assert ST.load(store)["kill"] is True


def test_daily_loss_limit_pauses_only_that_day():
    st = RK.RiskState()
    s = dict(ST.DEFAULTS)
    assert RK.check_equity(st, 100.0, "2026-01-01", s) == []
    acts = RK.check_equity(st, 95.0, "2026-01-01", s)
    assert [a for a, _ in acts] == ["pause_day"]
    assert RK.trading_allowed(st, "2026-01-01", s)[0] is False
    RK.check_equity(st, 95.0, "2026-01-02", s)
    assert RK.trading_allowed(st, "2026-01-02", s)[0] is True
    assert RK.check_equity(st, 92.0, "2026-01-03", s) == []                      # −3,2 % contra el cierre anterior (95): no llega
    assert [a for a, _ in RK.check_equity(st, 91.0, "2026-01-03", s)] == ["pause_day"]   # −4,2 %: el hueco de la noche cuenta
    assert RK.RiskState.load({"day": "x", "campo_viejo": 1}).day == "x"


def test_clamp_never_increases_and_respects_hard_caps():
    s = dict(ST.DEFAULTS, weight_cap=0.9, gross_leverage_cap=99.0, risk_scale=1.0, llm_risk_scale=1.0)
    w = RK.clamp_targets({"A": 0.8, "B": -0.8, "C": 0.8, "D": -0.8, "E": 0.8, "F": 0.8, "G": 0.8, "H": 0.8, "I": 0.8, "J": 0.8}, s)
    assert max(abs(v) for v in w.values()) <= ST.HARD["max_weight_per_asset"] + 1e-12
    assert sum(abs(v) for v in w.values()) <= ST.HARD["max_gross_leverage"] + 1e-9
    half = RK.clamp_targets({"A": 0.2, "B": -0.1}, dict(ST.DEFAULTS, risk_scale=0.5, llm_risk_scale=0.5))
    assert half == {"A": pytest.approx(0.05), "B": pytest.approx(-0.025)}
    assert RK.clamp_targets({"A": float("nan"), "B": 0.0}, s) == {}


def test_paper_broker_pnl_flip_and_persistence():
    br = PaperBroker(1_000.0, fee=0.001, slip_bps=0.0)
    br.set_marks({"X": 10.0})
    br.market_order("X", "BUY", 10)                              # largo 10 a 10
    br.set_marks({"X": 12.0})
    assert br.equity() == pytest.approx(1_000 - 0.1 + 20)
    f = br.market_order("X", "SELL", 15)                         # cierra 10 y queda corto 5 a 12
    assert f.realized == pytest.approx(20.0) and br.positions()["X"].qty == pytest.approx(-5)
    assert br.positions()["X"].entry == pytest.approx(12.0)
    assert br.market_order("X", "SELL", 5, reduce_only=True) is None     # reduce-only no agranda
    assert br.apply_funding("X", 0.01) == pytest.approx(+0.6)            # corto cobra funding positivo
    b2 = PaperBroker(0.0)
    b2.load(br.dump())
    assert b2.equity() == pytest.approx(br.equity()) and b2.positions()["X"].qty == pytest.approx(-5)


def test_round_qty_never_rounds_up():
    assert round_qty(1.2399, 0.01) == pytest.approx(1.23) and round_qty(-1.2399, 0.01) == pytest.approx(-1.23)
    assert round_qty(0.0049, 0.01) == 0.0


def test_min_notional_and_band_skip_small_orders(store):
    run, br = _runner(store)
    br.set_filters({"BTCUSDT": Filters(step=0.001, min_notional=50.0)})
    ST.apply(store, "no_trade_band", 0.0, actor="system")
    run.mark(1_000)
    assert run.rebalance(1_000, {"BTCUSDT": 0.004})["orders"] == 0       # 40 USDT < mínimo de 50
    assert run.rebalance(2_000, {"BTCUSDT": 0.10})["orders"] == 1


# ---------------------------------------------------------------- ajustes
def test_llm_can_only_touch_its_own_scale_and_pause(store):
    for key, val in (("risk_scale", 0.5), ("mode", "live"), ("kill", False), ("gross_leverage_cap", 3.0), ("sleeves", {}),
                     ("paused", False), ("require_validated", False), ("drawdown_kill", 0.5)):
        with pytest.raises(ST.SettingError):
            ST.apply(store, key, val, actor="llm")
    assert ST.apply(store, "llm_risk_scale", 0.4, actor="llm") == 0.4
    assert ST.apply(store, "paused", True, actor="llm") is True
    with pytest.raises(ST.SettingError):
        ST.apply(store, "llm_risk_scale", 1.5, actor="llm")


def test_settings_limits_and_live_gate(store):
    with pytest.raises(ST.SettingError):
        ST.apply(store, "mode", "live")
    assert ST.apply(store, "mode", "live", allow_live=True) == "live"
    for key, bad in (("gross_leverage_cap", 3.5), ("weight_cap", 0.5), ("target_vol", 0.9), ("daily_loss_limit", 0.0),
                     ("drawdown_kill", 0.9), ("universe_size", 500), ("paused", "si"), ("no_existe", 1)):
        with pytest.raises(ST.SettingError):
            ST.apply(store, key, bad)
    with pytest.raises(ST.SettingError):
        ST.apply(store, "sleeves", {"a": {"enabled": True, "alloc": 0.7}, "b": {"enabled": True, "alloc": 0.7}})


# ---------------------------------------------------------------- Binance
def test_hmac_signature_rfc4231_vector():
    c = BN.BinanceUM("k", "Jefe")
    assert c.sign("what do ya want for nothing?") == "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"
    assert c.sign("a=1") == hmac.new(b"Jefe", b"a=1", hashlib.sha256).hexdigest()


def test_adapter_has_no_way_to_move_funds_out():
    src = inspect.getsource(BN).lower()
    for word in ("withdraw/apply", "/sapi/v1/capital", "asset/transfer", "futures/transfer", "sub-account"):
        assert word not in src
    names = [n.lower() for n in dir(BN.BinanceUM) + dir(BN.BinanceBroker)]
    assert not any("withdraw" in n or "transfer" in n for n in names)


def test_signed_call_without_keys_fails_before_any_request():
    with pytest.raises(BN.BinanceError) as e:
        BN.BinanceUM("", "").account()
    assert "faltan" in str(e.value)


class _FakeClient:
    def exchange_info(self):
        f = [{"filterType": "MARKET_LOT_SIZE", "stepSize": "0.01", "minQty": "0.01"}, {"filterType": "MIN_NOTIONAL", "notional": "20"}]
        return {"symbols": [
            {"symbol": "BTCUSDT", "contractType": "PERPETUAL", "underlyingType": "COIN", "status": "TRADING", "filters": f},
            {"symbol": "QQQUSDT", "contractType": "TRADIFI_PERPETUAL", "underlyingType": "EQUITY", "underlyingSubType": ["TradFi"], "status": "TRADING", "filters": f},
            {"symbol": "NEWUSDT", "contractType": "PERPETUAL", "underlyingType": "PREMARKET", "status": "TRADING", "filters": f},
            {"symbol": "OLDUSDT", "contractType": "PERPETUAL", "underlyingType": "COIN", "status": "SETTLING", "filters": f},
            {"symbol": "BTCUSDT_260327", "contractType": "CURRENT_QUARTER", "underlyingType": "COIN", "status": "TRADING", "filters": f}]}


def test_exchange_meta_separates_crypto_from_tradfi():
    filters, types = BN.exchange_meta(_FakeClient())
    assert types == {"BTCUSDT": "COIN", "QQQUSDT": "EQUITY", "NEWUSDT": "COIN", "OLDUSDT": "OTHER", "BTCUSDT_260327": "OTHER"}
    assert filters["BTCUSDT"].step == 0.01 and filters["BTCUSDT"].min_notional == 20.0
    br = BN.BinanceBroker(_FakeClient(), "testnet")
    assert br.tradable_crypto() == {"BTCUSDT", "NEWUSDT"}


def test_doctor_rejects_a_key_that_can_withdraw():
    class C(_FakeClient):
        def sync_time(self): return 3
        def api_restrictions(self): return {"enableWithdrawals": True, "enableFutures": True, "ipRestrict": True}
        def position_mode_dual(self): return False
        def account(self): return {"totalMarginBalance": "100"}
        def commission_rate(self, s): return {"makerCommissionRate": "0.0002", "takerCommissionRate": "0.0005"}
    rows = dict((n, (ok, d)) for n, ok, d in BN.BinanceBroker(C(), "live").doctor())
    assert rows["permisos de la clave"][0] is False and "enableWithdrawals" in rows["permisos de la clave"][1]


def test_client_slows_down_before_the_exchange_rate_limit(monkeypatch):
    class R:
        status_code = 200

        def __init__(self, used):
            self.headers = {"X-MBX-USED-WEIGHT-1M": str(used)}

        def json(self):
            return []

    class S:
        used = [100, 1700]

        def request(self, *a, **k):
            return R(self.used.pop(0))

    naps = []
    monkeypatch.setattr(BN.time, "sleep", naps.append)
    c = BN.BinanceUM(session=S())
    c.klines("BTCUSDT")
    assert naps == [] and c.used_weight == 100
    c.klines("BTCUSDT")
    assert len(naps) == 1 and 1.0 <= naps[0] <= 61.0 and c.used_weight == 1700


def test_tracking_matches_the_model_and_flags_costlier_execution(panels, store):
    """El seguimiento da brecha nula cuando el corredor opera como el modelo y la detecta cuando operar cuesta más."""
    from helix.live import tracking
    sp, _ = panels
    c = _ctx(sp)
    W = P.weights({x["id"]: x for x in P.grid()}["B|k14|mom|N20"], sp, c)
    r0 = int(np.searchsorted(sp.t, T_START + 120 * 86_400_000))
    ST.apply(store, "no_trade_band", 0.0, actor="system")
    ST.apply(store, "drawdown_kill", 0.5, actor="system")
    ST.apply(store, "daily_loss_limit", 0.15, actor="system")
    replay(store, sp, W, c["rank"], r0, sp.shape[0], 10_000.0)
    out = tracking.update(store, sp, W, c["rank"], 0.0)
    t = out["seguimiento"]
    assert t["n"] > 300 and t["veredicto"] == "dentro de lo esperado" and t["alineado"]
    assert abs(t["brecha_bp_dia"]) < 0.01 and t["correlacion"] > 0.9999
    assert t["real_total"] == pytest.approx(t["modelo_total"], abs=1e-4)
    ex = out["ejecucion"]["por_modo"]
    assert len(ex) == 1
    e = next(iter(ex.values()))
    assert e["comision_bp"] == pytest.approx(5.0, abs=1e-6) and 0.9 <= e["deslizamiento_bp"] <= 8.1      # el del modelo, por construcción
    assert store.get("tracking")["seguimiento"]["n"] == t["n"]
    # operar cuesta 1 pb/día más que el modelo: atención.  3 pb/día: frenar
    store.x("UPDATE daily SET ret = ret - 0.0001")
    assert tracking.compare(store, sp, W, c["rank"], 0.0)["veredicto"] == "atención"
    store.x("UPDATE daily SET ret = ret - 0.0002")
    bad = tracking.compare(store, sp, W, c["rank"], 0.0)
    assert bad["veredicto"] == "frenar y revisar" and bad["brecha_anual"] == pytest.approx(-0.0003 * 365, abs=1e-3) and bad["t"] < -2


def test_tracking_needs_enough_days_and_survives_an_empty_state(panels, store):
    from helix.live import tracking
    sp, _ = panels
    c = _ctx(sp)
    W = P.weights({x["id"]: x for x in P.grid()}["B|k14|mom|N20"], sp, c)
    assert tracking.compare(store, sp, W, c["rank"], 0.0)["n"] == 0
    assert tracking.execution(store)["por_modo"] == {}
    r1 = sp.shape[0]
    replay(store, sp, W, c["rank"], r1 - 12, r1, 10_000.0)
    t = tracking.compare(store, sp, W, c["rank"], 0.0)
    assert 2 <= t["n"] < tracking.MIN_DAYS and t["veredicto"] == "pocos días"


def test_store_migrates_an_old_orders_table(tmp_path):
    """Un estado creado antes de la columna `ref` se abre y queda migrado sin perder filas."""
    import sqlite3
    from helix.store import Store
    path = tmp_path / "viejo.sqlite"
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, venue TEXT, symbol TEXT, side TEXT, qty REAL, price REAL, "
               "type TEXT, status TEXT, client_id TEXT UNIQUE, exch_id TEXT, reason TEXT, mode TEXT)")
    db.execute("INSERT INTO orders (ts, symbol, side, qty, price) VALUES (1, 'BTCUSDT', 'BUY', 1.0, 100.0)")
    db.commit(); db.close()
    s = Store(path)
    try:
        rows = s.q("SELECT symbol, ref FROM orders")
        assert rows == [{"symbol": "BTCUSDT", "ref": None}]
        Store(path).close()                                  # abrir dos veces no rompe
    finally:
        s.close()


def test_testnet_broker_uses_the_account_fee_and_a_missing_tradfi_symbol_does_not_block(store, monkeypatch, tmp_path):
    """El arranque en testnet/live lee la comisión real de la cuenta; QQQUSDT puede no existir y no frena."""
    from helix import config
    from helix.live import runner as RN

    class C(_FakeClient):
        key = "k"
        def sync_time(self): return 3
        def position_mode_dual(self): return False
        def account(self): return {"totalMarginBalance": "100"}
        def commission_rate(self, s):
            if s != "BTCUSDT":
                raise BN.BinanceError(400, -1121, "Invalid symbol.")
            return {"makerCommissionRate": "0.00018", "takerCommissionRate": "0.00045"}
    monkeypatch.setattr(BN.BinanceUM, "from_env", classmethod(lambda cls, mode="live": C()))
    monkeypatch.setattr(config, "STATE_DIR", tmp_path)
    ST.apply(store, "mode", "testnet", actor="human")
    br, client, types = RN.make_broker(store, ST.load(store))
    assert br.mode == "testnet" and br.fee == pytest.approx(0.00045) and types["BTCUSDT"] == "COIN"
    assert any("0.0450" in e["message"] for e in store.q("SELECT message FROM events WHERE kind='fee'"))
    rows = dict((n, ok) for n, ok, _ in br.doctor())
    assert rows["comisión BTCUSDT"] and rows["comisión QQQUSDT (informativo)"]


def test_live_mode_stays_blocked_without_the_env_switch(store, monkeypatch):
    from helix.live import runner as RN
    monkeypatch.delenv("HELIX_ALLOW_LIVE", raising=False)
    with pytest.raises(RuntimeError, match="live bloqueado"):
        RN.make_broker(store, {**ST.load(store), "mode": "live"})


def test_switching_from_paper_to_a_smaller_real_account_does_not_trip_the_kill_switch(store):
    """Papel con 10.000 y después una cuenta real de 1.000: sin reiniciar la referencia parecería una caída de 90 %."""
    from helix.live.runner import rebase_on_mode_change
    run, br = _runner(store, cash=10_000.0)
    run.mark(1_000)
    assert rebase_on_mode_change(store, "paper") is False            # mismo modo: nada que hacer
    small = PaperBroker(1_000.0, fee=0.0005, slip_bps=0.0)
    small.mode = "live"
    small.set_marks({"BTCUSDT": 100.0})
    assert rebase_on_mode_change(store, "live") is True
    run2 = Runner(store, small)
    run2.mark(2_000)
    assert ST.load(store)["kill"] is False and run2.risk.peak_equity == pytest.approx(1_000.0)
    assert store.get("risk_rebase") is None
    assert any(e["kind"] == "rebase" for e in store.q("SELECT kind FROM events WHERE source='runner'"))
    # sin el reinicio, la misma secuencia dispara el interruptor: es lo que el cambio evita
    store.set("risk_state", {"peak_equity": 10_000.0, "day_start_equity": 10_000.0, "last_equity": 10_000.0, "day": "1970-01-01"})
    Runner(store, small).mark(3_000)
    assert ST.load(store)["kill"] is True
