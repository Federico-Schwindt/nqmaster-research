"""Independent re-implementation (numpy per day, written from the plan's rule text, no numba, no code shared with race/fund18/seat18)
of two candidates, compared path by path and day by day with the committed engine. Plus hand-computed toy paths through seat18."""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, numpy as np
_sys.path.insert(0, _HERE)
from r18_rg import *

def first(mask):
    i = int(np.argmax(mask)); return i if mask[i] else 10**9

class Acct:
    """one seat on one path; data: minute arrays per mix"""
    def __init__(s, hc, ev, k_eval, fund, prices):
        s.hc = hc; s.ev = ev; s.k = k_eval; s.fd = fund; s.pr = prices
        s.h = {mix: P.haircut(days, M[mix][2], hc) for mix in ((0, 4), (150, 4))}
    def eval_day(s, t, eq, pk, best):
        T, D, cons, G, L, lock = s.ev["T"], s.ev["D"], s.ev["cons"], s.ev["G"], s.ev["dll"], s.ev["lock"]
        thr = lock if pk >= D + lock else pk - D
        lo = s.k * (M[(0, 4)][0][t] - s.h[(0, 4)][t]); c = s.k * (M[(0, 4)][1][t] - s.h[(0, 4)][t]); tot = eq + c
        ib = first(eq + lo <= thr)
        okc = np.ones(len(c), bool) if cons <= 0 else (np.maximum(best, c) <= cons * tot)
        ip = first((tot >= T) & okc)
        st = np.zeros(len(c), bool)
        if L > 0: st |= c <= -L
        if G > 0: st |= c >= G
        ist = first(st); e = min(ib, ip, ist)
        if e == 10**9: return "day", c[-1]
        if e == ib: return "bust", 0.0
        if e == ip: return "pass", c[ip]
        return "day", c[ist]
    def fund_day(s, t, mix):
        k, G, L = 1.0, float(s.fd.get("G", 0.0)), float(s.fd.get("dll", 0.0))
        lo = k * (M[mix][0][t] - s.h[mix][t]); c = k * (M[mix][1][t] - s.h[mix][t])
        iL = first(lo <= -L) if L > 0 else 10**9; iG = first(c >= G) if G > 0 else 10**9
        if iL == 10**9 and iG == 10**9: cl = k * (M[mix][2][t] - s.h[mix][t]); return min(lo.min(), cl), cl
        if iL <= iG: cl = lo[iL]; return min(lo[:iL + 1].min(), cl), cl
        cl = c[iG]; return min(lo[:iG + 1].min(), cl), cl
    def run(s, idx):
        Hn = len(idx); flow = np.zeros(Hn); d = 0; kind = 0; nev = 0; fd = s.fd
        while d < Hn:
            flow[d] -= s.pr[kind]; nev += 1                      # buy / reset on the first trading day of the eval
            eq = 0.0; pk = 0.0; best = -1e18; res = "open"
            while d < Hn:
                r, v = s.eval_day(idx[d], eq, pk, best)
                if r == "bust": res = "bust"; break
                if r == "pass": res = "pass"; break
                eq += v; best = max(best, v); pk = max(pk, eq); d += 1
            if res == "open": break
            if res == "bust": d += 1; kind = 2; continue
            d += 1                                               # funded account starts the next day
            bal = 0.0; pk = 0.0; cyc0 = 0.0; npay = 0; qd = 0; nd = 0; bestd = -1e18; locked = False; ended = False
            while d < Hn:
                D = fd["D"]; lock = fd.get("lock", 100.0)
                thr = lock if (locked or pk >= D + lock) else pk - D
                mix = (150, 4) if bal - thr < 500 else (0, 4)
                low, cl = s.fund_day(idx[d], mix)
                if bal + low <= thr: ended = True; break          # account lost on day d
                bal += cl; nd += 1; pk = max(pk, bal); bestd = max(bestd, cl); amt = 0.0
                if fd["kind"] == "flex":
                    if cl >= 100.0: qd += 1
                    if qd >= 5 and bal - cyc0 > 0 and bal >= fd["X"]:
                        a = min(1000.0, 0.5 * bal)
                        if a >= 500.0: amt = a; qd = 0; locked = True
                    split = 0.9
                else:                                             # FundedNext Rapid Pro: cycle >= 3 days, cycle profit >= 500, best day <= 40 %, min 250, cap 600 x3 then 850, no buffer
                    cap = 600.0 if npay < 3 else 850.0; a = min(cap, bal); prof = bal - cyc0
                    if nd >= 3 and prof >= 500.0 and bestd <= 0.4 * prof and a >= max(250.0, min(fd["X"], cap)):
                        amt = a; nd = 0; bestd = -1e18
                    split = 0.9
                if amt > 0:
                    bal -= amt; flow[d] += split * amt; npay += 1; cyc0 = bal
                    if npay >= 5: ended = True; break
                d += 1
            if not ended: break
            d += 1; kind = 1
        return flow, nev

def compare(cid, hc, per, n, label):
    c = CANDS[cid]; pt = paths(per)[:n]; fl, pay, cnt, nev, _ = run(c, hc, pt)
    fd = dict(c["fund"]); fd["X"] = c["pf"][3]; fd["G"] = c["pf"][2]
    A = Acct(hc, c["ev"], {"1c": 1, "2c": 2}[c["evk"]], fd, c["prices"]["principal"])
    mx = 0.0; nbad = 0; mine = np.zeros_like(fl); nv = np.zeros(n)
    for b, bi in enumerate(pt):
        mine[b], nv[b] = A.run(bi); dif = np.abs(mine[b] - fl[b]).max(); mx = max(mx, dif); nbad += int(dif > 1e-6 or nv[b] != nev[b])
    a1 = agg(*per_path(mine)[:3]); a2 = agg(*per_path(fl)[:3])
    print(f"{label}: {n} caminos, edge {hc}, {per}: dif máxima día a día {mx:.2e}, caminos distintos {nbad}; mío p44 {a1['p44']:.1f} ruina {a1['P_ruina']:.1f} neto mediano {a1['neto_med']:.0f} | motor p44 {a2['p44']:.1f} ruina {a2['P_ruina']:.1f} neto mediano {a2['neto_med']:.0f}")

compare("Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450", 0.35, "T2", 300, "Lucid (c) 450")
compare("Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 560", 0.35, "T1", 300, "Lucid (c) 560 (base)")
compare("Lucid Flex 25K (a) $76 con límite 600, 40 % | eval 1c | corte 450", 0.35, "T2", 200, "Lucid (a) 450, límite 600")
compare("FundedNext Rapid Pro 25K | eval 2c | fondeada pide apenas puede, corte 250", 0.35, "T1", 300, "FundedNext 2c")
compare("FundedNext Rapid Pro 25K | eval 2c | fondeada pide apenas puede, corte 250", 0.0, "T2", 200, "FundedNext 2c")

# ------------------------------------------------------------------ toy paths with a hand-computed answer, through seat18 itself
print("\nCaminos de juguete (respuesta calculada a mano):")
def toy(dayrows, FLr, FCr, ev, fp, price, B, period=0):
    nd = len(dayrows); nm = 3; LOa = np.zeros((nd, nm)); CLa = np.zeros((nd, nm))
    for t, (los, cls) in enumerate(dayrows): LOa[t] = los; CLa[t] = cls
    LOa = np.minimum(LOa, CLa); Hh0 = np.zeros(nd); idx = np.arange(nd, dtype=np.int64)
    ep = P.ep_of(ev, X.EV["1c"]); FL = np.ascontiguousarray(np.array([FLr, FLr], float)); FC = np.ascontiguousarray(np.array([FCr, FCr], float))
    pay = np.zeros(nd); cnt = np.zeros((4, nd)); k = X.seat18(LOa, CLa, Hh0, ep, FL, FC, fp, idx, 0, nd, pay, cnt, period)
    fl = X.flows_of(pay[None], cnt[None], price)[0]; st = E.stats(fl[None], np.array([k]), B)
    return k, pay, cnt, fl, st
z = (0, 0, 0)
# Toy 1: Lucid 40 %, corte 450. d0 +460 (cut at the minute it reaches 460; the +900 later that day must be ignored); d1 300 -> 600 (overshoot: best 600 -> target 1.500);
# d2 +200 (eq 1.260 >= 1.250 but 600 > 40 % of 1.260: must NOT pass); d3 +240 (1.500: 600 <= 600 -> pass on day 3). Funded d4-d8 +150 x5, d9 +300 (bal 1.050, 6 qualifying days)
# -> payout min(1.000, 525) = 525 -> 472,50 on day 9, threshold locked at +100; d10 low -500 (525 - 500 <= 100 -> lost); d11 new eval (price[1]) busts the same day (low -1.100); d12 reset (price[2]).
rows = [((0, 0, 0), (100, 460, 900)), ((0, 0, 0), (300, 600, 50)), ((0, 0, 0), (0, 100, 200)), ((0, 0, 0), (100, 240, 240))] + [(z, z)] * 7 + [((0, -1100, 0), (0, -50, 0)), (z, (10, 20, 30))]
FLr = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -500, 0, 0]; FCr = [0, 0, 0, 0, 150, 150, 150, 150, 150, 300, -400, 0, 0]
fp = np.zeros(23); fp[:10] = (0, 500, 1000, 1e9, 1, 1000, 0, 100, 5, 1000); fp[22] = 1
k, pay, cnt, fl, st = toy(rows, FLr, FCr, X._ev(1250, 1000, 0.4, 3, 450.0), fp, (97.0, 80.0, 60.0, 0.0), 100.0)
exp = np.zeros(13); exp[0] = -97; exp[9] = 472.5; exp[11] = -80; exp[12] = -60
print(" toy 1 (consistencia 40 % sube el objetivo, corte 450, retiro Lucid, compra nueva y reset):", "OK" if np.allclose(fl, exp) and k == 3 else "DIFERENTE", "| flujo", fl.tolist(), "| evals", k, "| primer cobro día", [k2 for k2 in ("p22",)], st["dias_med"], "ruina", st["P_ruina"], "neto", st["neto_med"])
k, pay, cnt, fl, st = toy(rows, FLr, FCr, X._ev(1250, 1000, 0.4, 3, 450.0), fp, (97.0, 80.0, 60.0, 0.0), 96.0)
print(" toy 1 con caja 96 (< 97): ruina esperada 100, neto 0, sin cobro ->", "OK" if st["P_ruina"] == 100.0 and st["neto_med"] == 0.0 and st["P_cobra_12m"] == 0.0 else "DIFERENTE", st["P_ruina"], st["neto_med"], st["P_cobra_12m"])
# same toy with the old 50 % rule: d2 (1.260, best 600 <= 630) passes one day earlier
k2, pay2, cnt2, fl2, st2 = toy(rows, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], [0] * 13, X._ev(1250, 1000, 0.5, 2, 450.0), fp, (97.0, 80.0, 60.0, 0.0), 100.0)
# Toy 2: soft daily loss limit 600 in the eval: minute closes -300, -650, +200 -> the day must count -650 (cut), not +200; next day low -360 -> -650 - 360 = -1.010 <= -1.000 -> bust on day 1 (without the cut: no bust)
rows2 = [((-300, -650, -650), (-300, -650, 200)), ((0, -360, 0), (0, -100, 50)), (z, z), (z, z)]
k, pay, cnt, fl, st = toy(rows2, [0] * 4, [0] * 4, X._ev(1250, 1000, 0.4, 3, 450.0, 600.0), fp, (76.0, 76.0, 76.0, 0.0), 1000.0)
ka, paya, cnta, fla, sta = toy(rows2, [0] * 4, [0] * 4, X._ev(1250, 1000, 0.4, 3, 450.0, 0.0), fp, (76.0, 76.0, 76.0, 0.0), 1000.0)
print(" toy 2 (límite diario 600 en la eval): con límite compras en días", np.nonzero(cnt.sum(0))[0].tolist(), "(esperado [0, 2]) | sin límite", np.nonzero(cnta.sum(0))[0].tolist(), "(esperado [0])")
# Toy 3: FundedNext caps by payout number through fund18: +700/day with a 40 % rule impossible -> use pc = 0: bal grows 700/day, payout min(cap, bal) every >= 3 days
fpn = np.zeros(23); fpn[:22] = (4, 500, 0, 1e9, 1, 600.0, 850.0, 0, 5, 1000.0, 100.0, 0.0, 0.0, 1.0, 250.0, 500.0, 0.0, 0.0, 0.0, 3.0, 0.9, 0.0); fpn[22] = 3
nd = 20; FL = np.zeros((2, nd)); FC = np.full((2, nd), 700.0); rec = np.zeros(5); pay = np.zeros(nd); X.fund18(FL, FC, fpn, np.arange(nd, dtype=np.int64), 0, nd, rec, pay)
print(" toy 3 (topes por número de retiro, ciclo de 3 días):", (pay[pay > 0] / 0.9).round(2).tolist(), "en días", np.nonzero(pay)[0].tolist(), "(esperado 600, 600, 600, 850, 850 en 2, 5, 8, 11, 14) | termina en", int(rec[4]))
