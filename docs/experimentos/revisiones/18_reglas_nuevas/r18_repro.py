import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, numpy as np
_sys.path.insert(0, _HERE)
from r18_rg import *
ids = ["Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 560", "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450",
       "FundedNext Rapid Pro 25K | eval 2c | fondeada pide apenas puede, corte 250", "Lucid Flex 25K (a) $76 con límite 600, 40 % | eval 1c | corte 450",
       "MFFU Builder 25K | eval 1c | fondeada pide apenas puede, corte 0", "FTMO Growth 50K | eval 2c | corte 1080 | fondeada pide apenas puede"]
mx = 0.0; n = 0
for hc, en in ((0.0, "completo"), (0.35, "menos_35"), (1.0, "cero")):
    for per in ("T1", "T2"):
        pt = paths(per)
        for i in ids:
            fl, pay, cnt, nev, _ = run(CANDS[i], hc, pt); a = agg(*per_path(fl)[:3]); ref = J["candidatos"][i]["r"]["principal"][f"{en} | {per}"]
            for k in a: mx = max(mx, abs(a[k] - ref[k])); n += 1
            if hc == 0.35: print(en, per, i[:55], {k: round(v, 1) for k, v in a.items()}, "evals", round(nev.mean(), 2), ref["evals_anio"])
print("celdas regeneradas", n, "dif máx contra el JSON", mx)
