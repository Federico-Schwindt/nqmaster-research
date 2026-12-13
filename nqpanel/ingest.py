"""Ingesta: lee lo que NQMaster escribe en la carpeta de NinjaTrader y lo guarda en la base. Sobre esa carpeta es solo lectura.

Fuentes, en orden de preferencia:
1. `nqmaster_telemetry/<cuenta>_<fecha>.jsonl` (NQMaster.cs desde 2026-12-12): eventos estructurados con P&L por operación;
2. `nqmaster_logs/<cuenta>_<fecha>.txt` (texto libre): solo cuando ese día no tiene telemetría; da eventos y avisos, sin P&L;
3. un CSV exportado de NinjaTrader (Strategy Analyzer o Account Performance, pestaña Trades): se importa a mano desde el panel;
4. archivos de estado (`nqmaster_prop_*`, `nqmaster_edge_*`, `nqmaster_positions/*`, el archivo de pausa): se leen en el momento.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import PAUSE_FILE
from .guard import _usd, utc_ms_from_et
from .settings import pause_name_error
from .store import Store, now_ms

TELE_DIR, LOG_DIR, POS_DIR = "nqmaster_telemetry", "nqmaster_logs", "nqmaster_positions"
SOURCE_RANK = {"csv": 0, "log": 1, "telemetry": 2}     # la mejor fuente que se conoce de una cuenta
OLD = "#viejo"                                         # marca de las operaciones de un archivo de telemetría que fue reemplazado
MAX_PAUSE_BYTES = 4096                                 # un archivo de pausa es una nota corta: nada más grande se borra desde el panel
MAX_CHUNK = 8 * 1024 * 1024               # por archivo y por pasada: un archivo enorme se lee en varias
WARN_RE = re.compile(r"WARNING|ATENCI|OVERFILL|reject|refuses|halt|flatten|ROLL DATE|desync|alarm", re.I)
FILL_RE = re.compile(r"^(\w+) filled @ ([\d.,]+)")
EXIT_RE = re.compile(r"^(\w+) exit fill: (.+?) x(\d+) @ ([\d.,]+)")
LIVE_RE = re.compile(r"^LIVE on (.+?) \| profile (\w+) \| contracts (\d+) \| prop (\w+)")
TELE_NAME_RE = re.compile(r"^.+_\d{8}\.jsonl$")        # <cuenta>_<yyyyMMdd>.jsonl y nada más: una copia ("... - copia.jsonl") no se lee
# nombres de las órdenes de salida de NQMaster (SetStopLoss / SetProfitTarget, StopX / TargetX, <señal>X, aplanados) y de NinjaTrader. Una
# operación con uno de estos nombres de entrada la abrió una salida sobrellenada (revisión r5): no es un setup fuera del plan
EXIT_NAME_RE = re.compile(r"^(Stop loss|Profit target|StopX|TargetX|Sell|Buy to cover|Exit on session close|Close position|\S+X)$")
# una línea rara (JSON válido con un tipo inesperado, o un valor que la base no acepta): se cuenta y se saltea. Una base ocupada o un disco
# que falla (sqlite3.OperationalError, OSError) no entra acá: ahí el archivo no avanza y se reintenta.
DATA_ERRORS = (TypeError, ValueError, KeyError, AttributeError, IndexError, OverflowError, RecursionError,
               sqlite3.IntegrityError, sqlite3.DataError, sqlite3.InterfaceError, sqlite3.ProgrammingError)


# ---------------------------------------------------------------------------- utilidades
def parse_utc(s: str) -> int:
    """'2026-12-12T15:04:05Z' -> ms. Lanza ValueError si no es esa forma."""
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)


def trade_day(et: str) -> str:
    """Día de trading de una hora ET: desde las 18:00 cuenta para el día siguiente (sesión de futuros)."""
    dt = datetime.strptime(et[:19], "%Y-%m-%d %H:%M:%S")
    if dt.hour >= 18:
        dt += timedelta(days=1)
    return dt.strftime("%Y-%m-%d")


def _num(v) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f and abs(f) != float("inf") else None


def _int(v, default: int | None = 0) -> int | None:
    """Entero de un valor de la telemetría; lo que no sea un número finito devuelve `default` en vez de frenar la ingesta."""
    f = _num(v)
    return int(f) if f is not None else default


def _str(v) -> str | None:
    """Texto corto de la telemetría (modo, preset, perfil, instrumento); un valor de otro tipo se descarta."""
    return v[:80] if isinstance(v, str) else None


def _tail(store: Store, path: Path, src: str) -> tuple[list[tuple[int, str]], int]:
    """Líneas completas nuevas de un archivo que crece: [(posición en bytes, texto)], nuevo offset."""
    size = path.stat().st_size
    row = store.q("SELECT offset FROM files WHERE path=?", (str(path),))
    off = int(row[0]["offset"]) if row else 0
    if off > size:                           # el archivo se achicó (lo borraron o lo reemplazaron): se relee entero
        off = 0
        store.x("DELETE FROM events WHERE src=?", (src,))      # sus eventos viejos ocupan las mismas posiciones y taparían a los nuevos
        # sus operaciones no se borran (fueron reales): quedan sueltas, y si el archivo nuevo las trae otra vez se reconocen (ver _insert_trade)
        store.x("UPDATE trades SET src=?, pos=id WHERE src=?", (src + OLD, src))
        store.x("UPDATE files SET offset=0 WHERE path=?", (str(path),))
    if off == size:
        return [], off
    with open(path, "rb") as f:
        f.seek(off)
        buf = f.read(MAX_CHUNK)
    end = buf.rfind(b"\n")
    if end < 0:                              # la línea todavía no terminó de escribirse
        return [], off
    out, pos = [], off
    for raw in buf[:end].split(b"\n"):
        out.append((pos, raw.decode("utf-8", "replace").rstrip("\r")))
        pos += len(raw) + 1
    return out, off + end + 1


def _mark(store: Store, path: Path, off: int, kind: str) -> None:
    st = path.stat()
    store.x("INSERT INTO files (path, offset, size, mtime, kind) VALUES (?,?,?,?,?) ON CONFLICT(path) DO UPDATE SET "
            "offset=excluded.offset, size=excluded.size, mtime=excluded.mtime", (str(path), off, st.st_size, st.st_mtime, kind))


def _account(store: Store, acct: str, ts: int, source: str, **f) -> None:
    cur = store.q("SELECT * FROM accounts WHERE account=?", (acct,))
    if not cur:
        store.x("INSERT INTO accounts (account, first_ts, last_ts, source) VALUES (?,?,?,?)", (acct, ts, ts, source))
    elif SOURCE_RANK.get(source, 0) > SOURCE_RANK.get(cur[0].get("source") or "", -1):
        store.x("UPDATE accounts SET source=? WHERE account=?", (source, acct))       # una cuenta conocida por CSV o por logs que empieza a mandar telemetría
    keep = {k: v for k, v in f.items() if v is not None}
    sets = ", ".join(f"{k}=?" for k in keep)
    store.x(f"UPDATE accounts SET last_ts=MAX(COALESCE(last_ts,0),?), first_ts=MIN(COALESCE(first_ts,?),?){', ' + sets if sets else ''} WHERE account=?",
            (ts, ts, ts, *keep.values(), acct))


_SAME = "account=? AND sig=? AND in_et=? AND out_et=? AND qty=? AND in_px=? AND out_px=?"


def _same_args(t: dict) -> tuple:
    return (t["account"], t["sig"], t["in_et"], t["out_et"], t["qty"], t["in_px"], t["out_px"])


def _insert_trade(store: Store, t: dict, src: str | None = None, pos: int | None = None, nth: int = 0, ts: int | None = None) -> bool:
    """Guarda una operación. True si entró.

    Telemetría (`src`, `pos` = archivo y línea): única por esa línea, así dos operaciones reales idénticas al segundo entran las dos. Si la
    misma operación ya estaba cargada desde un CSV, la fila del CSV se reemplaza (la telemetría es la fuente mejor).
    CSV (`nth` = cuántas filas idénticas hubo antes en el mismo archivo): entra solo si la base tiene menos de `nth + 1` operaciones con ese
    contenido, de cualquier fuente. Reimportar el mismo archivo no duplica y dos filas iguales de un mismo archivo se conservan."""
    row = (t["account"], t["sig"], t["dir"], t["qty"], t["in_px"], t["out_px"], t["pnl"], t["comm"], t["in_et"], t["out_et"],
           trade_day(t["out_et"]), t.get("exit_name") or "", t["source"])
    cols = "account, sig, dir, qty, in_px, out_px, pnl, comm, in_et, out_et, day, exit_name, source"
    if src is not None:
        if store.q("SELECT 1 FROM trades WHERE src=? AND pos=?", (src, pos)):
            return False
        old = store.q(f"SELECT id FROM trades WHERE src=? AND {_SAME} ORDER BY id LIMIT 1", (src + OLD, *_same_args(t)))
        if old:                              # la misma operación, leída antes de que reemplazaran el archivo: vuelve a su línea, no se duplica
            store.x("UPDATE trades SET src=?, pos=? WHERE id=?", (src, pos, old[0]["id"]))
            return False
        # la misma operación ya cargada desde OTRO archivo de telemetría, escrita en el mismo segundo (una copia del archivo: sus líneas son
        # idénticas, hora incluida): una operación real está en un solo archivo, así que la repetida es de la copia. Dos idénticas dentro de un
        # mismo archivo siguen entrando las dos. Escrita en otro segundo es otra operación: dos instancias en la misma cuenta pueden escribir la
        # misma operación a los dos lados de la medianoche local, cada una en el archivo de su día (r4: se perdía una).
        here = store.q(f"SELECT COUNT(*) AS n FROM trades WHERE src=? AND {_SAME}", (src, *_same_args(t)))[0]["n"]
        # (las filas de OTRO archivo que fue reemplazado también cuentan, a cualquier hora: siguen siendo esa operación y sus eventos se borraron
        # con el reemplazo; las propias ya se reclamaron arriba)
        other = store.q(f"SELECT MAX(n) AS n FROM (SELECT COUNT(*) AS n FROM trades WHERE src LIKE 't:%' AND src<>? AND src<>? AND {_SAME} "
                        "AND (? IS NULL OR src LIKE ? OR EXISTS (SELECT 1 FROM events e WHERE e.src=trades.src AND e.ev='trade' AND e.ts=?)) GROUP BY src)",
                        (src, src + OLD, *_same_args(t), ts, "%" + OLD, ts))[0]["n"] or 0
        if other > here:
            return False
        if not store.ins(f"INSERT OR IGNORE INTO trades ({cols}, src, pos, dup) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0)", (*row, src, pos)):
            return False
        twin = store.q(f"SELECT id FROM trades WHERE src IS NULL AND {_SAME} ORDER BY dup DESC LIMIT 1", _same_args(t))
        if twin:
            store.x("DELETE FROM trades WHERE id=?", (twin[0]["id"],))
            return False                     # no es una operación nueva: reemplazó a la del CSV
        return True
    have = store.q(f"SELECT COUNT(*) AS n, SUM(src IS NULL) AS csv FROM trades WHERE {_SAME}", _same_args(t))[0]
    if have["n"] >= nth + 1:
        return False
    return store.ins(f"INSERT OR IGNORE INTO trades ({cols}, src, pos, dup) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,NULL,NULL,?)", (*row, int(have["csv"] or 0)))


# ---------------------------------------------------------------------------- telemetría (JSONL)
def _flat_while_open(store: Store, acct: str, in_et: str, out_et: str) -> int:
    """Cuántas fotos, entre la entrada y la salida de una operación, muestran a la estrategia con posición y a la CUENTA plana, si todas las
    fotos con posición de la estrategia son así y hay al menos dos; si no, 0.

    Es la huella de una posición virtual (la estrategia esperando quedar plana después de activarla) o de una posición que se cerró por
    fuera de la estrategia. La marca "hist" de la telemetría la decide la estrategia, y NinjaTrader no documenta qué hace con una orden de
    entrada que ya estaba puesta cuando la estrategia quedó plana por primera vez: por eso se mira también la posición de la cuenta.

    Solo sirve para AVISAR. No alcanza para descartar una operación: dos instancias con posiciones opuestas en la misma cuenta la dejan
    plana siendo las dos reales, y una foto no es prueba contra una ejecución. Lo que el panel no cuenta es lo que la estrategia marca."""
    try:
        a, b = utc_ms_from_et(in_et), utc_ms_from_et(out_et)
    except ValueError:
        return 0
    rows = store.q("SELECT pos FROM state WHERE account=? AND ts>? AND ts<? AND spos IS NOT NULL AND spos<>0", (acct, a, b))
    if len(rows) < 2 or any((r["pos"] or 0) != 0 for r in rows):
        return 0
    return len(rows)


def _tele_line(store: Store, src: str, pos: int, line: str, stats: dict) -> None:
    try:
        o = json.loads(line)
        ts = parse_utc(o["t"])
        ev = str(o["ev"])
    except (ValueError, KeyError, TypeError, RecursionError):
        stats["bad"] += 1
        return
    if not isinstance(o, dict):
        stats["bad"] += 1
        return
    acct = o.get("acct")
    if acct is None or acct == "":             # cuenta sin nombre: NQMaster escribe ese archivo como "acct_<fecha>"
        acct = "acct"
    if not isinstance(acct, str):              # 0, [], false: no es una cuenta, es una línea rota
        stats["bad"] += 1
        return
    if ev == "state":
        # dos instancias de la estrategia en la misma cuenta escriben al mismo archivo: en un mismo segundo gana la última línea
        store.x("INSERT OR REPLACE INTO state (account, ts, eq, un, start, thr, peak, day0, best, mode, preset, profile, pos, paused, status, "
                "target, payout_at, dd, contracts, sim, spos, qty, q_mom1030, q_cpi09) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (acct, ts, _num(o.get("eq")), _num(o.get("un")), _num(o.get("start")), _num(o.get("thr")), _num(o.get("peak")),
                 _num(o.get("day0")), _num(o.get("best")), _str(o.get("mode")), _str(o.get("preset")), _str(o.get("profile")), _int(o.get("pos")),
                 int(bool(o.get("paused"))), str(o.get("status") or ""), _num(o.get("target")), _num(o.get("payout_at")),
                 _num(o.get("dd")), _int(o.get("contracts")), int(bool(o.get("sim"))), _int(o.get("spos"), None), _int(o.get("qty"), None),
                 _int(o.get("q_mom1030"), None), _int(o.get("q_cpi09"), None)))
        _account(store, acct, ts, "telemetry", profile=_str(o.get("profile")), mode=_str(o.get("mode")), preset=_str(o.get("preset")), start=_num(o.get("start")),
                 dd=_num(o.get("dd")), target=_num(o.get("target")), payout_at=_num(o.get("payout_at")),
                 contracts=_int(o.get("contracts")) or None, sim=int(bool(o.get("sim"))))
        stats["state"] += 1
        return
    level, msg = "info", str(o.get("msg") or "")
    if ev == "start":
        _account(store, acct, ts, "telemetry", instrument=_str(o.get("instrument")), profile=_str(o.get("profile")), mode=_str(o.get("mode")), preset=_str(o.get("preset")),
                 start=_num(o.get("start")), dd=_num(o.get("dd")), target=_num(o.get("target")), payout_at=_num(o.get("payout_at")),
                 contracts=_int(o.get("contracts")) or None, sim=int(bool(o.get("sim"))))
        msg = f"En vivo en {o.get('instrument')} · perfil {o.get('profile')} · {o.get('mode')} · preset {o.get('preset')} · {o.get('contracts')} contrato(s)"
    elif ev == "fill":
        msg = f"{o.get('sig')} entrada {'larga' if (_int(o.get('dir')) or 0) > 0 else 'corta'} x{o.get('qty')} @ {o.get('px')}"
        if o.get("hist") is True:              # entrada tomada mientras la estrategia todavía era virtual (esperaba quedar plana): no llegó a la cuenta
            ev = "virtual"
            msg += " (virtual: no llegó a la cuenta)"
    elif ev == "exit":
        msg = f"{o.get('sig')} salida ({o.get('name')}) x{o.get('qty')} @ {o.get('px')}"
    elif ev == "trade":
        try:
            t = dict(account=acct, sig=str(o["sig"]), dir=int(o["dir"]), qty=int(o["qty"]), in_px=float(o["in_px"]), out_px=float(o["out_px"]),
                     pnl=float(o["pnl"]), comm=float(o.get("comm") or 0.0), in_et=str(o["in_et"]), out_et=str(o["out_et"]),
                     exit_name=str(o.get("exit") or ""), source="telemetry")
            trade_day(t["out_et"])
        except (KeyError, TypeError, ValueError):
            stats["bad"] += 1
            return
        if o.get("hist") is True:              # posición virtual que venía del historial cargado: nunca llegó a la cuenta, no se cuenta
            ev = "virtual"
            msg = (f"{t['sig']} cerrada en el historial (posición virtual, no se operó en la cuenta): "
                   f"{'+' if t['pnl'] > 0 else ''}{_usd(t['pnl'], 2)} que no cuentan")
        else:
            if _insert_trade(store, t, src, pos, ts=ts):
                stats["trades"] += 1
            msg = f"{t['sig']} cerrada: {'+' if t['pnl'] > 0 else ''}{_usd(t['pnl'], 2)} ({t['qty']} contrato(s), salida {t['exit_name'] or '—'})"
            n_flat = _flat_while_open(store, acct, t["in_et"], t["out_et"])
            if n_flat:                         # se cuenta igual (ver _flat_while_open), pero queda como aviso para mirarla
                level = "warn"
                msg += (f". OJO: en las {n_flat} fotos de ese rato la estrategia tenía la posición y la cuenta figuraba plana. Puede no haber llegado "
                        "a la cuenta (posición virtual, o cerrada por fuera de la estrategia): comparala con la pestaña Executions de NinjaTrader.")
        _account(store, acct, ts, "telemetry")
    elif ev == "warn":
        level = "warn"
    elif ev == "log":
        if msg.startswith("health "):          # el informe de salud por módulo son decenas de líneas: no va a la bitácora
            return
        if WARN_RE.search(msg):
            level = "warn"
    else:
        msg = msg or json.dumps(o, ensure_ascii=False)[:300]
    data = json.dumps({k: v for k, v in o.items() if k not in ("t", "ev", "acct", "msg")}, ensure_ascii=False)
    # el mismo evento ya leído de OTRO archivo de telemetría es una copia del archivo del día (dos iguales dentro de un mismo archivo sí entran)
    if store.q("SELECT 1 FROM events WHERE ts=? AND account=? AND ev=? AND message=? AND data=? AND src LIKE 't:%' AND src<>? LIMIT 1",
               (ts, acct, ev, msg[:600], data, src)):
        return
    store.x("INSERT OR IGNORE INTO events (ts, account, ev, level, message, data, src, pos) VALUES (?,?,?,?,?,?,?,?)",
            (ts, acct, ev, level, msg[:600], data, src, pos))
    stats["events"] += 1


# ---------------------------------------------------------------------------- log de texto (respaldo)
def _log_line(store: Store, src: str, pos: int, line: str, acct: str, day: str, stats: dict) -> None:
    m = re.match(r"^(\d{2}:\d{2}:\d{2}) (.*)$", line)
    if not m:
        return
    try:
        ts = int(time.mktime(time.strptime(f"{day} {m.group(1)}", "%Y%m%d %H:%M:%S")) * 1000)      # hora local de esta PC
    except (ValueError, OverflowError):
        return
    body = m.group(2)
    mm = re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2} \| NQM \| (.*)$", body)
    msg = mm.group(1) if mm else body
    if msg.startswith("health "):
        return
    ev, level = "log", "warn" if (not mm or WARN_RE.search(msg)) else "info"
    if not mm:
        ev = "warn"
    live = LIVE_RE.match(msg)
    if live:
        ev = "start"
        _account(store, acct, ts, "log", instrument=live.group(1), profile=live.group(2), contracts=int(live.group(3)), mode=live.group(4))
    elif FILL_RE.match(msg):
        ev = "fill"
    elif EXIT_RE.match(msg):
        ev = "exit"
    _account(store, acct, ts, "log")
    store.x("INSERT OR IGNORE INTO events (ts, account, ev, level, message, data, src, pos) VALUES (?,?,?,?,?,?,?,?)",
            (ts, acct, ev, level, msg[:600], None, src, pos))
    stats["events"] += 1


def _beat(store: Store, stats: dict) -> None:
    """Anota el latido de la pasada. Si ni eso se puede guardar, no lanza: la pasada queda como fallida para quien la llamó."""
    try:
        store.beat("ingest", stats)
    except sqlite3.Error as e:
        stats["errors"] += 1
        stats["last_error"] = f"latido: {type(e).__name__}: {e}"[:200]


def _locked(e: BaseException) -> bool:
    """¿La base está tomada por otro programa? Solo eso corta la pasada: es de toda la base, no de un archivo. Cualquier otra falla es de ese
    archivo (o no hace esperar), y cortar por ella dejaría sin leer para siempre a los que vienen después."""
    return isinstance(e, sqlite3.OperationalError) and "locked" in str(e).lower()


def scan(store: Store, nt: Path) -> dict:
    """Una pasada sobre la carpeta de NinjaTrader. Idempotente: repetirla no duplica nada."""
    stats = {"files": 0, "events": 0, "trades": 0, "state": 0, "bad": 0, "skipped": 0, "errors": 0, "read_ok": 0, "busy": False, "db_error": False, "nt_dir": str(nt),
             "ok": nt.is_dir()}
    if not nt.is_dir():
        _beat(store, stats)
        return stats
    tele = nt / TELE_DIR
    stems = set()
    busy = False                             # la base está tomada por otro: no tiene sentido esperar (store.BUSY_S) por cada archivo que falta
    if tele.is_dir():
        for p in sorted(tele.glob("*.jsonl")):
            if not TELE_NAME_RE.match(p.name):
                stats["skipped"] += 1         # una copia o un archivo con otro nombre: leerlo repetiría las operaciones del original
                continue
            stems.add(p.stem)
            snap = dict(stats)
            try:
                lines, off = _tail(store, p, f"t:{p.name}")
                with store.batch():           # las filas y el offset del archivo se confirman juntos; si algo falla no se confirma nada
                    for pos, line in lines:
                        if line.strip():
                            try:
                                _tele_line(store, f"t:{p.name}", pos, line, stats)
                            except DATA_ERRORS:        # una línea rara (JSON válido con un tipo inesperado) se cuenta y se saltea: no frena el archivo
                                stats["bad"] += 1
                    if lines:
                        _mark(store, p, off, "telemetry")
                        stats["files"] += 1
                stats["read_ok"] += 1
            except Exception as e:             # disco o base ocupados, o una falla del lector: el archivo queda sin avanzar y se reintenta en la próxima pasada
                stats.update(snap)             # lo contado de este archivo se deshizo junto con el lote
                stats["errors"] += 1
                stats["last_error"] = f"{p.name}: {type(e).__name__}: {e}"[:200]
                if isinstance(e, sqlite3.Error):
                    stats["db_error"] = True   # base llena, de solo lectura o dañada: es de toda la base, no de este archivo (revisión r5)
                if _locked(e):
                    busy = stats["busy"] = True
                    break
                continue
    logs = nt / LOG_DIR
    if logs.is_dir() and not busy:
        for p in sorted(logs.glob("*.txt")):
            if p.stem in stems or "_" not in p.stem:
                continue                     # ese día ya tiene telemetría: el log de texto repetiría los mismos eventos
            acct, day = p.stem.rsplit("_", 1)
            if not re.fullmatch(r"\d{8}", day):
                continue
            snap = dict(stats)
            try:
                lines, off = _tail(store, p, f"l:{p.name}")
                with store.batch():
                    for pos, line in lines:
                        try:
                            _log_line(store, f"l:{p.name}", pos, line, acct, day, stats)
                        except DATA_ERRORS:
                            stats["bad"] += 1
                    if lines:
                        _mark(store, p, off, "log")
                        stats["files"] += 1
                stats["read_ok"] += 1
            except Exception as e:
                stats.update(snap)
                stats["errors"] += 1
                stats["last_error"] = f"{p.name}: {type(e).__name__}: {e}"[:200]
                if isinstance(e, sqlite3.Error):
                    stats["db_error"] = True
                if _locked(e):
                    stats["busy"] = True
                    break
                continue
    _beat(store, stats)
    return stats


# ---------------------------------------------------------------------------- archivos de estado (se leen en el momento)
def _read(p: Path) -> str | None:
    try:
        return p.read_text(encoding="utf-8-sig", errors="replace").strip()
    except OSError:
        return None


def read_live(nt: Path, pause_file: str = PAUSE_FILE) -> dict:
    """Estado que NQMaster guarda en archivos chicos: pausa, pico del drawdown por cuenta, monitor de borde, posiciones entre cuentas."""
    out = {"nt_dir": str(nt), "nt_ok": nt.is_dir(), "paused": False, "pause_file": str(nt / pause_file), "prop": {}, "edge": {}, "positions": []}
    if not nt.is_dir():
        return out
    pf = nt / pause_file
    out["paused"] = pf.exists()
    if out["paused"]:
        out["pause_note"] = (_read(pf) or "")[:400]
        try:
            out["pause_since"] = int(pf.stat().st_mtime * 1000)
        except OSError:
            pass
    for p in nt.glob("nqmaster_prop_*.txt"):
        a = (_read(p) or "").split(";")
        if len(a) >= 4:
            out["prop"][p.stem[len("nqmaster_prop_"):]] = {"peak": _num(a[0]), "trade_day": a[1], "day_start": _num(a[2]), "best_day": _num(a[3]),
                                                           "peak_override": _num(a[4]) if len(a) > 4 else None,
                                                           "balance_seen": _num(a[5]) if len(a) > 5 else None, "mtime": int(p.stat().st_mtime * 1000)}
    for p in nt.glob("nqmaster_edge_*.txt"):
        a = (_read(p) or "").split(";")
        if len(a) >= 9:
            out["edge"][p.stem[len("nqmaster_edge_"):]] = {"profile": a[0], "last_date": a[1], "s": _num(a[2]), "days": _num(a[3]), "alarm": a[4] == "1",
                                                           "fallback_days_left": _num(a[5]), "modules_off": a[6].split() if a[6] else [],
                                                           "start": a[8], "mtime": int(p.stat().st_mtime * 1000)}
    pd_ = nt / POS_DIR
    if pd_.is_dir():
        for p in sorted(pd_.glob("*_NQ.txt")):
            a = (_read(p) or "").split(";")
            if len(a) >= 3:
                name = p.stem[:-3]
                group, _, acct = name.partition("_")
                out["positions"].append({"group": group, "account": acct or name, "pos": int(_num(a[0]) or 0), "long": a[1] == "1", "short": a[2] == "1",
                                         "mtime": int(p.stat().st_mtime * 1000)})
    return out


def set_pause(nt: Path, on: bool, who: str, reason: str = "", pause_file: str = PAUSE_FILE) -> bool:
    """Crea o borra el archivo de pausa. Es la única escritura del panel en la carpeta de NinjaTrader."""
    if not nt.is_dir():
        raise FileNotFoundError(f"no existe la carpeta de NinjaTrader: {nt}")
    bad = pause_name_error(pause_file)
    if bad:
        raise PermissionError(bad)
    p = nt / pause_file
    if on:
        if p.is_symlink():                    # un enlace (aunque apunte a nada) haría escribir fuera de la carpeta de NinjaTrader
            raise PermissionError(f"{p.name} es un enlace, no un archivo: borralo a mano y volvé a pausar")
        if not p.exists():
            try:
                with open(p, "x", encoding="utf-8") as f:      # creación exclusiva: nunca escribe sobre algo que ya esté ahí
                    f.write(f"pausa pedida por {who} el {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n{reason}\n")
            except FileExistsError:
                pass                          # otro lo creó en el medio: la pausa ya está puesta
        return True
    if p.exists():
        if not p.is_file() or p.is_symlink() or p.stat().st_size > MAX_PAUSE_BYTES:
            raise PermissionError(f"{p.name} no parece un archivo de pausa (no es un archivo simple de menos de {MAX_PAUSE_BYTES // 1024} KB): borralo a mano si corresponde")
        p.unlink()
    return False


# ---------------------------------------------------------------------------- CSV exportado de NinjaTrader
def _money(s: str, dot: bool) -> float:
    s = (s or "").replace("$", "").replace("\xa0", "").replace(" ", "").strip()
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    s = s.replace(",", "") if dot else s.replace(".", "").replace(",", ".")
    v = float(s)
    return -v if neg else v


_DATE_RE = re.compile(r"^\s*(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b")


def _date_order(values: list[str], dot: bool) -> tuple[str, bool]:
    """('dmy' | 'mdy', ambiguo). NinjaTrader exporta con el formato regional de Windows: día/mes o mes/día."""
    first = second = False
    for v in values:
        m = _DATE_RE.match(v or "")
        if m:
            first = first or int(m.group(1)) > 12
            second = second or int(m.group(2)) > 12
    if first != second:
        return ("dmy" if first else "mdy"), False
    return ("mdy" if dot else "dmy"), True       # ningún día mayor a 12: se decide por el separador decimal (punto = formato de EE. UU.)


def _when(s: str, order: str = "dmy") -> datetime:
    s = (s or "").strip().replace("a. m.", "AM").replace("p. m.", "PM").replace("a m", "AM").replace("p m", "PM").replace("a.m.", "AM").replace("p.m.", "PM")
    s = re.sub(r"\s+", " ", s.replace("\xa0", " "))
    d = "%d/%m/%Y" if order == "dmy" else "%m/%d/%Y"
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", f"{d} %H:%M:%S", f"{d} %I:%M:%S %p", f"{d} %H:%M", f"{d} %I:%M %p",
                f"{d.replace('/', '.')} %H:%M:%S", f"{d.replace('/', '-')} %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    raise ValueError(f"fecha no reconocida: {s!r}")


def _to_et(dt: datetime, tz: str) -> datetime:
    """Hora del CSV (hora de la PC, o la zona IANA indicada) -> hora de Nueva York."""
    from .guard import et_from_utc
    if tz in ("", "local"):
        return et_from_utc(dt.astimezone())                 # sin base de zonas: usa la zona de Windows y la regla de EE. UU.
    try:
        from zoneinfo import ZoneInfo
        return et_from_utc(dt.replace(tzinfo=ZoneInfo(tz)))
    except Exception as e:                                  # en Windows hace falta el paquete tzdata para los nombres IANA
        raise ValueError(f"zona horaria no disponible: {tz} ({e}). Usá 'local' o instalá tzdata (pip install tzdata).") from None


def import_csv(store: Store, text: str, account: str = "", tz: str = "local") -> dict:
    """Importa la grilla Trades exportada de NinjaTrader. `tz`: zona horaria de las horas del CSV (nombre IANA) o 'local' (la de esta PC)."""
    text = text.lstrip("﻿")
    head = text.split("\n", 1)[0]
    sep = ";" if head.count(";") > head.count(",") else ","
    rows = [r for r in csv.DictReader(io.StringIO(text), delimiter=sep) if (r.get("Trade number") or r.get("Trade-#") or "").strip()]
    if not rows:
        raise ValueError("el CSV no tiene la columna 'Trade number' o no trae filas: exportá la pestaña Trades de NinjaTrader")
    need = ("Entry name", "Profit", "Entry time", "Exit time", "Qty")
    miss = [c for c in need if c not in rows[0]]
    if miss:
        raise ValueError("faltan columnas en el CSV: " + ", ".join(miss))
    prof = [(r["Profit"] or "").replace("$", "").strip().strip("()") for r in rows]
    dot = all(re.search(r"\.\d{1,2}$", p) or re.fullmatch(r"-?\d+", p) for p in prof if p)
    _to_et(datetime(2026, 1, 5, 12, 0, 0), tz)        # una zona horaria inválida se rechaza entera, no fila por fila
    order, ambiguous = _date_order([r["Entry time"] for r in rows] + [r["Exit time"] for r in rows], dot)
    new = bad = 0
    accts = set()
    seen: dict[tuple, int] = {}              # filas idénticas dentro de este archivo
    known = {a["account"]: a.get("instrument") for a in store.q("SELECT account, instrument FROM accounts")}
    with store.batch():                      # una sola transacción para todo el archivo
        for r in rows:
            try:
                acct = (account or r.get("Account") or "importado").strip()
                pos = (r.get("Market pos.") or "").strip().lower()
                tin, tout = _to_et(_when(r["Entry time"], order), tz), _to_et(_when(r["Exit time"], order), tz)
                if tout < tin:
                    raise ValueError("la salida es anterior a la entrada")
                t = dict(account=acct, sig=r["Entry name"].strip(), dir=1 if pos.startswith(("long", "larg")) else -1, qty=int(float(r["Qty"])),
                         in_px=_money(r.get("Entry price") or "0", dot), out_px=_money(r.get("Exit price") or "0", dot), pnl=_money(r["Profit"], dot),
                         comm=_money(r.get("Commission") or "0", dot) if (r.get("Commission") or "").strip() else 0.0,
                         in_et=tin.strftime("%Y-%m-%d %H:%M:%S"), out_et=tout.strftime("%Y-%m-%d %H:%M:%S"),
                         exit_name=(r.get("Exit name") or "").strip(), source="csv")
            except (ValueError, KeyError):
                bad += 1
                continue
            accts.add(acct)
            # la hora de la cuenta es la de la operación (no la del momento de importar) y el instrumento no pisa al que ya se conoce
            _account(store, acct, utc_ms_from_et(t["out_et"]), "csv", instrument=None if known.get(acct) else (r.get("Instrument") or "").strip() or None)
            key = _same_args(t)
            nth = seen.get(key, 0)
            seen[key] = nth + 1
            if _insert_trade(store, t, nth=nth):
                new += 1
    store.event("info", "import", f"CSV importado: {new} operaciones nuevas de {len(rows)} filas" + (f", {bad} filas ilegibles" if bad else ""),
                {"cuentas": sorted(accts), "tz": tz})
    return {"rows": len(rows), "new": new, "bad": bad, "accounts": sorted(accts), "date_order": "día/mes" if order == "dmy" else "mes/día",
            "date_ambiguous": ambiguous}
