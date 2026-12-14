"""Helpers: regenerate per-path outcomes with the committed engine (read-only use of the repo modules)."""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import sys, os, json, numpy as np
_sys.path.insert(0, _MINE)
import exp18_new_rules as X
E, O, P, days, M, FU, PER = X.setup(); H = O.H
CANDS = {c["id"]: c for c in X.candidates()}
J = json.load(open(_os.path.join(_MINE, "exp18_new_rules.json")))
_HH = {}
def Hh(hc):
    if hc not in _HH: _HH[hc] = P.haircut(days, M[X.MIX][2], hc)
    return _HH[hc]
def paths(per, NB=1000, seed=X.SEED):
    rng = np.random.default_rng(seed); ii = PER[per]
    return [P.boot_idx(ii[0], ii[-1] + 1, H, rng) for _ in range(NB)]
def per_path(flows, B=1000.0):
    """per-path: first payout day (inf), ruin, net — same definitions as exp12.stats / bankroll_seat.with_bankroll, written independently."""
    NB = len(flows); first = np.full(NB, np.inf); ruin = np.zeros(NB, bool); net = np.zeros(NB); amt = np.full(NB, np.nan)
    for b in range(NB):
        cash = B; lim = flows.shape[1]
        for d in range(flows.shape[1]):
            if cash + flows[b, d] < -1e-9: ruin[b] = True; lim = d; break
            cash += flows[b, d]
            if flows[b, d] > 0 and not np.isfinite(first[b]): first[b] = d + 1; amt[b] = flows[b, d]
        net[b] = cash - B
    return first, ruin, net, amt
def run(c, hc, pths, price="principal"):
    pay, cnt, nev, aux = X.sim(P, M, FU, hc, Hh(hc), c, pths, H)
    pr = c["prices"][price] if isinstance(price, str) else price
    return X.flows_of(pay, cnt, pr), pay, cnt, nev, aux
def agg(first, ruin, net):
    return dict(p22=100 * (first <= 22).mean(), p44=100 * (first <= 44).mean(), p66=100 * (first <= 66).mean(), P_ruina=100 * ruin.mean(), neto_med=float(np.median(net)), neto_p10=float(np.percentile(net, 10)))
