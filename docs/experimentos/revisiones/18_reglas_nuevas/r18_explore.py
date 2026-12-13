import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, os, numpy as np
_sys.path.insert(0, _MINE)
import exp18_new_rules as X
E, O, P, days, M, FU, PER = X.setup()
print("days", len(days), days[0], days[-1], "T1", len(PER["T1"]), days[PER["T1"][0]], days[PER["T1"][-1]], "T2", len(PER["T2"]), days[PER["T2"][0]], days[PER["T2"][-1]])
print("after T2_END:", (days >= P.T2_END).sum())
for mix in M:
    LO, CL, FIN = M[mix]
    print(mix, LO.shape, "FIN mean", FIN.mean(), "FIN==CL[:,-1] maxdiff", np.abs(FIN - CL[:, -1]).max(), "no-trade days %", 100*np.mean((np.abs(CL).max(axis=1) < 1e-9)), "LO<=CL all", bool((LO <= CL + 1e-12).all()))
LO, CL, FIN = M[(0, 4)]
for per, ii in PER.items():
    f = FIN[ii]
    print(per, "mean", f.mean(), "median", np.median(f), "std", f.std(), "win% ", 100*(f > 0).mean(), "zero%", 100*(f == 0).mean(), "p5", np.percentile(f, 5), "p95", np.percentile(f, 95), "min", f.min(), "max", f.max())
    print("   days >=100:", 100*(f >= 100).mean(), ">=450:", 100*(f >= 450).mean(), " <= -400:", 100*(f <= -400).mean())
# first nonzero minute & last
nz = np.abs(CL) > 1e-9
print("first active minute median", np.median(np.argmax(nz, axis=1)[nz.any(axis=1)]), "nm", CL.shape[1])
