"""Supervisor (Claude) y grafo de conocimiento: límites que no dependen del prompt."""
import json
import subprocess

import pytest

from helix import settings as ST
from helix.brain import graph, supervisor as SV
from helix.live import portfolio


def _out(**risk):
    return {"assessment": "todo en orden", "regime": {"label": "lateral", "confidence": 0.6, "evidence": "BTC 30 d +1 %"},
            "risk": {"action": "mantener", "llm_risk_scale": 1.0, "reason": "", **risk},
            "alerts": [{"severity": "aviso", "title": "costos", "detail": "arriba de lo previsto"}],
            "lessons": [{"title": "lección", "detail": "d", "evidence": "e", "related": ["family:B", "no:existe"]}],
            "experiments": [{"title": "exp", "hypothesis": "h", "test": "t"}], "questions": []}


def test_schema_is_closed_everywhere():
    def walk(n):
        if isinstance(n, dict):
            if n.get("type") == "object":
                assert n.get("additionalProperties") is False and set(n["required"]) == set(n["properties"])
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    walk(SV.SCHEMA)


def test_supervisor_can_lower_and_restore_its_own_scale_only(store):
    r = SV.apply(store, _out(action="ajustar_escala", llm_risk_scale=0.5, reason="errores de órdenes"), {"backend": "test"})
    s = ST.load(store)
    assert r["applied"] and s["llm_risk_scale"] == 0.5 and s["risk_scale"] == 1.0
    SV.apply(store, _out(action="ajustar_escala", llm_risk_scale=7.0, reason="x"), {"backend": "test"})
    assert ST.load(store)["llm_risk_scale"] == 1.0                  # 7 se recorta a 1: nunca por encima del humano
    assert ST.load(store)["mode"] == "paper" and ST.load(store)["kill"] is False


def test_supervisor_pause_is_one_way_and_respects_permissions(store):
    ST.apply(store, "llm_can_pause", False)
    assert not SV.apply(store, _out(action="pausar"), {"backend": "test"})["applied"]
    assert ST.load(store)["paused"] is False
    ST.apply(store, "llm_can_pause", True)
    assert SV.apply(store, _out(action="pausar"), {"backend": "test"})["applied"]
    SV.apply(store, _out(action="mantener"), {"backend": "test"})
    assert ST.load(store)["paused"] is True                         # solo un humano la levanta
    ST.apply(store, "llm_can_reduce_risk", False)
    assert not SV.apply(store, _out(action="ajustar_escala", llm_risk_scale=0.2), {"backend": "test"})["applied"]
    assert ST.load(store)["llm_risk_scale"] == 1.0


def test_garbage_output_degrades_to_no_action(store):
    bad = {"assessment": 5, "regime": {"label": "LUNA", "confidence": "x" if False else 9}, "risk": {"action": "comprar_todo", "llm_risk_scale": "abc"},
           "alerts": [{}] * 20, "lessons": None, "experiments": None, "questions": None}
    r = SV.apply(store, bad, {"backend": "test"})
    assert not r["applied"] and r["out"]["risk"]["action"] == "mantener" and r["out"]["regime"]["label"] == "sin_datos"
    assert len(r["out"]["alerts"]) == 5 and ST.load(store) == {**ST.DEFAULTS}


def test_review_writes_knowledge_graph_and_audit_trail(store):
    store.node("family:B", "family", "B", 1.0)
    SV.apply(store, _out(), {"backend": "test", "cost_usd_est": 0.01})
    g = store.graph()
    kinds = {n["kind"] for n in g["nodes"]}
    assert {"regime", "decision", "lesson", "experiment"} <= kinds
    lesson = next(n["id"] for n in g["nodes"] if n["kind"] == "lesson")
    assert {"src": lesson, "dst": "family:B"} in [{"src": e["src"], "dst": e["dst"]} for e in g["edges"]]
    assert not any(e["dst"] == "no:existe" for e in g["edges"])
    assert store.q("SELECT COUNT(*) n FROM decisions WHERE actor='llm' AND action='review'")[0]["n"] == 1
    assert store.get("supervisor_report")["out"]["assessment"] == "todo en orden"


def test_claude_code_backend_runs_without_tools_and_without_api_key(monkeypatch):
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"], seen["env"] = cmd, kw["env"]
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"structured_output": _out(), "total_cost_usd": 0.02, "session_id": "s"}), stderr="")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "no-debe-pasar")
    monkeypatch.setenv("BINANCE_API_SECRET", "no-debe-pasar")
    monkeypatch.setenv("BINANCE_TESTNET_API_KEY", "no-debe-pasar")
    monkeypatch.setenv("HELIX_PANEL_TOKEN", "no-debe-pasar")
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "token-de-prueba")
    monkeypatch.setattr(SV.shutil, "which", lambda _: "/usr/bin/claude")
    monkeypatch.setattr(SV.subprocess, "run", fake_run)
    out, usage = SV.call_claude_code("estado")
    cmd = seen["cmd"]
    assert cmd[:3] == ["/usr/bin/claude", "-p", "estado"] and cmd[cmd.index("--tools") + 1] == ""
    assert cmd[cmd.index("--disallowedTools") + 1] == "mcp__*" and "--strict-mcp-config" in cmd and "--no-session-persistence" in cmd
    assert json.loads(cmd[cmd.index("--json-schema") + 1]) == SV.SCHEMA
    assert "ANTHROPIC_API_KEY" not in seen["env"] and seen["env"]["CLAUDE_CODE_OAUTH_TOKEN"] == "token-de-prueba"
    assert "no-debe-pasar" not in seen["env"].values()
    assert out["assessment"] == "todo en orden" and usage["cost_usd_reported"] == 0.02


def test_supervisor_failure_never_raises_and_is_logged(store, monkeypatch):
    ST.apply(store, "llm_backend", "claude_code")
    monkeypatch.setattr(SV.shutil, "which", lambda _: None)
    r = SV.run_once(store)
    assert "error" in r and store.q("SELECT COUNT(*) n FROM events WHERE source='supervisor' AND level='error'")[0]["n"] == 1
    assert store.get("supervisor_last") > 0                         # no reintenta en bucle


def test_api_backend_respects_daily_budget(store, monkeypatch):
    ST.apply(store, "llm_backend", "api")
    ST.apply(store, "llm_daily_budget_usd", 0.05)
    store.decision("llm", "review", {}, "x", False, backend="api", usage={"cost_usd_est": 0.06})
    monkeypatch.setattr(SV, "call_api", lambda *a, **k: pytest.fail("no debe llamar a la API sin presupuesto"))
    assert SV.run_once(store)["skipped"] == "presupuesto diario agotado"


def test_snapshot_is_compact_and_dry_run_calls_nothing(store, monkeypatch):
    ST.apply(store, "llm_backend", "claude_code")
    monkeypatch.setattr(SV.subprocess, "run", lambda *a, **k: pytest.fail("dry no ejecuta nada"))
    r = SV.run_once(store, dry=True)
    assert r["prompt"].startswith("Estado actual de HELIX") and len(r["prompt"]) < 20_000
    snap = json.loads(r["prompt"].split("\n", 1)[1])
    assert snap["settings"]["mode"] == "paper" and "positions" in snap and "events" in snap
    assert "tracking" in snap and store.get("supervisor_last") is None      # el ensayo no corre el reloj del supervisor
    ST.apply(store, "llm_backend", "off")
    assert "prompt" in SV.run_once(store, dry=True)                         # y sirve también con el supervisor apagado
    assert SV.run_once(store) == {"skipped": "supervisor apagado"}


RESULTS = {
    "protocol": {"IS": ["2020-01-01", "2024-01-01"], "OOS": ["2024-01-01", "2026-12-01"]}, "panel": {"steps": 10, "symbols": 3},
    "base_rate": {"pasan_IS": 1, "pasan_IS_y_OOS": 1, "total": 2},
    "configs": {c: {"base": {"IS": {"sharpe": si, "cagr": 0.2}, "OOS": {"sharpe": so, "cagr": 0.1, "cost_yr": 0.1}},
                    "stress": {"OOS": {"cagr": 0.01}}, "delay": {"OOS": {"sharpe": so}}}
                for c, si, so in (("B|k14|mom|N20", 1.2, 0.8), ("B|k30|mom|N20", 1.3, 0.4), ("D|h3|N40", 0.8, 0.5), ("D|h3|N40|nulo", -1.0, -1.0))},
    "selection": {"B": {"pick": "B|k14|mom|N20", "accepted": True, "checks": {"1_is_sharpe": True}},
                  "D": {"pick": "D|h3|N40", "accepted": False, "checks": {"1_is_sharpe": False}}},
    "ml": {"h3|N40|real": {"fits": 5, "ic_IS": 0.1, "ic_OOS": 0.12, "ic_t_OOS": 9.0, "importance": {"vol_30": 0.05, "ret_7": 0.01}},
           "h3|N40|null": {"fits": 5, "ic_IS": 0.0, "ic_OOS": 0.001}},
}


def test_research_load_gates_sleeves_and_builds_graph(store):
    portfolio.save_research(store, RESULTS)
    v = portfolio.verdicts(store)
    assert v["B|k14|mom|N20"] == "ACEPTADA" and v["B|k30|mom|N20"] == "no elegida" and v["D|h3|N40"] == "elegida, rechazada"
    s = dict(ST.DEFAULTS, sleeves={"B|k14|mom|N20": {"enabled": True, "alloc": 0.5}, "B|k30|mom|N20": {"enabled": True, "alloc": 0.5}})
    assert portfolio.active_sleeves(s, v) == {"B|k14|mom|N20": 0.5}             # la no validada no opera aunque esté habilitada
    assert set(portfolio.active_sleeves(dict(s, require_validated=False), v)) == {"B|k14|mom|N20", "B|k30|mom|N20"}
    m = store.q("SELECT name, status, metrics FROM models")
    assert len(m) == 1 and m[0]["status"] == "sombra" and json.loads(m[0]["metrics"])["ic_nulo"] == 0.001
    g = graph.rebuild(store)
    ids = {n["id"] for n in store.graph()["nodes"]}
    assert g["nodes"] == len(ids) and {"family:B", "config:B|k14|mom|N20", "sleeve:B|k14|mom|N20", "model:hgb_rank_h3_N40", "feature:vol_30",
                                        "risk:interruptor", "experiment:protocolo", "lesson:momentum14"} <= ids
    assert "sleeve:D|h3|N40" not in ids
    SV.apply(store, _out(), {"backend": "test"})
    n1 = len(store.graph()["nodes"])
    graph.rebuild(store)                                            # reconstruir conserva lo que escribió el supervisor
    assert len(store.graph()["nodes"]) == n1
