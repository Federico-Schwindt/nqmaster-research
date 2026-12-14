"""Arreglo mínimo propuesto para el plan del día (salidas pendientes que no se tiran en cada entrada + exit antes que trade en el mismo segundo),
aplicado a la copia rev5/mut; corre los tests del plan del día y d01 sobre esa copia. Restaura el archivo al final."""
import os, shutil, subprocess, sys
from pathlib import Path
M = Path("/tmp/claude-0/s/213661026531/scratchpad/rev5/mut"); p = M / "nqpanel/dayplan.py"; src = p.read_text()
s2 = src.replace("        pend: dict[str, int] = {}", "        old_p: dict[str, int] = {}                          # salidas de una vuelta anterior todavía sin su línea trade\n        pend: dict[str, int] = {}")
s2 = s2.replace("                pend[sig] = 0\n", "                old_p[sig] = old_p.get(sig, 0) + pend.get(sig, 0); pend[sig] = 0\n")
s2 = s2.replace("                k = min(q, pend.get(sig, 0))                    # el cierre de una salida ya restada no se resta dos veces\n                pend[sig] = pend.get(sig, 0) - k\n",
                "                k0 = min(q, old_p.get(sig, 0)); old_p[sig] = old_p.get(sig, 0) - k0\n                k = min(q - k0, pend.get(sig, 0)); pend[sig] = pend.get(sig, 0) - k; k += k0\n")
s2 = s2.replace('"ORDER BY ts, id"', '"ORDER BY ts, CASE ev WHEN \'trade\' THEN 1 ELSE 0 END, id"')
assert s2 != src
p.write_text(s2)
try:
    for c in M.rglob("__pycache__"): shutil.rmtree(c, True)
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", "tests.test_panel.DayPlan"], cwd=M, capture_output=True, text=True)
    print("tests DayPlan con el arreglo:", r.stderr.strip().splitlines()[-1])
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "d01_dayplan.py"], cwd=Path(__file__).parent, capture_output=True, text=True, env={**os.environ, "R5_WT": str(M)})
    print(r.stdout)
finally:
    p.write_text(src)
    for c in M.rglob("__pycache__"): shutil.rmtree(c, True)
