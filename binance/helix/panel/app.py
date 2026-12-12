"""Backend del panel de control: FastAPI sobre el Store de SQLite.

Arranque:   python -m helix.panel.app            (HELIX_PANEL_HOST / HELIX_PANEL_PORT, por defecto 127.0.0.1:8787)
Seguridad:  toda ruta /api/* exige el encabezado X-Helix-Token. El token sale de HELIX_PANEL_TOKEN; si no está
            definido se genera uno, se imprime una vez y queda en <carpeta del estado>/panel_token (chmod 600).
El panel solo lee y escribe el Store: no habla con el exchange ni conoce ninguna clave.
"""
from __future__ import annotations

import datetime as dt
import hmac
import json
import math
import os
import re
import secrets
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .. import settings as S
from ..store import Store, now_ms

STATIC = Path(__file__).resolve().parent / "static"
DAY_MS = 86_400_000
ANN = 365.0                       # cripto opera todos los días
MAX_POINTS = 1500
CONTROL = ("pause", "resume", "kill", "reset_kill", "supervisor_now", "rebase")
LEVELS = ("info", "warn", "error")
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; "
       "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


# ------------------------------------------------------------------ utilidades
def _clean(o: Any) -> Any:
    """JSON estricto: NaN e infinito pasan a null (las métricas de investigación pueden traerlos)."""
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    return o


def ok(data: Any, status: int = 200) -> JSONResponse:
    return JSONResponse(_clean(data), status_code=status)


def _j(s: Any, default: Any = None) -> Any:
    if s is None or s == "":
        return default
    if not isinstance(s, str):
        return s
    try:
        return json.loads(s)
    except ValueError:
        return default


def _f(v: Any) -> float | None:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _today() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%d")


def _day_end_ms(date: str) -> int:
    d = dt.datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=dt.UTC)
    return int(d.timestamp() * 1000) + DAY_MS - 1000


def _limit(v: int | None, default: int, top: int) -> int:
    return max(1, min(top, int(v if v is not None else default)))


def resolve_token(store: Store) -> tuple[str, str]:
    """(token, origen). Origen: env | archivo | generado."""
    env = os.environ.get("HELIX_PANEL_TOKEN", "").strip()
    if env:
        return env, "env"
    path = store.path.parent / "panel_token"
    if path.exists():
        tok = path.read_text(encoding="utf-8").strip()
        if len(tok) >= 16:
            print(f"[helix.panel] token de acceso: el guardado en {path}", flush=True)
            return tok, "archivo"
    tok = secrets.token_urlsafe(24)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(tok + "\n")
    os.chmod(path, 0o600)
    print(f"[helix.panel] token de acceso (se muestra una sola vez): {tok}\n"
          f"[helix.panel] quedó guardado en {path}", flush=True)
    return tok, "generado"


# ------------------------------------------------------------------ cálculos
def load_daily(store: Store) -> list[dict]:
    """Filas de `daily` (cierre a cierre, cada una en su fecha), tal como las escribe el corredor.

    Compatibilidad: las bases viejas guardaban pnl=ret=0 con una sola valuación por día. Si el capital se mueve
    entre filas pero el P&L guardado no, se recalcula de cierre a cierre; si no, se respeta lo guardado (un
    depósito o retiro declarado mueve el capital sin ser resultado).
    """
    rows = store.q("SELECT * FROM daily ORDER BY date")
    eqs = [_f(r.get("equity")) for r in rows]
    moved = sum(1 for a, b in zip(eqs, eqs[1:]) if a is not None and b is not None and abs(b - a) > 1e-9)
    stored = sum(1 for r in rows[1:] if abs(_f(r.get("pnl")) or 0.0) > 1e-12)
    if moved >= 3 and stored < 0.5 * moved:
        prev = None
        for r, e in zip(rows, eqs):
            if prev is not None and e is not None and prev > 0:
                r["pnl"], r["ret"] = e - prev, e / prev - 1.0
            if e is not None:
                prev = e
    return rows


def kpis(daily: list[dict]) -> dict:
    """Métricas sobre la tabla `daily`. Con menos de 2 días casi todo es null: no se inventa nada."""
    out: dict[str, Any] = {k: None for k in ("sharpe", "win_days", "profit_factor", "expectancy_day", "max_dd", "cagr",
                                             "vol", "best_day", "worst_day", "best_day_pnl", "worst_day_pnl")}
    rows = [r for r in daily if _f(r.get("ret")) is not None and _f(r.get("pnl")) is not None]
    n = len(rows)
    out["days"] = n
    if n == 0:
        return out
    rets = [float(r["ret"]) for r in rows]
    pnls = [float(r["pnl"]) for r in rows]
    out["win_days"] = sum(1 for x in rets if x > 0) / n
    out["expectancy_day"] = sum(pnls) / n
    gains, losses = sum(p for p in pnls if p > 0), -sum(p for p in pnls if p < 0)
    out["profit_factor"] = gains / losses if losses > 0 else None
    ib, iw = max(range(n), key=lambda i: rets[i]), min(range(n), key=lambda i: rets[i])
    out["best_day"], out["worst_day"] = rets[ib], rets[iw]
    out["best_day_pnl"], out["worst_day_pnl"] = pnls[ib], pnls[iw]
    # caída máxima sobre el capital compuesto por los retornos diarios (arranca en 1)
    eq, peak, mdd = 1.0, 1.0, 0.0
    for x in rets:
        eq *= 1.0 + x
        peak = max(peak, eq)
        mdd = min(mdd, eq / peak - 1.0)
    out["max_dd"] = mdd
    if n >= 2:
        mean = sum(rets) / n
        var = sum((x - mean) ** 2 for x in rets) / (n - 1)
        sd = math.sqrt(var)
        out["vol"] = sd * math.sqrt(ANN)
        out["sharpe"] = mean / sd * math.sqrt(ANN) if sd > 0 else None
    if n >= 30 and eq > 0:            # anualizar menos de un mes es ruido
        out["cagr"] = eq ** (ANN / n) - 1.0
    return out


def downsample(points: list[list], top: int = MAX_POINTS) -> list[list]:
    n = len(points)
    if n <= top:
        return points
    step = math.ceil(n / (top - 1))
    out = points[::step]
    if out[-1] is not points[-1]:
        out.append(points[-1])
    return out


def last_data_ms(store: Store) -> int | None:
    """Marca de tiempo del dato más nuevo (instantánea o cierre diario). Los rangos se cuentan desde acá, no desde el reloj."""
    e = store.q("SELECT MAX(ts) AS m FROM equity")[0]["m"]
    d = store.q("SELECT MAX(date) AS m FROM daily")[0]["m"]
    c = [x for x in (e, _day_end_ms(d) if d else None) if x]
    return max(c) if c else None


def build_state(store: Store) -> dict:
    s = S.load(store)
    now = now_ms()
    today = _today()
    last = store.q("SELECT ts, equity, gross, net, upnl, mode FROM equity ORDER BY ts DESC LIMIT 1")
    daily = load_daily(store)
    first_eq = store.q("SELECT equity FROM equity ORDER BY ts LIMIT 1")
    risk = store.get("risk_state") or {}
    if not isinstance(risk, dict):
        risk = {}
    cap = _f(s.get("capital_base")) or 0.0

    snap_eq = _f(last[0]["equity"]) if last else None
    snap_ts = last[0]["ts"] if last else None
    snap_day = dt.datetime.fromtimestamp(snap_ts / 1000, dt.UTC).strftime("%Y-%m-%d") if snap_ts else None
    d_last = daily[-1] if daily else None
    d_eq = _f(d_last["equity"]) if d_last else None
    # el dato más nuevo manda: una instantánea posterior al último cierre, o ese cierre si es más reciente
    # (una marca en el primer minuto del día siguiente es la del cierre, no un dato intradía)
    closed = bool(d_last and d_eq is not None
                  and (snap_ts is None or snap_eq is None or _day_end_ms(d_last["date"]) + 61_000 >= snap_ts))
    equity = d_eq if closed else snap_eq
    if equity is None and not daily:           # todavía sin marcas ni cierres: lo último que anotó el control de riesgo
        equity = _f(risk.get("last_equity"))
    data_ts = (_day_end_ms(d_last["date"]) if closed else snap_ts) if equity is not None else None
    data_day = (d_last["date"] if closed else snap_day) if equity is not None else None

    peaks = [_f(r["m"]) for r in store.q("SELECT MAX(equity) AS m FROM equity") + store.q("SELECT MAX(equity) AS m FROM daily")]
    peaks += [_f(risk.get("peak_equity")), equity]
    peaks = [p for p in peaks if p]
    peak = max(peaks) if peaks else None
    drawdown = (equity / peak - 1.0) if equity is not None and peak else 0.0

    # capital de arranque: lo que había antes del primer día registrado
    if daily and _f(daily[0]["equity"]) is not None and _f(daily[0]["pnl"]) is not None:
        start = float(daily[0]["equity"]) - float(daily[0]["pnl"])
    elif first_eq and _f(first_eq[0]["equity"]) is not None:
        start = float(first_eq[0]["equity"])
    else:
        start = cap
    pnl_total = (equity - start) if equity is not None else 0.0
    pnl_total_pct = pnl_total / start if start else 0.0

    # P&L del día de los datos (pnl_day_date): el cierre si ese día ya cerró; si no, contra el arranque del día
    pnl_day, day_base = 0.0, None
    if closed:
        pnl_day = _f(d_last["pnl"]) or 0.0
        day_base = d_eq - pnl_day
    elif equity is not None:
        if risk.get("day") == snap_day and _f(risk.get("day_start_equity")):
            day_base = float(risk["day_start_equity"])
        elif d_eq is not None:
            day_base = d_eq
        else:
            day_base = start
        pnl_day = equity - day_base if day_base else 0.0
    pnl_day_pct = pnl_day / day_base if day_base else 0.0

    beats = {}
    for r in store.q("SELECT component, ts, info FROM heartbeat"):
        beats[r["component"]] = {"ts": r["ts"], "age_s": max(0.0, (now - (r["ts"] or 0)) / 1000.0), "info": _j(r["info"])}
    res = store.q("SELECT SUM(CASE WHEN verdict='ACEPTADA' THEN 1 ELSE 0 END) AS a, COUNT(*) AS n FROM research")
    llm = store.q("SELECT ts, action, rationale FROM decisions WHERE actor IN ('llm','supervisor') "
                  "ORDER BY (action='review') DESC, ts DESC, id DESC LIMIT 1")
    rep = store.get("supervisor_report")
    rep = rep if isinstance(rep, dict) else {}
    rep_out = rep.get("out") if isinstance(rep.get("out"), dict) else {}
    rs, lrs = _f(s.get("risk_scale")), _f(s.get("llm_risk_scale", 1.0))
    rs, lrs = (1.0 if rs is None else rs), (1.0 if lrs is None else lrs)
    return {
        "mode": s["mode"], "paused": bool(s["paused"]), "kill": bool(s["kill"]), "risk_scale": rs,
        "capital_base": cap, "now": now,
        "equity": equity, "equity_peak": peak, "drawdown": drawdown,
        "pnl_day": pnl_day, "pnl_day_pct": pnl_day_pct, "pnl_total": pnl_total, "pnl_total_pct": pnl_total_pct,
        "gross": _f(last[0]["gross"]) if last else None, "net": _f(last[0]["net"]) if last else None,
        "upnl": _f(last[0]["upnl"]) if last else None,
        "kpis": kpis(daily),
        "heartbeat": beats,
        "validated": {"accepted": int(res[0]["a"] or 0), "total": int(res[0]["n"] or 0)},
        "llm": {"backend": s["llm_backend"],
                "last_ts": rep.get("ts") or (llm[0]["ts"] if llm else None),
                "last_assessment": rep_out.get("assessment") or (llm[0]["rationale"] if llm else None),
                "last_action": (rep_out.get("risk") or {}).get("action") if rep_out else (llm[0]["action"] if llm else None)},
        # ---- fuera del contrato mínimo (el panel los usa si están)
        "llm_risk_scale": lrs, "risk_effective": rs * lrs,
        "market_context": store.get("market_context"),
        "replay": store.get("replay"),
        "tracking": store.get("tracking"),
        "demo": bool(store.get("demo", False)),
        "auto_pause": bool(risk.get("paused_until_day") and risk.get("paused_until_day") == (data_day or today)),
        "last_rebalance": store.get("last_rebalance"),
        "supervisor_request": store.get("supervisor_request"),
        "rebase_pending": bool(store.get("risk_rebase", False)),
        "start_equity": start, "pnl_day_date": data_day or today, "data_ts": data_ts, "today": today,
    }


def _position(r: dict) -> dict:
    sl = r.get("sleeves")
    parsed = _j(sl, None) if isinstance(sl, str) and sl[:1] in "[{\"" else None
    if isinstance(parsed, dict):
        sleeves = [str(k) for k in parsed]
    elif isinstance(parsed, list):
        sleeves = [str(k) for k in parsed]
    elif isinstance(parsed, str):
        sleeves = [parsed]
    else:
        sleeves = [x.strip() for x in str(sl or "").split(",") if x.strip()]
    qty = _f(r.get("qty")) or 0.0
    return {**r, "sleeves": sleeves, "side": "long" if qty >= 0 else "short"}


def _importance(v: Any) -> list[dict]:
    """Acepta {feature: valor}, [[feature, valor]] o [{feature|name, importance|value}] y devuelve lista ordenada."""
    out: list[dict] = []
    if isinstance(v, dict):
        out = [{"feature": str(k), "value": _f(x)} for k, x in v.items()]
    elif isinstance(v, list):
        for it in v:
            if isinstance(it, dict):
                out.append({"feature": str(it.get("feature", it.get("name", "?"))), "value": _f(it.get("importance", it.get("value")))})
            elif isinstance(it, (list, tuple)) and len(it) >= 2:
                out.append({"feature": str(it[0]), "value": _f(it[1])})
    out = [o for o in out if o["value"] is not None]
    out.sort(key=lambda o: -o["value"])
    return out


def _model(r: dict) -> dict:
    return {**r, "metrics": _j(r.get("metrics"), {}) or {}, "importance": _importance(_j(r.get("importance")))}


def _decision(r: dict) -> dict:
    return {**r, "params": _j(r.get("params")), "usage": _j(r.get("usage")), "applied": bool(r.get("applied"))}


# ------------------------------------------------------------------ aplicación
def create_app(store: Store | None = None) -> FastAPI:
    store = store or Store()
    token, origin = resolve_token(store)
    app = FastAPI(title="HELIX", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store, app.state.token, app.state.token_origin = store, token, origin

    def auth(x_helix_token: str | None = Header(default=None)) -> None:
        got = (x_helix_token or "").encode("utf-8")
        if not got or not hmac.compare_digest(got, token.encode("utf-8")):
            raise HTTPException(status_code=401, detail="token inválido")

    @app.middleware("http")
    async def headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Content-Security-Policy"] = CSP
        resp.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/") else "no-cache"
        return resp

    api = APIRouter(prefix="/api", dependencies=[Depends(auth)])

    @api.get("/state")
    def state():
        return ok(build_state(store))

    @api.get("/equity")
    def equity(days: int | None = None):
        anchor = last_data_ms(store) or now_ms()
        cut_ms = anchor - int(days) * DAY_MS if days and days > 0 else 0
        cut_day = dt.datetime.fromtimestamp(cut_ms / 1000, dt.UTC).strftime("%Y-%m-%d") if cut_ms else "0000-00-00"
        daily = [r for r in load_daily(store) if r["date"] >= cut_day]
        span = store.q("SELECT COUNT(*) AS n, MIN(ts) AS a, MAX(ts) AS b FROM equity WHERE ts>=? AND equity IS NOT NULL", (cut_ms,))[0]
        if span["n"] > MAX_POINTS:     # el corredor marca cada minuto: se agrupa en SQL y queda el último punto de cada tramo
            bucket = max(1, math.ceil((span["b"] - span["a"] + 1) / (MAX_POINTS - 1)))
            rows = store.q("SELECT MAX(ts) AS ts, equity FROM equity WHERE ts>=? AND equity IS NOT NULL GROUP BY (ts-?)/? ORDER BY ts",
                           (cut_ms, span["a"], bucket))
        else:
            rows = store.q("SELECT ts, equity FROM equity WHERE ts>=? AND equity IS NOT NULL ORDER BY ts", (cut_ms,))
        pts = [[r["ts"], r["equity"]] for r in rows if _f(r["equity"]) is not None]
        source = "equity"
        peak_before = _f(store.q("SELECT MAX(equity) AS m FROM equity WHERE ts<?", (cut_ms,))[0]["m"]) if cut_ms else None
        if pts and daily and _f(daily[-1]["equity"]) is not None and _day_end_ms(daily[-1]["date"]) > pts[-1][0]:
            pts.append([_day_end_ms(daily[-1]["date"]), daily[-1]["equity"]])      # el último cierre es más nuevo que la última marca
        if not pts and daily:      # sin instantáneas todavía: la curva sale de los cierres diarios
            pts = [[_day_end_ms(r["date"]), r["equity"]] for r in daily if _f(r["equity"]) is not None]
            source = "daily"
            peak_before = _f(store.q("SELECT MAX(equity) AS m FROM daily WHERE date<?", (cut_day,))[0]["m"]) if cut_ms else None
        return ok({"points": downsample(pts), "daily": daily, "source": source, "days": days or 0, "peak_before": peak_before})

    @api.get("/calendar")
    def calendar(month: str | None = None):
        months = [r["m"] for r in store.q("SELECT DISTINCT substr(date,1,7) AS m FROM daily ORDER BY m")]
        if month is None:
            month = months[-1] if months else _today()[:7]
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
            raise HTTPException(status_code=400, detail="month debe ser YYYY-MM")
        days = [{k: r[k] for k in ("date", "pnl", "ret", "trades")} for r in load_daily(store) if r["date"][:7] == month]
        pnls = [_f(d["pnl"]) or 0.0 for d in days]
        comp = 1.0
        for d in days:
            comp *= 1.0 + (_f(d["ret"]) or 0.0)
        return ok({"month": month, "days": days, "total_pnl": sum(pnls), "total_ret": comp - 1.0,
                   "win_days": sum(1 for p in pnls if p > 0), "loss_days": sum(1 for p in pnls if p < 0), "months": months})

    @api.get("/positions")
    def positions():
        rows = [_position(r) for r in store.q("SELECT * FROM positions")]
        rows.sort(key=lambda r: -abs(_f(r.get("weight")) or 0.0))
        return ok({"positions": rows})

    @api.get("/fills")
    def fills(limit: int | None = None):
        return ok({"fills": store.q("SELECT * FROM fills ORDER BY ts DESC, id DESC LIMIT ?", (_limit(limit, 50, 1000),))})

    @api.get("/orders")
    def orders(limit: int | None = None):
        return ok({"orders": store.q("SELECT * FROM orders ORDER BY ts DESC, id DESC LIMIT ?", (_limit(limit, 50, 1000),))})

    @api.get("/targets")
    def targets():
        rows = store.q("SELECT t.ts, t.sleeve, t.symbol, t.weight FROM targets t "
                       "JOIN (SELECT sleeve, MAX(ts) AS mts FROM targets GROUP BY sleeve) m ON t.sleeve=m.sleeve AND t.ts=m.mts "
                       "ORDER BY t.sleeve, ABS(t.weight) DESC")
        return ok({"targets": rows})

    @api.get("/events")
    def events(limit: int | None = None, level: str | None = None):
        n = _limit(limit, 200, 1000)
        if level:
            if level not in LEVELS:
                raise HTTPException(status_code=400, detail=f"level debe ser uno de {LEVELS}")
            rows = store.q("SELECT * FROM events WHERE level=? ORDER BY ts DESC, id DESC LIMIT ?", (level, n))
        else:
            rows = store.q("SELECT * FROM events ORDER BY ts DESC, id DESC LIMIT ?", (n,))
        for r in rows:
            r["data"] = _j(r["data"])
        return ok({"events": rows})

    @api.get("/graph")
    def graph():
        return ok(store.graph())

    @api.get("/brain")
    def brain():
        dec = [_decision(r) for r in store.q("SELECT * FROM decisions ORDER BY ts DESC, id DESC LIMIT 100")]
        g = store.graph()["nodes"]
        by = lambda kind: sorted((n for n in g if n["kind"] == kind), key=lambda n: -(n["updated_at"] or 0))
        return ok({"decisions": dec, "lessons": by("lesson"), "experiments": by("experiment"),
                   "supervisor_report": store.get("supervisor_report")})

    @api.get("/ml")
    def ml():
        models = [_model(r) for r in store.q("SELECT * FROM models ORDER BY trained_at DESC, id DESC")]
        pick = lambda st: next((m for m in models if str(m.get("status") or "").lower() == st), None)
        # champion = pasó el protocolo y opera; sombra = el mejor de su familia, medido pero sin mover dinero
        return ok({"models": models, "champion": pick("champion"), "shadow": pick("sombra"), "ml_live": store.get("ml_live")})

    @api.get("/research")
    def research():
        rows = store.q("SELECT * FROM research ORDER BY family, id")
        for r in rows:
            for k in ("params", "is_m", "oos_m", "stress_m"):
                r[k] = _j(r[k], {}) or {}
        return ok({"rows": rows, "summary": store.get("research_summary"), "nq_on_qqq": store.get("nq_on_qqq")})

    @api.get("/settings")
    def get_settings():
        return ok({"values": S.load(store), "defaults": S.DEFAULTS, "limits": {k: list(v) for k, v in S.LIMITS.items()},
                   "enums": {k: list(v) for k, v in S.ENUMS.items()}, "bools": list(S.BOOLS), "hard": S.HARD,
                   "allow_live": os.environ.get("HELIX_ALLOW_LIVE") == "1"})

    @api.put("/settings")
    async def put_settings(request: Request):
        try:
            body = await request.json()
        except ValueError:
            body = None
        if not isinstance(body, dict) or not body:
            return ok({"errors": {"_": "se esperaba un objeto {ajuste: valor}"}}, 400)
        allow_live = os.environ.get("HELIX_ALLOW_LIVE") == "1"
        current = S.load(store)
        errors: dict[str, str] = {}
        normal: dict[str, Any] = {}
        for k, v in body.items():
            try:
                normal[k] = S.validate(k, v, current, actor="human", allow_live=allow_live)
            except S.SettingError as e:
                errors[str(k)] = str(e)
            except (TypeError, ValueError, AttributeError) as e:      # forma inesperada del valor
                errors[str(k)] = f"valor inválido: {e}"
        if errors:
            return ok({"errors": errors}, 400)     # todo o nada: no se aplicó ningún ajuste
        changed = [k for k, v in normal.items() if current.get(k) != v]
        for k in changed:
            S.apply(store, k, body[k], actor="human", allow_live=allow_live)
        return ok({"ok": True, "changed": changed, "values": S.load(store)})

    @api.post("/control")
    async def control(request: Request):
        try:
            body = await request.json()
        except ValueError:
            body = None
        action = body.get("action") if isinstance(body, dict) else None
        if action not in CONTROL:
            return ok({"error": f"action debe ser una de {list(CONTROL)}"}, 400)
        ts = now_ms()
        level, msg = "info", ""
        if action == "pause":
            store.set("paused", True, by="human")
            msg = "pausa manual: no se abren órdenes nuevas (las posiciones quedan)"
        elif action == "resume":
            store.set("paused", False, by="human")
            msg = "reanudado desde el panel"
        elif action == "kill":
            store.set("kill", True, by="human")
            level, msg = "warn", "interruptor de emergencia activado desde el panel: el corredor cierra todo y no opera"
        elif action == "reset_kill":
            store.set("kill", False, by="human")
            level, msg = "warn", "interruptor levantado desde el panel"
        elif action == "rebase":
            store.set("risk_rebase", True, by="human")
            msg = "depósito o retiro declarado: el corredor reinicia la referencia de caída con el capital actual"
        else:
            store.set("supervisor_request", ts, by="human")
            msg = "revisión del supervisor pedida desde el panel"
        store.event(level, "panel", "control", msg, {"action": action}, ts=ts)
        store.decision("human", action, {}, msg, True, ts=ts)
        return ok({"ok": True, "action": action, "state": build_state(store)})

    app.include_router(api)

    @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"], include_in_schema=False)
    def api_404(rest: str, _: None = Depends(auth)):
        return ok({"error": f"no existe /api/{rest}"}, 404)

    app.mount("/", StaticFiles(directory=str(STATIC), html=True), name="static")
    return app


def main() -> None:
    import uvicorn

    from ..config import load_dotenv
    load_dotenv()
    host = os.environ.get("HELIX_PANEL_HOST", "127.0.0.1")
    port = int(os.environ.get("HELIX_PANEL_PORT", "8787"))
    app = create_app()
    print(f"[helix.panel] panel en http://{host}:{port}", flush=True)
    uvicorn.run(app, host=host, port=port, log_level="warning", access_log=False)


if __name__ == "__main__":
    main()
