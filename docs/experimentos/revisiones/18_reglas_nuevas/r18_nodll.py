"""Post-hoc observation (NOT pre-registered here): the no-DLL siblings through the committed engine (X.sim), same paths."""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, numpy as np
_sys.path.insert(0, _HERE)
from r18_rg import *
FN0 = X._gen(D=1000.0, cap1=600.0, cap2=850.0, n1=3, minreq=250.0, minprof=500.0, pc=0.4, md=3.0, npmax=5, dll=0.0)
C2 = []
for e in ("1c", "2c"):
    for Xp in (0, 600):
        for Gf in (0, 250):
            C2.append(dict(id=f"FundedNext SIN límite | eval {e} | X {Xp} | corte {Gf}", ev=X._ev(1500, 1000, 0.0, 1, 0.0, 0.0), evk=e, fund=FN0, pf=(1, 500, Gf, Xp, 0), capmix=(150, 4), prices=dict(principal=(64.99, 74.99, 72.99, 0.0))))
for e in ("1c", "2c"):
    for G in (405.0, 337.5):
        for Xp in (1100, 1600):
            C2.append(dict(id=f"MFFU Rapid EOD SIN límite $162 | eval {e} | corte {G:g} | deja {Xp}", ev=X._ev(1500, 1000, 0.3, 4, G, 0.0), evk=e, fund=dict(kind="mffu", npmax=0, D=1000.0, dll=0.0), pf=(1, 500, 0, Xp, 0), capmix=(150, 4), prices=dict(principal=(162.0, 162.0, 162.0, 0.0))))
R = {}
for hc, en in ((0.0, "completo"), (0.35, "menos_35"), (1.0, "cero")):
    for per in ("T1", "T2"):
        pt = paths(per)
        for c in C2 + [CANDS[X.BASE], CANDS["Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"]]:
            R[(c["id"], en, per)] = agg(*per_path(run(c, hc, pt)[0])[:3])
g = lambda i, e, per, k: R[(i, e, per)][k]
def cons(i, per): return g(i, "menos_35", per, "P_ruina") <= 25 and g(i, "completo", per, "P_ruina") <= 10 and g(i, "menos_35", per, "neto_med") > 0
print(f"{'configuración':62s} | p44 -35 % | caja -35 % | caja compl. | neto -35 % | neto compl. | neto cero | cumple T1/T2")
for c in C2 + [CANDS[X.BASE], CANDS["Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"]]:
    i = c["id"]
    print(f"{i[:62]:62s} | {g(i,'menos_35','T1','p44'):4.1f} / {g(i,'menos_35','T2','p44'):4.1f} | {g(i,'menos_35','T1','P_ruina'):4.1f} / {g(i,'menos_35','T2','P_ruina'):4.1f} | {g(i,'completo','T1','P_ruina'):4.1f} / {g(i,'completo','T2','P_ruina'):4.1f} | "
          f"{g(i,'menos_35','T1','neto_med'):5.0f} / {g(i,'menos_35','T2','neto_med'):5.0f} | {g(i,'completo','T1','neto_med'):5.0f} / {g(i,'completo','T2','neto_med'):5.0f} | {g(i,'cero','T1','neto_med'):5.0f} / {g(i,'cero','T2','neto_med'):5.0f} | {'sí' if cons(i,'T1') else 'no'} / {'sí' if cons(i,'T2') else 'no'}")
el = [c["id"] for c in C2 if cons(c["id"], "T1")]; best = max(el, key=lambda i: g(i, "menos_35", "T1", "p44"))
for bname in (X.BASE, "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"):
    print("regla del punto 4 con la mejor de T1 =", best, "contra", bname[-9:], ": restricciones T2", cons(best, "T2"), "| p44", round(g(best, "menos_35", "T2", "p44"), 1), ">", round(g(bname, "menos_35", "T2", "p44"), 1),
          "| neto", round(g(best, "menos_35", "T2", "neto_med")), ">= 0,9 x", round(g(bname, "menos_35", "T2", "neto_med")), "=", round(0.9 * g(bname, "menos_35", "T2", "neto_med")), "->", g(best, "menos_35", "T2", "neto_med") >= 0.9 * g(bname, "menos_35", "T2", "neto_med"))
