"""A write that fails OUTSIDE a batch (store.x / store.set / store.beat) leaves the connection inside an open transaction: nobody rolls it back."""
import sqlite3, time
from _h import *
from nqpanel import app as APP

st = store()
st._db.execute("PRAGMA busy_timeout=300")           # the panel waits 30 s; shortened so the script ends
write([line("2026-12-09T07:30:01Z", "state", **STATE)])
I.scan(st, NT)
print("inicio: in_transaction =", st._db.in_transaction, "| state rows =", st.q("SELECT COUNT(*) AS n FROM state")[0]["n"])

other = sqlite3.connect(str(st.path))               # "otro programa con la base abierta" (o el propio panel abierto dos veces)
other.execute("BEGIN IMMEDIATE"); other.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('otro','1')")
(NT / "pause_trading.txt").write_text("x")
try:
    OV.build_overview(st)                            # GET /api/state with the pause file present -> store.set("pause_seen_ts")
except sqlite3.OperationalError as e:
    print("GET /api/state con pausa y base tomada ->", type(e).__name__, e, "| in_transaction =", st._db.in_transaction)
other.commit(); other.close()                        # the other program finishes and lets go
print("el otro programa terminó y soltó la base")

write([line("2026-12-09T15:40:01Z", "trade", **TRADE), line("2026-12-09T15:40:02Z", "state", **{**STATE, "eq": 25338.6})], mode="a")
for i in range(3):
    s = I.scan(st, NT) if True else None
    print(f"  pasada {i + 1}: errors={s['errors']} trades={s['trades']} last_error={s.get('last_error')} | in_transaction={st._db.in_transaction}")
    time.sleep(0.2)
try:
    ov = OV.build_overview(st); print("  /api/state: ok, trades vistos:", ov["totals"]["n"], "| alerta ingesta:", "ingesta" in {a["code"] for a in ov["alerts"]})
except Exception as e:
    print("  /api/state ->", type(e).__name__, e)
chk = sqlite3.connect(str(st.path))
print("visto desde otra conexión: trades =", chk.execute("SELECT COUNT(*) FROM trades").fetchone()[0], "| heartbeat ingest =", chk.execute("SELECT info FROM heartbeat WHERE component='ingest'").fetchone()[0][:120])
chk.close()
done()
