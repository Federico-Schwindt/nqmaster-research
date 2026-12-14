"""_migrate(): states of an old database."""
import sqlite3
from _h import *
from nqpanel import store as S

OLD = """
CREATE TABLE trades (id INTEGER PRIMARY KEY AUTOINCREMENT, account TEXT, sig TEXT, dir INTEGER, qty INTEGER, in_px REAL, out_px REAL, pnl REAL, comm REAL,
                     in_et TEXT, out_et TEXT, day TEXT, exit_name TEXT, source TEXT, UNIQUE (account, sig, in_et, out_et, qty, in_px, out_px));
CREATE TABLE state (account TEXT, ts INTEGER, eq REAL, un REAL, start REAL, thr REAL, peak REAL, day0 REAL, best REAL, mode TEXT, preset TEXT, profile TEXT,
                    pos INTEGER, paused INTEGER, status TEXT, target REAL, payout_at REAL, dd REAL, contracts INTEGER, sim INTEGER, PRIMARY KEY (account, ts));
CREATE INDEX ix_trades_day ON trades (day);
CREATE INDEX ix_trades_key ON trades (account, sig, in_et, out_et);
INSERT INTO trades (account, sig, dir, qty, in_px, out_px, pnl, comm, in_et, out_et, day, exit_name, source) VALUES
    ('SIM-1','ORB60',1,1,21500.25,21520.25,38.1,1.9,'2026-12-09 10:05:00','2026-12-09 10:40:00','2026-12-09','Profit target','telemetry'),
    ('Sim101','VW13',-1,2,21510,21525,-63.8,3.8,'2026-12-10 13:05:00','2026-12-10 13:20:00','2026-12-10','Stop loss','csv'),
    ('Sim101','VW13',-1,2,NULL,21525,-10,3.8,'2026-12-10 13:05:00','2026-12-10 13:20:00','2026-12-10','Stop loss','csv'),
    ('Sim101','VW13',-1,2,NULL,21525,-20,3.8,'2026-12-10 13:05:00','2026-12-10 13:20:00','2026-12-10','Stop loss','csv');
"""
def show(tag, p):
    try:
        st = Store(p)
    except Exception as e:
        print(tag, "-> Store() LANZA", type(e).__name__, e); return None
    rows = [(t["id"], t["sig"], t["pnl"], t["src"], t["dup"]) for t in st.q("SELECT * FROM trades ORDER BY id")]
    idx = [(r["name"], r["tbl_name"]) for r in st.q("SELECT name, tbl_name FROM sqlite_master WHERE type='index' AND name LIKE 'ix_trades%' ORDER BY name")]
    old = st.q("SELECT name FROM sqlite_master WHERE name='trades_old'")
    print(tag, "->", len(rows), "filas", rows, "| índices", idx, "| trades_old", bool(old))
    return st

# 1. fresh old DB, with two rows that differ only by a NULL column (UNIQUE treats NULLs as distinct; `IS` in the resume query does not)
db = sqlite3.connect(str(TMP / "1.sqlite")); db.executescript(OLD); db.commit(); db.close()
st = show("1. base vieja entera (4 filas, dos con in_px NULL)", TMP / "1.sqlite"); st and st.close()

# 2. cut between RENAME and the new CREATE (trades does not exist)
db = sqlite3.connect(str(TMP / "2.sqlite")); db.executescript(OLD); db.execute("ALTER TABLE trades RENAME TO trades_old"); db.commit(); db.close()
st = show("2. corte tras el RENAME (sin tabla trades)", TMP / "2.sqlite"); st and st.close()

# 3. cut after RENAME+SCHEMA, the OLD code kept running (its INDEXES ran: ix_trades_day stayed on trades_old), new rows with the same ids, one twin by content from telemetry and one twin from CSV
db = sqlite3.connect(str(TMP / "3.sqlite")); db.executescript(OLD); db.execute("ALTER TABLE trades RENAME TO trades_old"); db.executescript(S.SCHEMA); db.executescript(S.INDEXES)
db.execute("INSERT INTO trades (id, account, sig, dir, qty, in_px, out_px, pnl, comm, in_et, out_et, day, exit_name, source, src, pos, dup) VALUES "
           "(1,'SIM-1','MOM11',1,1,21600,21610,18.1,1.9,'2026-12-11 11:00:00','2026-12-11 11:30:00','2026-12-11','x','telemetry','t:SIM-1_20261211.jsonl',0,0),"
           "(2,'SIM-1','ORB60',1,1,21500.25,21520.25,38.1,1.9,'2026-12-09 10:05:00','2026-12-09 10:40:00','2026-12-09','Profit target','telemetry','t:SIM-1_20261209.jsonl',5,0),"
           "(7,'Sim101','VW13',-1,2,21510,21525,-63.8,3.8,'2026-12-10 13:05:00','2026-12-10 13:20:00','2026-12-10','Stop loss','csv',NULL,NULL,0)")
db.commit(); db.close()
st = show("3. corte + panel viejo siguió (gemelas por contenido)", TMP / "3.sqlite")
if st:
    print("   sqlite_sequence:", st.q("SELECT * FROM sqlite_sequence WHERE name='trades'"), "| reabrir no cambia nada:", end=" ")
    st.close(); st = Store(TMP / "3.sqlite"); print(st.q("SELECT COUNT(*) AS n FROM trades")[0]["n"]); st.close()

# 4. the same trade twice in the NEW table (two real identical ones from telemetry) + once in trades_old
db = sqlite3.connect(str(TMP / "4.sqlite")); db.executescript(OLD); db.execute("ALTER TABLE trades RENAME TO trades_old"); db.executescript(S.SCHEMA)
db.execute("DELETE FROM trades_old WHERE in_px IS NULL")
db.commit(); db.close()
st = show("4. corte limpio sin NULL", TMP / "4.sqlite"); st and st.close()

# 5. a crash INSIDE the resume transaction (simulated: kill after the first INSERT) leaves everything as it was
db = sqlite3.connect(str(TMP / "5.sqlite")); db.executescript(OLD); db.execute("DELETE FROM trades WHERE in_px IS NULL"); db.execute("ALTER TABLE trades RENAME TO trades_old"); db.executescript(S.SCHEMA); db.commit(); db.close()
real = sqlite3.Connection.execute
class Boom(Exception): pass
import unittest.mock as mock
n = {"i": 0}
orig_connect = sqlite3.connect
class Conn(sqlite3.Connection):
    def execute(self, sql, *a):
        if sql.startswith("DROP TABLE trades_old"):
            raise Boom("corte antes del DROP")
        return super().execute(sql, *a)
with mock.patch.object(S.sqlite3, "connect", lambda *a, **k: orig_connect(*a, factory=Conn, **k)):
    try:
        Store(TMP / "5.sqlite")
    except Boom as e:
        print("5. corte simulado:", e)
db = sqlite3.connect(str(TMP / "5.sqlite")); print("   tras el corte: trades", db.execute("SELECT COUNT(*) FROM trades").fetchone()[0], "| trades_old", db.execute("SELECT COUNT(*) FROM trades_old").fetchone()[0]); db.close()
st = show("   reanudado", TMP / "5.sqlite"); st and st.close()
done()
