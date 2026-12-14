"""Lo que escribe la telemetría r4 con una salida sobrellenada en tiempo real (la operación inversa sale real, con sig = nombre de la salida),
pasado por el verificador."""
import subprocess, sys
from r5util import Env, line, STATE, START, TRADE, WT
H1 = {**STATE, "pos": 1, "spos": 1}
e = Env("V3")
e.write([line("2026-12-08T12:00:00Z", "start", **START), line("2026-12-08T12:00:01Z", "state", **STATE), line("2026-12-08T15:00:01Z", "state", **STATE),
         line("2026-12-08T15:05:00Z", "fill", sig="ORB60", dir=1, qty=1, px=21500.25, hist=False), line("2026-12-08T15:05:30Z", "state", **H1),
         line("2026-12-08T15:30:00Z", "exit", sig="ORB60", name="Profit target", qty=1, px=21520.25),
         line("2026-12-08T15:30:00Z", "warn", id="nqm_overfill", msg="NQMaster | OVERFILL ORB60: Stop loss x1 with 0 lots open"),
         line("2026-12-08T15:30:00Z", "exit", sig="ORB60", name="Stop loss", qty=1, px=21519.25),
         line("2026-12-08T15:30:30Z", "state", **{**STATE, "pos": -1, "spos": -1}),
         line("2026-12-08T15:31:00Z", "trade", **{**TRADE, "out_et": "2026-12-08 10:30:00"}),
         line("2026-12-08T15:31:00Z", "trade", **{**TRADE, "sig": "Stop loss", "dir": -1, "in_px": 21519.25, "out_px": 21521.25, "pnl": -11.9,
                                                    "in_et": "2026-12-08 10:30:00", "out_et": "2026-12-08 10:31:00", "exit": "Buy to cover"}),
         line("2026-12-08T15:31:01Z", "state", **{**STATE, "eq": 25300.5 + 38.1 - 11.9}), line("2026-12-08T15:36:01Z", "state", **{**STATE, "eq": 25300.5 + 38.1 - 11.9})])
r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "nqpanel", "verificar", str(e.nt), "--dias", "0"], cwd=WT, capture_output=True, text=True)
print("\n".join(l for l in r.stdout.splitlines() if l.strip().startswith("[") or "Resultado" in l))
