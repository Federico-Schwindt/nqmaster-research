"""History-sampling uncertainty of the 450 - 560 difference (variant c, eval 1c, edge -35 %): delete-one-chunk jackknife over 6 contiguous chunks of each period.
The haircut stays the engine's (period mean), so only the pool of 21-day blocks changes."""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, numpy as np
_sys.path.insert(0, _HERE)
from r18_rg import *
A = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"; Bz = X.BASE
def paths_from(starts, NB, seed):
    rng = np.random.default_rng(seed)
    return [np.concatenate([np.arange(s, s + 21) for s in rng.choice(starts, H // 21 + 2)])[:H].astype(np.int64) for _ in range(NB)]
def diff(pt):
    fa = per_path(run(CANDS[A], 0.35, pt)[0]); fb = per_path(run(CANDS[Bz], 0.35, pt)[0])
    return 100 * ((fa[0] <= 44).mean() - (fb[0] <= 44).mean()), 100 * (fa[1].mean() - fb[1].mean()), float(np.median(fa[2]) - np.median(fb[2])), 100 * (fa[0] <= 44).mean(), 100 * (fb[0] <= 44).mean()
G = 6; NB = 4000
for per in ("T1", "T2"):
    ii = PER[per]; lo, hi = ii[0], ii[-1] + 1; allst = np.arange(lo, hi - 21); full = diff(paths_from(allst, NB, 5)); th = []
    edges = np.linspace(lo, hi, G + 1).astype(int)
    for g in range(G):
        a, b = edges[g], edges[g + 1]; st = allst[(allst + 21 <= a) | (allst >= b)]; th.append(diff(paths_from(st, NB, 5)))
    th = np.array(th); se = np.sqrt((G - 1) / G * ((th - th.mean(0)) ** 2).sum(0))
    print(f"{per}: todos los bloques ({NB} caminos): p44 450 {full[3]:.1f} vs 560 {full[4]:.1f}, dif {full[0]:+.2f} pts | sacando un sexto del período por vez: dif p44 {np.round(th[:,0],2).tolist()} -> "
          f"error estándar jackknife {se[0]:.2f} pts (z {full[0]/se[0]:+.2f}); nivel de p44 de la base al sacar cada sexto {np.round(th[:,4],1).tolist()}; dif caja agotada {full[1]:+.2f} ± {se[1]:.2f}; dif neto mediano {full[2]:+.0f} ± {se[2]:.0f}")
