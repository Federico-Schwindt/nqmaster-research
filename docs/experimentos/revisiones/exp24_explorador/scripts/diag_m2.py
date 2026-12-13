"""Scout diagnostic (read-only on repo): decompose contiguous-history M2 of the campaign plan."""
import os, sys, time, json, numpy as np
sys.path.insert(0, "/home/user/nqmaster-research/research/mine")
t0 = time.time()
import objective as O
P = O.P
print("import", round(time.time()-t0,1), flush=True)
days, M, FU, PER = O.setup(); n = len(days); idx = np.arange(n, dtype=np.int64)
H = O.H; L = H + 25; lo, hi = 20, H

def run_plan(hc, per, fee_scale=1.0, l150_override=None):
    Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
    ii = PER[per]; starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
    out = []
    for s0 in starts:
        seats = []
        for name, cnt in O.PLAN:
            A = O.seat_args(FU, hc, name, Hm)
            for s in range(cnt):
                f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5))
                k = O.run_seat(M, A, idx, int(s0) + 5 * s, H, f, mm, ev, A["fee"] * fee_scale)
                seats.append((name, f[s0:s0 + L].copy(), ev[:k].copy()))
        out.append((int(s0), seats))
    return out

def m2(flow):
    c = np.concatenate([[0.0], np.cumsum(flow[lo:hi])]); w = c[60:] - c[:-60]; return w

for hc in (0.0, 0.35):
    for per in ("T2", "T1"):
        R = run_plan(hc, per)
        negs = []; fee_in_neg = []; pay_in_neg = []; lpay_in_neg = []; mpay_in_neg = []; neg_dates = {}
        fee_l = []; fee_m = []; w_all = []
        bust_fee_neg = []
        for s0, seats in R:
            tot = sum(f for _, f, _ in seats)
            w = m2(tot); w_all.append(w)
            # components
            fees = sum(np.minimum(f, 0) for _, f, _ in seats); pays = sum(np.maximum(f, 0) for _, f, _ in seats)
            lp = sum(np.maximum(f, 0) for nm, f, _ in seats if nm.startswith("L150")); mp = sum(np.maximum(f, 0) for nm, f, _ in seats if nm.startswith("MFFU"))
            cf = np.concatenate([[0.0], np.cumsum(fees[lo:hi])]); wf = cf[60:] - cf[:-60]
            cp = np.concatenate([[0.0], np.cumsum(pays[lo:hi])]); wp = cp[60:] - cp[:-60]
            cl = np.concatenate([[0.0], np.cumsum(lp[lo:hi])]); wl = cl[60:] - cl[:-60]
            cm = np.concatenate([[0.0], np.cumsum(mp[lo:hi])]); wm = cm[60:] - cm[:-60]
            neg = w < 0
            negs.append(neg.mean()); fee_in_neg += list(wf[neg]); pay_in_neg += list(wp[neg]); lpay_in_neg += list(wl[neg]); mpay_in_neg += list(wm[neg])
            for j in np.nonzero(neg)[0]:
                d = days[s0 + lo + j]  # window start day
                ym = int(d) // 100
                neg_dates[ym] = neg_dates.get(ym, 0) + 1
        W = np.concatenate(w_all)
        print(f"\n== hc{hc} {per}: contiguous M2 {100*np.mean(negs):.1f}%  (paths {len(R)})")
        fe = -np.array(fee_in_neg); pa = np.array(pay_in_neg)
        print(f"  in negative windows: fees mean {fe.mean():.0f} med {np.median(fe):.0f}; payouts mean {pa.mean():.0f} med {np.median(pa):.0f}; Lucid pay mean {np.mean(lpay_in_neg):.0f}, MFFU pay mean {np.mean(mpay_in_neg):.0f}")
        print(f"  frac neg windows with ZERO payouts {100*np.mean(pa==0):.1f}%  ; with Lucid payouts==0 {100*np.mean(np.array(lpay_in_neg)==0):.1f}%")
        print(f"  window cash quantiles (all windows) p10 {np.percentile(W,10):.0f} p25 {np.percentile(W,25):.0f} med {np.median(W):.0f}")
        # how negative are negative windows: margin needed
        negw = W[W < 0]
        for thr in (500, 1000, 2000, 3000):
            print(f"   share of all windows in (-{thr},0): {100*np.mean((W<0)&(W>-thr)):.1f} pts", end=";")
        print()
        top = sorted(neg_dates.items(), key=lambda x: -x[1])[:12]
        print("  window-start months with most negative windows:", top)
