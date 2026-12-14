"""C: con la base tomada por otro programa (el caso para el que existe ingesta_parada), ¿cuánto tarda la vista (/api/state = build_overview)
en salir, y trae el aviso?"""
from h import *
import time, threading, sqlite3
from nqpanel.app import Worker
st = store()
write([line("2026-12-09T15:00:00Z", "state", **STATE)])
w = Worker(st, every_s=3.0); w.start(); time.sleep(1.0)
print("fotos antes del bloqueo:", st.q("SELECT COUNT(*) n FROM state")[0]["n"], flush=True)
other = sqlite3.connect(str(st.path), timeout=1); other.execute("BEGIN IMMEDIATE"); other.execute("INSERT INTO settings (key,value) VALUES ('x','1')")
write([line("2026-12-09T15:05:00Z", "state", **STATE)], mode="a")
t0 = time.time()
print("base tomada por otra conexión (BEGIN IMMEDIATE) en t=0", flush=True)
while time.time() - t0 < 170:
    a = time.time()
    try:
        al = [x["code"] for x in OV.build_overview(st)["alerts"] if x["code"].startswith("ingest")]
    except Exception as e:
        al = f"EXC {type(e).__name__}: {e}"
    b = time.time()
    print(f"  t={a - t0:6.1f}s  la vista tardó {b - a:6.2f}s  avisos de ingesta: {al}  health: streak={w.health['streak']}", flush=True)
    time.sleep(2.0)
other.rollback(); other.close()
time.sleep(4)
print("base liberada:", [x["code"] for x in OV.build_overview(st)["alerts"] if x["code"].startswith("ingest")], "fotos:", st.q("SELECT COUNT(*) n FROM state")[0]["n"])
w.stop(); done()
