"""Arreglo mínimo propuesto para el chequeo 7: al reiniciar en cada activación, lo real que quedaba abierto se anota y da AVISO (no FALLA).
Aplicado a rev5/mut; corre los tests Verify y v04 sobre esa copia. Restaura al final."""
import os, shutil, subprocess, sys
from pathlib import Path
M = Path("/tmp/claude-0/s/213661026531/scratchpad/rev5/mut"); f = M / "nqpanel/verify.py"; src = f.read_text()
s2 = src.replace("        orphan, mixed = [], []\n", "        orphan, mixed, carried = [], [], []\n")
s2 = s2.replace("                open_q.clear(); last_hist.clear(); t_on = ts\n",
                "                carried += [(s, ts) for s, q in open_q.items() if q > 0 and last_hist.get(s) is False]\n"
                "                open_q.clear(); last_hist.clear(); t_on = ts\n")
s2 = s2.replace("        elif orphan:\n",
                "        elif carried:\n"
                "            add(\"warn\", f\"Entradas y cierres: {len(carried)} entrada(s) real(es) seguían abiertas al reactivar la estrategia\",\n"
                "                f\"La primera: {carried[0][0]} ({_et(carried[0][1])} ET). Su cierre no figura como operación real: miralo en la pestaña Executions.\" + tail)\n"
                "        elif orphan:\n")
assert s2.count("carried") == 6, s2.count("carried")
f.write_text(s2)
try:
    for c in M.rglob("__pycache__"): shutil.rmtree(c, True)
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", "tests.test_panel.Verify"], cwd=M, capture_output=True, text=True)
    print("tests Verify con el arreglo:", r.stderr.strip().splitlines()[-1])
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "v04_carried.py"], cwd=Path(__file__).parent, capture_output=True, text=True, env={**os.environ, "R5_WT": str(M)})
    print(r.stdout)
finally:
    f.write_text(src)
    for c in M.rglob("__pycache__"): shutil.rmtree(c, True)
