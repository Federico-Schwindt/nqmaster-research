"""File-level except + batch rollback: stalls, worker death, read path that writes."""
import sqlite3, threading, time, random, json
from _h import *
from nqpanel import app as APP

st = store()
st._db.execute("PRAGMA busy_timeout=300")          # the panel uses 30 s; shortened so the script ends

# ---------------------------------------------------------------- (a) fuzz: which exception types escape DATA_ERRORS from one line?
print("== (a) fuzz of _tele_line: exception types NOT in DATA_ERRORS (each would stall its file forever)")
vals = [None, True, False, 0, 1, -1, 1e308, -1e308, float("inf"), float("nan"), 10**30, 10**400, "", "x", "2026-12-09 10:05:00", "9999-12-31 23:59:59", "0001-01-01 00:00:00",
        [], [1], {}, {"a": 1}, "\ud800", "a\x00b", "1e999", "١٢٣", " 5 ", "2026-12-09T15:40:01Z", "9999-12-31T23:59:59Z", "0001-01-01T00:00:00Z", "1969-12-31T23:59:59Z"]
keys = ["t", "ev", "acct", "sig", "dir", "qty", "in_px", "out_px", "pnl", "comm", "in_et", "out_et", "exit", "hist", "px", "name", "msg", "eq", "un", "start", "thr", "peak",
        "day0", "best", "mode", "preset", "profile", "pos", "paused", "status", "target", "payout_at", "dd", "contracts", "sim", "spos", "qty", "q_mom1030", "q_cpi09", "instrument", "id"]
random.seed(7)
bad_types = {}
base = {"t": "2026-12-09T15:40:01Z", "acct": "SIM-1", **STATE, **TRADE}
n = 0
for ev in ("state", "trade", "fill", "exit", "start", "warn", "log", "otro"):
    for k in keys:
        for v in vals:
            o = dict(base, ev=ev); o[k] = v
            n += 1
            stats = {"files": 0, "events": 0, "trades": 0, "state": 0, "bad": 0}
            try:
                txt = json.dumps(o)
            except Exception:
                continue
            try:
                with st.batch():
                    try:
                        I._tele_line(st, "t:FUZZ_20261209.jsonl", n, txt, stats)
                    except I.DATA_ERRORS:
                        pass
            except Exception as e:
                bad_types.setdefault(type(e).__name__, []).append((ev, k, repr(v)[:30], str(e)[:60]))
print("   lines tried:", n, "| escaping types:", {k: (len(v), v[0]) for k, v in bad_types.items()} or "none")
# raw text lines too (not produced by json.dumps)
raw = ['{"t":"2026-12-09T15:40:01Z","ev":"trade","acct":"SIM-1","sig":"X","dir":1e400,"qty":1,"in_px":1,"out_px":2,"pnl":1,"in_et":"2026-12-09 10:05:00","out_et":"2026-12-09 10:40:00"}',
       '{"t":"2026-12-09T15:40:01Z","ev":"state","acct":"SIM-1","pos":1e400}', '{"t":"2026-12-09T15:40:01Z","ev":"state","acct":"SIM-1","eq":' + "9" * 5000 + '}',
       '{"t":"2026-12-09T15:40:01Z","ev":"x","acct":"\\ud800"}', '{"t":"2026-12-09T15:40:01Z","ev":"trade","acct":"SIM-1","sig":"X","dir":1,"qty":1,"in_px":1,"out_px":2,"pnl":1,"in_et":"2026-12-09 10:05:00","out_et":"2026-12-09 10:40:00","x":"\\udfff"}',
       '{"t":"2026-12-09T15:40:01Z","ev":"state","acct":"SIM-1","qty":' + "9" * 30 + '}', "[" * 100000, '{"t":"2026-12-09T15:40:01Z","ev":"log","acct":"SIM-1","msg":' + '{"a":' * 3000 + '1' + '}' * 3000 + '}']
write(raw, name="RAW_20261209.jsonl")
s = I.scan(st, NT); print("   raw odd lines: errors", s["errors"], "bad", s["bad"], "last_error", s.get("last_error"))
st.x("DELETE FROM trades"); st.x("DELETE FROM events"); st.x("DELETE FROM files"); st.x("DELETE FROM state"); st.x("DELETE FROM accounts")
tele("RAW_20261209.jsonl").unlink()

# ---------------------------------------------------------------- (b) database locked by another process: does the worker survive?
print("== (b) base tomada por otro proceso (BEGIN IMMEDIATE en otra conexión)")
write([line("2026-12-09T07:30:01Z", "state", **STATE), line("2026-12-09T15:40:01Z", "trade", **TRADE)])
other = sqlite3.connect(str(st.path)); other.execute("BEGIN IMMEDIATE"); other.execute("INSERT INTO settings (key, value) VALUES ('x','1')")
w = APP.Worker(st, every_s=0.05)
try:
    w.tick(); print("   tick() volvió sin excepción")
except Exception as e:
    print("   tick() LANZA:", type(e).__name__, e, "-> Worker._run no tiene try: el hilo de ingesta muere")
w2 = APP.Worker(st, every_s=0.05); w2.start(); time.sleep(2.5)
print("   hilo del worker vivo tras 2,5 s con la base tomada:", w2._thread.is_alive())
other.rollback(); time.sleep(0.5)
print("   base liberada; trades en la base 1 s después:", st.q("SELECT COUNT(*) AS n FROM trades")[0]["n"], "| heartbeat ingest:", st.q("SELECT info FROM heartbeat WHERE component='ingest'"))
w2.stop()

# ---------------------------------------------------------------- (c) read path that writes: /api/state while paused and the base is busy
print("== (c) build_overview con pausa puesta y la base tomada")
(NT / "pause_trading.txt").write_text("x")
other.execute("BEGIN IMMEDIATE"); other.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('x','1')")
t0 = time.time()
try:
    OV.build_overview(st); print("   ok")
except Exception as e:
    print("   build_overview LANZA tras %.1f s:" % (time.time() - t0), type(e).__name__, e)
(NT / "pause_trading.txt").unlink()
try:
    OV.build_overview(st); print("   sin pausa, misma base tomada: ok (solo lee)")
except Exception as e:
    print("   sin pausa LANZA:", type(e).__name__, e)
other.rollback(); other.close()

# ---------------------------------------------------------------- (d) dry run of the supervisor "no escribe"
print("== (d) run_once(dry=True) con pausa puesta")
(NT / "pause_trading.txt").write_text("x")
before = st.q("SELECT key, value FROM settings ORDER BY key")
SUP.run_once(st, dry=True)
after = st.q("SELECT key, value FROM settings ORDER BY key")
print("   settings antes:", [r["key"] for r in before], "| después:", [r["key"] for r in after])
(NT / "pause_trading.txt").unlink()
done()
