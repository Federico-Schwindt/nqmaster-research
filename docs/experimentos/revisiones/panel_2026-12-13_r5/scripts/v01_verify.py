"""Verificador (nqpanel/verify.py): chequeos 9 y 14 cambiados en la r4. Corre `python -m nqpanel verificar` sobre carpetas sintéticas."""
import subprocess, sys
from r5util import Env, line, STATE, START, TRADE, WT
def run(e, title):
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "nqpanel", "verificar", str(e.nt), "--dias", "0"], cwd=WT, capture_output=True, text=True)
    keep = [l for l in r.stdout.splitlines() if any(k in l for k in ("Límite de pérdida", "Marca de lo virtual", "Resultado", "Entradas y cierres", "Saldo contra"))]
    print(f"== {title} (sale con {r.returncode})"); print("\n".join(keep)); print(r.stderr[-400:] if r.returncode not in (0, 1) else "", end="")

PS = {**STATE, "sim": False}
# V14a: en la primera activación el saldo con lo abierto quedó por debajo del límite; al reactivar el límite bajó. ¿Se ve lo primero?
e = Env("V14a")
e.write([line("2026-12-08T14:00:00Z", "start", **{**START, "sim": False}), line("2026-12-08T14:00:01Z", "state", **PS),
         line("2026-12-08T15:00:01Z", "state", **{**PS, "pos": 1, "spos": 1, "eq": 24500.0, "un": -150.0}),
         line("2026-12-08T15:05:01Z", "state", **{**PS, "eq": 24420.0}),
         line("2026-12-08T16:00:00Z", "start", **{**START, "sim": False}), line("2026-12-08T16:00:01Z", "state", **{**PS, "eq": 24420.0, "thr": 23600.0})])
run(e, "V14a: saldo bajo el límite en la 1ª activación + límite que baja al reactivar")
e = Env("V14b")
e.write([line("2026-12-08T14:00:00Z", "start", **{**START, "sim": False}), line("2026-12-08T14:00:01Z", "state", **PS),
         line("2026-12-08T15:00:01Z", "state", **{**PS, "pos": 1, "spos": 1, "eq": 24500.0, "un": -150.0}),
         line("2026-12-08T15:05:01Z", "state", **{**PS, "eq": 24420.0})])
run(e, "V14b: lo mismo sin la reactivación")

# V9: Immediately submit con una posición del historial que la cuenta SÍ tenía: su cierre va a la cuenta (plata real) y sale hist:true.
#     ¿El aviso cuenta esa operación entre las «que pudieron ir a la cuenta»?
e = Env("V9")
e.write([line("2026-12-08T15:00:00Z", "warn", id="nqm_startbeh", msg="NQMaster | WARNING: Start behavior is ImmediatelySubmit"),
         line("2026-12-08T15:00:00Z", "start", **{**START, "sim": False}), line("2026-12-08T15:00:01Z", "state", **{**PS, "pos": 1, "spos": 1}),
         line("2026-12-08T15:20:00Z", "exit", sig="ORB60", name="Profit target", qty=1, px=21520.25),
         line("2026-12-08T15:21:00Z", "trade", **{**TRADE, "in_et": "2026-12-08 09:45:00", "out_et": "2026-12-08 10:20:00", "hist": True}),
         line("2026-12-08T15:21:01Z", "state", **{**PS, "eq": 25338.6})])
run(e, "V9: Immediately submit, posición del historial cerrada en la cuenta")
