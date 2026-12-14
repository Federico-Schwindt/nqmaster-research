"""FundedNext 'no buffer': how often does the modelled payout leave the balance at or under the drawdown floor (account lost by the withdrawal itself)?"""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, numpy as np
_sys.path.insert(0, _HERE)
from r18_rg import *
from numba import njit

@njit(cache=True)
def fn_fund(FL, FC, idx, s, n, X, out):
    """FundedNext funded stage, same rules as fund18 firm 4 with the FN parameters; out: payouts, payouts leaving bal <= floor, cash, cash from those, cushion-after sum, lost next day after payout"""
    bal = 0.0; pk = 0.0; m = 0; cyc0 = 0.0; best = -1e9; nd = 0; d = s; paid_prev = False
    while d < n:
        t = idx[d]; thr = 100.0 if pk >= 1100.0 else pk - 1000.0; cu = bal - thr; g = 0 if cu < 500.0 else 1
        if bal + FL[g, t] <= thr:
            if paid_prev: out[5] += 1
            return d
        paid_prev = False
        c = FC[g, t]; bal += c; nd += 1
        if bal > pk: pk = bal
        if c > best: best = c
        prof = bal - cyc0; cap = 600.0 if m < 3 else 850.0; a = min(cap, bal)
        if a >= max(250.0, min(X, cap)) and prof >= 500.0 and best <= 0.4 * prof and nd >= 3:
            bal -= a; m += 1; cyc0 = bal; best = -1e9; nd = 0; out[0] += 1; out[2] += 0.9 * a; paid_prev = True
            thr2 = 100.0 if pk >= 1100.0 else pk - 1000.0
            out[4] += bal - thr2
            if bal <= thr2 + 1e-9: out[1] += 1; out[3] += 0.9 * a
            if m >= 5: return d
        d += 1
    return n

cid = "FundedNext Rapid Pro 25K | eval 2c | fondeada pide apenas puede, corte 250"; c = CANDS[cid]
for hc, en in ((0.35, "-35 %"), (0.0, "completo")):
    for per in ("T1", "T2"):
        pt = paths(per); FL, FC, fp = X.tiers18(FU, hc, c); ep = P.ep_of(c["ev"], X.EV["2c"]); LO, CL, _ = M[X.MIX]; out = np.zeros(6); chk = 0.0; payref = 0.0
        for bi in pt:
            i = 0
            while i < H:
                r, j = P.race(LO, CL, Hh(hc), bi, i, H, ep)
                if r != 1: i = j + 1; continue
                i = fn_fund(FL, FC, bi, j + 1, H, 0.0, out) + 1
        fl, pay, cnt, nev, _ = run(c, hc, pt)
        print(f"edge {en} {per}: retiros {int(out[0])} (control: cobro total mío {out[2]:.0f} vs motor {pay.sum():.0f}) | retiros que dejan el saldo en el piso o debajo: {int(out[1])} = {100*out[1]/out[0]:.1f} % ({100*out[3]/out[2]:.1f} % de la plata cobrada) | "
              f"colchón medio después de retirar ${out[4]/out[0]:.0f} | cuentas perdidas al día siguiente de un retiro: {int(out[5])} ({100*out[5]/out[0]:.1f} % de los retiros)")
