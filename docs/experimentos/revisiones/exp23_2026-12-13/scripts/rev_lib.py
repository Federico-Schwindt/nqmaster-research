"""Shared runner for the exp 23 review (same logic as r2_wiring.py, which reproduces exp23_firmas.json to 0 difference).
Only objective.py / prop_wf.py primitives plus exp23_firmas.mix_of. Read-only on the repo."""
import os, sys, json, pickle, numpy as np
HERE = "/home/user/nqmaster-research/research/mine"; sys.path.insert(0, HERE); os.chdir(HERE)
import objective as O
import prop_wf as P
import exp23_firmas as E
from seats_plan import gold_paths

H = O.H; L = H + 25; NB = 1000; LO, HI = 20, H
SUB = os.path.join(HERE, "..", "tmp", "scratch_exp23")
HCN = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}
LUC, MFF = "L150 6c/3c", "MFFU 1x8"


class Ctx:
    def __init__(s, subsets=("U", "Q", "C"), extra=0.0, extra_paths=None):
        s.days, _, _, s.PER = O.setup(); s.g = gold_paths(s.days, "Robust"); s.MM = {}; s.FU = {}
        for nm in subsets:
            d, Pc = pickle.load(open(os.path.join(SUB, f"acct2027_paths_{nm}.pkl"), "rb")); assert np.array_equal(np.asarray(d), s.days)
            s.add(nm, Pc, extra)
        for nm, Pc in (extra_paths or {}).items(): s.add(nm, Pc, extra)
    def add(s, nm, Pc, extra=0.0):
        s.MM[nm] = E.mix_of(s.days, Pc, s.g, extra); s.FU[nm] = P.Fund(s.days, s.MM[nm])
    def hm(s, hc):
        return {nm: {m: P.haircut(s.days, s.MM[nm][m][2], hc) for m in ((0, 4), (0, 8))} for nm in s.MM}


def corr11(a, b):
    nb = (HI - LO) // 21
    x = a[LO:LO + 21 * nb].reshape(nb, 21).sum(1); y = b[LO:LO + 21 * nb].reshape(nb, 21).sum(1)
    if x.std() == 0 or y.std() == 0: return np.nan
    return float(np.corrcoef(x, y)[0, 1])


def one_path(cx, arm, hc, Hm, bi, s0, n, plan=None):
    """arm: {seat name: subset}; plan: list of (seat name, count) (default objective.PLAN)."""
    flow = np.zeros(L); mtm = np.zeros(L); tot = 0.0; per_firm = {}; ev_all = []; seat_ev = {}
    for name, cnt in (plan or O.PLAN):
        sub = arm[name]; A = O.seat_args(cx.FU[sub], hc, name, Hm[sub]); ff = np.zeros(L); seat_ev[name] = []
        for s in range(cnt):
            f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5))
            k = O.run_seat(cx.MM[sub], A, bi, s0 + 5 * s, H, f, mm, ev)
            flow += f[s0:s0 + L]; mtm += mm[s0:s0 + L]; tot += f.sum() / 12.0; ff += f[s0:s0 + L]; ev_all.append(ev[:k].copy()); seat_ev[name].append(ev[:k].copy())
        per_firm[name] = ff
    return flow, mtm, tot, np.concatenate(ev_all), per_firm, seat_ev


def summ(flows, mtms, tots, evs, cors, pfs=None):
    nev = [len(e) for e in evs]; evp = [np.vstack([e, np.zeros((1, 5))]) for e in evs]
    r = dict(med_mes=float(np.median(tots)), p10_mes=float(np.percentile(tots, 10)), P_anio_neg=100 * float((tots < 0).mean()))
    rw = O.metrics(flows, mtms, evp, nev, LO, HI); r["neg60"] = rw["neg60"]; r["evals_perdidas_mes"] = rw["evals_perdidas_mes"]
    c = np.array(cors); r["corr"] = float(np.nanmedian(c)) if np.isfinite(c).any() else None; r["nvalid"] = int(np.isfinite(c).sum())
    r["path_m2"] = [100 * O.neg_windows(f, LO, HI)[0] for f in flows]
    return r


def run(cx, arms, hcs=P.HC, pers=("T1", "T2"), boot=True, cont=True, plan=None, keep_pf=False, hmf=None):
    """Same draw order as objective.baseline() / exp23 plan_boot: rng 4242, hc outer, period inner, paths drawn for every (hc, period)
    even when that cell is skipped, so that the paths stay identical to the experiment's."""
    res = {"boot": {a: {} for a in arms}, "cont": {a: {} for a in arms}}; pf_store = {}
    nl, nm_ = (plan or O.PLAN)[0][0], (plan or O.PLAN)[1][0]
    rng = np.random.default_rng(4242)
    for hc in P.HC:
        Hm = (hmf(hc) if hmf else cx.hm(hc)) if hc in hcs else None
        for per, ii in cx.PER.items():
            paths = [P.boot_idx(ii[0], ii[-1] + 1, L, rng) for _ in range(NB)]
            if hc not in hcs or per not in pers: continue
            if boot:
                for a, arm in arms.items():
                    F = np.zeros((NB, L)); MT = np.zeros((NB, L)); T = np.zeros(NB); EV = []; CO = []; PF = []
                    for b, bi in enumerate(paths):
                        F[b], MT[b], T[b], e, pf, _ = one_path(cx, arm, hc, Hm, bi, 0, L, plan); EV.append(e); CO.append(corr11(pf[nl], pf[nm_]))
                        if keep_pf: PF.append((pf[nl], pf[nm_]))
                    res["boot"][a][f"{HCN[hc]} | {per}"] = summ(F, MT, T, EV, CO)
                    if keep_pf: pf_store[("boot", a, HCN[hc], per)] = PF
            if cont:
                n = len(cx.days); idx = np.arange(n, dtype=np.int64); starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
                for a, arm in arms.items():
                    F = np.zeros((len(starts), L)); MT = np.zeros((len(starts), L)); T = np.zeros(len(starts)); EV = []; CO = []; PF = []
                    for b, s0 in enumerate(starts):
                        F[b], MT[b], T[b], e, pf, _ = one_path(cx, arm, hc, Hm, idx, int(s0), n, plan); EV.append(e); CO.append(corr11(pf[nl], pf[nm_]))
                        if keep_pf: PF.append((pf[nl], pf[nm_]))
                    res["cont"][a][f"{HCN[hc]} | {per}"] = summ(F, MT, T, EV, CO)
                    if keep_pf: pf_store[("cont", a, HCN[hc], per)] = PF
    return (res, pf_store) if keep_pf else res
