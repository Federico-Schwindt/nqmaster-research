"""D: estados falsos del plan del día."""
from h import *
from vgen import Inst, dump
import shutil
D = "2026-12-08"
at = lambda et: G.utc_ms_from_et(f"{D} {et}")
def plan(inst, now_et, sigs, extra=()):
    for p in (NT / "nqmaster_telemetry").glob("*"): p.unlink()
    st = Store(TMP / "state" / f"d{len(list((TMP / 'state').glob('*.sqlite')))}.sqlite") if (TMP / "state").exists() else store()
    dump(NT, inst, *extra); I.scan(st, NT)
    p = DP.build(st, now=at(now_et))
    a = OV.build_overview(st, at(now_et))["accounts"][0]
    return {r["sig"]: r["status"] for r in p["rows"] if r["sig"] in sigs}, [f["title"] for f in p["flags"] if f["level"] == "warn" or "virtual" in f["title"].lower()], (a["pos"], a["spos"]), p["traded"]

print("== D1. entra real MOM11 11:00:05; la estrategia se deshabilita 11:10 con la posición abierta (se cierra a mano); se habilita 11:12 y trae MOM11 del historial (virtual)")
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 11:00:00"); a.fill(f"{D} 11:00:05", "MOM11"); a.beats(f"{D} 11:00:06", f"{D} 11:10:00")
a.pos, a.spos = 0, 1; a.start_ev(f"{D} 11:12:00"); a.beats(f"{D} 11:12:00", f"{D} 11:30:00")
import copy; b = copy.deepcopy(a)
print("   11:20 (cuenta plana, la estrategia sigue la virtual):", *plan(a, "11:20:00", ("MOM11",)))
b.close(f"{D} 11:30:10", "MOM11", f"{D} 11:00:00", 38.1, hist=True); b.beats(f"{D} 11:30:11", f"{D} 12:30:00")
print("   12:30 (la virtual ya cerró):                         ", *plan(b, "12:30:00", ("MOM11",)))
print("   -> la entrada REAL de las 11:00 nunca tuvo cierre anotado; se esperaba «entró» y el aviso «Entradas de hoy sin cierre anotado»")

print("== D2. dos módulos abiertos a la vez; CRT11 cierra sin evento trade mientras MOM13 sigue abierto")
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 12:00:00"); a.fill(f"{D} 12:00:05", "CRT11"); a.beats(f"{D} 12:00:06", f"{D} 13:00:00")
a.fill(f"{D} 13:00:05", "MOM13"); a.beats(f"{D} 13:00:06", f"{D} 13:10:00"); a.pos = a.spos = 1; a.eq += 80; a.beats(f"{D} 13:10:30", f"{D} 13:40:00")
print("   13:40 (la cuenta tiene 1 contrato: el de MOM13):", *plan(a, "13:40:00", ("CRT11", "MOM13")))

print("== D3. entrada real 11:00:05 y una foto plana sellada 2 s después (leída antes del fill, escrita tarde); las fotos siguientes muestran la posición")
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 11:00:00")
a._emit(f"{D} 11:00:05", "fill", sig="MOM11", dir=1, qty=1, px=21500.25, hist=False); a.state(f"{D} 11:00:07", force=True)
a.pos = a.spos = 1; a.beats(f"{D} 11:01:00", f"{D} 11:20:00")
print("   11:20 (posición abierta en la cuenta):", *plan(a, "11:20:00", ("MOM11",)))

print("== D4. salida parcial: ORB60 entra con 2, el objetivo se ejecuta por 1 (un evento trade de 1 lote) y queda 1 abierto")
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 10:35:00"); a.fill(f"{D} 10:35:05", "ORB60", qty=2); a.beats(f"{D} 10:35:06", f"{D} 11:00:00")
a.close(f"{D} 11:00:10", "ORB60", f"{D} 10:35:05", 20.0, qty=1, pos=1, spos=1); a.beats(f"{D} 11:00:11", f"{D} 11:20:00")
print("   11:20 (queda 1 contrato abierto):", *plan(a, "11:20:00", ("ORB60",)))

print("== D5. virtual y después entrada real del mismo setup el mismo día (control: tiene que decir abierta y después operó)")
a = Inst(); a.pos, a.spos = 0, 1; a.start_ev(f"{D} 10:40:00"); a.beats(f"{D} 10:40:00", f"{D} 10:50:00"); a.close(f"{D} 10:50:10", "ORB60", f"{D} 10:35:00", 10.0, hist=True); a.beats(f"{D} 10:50:11", f"{D} 11:30:00")
a.fill(f"{D} 11:30:05", "ORB60"); a.beats(f"{D} 11:30:06", f"{D} 11:40:00")
print("   11:40:", *plan(a, "11:40:00", ("ORB60",)))
a.close(f"{D} 11:45:10", "ORB60", f"{D} 11:30:05", 30.0); a.beats(f"{D} 11:45:11", f"{D} 12:00:00")
print("   12:00:", *plan(a, "12:00:00", ("ORB60",)))
done()
