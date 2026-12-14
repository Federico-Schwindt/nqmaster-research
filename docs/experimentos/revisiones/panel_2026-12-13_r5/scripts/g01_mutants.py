"""Mutantes de lo nuevo en ca25fab, sobre una copia aparte (rev5/mut). Borra __pycache__ antes de cada corrida y restaura el archivo después."""
import shutil, subprocess, sys
from pathlib import Path
M = Path("/tmp/claude-0/s/213661026531/scratchpad/rev5/mut")
MUTS = [
    ("D1 plan: no reinicia las salidas pendientes en cada entrada", "nqpanel/dayplan.py", "                pend[sig] = 0\n", "                pass\n"),
    ("D2 plan: gracia de 60 s -> 1 hora", "nqpanel/dayplan.py", "now - exit_ts.get(sig, now) > 60_000", "now - exit_ts.get(sig, now) > 3_600_000"),
    ("D3 plan: las salidas no restan (vuelve a mirar solo entradas y cierres)", "nqpanel/dayplan.py", "elif e[\"ev\"] == \"exit\" and open_q.get(sig, 0) > 0:", "elif False:"),
    ("V1 verif.: el aviso de Start behavior vale para cualquier activación", "nqpanel/verify.py", "WARN_AT_START_S = 10 ", "WARN_AT_START_S = 10**9 "),
    ("V2 verif.: hora de NY sin la regla de la minoría", "nqpanel/verify.py", "len(off) * 2 <= len(diffs)", "len(off) <= 2 * len(diffs)"),
    ("V3 verif.: hora de NY, una escrita antes del cierre ya no es zona", "nqpanel/verify.py", "if d < 0 or abs(d - 3600", "if abs(d - 3600"),
    ("V4 verif.: el límite al reactivar compara también con otro start", "nqpanel/verify.py", "st[0][2].get(\"start\") == prev[2].get(\"start\") \\", "True \\"),
    ("V5 verif.: chequeo 7 sin margen de reloj al arranque", "nqpanel/verify.py", "< t_on - START_SLACK_S * 1000", "< t_on"),
    ("I1 lectura: las filas '#viejo' cuentan solo en el mismo segundo", "nqpanel/ingest.py", "AND (? IS NULL OR src LIKE ? OR EXISTS", "AND (? IS NULL OR (src LIKE ? AND 0) OR EXISTS"),
    ("H1 salud: cualquier archivo con error vuelve a ser lectura parada", "nqpanel/app.py", "whole = st.get(\"busy\") or", "whole = True or"),
]
TESTS = ["tests.test_panel", "tests.test_panel_api", "tests.test_telemetry"]
for name, f, old, new in MUTS:
    p = M / f; src = p.read_text()
    assert src.count(old) == 1, (name, src.count(old))
    p.write_text(src.replace(old, new))
    for c in M.rglob("__pycache__"): shutil.rmtree(c, True)
    try:
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", *TESTS], cwd=M, capture_output=True, text=True, timeout=600)
    finally:
        p.write_text(src)
    fails = sorted({l.split("(")[0].replace("FAIL: ", "").replace("ERROR: ", "").strip() for l in r.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:"))})
    print(f"{'DETECTADO ' if r.returncode else 'SOBREVIVE '} {name}" + (f"  <- {', '.join(fails)[:150]}" if fails else ""))
for c in M.rglob("__pycache__"): shutil.rmtree(c, True)
print("copia restaurada:", subprocess.run(["git", "status", "--short"], cwd=M, capture_output=True, text=True).stdout.strip() or "sin cambios")
