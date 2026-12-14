"""Deduplicación de operaciones entre archivos (_insert_trade, condición nueva de la r4)."""
import os
from r5util import Env, line, TRADE, WT
print("copia:", WT)
T = dict(TRADE)
def n(e): return e.store.q("SELECT COUNT(*) AS n FROM trades")[0]["n"], sorted({r["src"] for r in e.store.q("SELECT src FROM trades")})

# A1: dos llenados parciales idénticos (misma hora, mismo precio) = dos operaciones idénticas en el mismo archivo, y una copia con nombre válido
for order in ("original primero", "copia primero"):
    e = Env("A1" + order[0])
    L = [line("2026-12-08T15:40:01Z", "trade", **T), line("2026-12-08T15:40:01Z", "trade", **T)]
    copy = "SIM-1_20991231.jsonl" if order == "original primero" else "AAA_20261208.jsonl"      # el escaneo va en orden alfabético
    e.write(L, name="SIM-1_20261208.jsonl"); e.write(L, name=copy)
    e.scan(); e.scan()
    print(f"A1 gemelas + copia ({order}):", n(e), "esperado 2")

# A2: copia hecha antes de truncar el original; el original se reemplaza por uno sin esa línea y la copia se lee después
e = Env("A2")
e.write([line("2026-12-08T15:40:01Z", "trade", **T)], name="SIM-1_20261208.jsonl"); e.scan()
p = e.nt / "nqmaster_telemetry" / "SIM-1_20261208.jsonl"; p.write_text("")
e.scan()
e.write([line("2026-12-08T15:40:01Z", "trade", **T)], name="SIM-1_20991231.jsonl"); e.scan()
print("A2 original vaciado + copia leída después:", n(e), "esperado 1")

# A3: dos instancias, cierres a los dos lados de la medianoche local (el caso que arregla la r4)
e = Env("A3")
e.write([line("2026-12-09T02:59:59Z", "trade", **T)], name="SIM-1_20261208.jsonl")
e.write([line("2026-12-09T03:00:01Z", "trade", **T)], name="SIM-1_20261209.jsonl"); e.scan()
print("A3 dos instancias a los dos lados de la medianoche:", n(e), "esperado 2")

# A4: lo mismo, pero el archivo del día D se vació (lo borraron y NinjaTrader lo volvió a crear) ANTES de leer el de D+1.
#     Sus filas quedan como '#viejo' y la condición nueva las cuenta «a cualquier hora»
e = Env("A4")
e.write([line("2026-12-09T02:59:59Z", "trade", **T)], name="SIM-1_20261208.jsonl"); e.scan()
p = e.nt / "nqmaster_telemetry" / "SIM-1_20261208.jsonl"; p.write_text(line("2026-12-09T02:59:59Z", "log", msg="x") + "\n")
e.scan()
e.write([line("2026-12-09T03:00:01Z", "trade", **T)], name="SIM-1_20261209.jsonl"); e.scan()
print("A4 dos instancias + archivo D vaciado antes de leer D+1:", n(e), "esperado 2")
