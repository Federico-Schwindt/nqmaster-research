import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, numpy as np
_sys.path.insert(0, _HERE)
from r18_rg import *
from numba import njit
LO, CL, FIN = M[X.MIX]
print("=== Parte 1: días históricos a 1 contrato; corte de ganancia al cierre del minuto")
for hc in (0.0, 0.35):
    h = Hh(hc)
    for per, ii in PER.items():
        cl = CL[ii] - h[ii][:, None]
        for G in (450.0, 560.0):
            hit = (cl >= G).any(axis=1); v = np.array([cl[d, np.argmax(cl[d] >= G)] for d in np.nonzero(hit)[0]])
            print(f"edge {hc:<4} {per} G {G:.0f}: días que cortan {100*hit.mean():5.1f} % | valor al corte media {v.mean():6.0f} mediana {np.median(v):6.0f} p90 {np.percentile(v,90):6.0f} máx {v.max():6.0f} | "
                  f"> 500: {100*(v>500).mean():5.1f} % | > 520: {100*(v>520).mean():5.1f} % | > 560: {100*(v>560).mean():5.1f} % | objetivo exigido medio {np.maximum(1250, v/0.4).mean():6.0f} (mediana {np.median(np.maximum(1250, v/0.4)):6.0f}, p90 {np.percentile(np.maximum(1250, v/0.4),90):6.0f})")
        # 1-minute jump size at the crossing: how much of the overshoot is a single-minute jump
        G = 450.0; hit = (cl >= G).any(axis=1); j = np.array([np.argmax(cl[d] >= G) for d in np.nonzero(hit)[0]]); dd = np.nonzero(hit)[0]
        prev = np.array([cl[d, max(jj - 1, 0)] for d, jj in zip(dd, j)]); v = np.array([cl[d, jj] for d, jj in zip(dd, j)])
        print(f"      G 450: salto del minuto del cruce media {np.mean(v - prev):5.0f} mediana {np.median(v - prev):5.0f} p90 {np.percentile(v - prev, 90):5.0f}")

@njit(cache=True)
def race_info(LO, CL, Hh, idx, s, n, T, D, cons, G, lock, out):
    """instrumented copy of the Lucid eval (k = 1, no DLL): out = result, day, best day at the end, total at pass, number of days stopped by G, n of those above cons*T"""
    eq = 0.0; pk = 0.0; best = -1e9; d = s; nstop = 0; nover = 0
    while d < n:
        t = idx[d]; thr = lock if pk >= D + lock else pk - D; h = Hh[t]; last = 0.0
        for j in range(CL.shape[1]):
            if eq + LO[t, j] - h <= thr:
                out[0] = -1; out[1] = d - s; out[2] = best; out[3] = eq; out[4] = nstop; out[5] = nover; return
            c = CL[t, j] - h; tot = eq + c
            if tot >= T and max(best, c) <= cons * tot:
                out[0] = 1; out[1] = d - s; out[2] = max(best, c); out[3] = tot; out[4] = nstop; out[5] = nover; return
            last = c
            if G > 0.0 and c >= G:
                nstop += 1
                if c > cons * T: nover += 1
                break
        eq += last
        if last > best: best = last
        if eq > pk: pk = eq
        d += 1
    out[0] = 0; out[1] = n - s; out[2] = best; out[3] = eq; out[4] = nstop; out[5] = nover

print("\n=== Parte 2: evals de Lucid (c) a 1 contrato sobre los caminos oficiales (primera eval de cada camino, edge -35 %)")
for per in ("T1", "T2"):
    pt = paths(per)
    for G in (450.0, 560.0, 375.0):
        R = np.zeros((len(pt), 6)); o = np.zeros(6)
        for b, bi in enumerate(pt):
            race_info(LO, CL, Hh(0.35), bi, 0, H, 1250.0, 1000.0, 0.4, G, 100.0, o); R[b] = o
        ps = R[R[:, 0] == 1]; bu = R[R[:, 0] == -1]
        print(f"{per} G {G:.0f}: aprueba {100*len(ps)/len(R):5.1f} % quiebra {100*len(bu)/len(R):5.1f} % | día mediano de aprobación {np.median(ps[:,1])+1:4.0f} | total al aprobar media {ps[:,3].mean():6.0f} | "
              f"aprobadas con mejor día > 500 (objetivo subido): {100*(ps[:,2] > 500+1e-9).mean():5.1f} % ; objetivo efectivo medio {np.maximum(1250, ps[:,2]/0.4).mean():6.0f} | "
              f"días cortados por G por eval {R[:,4].mean():4.2f}, de ellos > 500: {100*R[:,5].sum()/max(1,R[:,4].sum()):5.1f} %")

print("\n=== Parte 3: diferencia pareada 450 - 560 (variante c, eval 1c), por camino")
A = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"; Bz = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 560"
def paired(hc, per, NB, seed):
    pt = paths(per, NB, seed); fa = per_path(run(CANDS[A], hc, pt)[0]); fb = per_path(run(CANDS[Bz], hc, pt)[0]); r = {}
    for nm, xa, xb in (("p44", 100.0 * (fa[0] <= 44), 100.0 * (fb[0] <= 44)), ("p22", 100.0 * (fa[0] <= 22), 100.0 * (fb[0] <= 22)), ("p66", 100.0 * (fa[0] <= 66), 100.0 * (fb[0] <= 66)), ("ruina", 100.0 * fa[1], 100.0 * fb[1]), ("neto_media", fa[2], fb[2])):
        d = xa - xb; r[nm] = (xa.mean(), xb.mean(), d.mean(), d.std(ddof=1) / np.sqrt(NB))
    r["disc"] = (int(((fa[0] <= 44) & ~(fb[0] <= 44)).sum()), int((~(fa[0] <= 44) & (fb[0] <= 44)).sum()))
    r["neto_med"] = (float(np.median(fa[2])), float(np.median(fb[2])))
    return r
for hc, en in ((0.35, "-35 %"), (0.0, "completo")):
    for per in ("T1", "T2"):
        r = paired(hc, per, 1000, X.SEED)
        print(f"semilla oficial, edge {en}, {per}: p44 450 {r['p44'][0]:.1f} vs 560 {r['p44'][1]:.1f} -> dif {r['p44'][2]:+.2f} pts, error estándar pareado {r['p44'][3]:.2f} (z {r['p44'][2]/r['p44'][3]:+.2f}); caminos discordantes +{r['disc'][0]} / -{r['disc'][1]}; "
              f"p22 {r['p22'][2]:+.2f}±{r['p22'][3]:.2f}; p66 {r['p66'][2]:+.2f}±{r['p66'][3]:.2f}; ruina {r['ruina'][2]:+.2f}±{r['ruina'][3]:.2f}; neto medio {r['neto_media'][2]:+.0f}±{r['neto_media'][3]:.0f}; neto mediano {r['neto_med'][0]:.0f} vs {r['neto_med'][1]:.0f}")
print("otras semillas (edge -35 %), 1000 caminos cada una:")
for per in ("T1", "T2"):
    ds = []
    for seed in (1, 2, 3, 4, 5, 6, 7, 8):
        r = paired(0.35, per, 1000, seed); ds.append(r["p44"][2])
    print(f"  {per}: dif p44 por semilla {[round(x, 1) for x in ds]} -> media {np.mean(ds):+.2f}, desvío entre semillas {np.std(ds, ddof=1):.2f}, semillas con dif > 0: {sum(x > 0 for x in ds)}/8")
for per in ("T1", "T2"):
    r = paired(0.35, per, 8000, 99)
    print(f"  {per}, 8000 caminos (semilla 99): p44 450 {r['p44'][0]:.2f} vs 560 {r['p44'][1]:.2f} dif {r['p44'][2]:+.2f} ± {r['p44'][3]:.2f}; ruina {r['ruina'][2]:+.2f} ± {r['ruina'][3]:.2f}; neto medio {r['neto_media'][2]:+.0f} ± {r['neto_media'][3]:.0f}; neto mediano {r['neto_med'][0]:.0f} vs {r['neto_med'][1]:.0f}")
