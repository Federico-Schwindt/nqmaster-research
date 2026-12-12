"""Línea de comandos de HELIX.  Uso: python -m helix <comando>

  doctor            chequea entorno, datos, claves y permisos (no opera)
  download          baja velas y funding del archivo público de Binance
  research          corre el protocolo pre-registrado + diagnósticos y carga todo al panel
  load-research     carga research/results.json al estado (sin recalcular)
  replay            pasa historia real por el corredor en modo papel (demo y prueba de paridad)
  run               bucle en vivo según el modo de ajustes (paper | testnet | live)
  panel             servidor web del panel de control
  supervisor        una revisión del supervisor (Claude) ahora
  reset --yes       borra la historia de operación local (papel o replay); no toca la cuenta de Binance
  rebase            tras un depósito o retiro: reinicia la referencia de drawdown
  track             lo operado contra el backtest de los mismos días + costo real de ejecución
  status            estado en una pantalla
  set CLAVE VALOR   cambia un ajuste con las mismas validaciones del panel
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time

from . import settings as ST
from .config import DATA_DIR, RESULTS_DIR, ROOT, STATE_DIR, load_dotenv
from .store import Store


def _ok(flag: bool) -> str:
    return "OK  " if flag else "FALLA"


def cmd_doctor(a) -> int:
    from .exchange.binance import LIVE, BinanceBroker, BinanceError, BinanceUM
    store = Store()
    s = ST.load(store)
    rows: list[tuple[str, bool, str]] = []
    rows.append(("python", sys.version_info >= (3, 11), sys.version.split()[0]))
    n1 = len(list((DATA_DIR / "um_1h").glob("*.npz"))) if (DATA_DIR / "um_1h").exists() else 0
    rows.append(("datos locales", True, f"{n1} símbolos en {DATA_DIR / 'um_1h'}" + ("" if n1 else " (el corredor baja 66 días por REST al primer rebalanceo)")))
    rows.append(("investigación cargada", bool(store.q("SELECT 1 FROM research LIMIT 1")), "tabla research" if store.q("SELECT 1 FROM research LIMIT 1") else "corré: python -m helix load-research"))
    try:
        c = BinanceUM(base=os.environ.get("HELIX_BINANCE_BASE") or LIVE)
        rows.append(("Binance datos públicos", True, f"desfase de reloj {c.sync_time()} ms"))
    except BinanceError as e:
        rows.append(("Binance datos públicos", False, str(e) + (" — mové el servidor a una región que Binance atienda" if e.status == 451 else "")))
    mode = a.mode or s["mode"]
    if mode in ("testnet", "live"):
        cl = BinanceUM.from_env(mode)
        if not cl.key:
            rows.append((f"claves {mode}", False, "faltan en binance/.env"))
        else:
            rows += [(f"{mode}: {n}", ok, d) for n, ok, d in BinanceBroker(cl, mode).doctor()]
    if mode == "live":
        rows.append(("HELIX_ALLOW_LIVE", os.environ.get("HELIX_ALLOW_LIVE") == "1", "definilo en .env recién después de papel y testnet"))
    exe = shutil.which("claude")
    tok = bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"))
    key = bool(os.environ.get("ANTHROPIC_API_KEY"))
    be = s["llm_backend"]
    rows.append(("supervisor", be == "off" or (be == "claude_code" and bool(exe)) or (be == "api" and key),
                 f"backend {be}; claude {'instalado' if exe else 'no instalado'}; token de suscripción {'sí' if tok else 'no'}; API key {'sí' if key else 'no'}"))
    rows.append(("token del panel", True, "definido" if os.environ.get("HELIX_PANEL_TOKEN") else "sin definir: el panel genera uno y lo guarda en el estado"))
    for name, ok, detail in rows:
        print(f"[{_ok(ok)}] {name:28s} {detail}")
    return 0 if all(ok for _, ok, _ in rows) else 1


def cmd_download(a) -> int:
    from .data import archive
    since = a.since
    syms = [x.strip().upper() for x in a.symbols.split(",") if x.strip()] if a.symbols else None
    archive.run("um", "klines", "1h", syms, a.workers, since, skip_existing=not a.refresh)
    archive.run("um", "funding", "1h", syms, a.workers, since, skip_existing=not a.refresh)
    if not syms:                                            # spot solo hace falta para la base del cash-and-carry (investigación)
        archive.run("spot", "klines", "1h", ["BTCUSDT", "ETHUSDT"], 2, since, skip_existing=not a.refresh)
    return 0


def load_research(store: Store) -> dict:
    from .brain import graph
    from .live import portfolio
    res = json.loads((RESULTS_DIR / "results.json").read_text())
    nq = RESULTS_DIR / "nq_on_qqq.json"
    portfolio.save_research(store, res, json.loads(nq.read_text()) if nq.exists() else None)
    cur = ST.load(store).get("sleeves") or {}
    acc = [s["pick"] for s in res["selection"].values() if s["accepted"]]
    auto = [c for c in acc if not c.startswith("C2")]           # el cash-and-carry no está automatizado
    new = {c: cur.get(c, {"enabled": c in auto, "alloc": round(1.0 / max(1, len(auto)), 4) if c in auto else 0.0}) for c in acc}
    ST.apply(store, "sleeves", new, actor="system")
    g = graph.rebuild(store)
    return {"configs": len(res["configs"]), "aceptadas": acc, "automatizadas": auto, "grafo": g}


def cmd_research(a) -> int:
    from .research import protocol, report, stops
    rc = protocol.main(["--families", a.families, "--workers", str(a.workers)])
    if rc == 0 and a.families == "A,B,C1,C2,D":
        report.main([])
        if stops.main() == 0:                               # anexo G sobre la manga aceptada, y se re-redacta con esa sección
            report.main(["--md"])
        print(json.dumps(load_research(Store()), ensure_ascii=False))
    return rc


def cmd_load(a) -> int:
    print(json.dumps(load_research(Store()), ensure_ascii=False))
    return 0


def cmd_replay(a) -> int:
    """Historia real por el mismo corredor que opera en vivo. Deja el panel con datos verdaderos."""
    from .brain import graph, mlwatch
    from .live import portfolio
    from .live.runner import replay
    from .research.steps import build_steps
    from .research.universe import liquidity, universe
    store = Store()
    s = ST.load(store)
    if store.q("SELECT 1 FROM equity LIMIT 1") and not a.reset:
        print("ya hay historia en el estado; usá --reset para reemplazarla (borra equity, órdenes y posiciones de papel)")
        return 1
    for t in TRADE_TABLES:
        store.x(f"DELETE FROM {t}")
    for k in TRADE_KEYS:
        store.x("DELETE FROM settings WHERE key=?", (k,))
    store.x("DELETE FROM events WHERE source IN ('runner','risk')")
    store.x("DELETE FROM decisions WHERE actor='risk'")
    sp = build_steps(24, int(s["rebalance_hour_utc"]), 0, end=a.end)
    med, rank = liquidity(sp)
    sleeves = portfolio.active_sleeves(s, portfolio.verdicts(store))
    if not sleeves:
        print("no hay mangas validadas y habilitadas: nada que reproducir")
        return 1
    W, per = portfolio.all_weights(sp, s, sleeves)
    r0, r1 = sp.index_of(a.start), sp.shape[0]
    t0 = time.time()
    run = replay(store, sp, W, rank, r0, r1, float(s["capital_base"]), per=per)
    store.set("paper_state", run.broker.dump())
    store.set("replay", {"from": a.start, "to": a.end, "sleeves": sleeves, "note": "historia reproducida con datos reales; no es operación en vivo"})
    store.set("market_context", portfolio.market_context(sp, universe(sp, int(s["universe_size"]), med=med)))
    mlwatch.update(store, sp, rank, universe(sp, 40, med=med), int(s["ml_retrain_days"]))
    g = graph.rebuild(store)
    eq = store.q("SELECT equity FROM equity ORDER BY ts DESC LIMIT 1")[0]["equity"]
    print(f"replay {a.start} -> {a.end}: {r1 - r0} días en {time.time() - t0:.0f}s, mangas {list(sleeves)}, "
          f"capital {s['capital_base']:.0f} -> {eq:.2f} USDT, grafo {g}")
    return 0


TRADE_TABLES = ("equity", "daily", "positions", "orders", "fills", "targets")
TRADE_KEYS = ("risk_state", "paper_state", "last_rebalance", "rebalance_attempt", "replay", "market_context", "ml_live", "stop_ref", "tracking")


def cmd_reset(a) -> int:
    """Borra la historia de operación (papel o replay) y deja investigación, ajustes, decisiones y grafo."""
    from .brain import graph
    if not a.yes:
        print("borra equity, diario, posiciones de papel, órdenes y fills del estado local. No toca la cuenta de Binance.\nrepetí con --yes para confirmar")
        return 1
    store = Store()
    for t in TRADE_TABLES:
        store.x(f"DELETE FROM {t}")
    for k in TRADE_KEYS:
        store.x("DELETE FROM settings WHERE key=?", (k,))
    store.event("warn", "cli", "reset", "historia de operación borrada desde la línea de comandos")
    print("estado limpio:", graph.rebuild(store))
    return 0


def cmd_rebase(a) -> int:
    """Después de depositar o retirar: el máximo y el inicio del día pasan a ser la equity actual."""
    store = Store()
    store.set("risk_rebase", True, by="human")
    store.decision("human", "rebase", {}, "depósito o retiro: se reinicia la referencia de drawdown", True)
    print("pedido registrado: el corredor reinicia la referencia de drawdown en la próxima valuación")
    return 0


def cmd_track(a) -> int:
    """Brecha de implementación: corredor vs. motor de investigación, mismos días y mismos ajustes."""
    from .live import portfolio, tracking
    from .research.steps import build_steps
    from .research.universe import liquidity
    store = Store()
    s = ST.load(store)
    sleeves = portfolio.active_sleeves(s, portfolio.verdicts(store))
    if not sleeves:
        print("no hay mangas validadas y habilitadas: nada que comparar")
        return 1
    sp = build_steps(24, int(s["rebalance_hour_utc"]), 0, end=a.end, cache=False)
    _, rank = liquidity(sp)
    W, _ = portfolio.all_weights(sp, s, sleeves)
    out = tracking.update(store, sp, W, rank, float(s["no_trade_band"]), int(s["rebalance_hour_utc"]))
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    t = out["seguimiento"]
    if not t.get("n"):
        print(t.get("nota", "sin datos"))
    else:
        print(f"{t['desde']} -> {t['hasta']}  ({t['n']} días)   veredicto: {t['veredicto']}")
        print(f"  real {t['real_total']:+.2%}   modelo {t['modelo_total']:+.2%}   correlación {t['correlacion'] if t['correlacion'] is None else round(t['correlacion'], 3)}")
        print(f"  brecha {t['brecha_bp_dia']:+.2f} ± {t['error_bp_dia']:.2f} pb/día  =  {t['brecha_anual']:+.1%} ± {t['brecha_anual_error']:.1%} por año   (t = {t['t']:+.1f})")
        print(f"  rotación diaria: real {t['rotacion_real_dia']:.2f}×  modelo {t['rotacion_modelo_dia']:.2f}×   intervenciones: {t['intervenciones'] or 'ninguna'}")
        for w in t["peores"][:3]:
            print(f"    {w['fecha']}  real {w['real']:+.2%}  modelo {w['modelo']:+.2%}")
        print("  " + t["nota"])
    for mode, e in out["ejecucion"]["por_modo"].items():
        print(f"ejecución [{mode}]: {e['ordenes']} órdenes, deslizamiento {e['deslizamiento_bp']:+.2f} pb (mediana {e['deslizamiento_bp_mediana']:+.2f}), comisión {e['comision_bp']:.2f} pb")
    m = out["ejecucion"]["modelo"]
    print(f"modelo: comisión {m['comision_bp']:.1f} pb, deslizamiento {m['deslizamiento_bp']} pb según liquidez.  {out['ejecucion']['nota']}")
    return 0


def cmd_run(a) -> int:
    from .live.runner import live_loop
    live_loop(Store(), poll_s=a.poll, once=a.once)
    return 0


def cmd_panel(a) -> int:
    from .panel.app import main as panel_main
    panel_main()
    return 0


def cmd_supervisor(a) -> int:
    from .brain import supervisor
    out = supervisor.run_once(Store(), backend=a.backend, dry=a.dry)
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    return 0 if "error" not in out else 1


def cmd_status(a) -> int:
    store = Store()
    s = ST.load(store)
    eq = store.q("SELECT ts, equity, gross, net FROM equity ORDER BY ts DESC LIMIT 1")
    print(f"modo {s['mode']}  pausado {s['paused']}  interruptor {s['kill']}  escala {s['risk_scale']} × {s['llm_risk_scale']} (supervisor)")
    if eq:
        age = (time.time() * 1000 - eq[0]["ts"]) / 60000
        print(f"equity {eq[0]['equity']:.2f} USDT  bruto {eq[0]['gross']:.2f}×  neto {eq[0]['net']:+.2f}×  (hace {age:.0f} min)")
    print("mangas:", {k: v for k, v in (s.get("sleeves") or {}).items()})
    for p in store.q("SELECT symbol, weight, upnl FROM positions ORDER BY ABS(weight) DESC LIMIT 12"):
        print(f"  {p['symbol']:14s} {p['weight']:+7.2%}  uPnL {p['upnl']:+9.2f}")
    for e in store.q("SELECT ts, level, source, message FROM events ORDER BY ts DESC LIMIT 8"):
        print(f"  {time.strftime('%m-%d %H:%M', time.gmtime(e['ts'] / 1000))} [{e['level']}] {e['source']}: {e['message'][:110]}")
    return 0


def cmd_set(a) -> int:
    store = Store()
    try:
        value = json.loads(a.value)
    except json.JSONDecodeError:
        value = a.value
    try:
        v = ST.apply(store, a.key, value, actor="human", allow_live=os.environ.get("HELIX_ALLOW_LIVE") == "1")
    except ST.SettingError as e:
        print(f"rechazado: {e}")
        return 1
    print(f"{a.key} = {v!r}")
    return 0


def main(argv=None) -> int:
    load_dotenv()
    ap = argparse.ArgumentParser(prog="helix", description="HELIX: sistema de trading sistemático para Binance USDⓈ-M")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("doctor"); p.add_argument("--mode", choices=["paper", "testnet", "live"]); p.set_defaults(fn=cmd_doctor)
    p = sub.add_parser("download"); p.add_argument("--workers", type=int, default=6)
    p.add_argument("--since", default="2019-09", help="primer mes a bajar, AAAA-MM")
    p.add_argument("--symbols", default="", help="lista separada por comas; vacío = todos los perpetuos USDT")
    p.add_argument("--refresh", action="store_true"); p.set_defaults(fn=cmd_download)
    p = sub.add_parser("research"); p.add_argument("--families", default="A,B,C1,C2,D"); p.add_argument("--workers", type=int, default=4)
    p.set_defaults(fn=cmd_research)
    p = sub.add_parser("load-research"); p.set_defaults(fn=cmd_load)
    p = sub.add_parser("replay"); p.add_argument("--start", default="2024-01-01"); p.add_argument("--end", default="2026-12-01")
    p.add_argument("--reset", action="store_true"); p.set_defaults(fn=cmd_replay)
    p = sub.add_parser("run"); p.add_argument("--poll", type=int, default=60); p.add_argument("--once", action="store_true"); p.set_defaults(fn=cmd_run)
    p = sub.add_parser("panel"); p.set_defaults(fn=cmd_panel)
    p = sub.add_parser("supervisor"); p.add_argument("--backend", choices=["claude_code", "api"]); p.add_argument("--dry", action="store_true")
    p.set_defaults(fn=cmd_supervisor)
    p = sub.add_parser("reset"); p.add_argument("--yes", action="store_true"); p.set_defaults(fn=cmd_reset)
    p = sub.add_parser("rebase"); p.set_defaults(fn=cmd_rebase)
    p = sub.add_parser("track"); p.add_argument("--end", default=None); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_track)
    p = sub.add_parser("status"); p.set_defaults(fn=cmd_status)
    p = sub.add_parser("set"); p.add_argument("key"); p.add_argument("value"); p.set_defaults(fn=cmd_set)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
