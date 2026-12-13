"""Plan del día (nqpanel/dayplan.py, estado por cantidades de la r4): fixtures que buscan estados falsos.
Martes 8-dic-2026 (ni FOMC ni CPI); ET = UTC-5."""
from r5util import Env, line, STATE, START, TRADE, beats, WT
print("copia:", WT)
H1 = {**STATE, "pos": 1, "spos": 1}
H2 = {**STATE, "pos": 2, "spos": 2}
FLAT = dict(STATE)

# D-a: entrada real; se reactiva con la posición abierta (la cuenta la sigue teniendo); la posición vuelve del historial y cierra VIRTUAL.
#      NQMaster escribe el evento exit también para una salida virtual (el exit no lleva hist). La cuenta queda con 1, la estrategia plana.
e = Env("Da")
e.write([line("2026-12-08T12:00:00Z", "start", **START), *beats(h0=12 * 60, h1=15 * 60 + 55),
         line("2026-12-08T16:00:05Z", "fill", sig="MOM11", dir=1, qty=1, px=21500.25, hist=False), line("2026-12-08T16:00:30Z", "state", **H1),
         line("2026-12-08T16:12:00Z", "start", **START), line("2026-12-08T16:12:01Z", "state", **H1),
         line("2026-12-08T16:40:00Z", "exit", sig="MOM11", name="Profit target", qty=1, px=21540.25),
         line("2026-12-08T16:41:00Z", "trade", **{**TRADE, "sig": "MOM11", "in_et": "2026-12-08 11:00:00", "out_et": "2026-12-08 11:40:00", "hist": True}),
         line("2026-12-08T16:41:01Z", "state", **{**STATE, "pos": 1, "spos": 0})])
e.scan()
print("D-a 11:40:30 ET", e.status("2026-12-08T16:40:30Z", "MOM11"))
print("D-a 11:43 ET  ", e.status("2026-12-08T16:43:00Z", "MOM11"))

# D-b: VOLB sale por stop y vuelve a entrar ANTES de que llegue la línea trade de la primera vuelta (la línea se escribe al cierre de la barra)
e = Env("Db")
e.write([line("2026-12-08T12:00:00Z", "start", **START), *beats(h0=12 * 60, h1=15 * 60),
         line("2026-12-08T15:05:00Z", "fill", sig="VOLB", dir=1, qty=1, px=21500.25, hist=False), line("2026-12-08T15:05:30Z", "state", **H1),
         line("2026-12-08T15:20:10Z", "exit", sig="VOLB", name="Stop loss", qty=1, px=21480.25),
         line("2026-12-08T15:20:40Z", "fill", sig="VOLB", dir=1, qty=1, px=21490.25, hist=False),
         line("2026-12-08T15:21:00Z", "trade", **{**TRADE, "sig": "VOLB", "pnl": -41.9, "in_et": "2026-12-08 10:05:00", "out_et": "2026-12-08 10:20:10"}),
         line("2026-12-08T15:21:00Z", "state", **H1)])
e.scan()
print("D-b 10:22 ET (segunda vuelta abierta, pos 1)", e.status("2026-12-08T15:22:00Z", "VOLB"))

# D-c: la línea trade llega antes que la exit en el mismo segundo (Playback: OnExecutionUpdate en medio de OnBarUpdate, ayuda de NT)
e = Env("Dc")
e.write([line("2026-12-08T12:00:00Z", "start", **START), *beats(h0=12 * 60, h1=15 * 60),
         line("2026-12-08T15:05:00Z", "fill", sig="ORB60", dir=1, qty=2, px=21500.25, hist=False), line("2026-12-08T15:05:30Z", "state", **H2),
         line("2026-12-08T15:40:00Z", "trade", **TRADE), line("2026-12-08T15:40:00Z", "exit", sig="ORB60", name="Profit target", qty=1, px=21520.25),
         line("2026-12-08T15:40:01Z", "state", **H1)])
e.scan()
print("D-c 10:41 ET (queda 1 abierto)", e.status("2026-12-08T15:41:00Z", "ORB60"))

# D-d: salida y la barra siguiente tarda más de 60 s (madrugada sin ticks): ni foto plana ni línea trade todavía
e = Env("Dd")
e.write([line("2026-12-08T07:30:00Z", "start", **START), *beats(h0=7 * 60 + 30, h1=8 * 60 + 5),
         line("2026-12-08T08:10:00Z", "fill", sig="LON", dir=1, qty=1, px=21500.25, hist=False), line("2026-12-08T08:10:30Z", "state", **H1),
         line("2026-12-08T08:20:00Z", "exit", sig="LON", name="Profit target", qty=1, px=21520.25)])
e.scan()
print("D-d 03:20:50 ET", e.status("2026-12-08T08:20:50Z", "LON"))
print("D-d 03:21:10 ET", e.status("2026-12-08T08:21:10Z", "LON"))

# D-e: salida sobrellenada en tiempo real (r4: esa operación ahora sale real, con sig = nombre de la salida)
e = Env("De")
e.write([line("2026-12-08T12:00:00Z", "start", **START), *beats(h0=12 * 60, h1=15 * 60),
         line("2026-12-08T15:05:00Z", "fill", sig="ORB60", dir=1, qty=1, px=21500.25, hist=False), line("2026-12-08T15:05:30Z", "state", **H1),
         line("2026-12-08T15:30:00Z", "exit", sig="ORB60", name="Profit target", qty=1, px=21520.25),
         line("2026-12-08T15:30:00Z", "warn", id="nqm_overfill", msg="NQMaster | OVERFILL ORB60: Stop loss x1 with 0 lots open"),
         line("2026-12-08T15:30:00Z", "exit", sig="ORB60", name="Stop loss", qty=1, px=21519.25),
         line("2026-12-08T15:30:30Z", "state", **{**STATE, "pos": -1, "spos": -1}),
         line("2026-12-08T15:31:00Z", "trade", **{**TRADE, "out_et": "2026-12-08 10:30:00"}),
         line("2026-12-08T15:31:00Z", "trade", **{**TRADE, "sig": "Stop loss", "dir": -1, "in_px": 21519.25, "out_px": 21521.25, "pnl": -11.9,
                                                    "in_et": "2026-12-08 10:30:00", "out_et": "2026-12-08 10:31:00", "exit": "Buy to cover"}),
         line("2026-12-08T15:31:01Z", "state", **FLAT)])
e.scan()
print("D-e 10:32 ET", e.status("2026-12-08T15:32:00Z", "ORB60"))
