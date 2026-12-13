"""Anexo I: la réplica del script de TradingView separa bien la variante con fuga (TV) de las operables."""
import numpy as np

from helix.research import zigzag_pa as Z


def _bars(seed: int, hours: int = 40, close_last_hour_up: bool | None = None) -> dict:
    rng = np.random.default_rng(seed)
    n = hours * 60
    t = np.arange(n, dtype=np.int64) * 60_000 + 1_700_000_000_000 // Z.H_MS * Z.H_MS
    c = 100 + np.cumsum(rng.normal(0, 0.2, n))
    o = np.r_[100.0, c[:-1]]
    if close_last_hour_up is not None:            # la última hora termina fuerte para un lado
        k = n - 60 + 10
        c[k:] += (3.0 if close_last_hour_up else -3.0) * np.linspace(0, 1, n - k)
        o[k:] = np.r_[c[k - 1], c[k:-1]]
    h = np.maximum(o, c) + 0.05
    l = np.minimum(o, c) - 0.05
    return {"t": t, "o": o, "h": h, "l": l, "c": c}


def test_zigzag_hand_case():
    o = np.array([1, 2, 3, 2.5, 2.0]); c = np.array([2, 1.5, 2.6, 2.2, 2.4])
    h = np.array([2.1, 2.2, 2.7, 2.6, 2.5]); l = np.array([0.9, 1.4, 2.4, 2.1, 1.9])
    zz = Z.zigzag(o, h, l, c)
    assert np.isnan(zz[[0, 2, 3]]).all() and zz[1] == 2.2 and zz[4] == 1.9


def test_real_and_chart_do_not_see_the_end_of_the_hour_but_tv_does():
    up, dn = _bars(7, close_last_hour_up=True), _bars(7, close_last_hour_up=False)
    first_of_last_hour = len(up["t"]) - 60
    for k in ("t", "o", "h", "l", "c"):            # mismos datos hasta el minuto 10 de la última hora
        assert np.array_equal(up[k][: first_of_last_hour + 10], dn[k][: first_of_last_hour + 10])
    for var in ("REAL", "CHART"):
        a, b = Z.pivots(up, var), Z.pivots(dn, var)
        m = first_of_last_hour + 10
        assert np.array_equal(np.isnan(a[:m]), np.isnan(b[:m]))
        assert np.allclose(np.nan_to_num(a[:m]), np.nan_to_num(b[:m]))
    a, b = Z.pivots(up, "TV"), Z.pivots(dn, "TV")
    i = first_of_last_hour
    assert not (np.isnan(a[i]) and np.isnan(b[i])) and not (a[i] == b[i]), "TV tiene que ver el cierre de la hora"


def test_orders_fill_on_the_next_open_and_costs_are_charged():
    t = np.arange(6, dtype=np.int64) * 60_000
    o = np.array([100.0, 100, 110, 110, 110, 110])
    tgt = np.array([1, 0, 0, 0, 0, 0], np.int8)    # largo al cierre de la vela 0, salida al cierre de la 1
    bar, e_i, x_i, side, gross, cost, fund = Z.simulate(t, o, tgt, 0, 0.0005, 0.0002, np.zeros(0, np.int64), np.zeros(0))
    assert list(e_i) == [1] and list(x_i) == [2] and side[0] == 1
    assert abs(gross[0] - 0.10) < 1e-12
    assert abs(cost[0] - (0.0007 + 0.0007 * 1.1)) < 1e-12
    assert abs(bar.sum() - (gross[0] - cost[0])) < 1e-12
