"""C: falsos positivos / negativos de ingesta_parada."""
from h import *
import time, threading, sqlite3, os
from nqpanel.app import Worker
from nqpanel.store import now_ms
st = store()
codes = lambda: [(a["level"], a["code"], a["detail"][:95]) for a in OV.build_overview(st)["alerts"] if a["code"].startswith("ingest")]

print("== 1. suspensión de la PC: el reloj salta 8 h y la vista se pide antes de la próxima pasada")
w = Worker(st, every_s=3.0)
w.health.update(on=True, started=now_ms() - 9 * 3600_000, last_try=now_ms() - 8 * 3600_000, last_ok=now_ms() - 8 * 3600_000, streak=0)
print("   ", codes())
w.tick(); print("    después de la pasada siguiente:", codes())

print("== 2. un solo archivo que no se puede leer (acá: una carpeta con nombre de archivo de telemetría); el resto se lee bien")
write([line("2026-12-09T15:00:00Z", "state", **STATE)])
os.mkdir(tele("ROTO_20261201.jsonl"))
w2 = Worker(st, every_s=0.05); w2.health.update(on=True, started=now_ms() - 40_000)
for _ in range(3): w2.tick()
print("    fotos leídas del archivo sano:", st.q("SELECT COUNT(*) n FROM state")[0]["n"], "| health:", {k: w2.health[k] for k in ("streak", "error")})
w2.health["last_ok"] = 0   # nunca hubo una pasada sin errores desde el arranque (hace 40 s)
print("   ", codes())
os.rmdir(tele("ROTO_20261201.jsonl"))

print("== 3. carpeta de NinjaTrader inexistente con el hilo vivo")
os.environ["NQPANEL_NT_DIR"] = str(TMP / "no_existe")
w3 = Worker(st, every_s=0.05); w3.health.update(on=True); w3.tick()
print("    health:", {k: w3.health[k] for k in ("streak", "error")}, "| avisos:", [(a["level"], a["code"]) for a in OV.build_overview(st)["alerts"]])
os.environ["NQPANEL_NT_DIR"] = str(NT)
done()
