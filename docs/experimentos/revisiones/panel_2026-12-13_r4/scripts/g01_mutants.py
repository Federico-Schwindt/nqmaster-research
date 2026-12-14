"""G: mutantes sobre mut/ (copia), uno por vez; corre los tests del panel y la telemetría y restaura el archivo."""
import subprocess, sys, time
from pathlib import Path
MUT = Path("/tmp/claude-0/s/213661026531/scratchpad/rev4/mut")
M = [
 ("M01 dedupe de operaciones entre archivos apagado", "nqpanel/ingest.py", "        if other > here:\n", "        if other > here + 1:\n"),
 ("M02 dedupe de eventos entre archivos apagado", "nqpanel/ingest.py", "data=? AND src LIKE 't:%' AND src<>? LIMIT 1", "data=? AND src LIKE 'x:%' AND src<>? LIMIT 1"),
 ("M03 _flat_while_open avisa con 1 foto", "nqpanel/ingest.py", "    if len(rows) < 2 or any(", "    if len(rows) < 1 or any("),
 ("M04 #viejo no se reclama", "nqpanel/ingest.py", "(src + OLD, *_same_args(t)))\n        if old:", "(src + '#nada', *_same_args(t)))\n        if old:"),
 ("M05 hilo colgado: 20 min en vez de 2", "nqpanel/guard.py", "if idle > max(120.0, 10 * every):", "if idle > max(1200.0, 10 * every):"),
 ("M06 tick no actualiza last_ok", "nqpanel/app.py", 'h["streak"], h["error"], h["last_ok"] = 0, "", now_ms()', 'h["streak"], h["error"], h["last_ok"] = 0, "", h["last_ok"]'),
 ("M07 plan: entró/abierta invertidos", "nqpanel/dayplan.py", "(entered if flat > ts + 1000 else opened).add(s)", "(opened if flat > ts + 1000 else entered).add(s)"),
 ("M08 plan: virtual ignorado", "nqpanel/dayplan.py", "            if ev == \"virtual\":\n                virtual.add(s)", "            if ev == \"virtual\":\n                pass"),
 ("M09 verificador: tolerancia de saldo $50", "nqpanel/verify.py", "tol = max(1.0, 0.02 * k)", "tol = max(50.0, 0.02 * k)"),
 ("M10 verificador: chequeo cuenta plana apagado", "nqpanel/verify.py", "if len(inside) >= 2 and not any(", "if len(inside) >= 99 and not any("),
 ("M11 verificador: zona horaria x100", "nqpanel/verify.py", "off = [d for d in diffs if abs(d) > ZONE_S]", "off = [d for d in diffs if abs(d) > ZONE_S * 100]"),
 ("M12 C#: entrada no recordada = real", "NQMaster.cs", "return !teleEntryHist.TryGetValue(TeleKey(entry), out h) || h;", "return teleEntryHist.TryGetValue(TeleKey(entry), out h) && h;"),
]
for name, f, old, new in M:
    p = MUT / f; src = p.read_text(encoding="utf-8")
    n = src.count(old)
    if n != 1:
        print(f"{name}: NO APLICADO (aparece {n} veces)"); continue
    p.write_text(src.replace(old, new), encoding="utf-8")
    t = time.time()
    try:
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", "tests.test_panel", "tests.test_panel_api", "tests.test_telemetry"],
                           cwd=MUT, capture_output=True, text=True, timeout=400)
        tail = [l for l in r.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:", "Ran ", "OK", "FAILED"))]
        print(f"{name}: {'DETECTADO' if r.returncode else 'NO DETECTADO'} ({time.time()-t:.0f} s) | " + " | ".join(tail[:4])[:400])
    finally:
        p.write_text(src, encoding="utf-8")
