"""The retry the commit promises ("el archivo no avanza ... y se reintenta, con aviso") never happens if the failure outlasts ONE pass:
Worker.tick() raises from its own except handler (store.beat on the same busy / full base) and Worker._run has no try -> the ingest thread ends."""
import sqlite3, threading, time
from _h import *
from nqpanel import app as APP

st = store()
st._db.execute("PRAGMA busy_timeout=200")            # the panel waits 30 s per write; shortened so the script ends
write([line("2026-12-09T07:30:01Z", "state", **STATE)])
w = APP.Worker(st, every_s=0.1)
threading.excepthook = lambda a: print("   [hilo %s] termina con %s: %s" % (a.thread.name, a.exc_type.__name__, a.exc_value))
w.start(); time.sleep(0.5)
print("1. arranque normal: hilo vivo =", w._thread.is_alive(), "| fotos =", st.q("SELECT COUNT(*) AS n FROM state")[0]["n"])

other = sqlite3.connect(str(st.path))                # otro programa con la base tomada (DB Browser con cambios sin guardar, un respaldo, o disco lleno: mismo camino)
other.execute("BEGIN IMMEDIATE"); other.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('otro','1')")
write([line("2026-12-09T15:40:01Z", "trade", **TRADE)], mode="a")
time.sleep(2.0)
print("2. base tomada durante 2 s (dos esperas de escritura): hilo vivo =", w._thread.is_alive())
other.rollback(); other.close()
time.sleep(1.0)
chk = sqlite3.connect(str(st.path))
print("3. base libre hace 1 s: hilo vivo =", w._thread.is_alive(), "| trades en la base =", chk.execute("SELECT COUNT(*) FROM trades").fetchone()[0],
      "| heartbeat ingest dice:", chk.execute("SELECT info FROM heartbeat WHERE component='ingest'").fetchone()[0][-60:])
ov = OV.build_overview(st, WED_10ET + 41 * 60_000)
print("4. avisos del panel:", sorted({a["code"] for a in ov["alerts"]}), "(no hay 'ingesta'; la operación de las 15:40 no entra nunca hasta reiniciar el panel)")
w._stop.set()

print("== cuenta fantasma con acct falso no-texto")
st2 = Store(TMP / "state" / "db2.sqlite")
write(['{"t":"2026-12-09T07:30:04Z","ev":"state","acct":0,"eq":1}', '{"t":"2026-12-09T07:30:05Z","ev":"state","acct":[],"eq":1}', '{"t":"2026-12-09T07:30:06Z","ev":"state","acct":false,"eq":1}'], name="X_20261209.jsonl")
tele().unlink(); s = I.scan(st2, NT)
print("   bad =", s["bad"], "| cuentas:", [a["account"] for a in st2.q("SELECT account FROM accounts")])

print("== nombre de pausa guardado inválido: pausar 'funciona' sobre el archivo de fábrica")
st2.set("pause_file", "pausa")                        # lo que tenía la estrategia: PauseFile = "pausa" (sin .txt), guardado por la versión anterior
s = ST.load(st2); r = I.set_pause(NT, True, "test", "", s["pause_file"])
print("   set_pause ->", r, "| archivos:", sorted(p.name for p in NT.iterdir() if p.is_file()), "| la estrategia mira:", "pausa", "->", (NT / "pausa").exists())
done()
