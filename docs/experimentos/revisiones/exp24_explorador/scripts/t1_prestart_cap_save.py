"""Scout power check, T1 ONLY: 'pre-start the next Lucid eval the day after a funded account's 4th payout' (seat stays serial in evals,
funded accounts may overlap). Funded cap of 5 per household ENFORCED per seat (a passed eval's funded account starts the day after the previous one ends). MFFU seats unchanged."""
import sys, numpy as np
from numba import njit
sys.path.insert(0, "/home/user/nqmaster-research/research/mine")
import objective as O
P = O.P
race = P.race; fund_flow = O.fund_flow

@njit(cache=True)
def seat_pre_cap(LO, CL, Hh, ep, fee, FL, FC, fp, idx, s0, end, flow, mtm, fmask, tmp, trig):
    """fmask[d] += 1 on days a funded account of this seat is alive. trig = payout index that triggers the next eval (99 = off)."""
    i = s0; rec = np.zeros(5); nev = 0; pend = -1
    while i < end:
        flow[i] -= fee; mtm[i] -= fee; nev += 1
        r, j = race(LO, CL, Hh, idx, i, end, ep)
        if r != 1:
            i = j + 1; continue
        fs = j + 1 if j + 1 > pend else pend + 1
        if fs >= end: break
        for d in range(fs, end): tmp[d] = 0.0
        fund_flow(FL, FC, fp, idx, fs, end, rec, tmp, mtm)
        e = int(rec[4]); last = e if e < end else end - 1; pend = last
        cnt = 0; dtr = -1
        for d in range(fs, last + 1):
            fmask[d] += 1
            if tmp[d] > 0.0:
                flow[d] += tmp[d]; cnt += 1
                if cnt == trig and dtr < 0: dtr = d
        if dtr >= 0 and dtr + 1 < e + 1: i = dtr + 1
        else: i = e + 1
    return nev

days, M, FU, PER = O.setup(); n = len(days); idx = np.arange(n, dtype=np.int64); H = O.H; L = H + 25; lo, hi = 20, H; NB = 1000

def plan(hc, Hm, x, contiguous, trig):
    tot = 0.0; fl = np.zeros(L); fm = np.zeros(L); nev = 0
    for name, cnt in O.PLAN:
        A = O.seat_args(FU, hc, name, Hm); LO_, CL_, _ = M[A["mix"]]; FL_, FC_, fp_ = A["tiers"]
        for s in range(cnt):
            if contiguous:
                s0 = int(x) + 5 * s; f = np.zeros(n); mm = np.zeros(n); m_ = np.zeros(n); tmp = np.zeros(n)
                if name.startswith("L150"):
                    nev += seat_pre_cap(LO_, CL_, A["Hh"], A["ep"], A["fee"], FL_, FC_, fp_, idx, s0, s0 + H, f, mm, m_, tmp, trig); fm += m_[x:x + L]
                else:
                    ev = np.zeros((O.MAXEV, 5)); O.run_seat(M, A, idx, s0, H, f, mm, ev)
                fl += f[x:x + L]; tot += f.sum() / 12.0
            else:
                f = np.zeros(L); mm = np.zeros(L); m_ = np.zeros(L); tmp = np.zeros(L)
                if name.startswith("L150"):
                    nev += seat_pre_cap(LO_, CL_, A["Hh"], A["ep"], A["fee"], FL_, FC_, fp_, x, 5 * s, 5 * s + H, f, mm, m_, tmp, trig); fm += m_
                else:
                    ev = np.zeros((O.MAXEV, 5)); O.run_seat(M, A, x, 5 * s, H, f, mm, ev)
                fl += f; tot += f.sum() / 12.0
    return tot, fl, fm, nev

rng = np.random.default_rng(4242); PATHS = {}
for hc in P.HC:
    for per, ii in PER.items(): PATHS[(hc, per)] = [P.boot_idx(ii[0], ii[-1] + 1, L, rng) for _ in range(NB)]
SAVE = {}
for hc in (0.0, 0.35, 1.0):
    Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
    ii = PER["T1"]; starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
    for trig in (99, 4):
        out = {}
        for lab, xs, cont in (("BOOT", PATHS[(hc, "T1")], False), ("CONTIG", starts, True)):
            T = []; F = []; FM = []; NE = []
            for x in xs:
                t, f, m_, ne = plan(hc, Hm, x, cont, trig); T.append(t); F.append(f); FM.append(m_); NE.append(ne)
            T = np.array(T); FM = np.array(FM); SAVE[f'{hc}_{trig}_{lab}_T'] = T; SAVE[f'{hc}_{trig}_{lab}_neg'] = np.array([O.neg_windows(f, lo, hi)[0] for f in F])
            m2 = 100 * np.mean([O.neg_windows(f, lo, hi)[0] for f in F])
            out[lab] = (np.median(T), np.percentile(T, 10), m2, 100 * (FM[:, lo:hi] > 5).mean(), np.mean(NE))
        b, c = out["BOOT"], out["CONTIG"]
        print(f"hc{hc} T1 trig{trig:3d} BOOT med {b[0]:7.0f} p10 {b[1]:7.0f} M2 {b[2]:5.1f} cap>5 days {b[3]:4.1f}% L150 evals/yr {b[4]:5.1f} || CONTIG med {c[0]:7.0f} p10 {c[1]:7.0f} M2 {c[2]:5.1f} cap>5 {c[3]:4.1f}% evals/yr {c[4]:5.1f}", flush=True)

np.savez('/tmp/claude-0/s/213661026531/scratchpad/scout/paired_prestart.npz', **SAVE)
