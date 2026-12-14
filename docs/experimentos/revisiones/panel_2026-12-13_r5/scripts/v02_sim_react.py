"""Chequeo 14 nuevo (límite que baja al reactivar) sobre lo que escribe NQMaster en una cuenta Sim sin ciclo simulado:
PropGoLive (NQMaster.cs) arranca en cada activación una cuenta simulada nueva (propPeak = StartBalance, saldo = StartBalance),
así que el límite vuelve a StartBalance - drawdown aunque nadie haya perdido nada."""
import subprocess, sys
from r5util import Env, line, STATE, START, WT
S = {**STATE, "sim": True, "mode": "Eval", "start": 25000, "dd": 1000}
e = Env("V14sim")
e.write([line("2026-12-08T14:00:00Z", "start", **START), line("2026-12-08T14:00:01Z", "state", **{**S, "eq": 25000.0, "thr": 24000.0, "peak": 25000.0}),
         line("2026-12-08T20:00:01Z", "state", **{**S, "eq": 25400.0, "thr": 24000.0, "peak": 25000.0})], name="SIM-1_20261208.jsonl")
e.write([line("2026-12-08T23:05:01Z", "state", **{**S, "eq": 25400.0, "thr": 24400.0, "peak": 25400.0})], name="SIM-1_20261208.jsonl")   # 18:05 ET: sesión nueva, el límite sube
e.write([line("2026-12-09T14:00:00Z", "start", **START), line("2026-12-09T14:00:01Z", "state", **{**S, "eq": 25000.0, "thr": 24000.0, "peak": 25000.0})],
        name="SIM-1_20261209.jsonl")                                                                                                        # reactivada al otro día: cuenta simulada nueva
r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "nqpanel", "verificar", str(e.nt), "--dias", "0"], cwd=WT, capture_output=True, text=True)
print("\n".join(l for l in r.stdout.splitlines() if "Límite" in l or "reseteaste" in l or "Resultado" in l))
