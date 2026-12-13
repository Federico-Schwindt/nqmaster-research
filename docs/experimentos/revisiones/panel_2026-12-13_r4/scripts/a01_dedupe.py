"""A: ¿el dedupe nuevo descarta una operación o un evento legítimo, o cuenta algo que no existió?"""
from h import *
import shutil
T = dict(TRADE)
def fresh(name):
    for p in (NT / "nqmaster_telemetry").glob("*"):
        p.unlink()
    return store(name)
cnt = lambda st: (st.q("SELECT COUNT(*) n FROM trades")[0]["n"], st.q("SELECT COUNT(*) n FROM events WHERE src LIKE 't:%'")[0]["n"])
day = lambda acct="SIM-1", t="2026-12-09T15:40:02Z": [line("2026-12-09T15:05:05Z", "fill", acct, sig="ORB60", dir=1, qty=1, px=21500.25, hist=False),
       line("2026-12-09T15:40:00Z", "exit", acct, sig="ORB60", name="Profit target", qty=1, px=21520.25), line(t, "trade", acct, **T),
       line(t, "warn", acct, id="nqm_rej", msg="NQMaster | ORB60 REJECTED: x y"), line(t, "log", acct, msg="ORB60 filled @ 21500.25")]

print("1. cinco cuentas con la misma operación al mismo segundo (5 x 150K): esperado 5 operaciones, 25 eventos")
st = fresh("a1.sqlite")
for i in range(1, 6): write(day(f"LFE-{i}"), f"LFE-{i}_20261209.jsonl")
print("   ", I.scan(st, NT)["trades"], cnt(st))

print("2. dos instancias en la misma cuenta escriben la misma operación y los mismos eventos en el mismo archivo: esperado 2 y 10")
st = fresh("a2.sqlite"); write(day() + day()); print("   ", I.scan(st, NT)["trades"], cnt(st))

print("3. copia con nombre válido, leída ANTES que el original ('A...' ordena antes) y después: esperado 1 y 5 en los dos casos")
for copy in ("AAA_SIM-1_20261209.jsonl", "SIM-1_20261209_20261209.jsonl"):
    st = fresh(f"a3{copy[0]}.sqlite"); write(day()); shutil.copy(tele(), tele(copy)); I.scan(st, NT)
    write(day(t="2026-12-09T16:40:02Z")[2:3], mode="a")       # el original sigue creciendo (otra línea de trade idéntica en contenido pero a otra hora: es otra operación real)
    I.scan(st, NT); print("   ", copy, cnt(st), "(esperado 2 operaciones: la del original más la nueva idéntica; 6 eventos)")

print("4. NinjaTrader reiniciado a medianoche (PC en UTC-3): eventos idénticos salvo la hora en dos archivos de la misma cuenta: esperado 0 descartes")
st = fresh("a4.sqlite")
write([line("2026-12-10T02:59:59Z", "log", msg="LIVE on MNQ 03-27 | profile Ultra | contracts 1 | prop Eval"), line("2026-12-10T02:59:59Z", "warn", id="nqm_startbeh", msg="x")], "SIM-1_20261209.jsonl")
write([line("2026-12-10T03:00:00Z", "log", msg="LIVE on MNQ 03-27 | profile Ultra | contracts 1 | prop Eval"), line("2026-12-10T03:00:00Z", "warn", id="nqm_startbeh", msg="x")], "SIM-1_20261210.jsonl")
I.scan(st, NT); print("   ", cnt(st), "(esperado 4 eventos)")

print("5. archivo reemplazado por uno más corto + copia: la operación no se pierde ni se duplica")
st = fresh("a5.sqlite"); write(day() + day("SIM-1", "2026-12-09T17:00:00Z")[3:]); I.scan(st, NT); shutil.copy(tele(), tele("SIM-1_20261209_20261209.jsonl")); I.scan(st, NT)
write(day()); I.scan(st, NT); I.scan(st, NT); print("   ", cnt(st), [r["src"] for r in st.q("SELECT src FROM trades")])

print("6. acct que no es texto: línea rota; acct null o vacío: cuenta 'acct'")
st = fresh("a6.sqlite"); write([json.dumps({"t": "2026-12-09T15:00:00Z", "ev": "trade", "acct": a, "bar": "x", **T}) for a in (0, [], False, 7.5, {"a": 1}, None, "")], "acct_20261209.jsonl")
s = I.scan(st, NT); print("    bad", s["bad"], "trades", s["trades"], [r["account"] for r in st.q("SELECT account FROM trades")])
done()
