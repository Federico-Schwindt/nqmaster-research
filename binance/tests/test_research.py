"""El backtest no puede mirar el futuro y la contabilidad del motor tiene que cerrar."""
import numpy as np
import pytest

from helix.research import ml as M
from helix.research import protocol as P
from helix.research import universe as U
from helix.research.engine import CostModel, SimResult, metrics, simulate
from helix.research.steps import StepPanel

CUT_DAY = 400


def _ctx(sp):
    med, rank = U.liquidity(sp)
    return {"rank": rank, "med": med, "U": {n: U.universe(sp, n, med=med) for n in (10, 20, 40)}, "pred": {}}


T_START = int(np.datetime64("2023-01-01", "ms").astype("int64"))


def _rcut(sp):
    """Última fila cuyo instante de decisión cae antes del día en que los dos futuros divergen."""
    return int(np.searchsorted(sp.t, T_START + (CUT_DAY - 1) * 86_400_000))


def _row(sp, day):
    return int(np.searchsorted(sp.t, T_START + day * 86_400_000))


def test_panel_columns_ignore_the_future(panels):
    a, b = panels
    r = _rcut(a)
    assert r > 1000 and not np.allclose(np.nan_to_num(a.px[r + 5:]), np.nan_to_num(b.px[r + 5:]))   # el futuro sí difiere
    for col in ("px", "C", "Hi", "Lo", "QV", "F", "last"):
        x, y = getattr(a, col)[:r], getattr(b, col)[:r]
        assert np.array_equal(np.isfinite(x), np.isfinite(y)), col
        assert np.allclose(np.nan_to_num(x), np.nan_to_num(y), rtol=0, atol=0), col


@pytest.mark.parametrize("cid", ["A|mezcla|LS|N10", "A|rapida|LO|N20", "B|k14|mom|N20", "B|k1|rev|N20", "C1|k7|N20"])
def test_weights_ignore_the_future(panels, cid):
    a, b = panels
    cfg = {c["id"]: c for c in P.grid()}[cid]
    wa, wb = P.weights(cfg, a, _ctx(a)), P.weights(cfg, b, _ctx(b))
    r = _rcut(a)
    assert np.abs(wa[:r]).sum() > 0, "la estrategia tiene que operar en los datos sintéticos"
    assert np.array_equal(wa[:r], wb[:r])


def test_ml_features_and_predictions_ignore_the_future(panels):
    a, b = panels
    ca, cb = _ctx(a), _ctx(b)
    xa, xb = M.build_features(a, ca["U"][20], ca["rank"]), M.build_features(b, cb["U"][20], cb["rank"])
    r = _rcut(a)
    assert np.array_equal(np.nan_to_num(xa[:r]), np.nan_to_num(xb[:r]))
    pa, ia = M.walk_forward(a, ca["U"][20], xa, 3, retrain=60, min_train=200)
    pb, _ = M.walk_forward(b, cb["U"][20], xb, 3, retrain=60, min_train=200)
    assert ia["fits"] >= 2 and np.isfinite(pa[:r]).sum() > 500
    assert np.array_equal(np.isfinite(pa[:r]), np.isfinite(pb[:r]))
    assert np.array_equal(np.nan_to_num(pa[:r]), np.nan_to_num(pb[:r]))


def test_null_target_is_a_permutation(panels):
    a, _ = panels
    c = _ctx(a)
    y = M.build_target(a, c["U"][20], 1)
    _, info = M.walk_forward(a, c["U"][20], M.build_features(a, c["U"][20], c["rank"]), 1, retrain=200, min_train=300, null=True)
    r = _row(a, 250)
    assert sorted(np.round(y[r][np.isfinite(y[r])], 6)) == sorted(np.round(info["y"][r][np.isfinite(info["y"][r])], 6))


def _mini(px, G=None, last=None):
    px = np.asarray(px, float)
    R, N = px.shape
    z = np.zeros((R, N))
    return StepPanel([f"S{i}" for i in range(N)], 86_400_000 * np.arange(R, dtype="int64"), px, px.copy(), px.copy(), px.copy(),
                     z + 1e6, z.copy(), z.copy() if G is None else np.asarray(G, float), px.copy() if last is None else np.asarray(last, float))


def test_engine_accounting_long_with_costs():
    sp = _mini([[100.0], [110.0], [110.0]])
    W = np.array([[1.0], [1.0], [1.0]])
    rank = np.ones((3, 1))
    res = simulate(sp, W, rank, CostModel(fee=0.0005, slip_bps=(1, 1, 1, 1)))
    assert res.gross[0] == pytest.approx(0.10)
    assert res.cost[0] == pytest.approx(0.0006)                     # 5 pb + 1 pb sobre 1,0 de rotación
    assert res.ret[0] == pytest.approx(0.10 - 0.0006)
    assert np.allclose(res.ret, res.gross + res.funding - res.cost)


def test_engine_position_stop_exits_at_the_given_price_and_stays_out():
    px = np.array([[100.0, 100.0], [400.0, 100.0], [400.0, 100.0]])      # S0 se cuadruplica en el primer día
    sp = _mini(px)                                                        # Hi/Lo del panel = precio de cada fila
    W = np.array([[-0.1, 0.1], [-0.1, 0.1], [-0.1, 0.1]])
    rank = np.ones((3, 2))
    cm = CostModel(fee=0.0005, slip_bps=(1, 1, 1, 1))
    base = simulate(sp, W, rank, cm)
    assert base.gross[0] == pytest.approx(-0.30)                          # sin stop: −10 % × +300 %
    calls = []

    def exit_at(r, i, x, is_short):
        calls.append((r, i, x, is_short))
        return 220.0                                                      # cierre de la vela que tocó +100 %

    res = simulate(sp, W, rank, cm, stop=1.0, stop_exit=exit_at)
    assert calls == [(0, 0, 1.0, True)] and len(res.meta["stops"]) == 1
    assert res.gross[0] == pytest.approx(-0.12)                           # sale en 220: −10 % × +120 %
    assert res.cost[0] == pytest.approx(0.2 * 0.0006 + 0.1 * 2.2 * (0.0005 + 4 * 0.0001))
    assert res.turnover[1] == pytest.approx(0.1, rel=0.2)                 # al día siguiente vuelve a entrar desde cero
    assert simulate(sp, W, rank, cm, stop=5.0, stop_exit=exit_at).gross[0] == pytest.approx(-0.30)


def test_engine_funding_sign_long_pays_short_collects():
    px = [[100.0, 100.0], [100.0, 100.0], [100.0, 100.0]]
    G = [[0.001, 0.001], [0.0, 0.0], [0.0, 0.0]]
    res = simulate(_mini(px, G), np.array([[0.5, -0.5]] * 3), np.ones((3, 2)), CostModel(fee=0.0, slip_bps=(0, 0, 0, 0)))
    assert res.funding[0] == pytest.approx(0.0)                     # neutral: lo que paga el largo lo cobra el corto
    res = simulate(_mini(px, G), np.array([[1.0, 0.0]] * 3), np.ones((3, 2)), CostModel(fee=0.0, slip_bps=(0, 0, 0, 0)))
    assert res.funding[0] == pytest.approx(-0.001)
    res = simulate(_mini(px, G), np.array([[-1.0, 0.0]] * 3), np.ones((3, 2)), CostModel(fee=0.0, slip_bps=(0, 0, 0, 0)))
    assert res.funding[0] == pytest.approx(+0.001)


def test_engine_delisted_symbol_is_settled_at_last_price():
    px = [[100.0], [np.nan], [np.nan]]
    last = [[100.0], [60.0], [60.0]]
    res = simulate(_mini(px, last=last), np.array([[1.0], [1.0], [1.0]]), np.ones((3, 1)), CostModel(fee=0.0, slip_bps=(0, 0, 0, 0)))
    assert res.gross[0] == pytest.approx(-0.40)
    assert res.lev[1] == 0.0                                        # no queda posición fantasma


def test_engine_band_skips_small_trades_but_always_closes():
    sp = _mini([[100.0], [100.0], [100.0], [100.0]])
    W = np.array([[0.50], [0.505], [0.0], [0.0]])
    res = simulate(sp, W, np.ones((4, 1)), CostModel(), band=0.01)
    assert res.turnover[1] == 0.0 and res.turnover[2] == pytest.approx(0.5, rel=2e-3)


def test_cost_model_tiers_and_stress():
    rank = np.array([[1.0, 5.0, 20.0, 99.0]])
    c = CostModel().per_side(rank)[0]
    assert np.allclose(c, [0.0006, 0.0007, 0.0009, 0.0013])
    assert np.allclose(CostModel(mult=2.0).per_side(rank)[0], 2 * c)


def test_universe_is_point_in_time_and_excludes_non_crypto(panels):
    a, _ = panels
    c = _ctx(a)
    u = c["U"][10]
    assert u.sum(axis=1).max() <= 10
    d = a.sym.index("AA11USDT")
    u20 = c["U"][20]
    assert u20[_row(a, 200):_row(a, 290), d].all() and not u20[_row(a, 310):, d].any(), "un delistado no puede seguir en el universo"
    assert not U.is_crypto(["USDCUSDT", "QQQUSDT", "XAUUSDT"]).any()
    late = np.array([U.TRADFI_SINCE_MS + 1.0, U.TRADFI_SINCE_MS - 1.0])
    assert list(U.is_crypto(["NUEVOSINTIPOUSDT", "VIEJOSINTIPOUSDT"], late)) == [False, True]


def test_grid_is_the_preregistered_64():
    g = P.grid()
    assert len(g) == 64 and len({c["id"] for c in g}) == 64
    assert {f: sum(1 for c in g if c["family"] == f) for f in ("A", "B", "C1", "C2", "D")} == {"A": 24, "B": 24, "C1": 6, "C2": 6, "D": 4}
    assert P.IS == ("2020-01-01", "2024-01-01") and P.OOS[0] == "2024-01-01" and P.BAND == 0.0
    assert P.ACCEPT == {"is_sharpe": 1.0, "oos_sharpe": 0.5, "delay_keep": 0.7, "plateau": 0.7}


def test_metrics_basic():
    r = np.full(400, 0.001)
    r[::2] = -0.0005
    z = np.zeros(400)
    m = metrics(SimResult(86_400_000 * np.arange(400, dtype="int64"), r, r, z, z, z, z + 1, z, z + 1))
    assert m["total"] == pytest.approx(np.prod(1 + r) - 1) and m["maxdd"] < 0 and m["sharpe"] > 0


# ---------------------------------------------------------------- anexo H: NQMaster por módulo con costos de Binance
def _nq_frame():
    import pandas as pd
    days = [int(d.strftime("%Y%m%d")) for d in list(pd.bdate_range("2021-01-04", periods=40)) + list(pd.bdate_range("2024-01-02", periods=40))]
    rows = []
    for k, day in enumerate(days):                          # GOOD: bruto +0,50 % o -0,10 % alternados; BAD: bruto 0,05 % siempre
        rows.append({"date": day, "mod": "GOOD", "tin": 600, "tout": 660, "u": 0.0, "w": 1.0, "entry": 10000.0, "gross": 0.005 if k % 2 == 0 else -0.001})
        rows.append({"date": day, "mod": "BAD", "tin": 630, "tout": 700, "u": 0.0, "w": 2.0, "entry": 10000.0, "gross": 0.0005})
    X = pd.DataFrame(rows)
    X["u"] = X.gross * 2.0 * X.entry - 2.90
    return X


def test_nq_modules_select_uses_only_the_in_sample_rows(monkeypatch):
    from helix.research import nq_modules as M
    monkeypatch.setattr(M, "SELECT", {"min_trades": 30, "pf": 1.30, "pf_stress": 1.10})
    X = _nq_frame()
    table = M.module_table(X)
    assert table["GOOD"]["IS"]["n"] == 40 and table["GOOD"]["OOS"]["n"] == 40
    assert M.select(table, "T05") == ["GOOD"]               # BAD gana 0,05 % bruto y paga 0,11 %: no entra
    assert table["BAD"]["IS"]["MNQ"]["win_rate"] == 1.0 and table["BAD"]["IS"]["T05"]["win_rate"] == 0.0   # el costo da vuelta el winrate
    worse = X.copy()
    worse.loc[(worse["mod"] == "GOOD") & (worse.date >= M.OOS_FROM), "gross"] = -0.01                        # arruinar el OOS no cambia la elección
    assert M.select(M.module_table(worse), "T05") == ["GOOD"]
    monkeypatch.setattr(M, "SELECT", {"min_trades": 60, "pf": 1.30, "pf_stress": 1.10})
    assert M.select(table, "T05") == []                     # con menos trades que el mínimo no se elige nada


def test_nq_modules_set_metrics_three_cases_and_simultaneous_weight():
    import numpy as np
    from helix.research import nq_modules as M
    X = _nq_frame()
    P = X[X.date >= M.OOS_FROM]
    c = M.COSTS["T05"]
    m = M.set_metrics(P, c)
    net, yrs = ((P.gross - c) * P.w).sum(), M._years(P)
    assert np.isclose(m["anual_sobre_nocional_pct"], net / yrs * 100)
    cases = m["tres_casos_anual_pct"]
    assert cases["completo"] > cases["menos_35"] > cases["cero"] and cases["cero"] < 0
    assert np.isclose(cases["cero"], -(c * P.w).sum() / yrs * 100)
    assert m["peso_maximo_simultaneo"] == 3.0               # GOOD 600-660 (peso 1) se pisa con BAD 630-700 (peso 2)
    assert set(m["por_anio_pct"]) == {2024}
    u = M.mnq_usd(P)
    assert np.isclose(u["usd_por_anio"], (P.u * P.w).sum() / yrs)
    assert np.isclose(u["tres_casos_usd_por_anio"]["cero"], -(2.90 * P.w).sum() / yrs)
    assert M.set_metrics(P.iloc[:0], c) == {"n": 0}
