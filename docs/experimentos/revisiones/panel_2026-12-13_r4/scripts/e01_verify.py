"""E: falsos PASA / falsos FALLA del verificador, con archivos armados a mano. Cada caso corre `python3 -m nqpanel verificar <carpeta> --dias 0`."""
import os, subprocess, sys, tempfile, shutil
from pathlib import Path
from vgen import Inst, dump
SNAP = os.environ.get("R4_SNAP", "/tmp/claude-0/s/213661026531/scratchpad/rev4/snap")
BASE = Path(tempfile.mkdtemp(prefix="r4v_", dir="/tmp/claude-0/s/213661026531/scratchpad/rev4"))
D = "2026-12-08"
def run(name, *insts, want=""):
    nt = BASE / name; dump(nt, *insts)
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "nqpanel", "verificar", str(nt), "--dias", "0"], cwd=SNAP, capture_output=True, text=True)
    keep = [l for l in (r.stdout + r.stderr).split("\n") if l.strip().startswith(("[FALLA", "[AVISO", "Resultado", "Traceback", "ValueError", "TypeError")) or "Marca de lo virtual" in l or "Saldo contra" in l or "Hora de Nueva" in l or "Límite de" in l or "Entradas y cierres" in l]
    print(f"\n=== {name}  (sale con {r.returncode})  {want}")
    for l in keep: print("   ", l.strip()[:230])
    return r

# S0: sesión sana de referencia
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 11:00:00")
a.fill(f"{D} 11:00:05", "MOM11"); a.beats(f"{D} 11:00:06", f"{D} 11:30:00"); a.close(f"{D} 11:30:10", "MOM11", f"{D} 11:00:05", 38.1)
a.beats(f"{D} 11:30:11", f"{D} 13:00:00")
run("S0_sana", a, want="esperado: sin fallas")

# S1: la receta de la guía: entra real, se deshabilita con la posición abierta, se vuelve a habilitar (posición del historial, virtual), cierra virtual
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 11:00:00")
a.fill(f"{D} 11:00:05", "MOM11"); a.beats(f"{D} 11:00:06", f"{D} 11:10:00")
# 11:10 deshabilitada (el usuario cierra la posición de la cuenta a mano); 11:12 habilitada otra vez: la estrategia trae MOM11 del historial
a.pos, a.spos = 0, 1; a.start_ev(f"{D} 11:12:00"); a.beats(f"{D} 11:12:00", f"{D} 11:30:00")
a.close(f"{D} 11:30:10", "MOM11", f"{D} 11:00:00", 38.1, hist=True); a.beats(f"{D} 11:30:11", f"{D} 13:00:00")
run("S1_reinicio_con_posicion", a, want="esperado: AVISO de posición virtual, ninguna FALLA (la marca está bien)")

# S2: dos instancias en la misma cuenta; A tiene una operación real abierta cuando se activa B
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 10:05:00"); a.fill(f"{D} 10:05:05", "ORB60"); a.beats(f"{D} 10:05:06", f"{D} 10:40:00")
a.close(f"{D} 10:40:10", "ORB60", f"{D} 10:05:05", 38.1); a.beats(f"{D} 10:40:11", f"{D} 12:00:00")
b = Inst(); b.pos = 1; b.start_ev(f"{D} 10:20:00"); b.beats(f"{D} 10:20:00", f"{D} 10:40:00"); b.pos = 0; b.eq += 38.1; b.beats(f"{D} 10:40:20", f"{D} 12:00:00")
run("S2_dos_instancias", a, b, want="esperado: sin FALLA de marca (la operación de A es real y está bien marcada)")

# S3: el stop se ejecuta en el exchange con NinjaTrader desconectado; al reconectar (40 min después) llega la ejecución con su hora real
a = Inst(sim=False, acct="LFE-1"); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 11:00:00"); a.fill(f"{D} 11:00:05", "MOM11"); a.beats(f"{D} 11:00:06", f"{D} 11:05:00")
a.close(f"{D} 11:06:10", "MOM11", f"{D} 11:00:05", -52.4, write_at=f"{D} 11:46:02"); a.beats(f"{D} 11:46:02", f"{D} 13:00:00")
a.fill(f"{D} 13:00:05", "VW13"); a.beats(f"{D} 13:00:06", f"{D} 13:20:00"); a.close(f"{D} 13:20:10", "VW13", f"{D} 13:00:05", 30.0); a.beats(f"{D} 13:20:11", f"{D} 14:00:00")
run("S3_ejecucion_tardia", a, want="esperado: a lo sumo AVISO (1 de 2 operaciones, la zona horaria está bien)")

# S4: FALSO PASA. Posición del historial (virtual); queda plana 10:10; una orden que ya estaba puesta se ejecuta 10:12:10 y cierra 10:13:40.
# Supuesto: NinjaTrader la deja virtual (cuenta plana) y la telemetría la marca real.
a = Inst(); a.pos, a.spos = 0, 1; a.start_ev(f"{D} 09:30:00"); a.beats(f"{D} 09:30:00", f"{D} 10:10:00")
a.close(f"{D} 10:10:10", "ORB60", f"{D} 09:20:00", 20.0, hist=True); a.beats(f"{D} 10:10:11", f"{D} 10:12:00")
a.fill(f"{D} 10:12:10", "VOLB", hist=False, pos=0, spos=1); a.beats(f"{D} 10:12:11", f"{D} 10:13:30")
a.close(f"{D} 10:13:40", "VOLB", f"{D} 10:12:10", 55.0); a.beats(f"{D} 10:13:41", f"{D} 11:00:00")
run("S4_virtual_corta_contada_real", a, want="defecto sembrado: VOLB (90 s) contada como real con la cuenta plana -> debería ser FALLA o S/D")

# S5: nqm_startbeh de AYER tapa una operación de HOY marcada virtual con la estrategia ya plana
a = Inst(); a.warn("2026-12-07 10:00:00", "nqm_startbeh", "NQMaster | WARNING: Start behavior is ImmediatelySubmit"); a.start_ev("2026-12-07 10:00:01"); a.beats("2026-12-07 10:00:02", "2026-12-07 10:30:00")
a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 11:00:00"); a.fill(f"{D} 11:00:05", "MOM11", hist=True, pos=1, spos=1); a.beats(f"{D} 11:00:06", f"{D} 11:30:00")
a.close(f"{D} 11:30:10", "MOM11", f"{D} 11:00:05", 38.1, hist=True); a.beats(f"{D} 11:30:11", f"{D} 12:00:00")
run("S5_startbeh_viejo_tapa_falla", a, want="defecto sembrado: operación de hoy marcada virtual 2 h después de quedar plana -> debería ser FALLA")
b = Inst(); b.start_ev(f"{D} 09:00:00"); b.beats(f"{D} 09:00:00", f"{D} 11:00:00"); b.fill(f"{D} 11:00:05", "MOM11", hist=True, pos=1, spos=1); b.beats(f"{D} 11:00:06", f"{D} 11:30:00")
b.close(f"{D} 11:30:10", "MOM11", f"{D} 11:00:05", 38.1, hist=True); b.beats(f"{D} 11:30:11", f"{D} 12:00:00")
run("S5b_lo_mismo_sin_el_aviso_viejo", b, want="control: la misma sesión sin el aviso de ayer")

# S6: FALSO PASA. Cuenta real, una operación de 1 MNQ, comisión $1,00 (Lucid): el resultado informado NO trae la comisión y el efectivo sí
a = Inst(sim=False, acct="LFE-2"); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 11:00:00"); a.fill(f"{D} 11:00:05", "MOM11"); a.beats(f"{D} 11:00:06", f"{D} 11:30:00")
a.close(f"{D} 11:30:10", "MOM11", f"{D} 11:00:05", 38.0, comm=1.0, cash=37.0); a.beats(f"{D} 11:30:11", f"{D} 13:00:00")
run("S6_comision_no_descontada_1_operacion", a, want="defecto sembrado: el P&L informado no descuenta la comisión -> debería ser FALLA")

# S8: FALSO PASA. El límite de pérdida baja 800 al reactivar la estrategia (archivo de estado perdido / PropPeakOverride mal cargado)
a = Inst(sim=False, acct="LFE-3", eq=25300.0, peak=25800.0); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 10:00:00")
a.peak = 25000.0; a.start_ev(f"{D} 10:05:00"); a.beats(f"{D} 10:05:00", f"{D} 11:00:00")
run("S8_limite_baja_al_reactivar", a, want="defecto sembrado: thr 24.800 -> 24.000 con el mismo saldo -> debería avisar")

# S9: una foto con pos no entera (archivo dañado)
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 09:20:00")
import json
a.lines = [(u, n, (json.dumps({**json.loads(s), "pos": 1.5}) if '"ev":"state"' in s else s)) for u, n, s in a.lines]
run("S9_pos_no_entera", a, want="esperado: FALLA de tipos, no un traceback")
print("\ncarpeta de los casos:", BASE)
