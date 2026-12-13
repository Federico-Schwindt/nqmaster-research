import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, numpy as np
_sys.path.insert(0, _HERE)
from r18_rg import *
LO, CL, FIN = M[X.MIX]
print("=== caminos: ¿algún bloque cruza de período?")
for per in ("T1", "T2"):
    ii = PER[per]; pt = np.array(paths(per)); cnt = np.bincount(pt.ravel(), minlength=len(days))[ii[0]:ii[-1] + 1]
    print(f" {per}: índices {ii[0]}..{ii[-1]} | caminos min {pt.min()} max {pt.max()} | fuera del período: {int(((pt < ii[0]) | (pt > ii[-1])).sum())} | días nunca sorteados {int((cnt == 0).sum())} (último día del período: {cnt[-1]} veces) | "
          f"veces por día: mediana {np.median(cnt):.0f}, primeros 5 días {cnt[:5].tolist()}, últimos 5 {cnt[-5:].tolist()} | contiguos 21: {bool((np.diff(pt[:, :21], axis=1) == 1).all())}")
    # block boundaries inside a path: every 21 days
print(" días de T1 ∩ T2:", len(set(PER["T1"]) & set(PER["T2"])))
print("=== haircut de T2 calculado con", int((days >= P.T1_END).sum()), "días (el período tiene", len(PER["T2"]), "):", "media T2", FIN[PER["T2"]].mean(), "media usada", FIN[days >= P.T1_END].mean(),
      "-> con edge cero el día medio de T2 queda en", FIN[PER["T2"]].mean() - FIN[days >= P.T1_END].mean())
print("=== evals por año: sin límite de caja (lo que informa la tabla) contra las que la caja alcanza a pagar")
for cid in (X.BASE, "FundedNext Rapid Pro 25K | eval 2c | fondeada pide apenas puede, corte 250"):
    c = CANDS[cid]
    for hc, en in ((0.35, "-35 %"), (1.0, "cero")):
        for per in ("T1", "T2"):
            pt = paths(per); fl, pay, cnt, nev, _ = run(c, hc, pt); first, ruin, net, amt = per_path(fl); buys = cnt.sum(axis=1)   # NB x H
            aff = np.zeros(len(pt))
            for b in range(len(pt)):
                cash = 1000.0 + np.cumsum(fl[b]); bad = np.nonzero(cash < -1e-9)[0]; lim = bad[0] if len(bad) else H; aff[b] = buys[b, :lim].sum()
            print(f" {cid[:28]} {en} {per}: tabla {nev.mean():5.1f} | pagables con la caja {aff.mean():5.1f} | gasto medio sin límite ${-(fl[fl < 0]).sum()/len(pt):,.0f}")
print("=== días sin operación que cuentan como 'día' del ciclo (md) en la fondeada:", f"{100*np.mean(np.abs(CL).max(axis=1) < 1e-9):.1f} % de los días")
print("=== corte 450: entre los días que cortan por encima de 500, valor medio y objetivo exigido")
for hc in (0.0, 0.35):
    for per, ii in PER.items():
        cl = CL[ii] - Hh(hc)[ii][:, None]; hit = (cl >= 450).any(1); v = np.array([cl[d, np.argmax(cl[d] >= 450)] for d in np.nonzero(hit)[0]]); o = v[v > 500]
        print(f" edge {hc} {per}: {len(o)} de {len(v)} días cortados terminan > 500 ({100*len(o)/len(v):.1f} %): media {o.mean():.0f}, máx {o.max():.0f} -> objetivo medio {o.mean()/0.4:.0f}, máx {o.max()/0.4:.0f}; frecuencia: 1 cada {len(ii)/len(o):.0f} días hábiles")
