"""Estado persistente en SQLite: una sola fuente de verdad para el bot, el supervisor y el panel."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Iterable

from .config import STATE_DIR

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at INTEGER, updated_by TEXT);
CREATE TABLE IF NOT EXISTS equity (ts INTEGER PRIMARY KEY, equity REAL, gross REAL, net REAL, upnl REAL, mode TEXT);
CREATE TABLE IF NOT EXISTS daily (date TEXT PRIMARY KEY, equity REAL, pnl REAL, ret REAL, fees REAL, funding REAL,
                                  turnover REAL, trades INTEGER, gross REAL);
CREATE TABLE IF NOT EXISTS positions (venue TEXT, symbol TEXT, qty REAL, entry REAL, mark REAL, notional REAL,
                                      weight REAL, upnl REAL, sleeves TEXT, updated_at INTEGER, PRIMARY KEY (venue, symbol));
CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, venue TEXT, symbol TEXT, side TEXT,
                                   qty REAL, price REAL, type TEXT, status TEXT, client_id TEXT UNIQUE, exch_id TEXT,
                                   reason TEXT, mode TEXT);
CREATE TABLE IF NOT EXISTS fills (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, venue TEXT, symbol TEXT, side TEXT,
                                  qty REAL, price REAL, fee REAL, realized REAL, order_id INTEGER, mode TEXT);
CREATE TABLE IF NOT EXISTS targets (ts INTEGER, sleeve TEXT, symbol TEXT, weight REAL, PRIMARY KEY (ts, sleeve, symbol));
CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, level TEXT, source TEXT, kind TEXT,
                                   message TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, actor TEXT, action TEXT,
                                      params TEXT, rationale TEXT, applied INTEGER, backend TEXT, usage TEXT);
CREATE TABLE IF NOT EXISTS kg_nodes (id TEXT PRIMARY KEY, kind TEXT, label TEXT, weight REAL, data TEXT, updated_at INTEGER);
CREATE TABLE IF NOT EXISTS kg_edges (src TEXT, dst TEXT, kind TEXT, weight REAL, data TEXT, PRIMARY KEY (src, dst, kind));
CREATE TABLE IF NOT EXISTS models (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, trained_at INTEGER, train_rows INTEGER,
                                   metrics TEXT, importance TEXT, status TEXT, path TEXT);
CREATE TABLE IF NOT EXISTS research (id TEXT PRIMARY KEY, family TEXT, params TEXT, is_m TEXT, oos_m TEXT, stress_m TEXT,
                                     verdict TEXT, updated_at INTEGER);
CREATE TABLE IF NOT EXISTS heartbeat (component TEXT PRIMARY KEY, ts INTEGER, info TEXT);
CREATE INDEX IF NOT EXISTS ix_fills_ts ON fills (ts);
CREATE INDEX IF NOT EXISTS ix_events_ts ON events (ts);
"""


MIGRATIONS = (("orders", "ref", "REAL"),)                 # marca al enviar la orden: permite medir el deslizamiento real


def now_ms() -> int:
    return int(time.time() * 1000)


class Store:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else STATE_DIR / "helix.sqlite"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._db = sqlite3.connect(str(self.path), check_same_thread=False, timeout=30)
        self._db.row_factory = sqlite3.Row
        with self._lock:
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA synchronous=NORMAL")
            self._db.executescript(SCHEMA)
            for table, col, kind in MIGRATIONS:              # columnas agregadas después de la primera versión
                if col not in {r["name"] for r in self._db.execute(f"PRAGMA table_info({table})")}:
                    self._db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {kind}")
            self._db.commit()

    # ---- genéricos
    def q(self, sql: str, args: Iterable = ()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._db.execute(sql, tuple(args)).fetchall()]

    def x(self, sql: str, args: Iterable = ()) -> int:
        with self._lock:
            cur = self._db.execute(sql, tuple(args))
            self._db.commit()
            return cur.lastrowid or 0

    def xm(self, sql: str, rows: Iterable[Iterable]) -> None:
        with self._lock:
            self._db.executemany(sql, [tuple(r) for r in rows])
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
    def event(self, level: str, source: str, kind: str, message: str, data: Any = None, ts: int | None = None) -> None:
        self.x("INSERT INTO events (ts, level, source, kind, message, data) VALUES (?,?,?,?,?,?)",
               (ts or now_ms(), level, source, kind, message, json.dumps(data) if data is not None else None))

    def decision(self, actor: str, action: str, params: Any, rationale: str, applied: bool, backend: str = "",
                 usage: Any = None, ts: int | None = None) -> int:
        return self.x("INSERT INTO decisions (ts, actor, action, params, rationale, applied, backend, usage) VALUES (?,?,?,?,?,?,?,?)",
                      (ts or now_ms(), actor, action, json.dumps(params), rationale, int(applied), backend,
                       json.dumps(usage) if usage is not None else None))

    def beat(self, component: str, info: Any = None) -> None:
        self.x("INSERT INTO heartbeat (component, ts, info) VALUES (?,?,?) ON CONFLICT(component) DO UPDATE SET ts=excluded.ts, info=excluded.info",
               (component, now_ms(), json.dumps(info) if info is not None else None))

    # ---- grafo de conocimiento
    def node(self, id: str, kind: str, label: str, weight: float = 1.0, data: Any = None) -> None:
        self.x("INSERT INTO kg_nodes (id, kind, label, weight, data, updated_at) VALUES (?,?,?,?,?,?) "
               "ON CONFLICT(id) DO UPDATE SET kind=excluded.kind, label=excluded.label, weight=excluded.weight, data=excluded.data, updated_at=excluded.updated_at",
               (id, kind, label, float(weight), json.dumps(data) if data is not None else None, now_ms()))

    def edge(self, src: str, dst: str, kind: str, weight: float = 1.0, data: Any = None) -> None:
        self.x("INSERT INTO kg_edges (src, dst, kind, weight, data) VALUES (?,?,?,?,?) "
               "ON CONFLICT(src, dst, kind) DO UPDATE SET weight=excluded.weight, data=excluded.data",
               (src, dst, kind, float(weight), json.dumps(data) if data is not None else None))

    def graph(self) -> dict:
        nodes = self.q("SELECT id, kind, label, weight, data, updated_at FROM kg_nodes")
        ids = {n["id"] for n in nodes}
        edges = [e for e in self.q("SELECT src, dst, kind, weight FROM kg_edges") if e["src"] in ids and e["dst"] in ids]
        for n in nodes:
            n["data"] = json.loads(n["data"]) if n["data"] else None
        return {"nodes": nodes, "edges": edges}
