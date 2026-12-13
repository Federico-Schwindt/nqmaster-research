"""How well does 'plan 60d cash < 0' track 'system 60d P&L per base contract < x' (same window, and lagged)?"""
import sys, numpy as np
sys.path.insert(0, "/home/user/nqmaster-research/research/mine")
import objective as O
P = O.P
days, M, FU, PER = O.setup(); n = len(days); idx = np.arange(n, dtype=np.int64)
H = O.H; L = H + 25; lo, hi = 20, H
for hc in (0.0, 0.35):
    Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
    pnl = M[(0,4)][2] - Hm[(0,4)]          # system daily P&L per base contract after haircut
    for per in ("T1", "T2"):
        ii = PER[per]; starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
        NEG = []; SYS = {lag: [] for lag in (0, 20, 40)}
        for s0 in starts:
            tot = np.zeros(n)
            for name, cnt in O.PLAN:
                A = O.seat_args(FU, hc, name, Hm)
                for s in range(cnt):
                    f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5)); O.run_seat(M, A, idx, int(s0) + 5 * s, H, f, mm, ev); tot += f
            seg = tot[s0:s0 + L]; c = np.concatenate([[0.0], np.cumsum(seg[lo:hi])]); w = c[60:] - c[:-60]
            NEG += list(w < 0)
            cp = np.concatenate([[0.0], np.cumsum(pnl)])
            for lag in SYS:
                a = s0 + lo + np.arange(len(w)) - lag
                SYS[lag] += list(cp[a + 60] - cp[a])
        NEG = np.array(NEG)
        print(f"hc{hc} {per}: M2 {100*NEG.mean():.1f}%")
        for lag in SYS:
            S = np.array(SYS[lag]); line = []
            for x in (0, 1000, 1500, 2000, 2500, 3000):
                line.append(f"P(sys<{x}) {100*(S<x).mean():4.1f}")
            # agreement of best threshold
            best = max(((x, ((S < x) == NEG).mean()) for x in range(-2000, 5001, 250)), key=lambda t: t[1])
            print(f"   lag {lag:2d}: " + " | ".join(line) + f" | best-threshold {best[0]} agreement {100*best[1]:.1f}%")
