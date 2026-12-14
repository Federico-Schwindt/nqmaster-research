"""¿Un archivo con valores de tipos raros tumba al verificador? (la r4 dice que ya no). Fuzz con semilla fija."""
import json, random, traceback
from r5util import Env, line, STATE, START, TRADE, V
random.seed(20261213)
WEIRD = [None, True, False, 1.5, -2, 0, "x", "", [], {}, 1e308, -0.0, "2026-12-08 10:05:00", "nan", 10**20]
FILL = dict(sig="ORB60", dir=1, qty=1, px=21500.25, hist=False)
EXIT = dict(sig="ORB60", name="Profit target", qty=1, px=21520.25)
WARN = dict(id="nqm_startbeh", msg="m")
base = [("start", START), ("warn", WARN), ("state", STATE), ("fill", FILL), ("state", {**STATE, "pos": 1, "spos": 1}), ("exit", EXIT),
        ("trade", TRADE), ("state", STATE), ("start", START), ("state", {**STATE, "thr": 24000})]
crash = {}
for it in range(600):
    e = Env(f"F{it}")
    ls = []
    for i, (ev, body) in enumerate(base):
        b = dict(body)
        for k in list(b):
            if random.random() < 0.15:
                b[k] = random.choice(WEIRD)
        if random.random() < 0.05:
            b.pop(random.choice(list(b)), None)
        ls.append(line(f"2026-12-08T15:{i * 5:02d}:00Z", ev, **b))
    e.write(ls)
    try:
        V.render(V.verify(e.nt, days=0))
    except Exception as ex:
        tb = traceback.extract_tb(ex.__traceback__)[-1]
        key = f"{type(ex).__name__}: {ex} @ verify.py:{tb.lineno}"
        crash.setdefault(key, ls)
print(f"{len(crash)} trazas distintas en 600 archivos")
for k, ls in list(crash.items())[:8]:
    print("-", k)
