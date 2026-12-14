"""Panel de control: token, base vacía sin errores, forma de cada endpoint, ajustes todo-o-nada y controles."""
import datetime as dt
import json
import re
import stat

import pytest
from fastapi.testclient import TestClient

from helix import settings as ST
from helix.panel import app as PA
from helix.panel.demo_seed import seed

TOKEN = "token-de-prueba-0123456789"
H = {"X-Helix-Token": TOKEN}
GETS = ["state", "equity", "equity?days=30", "calendar", "positions", "fills", "fills?limit=5", "orders", "targets",
        "events", "events?level=warn", "graph", "brain", "ml", "research", "settings"]


def ms(day: str, hour: int = 0) -> int:
    return int(dt.datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=dt.UTC).timestamp() * 1000) + hour * 3_600_000


def put_daily(store, rows):
    """rows = [(fecha, equity, pnl, ret)]"""
    store.xm("INSERT INTO daily (date, equity, pnl, ret, fees, funding, turnover, trades, gross) VALUES (?,?,?,?,?,?,?,?,?)",
             [(d, e, p, r, 1.0, 0.1, 0.3, 4, 1.1) for d, e, p, r in rows])


@pytest.fixture()
def client(store, monkeypatch):
    monkeypatch.setenv("HELIX_PANEL_TOKEN", TOKEN)
    monkeypatch.delenv("HELIX_ALLOW_LIVE", raising=False)
    return TestClient(PA.create_app(store))


@pytest.fixture()
def demo(store, client):
    seed(store)
    return client


def get(c, path, code=200):
    r = c.get(f"/api/{path}", headers=H)
    assert r.status_code == code, (path, r.status_code, r.text[:300])
    return r.json()


# ------------------------------------------------------------------ acceso
def test_every_api_route_needs_the_token(client):
    for path in GETS:
        assert client.get(f"/api/{path}").status_code == 401, path
        assert client.get(f"/api/{path}", headers={"X-Helix-Token": TOKEN + "x"}).status_code == 401, path
        assert client.get(f"/api/{path}", headers=H).status_code == 200, path
    assert client.put("/api/settings", json={"risk_scale": 0.5}).status_code == 401
    assert client.post("/api/control", json={"action": "kill"}).status_code == 401
    assert client.get("/api/no-existe").status_code == 401                 # ni siquiera revela qué rutas existen
    r = client.get("/api/no-existe", headers=H)
    assert r.status_code == 404 and "error" in r.json()


def test_static_is_served_with_security_headers_and_no_external_urls(client):
    r = client.get("/")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    csp = r.headers["content-security-policy"]
    assert "default-src 'self'" in csp and "script-src 'self'" in csp and "connect-src 'self'" in csp
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    assert client.get("/api/state", headers=H).headers["cache-control"] == "no-store"
    for f in sorted(PA.STATIC.iterdir()):
        text = f.read_text(encoding="utf-8")
        urls = [u for u in re.findall(r"https?://[^\s'\"`)]+", text) if not u.startswith("http://www.w3.org/")]
        assert not urls, (f.name, urls)                                     # sin CDN, sin fuentes web
        assert client.get(f"/{f.name}").status_code == 200


def test_token_is_generated_once_and_kept_private(store, monkeypatch, capsys):
    monkeypatch.delenv("HELIX_PANEL_TOKEN", raising=False)
    app = PA.create_app(store)
    path = store.path.parent / "panel_token"
    tok = path.read_text().strip()
    assert len(tok) >= 24 and app.state.token == tok and tok in capsys.readouterr().out
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    again = PA.create_app(store)                                            # reiniciar no cambia el token
    assert again.state.token == tok and tok not in capsys.readouterr().out
    c = TestClient(again)
    assert c.get("/api/state", headers={"X-Helix-Token": tok}).status_code == 200
    assert c.get("/api/state", headers=H).status_code == 401


# ------------------------------------------------------------------ base vacía
def test_fresh_install_returns_zeros_and_nulls_never_500(client):
    for path in GETS:
        get(client, path)
    st = get(client, "state")
    assert st["equity"] is None and st["pnl_day"] == 0 and st["pnl_total"] == 0 and st["drawdown"] == 0
    assert st["mode"] == "paper" and st["paused"] is False and st["kill"] is False
    assert st["kpis"]["days"] == 0 and st["kpis"]["sharpe"] is None and st["kpis"]["max_dd"] is None
    assert st["validated"] == {"accepted": 0, "total": 0} and st["heartbeat"] == {}
    assert st["llm"]["backend"] == "off" and st["llm"]["last_ts"] is None
    assert st["risk_scale"] == 1.0 and st["llm_risk_scale"] == 1.0 and st["risk_effective"] == 1.0
    assert st["replay"] is None and st["market_context"] is None and st["demo"] is False and st["rebase_pending"] is False
    assert get(client, "equity")["points"] == [] and get(client, "calendar")["days"] == []
    assert get(client, "positions") == {"positions": []} and get(client, "fills") == {"fills": []}
    assert get(client, "graph") == {"nodes": [], "edges": []}
    ml = get(client, "ml")
    assert ml == {"models": [], "champion": None, "shadow": None, "ml_live": None}
    assert get(client, "brain") == {"decisions": [], "lessons": [], "experiments": [], "supervisor_report": None}
    assert get(client, "research") == {"rows": [], "summary": None, "nq_on_qqq": None}


# ------------------------------------------------------------------ base de demostración
def test_demo_state_and_lists(demo):
    st = get(demo, "state")
    for k in ("mode", "paused", "kill", "risk_scale", "capital_base", "now", "equity", "equity_peak", "drawdown", "pnl_day",
              "pnl_day_pct", "pnl_total", "pnl_total_pct", "gross", "net", "upnl", "kpis", "heartbeat", "validated", "llm"):
        assert k in st, k
    for k in ("sharpe", "win_days", "profit_factor", "expectancy_day", "max_dd", "cagr", "vol", "best_day", "worst_day", "days"):
        assert k in st["kpis"], k
    assert st["demo"] is True and st["equity"] > 0 and st["equity_peak"] >= st["equity"] and st["drawdown"] <= 0
    assert st["kpis"]["days"] >= 200 and 0 < st["kpis"]["win_days"] < 1 and st["kpis"]["max_dd"] < 0
    assert st["validated"]["total"] == 65 and st["validated"]["accepted"] == 2
    assert st["llm_risk_scale"] == 0.8 and st["risk_effective"] == pytest.approx(st["risk_scale"] * 0.8)
    assert st["market_context"]["label"] and st["llm"]["last_assessment"]
    assert "runner" in st["heartbeat"] and st["heartbeat"]["runner"]["age_s"] >= 0

    pos = get(demo, "positions")["positions"]
    assert pos and all(p["side"] in ("long", "short") and isinstance(p["sleeves"], list) and p["sleeves"] for p in pos)
    assert [abs(p["weight"]) for p in pos] == sorted((abs(p["weight"]) for p in pos), reverse=True)
    fills = get(demo, "fills?limit=1000")["fills"]
    assert len(get(demo, "fills?limit=5")["fills"]) == 5
    assert any(f["order_id"] is None for f in fills)                         # liquidación sin orden: no rompe
    assert get(demo, "orders?limit=3")["orders"][0]["status"]
    tg = get(demo, "targets")["targets"]
    assert tg and {"ts", "sleeve", "symbol", "weight"} <= set(tg[0])
    ev = get(demo, "events?level=error")["events"]
    assert ev and all(e["level"] == "error" for e in ev)
    assert demo.get("/api/events?level=cualquiera", headers=H).status_code == 400


def test_demo_equity_and_calendar(demo):
    eq = get(demo, "equity")
    pts = eq["points"]
    assert 2 <= len(pts) <= 1500 and pts == sorted(pts) and eq["source"] == "equity"
    assert len(eq["daily"]) >= 200 and {"date", "equity", "pnl", "ret", "fees", "funding", "turnover", "trades"} <= set(eq["daily"][0])
    short = get(demo, "equity?days=30")
    assert short["points"][0][0] > pts[0][0] and len(short["daily"]) <= 32 and short["peak_before"] is not None
    cal = get(demo, "calendar")
    assert cal["month"] == cal["months"][-1] and cal["days"]
    assert cal["total_pnl"] == pytest.approx(sum(d["pnl"] for d in cal["days"]))
    assert cal["win_days"] + cal["loss_days"] <= len(cal["days"])
    first = get(demo, f"calendar?month={cal['months'][0]}")
    assert first["month"] == cal["months"][0] and all(d["date"].startswith(first["month"]) for d in first["days"])
    assert get(demo, "calendar?month=1999-01")["days"] == []
    assert demo.get("/api/calendar?month=2026-13", headers=H).status_code == 400


def test_demo_knowledge_endpoints(demo):
    g = get(demo, "graph")
    kinds = {n["kind"] for n in g["nodes"]}
    assert {"family", "config", "sleeve", "asset", "feature", "model", "risk", "lesson", "experiment", "decision", "regime",
            "data", "instrument"} <= kinds
    ids = {n["id"] for n in g["nodes"]}
    assert g["edges"] and all(e["src"] in ids and e["dst"] in ids for e in g["edges"])
    b = get(demo, "brain")
    assert b["decisions"] and isinstance(b["decisions"][0]["applied"], bool) and {d["actor"] for d in b["decisions"]} >= {"human", "llm"}
    assert b["lessons"] and b["lessons"][0]["data"]["detail"] and b["experiments"] and b["experiments"][0]["data"]["status"]
    out = b["supervisor_report"]["out"]
    assert out["assessment"] and out["regime"]["label"] and out["risk"]["action"] and isinstance(out["alerts"], list)
    ml = get(demo, "ml")
    assert ml["champion"]["status"] == "champion" and ml["shadow"]["status"] == "sombra"
    imp = ml["champion"]["importance"]
    assert imp and set(imp[0]) == {"feature", "value"} and [x["value"] for x in imp] == sorted((x["value"] for x in imp), reverse=True)
    assert ml["ml_live"]["top_features"] and "ic_30d" in ml["ml_live"]
    rs = get(demo, "research")
    assert len(rs["rows"]) == 65 and all(isinstance(r[k], dict) for r in rs["rows"] for k in ("params", "is_m", "oos_m", "stress_m"))
    assert {r["verdict"] for r in rs["rows"]} == {"ACEPTADA", "elegida, rechazada", "no elegida", "control"}
    sel = rs["summary"]["selection"]
    pick = next(v["pick"] for v in sel.values() if v["accepted"])
    x = rs["summary"]["extra"]["picks"][pick]
    assert set(x["three_cases_oos"]) == {"completo", "menos_35", "cero"} and x["by_year"]
    assert x["three_cases_oos"]["cero"]["cagr"] < x["three_cases_oos"]["menos_35"]["cagr"] < x["three_cases_oos"]["completo"]["cagr"]


def test_demo_seed_never_writes_over_real_data_or_settings(store, tmp_path):
    from helix.panel import demo_seed
    from helix.store import Store

    store.set("risk_scale", 0.4, by="human")                                # alcanza con un ajuste real
    with pytest.raises(RuntimeError):
        seed(store)
    assert store.get("demo") is None and store.q("SELECT COUNT(*) AS n FROM research")[0]["n"] == 0
    store.x("DELETE FROM settings")
    put_daily(store, [("2026-03-01", 10_000.0, 0.0, 0.0)])
    with pytest.raises(RuntimeError):
        seed(store)
    assert store.get("demo") is None and len(store.q("SELECT * FROM daily")) == 1
    assert demo_seed.main([str(store.path)]) == 1 and demo_seed.main([str(store.path), "--force"]) == 2   # no hay forma de forzarlo
    assert len(store.q("SELECT * FROM daily")) == 1

    other = Store(tmp_path / "demo.sqlite")                                  # una base de demo sí se rehace entera
    try:
        seed(other)
        other.set("kill", True, by="human")
        other.set("risk_rebase", True, by="human")
        n = other.q("SELECT COUNT(*) AS n FROM daily")[0]["n"]
        seed(other)
        assert other.get("demo") is True and other.get("kill") is None and other.get("risk_rebase") is None
        assert other.q("SELECT COUNT(*) AS n FROM daily")[0]["n"] == n
    finally:
        other.close()


# ------------------------------------------------------------------ cálculos
def test_kpis_use_the_stored_close_to_close_rows(store, client):
    put_daily(store, [("2026-03-01", 10_100.0, 100.0, 0.01), ("2026-03-02", 10_000.0, -100.0, -100 / 10_100),
                      ("2026-03-03", 10_200.0, 200.0, 0.02)])
    st = get(client, "state")
    k = st["kpis"]
    assert k["days"] == 3 and k["win_days"] == pytest.approx(2 / 3) and k["profit_factor"] == pytest.approx(3.0)
    assert k["expectancy_day"] == pytest.approx(200 / 3) and k["best_day"] == pytest.approx(0.02) and k["cagr"] is None
    assert k["max_dd"] == pytest.approx(-100 / 10_100) and k["sharpe"] > 0
    assert st["equity"] == 10_200.0 and st["start_equity"] == 10_000.0 and st["pnl_total"] == pytest.approx(200.0)
    assert st["pnl_day"] == pytest.approx(200.0) and st["pnl_day_date"] == "2026-03-03"
    eq = get(client, "equity")
    assert eq["source"] == "daily" and [p[1] for p in eq["points"]] == [10_100.0, 10_000.0, 10_200.0]
    cal = get(client, "calendar?month=2026-03")
    assert cal["total_pnl"] == pytest.approx(200.0) and cal["win_days"] == 2 and cal["loss_days"] == 1


def test_a_declared_deposit_is_not_counted_as_profit(store, client):
    put_daily(store, [("2026-03-01", 10_000.0, 0.0, 0.0), ("2026-03-02", 10_100.0, 100.0, 0.01),
                      ("2026-03-03", 15_150.0, 50.0, 50 / 10_100), ("2026-03-04", 15_250.0, 100.0, 100 / 15_150)])
    days = {d["date"]: d["pnl"] for d in get(client, "calendar?month=2026-03")["days"]}
    assert days["2026-03-03"] == pytest.approx(50.0)                         # el salto de 5.000 fue un depósito


def test_legacy_rows_with_zero_pnl_are_rederived_from_equity(store, client):
    put_daily(store, [(f"2026-03-0{i + 1}", e, 0.0, 0.0) for i, e in enumerate([10_000.0, 10_100.0, 10_000.0, 10_200.0, 10_300.0])])
    days = [d["pnl"] for d in get(client, "calendar?month=2026-03")["days"]]
    assert days == pytest.approx([0.0, 100.0, -100.0, 200.0, 100.0])
    k = get(client, "state")["kpis"]
    assert k["win_days"] == pytest.approx(3 / 5) and k["profit_factor"] == pytest.approx(4.0)


def test_day_pnl_uses_the_last_close_or_the_open_day(store, client):
    put_daily(store, [("2026-03-09", 10_000.0, 0.0, 0.0), ("2026-03-10", 10_400.0, 400.0, 0.04)])
    store.x("INSERT INTO equity (ts, equity, gross, net, upnl, mode) VALUES (?,?,?,?,?,?)", (ms("2026-03-11"), 10_400.0, 1.2, 0.0, 5.0, "paper"))
    st = get(client, "state")                                                # la marca de las 00:00 es el cierre del día 10
    assert st["pnl_day"] == pytest.approx(400.0) and st["pnl_day_date"] == "2026-03-10" and st["gross"] == 1.2
    store.x("INSERT INTO equity (ts, equity, gross, net, upnl, mode) VALUES (?,?,?,?,?,?)", (ms("2026-03-11", 12), 10_500.0, 1.3, 0.1, 9.0, "paper"))
    store.set("risk_state", {"day": "2026-03-11", "day_start_equity": 10_400.0, "peak_equity": 10_500.0, "paused_until_day": "2026-03-11"})
    st = get(client, "state")
    assert st["equity"] == 10_500.0 and st["pnl_day"] == pytest.approx(100.0) and st["pnl_day_date"] == "2026-03-11"
    assert st["pnl_day_pct"] == pytest.approx(100 / 10_400) and st["auto_pause"] is True


def test_equity_is_capped_at_1500_points_and_keeps_the_last_mark(store, client):
    t0 = ms("2026-01-01")
    store.xm("INSERT INTO equity (ts, equity, gross, net, upnl, mode) VALUES (?,?,?,?,?,?)",
             [(t0 + i * 60_000, 10_000.0 + i, 1.0, 0.0, 0.0, "paper") for i in range(6000)])
    eq = get(client, "equity")
    assert 1000 < len(eq["points"]) <= 1500 and eq["points"][-1] == [t0 + 5999 * 60_000, 15_999.0]
    day = get(client, "equity?days=1")                                       # el rango se cuenta desde el último dato, no desde el reloj
    assert day["points"][0][0] >= t0 + 5999 * 60_000 - 86_400_000 and day["peak_before"] is not None


def test_nan_and_odd_shapes_do_not_break_the_json(store, client):
    store.x("INSERT INTO models (name, trained_at, train_rows, metrics, importance, status, path) VALUES (?,?,?,?,?,?,?)",
            ("m", 1, None, '{"ic_oos": NaN, "folds": 3}', json.dumps([["a", 0.2], ["b", float("inf")], ["c", 0.5]]), "sombra", ""))
    store.x("INSERT INTO research (id, family, params, is_m, oos_m, stress_m, verdict, updated_at) VALUES (?,?,?,?,?,?,?,?)",
            ("X|1", "A", "no es json", '{"sharpe": NaN}', "", None, "no elegida", 1))
    store.x("INSERT INTO positions (venue, symbol, qty, entry, mark, notional, weight, upnl, sleeves, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("um", "BTCUSDT", -0.1, 100.0, 101.0, -10.1, -0.1, -0.1, "A|x, B|y", 1))
    store.x("INSERT INTO fills (ts, venue, symbol, side, qty, price, fee, realized, order_id, mode) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (1, "um", "OLDUSDT", "SELL", 1.0, 2.0, 0.0, 0.0, None, "paper"))
    store.set("market_context", {"label": "lateral", "btc_ret_1d": float("nan")})
    ml = get(client, "ml")
    assert ml["shadow"]["metrics"] == {"ic_oos": None, "folds": 3} and ml["shadow"]["train_rows"] is None and ml["champion"] is None
    assert [x["feature"] for x in ml["shadow"]["importance"]] == ["c", "a"]
    row = get(client, "research")["rows"][0]
    assert row["params"] == {} and row["is_m"] == {"sharpe": None} and row["stress_m"] == {}
    p = get(client, "positions")["positions"][0]
    assert p["side"] == "short" and p["sleeves"] == ["A|x", "B|y"]
    assert get(client, "fills")["fills"][0]["order_id"] is None
    assert get(client, "state")["market_context"] == {"label": "lateral", "btc_ret_1d": None}


def test_replay_and_supervisor_keys_are_exposed(store, client):
    store.set("replay", {"from": "2024-01-01", "to": "2026-12-01", "sleeves": {"B|k14|mom|N20": 1.0}, "note": "x"})
    store.set("supervisor_report", {"ts": 123, "out": {"assessment": "todo en orden", "risk": {"action": "mantener"}}, "applied": False})
    store.set("ml_live", {"status": "sombra", "ic_30d": 0.1, "top_features": [["vol_30", 0.05]]})
    st = get(client, "state")
    assert st["replay"]["sleeves"] == {"B|k14|mom|N20": 1.0}
    assert st["llm"] == {"backend": "off", "last_ts": 123, "last_assessment": "todo en orden", "last_action": "mantener"}
    assert get(client, "brain")["supervisor_report"]["out"]["assessment"] == "todo en orden"
    assert get(client, "ml")["ml_live"]["top_features"] == [["vol_30", 0.05]]


# ------------------------------------------------------------------ ajustes
def test_settings_get_describes_limits_and_hard_caps(client):
    s = get(client, "settings")
    assert set(s) == {"values", "defaults", "limits", "enums", "bools", "hard", "allow_live"}
    assert s["values"] == s["defaults"] and s["allow_live"] is False and s["hard"] == ST.HARD
    assert s["limits"]["llm_risk_scale"] == [0.0, 1.0] and "live" in s["enums"]["mode"] and "paused" in s["bools"]


def test_put_settings_is_all_or_nothing(store, client):
    before = ST.load(store)
    n_events = len(store.q("SELECT * FROM events"))
    r = client.put("/api/settings", headers=H, json={"risk_scale": 0.5, "target_vol": 9, "no_existe": 1, "paused": "sí"})
    assert r.status_code == 400 and set(r.json()["errors"]) == {"target_vol", "no_existe", "paused"}
    assert ST.load(store) == before and len(store.q("SELECT * FROM events")) == n_events
    for bad in ([], "x", {}):
        assert client.put("/api/settings", headers=H, json=bad).status_code == 400
    assert client.put("/api/settings", headers=H, content=b"{no es json").status_code == 400
    assert ST.load(store) == before


def test_put_settings_applies_valid_changes_and_logs_them(store, client):
    r = client.put("/api/settings", headers=H, json={"risk_scale": 0.5, "llm_risk_scale": 0.6, "universe_size": 20})
    assert r.status_code == 200 and r.json()["ok"] is True
    assert set(r.json()["changed"]) == {"risk_scale", "llm_risk_scale"}      # universe_size ya valía 20
    assert r.json()["values"]["risk_scale"] == 0.5 and ST.load(store)["llm_risk_scale"] == 0.6
    st = get(client, "state")
    assert st["risk_scale"] == 0.5 and st["llm_risk_scale"] == 0.6 and st["risk_effective"] == pytest.approx(0.3)
    ev = [e for e in get(client, "events")["events"] if e["source"] == "settings"]
    assert len(ev) == 2 and all("human" in e["message"] for e in ev)
    sl = {"A|x": {"enabled": True, "alloc": 0.7}, "B|y": {"enabled": True, "alloc": 0.6}}
    r = client.put("/api/settings", headers=H, json={"sleeves": sl})
    assert r.status_code == 400 and "sleeves" in r.json()["errors"]          # las mangas activas no pueden sumar más de 1
    sl["B|y"]["alloc"] = 0.3
    assert client.put("/api/settings", headers=H, json={"sleeves": sl}).status_code == 200 and ST.load(store)["sleeves"] == sl


def test_hard_caps_and_live_mode_cannot_be_bypassed_from_the_panel(store, client, monkeypatch):
    for key, value in (("gross_leverage_cap", ST.HARD["max_gross_leverage"] + 0.5), ("weight_cap", 0.9), ("drawdown_kill", 0.9),
                       ("daily_loss_limit", 0.5), ("risk_scale", 1.5), ("llm_risk_scale", 1.2)):
        r = client.put("/api/settings", headers=H, json={key: value})
        assert r.status_code == 400 and key in r.json()["errors"], key
    r = client.put("/api/settings", headers=H, json={"mode": "live"})
    assert r.status_code == 400 and "HELIX_ALLOW_LIVE" in r.json()["errors"]["mode"] and ST.load(store)["mode"] == "paper"
    monkeypatch.setenv("HELIX_ALLOW_LIVE", "1")
    assert get(client, "settings")["allow_live"] is True
    assert client.put("/api/settings", headers=H, json={"mode": "live"}).status_code == 200 and get(client, "state")["mode"] == "live"


# ------------------------------------------------------------------ control
def test_control_actions_set_flags_and_leave_a_trace(store, client):
    def act(action):
        r = client.post("/api/control", headers=H, json={"action": action})
        assert r.status_code == 200 and r.json()["ok"] is True and r.json()["action"] == action, r.text
        return r.json()["state"]

    assert act("pause")["paused"] is True and ST.load(store)["paused"] is True
    assert act("resume")["paused"] is False
    assert act("kill")["kill"] is True and ST.load(store)["kill"] is True
    assert act("reset_kill")["kill"] is False
    assert act("supervisor_now")["supervisor_request"] and store.get("supervisor_request")
    assert act("rebase")["rebase_pending"] is True and store.get("risk_rebase") is True
    done = ["pause", "resume", "kill", "reset_kill", "supervisor_now", "rebase"]
    dec = get(client, "brain")["decisions"]
    assert sorted(d["action"] for d in dec) == sorted(done)
    assert all(d["actor"] == "human" and d["applied"] is True and d["rationale"] for d in dec)
    ev = [e for e in get(client, "events")["events"] if e["source"] == "panel" and e["kind"] == "control"]
    assert sorted(e["data"]["action"] for e in ev) == sorted(done)
    assert {e["level"] for e in ev if e["data"]["action"] in ("kill", "reset_kill")} == {"warn"}


def test_control_rejects_unknown_actions(store, client):
    for body in ({"action": "borrar_todo"}, {}, [], {"action": None}):
        r = client.post("/api/control", headers=H, json=body)
        assert r.status_code == 400 and "error" in r.json()
    assert client.post("/api/control", headers=H, content=b"no es json").status_code == 400
    assert store.q("SELECT * FROM decisions") == [] and ST.load(store)["kill"] is False
