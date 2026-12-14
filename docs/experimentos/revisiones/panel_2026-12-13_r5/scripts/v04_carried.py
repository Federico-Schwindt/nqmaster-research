"""Chequeo 7 (reinicio por activación, r4): una entrada REAL que queda abierta al desactivar; al reactivar la posición vuelve del historial
y cierra virtual; la cuenta queda plana al mismo tiempo (la cerró su stop en el bróker o Federico a mano). El resultado real de esa
posición no está en ninguna línea trade. ¿Algún chequeo lo dice?"""
import subprocess, sys
from r5util import Env, line, STATE, START, TRADE, WT
H1 = {**STATE, "pos": 1, "spos": 1}
e = Env("V4")
e.write([line("2026-12-08T15:00:00Z", "start", **START), line("2026-12-08T15:00:01Z", "state", **STATE),
         line("2026-12-08T16:00:05Z", "fill", sig="MOM11", dir=1, qty=1, px=21500.25, hist=False), line("2026-12-08T16:00:30Z", "state", **H1),
         line("2026-12-08T16:05:30Z", "state", **H1),
         line("2026-12-08T16:12:00Z", "start", **START), line("2026-12-08T16:12:01Z", "state", **H1), line("2026-12-08T16:13:01Z", "state", **H1),
         line("2026-12-08T16:40:00Z", "exit", sig="MOM11", name="Profit target", qty=1, px=21540.25),
         line("2026-12-08T16:41:00Z", "trade", **{**TRADE, "sig": "MOM11", "in_et": "2026-12-08 11:00:00", "out_et": "2026-12-08 11:40:00", "hist": True}),
         line("2026-12-08T16:41:01Z", "state", **STATE), line("2026-12-08T16:46:01Z", "state", **STATE)])
r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "nqpanel", "verificar", str(e.nt), "--dias", "0"], cwd=WT, capture_output=True, text=True)
print("\n".join(l for l in r.stdout.splitlines() if any(k in l for k in ("Entradas y cierres", "Marca de lo virtual", "Posición", "Resultado"))))
