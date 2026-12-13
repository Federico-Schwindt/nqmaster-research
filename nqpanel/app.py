"""Servidor del panel local de NQMaster: FastAPI sobre SQLite, en esta misma PC.

Arranque:   python -m nqpanel                 (NQPANEL_HOST / NQPANEL_PORT; por defecto 127.0.0.1:8765)
Seguridad:  toda ruta /api/* exige el encabezado X-NQPanel-Token. El token sale de NQPANEL_TOKEN o del archivo
            <estado>/panel_token, que se genera solo la primera vez. Se rechazan los pedidos cuyo Host no sea esta
            máquina, así una página web cualquiera no puede hablarle al panel.
Alcance:    lee la carpeta de datos de NinjaTrader. Lo único que escribe ahí es el archivo de pausa de NQMaster.
            No envía órdenes ni cambia parámetros de la estrategia.
"""
from __future__ import annotations

import datetime as dt
import hmac
import importlib.util
import json
import math
import os
import secrets
import shutil
import sqlite3
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, dayplan as DP, guard as G, ingest as I, metrics as M, settings as ST, supervisor as SUP
from .config import LOCAL_HOSTS, STATIC, host as cfg_host, nt_dir, port as cfg_port, state_dir
from .overview import CAMPAIGN, REF, build_overview, seat_of
from .store import Store, now_ms

DAY_MS = 86_400_000
MAX_POINTS = 1500
MAX_CSV = 20 * 1024 * 1024
LEDGER_KINDS = {"eval": -1, "activacion": -1, "reset": -1, "cobro": 1, "otro": 0}     # signo obligado del importe (0 = libre)
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; "
       "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


# ---------------------------------------------------------------------------- utilidades
def _clean(o: Any) -> Any:
    """JSON estricto: NaN e infinito pasan a null."""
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
    try:
        return json.loads(s)
    except (TypeError, ValueError):
        return default


async def body_of(request: Request, required: bool = True) -> dict:
    """El cuerpo JSON de un pedido como diccionario. Un cuerpo ilegible o que no es un objeto es un error del pedido (400), no del servidor."""
    if not required and request.headers.get("content-length") in (None, "0"):
        return {}
    try:
        b = await request.json()
    except Exception:
        raise HTTPException(400, "el cuerpo del pedido no es JSON válido") from None
    if not isinstance(b, dict):
        raise HTTPException(400, "el cuerpo del pedido tiene que ser un objeto JSON")
    return b


def resolve_token(store: Store) -> tuple[str, str]:
    """(token, origen). Origen: env | archivo | generado."""
    env = os.environ.get("NQPANEL_TOKEN", "").strip()
    if env:
        return env, "env"
    path = store.path.parent / "panel_token"
    if path.exists():
        tok = path.read_text(encoding="utf-8").strip()
        if len(tok) >= 16:
            return tok, "archivo"
    tok = secrets.token_urlsafe(24)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(tok + "\n")
    return tok, "generado"


# ---------------------------------------------------------------------------- vistas calculadas
def _downsample(pts: list[list], n: int = MAX_POINTS) -> list[list]:
    if len(pts) <= n:
        return pts
    step = len(pts) / n
    out = [pts[int(i * step)] for i in range(n)]
    out[-1] = pts[-1]
    return out


def equity_series(store: Store, account: str, days: int, now: int) -> dict:
    """Saldo de la cuenta según la telemetría (con el límite de pérdida); si no hay, el P&L cerrado acumulado."""
    cut = now - days * DAY_MS if days > 0 else 0
    if account:
        # saldo con lo abierto: es lo que se compara contra el límite de pérdida
        rows = store.q("SELECT ts, eq + COALESCE(un, 0) AS eq, thr FROM state WHERE account=? AND eq IS NOT NULL ORDER BY ts", (account,))
        if len(rows) >= 2:
            before = [r["eq"] for r in rows if r["ts"] < cut]
            win = [r for r in rows if r["ts"] >= cut]
            if len(win) < 2:
                win = rows[-2:]
            return {"kind": "saldo", "account": account, "points": _downsample([[r["ts"], r["eq"]] for r in win]),
                    "floor": _downsample([[r["ts"], r["thr"]] for r in win if r["thr"] is not None]),
                    "peak_before": max(before) if before else None}
    trades = M.trades_of(store, account or None)
    pts, cum, peak_before = [], 0.0, None
    for t in trades:
        try:
            ts = G.utc_ms_from_et(t["out_et"])
        except ValueError:
            continue
        cum += t["pnl"]
        if ts < cut:
            peak_before = max(peak_before or 0.0, cum)
            continue
        if not pts:
            pts.append([min(ts - 60_000, G.utc_ms_from_et(t["in_et"])) if cut == 0 else ts - 60_000, round(cum - t["pnl"], 2)])
        pts.append([ts, round(cum, 2)])
    return {"kind": "cerrado", "account": account, "points": _downsample(pts), "floor": [], "peak_before": peak_before}


def calendar(store: Store, account: str, month: str | None) -> dict:
    days = M.daily(M.trades_of(store, account or None))
    months = sorted({d["date"][:7] for d in days})
    if not month or len(month) != 7:
        month = months[-1] if months else dt.datetime.now().strftime("%Y-%m")
    sel = [d for d in days if d["date"].startswith(month)]
    return {"month": month, "months": months, "days": sel, "total_pnl": round(sum(d["pnl"] for d in sel), 2),
            "trades": sum(d["trades"] for d in sel), "wins": sum(d["wins"] for d in sel),
            "win_days": sum(1 for d in sel if d["pnl"] > 0), "loss_days": sum(1 for d in sel if d["pnl"] < 0)}


def modules_view(store: Store, account: str) -> dict:
    accts = store.q("SELECT account, instrument FROM accounts")
    scales = {a["account"]: M.scale_of(a["instrument"]) for a in accts}
    mods = M.modules(M.trades_of(store, account or None), REF, scales)
    live = {r["sig"]: r for r in mods["rows"]}
    ref_rows = []
    for sig, m in sorted((REF.get("modules") or {}).items()):
        ref_rows.append({"sig": sig, "sets": {k: m.get(k) for k in M.REF_ORDER}, "live": live.get(sig)})
    return {"live": mods, "reference": ref_rows, "sets": REF.get("sets"), "total": REF.get("total"), "profiles": REF.get("profiles"),
            "unit": REF.get("unit"), "source": REF.get("source"), "generated": REF.get("generated")}


def _bdays(a: str, b: str) -> int:
    """Días hábiles (lunes a viernes) transcurridos entre dos fechas ISO, sin contar feriados."""
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    n = 0
    while d0 < d1:
        d0 += dt.timedelta(days=1)
        n += 1 if d0.weekday() < 5 else 0
    return n


def campaign_view(store: Store) -> dict:
    led = M.ledger_view(store)
    seat = seat_of(store)
    cands = CAMPAIGN.get("candidates") or {}
    progress = None
    if led.get("first_fee"):
        end = led.get("first_payout") or dt.date.today().isoformat()
        try:
            progress = {"since": led["first_fee"], "bdays": _bdays(led["first_fee"], end), "paid": bool(led.get("first_payout")), "first_payout": led.get("first_payout")}
        except ValueError:
            progress = None
    rows = [{"id": k, "plaza": v.get("plaza"), "preset": v.get("preset"), "fee": v.get("fee"), "tag": v.get("tag"), "r": v.get("r")} for k, v in cands.items()]
    return {"seat": seat, "chosen": CAMPAIGN.get("chosen"), "base": CAMPAIGN.get("base"), "confirmed": CAMPAIGN.get("confirmed"), "candidates": rows,
            "experiment": CAMPAIGN.get("experiment"), "verdict": CAMPAIGN.get("verdict"), "notes": CAMPAIGN.get("notes") or [],
            "periods": CAMPAIGN.get("periods"), "edges": CAMPAIGN.get("edges"), "limits": CAMPAIGN.get("limits"), "source": CAMPAIGN.get("source"),
            "bankroll": CAMPAIGN.get("bankroll"), "paths": CAMPAIGN.get("paths"), "horizon_days": CAMPAIGN.get("horizon_days"),
            "generated": CAMPAIGN.get("generated"), "ledger": led, "progress": progress}


def supervisor_view(store: Store, now: int) -> dict:
    s = ST.load(store)
    decs = store.q("SELECT * FROM decisions ORDER BY id DESC LIMIT 40")
    for d in decs:
        d["params"], d["usage"], d["applied"] = _j(d["params"], {}), _j(d["usage"]), bool(d["applied"])
    has_sdk = importlib.util.find_spec("anthropic") is not None      # sin importarlo: el import tarda y esta vista se pide seguido
    last = store.get("supervisor_last")
    every = int(s.get("llm_every_hours") or 0)
    return {"report": store.get("supervisor_report"), "decisions": decs,
            "settings": {k: s[k] for k in ("llm_backend", "llm_model", "llm_daily_budget_usd", "llm_every_hours", "llm_can_pause")},
            "engines": {"claude_code": bool(shutil.which("claude")), "api_sdk": has_sdk, "api_key": bool(os.environ.get("ANTHROPIC_API_KEY"))},
            "spent_today": round(SUP._spent_today(store, now), 4), "last_ts": last,
            "next_due": (last or now) + every * 3_600_000 if every and s["llm_backend"] != "off" else None,
            "default_api_model": SUP.API_DEFAULT_MODEL}


# ---------------------------------------------------------------------------- tarea de fondo
class Worker:
    """Hilo que lee la carpeta de NinjaTrader cada pocos segundos y corre el supervisor cuando toca."""

    def __init__(self, store: Store, every_s: float = 3.0):
        self.store, self.every_s = store, every_s
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._sup_thread: threading.Thread | None = None
        self.sup_lock = threading.Lock()
        # salud de la lectura. Vive en memoria y no en la base: el caso que tiene que avisar es justo el de una base que no deja escribir
        self.health = {"on": False, "every_s": every_s, "started": now_ms(), "last_try": 0, "last_ok": 0, "streak": 0, "error": ""}
        store.ingest_health = self.health

    def _beat(self, component: str, info: dict) -> None:
        """Anota un latido sin que una base ocupada tumbe a quien lo anota (lo que importa queda en `health`)."""
        try:
            self.store.beat(component, info)
        except Exception:
            pass

    def _supervise(self) -> None:
        """Una revisión programada, en su propio hilo: puede tardar minutos y la lectura de NinjaTrader no espera por ella."""
        try:
            SUP.run_once(self.store)
        except Exception as e:
            self._beat("supervisor", {"ok": False, "error": str(e)[:200]})
        finally:
            self.sup_lock.release()

    def wait_supervisor(self, timeout: float | None = None) -> None:
        """Espera a que termine la revisión programada en curso, si hay una (lo usan los tests y el cierre)."""
        t = self._sup_thread
        if t is not None:
            t.join(timeout)

    def tick(self) -> None:
        h = self.health
        h["last_try"] = now_ms()
        try:
            st = I.scan(self.store, nt_dir())
            # la pasada falla si la base estaba tomada o dio cualquier error de SQLite (llena, de solo lectura, dañada: r5), o si no pudo leer
            # ningún archivo. Un solo archivo ilegible (error del disco o del lector) con el resto al día no es una lectura parada (r4: daba el
            # error «ninguna lectura termina bien» para siempre); queda el aviso de la telemetría sin guardar
            whole = st.get("busy") or st.get("db_error") or not st.get("read_ok") or "locked" in str(st.get("last_error") or "").lower()
            err = str(st.get("last_error") or "no pude guardar parte de la telemetría") if st.get("errors") and whole else ""
        except Exception as e:                # una pasada que falla no tumba el panel: queda anotada y se reintenta
            err = f"{type(e).__name__}: {e}"[:200]
            self._beat("ingest", {"ok": False, "error": err})
        if err:
            h["streak"] += 1
            h["error"] = err
        else:
            h["streak"], h["error"], h["last_ok"] = 0, "", now_ms()
        try:
            s = ST.load(self.store)
            every = int(s.get("llm_every_hours") or 0)
            if every and s["llm_backend"] != "off":
                last = self.store.get("supervisor_last") or 0
                if now_ms() - last >= every * 3_600_000 and self.sup_lock.acquire(blocking=False):
                    try:
                        self._sup_thread = threading.Thread(target=self._supervise, name="nqpanel-supervisor", daemon=True)
                        self._sup_thread.start()
                    except Exception:
                        self.sup_lock.release()
                        raise
        except Exception as e:
            self._beat("supervisor", {"ok": False, "error": str(e)[:200]})

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception as e:            # nada de lo que pase en una pasada termina el hilo: sin él el panel queda congelado sin avisar
                self.health["streak"] += 1
                self.health["error"] = f"{type(e).__name__}: {e}"[:200]
            self._stop.wait(self.every_s)

    def start(self) -> None:
        if self._thread is None:
            self.health["on"], self.health["started"] = True, now_ms()
            self._thread = threading.Thread(target=self._run, name="nqpanel-worker", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self.health["on"] = False
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None


# ---------------------------------------------------------------------------- aplicación
def create_app(store: Store | None = None, token: str | None = None, background: bool = True, allowed_hosts: tuple[str, ...] | None = None) -> FastAPI:
    store = store or Store()
    tok = token or resolve_token(store)[0]
    port = cfg_port()
    hosts = set(allowed_hosts or ())
    for hname in (*LOCAL_HOSTS, cfg_host(), *filter(None, os.environ.get("NQPANEL_ALLOWED_HOSTS", "").split(","))):
        hname = hname.strip()
        if hname and hname != "0.0.0.0":
            bare = f"[{hname}]" if ":" in hname and not hname.startswith("[") else hname
            hosts.update({bare, f"{bare}:{port}"})
    worker = Worker(store)
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if background:
            worker.start()
        try:
            yield
        finally:
            if background:
                worker.stop()

    app = FastAPI(title="NQMaster · panel local", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.store, app.state.worker, app.state.token = store, worker, tok
    if (REF.get("modules") is None) or not CAMPAIGN:
        store.event("warn", "panel", "faltan nqpanel/data/reference.json o campaign.json: corré `python -m nqpanel.build_data` en el repo")
    graph = M.load_json("graph.json")
    if graph.get("nodes"):
        store.set_graph(graph["nodes"], graph.get("edges") or [])

    def auth(x_nqpanel_token: str | None = Header(default=None)) -> None:
        if not x_nqpanel_token or not hmac.compare_digest(x_nqpanel_token.encode(), tok.encode()):
            raise HTTPException(status_code=401, detail="token inválido")

    @app.middleware("http")
    async def guard_host(request: Request, call_next):
        if request.headers.get("host", "").lower() not in hosts:
            return JSONResponse({"detail": "host no permitido"}, status_code=403)
        resp = await call_next(request)
        resp.headers["Content-Security-Policy"] = CSP
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/") else "no-cache"
        return resp

    api = APIRouter(prefix="/api", dependencies=[Depends(auth)])

    def known_account(account: str) -> str:
        if account and not store.q("SELECT 1 FROM accounts WHERE account=?", (account,)):
            raise HTTPException(404, "cuenta desconocida")
        return account

    # ---- estado general
    @api.get("/state")
    def state():
        now = now_ms()
        ov = build_overview(store, now)
        hb = {r["component"]: {"age_s": (now - r["ts"]) / 1000, "info": _j(r["info"])} for r in store.q("SELECT * FROM heartbeat")}
        s = ov["settings"]
        rep = store.get("supervisor_report") or {}
        led = {k: v for k, v in ov["ledger"].items() if k != "rows"}
        live = {k: ov["live"].get(k) for k in ("nt_dir", "nt_ok", "paused", "pause_note", "pause_since", "pause_file", "pause_ack", "positions")}
        return ok({"now": now, "version": __version__, "demo": bool(store.get("demo", False)), "market_open": ov["market_open"], "live": live,
                   "accounts": ov["accounts"], "alerts": ov["alerts"], "totals": ov["totals"], "tracking": ov["modules"].get("total"),
                   "ledger": led, "seat": ov["seat"], "heartbeat": hb, "worker": background,
                   "llm": {"backend": s["llm_backend"], "last_ts": store.get("supervisor_last"), "status": (rep.get("out") or {}).get("status"),
                           "can_pause": s["llm_can_pause"]}})

    @api.get("/equity")
    def equity(account: str = "", days: int = 0):
        return ok(equity_series(store, known_account(account), max(0, min(days, 3650)), now_ms()))

    @api.get("/calendar")
    def cal(account: str = "", month: str = ""):
        return ok(calendar(store, known_account(account), month))

    @api.get("/trades")
    def trades(account: str = "", sig: str = "", limit: int = 100, offset: int = 0):
        where, args = [], []
        if account:
            where.append("account=?"); args.append(account)
        if sig:
            where.append("sig=?"); args.append(sig)
        w = (" WHERE " + " AND ".join(where)) if where else ""
        limit, offset = max(1, min(limit, 1000)), max(0, offset)
        rows = store.q(f"SELECT * FROM trades{w} ORDER BY out_et DESC, id DESC LIMIT ? OFFSET ?", (*args, limit, offset))
        return ok({"rows": rows, "total": store.q(f"SELECT COUNT(*) AS n FROM trades{w}", args)[0]["n"]})

    @api.get("/modules")
    def modules(account: str = ""):
        return ok(modules_view(store, known_account(account)))

    @api.get("/dayplan")
    def dayplan(account: str = ""):
        return ok(DP.build(store, known_account(account)))

    @api.get("/campaign")
    def campaign():
        return ok(campaign_view(store))

    # ---- caja
    @api.post("/ledger")
    async def ledger_add(request: Request):
        b = await body_of(request)
        kind = str(b.get("kind") or "")
        if kind not in LEDGER_KINDS:
            raise HTTPException(422, "tipo desconocido: usá eval, activacion, reset, cobro u otro")
        try:
            date = dt.date.fromisoformat(str(b.get("date") or "")).isoformat()
            amount = float(b.get("amount"))
        except (TypeError, ValueError):
            raise HTTPException(422, "fecha (AAAA-MM-DD) o importe inválidos") from None
        if not math.isfinite(amount) or amount == 0 or abs(amount) > 1_000_000:
            raise HTTPException(422, "el importe tiene que ser un número distinto de cero")
        sign = LEDGER_KINDS[kind]
        amount = abs(amount) * sign if sign else amount
        rid = store.x("INSERT INTO ledger (date, kind, amount, account, note, created_at) VALUES (?,?,?,?,?,?)",
                      (date, kind, round(amount, 2), str(b.get("account") or "")[:80], str(b.get("note") or "")[:300], now_ms()))
        store.decision("human", "caja", {"id": rid, "date": date, "kind": kind, "amount": round(amount, 2)}, "", True)
        return ok({"id": rid})

    @api.delete("/ledger/{rid}")
    def ledger_del(rid: int):
        row = store.q("SELECT * FROM ledger WHERE id=?", (rid,))
        if not row:
            raise HTTPException(404, "movimiento inexistente")
        store.x("DELETE FROM ledger WHERE id=?", (rid,))
        store.decision("human", "caja_borrar", {k: row[0][k] for k in ("id", "date", "kind", "amount")}, "", True)
        return ok({"deleted": rid})

    # ---- bitácora
    @api.get("/events")
    def events(level: str = "", account: str = "", ev: str = "", limit: int = 200, before: int = 0):
        where, args = [], []
        if level == "avisos":
            where.append("level IN ('warn','error')")
        elif level in ("info", "warn", "error"):
            where.append("level=?"); args.append(level)
        if account:
            where.append("account=?"); args.append(account)
        if ev:
            where.append("ev=?"); args.append(ev)
        if before:
            where.append("id<?"); args.append(before)
        w = (" WHERE " + " AND ".join(where)) if where else ""
        rows = store.q(f"SELECT id, ts, account, ev, level, message FROM events{w} ORDER BY ts DESC, id DESC LIMIT ?", (*args, max(1, min(limit, 1000))))
        return ok({"rows": rows})

    @api.post("/import")
    async def import_csv(request: Request):
        b = await body_of(request)
        text = b.get("csv")
        if not isinstance(text, str) or not text.strip():
            raise HTTPException(422, "falta el contenido del CSV")
        if len(text) > MAX_CSV:
            raise HTTPException(413, "el CSV es demasiado grande (máximo 20 MB)")
        try:
            return ok(I.import_csv(store, text, str(b.get("account") or "").strip()[:80], str(b.get("tz") or "local").strip()))
        except ValueError as e:
            raise HTTPException(422, str(e)) from None

    # ---- mapa
    @api.get("/graph")
    def graph_():
        return ok(store.graph())

    # ---- supervisor
    @api.get("/supervisor")
    def sup():
        return ok(supervisor_view(store, now_ms()))

    @api.post("/supervisor/run")
    async def sup_run(request: Request):
        b = await body_of(request, required=False)
        if b.get("dry"):
            return ok(SUP.run_once(store, dry=True))
        if ST.load(store)["llm_backend"] == "off":
            raise HTTPException(409, "el supervisor está apagado: elegí un motor en la pantalla Supervisor")
        if not worker.sup_lock.acquire(blocking=False):
            raise HTTPException(409, "ya hay una revisión en curso")
        try:
            from starlette.concurrency import run_in_threadpool
            res = await run_in_threadpool(SUP.run_once, store)
        finally:
            worker.sup_lock.release()
        return ok(res)

    # ---- ajustes y control
    @api.get("/settings")
    def settings_get():
        s = ST.load(store)
        nt = nt_dir()
        return ok({"values": s, "defaults": ST.DEFAULTS, "limits": ST.LIMITS, "enums": ST.ENUMS, "nt_dir": str(nt), "nt_ok": nt.is_dir(),
                   "state_dir": str(state_dir()), "host": cfg_host(), "port": port, "seats": sorted((CAMPAIGN.get("candidates") or {}).keys()),
                   "seat_default": CAMPAIGN.get("chosen")})

    @api.post("/settings")
    async def settings_set(request: Request):
        b = await body_of(request)
        key, value = b.get("key"), b.get("value")
        if key == "seat" and value and value not in (CAMPAIGN.get("candidates") or {}):
            raise HTTPException(422, "configuración de campaña desconocida")
        try:
            v = ST.apply(store, str(key), value, actor="human")
        except ST.SettingError as e:
            raise HTTPException(422, str(e)) from None
        return ok({"key": key, "value": v})

    @api.post("/nt_dir")
    async def nt_dir_set(request: Request):
        b = await body_of(request)
        p = Path(str(b.get("path") or "").strip().strip('"'))
        if not p.is_absolute() or not p.is_dir():
            raise HTTPException(422, "esa carpeta no existe: pegá la ruta completa de Documentos\\NinjaTrader 8")
        if os.environ.get("NQPANEL_NT_DIR"):
            raise HTTPException(409, "la carpeta está fijada con la variable NQPANEL_NT_DIR: cambiala ahí")
        cfg_path = state_dir() / "config.json"
        cfg = _j(cfg_path.read_text(encoding="utf-8-sig"), {}) if cfg_path.exists() else {}
        cfg["nt_dir"] = str(p)
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        store.decision("human", "carpeta", {"nt_dir": str(p)}, "", True)
        return ok({"nt_dir": str(p)})

    @api.post("/pause")
    async def pause(request: Request):
        b = await body_of(request, required=False)
        reason = str(b.get("reason") or "")[:300]
        s = ST.load(store)
        try:
            I.set_pause(nt_dir(), True, "el panel (humano)", reason, s["pause_file"])
        except OSError as e:
            raise HTTPException(409, f"no pude crear el archivo de pausa: {e}") from None
        out = {"paused": True}
        # La pausa ya está puesta: el archivo existe y NQMaster lo lee en la barra siguiente. Si la base está tomada por otro programa, anotarla
        # falla, pero eso no puede volver como un error (r4: devolvía 500 tras 87 s y la persona creía que no había pausado).
        try:
            store.decision("human", "pausar", {"reason": reason}, reason, True)
            store.event("warn", "panel", "Pausa pedida desde el panel" + (f": {reason}" if reason else ""))
            saved = store.get("pause_file")
        except sqlite3.Error as e:
            saved = None
            out["warning"] = (f"La pausa quedó puesta (el archivo {s['pause_file']} existe), pero no pude anotarla en el historial del panel porque "
                              f"la base está ocupada por otro programa ({e}). No hace falta volver a pausar.")
        if saved is not None and ST.pause_name_error(saved):      # el nombre guardado no sirve: la pausa se creó con el nombre por defecto
            out["warning"] = (f"El nombre guardado del archivo de pausa no es válido; la pausa se creó como {s['pause_file']}. Si en NQMaster cambiaste el "
                              "parámetro PauseFile, la estrategia no la va a ver: corregí el nombre en Ajustes y volvé a pausar.")
        return ok(out)

    @api.post("/resume")
    def resume():
        s = ST.load(store)
        try:
            I.set_pause(nt_dir(), False, "el panel (humano)", "", s["pause_file"])
        except OSError as e:
            raise HTTPException(409, f"no pude borrar el archivo de pausa: {e}") from None
        out = {"paused": False}
        try:                                                       # igual que al pausar: el archivo ya no está, eso es lo que cuenta
            store.decision("human", "reanudar", {}, "", True)
            store.event("info", "panel", "Pausa quitada desde el panel")
        except sqlite3.Error as e:
            out["warning"] = (f"La pausa quedó quitada (el archivo {s['pause_file']} ya no está), pero no pude anotarlo en el historial del panel "
                              f"porque la base está ocupada por otro programa ({e}).")
        return ok(out)

    app.include_router(api)

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)

    @app.exception_handler(sqlite3.OperationalError)
    async def db_error(_: Request, exc: sqlite3.OperationalError):
        msg = str(exc)
        if "locked" in msg.lower() or "busy" in msg.lower():      # otra copia del panel, `nqpanel ingest`, un visor de SQLite o una copia de seguridad
            return JSONResponse({"detail": "La base del panel está ocupada por otro programa (otra ventana del panel, una copia de seguridad o un "
                                           "visor de SQLite). No se guardó nada: probá de nuevo en unos segundos."}, status_code=503)
        return JSONResponse({"detail": f"falla de la base del panel: {msg}"}, status_code=500)

    app.mount("/", StaticFiles(directory=str(STATIC), html=True), name="static")
    return app


def _running_panel(host: str, port: int, tok: str) -> str:
    """Qué hay en ese puerto: 'libre', 'panel' (este panel, con este token), 'otro_panel' (un panel con otro token) u 'otro'."""
    import socket
    import urllib.error
    import urllib.request
    target = "127.0.0.1" if host in ("0.0.0.0", "", "localhost") else host
    with socket.socket(socket.AF_INET6 if ":" in target else socket.AF_INET) as sk:
        sk.settimeout(0.6)
        if sk.connect_ex((target, port)) != 0:
            return "libre"
    name = f"[{target}]" if ":" in target else target
    try:
        req = urllib.request.Request(f"http://{name}:{port}/api/settings", headers={"X-NQPanel-Token": tok})
        with urllib.request.urlopen(req, timeout=3) as r:
            return "panel" if r.status == 200 and "state_dir" in json.loads(r.read().decode("utf-8")) else "otro"
    except urllib.error.HTTPError as e:
        try:
            return "otro_panel" if e.code == 401 and json.loads(e.read().decode("utf-8")).get("detail") == "token inválido" else "otro"
        except (OSError, ValueError, AttributeError):
            return "otro"
    except (OSError, ValueError):
        return "otro"


def main(store: Store | None = None, open_browser: bool = False) -> int:
    import uvicorn

    store = store or Store()
    tok, origin = resolve_token(store)
    hst, prt = cfg_host(), cfg_port()
    shown = "localhost" if hst in ("0.0.0.0", "") else hst
    url = f"http://{shown}:{prt}/#token={tok}"
    busy = _running_panel(hst, prt, tok)
    if busy == "panel":                       # doble clic en el acceso directo con el panel ya abierto: solo abre el navegador
        print(f"[nqpanel] el panel ya está abierto en  {url}", flush=True)
        if open_browser:
            import webbrowser
            webbrowser.open(url)
        return 0
    if busy == "otro_panel":
        print(f"[nqpanel] en el puerto {prt} ya hay otro panel de NQMaster con otra base (¿la demo?). Cerralo, o usá otro puerto con NQPANEL_PORT.", flush=True)
        return 1
    if busy == "otro":
        print(f"[nqpanel] el puerto {prt} está ocupado por otro programa. Elegí otro: variable NQPANEL_PORT, o \"port\" en {state_dir() / 'config.json'}.", flush=True)
        return 1
    app = create_app(store, token=tok)
    nt = nt_dir()
    print(f"[nqpanel] carpeta de NinjaTrader: {nt}" + ("" if nt.is_dir() else "   (NO EXISTE: corregila en Ajustes)"), flush=True)
    print(f"[nqpanel] panel en  {url}", flush=True)
    if origin == "generado":
        print(f"[nqpanel] el token quedó guardado en {store.path.parent / 'panel_token'}", flush=True)
    print("[nqpanel] dejá esta ventana abierta; Ctrl+C para cerrar el panel.", flush=True)
    if open_browser:
        import webbrowser
        threading.Timer(1.2, webbrowser.open, args=(url,)).start()
    uvicorn.run(app, host=hst, port=prt, log_level="warning", access_log=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
