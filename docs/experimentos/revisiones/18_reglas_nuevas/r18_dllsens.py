"""Sensitivity (not part of the pre-registered rule): how the soft daily loss limit is triggered / booked, Lucid reset price, FundedNext without the DLL add-on."""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, numpy as np
_sys.path.insert(0, _HERE)
from r18_rg import *
from numba import njit
fund18 = X.fund18
LO, CL, FIN = M[X.MIX]

print("=== 0. Con qué frecuencia el límite se toca en el mínimo del minuto y no al cierre (días históricos, edge -35 %)")
for k, L in ((1, 500.0), (1, 600.0), (2, 500.0), (2, 600.0)):
    for per, ii in PER.items():
        h = Hh(0.35)[ii]; lo = k * (LO[ii] - h[:, None]); cl = k * (CL[ii] - h[:, None]); fin = k * (FIN[ii] - h)
        hc_ = (cl <= -L).any(1); hl = (lo <= -L).any(1)
        vc = np.array([cl[d, np.argmax(cl[d] <= -L)] for d in np.nonzero(hc_)[0]]); vl = np.array([lo[d, np.argmax(lo[d] <= -L)] for d in np.nonzero(hl)[0]])
        only = hl & ~hc_
        print(f"  {k}c límite {L:.0f} {per}: toca al cierre de un minuto {100*hc_.mean():5.1f} % de los días (valor medio {vc.mean():6.0f}) | toca en el mínimo {100*hl.mean():5.1f} % (mínimo medio de ese minuto {vl.mean():6.0f}) | "
              f"días que tocan solo en el mínimo {100*only.mean():4.1f} %, y terminan en media {fin[only].mean() if only.any() else float('nan'):6.0f} | costo por día: cierre {((fin[hc_]-vc).sum())/len(ii):5.1f}, mínimo->-L {((fin[hl]+L).sum())/len(ii):5.1f}, mínimo->mínimo {((fin[hl]-vl).sum())/len(ii):5.1f}")

@njit(cache=True)
def race2(LO, CL, Hh, idx, s, n, T, D, cons, G, L, k, lock, mode):
    """prop_wf.race for a fixed size, with the soft daily loss limit triggered: mode 0 at the minute close, book the close (engine);
    mode 1 at the minute low, book -L; mode 2 at the minute low, book the low."""
    eq = 0.0; pk = 0.0; best = -1e9; d = s
    while d < n:
        t = idx[d]; thr = lock if pk >= D + lock else pk - D; h = Hh[t]; last = 0.0
        for j in range(CL.shape[1]):
            lo = k * (LO[t, j] - h)
            if eq + lo <= thr: return -1, d
            if L > 0.0 and mode > 0 and lo <= -L:
                last = -L if mode == 1 else lo; break
            c = k * (CL[t, j] - h); tot = eq + c
            if tot >= T and (cons <= 0.0 or max(best, c) <= cons * tot): return 1, d
            last = c
            if L > 0.0 and mode == 0 and c <= -L: break
            if G > 0.0 and c >= G: break
        eq += last
        if last > best: best = last
        if eq > pk: pk = eq
        d += 1
    return 0, n

@njit(cache=True)
def dayvec2(LO, CL, FIN, Hh, k, G, L, mode, lo_out, cl_out):
    """prop_wf.dayvec with the same three modes (the engine's funded stage is mode 2)."""
    for t in range(LO.shape[0]):
        h = Hh[t]; mn = 1e18; cl = k * (FIN[t] - h)
        for j in range(LO.shape[1]):
            lo = k * (LO[t, j] - h)
            if lo < mn: mn = lo
            if L > 0.0 and mode > 0 and lo <= -L:
                cl = -L if mode == 1 else lo; break
            c = k * (CL[t, j] - h)
            if L > 0.0 and mode == 0 and c <= -L:
                cl = c; break
            if G > 0.0 and c >= G:
                cl = c; break
        lo_out[t] = min(mn, cl); cl_out[t] = cl

@njit(cache=True)
def seat2(LO, CL, Hh, T, D, cons, G, L, k, lock, mode, FL, FC, fp, idx, end, pay, cnt):
    i = 0; kind = 0; rec = np.zeros(5); n = 0
    while i < end:
        cnt[kind, i] += 1.0; n += 1
        r, j = race2(LO, CL, Hh, idx, i, end, T, D, cons, G, L, k, lock, mode)
        if r != 1:
            i = j + 1; kind = 2; continue
        fund18(FL, FC, fp, idx, j + 1, end, rec, pay)
        i = int(rec[4]) + 1; kind = 1
    return n

_dv = {}
def tiers2(hc, c, fmode, dll_f):
    kf, cc, G, Xp, Lp = c["pf"]; rows = []
    for mix in (c["capmix"], X.MIX):
        key = (hc, mix, G, dll_f, fmode)
        if key not in _dv:
            lo = np.zeros(len(days)); cl = np.zeros(len(days)); dayvec2(M[mix][0], M[mix][1], M[mix][2], FU.h(hc, mix), 1.0, float(G), float(dll_f), fmode, lo, cl); _dv[key] = (lo, cl)
        rows.append(_dv[key])
    _, _, fp = X.tiers18(FU, hc, c)
    return np.ascontiguousarray(np.array([r[0] for r in rows])), np.ascontiguousarray(np.array([r[1] for r in rows])), fp

def simv(c, hc, pt, emode, fmode, price, dll_e=None, dll_f=None):
    ev = c["ev"]; k = float({"1c": 1, "2c": 2}[c["evk"]]); dll_e = ev["dll"] if dll_e is None else dll_e; dll_f = c["fund"].get("dll", 0.0) if dll_f is None else dll_f
    FL, FC, fp = tiers2(hc, c, fmode, dll_f); NB = len(pt); pay = np.zeros((NB, H)); cnt = np.zeros((NB, 4, H))
    for b, bi in enumerate(pt): seat2(LO, CL, Hh(hc), ev["T"], ev["D"], ev["cons"], ev["G"], dll_e, k, ev["lock"], emode, FL, FC, fp, bi, H, pay[b], cnt[b])
    return X.flows_of(pay, cnt, price)

BASE = X.BASE
FNX = "FundedNext Rapid Pro 25K | eval 2c | fondeada pide apenas puede, corte 250"; FN1 = "FundedNext Rapid Pro 25K | eval 1c | fondeada pide apenas puede, corte 250"
LA = "Lucid Flex 25K (a) $76 con límite 600, 40 % | eval 1c | corte 450"; LC = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"
P_ = {per: paths(per) for per in ("T1", "T2")}
def line(tag, fl):
    a = {per: agg(*per_path(fl[per])[:3]) for per in fl}
    return f"  {tag:78s} p44 {a['T1']['p44']:5.1f} / {a['T2']['p44']:5.1f} | caja agotada {a['T1']['P_ruina']:5.1f} / {a['T2']['P_ruina']:5.1f} | neto mediano {a['T1']['neto_med']:6.0f} / {a['T2']['neto_med']:6.0f}"
# sanity: mode (0 eval, 2 funded) must reproduce the engine
for cid in (FNX, LA, BASE):
    c = CANDS[cid]; d = max(np.abs(simv(c, 0.35, P_[per], 0, 2, c["prices"]["principal"]) - run(c, 0.35, P_[per])[0]).max() for per in P_); print("control: variante (cierre en la eval, mínimo en la fondeada) contra el motor, dif máx", d, cid[:40])
print("\n=== 1. Cómo se dispara el límite diario (edge -35 %, 2020-22 / 2023-26)")
MODES = (("motor: eval al cierre del minuto, fondeada al mínimo (anota el mínimo)", 0, 2), ("cierre del minuto en las dos fases (lo que dice el informe)", 0, 0), ("al tocar el límite, anota -L (liquidación de la firma) en las dos fases", 1, 1), ("al tocar, anota el mínimo del minuto en las dos fases", 2, 2))
for hc, en in ((0.35, "-35 %"), (0.0, "completo")):
    print(f" edge {en}")
    for cid in (FNX, FN1, LA):
        c = CANDS[cid]
        for tag, em, fm in MODES:
            print(line(cid[:34] + " | " + tag[:40], {per: simv(c, hc, P_[per], em, fm, c["prices"]["principal"]) for per in P_}))
    print(line("base Lucid (c) 560 (sin límite)", {per: run(CANDS[BASE], hc, P_[per])[0] for per in P_}))

print("\n=== 2. Lucid: reset al precio con descuento (relevamiento: 'Reset costs about the same as the discounted price'), edge -35 % y completo")
for cid in (BASE, LC, "Lucid Flex 25K (d) $104 sin límite, 50 % | eval 2c | corte 562.5", "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 2c | corte 560", "Lucid Flex 25K (d) $104 sin límite, 50 % | eval 2c | corte 468.75"):
    c = CANDS[cid]; fee = c["prices"]["principal"][0]
    for hc, en in ((0.35, "-35 %"), (0.0, "completo")):
        r = {per: run(c, hc, P_[per]) for per in P_}
        print(line(f"{cid[15:62]} | {en} | lista", {per: r[per][0] for per in P_}))
        print(line(f"{cid[15:62]} | {en} | reset a 70 %", {per: X.flows_of(r[per][1], r[per][2], (fee, fee, round(0.7 * fee, 2), 0.0)) for per in P_}))

print("\n=== 3. FundedNext Rapid Pro 25K SIN el adicional de límite diario ($64,99 / $74,99 / reset $72,99): no estaba en el plan, observación")
for cid in (FNX, FN1, "FundedNext Rapid Pro 25K | eval 2c | fondeada pide apenas puede, corte 0"):
    c = CANDS[cid]
    for hc, en in ((0.35, "-35 %"), (0.0, "completo"), (1.0, "cero")):
        print(line(f"{cid[25:]} | {en} | con límite 500 ($44,99)", {per: run(c, hc, P_[per])[0] for per in P_}))
        print(line(f"{cid[25:]} | {en} | SIN límite ($64,99)", {per: simv(c, hc, P_[per], 0, 2, (64.99, 74.99, 72.99, 0.0), 0.0, 0.0) for per in P_}))
for hc, en in ((0.35, "-35 %"), (0.0, "completo"), (1.0, "cero")): print(line(f"base Lucid (c) 560 | {en}", {per: run(CANDS[BASE], hc, P_[per])[0] for per in P_}))
