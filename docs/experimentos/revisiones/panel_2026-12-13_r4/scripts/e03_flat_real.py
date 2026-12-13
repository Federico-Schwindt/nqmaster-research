"""E (chequeo nuevo "cuenta plana" de Marca de lo virtual): dos instancias opuestas, operación de menos de 2 minutos, pos una foto tarde."""
import os, subprocess, sys, tempfile
from pathlib import Path
from vgen import Inst, dump
SNAP = "/tmp/claude-0/s/213661026531/scratchpad/rev4/snap"
BASE = Path(tempfile.mkdtemp(prefix="r4w_", dir="/tmp/claude-0/s/213661026531/scratchpad/rev4"))
D = "2026-12-08"
def run(name, *insts, want=""):
    nt = BASE / name; dump(nt, *insts)
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "nqpanel", "verificar", str(nt), "--dias", "0"], cwd=SNAP, capture_output=True, text=True)
    out = (r.stdout + r.stderr).split("\n")
    print(f"\n=== {name}  (sale con {r.returncode})  {want}")
    for l in out:
        if l.strip().startswith(("[FALLA", "[AVISO", "Traceback")) or "Marca de lo virtual" in l: print("   ", l.strip()[:260])

# W1: dos instancias reales en la MISMA cuenta con posiciones opuestas a la vez (A larga 10:05-10:40, B corta 10:06-10:39): la cuenta neta queda plana
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 10:05:00"); a.fill(f"{D} 10:05:05", "ORB60", pos=1); a.state(f"{D} 10:06:02")
a.pos = 0; a.beats(f"{D} 10:07:00", f"{D} 10:39:00"); a.pos = 1; a.state(f"{D} 10:40:02", force=True)
a.close(f"{D} 10:40:10", "ORB60", f"{D} 10:05:05", 38.1); a.beats(f"{D} 10:40:11", f"{D} 12:00:00")
b = Inst(); b.start_ev(f"{D} 09:00:10"); b.fill(f"{D} 10:06:05", "VOLB", d=-1, pos=0); b.beats(f"{D} 10:06:06", f"{D} 10:39:00")
b.close(f"{D} 10:39:10", "VOLB", f"{D} 10:06:05", -20.0, d=-1, pos=1, spos=0); b.eq = a.eq
run("W1_dos_instancias_opuestas", a, b, want="las dos son reales (están en Executions): ¿FALLA?")

# W2: una sola instancia, operación real; PositionAccount llega una foto tarde (primera foto: spos 1, pos 0; después pos 1)
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 11:00:00"); a.fill(f"{D} 11:00:05", "MOM11", pos=0); a.state(f"{D} 11:01:02")
a.pos = 1; a.beats(f"{D} 11:02:00", f"{D} 11:30:00"); a.close(f"{D} 11:30:10", "MOM11", f"{D} 11:00:05", 38.1); a.beats(f"{D} 11:30:11", f"{D} 12:30:00")
run("W2_pos_una_foto_tarde", a, want="esperado: sin FALLA")

# W3: operación real de 2 min 50 s en la que la cuenta muestra la posición recién en la tercera foto (dos fotos tarde)
a = Inst(); a.start_ev(f"{D} 09:00:00"); a.beats(f"{D} 09:00:00", f"{D} 11:00:00"); a.fill(f"{D} 11:00:05", "MOM11", pos=0); a.state(f"{D} 11:01:02"); a.state(f"{D} 11:02:02", force=True)
a.close(f"{D} 11:02:55", "MOM11", f"{D} 11:00:05", 38.1); a.beats(f"{D} 11:02:56", f"{D} 12:30:00")
run("W3_pos_dos_fotos_tarde_operacion_corta", a, want="(rebuscado) FALLA esperable")
print("\ncarpeta:", BASE)
