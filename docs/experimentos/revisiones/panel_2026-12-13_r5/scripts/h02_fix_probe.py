"""Arreglo mínimo propuesto para la salud: una falla de SQLite (base llena, de solo lectura, dañada, tomada) es de toda la base, no de un archivo.
Aplicado a rev5/mut; corre los tests de Background/Ingest y h01 sobre esa copia. Restaura al final."""
import os, shutil, subprocess, sys
from pathlib import Path
M = Path("/tmp/claude-0/s/213661026531/scratchpad/rev5/mut")
fi, fa = M / "nqpanel/ingest.py", M / "nqpanel/app.py"; si, sa = fi.read_text(), fa.read_text()
old = '                stats["last_error"] = f"{p.name}: {type(e).__name__}: {e}"[:200]\n'
assert si.count(old) == 2
fi.write_text(si.replace(old, old + '                stats["db_error"] = stats.get("db_error") or isinstance(e, sqlite3.Error)\n'))
fa.write_text(sa.replace('whole = st.get("busy") or not st.get("read_ok")', 'whole = st.get("busy") or st.get("db_error") or not st.get("read_ok")'))
try:
    for c in M.rglob("__pycache__"): shutil.rmtree(c, True)
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", "tests.test_panel_api.Background", "tests.test_panel.Ingest"], cwd=M, capture_output=True, text=True)
    print("tests Background + Ingest con el arreglo:", r.stderr.strip().splitlines()[-1])
    h = Path(__file__).parent / "h01_health_diskfull.py"
    code = h.read_text().replace('WT = "/tmp/claude-0/s/213661026531/scratchpad/rev5/wt"', f'WT = "{M}"')
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", code], capture_output=True, text=True)
    print("h01 con el arreglo:\n" + "\n".join(l for l in r.stdout.splitlines() if "2)" in l or "alertas" in l))
finally:
    fi.write_text(si); fa.write_text(sa)
    for c in M.rglob("__pycache__"): shutil.rmtree(c, True)
