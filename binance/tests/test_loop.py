"""Bucle en vivo completo contra un Binance simulado: sincronizar velas, armar la cartera, rebalancear, cerrar el día."""
import numpy as np
import pytest

from helix import settings as ST
from helix.exchange.paper import PaperBroker
from helix.live import feed, portfolio
from helix.live.runner import Live, live_loop
from helix.research import protocol as P
from helix.research import steps
from helix.research import universe as U

from .conftest import SYMS, T_START
from .test_brain import RESULTS

HOUR, DAY = 3_600_000, 86_400_000
CID = "B|k14|mom|N20"


class FakeBinance:
    """Responde como la API pública de futuros, leyendo de un directorio de datos y con un reloj que maneja el test."""

    def __init__(self, root, now):
        self.root, self.now, self.frozen = root, now, set()
        self.calls, self._cache, self.limits = {"klines": 0, "funding": 0}, {}, []

    def _z(self, s):
        if s not in self._cache:                             # un NpzFile descomprime en cada acceso: se carga una vez
            with np.load(self.root / "um_1h" / f"{s}.npz") as z:
                self._cache[s] = {k: z[k] for k in z.files}
        return self._cache[s]

    def klines(self, symbol, interval, start_ms=None, end_ms=None, limit=1500):
        self.calls["klines"] += 1
        self.limits.append(limit)
        z = self._z(symbol)
        lim = self.now - 30 * DAY if symbol in self.frozen else self.now
        k = np.flatnonzero((z["t"] >= (start_ms or 0)) & (z["t"] <= lim))[:limit]      # incluye la vela todavía abierta
        return [[int(z["t"][i]), str(z["o"][i]), str(z["h"][i]), str(z["l"][i]), str(z["c"][i]), str(z["v"][i]), int(z["t"][i]) + HOUR - 1,
                 str(z["qv"][i]), int(z["n"][i]), "0", str(z["tbq"][i]), "0"] for i in k]

    def funding_history(self, symbol, start_ms=None, limit=1000):
        self.calls["funding"] += 1
        z = np.load(self.root / "um_funding" / f"{symbol}.npz")
        k = np.flatnonzero((z["t"] >= (start_ms or self.now - 70 * DAY)) & (z["t"] <= self.now))[:limit]
        return [{"symbol": symbol, "fundingTime": int(z["t"][i]), "fundingRate": str(z["rate"][i])} for i in k]

    def _last(self, s):
        z = self._z(s)
        i = int(np.searchsorted(z["t"], self.now, side="right")) - 1
        return z, i

    def ticker_24h(self):
        out = []
        for s in SYMS:
            z, i = self._last(s)
            if z["t"][i] >= self.now - 2 * HOUR:
                out.append({"symbol": s, "quoteVolume": str(float(z["qv"][max(0, i - 24):i].sum()))})
        return out

    def premium_index(self):
        out = []
        for s in SYMS:
            z, i = self._last(s)
            if z["t"][i] >= self.now - 2 * HOUR:
                out.append({"symbol": s, "markPrice": str(float(z["o"][i])), "lastFundingRate": "0.0001",
                            "nextFundingTime": (self.now // (8 * HOUR) + 1) * 8 * HOUR})
        return out


@pytest.fixture()
def live(data_dirs, store, tmp_path, monkeypatch):
    src, _ = data_dirs
    mine = tmp_path / "data"                                 # servidor nuevo: sin historia local
    monkeypatch.setattr(feed, "DATA_DIR", mine)
    monkeypatch.setattr(steps, "DATA_DIR", mine)
    monkeypatch.setattr(feed.time, "sleep", lambda *_: None)
    from helix.brain import mlwatch
    monkeypatch.setattr(mlwatch, "update", lambda *a, **k: None)      # el ML en sombra tiene su propio test; acá solo frena
    portfolio.save_research(store, RESULTS)
    ST.apply(store, "sleeves", {CID: {"enabled": True, "alloc": 1.0}}, actor="system")
    now = T_START + 450 * DAY + 5 * 60_000                   # 00:05 UTC del día 450
    fake = FakeBinance(src, now)
    br = PaperBroker(10_000.0, fee=0.0005, slip_bps=2.0)
    lv = Live(store, br, fake, {s: "COIN" for s in SYMS} | {"TSLAUSDT": "EQUITY"})
    return lv, fake, br, store, mine


def _research_row(data_dirs, day):
    sp = steps.build_steps(end=str(np.datetime64(T_START + (day + 1) * DAY, "ms"))[:10], data_dir=data_dirs[0], cache=False)
    med, rank = U.liquidity(sp)
    ctx = {"rank": rank, "med": med, "U": {n: U.universe(sp, n, med=med) for n in (10, 20, 40)}, "pred": {}}
    W = P.weights({c["id"]: c for c in P.grid()}[CID], sp, ctx)
    r = int(np.searchsorted(sp.t, T_START + day * DAY))
    return {sp.sym[i]: float(W[r, i]) for i in np.flatnonzero(np.abs(W[r]) > 1e-9)}


def test_fresh_server_rebalances_to_the_research_weights(live, data_dirs):
    lv, fake, br, store, mine = live
    lv.tick(fake.now)
    last = store.get("last_rebalance")
    assert last and last["orders"] >= 8, store.q("SELECT level, kind, message FROM events")
    z = np.load(mine / "um_1h" / "BTCUSDT.npz")
    assert int(z["t"][-1]) == T_START + 450 * DAY - HOUR      # la vela abierta de las 00:00 no entra
    assert 1590 <= len(z["t"]) <= 1600 and "AA11USDT.npz" not in {p.name for p in (mine / "um_1h").iterdir()}   # el delistado no se pide
    want = _research_row(data_dirs, 450)
    tgt = {r["symbol"]: r["weight"] for r in store.q("SELECT symbol, weight FROM targets")}
    assert set(tgt) == set(want)                              # la señal en vivo, con 66 días de historia, es la de la investigación
    assert max(abs(tgt[s] - want[s]) for s in want) < 2e-3, {s: (round(tgt[s], 4), round(want[s], 4)) for s in want}
    eq = br.equity()
    got = {s: p.notional / eq for s, p in br.positions().items()}
    assert set(want) - set(got) == {s for s in want if abs(want[s]) < 0.01}      # la banda de 1 % no abre posiciones más chicas
    assert max(abs(got[s] - want[s]) for s in got) < 3e-3     # el resto queda en el peso pedido, salvo redondeo y slippage
    assert store.get("market_context")["label"] and store.get("stop_ref")["ref"].keys() == got.keys()
    assert store.q("SELECT COUNT(*) n FROM kg_nodes WHERE kind='asset'")[0]["n"] == len(tgt)


def test_one_rebalance_per_day_then_the_day_closes(live):
    lv, fake, br, store, _ = live
    lv.tick(fake.now)
    n1, k1 = store.q("SELECT COUNT(*) n FROM orders")[0]["n"], fake.calls["klines"]
    fake.now += 60_000
    lv.tick(fake.now)                                        # mismo día: solo valúa
    assert store.q("SELECT COUNT(*) n FROM orders")[0]["n"] == n1 and fake.calls["klines"] == k1
    fake.now += 8 * HOUR                                     # pasa una marca de funding con posiciones abiertas
    lv.tick(fake.now)
    assert store.q("SELECT COUNT(*) n FROM events WHERE kind='funding'")[0]["n"] == len(br.positions())
    fake.now = T_START + 451 * DAY + 2 * 60_000
    lv.tick(fake.now)
    d = store.q("SELECT date, ret, fees, trades, gross FROM daily")
    assert len(d) == 1 and d[0]["trades"] == n1 and d[0]["fees"] > 0 and abs(d[0]["ret"]) > 0 and d[0]["gross"] > 0.3
    assert store.get("last_rebalance")["day"] == str(np.datetime64(fake.now, "ms"))[:10]
    assert fake.calls["klines"] == k1 + len(SYMS) - 1        # un pedido por símbolo vivo: solo las 24 velas nuevas
    assert fake.limits[-1] == 26                             # y pide solo esas (menos peso de API)
    assert br.dump()["cash"] == pytest.approx(store.get("paper_state")["cash"])


def test_stale_data_blocks_the_rebalance(live):
    lv, fake, br, store, _ = live
    fake.frozen = {"BTCUSDT"}
    lv.tick(fake.now)
    assert store.get("last_rebalance") is None and not br.positions()
    assert store.q("SELECT COUNT(*) n FROM events WHERE kind='stale' AND level='error'")[0]["n"] == 1
    fake.now += 5 * 60_000
    lv.tick(fake.now)                                        # no reintenta antes de 15 minutos
    assert store.q("SELECT COUNT(*) n FROM events WHERE kind='stale'")[0]["n"] == 1
    fake.frozen = set()
    fake.now += 15 * 60_000
    lv.tick(fake.now)
    assert store.get("last_rebalance")["orders"] >= 8


def test_a_late_start_waits_for_tomorrow(live):
    lv, fake, br, store, _ = live
    fake.now = T_START + 450 * DAY + 5 * HOUR                # el servidor volvió a las 05:00: la señal de hoy ya no se ejecuta
    lv.tick(fake.now)
    assert store.get("last_rebalance") is None and not br.positions() and fake.calls["klines"] == 0


def test_kill_switch_flattens_on_the_next_tick(live):
    lv, fake, br, store, _ = live
    lv.tick(fake.now)
    assert br.positions()
    ST.apply(store, "kill", True, actor="human")
    fake.now += 60_000
    lv.tick(fake.now)
    assert not br.positions()
    fake.now = T_START + 451 * DAY + 60_000
    lv.tick(fake.now)                                        # al día siguiente sigue plano hasta que un humano lo levante
    assert not br.positions()


def test_live_loop_refuses_a_replayed_state(store):
    store.set("replay", {"from": "2024-01-01"})
    with pytest.raises(SystemExit):
        live_loop(store, once=True)
