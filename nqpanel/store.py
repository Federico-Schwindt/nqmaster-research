"""Estado del panel en SQLite: lo ingerido de NinjaTrader, la caja, las revisiones del supervisor y el mapa."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable

from .config import state_dir

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at INTEGER, updated_by TEXT);
CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, offset INTEGER, size INTEGER, mtime REAL, kind TEXT);
CREATE TABLE IF NOT EXISTS accounts (account TEXT PRIMARY KEY, instrument TEXT, profile TEXT, mode TEXT, preset TEXT, start REAL, dd REAL,
                                     target REAL, payout_at REAL, contracts INTEGER, sim INTEGER, first_ts INTEGER, last_ts INTEGER, source TEXT);
CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, account TEXT, ev TEXT, level TEXT, message TEXT,
                                   data TEXT, src TEXT, pos INTEGER, UNIQUE (src, pos));
CREATE TABLE IF NOT EXISTS trades (id INTEGER PRIMARY KEY AUTOINCREMENT, account TEXT, sig TEXT, dir INTEGER, qty INTEGER, in_px REAL,
                                   out_px REAL, pnl REAL, comm REAL, in_et TEXT, out_et TEXT, day TEXT, exit_name TEXT, source TEXT,
                                   src TEXT, pos INTEGER, dup INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS state (account TEXT, ts INTEGER, eq REAL, un REAL, start REAL, thr REAL, peak REAL, day0 REAL, best REAL,
                                  mode TEXT, preset TEXT, profile TEXT, pos INTEGER, paused INTEGER, status TEXT, target REAL,
                                  payout_at REAL, dd REAL, contracts INTEGER, sim INTEGER, spos INTEGER, qty INTEGER,
                                  q_mom1030 INTEGER, q_cpi09 INTEGER, PRIMARY KEY (account, ts));
CREATE TABLE IF NOT EXISTS ledger (id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, kind TEXT, amount REAL, account TEXT, note TEXT,
                                   created_at INTEGER);
CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, actor TEXT, action TEXT, params TEXT,
                                      rationale TEXT, applied INTEGER, backend TEXT, usage TEXT);
CREATE TABLE IF NOT EXISTS kg_nodes (id TEXT PRIMARY KEY, kind TEXT, label TEXT, weight REAL, data TEXT, updated_at INTEGER);
CREATE TABLE IF NOT EXISTS kg_edges (src TEXT, dst TEXT, kind TEXT, weight REAL, PRIMARY KEY (src, dst, kind));
CREATE TABLE IF NOT EXISTS heartbeat (component TEXT PRIMARY KEY, ts INTEGER, info TEXT);
CREATE INDEX IF NOT EXISTS ix_events_ts ON events (ts);
CREATE INDEX IF NOT EXISTS ix_state_ts ON state (ts);
"""
# Los índices de `trades` van después de la migración (una base vieja todavía no tiene las columnas src / pos / dup).
# Una operación de la telemetría se identifica por la línea del archivo que la trajo (src, pos): dos operaciones reales idénticas al
# segundo no se pisan. Las de un CSV no tienen línea de origen: se identifican por su contenido más el número de repetición (dup).
INDEXES = """
CREATE INDEX IF NOT EXISTS ix_trades_day ON trades (day);
CREATE INDEX IF NOT EXISTS ix_trades_key ON trades (account, sig, in_et, out_et);
CREATE UNIQUE INDEX IF NOT EXISTS ux_trades_src ON trades (src, pos) WHERE src IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS ux_trades_csv ON trades (account, sig, in_et, out_et, qty, in_px, out_px, dup) WHERE src IS NULL;
"""
STATE_ADDED = (("spos", "INTEGER"), ("qty", "INTEGER"), ("q_mom1030", "INTEGER"), ("q_cpi09", "INTEGER"))      # columnas agregadas el 2026-12-12
TRADE_COLS = "id, account, sig, dir, qty, in_px, out_px, pnl, comm, in_et, out_et, day, exit_name, source"
# Cuánto espera una lectura o escritura si OTRO programa tiene tomada la base (otra copia del panel, `nqpanel ingest`, un visor de SQLite,
# una copia de seguridad). Corto a propósito: todo el panel usa una sola conexión detrás de un candado, así que mientras una espera nadie más
# del panel puede leer; con 30 s la pantalla quedaba congelada casi un minuto por pasada y Pausar devolvía error (revisión r4 del panel).
# La lectura de NinjaTrader es idempotente: una pasada que no pudo escribir se repite sola 3 s después sin perder nada.
BUSY_S = 2.0
OPEN_BUSY_S = 30.0          # al abrir (esquema y migración) sí conviene esperar: es una vez y sin pantalla que congelar


def now_ms() -> int:
    return int(time.time() * 1000)


class Store:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else state_dir() / "nqpanel.sqlite"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._defer = 0
        # salud del hilo de lectura (lo llena app.Worker). En memoria a propósito: tiene que poder avisar justo cuando la base no deja escribir
        self.ingest_health: dict | None = None
        self._db = sqlite3.connect(str(self.path), check_same_thread=False, timeout=OPEN_BUSY_S)
        self._db.row_factory = sqlite3.Row
        with self._lock:
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA synchronous=NORMAL")
            self._db.executescript(SCHEMA)
            self._migrate()
            self._db.executescript(INDEXES)
            self._db.commit()
            self._db.execute(f"PRAGMA busy_timeout = {int(BUSY_S * 1000)}")

    def _migrate(self) -> None:
        """Lleva una base creada por una versión anterior del panel al esquema actual, sin perder filas."""
        cols = {r[1] for r in self._db.execute("PRAGMA table_info(state)")}
        for name, kind in STATE_ADDED:
            if name not in cols:
                self._db.execute(f"ALTER TABLE state ADD COLUMN {name} {kind}")
        if "src" not in {r[1] for r in self._db.execute("PRAGMA table_info(trades)")}:
            # la tabla vieja tenía UNIQUE por contenido dentro del CREATE: SQLite no deja quitarlo, se rearma la tabla
            self._db.execute("ALTER TABLE trades RENAME TO trades_old")
            self._db.executescript(SCHEMA)
        if self._db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='trades_old'").fetchone():
            # la copia y el borrado van en una sola transacción, y un corte en cualquier punto se retoma acá en el arranque siguiente:
            # mientras exista trades_old, sus filas que falten en trades se copian
            self._db.commit()
            self._db.execute("BEGIN IMMEDIATE")
            try:
                rest = TRADE_COLS.replace("id, ", "", 1)
                # una fila vieja falta si no hay otra con el mismo contenido (la tabla vieja era única por contenido); conserva su id si está libre
                missing = ("NOT EXISTS (SELECT 1 FROM trades t WHERE t.account IS o.account AND t.sig IS o.sig AND t.in_et IS o.in_et AND t.out_et IS o.out_et "
                           "AND t.qty IS o.qty AND t.in_px IS o.in_px AND t.out_px IS o.out_px)")
                self._db.execute(f"INSERT INTO trades ({TRADE_COLS}, src, pos, dup) SELECT {TRADE_COLS}, NULL, NULL, 0 FROM trades_old o "
                                 f"WHERE o.id NOT IN (SELECT id FROM trades) AND {missing}")
                self._db.execute(f"INSERT INTO trades ({rest}, src, pos, dup) SELECT {rest}, NULL, NULL, 0 FROM trades_old o WHERE {missing}")
                self._db.execute("DROP TABLE trades_old")
                self._db.commit()
            except BaseException:
                self._db.rollback()
                raise

    def q(self, sql: str, args: Iterable = ()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._db.execute(sql, tuple(args)).fetchall()]

    def x(self, sql: str, args: Iterable = ()) -> int:
        """Ejecuta y confirma. Devuelve las filas afectadas en UPDATE / DELETE y el id nuevo en INSERT."""
        with self._lock:
            try:
                cur = self._db.execute(sql, tuple(args))
                if not self._defer:
                    self._db.commit()
            except BaseException:
                if not self._defer:           # fuera de un lote no queda una transacción a medias (dentro, la deshace el lote)
                    self._db.rollback()
                raise
            return cur.rowcount if sql.lstrip()[:6].upper() in ("UPDATE", "DELETE") else (cur.lastrowid or 0)

    def ins(self, sql: str, args: Iterable = ()) -> bool:
        """INSERT OR IGNORE: True si la fila entró (no estaba)."""
        with self._lock:
            try:
                cur = self._db.execute(sql, tuple(args))
                if not self._defer:
                    self._db.commit()
            except BaseException:
                if not self._defer:
                    self._db.rollback()
                raise
            return cur.rowcount > 0

    @contextmanager
    def batch(self):
        """Muchas escrituras en una sola transacción (la ingesta de un archivo largo)."""
        with self._lock:
            self._defer += 1
            try:
                yield self
            except BaseException:            # un error a mitad de camino no deja la mitad escrita: se deshace todo el lote
                self._defer -= 1
                if not self._defer:
                    self._db.rollback()
                raise
            else:
                self._defer -= 1
                if not self._defer:
                    self._db.commit()

    def close(self) -> None:
        with self._lock:
            self._db.close()

    # ---- ajustes
    def get(self, key: str, default: Any = None) -> Any:
        r = self.q("SELECT value FROM settings WHERE key=?", (key,))
        return json.loads(r[0]["value"]) if r else default

    def set(self, key: str, value: Any, by: str = "system") -> None:
        self.x("INSERT INTO settings (key, value, updated_at, updated_by) VALUES (?,?,?,?) "
               "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
               (key, json.dumps(value), now_ms(), by))

    def all_settings(self) -> dict:
        return {r["key"]: json.loads(r["value"]) for r in self.q("SELECT key, value FROM settings")}

    # ---- auditoría
    def event(self, level: str, ev: str, message: str, data: Any = None, account: str = "", ts: int | None = None) -> None:
        """Evento propio del panel (no viene de un archivo de NinjaTrader): src queda vacío."""
        self.x("INSERT INTO events (ts, account, ev, level, message, data, src, pos) VALUES (?,?,?,?,?,?,NULL,NULL)",
               (ts or now_ms(), account, ev, level, message, json.dumps(data) if data is not None else None))

    def decision(self, actor: str, action: str, params: Any, rationale: str, applied: bool, backend: str = "", usage: Any = None,
                 ts: int | None = None) -> int:
        return self.x("INSERT INTO decisions (ts, actor, action, params, rationale, applied, backend, usage) VALUES (?,?,?,?,?,?,?,?)",
                      (ts or now_ms(), actor, action, json.dumps(params), rationale, int(applied), backend,
                       json.dumps(usage) if usage is not None else None))

    def beat(self, component: str, info: Any = None) -> None:
        self.x("INSERT INTO heartbeat (component, ts, info) VALUES (?,?,?) ON CONFLICT(component) DO UPDATE SET ts=excluded.ts, info=excluded.info",
               (component, now_ms(), json.dumps(info) if info is not None else None))

    # ---- mapa de conocimiento
    def set_graph(self, nodes: list[dict], edges: list[dict]) -> None:
        with self._lock:
            self._db.execute("DELETE FROM kg_nodes")
            self._db.execute("DELETE FROM kg_edges")
            t = now_ms()
            self._db.executemany("INSERT OR REPLACE INTO kg_nodes (id, kind, label, weight, data, updated_at) VALUES (?,?,?,?,?,?)",
                                 [(n["id"], n["kind"], n["label"], float(n.get("weight", 1.0)),
                                   json.dumps(n.get("data"), ensure_ascii=False) if n.get("data") is not None else None, t) for n in nodes])
            self._db.executemany("INSERT OR REPLACE INTO kg_edges (src, dst, kind, weight) VALUES (?,?,?,?)",
                                 [(e["src"], e["dst"], e.get("kind", ""), float(e.get("weight", 1.0))) for e in edges])
            self._db.commit()

    def graph(self) -> dict:
        nodes = self.q("SELECT id, kind, label, weight, data, updated_at FROM kg_nodes")
        ids = {n["id"] for n in nodes}
        edges = [e for e in self.q("SELECT src, dst, kind, weight FROM kg_edges") if e["src"] in ids and e["dst"] in ids]
        for n in nodes:
            n["data"] = json.loads(n["data"]) if n["data"] else None
        return {"nodes": nodes, "edges": edges}
