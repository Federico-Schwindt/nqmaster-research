import subprocess, shutil, sys
from pathlib import Path
R = Path("/home/user/nqmaster-research")
M = [
 ("V2 minoría", "nqpanel/verify.py", "if off and not zoneish and len(off) * 2 <= len(diffs):", "if off and not zoneish:"),
 ("V3 d<0 zona", "nqpanel/verify.py", "zoneish = [d for d in off if d < 0 or abs(", "zoneish = [d for d in off if abs("),
 ("V4 start igual", "nqpanel/verify.py", """st[0][2].get("start") == prev[2].get("start") \\""", """True \\"""),
 ("V5 margen 120 s", "nqpanel/verify.py", """before = playback or utc_ms_from_et(str(o.get("in_et"))) < t_on - START_SLACK_S * 1000""", """before = playback or utc_ms_from_et(str(o.get("in_et"))) < t_on"""),
]
for name, f, a, b in M:
    p = R / f; orig = p.read_text(); n = orig.count(a)
    if n != 1: print("NO ENCONTRADO", name, n); continue
    p.write_text(orig.replace(a, b))
    try:
        for d in list((R / "nqpanel").rglob("__pycache__")) + list((R / "tests").rglob("__pycache__")): shutil.rmtree(d, ignore_errors=True)
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", "tests.test_panel.Verify"], cwd=R, capture_output=True, text=True)
        print("DETECTADO" if r.returncode else "SOBREVIVE", name, "|", r.stderr.strip().splitlines()[-1])
    finally:
        p.write_text(orig)
