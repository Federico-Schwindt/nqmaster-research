import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, numpy as np
_sys.path.insert(0, _HERE)
from r18_rg import *
D_ = "Lucid Flex 25K (d) $104 sin límite, 50 % | eval 1c | corte 562.5"; C450 = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"
for per in ("T1", "T2"):
    pt = paths(per); fd, pay, cnt, nev, _ = run(CANDS[D_], 0.35, pt); fc = per_path(run(CANDS[C450], 0.35, pt)[0]); fb = per_path(run(CANDS[X.BASE], 0.35, pt)[0])
    for pr in (104.0, 111.0, 118.0, 125.0):
        f = per_path(X.flows_of(pay, cnt, (pr, pr, pr, 0.0))); d = 100.0 * (f[0] <= 44) - 100.0 * (fc[0] <= 44)
        print(f"{per} (d) 50 % a ${pr:.0f}: p44 {100*(f[0]<=44).mean():.1f} caja agotada {100*f[1].mean():.1f} neto mediano {np.median(f[2]):.0f} | contra (c) 450 a $97: p44 {100*(fc[0]<=44).mean():.1f} caja {100*fc[1].mean():.1f} neto {np.median(fc[2]):.0f} | dif p44 {d.mean():+.1f} ± {d.std(ddof=1)/np.sqrt(len(d)):.1f}")
