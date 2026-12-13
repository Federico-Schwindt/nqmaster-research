"""Deshace cada arreglo r5 por separado y corre los tests del panel: cada mutante tiene que fallar algún test."""
import subprocess, shutil, sys
from pathlib import Path
R = Path("/home/user/nqmaster-research")
M = [
 ("nqpanel/dayplan.py", "ORDER BY ts, CASE ev WHEN 'trade' THEN 1 ELSE 0 END, id", "ORDER BY ts, id"),
 ("nqpanel/dayplan.py", "old_p[sig] = old_p.get(sig, 0) + pend.pop(sig, 0)", "pend[sig] = 0"),
 ("nqpanel/dayplan.py", "if k not in setups and EXIT_NAME_RE.match(k))", "if False)"),
 ("nqpanel/verify.py", 'and st[0][2].get("sim") is not True:', ":"),
 ("nqpanel/verify.py", "        if under:\n            warns.append", "        if False:\n            warns.append"),
 ("nqpanel/verify.py", 'if r[2].get("hist") is True and sb:', 'if r[2].get("hist") is True and sb and flat_at is not None and t_in > flat_at + START_SLACK_S * 1000:'),
 ("nqpanel/verify.py", 'elif k == "qty" and ev in ("fill", "exit", "trade") and k in o and o[k] <= 0:', 'elif False:'),
 ("nqpanel/verify.py", "carried += [(s, ts) for s, q in open_q.items() if q > 0 and last_hist.get(s) is False]", "pass"),
 ("nqpanel/verify.py", "if EXIT_NAME_RE.match(s) and open_q.get(s, 0) == 0:", "if False:"),
 ("nqpanel/verify.py", "open_q[s] = open_q.get(s, 0) - o[\"qty\"]", "open_q[s] -= o[\"qty\"]"),
 ("nqpanel/verify.py", 'qty_ok = isinstance(o.get("qty"), int) and not isinstance(o.get("qty"), bool) and o["qty"] > 0', 'qty_ok = True'),
 ("nqpanel/app.py", 'st.get("busy") or st.get("db_error") or', 'st.get("busy") or'),
 ("nqpanel/ingest.py", 'stats["db_error"] = True', 'pass'),
]
for f, a, b in M:
    p = R / f; orig = p.read_text()
    n = orig.count(a)
    if n == 0:
        print("NO ENCONTRADO", f, a[:60]); continue
    p.write_text(orig.replace(a, b))
    try:
        for d in (R / "nqpanel").rglob("__pycache__"): shutil.rmtree(d, ignore_errors=True)
        for d in (R / "tests").rglob("__pycache__"): shutil.rmtree(d, ignore_errors=True)
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", "tests.test_panel", "tests.test_panel_api"], cwd=R, capture_output=True, text=True)
        tail = r.stderr.strip().splitlines()[-1]
        print("DETECTADO" if r.returncode else "SOBREVIVE", f"x{n}", f, "|", a[:55], "|", tail)
    finally:
        p.write_text(orig)
